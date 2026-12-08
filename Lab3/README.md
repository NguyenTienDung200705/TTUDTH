# Nạp dữ liệu lớn IMDb thật vào SQLite bằng Python & Tối ưu truy vấn SQL

Bài tập: dùng bộ dữ liệu công khai **IMDb Non-Commercial Datasets** thật (`https://datasets.imdbws.com/` — nhiều file, mỗi file > 1 triệu dòng, có file > 10 triệu dòng), viết script Python nạp vào CSDL **SQLite** nhiều bảng bằng 2 cách (`INSERT` theo lô bằng `executemany` và bulk load bằng `sqlite3 .import`), so sánh ưu nhược điểm, và chứng minh tối ưu hiệu năng truy vấn qua mệnh đề `WHERE` / `GROUP BY` / `HAVING`.

| Nội dung | Ở đâu |
|---|---|
| **Dataset IMDb thật đã dùng** | [`docs/DATASETS.md`](docs/DATASETS.md), [`src/download_imdb.py`](src/download_imdb.py) |
| **Tối ưu query WHERE / GROUP BY / HAVING** | [`docs/QUERY_OPTIMIZATION.md`](docs/QUERY_OPTIMIZATION.md), [`sql/imdb/04_query_pairs.sql`](sql/imdb/04_query_pairs.sql), [`src/query_pairs.py`](src/query_pairs.py) |
| **Báo cáo nạp dữ liệu** | [`docs/REPORT.md`](docs/REPORT.md) |
| **Ôn tập CRUD / DML / DDL + 12 bài tập** | [`docs/ON_TAP_SQL.md`](docs/ON_TAP_SQL.md) |

## Dữ liệu IMDb thật trong `data/imdb/`

Bộ 3 file cốt lõi đã có sẵn trong `data/imdb/` (mặc định `DATASET=imdb`, CSDL SQLite lưu tại `data/db/<schema>.db`):

| File | Bảng SQLite | Số dòng | Kích thước `.tsv.gz` |
|---|---|---:|---:|
| `title.basics.tsv.gz` | `title_basics` | **13.018.502** (> 10M) | 220,6 MiB |
| `title.ratings.tsv.gz` | `title_ratings` | **1.738.171** (> 1M) | 8,4 MiB |
| `title.akas.tsv.gz` | `title_akas` | **> 45.000.000** (> 10M) | 501,5 MiB |

Không cần cài đặt database server: Python đã tích hợp sẵn `sqlite3`, và Cách 2 dùng `sqlite3` CLI có sẵn trên máy.

## Hướng dẫn chạy nhanh

### 1. Chạy thí nghiệm tối ưu query (`WHERE` / `GROUP BY` / `HAVING`)

```powershell
# Nạp 3 bảng IMDb thật vào data/db/imdb.db (Cách 2: bulk import + tạo khóa sau)
python src/load_method2_copy.py --schema imdb --defer-constraints

# Tạo index + ANALYZE + kiểm chứng output giống hệt + đo thời gian + EXPLAIN QUERY PLAN
python src/query_bench.py --runs 3
```

Hoặc chạy nhanh trên 2 bảng `title_basics` + `title_ratings` (~14,7 triệu dòng):

```powershell
python src/load_method2_copy.py --schema imdb --defer-constraints --tables title_basics title_ratings
python src/query_bench.py --runs 3 --only W1 W2 W3 G2 H2 H3
```

Kết quả được ghi ra [`results/imdb/query_bench.md`](results/imdb/query_bench.md) và [`results/imdb/query_bench.json`](results/imdb/query_bench.json).

### 2. So sánh 2 cách nạp dữ liệu (`INSERT` theo lô vs `sqlite3 .import`)

```powershell
# Chạy mẫu nhanh 200.000 dòng:
python src/load_method2_copy.py   --schema m2 --tables title_basics --limit 200000
python src/load_method2_copy.py   --schema m3 --tables title_basics --limit 200000 --defer-constraints
python src/load_method1_insert.py --schema m1 --tables title_basics --limit 200000

# Hoặc chạy toàn bộ (nạp đủ cả 3 bảng, kiểm chứng checksum, tổng hợp):
.\run_benchmark.ps1       # Windows PowerShell
./run_benchmark.sh        # Linux / macOS / Git Bash
```
