# Tối ưu truy vấn: cùng output, khác hiệu năng nhờ cách viết WHERE / GROUP BY / HAVING

Bộ dữ liệu: **schema và định dạng IMDb** (bảng `title_basics`, `title_ratings`, `title_episode`) trên PostgreSQL 16.

> ## ⚠ Đọc trước: dữ liệu KHÔNG phải IMDb thật
> Môi trường mình dùng để làm bài chặn `datasets.imdbws.com` (và mọi nguồn dữ liệu công khai khác; đã kiểm tra lại, proxy trả 403),
> nên **mình không có file IMDb thật**. Mình đã sinh bộ dữ liệu **giả lập có cùng schema, cùng định dạng file (TSV.gz, `\N`, `tt0000001`…)
> và quy mô tương đương** bằng `src/generate_imdb_like.py`: 10 triệu `title_basics`, 1,69 triệu `title_ratings`, 7,5 triệu `title_episode`
> (tổng 19,2 triệu dòng). Phân phối (tỉ lệ tập phim, độ lệch số phiếu bầu, số tập mỗi series…) được mô phỏng **xấp xỉ**, không phải số liệu
> thật của IMDb.
>
> **Hệ quả:** các *cơ chế* tối ưu (index có dùng được không, lọc sớm hay muộn, tràn bộ nhớ…) áp dụng cho dữ liệu thật y như vậy,
> nhưng các **con số thời gian và tỉ lệ cụ thể sẽ khác** trên IMDb thật, đặc biệt những cặp phụ thuộc độ chọn lọc (W2, W3, H1, H2).
> Cách chạy lại trên dữ liệu thật: mục 8. Khi nộp bài, bạn nên chạy lại trên IMDb thật và thay số vào bảng ở mục 3.

## 1. Tóm tắt

Với mỗi mệnh đề mình tìm các cặp câu query **chỉ khác nhau ở mệnh đề đó**, kiểm tra bằng máy rằng **output giống hệt nhau**, rồi đo thời gian.
Các cặp được sinh từ một khuôn chung có chỗ trống `{X}` (`src/query_pairs.py`) nên không thể có khác biệt nào khác ngoài mệnh đề đang xét.

| Cặp | Mệnh đề | Điều khác nhau | Số dòng output | Chậm | Nhanh | Nhanh hơn |
|---|---|---|---:|---:|---:|---:|
| **W1** | WHERE | `substr(col,1,8) = '…'` so với `col LIKE '…%'` | 2.059 | 714 ms | 3,8 ms | **190×** |
| **W2** | WHERE | `col * 60 >= 10800` so với `col >= 180` | 13.852 | 871 ms | 23,7 ms | **37×** |
| **W3** | WHERE | `col::text = '1994'` so với `col = 1994` | 10 | 430 ms | 23,9 ms | **18×** |
| **G1** | GROUP BY | nhóm theo cả cụm cột so với chỉ khóa chính | 236.452 | 2.999 ms | 2.911 ms | 1,0× *(đối chứng)* |
| **G2** | GROUP BY | thứ tự cột `(year, type)` so với `(type, year)` khớp index | 1.164 | 622 ms | 412 ms | **1,5×** |
| **G3** | GROUP BY | thứ tự cột không khớp / khớp index, ~1,7 triệu nhóm | 1.706.895 | 5.236 ms | 1.111 ms | **4,7×** |
| **H1** | HAVING | `HAVING max(x) >= 10` so với `WHERE x >= 10` | 65.491 | 636 ms | 100 ms | **6,4×** (xem mục 5) |
| **H2** | HAVING | như H1 nhưng sau JOIN | 66 | 1.980 ms | 17,8 ms | **111×** |
| **H3** | HAVING | `HAVING col = …` so với `WHERE col = …` | 1 | 34 ms | 35 ms | 1,0× *(đối chứng)* |

Số liệu là **trung vị của 5 lần đo** (lần chạy thứ 2 trong 2 lần chạy toàn bộ; xem mục 5 về độ dao động).
Hai cặp **đối chứng (G1, H3) cho kết quả "không khác nhau"**: mình giữ lại vì chúng cũng là điều đáng biết (PostgreSQL tự làm giúp), và
vì giả thuyết ban đầu của mình về G1 là **sai** (mục 4.4).

## 2. Dữ liệu, môi trường, phương pháp

**Bảng (số dòng đã đối chiếu với từng file):**

