-- ============================================================================
-- ÔN TẬP DDL – DML – CRUD (PostgreSQL 15+)
-- Chạy:  psql -h HOST -p PORT -U USER -d bigdata -v ON_ERROR_STOP=1 -f sql/03_crud_ddl_dml_review.sql
-- Script dùng schema riêng "practice", không đụng vào các bảng dữ liệu lớn.
-- ============================================================================
\set QUIET on
\pset null '(NULL)'
DROP SCHEMA IF EXISTS practice CASCADE;
CREATE SCHEMA practice;
SET search_path TO practice;
\set QUIET off

\echo
\echo '################  PHẦN A – DDL (Data Definition Language)  ################'

\echo '--- A1. CREATE TABLE: kiểu dữ liệu + ràng buộc ---'
CREATE TABLE departments (
    dept_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name     text    NOT NULL UNIQUE
);

CREATE TABLE employees (
    emp_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name text          NOT NULL,
    email     text          UNIQUE,                              -- cho phép NULL, nhưng đã có thì không trùng
    salary    numeric(12,2) NOT NULL DEFAULT 0 CHECK (salary >= 0),
    dept_id   integer       REFERENCES departments (dept_id) ON DELETE SET NULL,
    hired_on  date          NOT NULL DEFAULT CURRENT_DATE
);
\d employees

\echo '--- A2. ALTER TABLE: thêm / đổi / xóa cột, thêm ràng buộc ---'
ALTER TABLE employees ADD COLUMN phone text;
ALTER TABLE employees ALTER COLUMN phone TYPE varchar(15);
ALTER TABLE employees RENAME COLUMN phone TO mobile;
ALTER TABLE employees ADD CONSTRAINT employees_mobile_chk CHECK (mobile ~ '^[0-9+]+$');
ALTER TABLE employees ALTER COLUMN salary SET DEFAULT 10000000;
ALTER TABLE employees DROP CONSTRAINT employees_mobile_chk;
ALTER TABLE employees DROP COLUMN mobile;

\echo '--- A3. CREATE INDEX / VIEW / SEQUENCE ---'
CREATE INDEX idx_employees_dept ON employees (dept_id);
CREATE VIEW v_dept_headcount AS
    SELECT d.name AS dept, count(e.emp_id) AS headcount
    FROM departments d LEFT JOIN employees e USING (dept_id)
    GROUP BY d.name;

\echo
\echo '################  PHẦN B – CRUD: CREATE (INSERT)  ################'

\echo '--- B1. INSERT một dòng, chỉ định cột (cột còn lại dùng DEFAULT) ---'
INSERT INTO departments (name) VALUES ('Kỹ thuật');

\echo '--- B2. INSERT nhiều dòng trong một câu lệnh ---'
INSERT INTO departments (name) VALUES ('Kinh doanh'), ('Nhân sự'), ('Kế toán');

\echo '--- B3. INSERT ... RETURNING: lấy luôn khóa vừa sinh ---'
INSERT INTO employees (full_name, email, salary, dept_id)
VALUES ('Nguyễn Văn An', 'an@corp.vn', 25000000, 1)
RETURNING emp_id, full_name, hired_on;

INSERT INTO employees (full_name, email, salary, dept_id) VALUES
    ('Trần Thị Bình', 'binh@corp.vn', 18000000, 2),
    ('Lê Minh Châu',  'chau@corp.vn',  22000000, 1),
    ('Phạm Quốc Dũng', NULL,           30000000, 1),
    ('Hoàng Thu Hà',  'ha@corp.vn',    15000000, 3),
    ('Vũ Đức Huy',    'huy@corp.vn',   12000000, NULL);

\echo '--- B4. INSERT ... SELECT: sao chép dữ liệu từ truy vấn ---'
CREATE TABLE employees_archive (LIKE employees INCLUDING DEFAULTS);
INSERT INTO employees_archive SELECT * FROM employees WHERE salary < 15000000;
SELECT emp_id, full_name, salary FROM employees_archive;

