#!/usr/bin/env python3
"""CÁCH 1 – Nạp "thủ công" bằng Python vào SQLite: đọc file, chuyển kiểu từng dòng, INSERT theo lô.

Quy trình cho mỗi bảng:
    csv.reader -> chuyển kiểu từng ô (int/float/None) -> gom thành lô (batch)
    -> conn.executemany("INSERT INTO ... VALUES (?, ...)") -> COMMIT sau mỗi lô

Ví dụ:
    python src/load_method1_insert.py --schema m1
    python src/load_method1_insert.py --schema m1_b1 --batch-size 1 --limit 20000 --tables title_basics
"""
import csv

from common import base_parser, open_source, run

csv.field_size_limit(10 * 1024 * 1024)


def load_table(conn, table, path, limit, _db_file, batch_size):
    cols = [c for c, _ in table["columns"]]
    convs = [f for _, f in table["columns"]]
    sql = (f"INSERT INTO {table['name']} ({', '.join(cols)}) "
           f"VALUES ({', '.join(['?'] * len(cols))})")
    n = 0
    with open_source(path) as f:
        if table.get("fmt") == "tsv":
            reader = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        else:
            reader = csv.reader(f)
        next(reader)  # bỏ dòng tiêu đề
        batch = []
        for row in reader:
            batch.append(tuple(conv(v) for conv, v in zip(convs, row)))
            if len(batch) >= batch_size:
                conn.executemany(sql, batch)
                conn.commit()
                n += len(batch)
                batch.clear()
                if n % 1_000_000 < batch_size:
                    print(f"    ... {table['name']}: {n:,} dòng", flush=True)
                if limit and n >= limit:
                    break
        if batch and not (limit and n >= limit):
            conn.executemany(sql, batch)
            conn.commit()
            n += len(batch)
    return n


if __name__ == "__main__":
    ap = base_parser(__doc__)
    ap.add_argument("--batch-size", type=int, default=10_000)
    args = ap.parse_args()
    method = "method1_insert" + ("" if args.batch_size == 10_000 else f"_batch{args.batch_size}")
    run(method, args, lambda conn, t, p, lim, db: load_table(conn, t, p, lim, db, args.batch_size))
