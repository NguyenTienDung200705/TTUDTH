# Tối ưu truy vấn trên SQLite: cùng output, khác hiệu năng nhờ WHERE / GROUP BY / HAVING

Bộ dữ liệu: **IMDb Non-Commercial Datasets thật** (<https://datasets.imdbws.com/>) nạp vào **SQLite** (`data/db/imdb.db`, tổng **75.524.364 dòng**, dung lượng **5776,4 MB**):

- `title_basics`: **13.018.502 dòng**
- `title_ratings`: **1.738.171 dòng**
- `title_akas`: **60.767.691 dòng**

## 1. Kết quả đo thực tế (trung vị 3 lần chạy, kiểm tra output giống hệt 100%)

Nguồn số liệu: [`results/imdb/query_bench.md`](../results/imdb/query_bench.md) và [`results/imdb/query_bench.json`](../results/imdb/query_bench.json).

| Cặp | Mệnh đề | Điều khác nhau | Output | Số dòng | Chậm (ms) | Nhanh (ms) | Nhanh hơn |
|---|---|---|---|---:|---:|---:|---:|
| **W1** | `WHERE` | `substr(primary_title, 1, 8) = 'Star War'` vs `primary_title LIKE 'Star War%'` | giống hệt | 3.287 | 5.013 | 55 | **91,9×** |
| **W2** | `WHERE` | `runtime_minutes * 60 >= 10800` vs `runtime_minutes >= 180` | giống hệt | 65.350 | 3.726 | 344 | **10,8×** |
| **W3** | `WHERE` | `CAST(start_year AS TEXT) = '1994'` vs `start_year = 1994` | giống hệt | 10 | 1.046 | 9 | **120,6×** |
| **G1** *(đối chứng)* | `GROUP BY` | `GROUP BY b.tconst, b.primary_title, ...` vs `GROUP BY b.tconst` | giống hệt | 75.496 | 637 | 454 | **1,4×** |
| **G2** | `GROUP BY` | `GROUP BY start_year, title_type` vs `GROUP BY title_type, start_year` | giống hệt | 1.034 | 738 | 733 | **1,0×** |
| **G3** | `GROUP BY` | `GROUP BY region, title_id` vs `GROUP BY title_id, region` (`title_id < 'tt0500000'`) | giống hệt | 1 *(bọc count)* | 1.251 | 1.423 | **0,9×** |
| **H1** | `HAVING` | `GROUP BY title_id HAVING max(ordering) >= 30` vs `WHERE ordering >= 30 GROUP BY title_id` | giống hệt | 23.966 | 6.478 | 2.063 | **3,1×** |
| **H2** | `HAVING` | `GROUP BY b.start_year HAVING max(r.num_votes) >= 500000` vs `WHERE r.num_votes >= 500000 GROUP BY b.start_year` | giống hệt | 63 | 2.488 | 7 | **336,1×** |
| **H3** *(đối chứng)* | `HAVING` | `GROUP BY title_type HAVING title_type = 'movie'` vs `WHERE title_type = 'movie' GROUP BY title_type` | giống hệt | 1 | 38 | 40 | **1,0×** |

## 2. Nhận xét chính từ kết quả đo

1. **WHERE (W1: 91,9×, W2: 10,8×, W3: 120,6×):** giữ cột "trần" ở một vế (sargable) giúp SQLite dùng được index (`SEARCH ... USING INDEX`) thay vì quét tuần tự toàn bảng 13 triệu dòng (`SCAN title_basics`).
2. **HAVING (H1: 3,1×, H2: 336,1×, H3: 1,0×):** chuyển điều kiện lọc từng dòng từ `HAVING` xuống `WHERE` giúp lọc sớm trước khi `JOIN`/`GROUP BY` (đặc biệt `H2` chỉ lấy 435 dòng từ `title_ratings` qua `idx_ratings_votes` trước khi `JOIN` 13 triệu dòng `title_basics`, nhanh hơn **336,1×**). Riêng `H3` (không chứa hàm tổng hợp) được SQLite tối ưu tương đương nhau (`1,0×`).
3. **GROUP BY (G1: 1,4×, G2: 1,0×, G3: 0,9×):** trên SQLite khi quét covering index kích thước vừa, chi phí gom nhóm và truyền kết quả gần tương đương nhau; riêng `G1` nhóm ít cột hơn (`GROUP BY b.tconst`) giảm chi phí hash/so sánh cột chuỗi khi `JOIN` nên nhanh hơn nhẹ (**1,4×**).

## 3. Chạy lại

```powershell
python src/load_method2_copy.py --schema imdb --defer-constraints
python src/query_bench.py --runs 3
```
File SQL chạy tay: [`sql/imdb/04_query_pairs.sql`](../sql/imdb/04_query_pairs.sql).
