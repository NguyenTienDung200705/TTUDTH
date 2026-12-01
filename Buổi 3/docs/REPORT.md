# Report: Nạp dữ liệu lớn (22,8 triệu dòng) vào PostgreSQL bằng Python – so sánh hai cách

Sinh viên: Dũng – 23001585 – ĐH Khoa học Tự nhiên, ĐHQGHN

## 1. Tóm tắt

Mình nạp **6 file CSV (22,8 triệu dòng, mỗi file > 1 triệu dòng, trong đó `events` có 12 triệu dòng)** vào
**6 bảng có khóa chính, khóa ngoại, UNIQUE, CHECK và index** trong PostgreSQL 16, bằng hai cách:

| | Cách 1 | Cách 2 |
|---|---|---|
| Tên | **INSERT theo lô** từ Python | **COPY** (bulk load) |
| Ý tưởng | Python đọc CSV, chuyển kiểu từng dòng, `executemany(INSERT …)`, COMMIT mỗi lô | Python chỉ đẩy luồng byte của file vào `COPY … FROM STDIN`; PostgreSQL tự phân tích |

Kết quả chính (một lần chạy mỗi cấu hình, xem mục 6 về độ tin cậy):

| Cấu hình | Tổng thời gian | Thông lượng |
|---|---:|---:|
| Cách 1 – INSERT, khóa/index tạo **trước** khi nạp | 372,9 s | 61 nghìn dòng/s |
| Cách 1 – INSERT, khóa/index tạo **sau** khi nạp | 357,7 s | 64 nghìn dòng/s |
| Cách 2 – COPY, khóa/index tạo **trước** khi nạp | 198,0 s | 115 nghìn dòng/s |
| Cách 2 – COPY, khóa/index tạo **sau** khi nạp | **45,3 s** | **503 nghìn dòng/s** |

- Cùng điều kiện (khóa tạo trước): COPY nhanh hơn INSERT khoảng **1,9×**.
- Cùng điều kiện (khóa tạo sau): COPY nhanh hơn khoảng **7,9×**; nếu chỉ tính phần nạp vào bảng trần thì **~20×** (16,7 s so với 332,5 s).
- **Thời điểm tạo khóa/index quan trọng không kém việc chọn cách nạp**: với COPY, tạo khóa sau giúp nhanh hơn **4,4×**.
- Cả ba schema nạp xong có **số dòng và checksum giống hệt nhau** và khớp từng file CSV (`results/verify.log`).

> **Lưu ý về dữ liệu:** dữ liệu là **tổng hợp (do `generate_data.py` sinh)**, không phải dữ liệu công khai thật, vì môi trường
> làm bài chặn việc tải từ các nguồn như GroupLens/IMDb/NYC TLC. Chi tiết và danh sách dataset thật nên dùng xem `DATASETS.md`.

## 2. Môi trường thí nghiệm

| Mục | Giá trị |
|---|---|
| Máy | Linux (Ubuntu 24.04) trong container đám mây, 2 vCPU, 7 GB RAM, đĩa ảo |
| CSDL | PostgreSQL 16.15, cài trên **cùng máy** với script (kết nối qua loopback 127.0.0.1) |
| Cấu hình PostgreSQL | `shared_buffers=1GB`, `max_wal_size=4GB`, `checkpoint_timeout=15min`, `maintenance_work_mem=512MB`; **giữ nguyên** `fsync=on`, `synchronous_commit=on` (không "gian lận" độ bền) |
| Python | 3.13, `psycopg` 3.3.9 (binary) |
| Bảng | thường (logged), không UNLOGGED |

Hai cách dùng **cùng** schema, **cùng** file CSV, **cùng** khung đo thời gian (`src/common.py`); chỉ hàm nạp khác nhau.

## 3. Dữ liệu và schema

6 file CSV → 6 bảng (mỗi file ứng với một bảng; dữ liệu của các file liên kết nhau qua khóa ngoại):

