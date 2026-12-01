# Nạp 22,8 triệu dòng vào PostgreSQL bằng Python – so sánh INSERT và COPY

Bài tập: tìm dữ liệu lớn (nhiều file, mỗi file > 1 triệu dòng, thêm một dataset > 10 triệu dòng), viết script Python nạp vào
CSDL nhiều bảng bằng 2 cách, so sánh ưu nhược điểm, và ôn tập CRUD/DML/DDL.

| Nội dung | Ở đâu |
|---|---|
| **Report (hướng dẫn + kết quả so sánh)** | [`docs/REPORT.md`](docs/REPORT.md) |
| Dataset đã dùng và các dataset thật nên dùng | [`docs/DATASETS.md`](docs/DATASETS.md) |
| Ôn tập CRUD / DML / DDL + 12 bài tập | [`docs/ON_TAP_SQL.md`](docs/ON_TAP_SQL.md), [`sql/03_*.sql`](sql/03_crud_ddl_dml_review.sql), [`sql/04_*.sql`](sql/04_exercises.sql) |
| Số đo thô và log | [`results/`](results/) |
| **Tối ưu query WHERE / GROUP BY / HAVING (schema IMDb)** | [`docs/QUERY_OPTIMIZATION.md`](docs/QUERY_OPTIMIZATION.md), [`sql/imdb/04_query_pairs.sql`](sql/imdb/04_query_pairs.sql), [`results/imdb/`](results/imdb/) |

> Dữ liệu là **tổng hợp** do `src/generate_data.py` sinh ra (không tải được dữ liệu công khai thật trong môi trường làm bài).
> Xem `docs/DATASETS.md` để biết cách thay bằng dữ liệu thật.

## Chạy nhanh

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="postgresql://postgres:matkhau@localhost:5432/bigdata"   # CSDL "bigdata" phải tồn tại

python src/generate_data.py --scale 0.05      # bản nhỏ (~1,1 triệu dòng); bỏ --scale để sinh đủ 22,8 triệu dòng
python src/load_method1_insert.py --schema m1 # Cách 1: INSERT theo lô
python src/load_method2_copy.py   --schema m2 # Cách 2: COPY
python src/verify.py m1 m2                    # kiểm tra hai cách cho kết quả giống hệt nhau
```

Kết quả chính (22,8 triệu dòng, 6 bảng có PK/FK/index, PostgreSQL 16, máy 2 vCPU):

| Cấu hình | Tổng thời gian |
|---|---:|
| INSERT theo lô, khóa/index tạo trước | 372,9 s |
| COPY, khóa/index tạo trước | 198,0 s |
| COPY, khóa/index tạo sau khi nạp | **45,3 s** |

Chi tiết, phân tích và các hạn chế của phép đo: xem [`docs/REPORT.md`](docs/REPORT.md).

## Bài tập tối ưu query với IMDb

9 cặp query cùng output nhưng khác hiệu năng (3 cặp WHERE, 3 cặp GROUP BY, 3 cặp HAVING), kèm `EXPLAIN ANALYZE` giải thích:
xem [`docs/QUERY_OPTIMIZATION.md`](docs/QUERY_OPTIMIZATION.md).

> **Lưu ý:** không tải được file IMDb thật trong môi trường làm bài, nên số đo trong báo cáo là trên dữ liệu **giả lập đúng schema và định dạng IMDb**
> (19,2 triệu dòng). Đặt file thật vào `data/imdb/` rồi chạy lại để có số liệu thật (hướng dẫn: mục 8 của báo cáo).

```bash
export DATASET=imdb DATABASE_URL="postgresql://postgres:matkhau@localhost:5432/bigdata"
python src/generate_imdb_like.py                # bỏ qua nếu đã có file IMDb thật trong data/imdb/
python src/load_method2_copy.py --schema imdb --defer-constraints --tables title_basics title_ratings title_episode
psql -d bigdata -c "SET search_path TO imdb" -f sql/imdb/03_indexes.sql
python src/query_bench.py --runs 5
```