| Bảng | Dòng | Dung lượng (gồm mọi index) | Ý nghĩa |
|---|---:|---:|---|
| `title_basics` | 10.000.000 | 1865 MB | mỗi tiêu đề: loại, tên, năm, thời lượng, thể loại (PK `tconst`) |
| `title_ratings` | 1.687.555 | 146 MB | điểm và số phiếu của một phần nhỏ tiêu đề (PK + FK → basics) |
| `title_episode` | 7.525.359 | 864 MB | tập phim → series cha, số mùa, số tập (PK + 2 FK → basics) |

**Index dùng chung cho mọi câu** (`sql/imdb/03_indexes.sql`): `primary_title text_pattern_ops`, `runtime_minutes`, `start_year`,
`(title_type, start_year)`, `parent_tconst`, `season_number`, `(parent_tconst, season_number)`, `num_votes`. Câu "chậm" và câu "nhanh" chạy trên **cùng** bộ index,
nên chênh lệch chỉ đến từ cách viết.

**Môi trường:** PostgreSQL 16.15, máy 2 vCPU / 7 GB RAM, `work_mem=4MB` (mặc định), `shared_buffers=1GB`, `max_parallel_workers_per_gather=2`,
`random_page_cost=4`; tất cả giữ mặc định, không tinh chỉnh để thiên vị bên nào. Sau khi nạp đã chạy `VACUUM ANALYZE`.

**Phương pháp đo** (`src/query_bench.py`):
1. Chạy cả hai câu, so sánh output đầy đủ dưới dạng đa tập hợp (không phụ thuộc thứ tự dòng). Cả 9 cặp đều **giống hệt**.
2. Đo thời gian phía client (gồm thực thi + nhận kết quả), 5 lần, **xen kẽ** chậm/nhanh để công bằng về cache; báo cáo trung vị. Dữ liệu ở trạng thái "nóng" (đã nằm trong bộ nhớ đệm).
3. Lấy `EXPLAIN (ANALYZE, BUFFERS)` để chỉ ra *vì sao* khác nhau (kế hoạch trích ở mục 4; đầy đủ trong `results/imdb/query_bench.json`).

Chạy tay từng câu: `sql/imdb/04_query_pairs.sql` (18 câu).

## 3. Ba nguyên tắc rút ra

1. **WHERE: giữ cột "trần" ở một vế** (sargable). Bọc cột trong hàm, phép tính hoặc ép kiểu thì index không dùng được (W1, W2, W3).
2. **HAVING: chỉ dùng cho điều kiện thật sự cần hàm tổng hợp.** Điều kiện lọc được từng dòng thì đặt ở WHERE để lọc *trước* khi gom nhóm (H1, H2). Điều kiện trên cột nhóm thì PostgreSQL tự chuyển giúp (H3).
3. **GROUP BY: khớp thứ tự cột với index** để gom tuần tự thay vì băm/sắp xếp, nhất là khi có nhiều nhóm và `work_mem` nhỏ (G2, G3). Đừng tốn công "tối ưu" những thứ planner đã tự làm (G1).

## 4. Từng cặp query

### 4.1 WHERE

**W1 – tiền tố chuỗi (190×).** Cùng lấy các tiêu đề bắt đầu bằng `The Kalo` (2.059 dòng).
```sql
-- CHẬM                                          -- NHANH
SELECT tconst, primary_title, start_year          SELECT tconst, primary_title, start_year
FROM title_basics                                 FROM title_basics
WHERE substr(primary_title, 1, 8) = 'The Kalo';   WHERE primary_title LIKE 'The Kalo%';
```
- Chậm: `Parallel Seq Scan` đọc hết 10 triệu dòng, `Rows Removed by Filter: 3.332.647` mỗi worker.
- Nhanh: `Index Scan using idx_basics_title`, `Index Cond: (primary_title ~>=~ 'The Kalo' AND primary_title ~<~ 'The Kalp')`, thực thi 2 ms.
- Vì sao: hàm bọc quanh cột che mất cột khỏi index; `LIKE 'tiền_tố%'` được dịch thành một khoảng giá trị.
- **Bẫy mình đã gặp khi làm:** ban đầu index tạo bằng B-tree thường và câu `LIKE` vẫn quét tuần tự (415 ms), vì CSDL dùng collation `C.UTF-8` chứ không phải `C` thuần.
  Với mọi collation khác `C`, index phải khai báo `text_pattern_ops` thì `LIKE 'tiền_tố%'` mới dùng được index.

