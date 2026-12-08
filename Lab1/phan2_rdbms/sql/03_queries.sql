-- ============================================================
-- 20 truy vấn thực hành – chạy được trên MySQL 8, PostgreSQL, SQLite
-- Mỗi truy vấn có dòng "-- Q<n>:" làm tiêu đề (run_demo_sqlite.py dùng nó để in).
-- ============================================================

-- ---------- A. Truy vấn cơ bản ----------

-- Q1: Toàn bộ sinh viên
SELECT * FROM sinh_vien;

-- Q2: Sinh viên khoa Toán, sắp xếp theo tên
SELECT ma_sv, ho_ten, email
FROM sinh_vien
WHERE ma_khoa = 'TOAN'
ORDER BY ho_ten;

-- Q3: Sinh viên có tên chứa "Minh" (LIKE)
SELECT ma_sv, ho_ten FROM sinh_vien WHERE ho_ten LIKE '%Minh%';

-- Q4: Sinh viên chưa có email (NULL)
SELECT ma_sv, ho_ten FROM sinh_vien WHERE email IS NULL;

-- Q5: Sinh viên sinh từ năm 2005 trở đi (so sánh ngày)
SELECT ho_ten, ngay_sinh
FROM sinh_vien
WHERE ngay_sinh >= '2005-01-01'
ORDER BY ngay_sinh;

-- Q6: Các môn từ 3 tín chỉ trở lên, thuộc khoa Toán hoặc Lý
SELECT ma_mh, ten_mon, so_tin_chi
FROM mon_hoc
WHERE so_tin_chi >= 3 AND ma_khoa IN ('TOAN', 'LY');

-- ---------- B. JOIN ----------

-- Q7: Sinh viên kèm tên khoa (INNER JOIN)
SELECT sv.ma_sv, sv.ho_ten, k.ten_khoa
FROM sinh_vien sv
JOIN khoa k ON k.ma_khoa = sv.ma_khoa
ORDER BY sv.ma_sv;

-- Q8: Bảng điểm: sinh viên - môn - học kỳ - điểm
SELECT sv.ho_ten, mh.ten_mon, dk.hoc_ky, dk.diem
FROM dang_ky dk
JOIN sinh_vien sv ON sv.ma_sv = dk.ma_sv
JOIN mon_hoc  mh ON mh.ma_mh = dk.ma_mh
ORDER BY sv.ho_ten, dk.hoc_ky;

-- Q9: Môn học chưa có ai đăng ký (LEFT JOIN + IS NULL)
SELECT mh.ma_mh, mh.ten_mon
FROM mon_hoc mh
LEFT JOIN dang_ky dk ON dk.ma_mh = mh.ma_mh
WHERE dk.ma_mh IS NULL;

-- ---------- C. Tổng hợp và nhóm ----------

-- Q10: Số sinh viên mỗi khoa (kể cả khoa 0 sinh viên)
SELECT k.ten_khoa, COUNT(sv.ma_sv) AS so_sv
FROM khoa k
LEFT JOIN sinh_vien sv ON sv.ma_khoa = k.ma_khoa
GROUP BY k.ma_khoa, k.ten_khoa
ORDER BY so_sv DESC, k.ten_khoa;

-- Q11: Điểm trung bình, cao nhất, thấp nhất của từng môn
SELECT mh.ten_mon,
       COUNT(dk.diem)         AS so_luot_co_diem,
       ROUND(AVG(dk.diem), 2) AS diem_tb,
       MAX(dk.diem)           AS cao_nhat,
       MIN(dk.diem)           AS thap_nhat
FROM mon_hoc mh
JOIN dang_ky dk ON dk.ma_mh = mh.ma_mh
GROUP BY mh.ma_mh, mh.ten_mon
ORDER BY diem_tb DESC;

-- Q12: Môn có điểm trung bình >= 8 (HAVING)
SELECT mh.ten_mon, ROUND(AVG(dk.diem), 2) AS diem_tb
FROM mon_hoc mh
JOIN dang_ky dk ON dk.ma_mh = mh.ma_mh
GROUP BY mh.ma_mh, mh.ten_mon
HAVING AVG(dk.diem) >= 8;

