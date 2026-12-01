-- Index phục vụ các thí nghiệm tối ưu truy vấn (xem docs/QUERY_OPTIMIZATION.md).
-- Cả câu query "chậm" lẫn "nhanh" của mỗi cặp đều chạy trên CÙNG bộ index này;
-- khác biệt hiệu năng chỉ do cách VIẾT mệnh đề WHERE / GROUP BY / HAVING.

-- text_pattern_ops: bắt buộc để index B-tree phục vụ được LIKE 'tiền_tố%' khi collation của CSDL KHÔNG phải "C"
-- (vd. C.UTF-8, en_US.UTF-8, vi_VN.UTF-8). Index này KHÔNG phục vụ phép so sánh thứ tự (<, >) theo collation.
CREATE INDEX idx_basics_title     ON title_basics (primary_title text_pattern_ops);
CREATE INDEX idx_basics_runtime   ON title_basics (runtime_minutes);
CREATE INDEX idx_basics_year      ON title_basics (start_year);
CREATE INDEX idx_basics_type_year ON title_basics (title_type, start_year);
CREATE INDEX idx_episode_parent   ON title_episode (parent_tconst);
CREATE INDEX idx_episode_season   ON title_episode (season_number);
CREATE INDEX idx_episode_parent_season ON title_episode (parent_tconst, season_number);
CREATE INDEX idx_ratings_votes    ON title_ratings (num_votes);
