-- Các cặp query CÙNG OUTPUT, KHÁC HIỆU NĂNG trên SQLite (sinh tự động từ src/query_pairs.py).
-- Chạy bằng python src/query_bench.py --runs 3

-- ====== W1 (WHERE): Lọc theo tiền tố chuỗi: hàm trên cột (substr) so với LIKE 'tiền_tố%'
-- W1 – câu CHẬM
SELECT tconst, primary_title, start_year
FROM title_basics
WHERE substr(primary_title, 1, 8) = 'Star War';

-- W1 – câu NHANH
SELECT tconst, primary_title, start_year
FROM title_basics
WHERE primary_title LIKE 'Star War%';

-- ====== W2 (WHERE): Phép tính trên cột (runtime*60 >= 10800) so với đưa phép tính sang vế hằng số (runtime >= 180)
-- W2 – câu CHẬM
SELECT tconst, primary_title, runtime_minutes
FROM title_basics
WHERE runtime_minutes * 60 >= 10800;

-- W2 – câu NHANH
SELECT tconst, primary_title, runtime_minutes
FROM title_basics
WHERE runtime_minutes >= 180;

-- ====== W3 (WHERE): Ép kiểu cột (CAST(start_year AS TEXT) = '1994') so với so sánh đúng kiểu (start_year = 1994)
-- W3 – câu CHẬM
SELECT title_type, count(*) AS n
FROM title_basics
WHERE CAST(start_year AS TEXT) = '1994'
GROUP BY title_type;

-- W3 – câu NHANH
SELECT title_type, count(*) AS n
FROM title_basics
WHERE start_year = 1994
GROUP BY title_type;

-- ====== G1 (GROUP BY): [Đối chứng] GROUP BY cả cụm cột mô tả so với chỉ GROUP BY khóa duy nhất: so sánh thực tế trên SQLite  [ĐỐI CHỨNG]
-- G1 – câu CHẬM
SELECT b.tconst, b.primary_title, b.original_title, b.genres, count(*) AS n_akas
FROM title_akas a
JOIN title_basics b ON b.tconst = a.title_id
WHERE b.start_year = 1994
GROUP BY b.tconst, b.primary_title, b.original_title, b.genres;

-- G1 – câu NHANH
SELECT b.tconst, b.primary_title, b.original_title, b.genres, count(*) AS n_akas
FROM title_akas a
JOIN title_basics b ON b.tconst = a.title_id
WHERE b.start_year = 1994
GROUP BY b.tconst;

-- ====== G2 (GROUP BY): Thứ tự cột trong GROUP BY: khớp / không khớp với index (title_type, start_year)
-- G2 – câu CHẬM
SELECT title_type, start_year, count(*) AS n
FROM title_basics
GROUP BY start_year, title_type;

-- G2 – câu NHANH
SELECT title_type, start_year, count(*) AS n
FROM title_basics
GROUP BY title_type, start_year;

-- ====== G3 (GROUP BY): Thứ tự cột GROUP BY khớp index (title_id, region): quét covering index so với tạo B-tree tạm trên ~3M dòng
-- G3 – câu CHẬM
SELECT count(*) AS n_groups, sum(n) AS n_rows, max(n) AS max_n
FROM (SELECT title_id, region, count(*) AS n
FROM title_akas
WHERE title_id < 'tt0500000'
GROUP BY region, title_id) q;

-- G3 – câu NHANH
SELECT count(*) AS n_groups, sum(n) AS n_rows, max(n) AS max_n
FROM (SELECT title_id, region, count(*) AS n
FROM title_akas
WHERE title_id < 'tt0500000'
GROUP BY title_id, region) q;

-- ====== H1 (HAVING): Điều kiện trên giá trị gốc đặt ở HAVING max(...) so với chuyển xuống WHERE
-- H1 – câu CHẬM
SELECT title_id
FROM title_akas
GROUP BY title_id
HAVING max(ordering) >= 30;

-- H1 – câu NHANH
SELECT title_id
FROM title_akas
WHERE ordering >= 30
GROUP BY title_id;

-- ====== H2 (HAVING): HAVING max(...) sau JOIN so với lọc bằng WHERE trước JOIN
-- H2 – câu CHẬM
SELECT b.start_year
FROM title_ratings r
JOIN title_basics b ON b.tconst = r.tconst
GROUP BY b.start_year
HAVING max(r.num_votes) >= 500000;

-- H2 – câu NHANH
SELECT b.start_year
FROM title_ratings r
JOIN title_basics b ON b.tconst = r.tconst
WHERE r.num_votes >= 500000
GROUP BY b.start_year;

-- ====== H3 (HAVING): [Đối chứng] HAVING trên cột nhóm so với WHERE: SQLite tự tối ưu hay không  [ĐỐI CHỨNG]
-- H3 – câu CHẬM
SELECT title_type, count(*) AS n
FROM title_basics
GROUP BY title_type
HAVING title_type = 'movie';

-- H3 – câu NHANH
SELECT title_type, count(*) AS n
FROM title_basics
WHERE title_type = 'movie'
GROUP BY title_type;

