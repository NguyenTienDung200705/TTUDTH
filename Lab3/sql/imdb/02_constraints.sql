-- Ràng buộc duy nhất (tương đương PRIMARY KEY trên cột NOT NULL) cho SQLite.
-- Tách riêng khỏi 01_create_tables.sql để có thể tạo TRƯỚC hoặc SAU khi nạp dữ liệu.
CREATE UNIQUE INDEX title_basics_pkey     ON title_basics     (tconst);
CREATE UNIQUE INDEX title_ratings_pkey    ON title_ratings    (tconst);
CREATE UNIQUE INDEX title_akas_pkey       ON title_akas       (title_id, ordering);
CREATE UNIQUE INDEX name_basics_pkey      ON name_basics      (nconst);
CREATE UNIQUE INDEX title_episode_pkey    ON title_episode    (tconst);
CREATE UNIQUE INDEX title_crew_pkey       ON title_crew       (tconst);
CREATE UNIQUE INDEX title_principals_pkey ON title_principals (tconst, ordering);