```
customers (1,2 triệu) ──< orders (2 triệu) ──< order_items (5 triệu) >── products (1,1 triệu)
     │                                                                       │
     └────────────────────────< reviews (1,5 triệu) >────────────────────────┘
customers ──< events (12 triệu)   -- bảng log, cố ý không có khóa ngoại
```

- Ràng buộc: 6 PRIMARY KEY, 1 UNIQUE (`customers.email`), 3 CHECK, 5 FOREIGN KEY, 5 index phụ (`sql/02_constraints.sql`).
- Có NULL thật: `reviews.comment` (~25%), `events.product_id` (sự kiện `login`) – dùng để kiểm tra hai cách xử lý NULL giống nhau.
- `events` không có khóa ngoại vì đây là kiểu bảng log chỉ ghi thêm; việc này làm nó nạp nhanh hơn `order_items` (có 2 FK).

## 4. Hướng dẫn chạy lại

### 4.1 Chuẩn bị
```bash
# 1) PostgreSQL 16 (Ubuntu/Debian). Windows: trình cài EDB; macOS: brew install postgresql@16; hoặc Docker (4.4)
sudo apt install postgresql postgresql-contrib
sudo -u postgres createdb bigdata

# 2) Python
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3) Chuỗi kết nối (mặc định host=127.0.0.1 port=5433 dbname=bigdata user=postgres)
export DATABASE_URL="postgresql://postgres:matkhau@localhost:5432/bigdata"
```

### 4.2 Sinh dữ liệu, nạp, kiểm chứng
```bash
python src/generate_data.py                 # ~32 giây, ~0,9 GiB; thử nhanh: --scale 0.05

# Hai cách nạp (chạy riêng từng cách):
python src/load_method1_insert.py --schema m1                        # Cách 1
python src/load_method2_copy.py   --schema m2                        # Cách 2
python src/load_method2_copy.py   --schema m3 --defer-constraints    # Cách 2, tạo khóa sau
python src/load_method1_insert.py --schema m4 --defer-constraints    # Cách 1, tạo khóa sau

python src/verify.py m1 m2 m3 m4            # so số dòng + checksum với CSV và giữa các schema
python src/summarize.py                     # in bảng kết quả từ results/*.json
./run_benchmark.sh                          # chạy toàn bộ benchmark chính theo thứ tự
```
Mỗi lần chạy tạo lại schema từ đầu (`DROP SCHEMA … CASCADE`) và ghi `results/<tên>.json`.

### 4.3 Hai cách nạp trong thực tế

**Cách 1 – INSERT theo lô** (`src/load_method1_insert.py`):
```python
sql = "INSERT INTO events (event_id, customer_id, ...) VALUES (%s, %s, ...)"
for row in csv.reader(f):
    batch.append(tuple(conv(v) for conv, v in zip(convs, row)))   # chuyển kiểu trong Python
    if len(batch) >= batch_size:
        cur.executemany(sql, batch)                               # psycopg 3 gửi theo pipeline
        conn.commit()                                             # một COMMIT mỗi lô
        batch.clear()
```
**Cách 2 – COPY** (`src/load_method2_copy.py`):
```python
with open(path, "rb") as f, conn.cursor() as cur:
    with cur.copy("COPY events (...) FROM STDIN WITH (FORMAT csv, HEADER true)") as cp:
        while chunk := f.read(1 << 20):       # đẩy từng khối 1 MB, bộ nhớ không đổi
            cp.write(chunk)
conn.commit()                                  # một giao dịch cho cả bảng
```
Tương đương trên MySQL: Cách 1 dùng `mysql-connector`/`PyMySQL` + `executemany`; Cách 2 dùng
`LOAD DATA LOCAL INFILE 'file.csv' INTO TABLE t FIELDS TERMINATED BY ',' IGNORE 1 LINES`.
(Bài này mình chỉ đo trên PostgreSQL, **chưa đo MySQL**.)

### 4.4 Dùng Docker thay vì cài PostgreSQL
```bash
docker run -d --name pg -e POSTGRES_PASSWORD=secret -e POSTGRES_DB=bigdata -p 5432:5432 postgres:16
export DATABASE_URL="postgresql://postgres:secret@localhost:5432/bigdata"
```

