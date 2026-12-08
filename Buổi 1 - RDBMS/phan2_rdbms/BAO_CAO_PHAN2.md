# Phần 2 – Cài đặt và sử dụng RDBMS (MySQL, PostgreSQL), tìm hiểu SQL

> Sinh viên: Dũng – HUS, ĐHQGHN
> Mã sinh viên: 23001585

---

## 1. Cơ sở dữ liệu quan hệ và RDBMS

**Cơ sở dữ liệu quan hệ (relational database)** tổ chức dữ liệu thành các
**bảng (table)** gồm **hàng (row/tuple)** và **cột (column/attribute)**.
Các bảng liên kết với nhau bằng **khóa**.

**RDBMS** (Relational Database Management System) là phần mềm quản lý các
cơ sở dữ liệu quan hệ: lưu trữ, truy vấn, bảo mật, đảm bảo toàn vẹn dữ liệu,
điều khiển truy cập đồng thời.

### Khái niệm chính
| Khái niệm | Ý nghĩa |
|---|---|
| Primary key (khóa chính) | Cột/bộ cột định danh duy nhất mỗi hàng |
| Foreign key (khóa ngoại) | Cột tham chiếu khóa chính của bảng khác |
| Index | Cấu trúc giúp tìm kiếm nhanh (thường là B-tree) |
| View | Truy vấn được đặt tên, xem như bảng ảo |
| Transaction | Nhóm thao tác thực hiện trọn vẹn hoặc không gì cả |
| Schema | Cấu trúc: bảng, kiểu dữ liệu, ràng buộc |

### Tính chất ACID của giao dịch
- **Atomicity** – nguyên tử: hoặc làm hết hoặc không làm gì.
- **Consistency** – nhất quán: dữ liệu luôn thỏa mọi ràng buộc.
- **Isolation** – cô lập: giao dịch đồng thời không nhiễu lẫn nhau.
- **Durability** – bền vững: đã commit thì không mất dù hệ thống lỗi.

### Chuẩn hóa (normalization)
Tách bảng để giảm dư thừa và dị thường khi cập nhật:
- **1NF:** mỗi ô chứa một giá trị nguyên tử.
- **2NF:** 1NF + mọi cột không khóa phụ thuộc toàn bộ khóa chính.
- **3NF:** 2NF + không có phụ thuộc bắc cầu giữa các cột không khóa.

### Mô hình Client–Server
Server (`mysqld`, `postgres`) chạy nền và lắng nghe cổng (MySQL **3306**,
PostgreSQL **5432**). Client (`mysql`, `psql`, DBeaver, ứng dụng) kết nối qua
mạng và gửi câu lệnh SQL.

---

## 2. So sánh MySQL và PostgreSQL

| Tiêu chí | MySQL | PostgreSQL |
|---|---|---|
| Giấy phép | GPL (Oracle sở hữu) | PostgreSQL License (rất tự do) |
| Cổng mặc định | 3306 | 5432 |
| Triết lý | Đơn giản, nhanh với đọc nhiều | Chuẩn SQL chặt, nhiều tính năng nâng cao |
| Engine lưu trữ | InnoDB (mặc định), MyISAM… | Một engine duy nhất |
| Kiểu dữ liệu nâng cao | JSON | JSONB, array, hstore, range, kiểu tự định nghĩa |
| Tự tăng | `AUTO_INCREMENT` | `SERIAL` / `GENERATED ... AS IDENTITY` |
| Giới hạn dòng | `LIMIT n` | `LIMIT n` |
| Phân biệt hoa thường tên bảng | Phụ thuộc OS | Không phân biệt nếu không đặt trong ngoặc kép |
| Mở rộng | Plugin hạn chế hơn | Extension mạnh (PostGIS, pgvector…) |
| Dùng điển hình | Web (WordPress, LAMP) | Phân tích, GIS, ứng dụng cần toàn vẹn cao |

Ngoài ra còn **SQLite** (CSDL nhúng, một tệp, không cần server) – tiện cho học
tập, thử nghiệm nhanh; **MariaDB** (nhánh của MySQL); **SQL Server**, **Oracle**.

---

## 3. Cài đặt trên máy cá nhân

### 3.1 MySQL

**Windows**
1. Tải **MySQL Installer** từ https://dev.mysql.com/downloads/installer/
2. Chọn *Developer Default* (hoặc *Server only* + *Workbench*).
3. Đặt mật khẩu tài khoản `root`, giữ cổng 3306, chọn chạy như Windows Service.
4. Mở *MySQL Command Line Client* hoặc `mysql -u root -p`.

**Ubuntu/Debian**
```bash
sudo apt update
sudo apt install mysql-server -y
sudo systemctl enable --now mysql
sudo mysql_secure_installation        # đặt mật khẩu, xóa tài khoản ẩn danh
sudo mysql                            # vào shell bằng root
```

