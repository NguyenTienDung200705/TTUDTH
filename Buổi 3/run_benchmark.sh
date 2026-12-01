#!/usr/bin/env bash
# Chạy toàn bộ benchmark tuần tự trên SQLite với bộ dữ liệu thật IMDb.
set -euo pipefail
cd "$(dirname "$0")/src"
PY=${PYTHON:-python}
export DATASET=${DATASET:-imdb}

SAMPLE_TABLE="title_basics"
if [ "$DATASET" = "shop" ]; then
  SAMPLE_TABLE="customers"
fi

echo "##### 1/5  Cách 2: sqlite3 .import (khóa/index tạo TRƯỚC khi nạp)"
$PY load_method2_copy.py --schema m2
echo "##### 2/5  Cách 2 biến thể: sqlite3 .import + tạo khóa/index SAU khi nạp"
$PY load_method2_copy.py --schema m3 --defer-constraints
echo "##### 3/5  Cách 1: INSERT theo lô 10.000 dòng (khóa/index tạo TRƯỚC khi nạp)"
$PY load_method1_insert.py --schema m1
echo "##### 4/5  Kiểm chứng dữ liệu giữa m1, m2, m3"
$PY verify.py m1 m2 m3
echo "##### 5/5  Độ nhạy theo kích thước lô (Cách 1), bảng $SAMPLE_TABLE, 20.000 dòng"
for b in 1 10 100 1000 10000; do
  $PY load_method1_insert.py --schema s_b$b --batch-size $b --limit 20000 --tables "$SAMPLE_TABLE"
done
$PY summarize.py
echo "##### XONG"