**W2 – phép tính trên cột (37×).** Phim dài từ 180 phút (13.852 dòng, 0,14% bảng).
```sql
WHERE runtime_minutes * 60 >= 10800     -- CHẬM          WHERE runtime_minutes >= 180   -- NHANH
```
- Chậm: `Seq Scan`, `Filter: ((runtime_minutes * 60) >= 10800)`, loại 9.986.148 dòng.
- Nhanh: `Bitmap Index Scan on idx_basics_runtime` → `Bitmap Heap Scan`, 17 ms.
- Hai điều kiện tương đương với số nguyên (cả hai đều loại NULL). Hãy chuyển phép tính sang vế hằng số.

**W3 – ép kiểu cột (18×).** Đếm tiêu đề theo loại trong năm 1994 (150.283 dòng, 10 nhóm).
```sql
WHERE start_year::text = '1994'     -- CHẬM          WHERE start_year = 1994   -- NHANH
```
- Chậm: `Filter: ((start_year)::text = '1994')`, đọc hết ~10 triệu mục index rồi loại bỏ (`Rows Removed by Filter: 3.283.239` mỗi worker).
- Nhanh: `Index Cond: (start_year = 1994)`, chỉ đọc phần cần thiết (~33 ms theo EXPLAIN).
- Lỗi này hay gặp khi lẫn kiểu số/chuỗi. Viết hằng số đúng kiểu cột.
- Lưu ý: ở cặp này cả hai kế hoạch đều dùng `idx_basics_type_year` (index-only scan); điểm khác biệt là điều kiện được *đẩy vào index* hay chỉ *lọc sau khi đọc*.

### 4.2 GROUP BY

**G1 – ĐỐI CHỨNG: nhóm theo cả cụm cột (1,0×, không khác).**
```sql
GROUP BY s.tconst, s.primary_title, s.original_title, s.genres   -- "chậm" (dự đoán)
GROUP BY s.tconst                                                 -- "nhanh" (dự đoán)
```
- **Giả thuyết ban đầu của mình là khóa nhóm rộng hơn sẽ chậm hơn, và đo cho thấy giả thuyết sai.** Hai kế hoạch giống hệt nhau, cùng `Group Key: s.tconst`:
  từ PostgreSQL 9.6, planner tự bỏ các cột phụ thuộc hàm vào khóa chính ra khỏi `GROUP BY`. Thời gian 2.999 ms so với 2.911 ms nằm trong dao động đo.
- Bài học: đừng "tối ưu" thủ công những gì planner đã làm; hãy đo bằng `EXPLAIN`.

**G2 – thứ tự cột khớp index (1,5×).**
```sql
GROUP BY start_year, title_type     -- CHẬM          GROUP BY title_type, start_year   -- NHANH (khớp index)
```
- Cả hai quét index-only trên `idx_basics_type_year`. Nhanh: gom nhóm tuần tự ngay trên thứ tự có sẵn của index. Chậm: kế hoạch phải thêm bước `Sort` theo `(start_year, title_type)`.
- Chênh lệch khiêm tốn vì chỉ có 1.164 nhóm nên bước thêm vào rẻ. Hiệu ứng lớn hơn khi nhiều nhóm: G3.

**G3 – nhiều nhóm, thứ tự khớp index (4,7×).** Nhóm 7,5 triệu tập phim theo `(parent_tconst, season_number)` → ~1,7 triệu nhóm. Câu truy vấn được bọc `count(*)` ngoài cùng ở cả hai câu để không tính thời gian truyền 1,7 triệu dòng; output đầy đủ vẫn được so sánh riêng.
```sql
GROUP BY season_number, parent_tconst     -- CHẬM          GROUP BY parent_tconst, season_number   -- NHANH (khớp idx_episode_parent_season)
```
- Chậm: băm chia `Batches: 17` và **tràn ra đĩa** (`Disk Usage` ~80 MB mỗi worker vì `work_mem` chỉ 4 MB), cộng bước sắp xếp `external merge` (`Disk: 37 MB`).
- Nhanh: `Index Only Scan using idx_episode_parent_season` + `GroupAggregate`, **không tốn bộ nhớ đáng kể và không tràn đĩa**, dữ liệu ra đã có thứ tự.

### 4.3 HAVING