**macOS (Homebrew)**
```bash
brew install mysql
brew services start mysql
mysql_secure_installation
mysql -u root -p
```

**Dùng Docker (nhanh và gọn, không "bẩn" máy)**
```bash
docker run -d --name mysql-demo \
  -e MYSQL_ROOT_PASSWORD=secret -e MYSQL_DATABASE=qlsv \
  -p 3306:3306 mysql:8
docker exec -it mysql-demo mysql -uroot -psecret qlsv
```

### 3.2 PostgreSQL

**Windows:** tải trình cài đặt EDB tại https://www.postgresql.org/download/windows/
(kèm pgAdmin), đặt mật khẩu cho user `postgres`, giữ cổng 5432.

**Ubuntu/Debian**
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib -y
sudo systemctl enable --now postgresql
sudo -u postgres psql                 # vào shell
```
Tạo user và CSDL:
```sql
CREATE USER dung WITH PASSWORD 'secret';
CREATE DATABASE qlsv OWNER dung;
```

**macOS:** `brew install postgresql@16 && brew services start postgresql@16`

**Docker**
```bash
docker run -d --name pg-demo \
  -e POSTGRES_PASSWORD=secret -e POSTGRES_DB=qlsv \
  -p 5432:5432 postgres:16
docker exec -it pg-demo psql -U postgres -d qlsv
```

### 3.3 Kiểm tra sau khi cài
```bash
mysql --version          # hoặc: psql --version
```
```sql
SELECT VERSION();        -- MySQL và PostgreSQL đều hỗ trợ
```

### 3.4 Công cụ giao diện đồ họa
MySQL Workbench, pgAdmin, **DBeaver** (dùng được cho mọi RDBMS), DataGrip.

### 3.5 Lệnh thường dùng trong shell

| Việc | MySQL (`mysql`) | PostgreSQL (`psql`) |
|---|---|---|
| Liệt kê CSDL | `SHOW DATABASES;` | `\l` |
| Chọn CSDL | `USE qlsv;` | `\c qlsv` |
| Liệt kê bảng | `SHOW TABLES;` | `\dt` |
| Xem cấu trúc bảng | `DESCRIBE sinh_vien;` | `\d sinh_vien` |
| Chạy file SQL | `SOURCE file.sql;` | `\i file.sql` |
| Thoát | `EXIT;` | `\q` |

---

## 4. SQL (Structured Query Language)

SQL là **ngôn ngữ khai báo chuẩn** (ANSI/ISO) để làm việc với RDBMS: ta mô tả
*cần kết quả gì*, hệ quản trị tự quyết định *làm thế nào*. Mỗi hệ có "phương
ngữ" (dialect) riêng nhưng phần lõi giống nhau.

### 4.1 Các nhóm lệnh

| Nhóm | Mục đích | Lệnh |
|---|---|---|
| **DDL** (Data Definition) | Định nghĩa cấu trúc | `CREATE`, `ALTER`, `DROP`, `TRUNCATE` |
| **DML** (Data Manipulation) | Thao tác dữ liệu | `INSERT`, `UPDATE`, `DELETE` |
| **DQL** (Data Query) | Truy vấn | `SELECT` |
| **DCL** (Data Control) | Phân quyền | `GRANT`, `REVOKE` |
| **TCL** (Transaction Control) | Giao dịch | `BEGIN`/`START TRANSACTION`, `COMMIT`, `ROLLBACK` |

### 4.2 Kiểu dữ liệu thường gặp
`INT`, `BIGINT`, `DECIMAL(p,s)`, `FLOAT`, `VARCHAR(n)`, `TEXT`, `DATE`,
`TIMESTAMP`, `BOOLEAN`.

### 4.3 Ràng buộc (constraint)
`PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `NOT NULL`, `CHECK`, `DEFAULT`.

### 4.4 Cú pháp SELECT và thứ tự thực thi logic

Viết:
```sql
SELECT cột, hàm_tổng_hợp
FROM bảng
JOIN bảng_khác ON điều_kiện
WHERE điều_kiện_hàng
GROUP BY cột
HAVING điều_kiện_nhóm
ORDER BY cột [ASC|DESC]
LIMIT n;
```
Thực thi theo thứ tự: `FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT →
ORDER BY → LIMIT`. Vì vậy không dùng được alias của `SELECT` trong `WHERE`.

### 4.5 JOIN
| Loại | Kết quả |
|---|---|
| `INNER JOIN` | Chỉ hàng khớp ở cả hai bảng |
| `LEFT JOIN` | Mọi hàng bảng trái + khớp bên phải (không khớp → NULL) |
| `RIGHT JOIN` | Ngược lại với LEFT |
| `FULL OUTER JOIN` | Mọi hàng cả hai bên (PostgreSQL có, MySQL không có sẵn) |
| `CROSS JOIN` | Tích Descartes |

