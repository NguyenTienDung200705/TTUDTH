#!/usr/bin/env python3
"""Đo từng cặp query trên SQLite: (1) đảm bảo index tồn tại, (2) kiểm tra OUTPUT GIỐNG HỆT,
(3) đo thời gian nhiều lần xen kẽ, (4) lấy EXPLAIN QUERY PLAN.

Dùng:  python src/query_bench.py [--schema imdb] [--runs 3] [--only W1 W2 ...]
Kết quả: results/imdb/query_bench.json và results/imdb/query_bench.md
"""
import argparse
import json
import sqlite3
import statistics
import time
from collections import Counter

from common import RESULTS_DIR, connect, run_sql_file
from query_pairs import PAIRS, render


def timed(conn: sqlite3.Connection, sql: str):
    t = time.perf_counter()
    rows = conn.execute(sql).fetchall()
    return time.perf_counter() - t, rows


def plan_of(conn: sqlite3.Connection, sql: str) -> str:
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    return "\n".join(f"{'  ' * r[1]}{r[3]}" for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--schema", default="imdb", help="tên file DB trong data/db/<schema>.db (mặc định: imdb)")
    ap.add_argument("--runs", type=int, default=3, help="số lần đo mỗi câu (mặc định: 3)")
    ap.add_argument("--only", nargs="*", help="chỉ chạy các cặp này (vd: W1 W2 W3)")
    ap.add_argument("--skip-indexes", action="store_true", help="bỏ qua bước tạo index 03_indexes.sql")
    args = ap.parse_args()

    conn = connect(args.schema)
    if not args.skip_indexes:
        print("[setup] Tạo index (sql/imdb/03_indexes.sql) và ANALYZE...", flush=True)
        run_sql_file(conn, "03_indexes.sql")
        conn.execute("ANALYZE")

    existing_tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    counts = {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("title_basics", "title_ratings", "title_akas") if t in existing_tables}
    cfg = {
        "sqlite_version": sqlite3.sqlite_version,
        "cache_size": conn.execute("PRAGMA cache_size").fetchone()[0],
        "journal_mode": conn.execute("PRAGMA journal_mode").fetchone()[0],
        "case_sensitive_like": "ON",
    }

    results = []
    for p in PAIRS:
        if args.only and p["id"] not in args.only:
            continue
        slow, fast = render(p, "slow"), render(p, "fast")

        # (1) kiểm tra output giống hệt nhau
        if p.get("verify_in_db"):
            vs = render(p, "slow", verify=True).rstrip(";")
            vf = render(p, "fast", verify=True).rstrip(";")
            diff = conn.execute(
                f"SELECT count(*) FROM ("
                f"SELECT * FROM (SELECT * FROM ({vs}) EXCEPT SELECT * FROM ({vf})) "
                f"UNION ALL "
                f"SELECT * FROM (SELECT * FROM ({vf}) EXCEPT SELECT * FROM ({vs}))"
                f")"
            ).fetchone()[0]
            same = diff == 0
            out_rows = conn.execute(slow).fetchone()[0] if p["id"] == "G3" else conn.execute(f"SELECT count(*) FROM ({vs})").fetchone()[0]
        else:
            _, rs = timed(conn, render(p, "slow", verify=True))
            _, rf = timed(conn, render(p, "fast", verify=True))
            same = Counter(rs) == Counter(rf)
            out_rows = len(rs)

        # (2) đo thời gian xen kẽ slow / fast
        ts, tf = [], []
        for _ in range(args.runs):
            ts.append(timed(conn, slow)[0])
            tf.append(timed(conn, fast)[0])

        ps, pf = plan_of(conn, slow), plan_of(conn, fast)
        s_med, f_med = statistics.median(ts), statistics.median(tf)
        r = dict(
            id=p["id"], clause=p["clause"], control=p.get("control", False),
            title=p["title"], why=p["why"], slow_sql=slow, fast_sql=fast,
            output_rows=out_rows, same_output=same,
            slow_s=ts, fast_s=tf, slow_median=s_med, fast_median=f_med,
            speedup=s_med / max(f_med, 1e-6),
            slow_plan=ps, fast_plan=pf,
        )
        results.append(r)
        flag = "OUTPUT GIỐNG" if same else "!!! OUTPUT KHÁC !!!"
        print(f"{p['id']}  {flag} ({out_rows:,} dòng)  chậm={s_med*1000:9.1f} ms  nhanh={f_med*1000:9.1f} ms  "
              f"x{r['speedup']:.1f}", flush=True)

    out = {"config": cfg, "row_counts": counts, "runs": args.runs, "results": results}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "query_bench.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")

    md = ["| Cặp | Mệnh đề | Output | Số dòng | Chậm (ms) | Nhanh (ms) | Nhanh hơn |", "|---|---|---|---:|---:|---:|---:|"]
    for r in results:
        md.append(f"| {r['id']}{' (đối chứng)' if r['control'] else ''} | {r['clause']} | {'giống hệt' if r['same_output'] else '**KHÁC**'} | {r['output_rows']:,} | "
                  f"{r['slow_median']*1000:,.0f} | {r['fast_median']*1000:,.0f} | **{r['speedup']:.1f}×** |")
    (RESULTS_DIR / "query_bench.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n" + "\n".join(md))
    if not all(r["same_output"] for r in results):
        raise SystemExit("Có cặp query cho output KHÁC nhau!")


if __name__ == "__main__":
    main()