\echo '--- B5. UPSERT: INSERT ... ON CONFLICT ---'
-- email 'an@corp.vn' đã tồn tại -> không chèn dòng mới mà cộng thêm 1.000.000 vào lương dòng cũ
INSERT INTO employees (full_name, email, salary, dept_id)
VALUES ('Nguyễn Văn An', 'an@corp.vn', 1000000, 1)
ON CONFLICT (email) DO UPDATE SET salary = employees.salary + EXCLUDED.salary
RETURNING emp_id, email, salary;

INSERT INTO employees (full_name, email, salary)
VALUES ('Trùng nhưng bỏ qua', 'an@corp.vn', 1)
ON CONFLICT (email) DO NOTHING;            -- không báo lỗi, không chèn gì

\echo
\echo '################  PHẦN C – CRUD: READ (SELECT)  ################'
SELECT emp_id, full_name, salary, dept_id FROM employees ORDER BY emp_id;

\echo '--- C1. Lọc, sắp xếp, phân trang, NULL ---'
SELECT full_name, salary FROM employees
WHERE salary BETWEEN 15000000 AND 26000000 AND email IS NOT NULL
ORDER BY salary DESC LIMIT 3 OFFSET 0;

\echo '--- C2. JOIN + GROUP BY ---'
SELECT d.name, count(*) AS so_nv, round(avg(e.salary)) AS luong_tb
FROM employees e JOIN departments d USING (dept_id)
GROUP BY d.name ORDER BY so_nv DESC, d.name;

\echo '--- C3. View ---'
SELECT * FROM v_dept_headcount ORDER BY headcount DESC, dept;

\echo
\echo '################  PHẦN D – CRUD: UPDATE  ################'

\echo '--- D1. UPDATE có WHERE + biểu thức ---'
UPDATE employees SET salary = salary * 1.10 WHERE dept_id = 1
RETURNING emp_id, full_name, salary;

\echo '--- D2. UPDATE với truy vấn con ---'
UPDATE employees
SET salary = (SELECT avg(salary) FROM employees)
WHERE email IS NULL
RETURNING emp_id, full_name, round(salary) AS salary;

\echo '--- D3. UPDATE ... FROM (cập nhật dựa trên bảng khác) ---'
UPDATE employees e
SET salary = e.salary + 500000
FROM departments d
WHERE d.dept_id = e.dept_id AND d.name = 'Nhân sự'
RETURNING e.full_name, e.salary;

\echo '--- D4. Nguy hiểm: UPDATE quên WHERE -> sửa MỌI dòng. Luôn thử trong giao dịch! ---'
BEGIN;
UPDATE employees SET salary = 0;
SELECT count(*) AS dong_bi_sua, count(*) FILTER (WHERE salary = 0) AS luong_bang_0 FROM employees;
ROLLBACK;                                   -- hoàn tác
SELECT count(*) FILTER (WHERE salary = 0) AS luong_bang_0_sau_rollback FROM employees;

\echo
\echo '################  PHẦN E – CRUD: DELETE  ################'

\echo '--- E1. DELETE có WHERE + RETURNING (thêm một dòng tạm rồi xóa đúng dòng đó) ---'
INSERT INTO employees (full_name, email) VALUES ('Nhân viên thử việc', 'thuviec@corp.vn');
DELETE FROM employees WHERE email = 'thuviec@corp.vn' RETURNING emp_id, full_name;

\echo '--- E2. DELETE ... USING (xóa dựa trên bảng khác) ---'
DELETE FROM employees_archive a USING employees e
WHERE a.emp_id = e.emp_id AND e.dept_id IS NULL
RETURNING a.emp_id, a.full_name;

\echo '--- E3. Khóa ngoại + ON DELETE SET NULL: xóa phòng ban, nhân viên giữ lại với dept_id = NULL ---'
SELECT full_name, dept_id FROM employees WHERE full_name = 'Hoàng Thu Hà';   -- trước: thuộc phòng "Nhân sự"
DELETE FROM departments WHERE name = 'Nhân sự';
SELECT full_name, dept_id FROM employees WHERE full_name = 'Hoàng Thu Hà';   -- sau: dept_id = NULL, nhân viên vẫn còn

