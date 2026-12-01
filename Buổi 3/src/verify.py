#!/usr/bin/env python3
"""Kiểm chứng: dữ liệu nạp vào các file SQLite DB khác nhau phải GIỐNG HỆT nhau và khớp file nguồn.

Dùng:
  python src/verify.py m1 m2 m3
  python src/verify.py m1 m2 m3 --tables title_basics title_ratings
"""
import argparse
import sys

from common import DATA_DIR, TABLES, connect, open_source

CHECKSUMS = {
    # Shop (tổng hợp)
    "customers":   "sum(customer_id) || '/' || sum(length(email)) || '/' || min(signup_date) || '/' || max(signup_date)",
    "products":    "sum(product_id) || '/' || round(sum(price), 2) || '/' || sum(length(name))",
    "orders":      "sum(customer_id) || '/' || count(CASE WHEN status = 'completed' THEN 1 END) || '/' || max(order_date)",
    "order_items": "round(sum(quantity * unit_price), 2) || '/' || sum(product_id) || '/' || sum(order_id)",
    "reviews":     "sum(rating) || '/' || count(CASE WHEN comment IS NULL THEN 1 END) || '/' || sum(product_id)",
    "events":      "sum(event_id) || '/' || count(CASE WHEN product_id IS NULL THEN 1 END) || '/' || sum(coalesce(product_id, 0)) || '/' || max(event_ts)",
    # IMDb (dữ liệu thật)
    "title_basics":     "count(*) || '/' || sum(coalesce(start_year, 0)) || '/' || count(CASE WHEN genres IS NULL THEN 1 END) || '/' || sum(length(primary_title))",
    "name_basics":      "count(*) || '/' || sum(coalesce(birth_year, 0)) || '/' || count(CASE WHEN death_year IS NULL THEN 1 END) || '/' || sum(length(primary_name))",
    "title_ratings":    "count(*) || '/' || round(sum(average_rating), 1) || '/' || sum(num_votes)",
    "title_episode":    "count(*) || '/' || sum(coalesce(season_number, 0)) || '/' || sum(coalesce(episode_number, 0)) || '/' || count(CASE WHEN season_number IS NULL THEN 1 END)",
    "title_crew":       "count(*) || '/' || count(CASE WHEN directors IS NULL THEN 1 END) || '/' || count(CASE WHEN writers IS NULL THEN 1 END)",
    "title_principals": "count(*) || '/' || sum(ordering) || '/' || count(CASE WHEN job IS NULL THEN 1 END) || '/' || count(CASE WHEN characters IS NULL THEN 1 END)",
    "title_akas":       "count(*) || '/' || sum(ordering) || '/' || count(CASE WHEN region IS NULL THEN 1 END) || '/' || sum(coalesce(length(title), 0))",
}


def count_file_rows(path) -> int:
    with open_source(path, binary=True) as f:
        return sum(chunk.count(b"\n") for chunk in iter(lambda: f.read(1 << 24), b"")) - 1


def main(schemas: list[str], only_tables: list[str] | None) -> None:
    tables = [t for t in TABLES if (t["name"] in only_tables if only_tables else not t.get("optional"))]
    expected = {t["name"]: count_file_rows(DATA_DIR / t["file"]) for t in tables}
    ok = True
    sig = {}
    for s in schemas:
        conn = connect(s)
        for t in tables:
            n = conn.execute(f"SELECT count(*) FROM {t['name']}").fetchone()[0]
            cs = conn.execute(f"SELECT {CHECKSUMS[t['name']]} FROM {t['name']}").fetchone()[0]
            sig[(s, t["name"])] = cs
            flag = "OK " if n == expected[t["name"]] else "LỆCH"
            ok &= n == expected[t["name"]]
            print(f"{flag} {s:<6} {t['name']:<16} {n:>12,} dòng (File: {expected[t['name']]:,})  checksum={cs}")
        conn.close()
    for t in tables:
        vals = {sig[(s, t["name"])] for s in schemas}
        same = len(vals) == 1
        ok &= same
        print(f"{'OK ' if same else 'LỆCH'} checksum giống nhau giữa {', '.join(schemas)} cho bảng {t['name']}")
    print("\nKẾT LUẬN:", "TẤT CẢ KHỚP" if ok else "CÓ SAI LỆCH")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("schemas", nargs="+", help="danh sách DB cần so sánh (vd: m1 m2 m3)")
    ap.add_argument("--tables", nargs="*", help="chỉ kiểm chứng các bảng này")
    args = ap.parse_args()
    main(args.schemas, args.tables)