-- Q13: Tổng số tín chỉ đã đăng ký của từng sinh viên
SELECT sv.ho_ten, SUM(mh.so_tin_chi) AS tong_tin_chi
FROM sinh_vien sv
JOIN dang_ky dk ON dk.ma_sv = sv.ma_sv
JOIN mon_hoc mh ON mh.ma_mh = dk.ma_mh
GROUP BY sv.ma_sv, sv.ho_ten
ORDER BY tong_tin_chi DESC, sv.ho_ten;

-- Q14: Điểm trung bình có trọng số tín chỉ (GPA) của từng sinh viên
SELECT sv.ho_ten,
       ROUND(SUM(dk.diem * mh.so_tin_chi) / SUM(mh.so_tin_chi), 2) AS gpa_10
FROM sinh_vien sv
JOIN dang_ky dk ON dk.ma_sv = sv.ma_sv
JOIN mon_hoc mh ON mh.ma_mh = dk.ma_mh
WHERE dk.diem IS NOT NULL
GROUP BY sv.ma_sv, sv.ho_ten
ORDER BY gpa_10 DESC;

-- ---------- D. Truy vấn con và CTE ----------

-- Q15: Sinh viên có ít nhất một môn điểm >= 9 (subquery với IN)
SELECT ho_ten
FROM sinh_vien
WHERE ma_sv IN (SELECT ma_sv FROM dang_ky WHERE diem >= 9)
ORDER BY ho_ten;

-- Q16: Sinh viên chưa đăng ký môn nào (NOT EXISTS)
SELECT sv.ma_sv, sv.ho_ten
FROM sinh_vien sv
WHERE NOT EXISTS (SELECT 1 FROM dang_ky dk WHERE dk.ma_sv = sv.ma_sv);

-- Q17: Điểm trên mức trung bình toàn trường (subquery vô hướng)
SELECT sv.ho_ten, mh.ten_mon, dk.diem
FROM dang_ky dk
JOIN sinh_vien sv ON sv.ma_sv = dk.ma_sv
JOIN mon_hoc  mh ON mh.ma_mh = dk.ma_mh
WHERE dk.diem > (SELECT AVG(diem) FROM dang_ky)
ORDER BY dk.diem DESC, sv.ho_ten;

-- Q18: CTE: điểm trung bình của từng khoa và so với toàn trường
WITH diem_khoa AS (
    SELECT sv.ma_khoa, AVG(dk.diem) AS tb
    FROM dang_ky dk
    JOIN sinh_vien sv ON sv.ma_sv = dk.ma_sv
    GROUP BY sv.ma_khoa
)
SELECT k.ten_khoa,
       ROUND(d.tb, 2) AS diem_tb_khoa,
       CASE WHEN d.tb >= (SELECT AVG(diem) FROM dang_ky)
            THEN 'Tren TB truong' ELSE 'Duoi TB truong' END AS so_sanh
FROM diem_khoa d
JOIN khoa k ON k.ma_khoa = d.ma_khoa
ORDER BY d.tb DESC;

-- ---------- E. Hàm cửa sổ ----------

-- Q19: Xếp hạng sinh viên theo điểm trong từng môn (RANK)
SELECT mh.ten_mon, sv.ho_ten, dk.diem,
       RANK() OVER (PARTITION BY dk.ma_mh ORDER BY dk.diem DESC) AS hang
FROM dang_ky dk
JOIN sinh_vien sv ON sv.ma_sv = dk.ma_sv
JOIN mon_hoc  mh ON mh.ma_mh = dk.ma_mh
WHERE dk.diem IS NOT NULL
ORDER BY mh.ten_mon, hang, sv.ho_ten;

-- Q20: Sinh viên đứng đầu mỗi môn (CTE + RANK)
WITH xep_hang AS (
    SELECT dk.ma_mh, dk.ma_sv, dk.diem,
           RANK() OVER (PARTITION BY dk.ma_mh ORDER BY dk.diem DESC) AS hang
    FROM dang_ky dk
    WHERE dk.diem IS NOT NULL
)
SELECT mh.ten_mon, sv.ho_ten, x.diem
FROM xep_hang x
JOIN sinh_vien sv ON sv.ma_sv = x.ma_sv
JOIN mon_hoc  mh ON mh.ma_mh = x.ma_mh
WHERE x.hang = 1
ORDER BY mh.ten_mon, sv.ho_ten;
