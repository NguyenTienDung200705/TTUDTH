-- ============================================================
-- Demo VIEW, UPDATE/DELETE và GIAO DỊCH (COMMIT / ROLLBACK)
-- Chạy được trên MySQL 8, PostgreSQL, SQLite
-- Lưu ý MySQL: bảng phải dùng InnoDB (mặc định) thì mới có giao dịch.
-- ============================================================

-- ---------- 1. VIEW ----------
DROP VIEW IF EXISTS v_bang_diem;
CREATE VIEW v_bang_diem AS
SELECT sv.ma_sv, sv.ho_ten, mh.ten_mon, dk.hoc_ky, dk.diem
FROM dang_ky dk
JOIN sinh_vien sv ON sv.ma_sv = dk.ma_sv
JOIN mon_hoc  mh ON mh.ma_mh = dk.ma_mh;

-- Q21: Dùng view như một bảng
SELECT * FROM v_bang_diem WHERE ma_sv = 1 ORDER BY hoc_ky;

-- ---------- 2. UPDATE / DELETE ----------
-- Q22: Cập nhật điểm còn thiếu
UPDATE dang_ky SET diem = 7.5 WHERE ma_sv = 2 AND ma_mh = 'MAT301';
SELECT ma_sv, ma_mh, diem FROM dang_ky WHERE ma_sv = 2 AND ma_mh = 'MAT301';

-- ---------- 3. Giao dịch với bảng tài khoản ----------
DROP TABLE IF EXISTS hoc_bong;
CREATE TABLE hoc_bong (
    id      INT PRIMARY KEY,
    chu     VARCHAR(50) NOT NULL,
    so_du   INT NOT NULL CHECK (so_du >= 0)
);
INSERT INTO hoc_bong (id, chu, so_du) VALUES (1, 'Quy A', 1000), (2, 'Quy B', 500);

-- Q23: Chuyển 300 từ Quỹ A sang Quỹ B và COMMIT
BEGIN;
UPDATE hoc_bong SET so_du = so_du - 300 WHERE id = 1;
UPDATE hoc_bong SET so_du = so_du + 300 WHERE id = 2;
COMMIT;
SELECT * FROM hoc_bong ORDER BY id;

-- Q24: Chuyển 400 rồi ROLLBACK -> số dư trở về như cũ
BEGIN;
UPDATE hoc_bong SET so_du = so_du - 400 WHERE id = 1;
UPDATE hoc_bong SET so_du = so_du + 400 WHERE id = 2;
ROLLBACK;
SELECT * FROM hoc_bong ORDER BY id;

-- Dọn dẹp
DROP TABLE hoc_bong;
DROP VIEW v_bang_diem;
