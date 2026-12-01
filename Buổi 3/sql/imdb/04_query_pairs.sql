-- Các cặp query CÙNG OUTPUT, KHÁC HIỆU NĂNG (sinh tự động từ src/query_pairs.py).
-- Chạy:  psql -d bigdata -c 'SET search_path TO imdb' -f sql/imdb/04_query_pairs.sql
-- Hoặc từng câu:  EXPLAIN (ANALYZE, BUFFERS) <câu query>;

-- ====== W1 (WHERE): Lọc theo tiền tố chuỗi: hàm trên cột (substr) so với LIKE 'tiền_tố%'
-- W1 – câu CHẬM
SELECT tconst, primary_title, start_year
FROM title_basics
WHERE substr(primary_title, 1, 8) = 'The Kalo';

-- W1 – câu NHANH
SELECT tconst, primary_title, start_year
FROM title_basics
WHERE primary_title LIKE 'The Kalo%';

-- ====== W2 (WHERE): Phép tính trên cột (runtime*60 >= 10800) so với đưa phép tính sang vế hằng số (runtime >= 180)
-- W2 – câu CHẬM
SELECT tconst, primary_title, runtime_minutes
FROM title_basics
WHERE runtime_minutes * 60 >= 10800;

-- W2 – câu NHANH
SELECT tconst, primary_title, runtime_minutes
FROM title_basics
WHERE runtime_minutes >= 180;

-- ====== W3 (WHERE): Ép kiểu cột (start_year::text = '1994') so với so sánh đúng kiểu (start_year = 1994)
-- W3 – câu CHẬM
SELECT title_type, count(*) AS n
FROM title_basics
WHERE start_year::text = '1994'
GROUP BY title_type;

-- W3 – câu NHANH
SELECT title_type, count(*) AS n
FROM title_basics
WHERE start_year = 1994
GROUP BY title_type;

-- ====== G1 (GROUP BY): [Đối chứng] GROUP BY cả cụm cột mô tả so với chỉ GROUP BY khóa chính: PostgreSQL tự loại cột thừa  [ĐỐI CHỨNG: dự kiến KHÔNG khác nhau]
-- G1 – câu CHẬM
SELECT s.tconst, s.primary_title, s.original_title, s.genres, count(*) AS n_episodes
FROM title_episode e
JOIN title_basics s ON s.tconst = e.parent_tconst
GROUP BY s.tconst, s.primary_title, s.original_title, s.genres;

-- G1 – câu NHANH
SELECT s.tconst, s.primary_title, s.original_title, s.genres, count(*) AS n_episodes
FROM title_episode e
JOIN title_basics s ON s.tconst = e.parent_tconst
GROUP BY s.tconst;

-- ====== G2 (GROUP BY): Thứ tự cột trong GROUP BY: khớp / không khớp với index (title_type, start_year)
-- G2 – câu CHẬM
SELECT title_type, start_year, count(*) AS n
FROM title_basics
GROUP BY start_year, title_type;

-- G2 – câu NHANH
SELECT title_type, start_year, count(*) AS n
FROM title_basics
GROUP BY title_type, start_year;

-- ====== G3 (GROUP BY): Thứ tự cột GROUP BY khớp index (parent_tconst, season_number): gom tuần tự so với băm ~1,7 triệu nhóm
-- G3 – câu CHẬM
SELECT count(*) AS n_groups, sum(n) AS n_rows, max(n) AS max_n
FROM (SELECT parent_tconst, season_number, count(*) AS n
FROM title_episode
GROUP BY season_number, parent_tconst) q;

-- G3 – câu NHANH
SELECT count(*) AS n_groups, sum(n) AS n_rows, max(n) AS max_n
FROM (SELECT parent_tconst, season_number, count(*) AS n
FROM title_episode
GROUP BY parent_tconst, season_number) q;

-- ====== H1 (HAVING): Điều kiện trên giá trị gốc đặt ở HAVING max(...) so với chuyển xuống WHERE
-- H1 – câu CHẬM
SELECT parent_tconst
FROM title_episode
GROUP BY parent_tconst
HAVING max(season_number) >= 10;

-- H1 – câu NHANH
SELECT parent_tconst
FROM title_episode
WHERE season_number >= 10
GROUP BY parent_tconst;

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

-- ====== H3 (HAVING): [Đối chứng] HAVING trên cột nhóm so với WHERE: PostgreSQL tự tối ưu nên KHÔNG khác nhau  [ĐỐI CHỨNG: dự kiến KHÔNG khác nhau]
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

