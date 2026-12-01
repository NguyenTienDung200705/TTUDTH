#!/usr/bin/env bash
# Chạy toàn bộ benchmark tuần tự (không chạy song song để không tranh tài nguyên).
set -euo pipefail
cd "$(dirname "$0")/src"
PY=${PYTHON:-python}

echo "##### 1/4  Cách 2: COPY (khóa/index tạo TRƯỚC khi nạp)"
$PY load_method2_copy.py --schema m2
echo "##### 2/4  Cách 2 biến thể: COPY + tạo khóa/index SAU khi nạp"
$PY load_method2_copy.py --schema m3 --defer-constraints
echo "##### 3/4  Cách 1: INSERT theo lô 10.000 dòng (khóa/index tạo TRƯỚC khi nạp)"
$PY load_method1_insert.py --schema m1
echo "##### 4/4  Độ nhạy theo kích thước lô (Cách 1), bảng customers, 20.000 dòng"
for b in 1 10 100 1000 10000; do
  $PY load_method1_insert.py --schema s_b$b --batch-size $b --limit 20000 --tables customers
done
echo "##### XONG"
