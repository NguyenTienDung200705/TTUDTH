# Chạy toàn bộ benchmark tuần tự trên SQLite với bộ dữ liệu thật IMDb (PowerShell).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "src")

$PY = if ($env:PYTHON) { $env:PYTHON } else { "python" }
if (-not $env:DATASET) { $env:DATASET = "imdb" }

$SAMPLE_TABLE = if ($env:DATASET -eq "shop") { "customers" } else { "title_basics" }

Write-Host "##### 1/5  Cách 2: sqlite3 .import (khóa/index tạo TRƯỚC khi nạp)"
& $PY load_method2_copy.py --schema m2
Write-Host "##### 2/5  Cách 2 biến thể: sqlite3 .import + tạo khóa/index SAU khi nạp"
& $PY load_method2_copy.py --schema m3 --defer-constraints
Write-Host "##### 3/5  Cách 1: INSERT theo lô 10.000 dòng (khóa/index tạo TRƯỚC khi nạp)"
& $PY load_method1_insert.py --schema m1
Write-Host "##### 4/5  Kiểm chứng dữ liệu giữa m1, m2, m3"
& $PY verify.py m1 m2 m3
Write-Host "##### 5/5  Độ nhạy theo kích thước lô (Cách 1), bảng $SAMPLE_TABLE, 20.000 dòng"
foreach ($b in 1, 10, 100, 1000, 10000) {
    & $PY load_method1_insert.py --schema "s_b$b" --batch-size $b --limit 20000 --tables $SAMPLE_TABLE
}
& $PY summarize.py
Write-Host "##### XONG"
