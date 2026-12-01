#!/usr/bin/env python3
"""CÁCH 1 – Nạp "thủ công" bằng Python: đọc CSV, chuyển kiểu từng dòng, INSERT theo lô.

Quy trình cho mỗi bảng:
    csv.reader -> chuyển kiểu từng ô (int/Decimal/None) -> gom thành lô (batch)
    -> cursor.executemany("INSERT ... VALUES (%s, ...)") -> COMMIT sau mỗi lô

Tham số --batch-size quyết định số dòng mỗi lô/giao dịch:
    1       : mỗi dòng một INSERT + một COMMIT (cách ngây thơ nhất, rất chậm)
    10000   : mặc định, cân bằng tốt
Ví dụ:
    python src/load_method1_insert.py --schema m1
    python src/load_method1_insert.py --schema m1_b1 --batch-size 1 --limit 20000 --tables customers
"""
import csv

from common import base_parser, open_source, run


def load_table(conn, table, path, limit, batch_size):
    cols = [c for c, _ in table["columns"]]
    convs = [f for _, f in table["columns"]]
    sql = (f"INSERT INTO {table['name']} ({', '.join(cols)}) "
           f"VALUES ({', '.join(['%s'] * len(cols))})")
    conn.autocommit = False
    n = 0
    with open_source(path) as f, conn.cursor() as cur:
        if table.get("fmt") == "tsv":   # IMDb: TAB, không có quy tắc nháy ('"' và '\' là nội dung thường)
            reader = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        else:
            reader = csv.reader(f)
        next(reader)  # bỏ dòng tiêu đề
        batch = []
        for row in reader:
            batch.append(tuple(conv(v) for conv, v in zip(convs, row)))
            if len(batch) >= batch_size:
                cur.executemany(sql, batch)
                conn.commit()
                n += len(batch)
                batch.clear()
                if n % 1_000_000 < batch_size:
                    print(f"    ... {table['name']}: {n:,} dòng", flush=True)
                if limit and n >= limit:
                    break
        if batch and not (limit and n >= limit):
            cur.executemany(sql, batch)
            conn.commit()
            n += len(batch)
    conn.autocommit = True
    return n


if __name__ == "__main__":
    ap = base_parser(__doc__)
    ap.add_argument("--batch-size", type=int, default=10_000)
    args = ap.parse_args()
    method = "method1_insert" + ("" if args.batch_size == 10_000 else f"_batch{args.batch_size}")
    run(method, args, lambda conn, t, p, lim: load_table(conn, t, p, lim, args.batch_size))
