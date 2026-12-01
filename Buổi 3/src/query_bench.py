#!/usr/bin/env python3
"""Đo từng cặp query: (1) kiểm tra OUTPUT GIỐNG HỆT, (2) đo thời gian, (3) lấy EXPLAIN (ANALYZE, BUFFERS).

Dùng:  DATASET=imdb python src/query_bench.py [--runs 5] [--only W1 G1 ...]
Kết quả: results/imdb/query_bench.json và results/imdb/query_bench.md
"""
import argparse
import json
import re
import statistics
import time
from collections import Counter

import psycopg

from common import DSN, RESULTS_DIR
from query_pairs import PAIRS, render

SCHEMA = "imdb"


def timed(conn, sql):
    t = time.perf_counter()
    rows = conn.execute(sql).fetchall()
    return time.perf_counter() - t, rows


def plan_of(conn, sql):
    return "\n".join(r[0] for r in conn.execute("EXPLAIN (ANALYZE, BUFFERS, SETTINGS) " + sql).fetchall())


def summarize_plan(plan: str) -> dict:
    ex = re.search(r"Execution Time: ([\d.]+) ms", plan)
    scans = re.findall(r"(Parallel Seq Scan|Seq Scan|Index Only Scan|Index Scan|Bitmap Index Scan|Bitmap Heap Scan)"
                       r"(?: using (\S+))?(?: on (\S+))?", plan)
    aggs = re.findall(r"(HashAggregate|GroupAggregate|Finalize GroupAggregate|Partial HashAggregate|Partial GroupAggregate|Finalize HashAggregate)", plan)
    return {
        "execution_ms": float(ex.group(1)) if ex else None,
        "scans": sorted({f"{s[0]}{' ' + s[1] if s[1] else ''}{' on ' + s[2] if s[2] and not s[1] else ''}" for s in scans}),
        "aggregates": sorted(set(aggs)),
        "shared_read": sum(int(x) for x in re.findall(r"shared read=(\d+)", plan.split("\n", 1)[0] + plan)[:1]) if "shared read" in plan else 0,
        "disk_spill": bool(re.search(r"Disk Usage|Batches: [2-9]|Disk: \d+kB|external", plan)),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()

    conn = psycopg.connect(DSN, autocommit=True)
    conn.execute(f"SET search_path TO {SCHEMA}")
    cfg = {k: conn.execute(f"SHOW {k}").fetchone()[0] for k in
           ["server_version", "work_mem", "shared_buffers", "max_parallel_workers_per_gather", "random_page_cost"]}
    counts = {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("title_basics", "title_ratings", "title_episode")}
    results = []
    for p in PAIRS:
        if args.only and p["id"] not in args.only:
            continue
        slow, fast = render(p, "slow"), render(p, "fast")
        # (1) output phải giống hệt (so sánh dạng đa tập hợp, không phụ thuộc thứ tự dòng)
        _, rs = timed(conn, render(p, "slow", verify=True))   # output ĐẦY ĐỦ (không qua lớp bọc count) để so sánh
        _, rf = timed(conn, render(p, "fast", verify=True))
        same = Counter(rs) == Counter(rf)
        # (2) đo thời gian: 1 lần chạy nóng (bỏ), rồi xen kẽ slow/fast để công bằng về cache
        ts, tf = [], []
        for _ in range(args.runs):
            ts.append(timed(conn, slow)[0])
            tf.append(timed(conn, fast)[0])
        # (3) kế hoạch thực thi
        ps, pf = plan_of(conn, slow), plan_of(conn, fast)
        r = dict(id=p["id"], clause=p["clause"], control=p.get("control", False), title=p["title"], why=p["why"], slow_sql=slow, fast_sql=fast,
                 output_rows=len(rs), same_output=same,
                 slow_s=ts, fast_s=tf, slow_median=statistics.median(ts), fast_median=statistics.median(tf),
                 speedup=statistics.median(ts) / statistics.median(tf),
                 slow_plan=ps, fast_plan=pf, slow_sum=summarize_plan(ps), fast_sum=summarize_plan(pf))
        results.append(r)
        flag = "OUTPUT GIỐNG" if same else "!!! OUTPUT KHÁC !!!"
        print(f"{p['id']}  {flag} ({len(rs):,} dòng)  chậm={r['slow_median']*1000:9.1f} ms  nhanh={r['fast_median']*1000:9.1f} ms  "
              f"x{r['speedup']:.1f}", flush=True)

    out = {"config": cfg, "row_counts": counts, "runs": args.runs, "results": results}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "query_bench.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")

    md = ["| Cặp | Mệnh đề | Output | Số dòng | Chậm (ms) | Nhanh (ms) | Nhanh hơn |", "|---|---|---|---:|---:|---:|---:|"]
    for r in results:
        md.append(f"| {r['id']}{' (đối chứng)' if r['control'] else ''} | {r['clause']} | {'giống hệt' if r['same_output'] else '**KHÁC**'} | {r['output_rows']:,} | "
                  f"{r['slow_median']*1000:,.0f} | {r['fast_median']*1000:,.0f} | **{r['speedup']:.1f}×** |")
    (RESULTS_DIR / "query_bench.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    if not all(r["same_output"] for r in results):
        raise SystemExit("Có cặp query cho output KHÁC nhau!")


if __name__ == "__main__":
    main()
