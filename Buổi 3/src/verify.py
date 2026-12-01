#!/usr/bin/env python3
"""Kiểm chứng: dữ liệu nạp bằng các cách khác nhau phải GIỐNG HỆT nhau và khớp file CSV.

Với mỗi schema: so số dòng với số dòng trong CSV, rồi so "checksum" (các phép tổng hợp) giữa các schema.
Dùng:  python src/verify.py m1 m2 m3
"""
import sys

from common import DATA_DIR, TABLES, connect

# Mỗi bảng: một biểu thức checksum bao phủ cả cột số, NULL và chuỗi
CHECKSUMS = {
    "customers":   "sum(customer_id::bigint) || '/' || sum(length(email)) || '/' || min(signup_date) || '/' || max(signup_date)",
    "products":    "sum(product_id::bigint) || '/' || sum(price) || '/' || sum(length(name))",
    "orders":      "sum(customer_id::bigint) || '/' || count(*) filter (where status = 'completed') || '/' || max(order_date)",
    "order_items": "sum(quantity::bigint * unit_price) || '/' || sum(product_id::bigint) || '/' || sum(order_id::bigint)",
    "reviews":     "sum(rating::bigint) || '/' || count(*) filter (where comment is null) || '/' || sum(product_id::bigint)",
    "events":      "sum(event_id) || '/' || count(*) filter (where product_id is null) || '/' || sum(coalesce(product_id, 0)::bigint) || '/' || max(event_ts)",
}


def csv_rows(path) -> int:
    with open(path, "rb") as f:
        return sum(chunk.count(b"\n") for chunk in iter(lambda: f.read(1 << 24), b"")) - 1  # trừ dòng tiêu đề


def main(schemas):
    expected = {t["name"]: csv_rows(DATA_DIR / t["file"]) for t in TABLES}
    ok = True
    sig = {}
    for s in schemas:
        conn = connect(s)
        for t in TABLES:
            n = conn.execute(f"SELECT count(*) FROM {t['name']}").fetchone()[0]
            cs = conn.execute(f"SELECT {CHECKSUMS[t['name']]} FROM {t['name']}").fetchone()[0]
            sig[(s, t["name"])] = cs
            flag = "OK " if n == expected[t["name"]] else "LỆCH"
            ok &= n == expected[t["name"]]
            print(f"{flag} {s:<4} {t['name']:<12} {n:>12,} dòng (CSV: {expected[t['name']]:,})  checksum={cs}")
        conn.close()
    for t in TABLES:
        vals = {sig[(s, t["name"])] for s in schemas}
        same = len(vals) == 1
        ok &= same
        print(f"{'OK ' if same else 'LỆCH'} checksum giống nhau giữa {', '.join(schemas)} cho bảng {t['name']}")
    print("\nKẾT LUẬN:", "TẤT CẢ KHỚP" if ok else "CÓ SAI LỆCH")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