## 5. Kết quả chi tiết

### 5.1 Thời gian từng bảng (giây)

| Bảng | Số dòng | Cách 1, khóa TRƯỚC | Cách 1, khóa SAU | Cách 2, khóa TRƯỚC | Cách 2, khóa SAU |
|---|---:|---:|---:|---:|---:|
| customers | 1.200.000 | 12,2 | 16,8 | 4,1 | 1,1 |
| products | 1.100.000 | 11,0 | 17,7 | 1,5 | 0,9 |
| orders | 2.000.000 | 36,5 | 28,3 | 19,6 | 1,1 |
| order_items | 5.000.000 | 127,2 | 75,9 | 87,5 | 3,1 |
| reviews | 1.500.000 | 44,7 | 23,1 | 25,6 | 1,1 |
| events | 12.000.000 | 141,2 | 170,6 | 59,6 | 9,5 |

### 5.2 Tổng kết

| Cấu hình | Nạp (s) | Tạo khóa/index sau (s) | **Tổng (s)** | Dòng/s | Dung lượng DB |
|---|---:|---:|---:|---:|---:|
| Cách 1, khóa TRƯỚC | 372,9 | – | **372,9** | 61.146 | 2612 MB |
| Cách 1, khóa SAU | 332,5 | 25,2 | **357,7** | 63.737 | 2425 MB |
| Cách 2, khóa TRƯỚC | 198,0 | – | **198,0** | 115.163 | 2613 MB |
| Cách 2, khóa SAU | 16,7 | 28,6 | **45,3** | 502.978 | 2427 MB |

(Cột "Nạp" ở chế độ khóa TRƯỚC đã bao gồm chi phí cập nhật index và kiểm tra khóa ngoại cho từng dòng chèn vào.)

### 5.3 Độ nhạy của Cách 1 theo kích thước lô (bảng `customers`, 20.000 dòng, mỗi lô một COMMIT)

| Kích thước lô | Thời gian (s) | Dòng/s |
|---:|---:|---:|
| 1 (mỗi dòng một COMMIT) | 8,66 | 2.309 |
| 10 | 1,69 | 11.867 |
| 100 | 0,41 | 48.972 |
| 1.000 | 0,29 | 68.934 |
| 10.000 | 0,21 | 94.432 |

Nếu cứ INSERT từng dòng + COMMIT, tốc độ ~2.300 dòng/s; **ngoại suy** (không chạy thật) cho 22,8 triệu dòng sẽ mất
khoảng **2,7 giờ** so với ~6 phút khi gom lô 10.000.

### 5.4 CPU phía Python (`src/measure_cpu.py`, nạp 1 triệu dòng `events`, một lần đo)

| | Thời gian chạy | CPU của tiến trình Python | Python bận |
|---|---:|---:|---:|
| Cách 1 | 16,1 s | **8,4 s** | 52% |
| Cách 2 | 9,0 s | **0,4 s** | 4% |

(Chưa tính CPU của server PostgreSQL.)

## 6. Phân tích

1. **Chi phí lớn nhất của Cách 1 là vòng lặp Python.** Mỗi dòng phải được đọc bởi `csv.reader`, chuyển kiểu, đóng gói và
   serialize qua giao thức; Python bận ~52% thời gian chạy, gấp ~21× CPU so với Cách 2 (8,4 s so với 0,4 s). Nên Cách 1 chạm trần
   khoảng 60–100 nghìn dòng/s, gần như **không đổi dù khóa tạo trước hay sau** (373 s so với 358 s; chênh lệch này nằm trong dao động giữa các lần chạy, xem ghi chú cuối mục).
2. **Với COPY, nút thắt dời sang server.** Python gần như rảnh (4%). Khi bảng trần, PostgreSQL ghi ~1,1–1,8 triệu dòng/s.
   Nhưng khi PK/FK/index đã có sẵn, mỗi dòng phải cập nhật B-tree và kiểm tra khóa ngoại: ở các bảng có khóa ngoại hoặc index lớn
   (`orders`, `order_items`, `reviews`, `events`) tốc độ tụt xuống 57–200 nghìn dòng/s
   (`order_items` có 2 FK + 3 index: 87,5 s so với 3,1 s khi tạo khóa sau, tức **28×**).
