# Dataset: IMDb Non-Commercial Datasets (dữ liệu thật trên SQLite)

## 1. Bộ dữ liệu đang dùng trong `data/imdb/`

Nguồn chính thức: <https://datasets.imdbws.com/> (IMDb Non-Commercial Datasets, định dạng TSV nén `.tsv.gz`, phân tách bằng TAB, dòng đầu là tiêu đề, giá trị thiếu là `\N`).

Ba file cốt lõi đã tải về trong `data/imdb/`:

| File | Bảng SQLite | Số dòng | Kích thước `.tsv.gz` | Ghi chú |
|---|---|---:|---:|---|
| `title.basics.tsv.gz` | `title_basics` | **13.018.502** | 220,6 MiB | **> 10 triệu dòng**; thông tin phim, series, short, năm phát hành, thời lượng, thể loại |
| `title.ratings.tsv.gz` | `title_ratings` | **1.738.171** | 8,4 MiB | **> 1 triệu dòng**; điểm trung bình và `numVotes` |
| `title.akas.tsv.gz` | `title_akas` | **> 45.000.000** | 501,5 MiB | **> 10 triệu dòng**; tên gọi theo vùng/ngôn ngữ (`titleId`, `ordering`, `region`, …) |
| **Tổng (3 bảng mặc định)** | | **> 60 triệu dòng** | ~730,5 MiB | Đáp ứng: nhiều file ✔, mỗi file > 1 triệu dòng ✔, có file > 10 triệu dòng ✔ |

Các bảng mở rộng khác (`name.basics.tsv.gz`, `title.episode.tsv.gz`, `title.crew.tsv.gz`, `title.principals.tsv.gz`) được cấu hình `optional=True` trong `src/imdb_tables.py`. Nếu muốn tải đầy đủ tất cả 7 file:

```bash
python src/download_imdb.py --all
```

## 2. Xử lý đặc thù của file IMDb thật khi nạp vào SQLite

- Trong tiêu đề phim (`primaryTitle`, `originalTitle`, `title`) có chứa dấu nháy kép `"` và dấu gạch chéo ngược `\` bình thường, không theo quy tắc escape CSV.
- Vì vậy:
  - **Cách 1 (`load_method1_insert.py`)**: dùng `csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)` với `csv.field_size_limit(10 * 1024 * 1024)`, chuyển `\N` → `None` và nạp bằng `conn.executemany(...)`.
  - **Cách 2 (`load_method2_copy.py`)**: dùng `sqlite3` CLI ở chế độ `.mode ascii` + `.separator "\t" "\n"` + `.import` vào bảng tạm `_stage`, sau đó `INSERT INTO ... SELECT ... NULLIF(col, '\N')` để giữ nguyên dấu `"`/`\` và chuyển đúng `\N` → `NULL`.
