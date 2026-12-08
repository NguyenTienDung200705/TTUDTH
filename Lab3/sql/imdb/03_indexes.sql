-- Index phục vụ các thí nghiệm tối ưu truy vấn trên SQLite (xem docs/QUERY_OPTIMIZATION.md).
-- Cả câu query "chậm" lẫn "nhanh" của mỗi cặp đều chạy trên CÙNG bộ index này;
-- khác biệt hiệu năng chỉ do cách VIẾT mệnh đề WHERE / GROUP BY / HAVING.

CREATE INDEX IF NOT EXISTS idx_basics_title      ON title_basics  (primary_title);
CREATE INDEX IF NOT EXISTS idx_basics_runtime    ON title_basics  (runtime_minutes);
CREATE INDEX IF NOT EXISTS idx_basics_year       ON title_basics  (start_year);
CREATE INDEX IF NOT EXISTS idx_basics_type_year  ON title_basics  (title_type, start_year);
CREATE INDEX IF NOT EXISTS idx_akas_title_region ON title_akas    (title_id, region);
CREATE INDEX IF NOT EXISTS idx_akas_ordering     ON title_akas    (ordering);
CREATE INDEX IF NOT EXISTS idx_ratings_votes     ON title_ratings (num_votes);