3. **Tạo khóa/index sau khi nạp là kỹ thuật hiệu quả nhất trong thí nghiệm:** 16,7 s nạp + 28,6 s dựng khóa/index = 45,3 s, so với 198,0 s.
   PostgreSQL dựng index bằng sắp xếp hàng loạt (nhanh hơn chèn từng khóa) và kiểm tra khóa ngoại bằng một phép join duy nhất thay vì
   truy vấn từng dòng. Bonus: DB nhỏ hơn ~7% (2427 MB so với 2613 MB) vì index dựng một lần gọn hơn index phình dần.
4. **Kích thước lô quyết định hiệu năng của Cách 1:** từ lô 1 lên lô 10.000 tăng ~40× (2,3 nghìn → 94 nghìn dòng/s) vì mỗi COMMIT buộc
   ghi WAL xuống đĩa (`fsync`). Ở lô ≥1.000 hiệu quả tăng chậm lại.
5. **Đánh đổi của "khóa sau":** trong thời gian nạp, CSDL không bảo vệ tính toàn vẹn. Dữ liệu sai (trùng khóa, mồ côi) chỉ bị phát hiện
   **khi dựng ràng buộc** và lúc đó cả `ALTER TABLE` thất bại, phải làm sạch rồi thử lại. Chỉ nên dùng khi nguồn dữ liệu đã đáng tin hoặc đã kiểm tra.

## 7. So sánh ưu – nhược điểm

| | **Cách 1 – INSERT theo lô (Python)** | **Cách 2 – COPY (bulk load)** |
|---|---|---|
| **Tốc độ** | Chậm hơn: ~60–100 nghìn dòng/s | Nhanh hơn: 115 nghìn dòng/s (khóa trước), ~500 nghìn dòng/s tổng (khóa sau); >1 triệu dòng/s trên bảng trần |
| **Tải CPU client** | Cao (Python bận ~52%) | Rất thấp (~4%) |
| **Biến đổi/làm sạch dữ liệu** | ✅ Tự do: sửa, bỏ, tách dòng, gọi API… ngay trong Python | ❌ Hạn chế: chỉ nạp nguyên văn; muốn biến đổi phải nạp vào bảng tạm rồi `INSERT … SELECT` |
| **Xử lý dòng lỗi** | ✅ Có thể bắt lỗi, bỏ qua/ghi log dòng hoặc lô hỏng, nạp tiếp | ❌ Một dòng sai làm **hỏng cả lệnh COPY** (hoàn tác toàn bộ bảng); thông báo lỗi chỉ nêu dòng đầu tiên gặp lỗi (PostgreSQL 17 trở lên có thêm tùy chọn `ON_ERROR` để bỏ qua dòng lỗi) |
| **Tính di động** | ✅ Cùng mô hình `executemany` cho mọi RDBMS (đổi driver, đổi `%s`/`?`) | ❌ Mỗi hệ một lệnh riêng: PostgreSQL `COPY`, MySQL `LOAD DATA`, SQL Server `BULK INSERT`/`bcp`, Oracle `SQL*Loader` |
| **Nguồn dữ liệu** | ✅ Bất kỳ (CSV, JSON, API, Excel, generator) | Chủ yếu file văn bản có định dạng cố định |
| **Tính nguyên tử** | Từng lô (nếu cần cả bảng phải tự gom một giao dịch) | ✅ Cả bảng trong một giao dịch, mặc định |
| **Bộ nhớ** | Theo kích thước lô | ✅ Hằng số (đọc từng khối 1 MB) |
| **Độ phức tạp code** | Nhiều hơn (chuyển kiểu, lô, commit, ngoại lệ) | ✅ Ít hơn (vài dòng) |
| **Quyền hạn** | Chỉ cần quyền INSERT | `COPY FROM STDIN` (client-side) chỉ cần quyền INSERT; `COPY FROM 'file'` phía server cần quyền đặc biệt |
| **Rủi ro vận hành** | Dễ chọn sai lô (lô 1 chậm ~40×) | Dễ quên rằng khóa/index trước khi nạp làm chậm ~4× |

