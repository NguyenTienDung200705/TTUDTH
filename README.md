# Applied Informatics Internship (Thực tập Tin học Ứng dụng)

Sinh viên: **Nguyễn Tiến Dũng – 23001585** – Trường Đại học Khoa học Tự nhiên, ĐHQGHN (HUS).

Repository tổng hợp các bài thực hành theo từng buổi học về môi trường phát triển, CSDL quan hệ (RDBMS), xử lý dữ liệu quy mô lớn và tối ưu truy vấn SQL.

## Cấu trúc thư mục

| Buổi | Nội dung chính | Tài liệu chi tiết |
|---|---|---|
| [`Buổi 1 - RDBMS`](Bu%E1%BB%95i%201%20-%20RDBMS/README.md) | Môi trường ảo (`venv`, `uv`, `pyenv`, `conda`), Container (`Docker`), Git/GitHub và lý thuyết + thực hành RDBMS (MySQL / PostgreSQL / SQLite, giao dịch ACID) | [BAO_CAO_PHAN1.md](Bu%E1%BB%95i%201%20-%20RDBMS/phan1_moi_truong_ao/BAO_CAO_PHAN1.md), [BAO_CAO_PHAN2.md](Bu%E1%BB%95i%201%20-%20RDBMS/phan2_rdbms/BAO_CAO_PHAN2.md) |
| [`Buổi 2 - Data`](Bu%E1%BB%95i%202%20-%20Data/README.md) | Nạp dữ liệu lớn IMDb Non-Commercial Datasets vào PostgreSQL bằng Python: so sánh `INSERT` theo lô (`executemany`) và `COPY`, kiểm chứng checksum, ôn tập DDL/DML/CRUD | [REPORT.md](Bu%E1%BB%95i%202%20-%20Data/docs/REPORT.md), [DATASETS.md](Bu%E1%BB%95i%202%20-%20Data/docs/DATASETS.md) |
| [`Buổi 3`](Bu%E1%BB%95i%203/README.md) | Nạp **75,5 triệu dòng dữ liệu IMDb thật** (`title.basics`, `title.ratings`, `title.akas`) vào **SQLite** bằng Python (`executemany` vs `sqlite3 .import`) và chứng minh tối ưu truy vấn qua `WHERE` / `GROUP BY` / `HAVING` (9 cặp query cùng output) | [QUERY_OPTIMIZATION.md](Bu%E1%BB%95i%203/docs/QUERY_OPTIMIZATION.md), [query_bench.md](Bu%E1%BB%95i%203/results/imdb/query_bench.md) |

## Tóm tắt kết quả nổi bật (Buổi 3 – IMDb thật trên SQLite)

- **Nạp dữ liệu (75.524.364 dòng):** `title_basics` (13.018.502 dòng), `title_ratings` (1.738.171 dòng), `title_akas` (60.767.691 dòng) nạp bằng `sqlite3 .import` + tạo khóa/index sau trong **667,23s** (`data/db/imdb.db` = 5.776,4 MB).
- **Tối ưu truy vấn (`WHERE` / `GROUP BY` / `HAVING`):** cả 9 cặp query đều cho **output giống hệt nhau**, trong đó giữ cột trần ở `WHERE` (`W1`–`W3`) nhanh hơn **10,8× – 120,6×**, và lọc sớm ở `WHERE` thay vì `HAVING` (`H1`–`H2`) nhanh hơn **3,1× – 336,1×**.

> **Lưu ý về dữ liệu lớn:** Các file `.tsv.gz` và `.db` (hàng trăm MB đến vài GB) được bỏ qua trong `.gitignore`; chạy `python src/download_imdb.py` trong `Buổi 3/` để tải lại dữ liệu gốc từ <https://datasets.imdbws.com/>.
