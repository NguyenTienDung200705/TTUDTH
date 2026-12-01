# Dataset

## 1. Dataset đã dùng trong bài này: dữ liệu **tổng hợp** (synthetic)

> **Lưu ý trung thực:** môi trường mình dùng để làm bài chỉ truy cập được PyPI, npm và GitHub; các nguồn
> dữ liệu công khai (GroupLens, NYC TLC, Kaggle, Hugging Face, IMDb…) đều bị chặn nên **không tải được dữ liệu thật**.
> Vì vậy `src/generate_data.py` sinh ra bộ dữ liệu giả lập mô hình e-commerce, có quy mô và quan hệ giống
> dữ liệu thật. Toàn bộ script nạp dữ liệu không phụ thuộc vào việc dữ liệu là thật hay giả.

| File | Số dòng | Kích thước CSV (MiB) | Ghi chú |
|---|---:|---:|---|
| `customers.csv`   | 1.200.000  |  ~73 | email duy nhất |
| `products.csv`    | 1.100.000  |  ~49 | giá phân phối log-normal |
| `orders.csv`      | 2.000.000  |  ~67 | FK → customers |
| `order_items.csv` | 5.000.000  | ~141 | FK → orders, products; ~2,5 mặt hàng/đơn |
| `reviews.csv`     | 1.500.000  |  ~70 | FK → customers, products; `comment` NULL ~25% |
| `events.csv`      | **12.000.000** | ~547 | **file > 10 triệu dòng**; `product_id` NULL cho sự kiện `login` |
| **Tổng**          | **22.800.000** | ~0,9 GiB (≈ 947 MiB) | 6 file, **mỗi file > 1 triệu dòng** |

Đáp ứng yêu cầu: nhiều file ✔, mỗi file > 1 triệu dòng ✔, có file > 10 triệu dòng ✔.
Dữ liệu của các file liên kết với nhau bằng khóa ngoại nên nạp vào **6 bảng có quan hệ**.

Sinh lại: `python src/generate_data.py` (cố định `--seed` nên cho ra cùng dữ liệu).
Bản nhỏ để thử: `python src/generate_data.py --scale 0.05`.

## 2. Các dataset **thật** phù hợp (bạn nên tải để nộp bản thật)

Số dòng dưới đây là **ước lượng theo trí nhớ/tài liệu công bố, mình chưa kiểm tra** – sau khi tải hãy chạy
`wc -l <file>` để lấy số chính xác và ghi vào report.

| Dataset | Nguồn | Vì sao hợp |
|---|---|---|
| **IMDb Non-Commercial Datasets** (khuyên dùng) | datasets.imdbws.com | Nhiều file TSV, hầu hết > 1 triệu dòng (`title.basics` ~chục triệu, `name.basics` ~chục triệu, `title.principals` hàng chục triệu, `title.akas`, `title.episode`, `title.ratings`). Các file liên kết qua `tconst`/`nconst` → thiết kế nhiều bảng tự nhiên. Chỉ dùng phi thương mại. |
| **NYC TLC Trip Record Data** | nyc.gov → TLC Trip Record Data | Mỗi tháng một file (Parquet; bản cũ có CSV), mỗi file vài triệu dòng, cả năm > 30 triệu dòng. Rất hợp cho yêu cầu "> 10 triệu dòng". |
| **MovieLens 25M** | grouplens.org/datasets/movielens | `ratings.csv` ~25 triệu, `genome-scores.csv` ~15 triệu, `tags.csv` ~1 triệu; nhưng `movies.csv`, `links.csv` chỉ vài chục nghìn dòng nên **không phải file nào cũng > 1 triệu**. |
| **Amazon Reviews 2023** | amazon-reviews-2023.github.io | Mỗi danh mục một file JSONL, nhiều file > 1 triệu dòng. |
| **Wikipedia Clickstream / Pageviews** | dumps.wikimedia.org | TSV hàng chục triệu dòng mỗi tháng. |

### Cách thay dữ liệu thật vào bộ script
1. Đặt file vào `data/` (hoặc đặt biến môi trường `DATA_DIR`). File Parquet: đổi sang CSV bằng
   `duckdb -c "COPY (SELECT * FROM 'x.parquet') TO 'x.csv' (HEADER, DELIMITER ',')"`.
2. Sửa `sql/01_create_tables.sql` và `sql/02_constraints.sql` cho đúng cột/khóa của dữ liệu.
3. Sửa danh sách `TABLES` trong `src/common.py` (tên bảng, tên file, cột và hàm chuyển kiểu).
   File TSV: thêm tham số `delimiter` cho `csv.reader` (Cách 1) và `DELIMITER E'\t'` cho lệnh COPY (Cách 2).
4. Chạy lại `run_benchmark.sh`.

## 3. Bộ dữ liệu theo schema IMDb (cho bài tối ưu query)

IMDb **thật** vẫn không tải được trong môi trường làm bài (host bị chặn, đã kiểm tra lại). `src/generate_imdb_like.py` sinh dữ liệu **giả lập**
đúng schema và định dạng file IMDb (TSV.gz, `\N` cho NULL, dòng tiêu đề, `tconst` dạng `tt0000001`):

| File | Số dòng | Kích thước nén |
|---|---:|---:|
| `title.basics.tsv.gz`  | 10.000.000 | 199,8 MiB |
| `title.ratings.tsv.gz` |  1.687.555 |   9,4 MiB |
| `title.episode.tsv.gz` |  7.525.359 |  65,4 MiB |
| **Tổng** | **19.212.914** | ~275 MiB |

Loader hỗ trợ TSV.gz cho cả hai cách nạp (`DATASET=imdb`) và đã được kiểm thử so từng ô với file gốc (`src/test_imdb_roundtrip.py`),
gồm cả tiêu đề chứa `"`, `\` và chuỗi `\N` nằm giữa nội dung. Mới thử trên dữ liệu giả lập; **chưa thử với file IMDb thật**.
