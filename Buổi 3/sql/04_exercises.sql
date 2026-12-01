-- ============================================================================
-- BÀI TẬP CRUD / DDL / DML – có lời giải (PostgreSQL 15+)
-- Cách học: đọc đề trong docs/ON_TAP_SQL.md, tự viết lời giải rồi so với file này.
-- Chạy:  psql -h HOST -p PORT -U USER -d bigdata -v ON_ERROR_STOP=1 -f sql/04_exercises.sql
-- Mọi bài làm trong schema "practice_ex" (tự tạo, tự xóa đầu mỗi lần chạy).
-- ============================================================================
\set QUIET on
\pset null '(NULL)'
DROP SCHEMA IF EXISTS practice_ex CASCADE;
CREATE SCHEMA practice_ex;
SET search_path TO practice_ex;
\set QUIET off

\echo '=== BÀI 1 (DDL). Tạo bảng books(book_id tự tăng, title, author, price >= 0, stock mặc định 0, published_on) và authors tương ứng ==='
CREATE TABLE authors (
    author_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name      text NOT NULL UNIQUE
);
CREATE TABLE books (
    book_id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title        text          NOT NULL,
    author_id    integer       NOT NULL REFERENCES authors (author_id),
    price        numeric(10,2) NOT NULL CHECK (price >= 0),
    stock        integer       NOT NULL DEFAULT 0,
    published_on date
);

\echo '=== BÀI 2 (INSERT). Thêm 3 tác giả bằng MỘT câu lệnh, rồi 5 cuốn sách ==='
INSERT INTO authors (name) VALUES ('Nguyễn Nhật Ánh'), ('Nam Cao'), ('Tô Hoài');
INSERT INTO books (title, author_id, price, stock, published_on) VALUES
    ('Mắt biếc',            1,  89000, 40, '1990-01-01'),
    ('Cho tôi xin một vé đi tuổi thơ', 1, 75000, 10, '2008-01-01'),
    ('Chí Phèo',            2,  55000,  0, '1941-01-01'),
    ('Dế Mèn phiêu lưu ký', 3,  65000, 25, '1941-01-01'),
    ('Tập truyện chưa xuất bản', 3, 0, 0, NULL);
SELECT count(*) AS so_sach FROM books;

\echo '=== BÀI 3 (UPDATE). Giảm 10% giá các sách xuất bản trước 1950 và còn hàng; in ra các dòng đã sửa ==='
UPDATE books SET price = price * 0.9
WHERE published_on < '1950-01-01' AND stock > 0
RETURNING title, price;

\echo '=== BÀI 4 (UPDATE ... FROM). Tăng 5000 đồng cho mọi sách của tác giả "Nam Cao" ==='
UPDATE books b SET price = b.price + 5000
FROM authors a WHERE a.author_id = b.author_id AND a.name = 'Nam Cao'
RETURNING b.title, b.price;

\echo '=== BÀI 5 (DELETE). Xóa các sách chưa có ngày xuất bản và giá 0; in ra dòng đã xóa ==='
DELETE FROM books WHERE published_on IS NULL AND price = 0 RETURNING book_id, title;

\echo '=== BÀI 6 (SELECT + JOIN + GROUP BY). Với mỗi tác giả: số đầu sách, tổng tồn kho, giá cao nhất; tác giả chưa có sách vẫn hiện ==='
INSERT INTO authors (name) VALUES ('Tác giả mới');
SELECT a.name, count(b.book_id) AS so_dau_sach, coalesce(sum(b.stock), 0) AS tong_ton, max(b.price) AS gia_cao_nhat
FROM authors a LEFT JOIN books b USING (author_id)
GROUP BY a.name ORDER BY so_dau_sach DESC, a.name;

\echo '=== BÀI 7 (ALTER). Thêm cột isbn UNIQUE, đổi tên stock -> in_stock, rồi xóa cột isbn ==='
ALTER TABLE books ADD COLUMN isbn text UNIQUE;
ALTER TABLE books RENAME COLUMN stock TO in_stock;
ALTER TABLE books DROP COLUMN isbn;
SELECT column_name, data_type FROM information_schema.columns
WHERE table_schema = 'practice_ex' AND table_name = 'books' ORDER BY ordinal_position;

\echo '=== BÀI 8 (UPSERT). Nhập kho: nếu đã có sách cùng tựa thì cộng thêm 10 vào tồn, chưa có thì thêm mới ==='
ALTER TABLE books ADD CONSTRAINT books_title_key UNIQUE (title);
INSERT INTO books (title, author_id, price, in_stock) VALUES ('Chí Phèo', 2, 55000, 10), ('Sách mới nhập', 1, 99000, 10)
ON CONFLICT (title) DO UPDATE SET in_stock = books.in_stock + EXCLUDED.in_stock
RETURNING title, in_stock;

\echo '=== BÀI 9 (Giao dịch). Chuyển 5 cuốn tồn kho từ "Mắt biếc" sang "Dế Mèn phiêu lưu ký" trong một giao dịch ==='
BEGIN;
UPDATE books SET in_stock = in_stock - 5 WHERE title = 'Mắt biếc';
UPDATE books SET in_stock = in_stock + 5 WHERE title = 'Dế Mèn phiêu lưu ký';
COMMIT;
SELECT title, in_stock FROM books WHERE title IN ('Mắt biếc', 'Dế Mèn phiêu lưu ký') ORDER BY title;

\echo '=== BÀI 10 (Ràng buộc). Khóa ngoại chặn xóa tác giả còn sách; xóa được tác giả không có sách ==='
DO $$
BEGIN
    BEGIN DELETE FROM authors WHERE name = 'Nam Cao';
    EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'Không xóa được Nam Cao: %', SQLERRM; END;
END $$;
DELETE FROM authors WHERE name = 'Tác giả mới' RETURNING name;

\echo '=== BÀI 11 (TRUNCATE vs DELETE). Xóa sạch books và đặt lại bộ đếm book_id ==='
TRUNCATE books RESTART IDENTITY;
INSERT INTO books (title, author_id, price) VALUES ('Sau truncate', 1, 120000) RETURNING book_id;

\echo '=== BÀI 12 (Tổng hợp). Một câu lệnh duy nhất dùng CTE: xóa sách giá < 10000 và ghi vào bảng books_deleted ==='
CREATE TABLE books_deleted (LIKE books INCLUDING DEFAULTS);
INSERT INTO books (title, author_id, price) VALUES ('Sách rẻ A', 1, 5000), ('Sách rẻ B', 2, 9000), ('Sách đắt', 2, 90000);
WITH gone AS (DELETE FROM books WHERE price < 10000 RETURNING *)
INSERT INTO books_deleted SELECT * FROM gone;
SELECT title FROM books_deleted ORDER BY title;
SELECT title FROM books ORDER BY title;

\echo 'HOÀN TẤT: các bài tập chạy đúng.'
