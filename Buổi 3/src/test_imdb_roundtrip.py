#!/usr/bin/env python3
"""Kiểm thử vòng tròn: so TỪNG Ô dữ liệu trong DB với file TSV.gz gốc (không chỉ số dòng).

Bắt các lỗi kín đáo như: mất dấu '\\', nuốt dấu '"', nhầm chuỗi '\\N' nằm giữa nội dung với NULL.
Dùng:  DATASET=imdb python src/test_imdb_roundtrip.py <schema> [bảng ...]
"""
import csv
import sys

from common import DATA_DIR, TABLES, connect, open_source

schema = sys.argv[1]
only = set(sys.argv[2:])
conn = connect(schema)
bad = 0
for t in TABLES:
    if (only and t["name"] not in only) or (not only and t.get("optional")):
        continue
    cols = [c for c, _ in t["columns"]]
    convs = [f for _, f in t["columns"]]
    pk = cols[0] if t["name"] != "title_principals" else "tconst, ordering"
    with open_source(DATA_DIR / t["file"]) as f:
        r = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        next(r)
        expected = [tuple(cv(v) for cv, v in zip(convs, row)) for row in r]
    # numeric -> Decimal, so sánh được với Decimal từ file; ORDER BY theo PK với collation C = thứ tự byte
    got = conn.execute(f'SELECT {", ".join(cols)} FROM {t["name"]} ORDER BY {pk} COLLATE "C"').fetchall()
    expected.sort(key=lambda row: row[0] if t["name"] != "title_principals" else (row[0], row[1]))
    diffs = [(a, b) for a, b in zip(expected, got) if a != tuple(b)]
    ok = len(expected) == len(got) and not diffs
    bad += not ok
    print(f"{'OK  ' if ok else 'LỖI'} {schema}.{t['name']:<17} file={len(expected):>9,} dòng  db={len(got):>9,} dòng  lệch={len(diffs)}")
    for a, b in diffs[:3]:
        print("     file:", a, "\n     db  :", tuple(b))
sys.exit(1 if bad else 0)