### 4.6 Hàm tổng hợp và nhóm
`COUNT`, `SUM`, `AVG`, `MIN`, `MAX` kết hợp `GROUP BY`. `WHERE` lọc hàng
**trước** khi nhóm, `HAVING` lọc nhóm **sau** khi nhóm.

### 4.7 Truy vấn con, CTE, hàm cửa sổ
- Subquery: `WHERE x IN (SELECT ...)`.
- CTE: `WITH tam AS (SELECT ...) SELECT * FROM tam;`
- Window function: `RANK() OVER (PARTITION BY ... ORDER BY ...)`.

### 4.8 NULL
`NULL` nghĩa là "không biết", không bằng cả chính nó. Dùng `IS NULL`,
`IS NOT NULL`, `COALESCE(x, giá_trị_mặc_định)`.

### 4.9 Giao dịch
```sql
BEGIN;                                  -- MySQL: START TRANSACTION;
UPDATE tai_khoan SET so_du = so_du - 100 WHERE id = 1;
UPDATE tai_khoan SET so_du = so_du + 100 WHERE id = 2;
COMMIT;                                 -- hoặc ROLLBACK; nếu có lỗi
```

### 4.10 Khác biệt cú pháp MySQL – PostgreSQL – SQLite

| Nội dung | MySQL | PostgreSQL | SQLite |
|---|---|---|---|
| Khóa tự tăng | `INT AUTO_INCREMENT` | `SERIAL` hoặc `GENERATED ALWAYS AS IDENTITY` | `INTEGER PRIMARY KEY AUTOINCREMENT` |
| Nối chuỗi | `CONCAT(a,b)` | `a \|\| b` | `a \|\| b` |
| Ngày hiện tại | `CURDATE()` | `CURRENT_DATE` | `DATE('now')` |
| Dấu nháy tên | `` `ten` `` | `"ten"` | `"ten"` |
| Boolean | `TINYINT(1)` / `BOOLEAN` | `BOOLEAN` | `INTEGER` |

---

## 5. Bài thực hành trong thư mục `sql/`

CSDL mẫu **Quản lý sinh viên**: `khoa`, `sinh_vien`, `mon_hoc`, `dang_ky`.

```
khoa(ma_khoa PK, ten_khoa)
sinh_vien(ma_sv PK, ho_ten, ngay_sinh, ma_khoa FK→khoa, email UNIQUE)
mon_hoc(ma_mh PK, ten_mon, so_tin_chi, ma_khoa FK→khoa)
dang_ky(ma_sv FK, ma_mh FK, hoc_ky, diem)  -- PK(ma_sv, ma_mh, hoc_ky)
```

| Tệp | Nội dung |
|---|---|
| `mysql/01_schema.sql` | Tạo CSDL `qlsv`, bảng, index cho **MySQL 8** |
| `postgres/01_schema.sql` | Tạo bảng, index cho **PostgreSQL** |
| `sqlite/01_schema.sql` | Tạo bảng, index cho **SQLite** (dùng bởi script Python) |
| `02_data.sql` | Dữ liệu mẫu, **dùng chung** cho cả ba hệ |
| `03_queries.sql` | 20 truy vấn (Q1–Q20) từ cơ bản đến nâng cao |
| `04_transaction_demo.sql` | Q21–Q24: view, UPDATE, giao dịch COMMIT/ROLLBACK |
| `run_demo_sqlite.py` | Chạy toàn bộ bài bằng SQLite (không cần cài server) |

### Cách chạy
**MySQL**
```bash
mysql -u root -p < sql/mysql/01_schema.sql
mysql -u root -p qlsv < sql/02_data.sql
mysql -u root -p qlsv < sql/03_queries.sql
mysql -u root -p qlsv < sql/04_transaction_demo.sql
```
**PostgreSQL**
```bash
createdb -U postgres qlsv
psql -U postgres -d qlsv -f sql/postgres/01_schema.sql
psql -U postgres -d qlsv -f sql/02_data.sql
psql -U postgres -d qlsv -f sql/03_queries.sql
psql -U postgres -d qlsv -f sql/04_transaction_demo.sql
```
**Không cần cài server:** `python3 sql/run_demo_sqlite.py`

> Ghi chú: các truy vấn Q1–Q24 đã được kiểm chứng trên SQLite. Cú pháp dùng
> phần lõi chuẩn SQL nên chạy được trên MySQL 8 và PostgreSQL, nhưng khi nộp
> bạn nên chạy lại trên máy đã cài hai hệ này và chụp ảnh màn hình kết quả
> vào thư mục `screenshots/`.

### Mẹo khi gặp lỗi
- `Access denied` (MySQL): kiểm tra mật khẩu root; trên Ubuntu dùng `sudo mysql`.
- `role "xxx" does not exist` (PostgreSQL): tạo user hoặc dùng `-U postgres`.
- `Can't connect ... 3306/5432`: dịch vụ chưa chạy (`systemctl status mysql`/`postgresql`).
- Cổng bị chiếm: đổi cổng map của Docker (`-p 3307:3306`).