**H1 – điều kiện đáng ra ở WHERE (6,4×).** Các series có ít nhất một tập thuộc mùa ≥ 10 (65.491 series).
```sql
SELECT parent_tconst FROM title_episode
GROUP BY parent_tconst HAVING max(season_number) >= 10;     -- CHẬM
SELECT parent_tconst FROM title_episode
WHERE season_number >= 10 GROUP BY parent_tconst;           -- NHANH
```
- Vì chỉ chọn `parent_tconst`, "tồn tại tập có mùa ≥ 10" tương đương với việc lọc từng dòng ngay từ đầu. Output giống hệt (65.491 dòng).
- Chậm: phải quét **toàn bộ 7,5 triệu mục index** và gom nhóm rồi mới loại (`Filter: (max(season_number) >= 10)`, `Rows Removed by Filter: 170.961`).
- Nhanh: `Bitmap Index Scan on idx_episode_season` chỉ lấy 79.591 dòng rồi gom nhóm.
- ⚠ Cải thiện 6,4× là khi có index `(parent_tconst, season_number)` giúp câu chậm quét index-only. **Nếu không có index đó, câu chậm tốn 3.291 ms và nhanh hơn 23,8×** (mục 5).
- Lưu ý khi áp dụng: chỉ viết lại được khi **select không dùng kết quả tổng hợp trên các dòng bị loại** (vd. `count(*)` trong select sẽ đổi giá trị nếu lọc trước).

**H2 – như H1 nhưng sau JOIN (111×).** Các năm có ít nhất một tiêu đề được bầu chọn ≥ 500.000 phiếu (66 năm).
```sql
SELECT b.start_year FROM title_ratings r JOIN title_basics b ON b.tconst = r.tconst
GROUP BY b.start_year HAVING max(r.num_votes) >= 500000;    -- CHẬM
SELECT b.start_year FROM title_ratings r JOIN title_basics b ON b.tconst = r.tconst
WHERE r.num_votes >= 500000 GROUP BY b.start_year;          -- NHANH
```
- Chậm: `Parallel Hash Join` giữa **10 triệu** dòng `title_basics` và **1,69 triệu** dòng `title_ratings`, gom nhóm, rồi `Filter: (max(r.num_votes) >= 500000)` loại bỏ gần hết (chỉ 56 nhóm bị loại).
- Nhanh: `Bitmap Index Scan on idx_ratings_votes` lấy đúng 183 dòng, rồi `Nested Loop` tra khóa chính `title_basics_pkey` 183 lần. Lọc càng sớm thì lượng dữ liệu đi vào JOIN và GROUP BY càng nhỏ.
- Độ chọn lọc cao (183/1,69 triệu dòng) nên tỉ lệ cải thiện rất lớn; với điều kiện ít chọn lọc hơn tỉ lệ sẽ nhỏ hơn.

**H3 – ĐỐI CHỨNG: HAVING trên cột nhóm (1,0×, không khác).**
```sql
GROUP BY title_type HAVING title_type = 'movie'     -- vs     WHERE title_type = 'movie' GROUP BY title_type
```
- Cả hai kế hoạch có cùng `Index Cond: (title_type = 'movie')`: planner tự chuyển điều kiện HAVING không chứa hàm tổng hợp xuống WHERE. Đây là hành vi của PostgreSQL; **một số hệ khác không làm vậy**, nên viết điều kiện ở WHERE vẫn là thói quen tốt.

## 5. Độ tin cậy, độ nhạy và hạn chế

**Dao động giữa hai lần chạy toàn bộ** (mỗi lần 5 phép đo/câu, tỉ lệ nhanh hơn):

| Cặp | W1 | W2 | W3 | G1 | G2 | G3 | H1 | H2 | H3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Lần 1 | 226× | 36,8× | 18,7× | 1,0× | 1,5× | 4,6× | 6,5× | 110× | 1,0× |
| Lần 2 | 190× | 36,8× | 18,0× | 1,0× | 1,5× | 4,7× | 6,4× | 111× | 1,0× |

Hầu hết ổn định trong ±5%. **W1 dao động nhất (190–226×)** vì câu nhanh chỉ mất ~3–4 ms nên một chút nhiễu đổi tỉ lệ nhiều; hãy đọc W1 là "vài trăm lần" chứ không phải một con số chính xác.

**Độ nhạy theo bộ index (H1):** khi bỏ index `(parent_tconst, season_number)`, câu HAVING chậm tăng từ 636 ms lên **3.291 ms**, tỉ lệ cải thiện đổi từ 6,4× lên 23,8×
(`results/imdb/sensitivity_H1_without_composite_index.json`). Nghĩa là **mức cải thiện phụ thuộc vào index sẵn có**, không phải hằng số của cách viết.

