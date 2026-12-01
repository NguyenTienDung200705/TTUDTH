-- Khóa chính + khóa ngoại cho dữ liệu IMDb. Index phục vụ truy vấn nằm ở 03_indexes.sql.
ALTER TABLE title_basics     ADD CONSTRAINT title_basics_pkey     PRIMARY KEY (tconst);
ALTER TABLE name_basics      ADD CONSTRAINT name_basics_pkey      PRIMARY KEY (nconst);
ALTER TABLE title_ratings    ADD CONSTRAINT title_ratings_pkey    PRIMARY KEY (tconst);
ALTER TABLE title_episode    ADD CONSTRAINT title_episode_pkey    PRIMARY KEY (tconst);
ALTER TABLE title_principals ADD CONSTRAINT title_principals_pkey PRIMARY KEY (tconst, ordering);

ALTER TABLE title_ratings    ADD CONSTRAINT ratings_title_fk   FOREIGN KEY (tconst)        REFERENCES title_basics (tconst);
ALTER TABLE title_episode    ADD CONSTRAINT episode_title_fk   FOREIGN KEY (tconst)        REFERENCES title_basics (tconst);
ALTER TABLE title_episode    ADD CONSTRAINT episode_parent_fk  FOREIGN KEY (parent_tconst) REFERENCES title_basics (tconst);
ALTER TABLE title_principals ADD CONSTRAINT principals_title_fk FOREIGN KEY (tconst)       REFERENCES title_basics (tconst);
ALTER TABLE title_principals ADD CONSTRAINT principals_name_fk  FOREIGN KEY (nconst)       REFERENCES name_basics (nconst);