### Khi nào dùng cách nào?
- **Nạp lần đầu / nạp lại khối lượng lớn từ file sạch** → **COPY**, tạo khóa/index sau khi nạp.
- **Dữ liệu cần làm sạch/biến đổi, có nhiều nguồn, hoặc cần bỏ qua dòng hỏng** → **INSERT theo lô** (hoặc COPY vào bảng tạm rồi `INSERT … SELECT` có biến đổi, thường là cách tốt nhất của cả hai).
- **Ứng dụng ghi từng bản ghi nhỏ, liên tục** → INSERT (COPY không dành cho trường hợp này); gom lô nếu có thể.

## 8. Hạn chế và độ tin cậy (đọc trước khi dùng số liệu)

- **Một lần chạy cho mỗi cấu hình**, không lặp lại. Dao động giữa các lần chạy có thể tới ~20–40% ở từng bảng
  (ví dụ Cách 1 nạp `events` khi khóa tạo sau lại *chậm hơn* khi tạo trước: 170,6 s so với 141,2 s, điều không hợp lý về lý thuyết nên là nhiễu). Vì vậy
  **chênh lệch nhỏ hơn ~30% (như Cách 1 "trước" so với "sau") không nên diễn giải**; các hệ số lớn (1,9×, 4,4×, 7,9×, 20×, 28×) đủ lớn để đáng tin.
- **Dữ liệu tổng hợp**: phân phối khóa ngẫu nhiên, nên cập nhật index có thể khác dữ liệu thật (dữ liệu thật thường có khóa gần tuần tự).
- **Server và client cùng một máy** (loopback): độ trễ mạng gần bằng 0. Trên mạng thật, mình *kỳ vọng* Cách 1 chịu thiệt hơn
  (nhiều vòng gửi nhận; `executemany` pipeline của psycopg 3 giảm bớt) nhưng **chưa đo**.
- **Máy 2 vCPU, đĩa ảo**: số tuyệt đối sẽ khác trên máy khác; chỉ tỷ lệ tương đối là đáng so sánh.
- **Chỉ PostgreSQL**; chưa đo MySQL (`LOAD DATA`) hay SQLite.
- Cách 1 dùng `executemany` của psycopg 3 (đã tối ưu bằng pipeline). Vòng `execute()` từng dòng hoặc driver không có pipeline
  (như psycopg2) thường chậm hơn, nên khoảng cách thật với COPY có thể lớn hơn số đo ở đây (mình chưa đo trường hợp này).
- File CSV (~0,9 GiB) nhiều khả năng nằm sẵn trong bộ nhớ đệm của hệ điều hành ở mọi lần chạy (máy 7 GB RAM), nên chi phí đọc đĩa gần như không đáng kể
  cho cả hai cách; trên máy phải đọc đĩa thật, chênh lệch có thể khác.

## 9. Cấu trúc repository

```
README.md               hướng dẫn nhanh
requirements.txt
run_benchmark.sh        chạy toàn bộ benchmark chính
src/
  generate_data.py      sinh 6 file CSV (22,8 triệu dòng)
  common.py             schema/bảng, khung chạy và đo thời gian dùng chung
  load_method1_insert.py  CÁCH 1
  load_method2_copy.py    CÁCH 2
  verify.py             kiểm chứng số dòng + checksum
  summarize.py          tổng hợp results/*.json thành bảng
  measure_cpu.py        đo CPU phía Python
sql/
  01_create_tables.sql, 02_constraints.sql      DDL của 6 bảng
  03_crud_ddl_dml_review.sql, 04_exercises.sql  ôn tập CRUD/DDL/DML
results/                số đo (JSON), log, kết quả verify và đầu ra của các script SQL
docs/
  REPORT.md  (file này), DATASETS.md, ON_TAP_SQL.md
```
