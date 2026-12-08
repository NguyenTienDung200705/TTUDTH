-- ============================================================
-- Dữ liệu mẫu – dùng chung cho MySQL, PostgreSQL, SQLite
-- (mã sinh viên 1..10 được tạo tự động theo thứ tự INSERT)
-- ============================================================
INSERT INTO khoa (ma_khoa, ten_khoa) VALUES
('TOAN', 'Toán - Cơ - Tin học'),
('LY',   'Vật lý'),
('HOA',  'Hóa học');

INSERT INTO sinh_vien (ho_ten, ngay_sinh, ma_khoa, email) VALUES
('Nguyễn Văn An',   '2005-03-12', 'TOAN', 'an.nv@hus.edu.vn'),
('Trần Thị Bình',   '2005-07-25', 'TOAN', 'binh.tt@hus.edu.vn'),
('Lê Minh Châu',    '2004-11-02', 'LY',   'chau.lm@hus.edu.vn'),
('Phạm Quốc Dũng',  '2005-01-30', 'TOAN', 'dung.pq@hus.edu.vn'),
('Hoàng Thu Hà',    '2005-09-18', 'HOA',  'ha.ht@hus.edu.vn'),
('Vũ Đức Huy',      '2004-05-06', 'LY',   'huy.vd@hus.edu.vn'),
('Đặng Mai Linh',   '2005-12-21', 'HOA',  'linh.dm@hus.edu.vn'),
('Bùi Quang Minh',  '2005-04-14', 'TOAN', 'minh.bq@hus.edu.vn'),
('Ngô Thanh Nga',   '2004-08-09', 'LY',   'nga.nt@hus.edu.vn'),
('Đỗ Hải Phong',    '2005-02-27', 'TOAN', NULL);

INSERT INTO mon_hoc (ma_mh, ten_mon, so_tin_chi, ma_khoa) VALUES
('MAT101', 'Giải tích 1',               4, 'TOAN'),
('MAT201', 'Cơ sở dữ liệu',             3, 'TOAN'),
('MAT301', 'Học sâu',                   3, 'TOAN'),
('PHY101', 'Cơ học đại cương',          3, 'LY'),
('CHE101', 'Hóa học đại cương',         3, 'HOA'),
('MAT401', 'Chuyên đề (chưa mở lớp)',   2, 'TOAN');

INSERT INTO dang_ky (ma_sv, ma_mh, hoc_ky, diem) VALUES
(1, 'MAT101', '2025-1', 8.5),
(1, 'MAT201', '2025-2', 9.0),
(1, 'MAT301', '2026-1', 9.5),
(2, 'MAT101', '2025-1', 7.0),
(2, 'MAT201', '2025-2', 8.0),
(3, 'MAT101', '2025-1', 6.5),
(3, 'PHY101', '2025-1', 8.0),
(4, 'MAT101', '2025-1', 9.0),
(4, 'MAT201', '2025-2', 9.5),
(4, 'MAT301', '2026-1', 10.0),
(5, 'CHE101', '2025-1', 7.5),
(5, 'MAT101', '2025-1', 5.5),
(6, 'PHY101', '2025-1', 4.5),
(6, 'MAT101', '2025-1', 6.0),
(7, 'CHE101', '2025-1', 8.5),
(8, 'MAT101', '2025-1', 7.5),
(8, 'MAT201', '2025-2', 6.5),
(9, 'PHY101', '2025-1', 9.0),
(9, 'MAT101', '2025-1', 7.0),
(2, 'MAT301', '2026-1', NULL);