\echo
\echo '################  PHẦN F – Ràng buộc: các lỗi thường gặp (bắt bằng DO ... EXCEPTION)  ################'
DO $$
BEGIN
    BEGIN INSERT INTO employees (full_name, email) VALUES ('X', 'binh@corp.vn');
    EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'F1 UNIQUE      : trùng email -> %', SQLERRM; END;

    BEGIN INSERT INTO employees (full_name, salary) VALUES ('X', -5);
    EXCEPTION WHEN check_violation THEN RAISE NOTICE 'F2 CHECK       : lương âm -> %', SQLERRM; END;

    BEGIN INSERT INTO employees (full_name, dept_id) VALUES ('X', 999);
    EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'F3 FOREIGN KEY : phòng ban không tồn tại -> %', SQLERRM; END;

    BEGIN INSERT INTO employees (email) VALUES ('thieu_ten@corp.vn');
    EXCEPTION WHEN not_null_violation THEN RAISE NOTICE 'F4 NOT NULL    : thiếu full_name -> %', SQLERRM; END;

    BEGIN INSERT INTO employees (emp_id, full_name) VALUES (100, 'X');
    EXCEPTION WHEN generated_always THEN RAISE NOTICE 'F5 IDENTITY     : không tự gán emp_id -> %', SQLERRM; END;
END $$;

\echo
\echo '################  PHẦN G – Giao dịch, SAVEPOINT, MERGE  ################'

\echo '--- G1. SAVEPOINT: hoàn tác một phần ---'
BEGIN;
INSERT INTO departments (name) VALUES ('R&D');
SAVEPOINT sp1;
INSERT INTO departments (name) VALUES ('Sẽ bị hủy');
ROLLBACK TO SAVEPOINT sp1;                  -- chỉ hủy dòng sau savepoint
COMMIT;
SELECT name FROM departments ORDER BY dept_id;

\echo '--- G2. DDL cũng nằm trong giao dịch ở PostgreSQL (MySQL thì tự COMMIT ngầm) ---'
BEGIN;
CREATE TABLE tam (x int);
ROLLBACK;
SELECT to_regclass('practice.tam') AS bang_tam_con_ton_tai;

\echo '--- G3. MERGE (PostgreSQL 15+): đồng bộ bảng đích theo bảng nguồn ---'
CREATE TEMP TABLE luong_moi (email text, salary numeric);
INSERT INTO luong_moi VALUES ('chau@corp.vn', 40000000), ('moi@corp.vn', 17000000);
MERGE INTO employees e
USING luong_moi n ON e.email = n.email
WHEN MATCHED THEN UPDATE SET salary = n.salary
WHEN NOT MATCHED THEN INSERT (full_name, email, salary) VALUES ('Nhân viên mới', n.email, n.salary);
SELECT full_name, email, salary FROM employees WHERE email IN ('chau@corp.vn', 'moi@corp.vn') ORDER BY email;

\echo
\echo '################  PHẦN H – Xóa dữ liệu: DELETE vs TRUNCATE vs DROP  ################'
\echo '--- H1. DELETE không đặt lại bộ đếm identity; TRUNCATE ... RESTART IDENTITY thì có ---'
SELECT max(emp_id) AS emp_id_lon_nhat_hien_tai FROM employees;
DELETE FROM employees;
INSERT INTO employees (full_name) VALUES ('sau DELETE') RETURNING emp_id;      -- vẫn tiếp tục đếm
TRUNCATE employees RESTART IDENTITY;
INSERT INTO employees (full_name) VALUES ('sau TRUNCATE') RETURNING emp_id;    -- về lại 1
\echo '--- H2. DROP: xóa cả cấu trúc ---'
DROP TABLE employees_archive;
SELECT to_regclass('practice.employees_archive') AS archive_con_ton_tai;

\echo
\echo 'HOÀN TẤT: không có lỗi ngoài ý muốn.'