**Hạn chế:**
- **Dữ liệu giả lập** (đã nêu ở đầu). Đặc biệt độ chọn lọc của các điều kiện (W2, W3, H1, H2) phụ thuộc phân phối thật.
- **Phụ thuộc độ chọn lọc:** tối ưu "sargable" chỉ có lợi khi điều kiện chọn lọc cao. Nếu điều kiện khớp phần lớn bảng, planner dùng quét tuần tự cho cả hai câu và không có khác biệt (mình chưa đo trường hợp này).
- Mỗi cặp chỉ **một giá trị tham số**; chưa quét nhiều giá trị.
- Chỉ **PostgreSQL 16**, mặc định `work_mem` 4 MB (G3 bị tràn đĩa phần vì vậy; tăng `work_mem` sẽ làm câu chậm của G3 bớt tệ). Chưa đo MySQL.
- Máy 2 vCPU, dữ liệu ở trạng thái cache nóng; JIT và song song hóa của PostgreSQL bật mặc định nên có ảnh hưởng đến cả hai câu.
- Thời gian trong `EXPLAIN ANALYZE` cao hơn thời gian đo ngoài (do chi phí đo từng node); bảng ở mục 1 dùng **thời gian đo phía client**.

## 6. Checklist tối ưu rút ra

- Cột có index không đứng trong hàm / phép tính / ép kiểu ở `WHERE`. Viết lại: hằng số ở vế phải, đúng kiểu của cột.
- `LIKE 'abc%'` cần index `text_pattern_ops` nếu collation không phải `C`; `LIKE '%abc'` hay `'%abc%'` không dùng được B-tree.
- Điều kiện lọc từng dòng đặt ở `WHERE`; `HAVING` dành cho điều kiện trên hàm tổng hợp.
- Khi nhiều nhóm: đặt cột `GROUP BY` theo thứ tự index có sẵn để tránh băm/sắp xếp tràn đĩa.
- Luôn kiểm chứng bằng `EXPLAIN (ANALYZE, BUFFERS)` và so output; đừng tin trực giác (G1 là ví dụ).

## 7. Cấu trúc liên quan

```
src/generate_imdb_like.py   sinh dữ liệu giả lập đúng định dạng IMDb (bỏ qua nếu có file thật)
src/imdb_tables.py          ánh xạ cột file IMDb -> bảng
src/load_method{1,2}_*.py   hai cách nạp (hỗ trợ TSV.gz)         DATASET=imdb ...
src/test_imdb_roundtrip.py  so từng ô DB với file gốc
src/query_pairs.py          định nghĩa 9 cặp query (khuôn + mệnh đề)
src/query_bench.py          kiểm tra output + đo + EXPLAIN
sql/imdb/01..03_*.sql       DDL, khóa, index
sql/imdb/04_query_pairs.sql 18 câu query để chạy tay
results/imdb/               query_bench.{json,md}, query_bench_run1.json, sensitivity_H1_*.json
```

## 8. Chạy lại (kể cả trên IMDb thật)

```bash
export DATASET=imdb DATABASE_URL="postgresql://postgres:matkhau@localhost:5432/bigdata"

# A) Dữ liệu IMDb THẬT: tải về data/imdb/ (xem https://datasets.imdbws.com), cần 3 file:
#    title.basics.tsv.gz  title.ratings.tsv.gz  title.episode.tsv.gz   (name.basics.tsv.gz tùy chọn)
# B) Hoặc dữ liệu giả lập:
python src/generate_imdb_like.py                       # ~1 phút, ~275 MB nén

python src/load_method2_copy.py --schema imdb --defer-constraints --tables title_basics title_ratings title_episode
psql -d bigdata -c "SET search_path TO imdb" -c "SET maintenance_work_mem='1GB'" -f sql/imdb/03_indexes.sql \
     -c "VACUUM (ANALYZE) title_basics" -c "VACUUM (ANALYZE) title_ratings" -c "VACUUM (ANALYZE) title_episode"
python src/query_bench.py --runs 5                     # in bảng kết quả, ghi results/imdb/
```
Với IMDb thật hãy dùng `psql` để xem lại độ chọn lọc của các tham số (`'The Kalo'`, `>= 180`, `1994`, `>= 500000`, `>= 10` là chọn theo dữ liệu giả lập) và
chỉnh trong `src/query_pairs.py` nếu cần sao cho mỗi điều kiện vẫn chọn lọc (khớp dưới ~1% dòng). Trên dữ liệu thật, hai loader chưa được thử với file IMDb thật (chỉ thử với dữ liệu giả lập cùng định dạng);
nếu một cột số chứa giá trị lạ, lỗi sẽ báo rõ dòng/cột lúc nạp. Khi đó đổi kiểu cột đó sang `text` trong `sql/imdb/01_create_tables.sql` và `src/imdb_tables.py`.
