-- DDL cho IMDb Non-Commercial Datasets (https://datasets.imdbws.com) – schema theo tài liệu của IMDb.
-- Tên cột đổi sang snake_case; thứ tự cột GIỮ NGUYÊN như trong file (loader ánh xạ theo vị trí).

CREATE TABLE title_basics (
    tconst          text     NOT NULL,   -- vd. tt0111161
    title_type      text,                -- movie, short, tvSeries, tvEpisode, ...
    primary_title   text,
    original_title  text,
    is_adult        smallint,
    start_year      integer,
    end_year        integer,
    runtime_minutes integer,
    genres          text                 -- tối đa 3 thể loại, ngăn bởi dấu phẩy
);

CREATE TABLE name_basics (
    nconst             text    NOT NULL,
    primary_name       text,
    birth_year         integer,
    death_year         integer,
    primary_profession text,
    known_for_titles   text
);

CREATE TABLE title_ratings (
    tconst         text          NOT NULL,
    average_rating numeric(3,1),
    num_votes      integer
);

CREATE TABLE title_episode (
    tconst         text    NOT NULL,     -- id của tập phim
    parent_tconst  text    NOT NULL,     -- id của series chứa tập đó
    season_number  integer,
    episode_number integer
);

CREATE TABLE title_principals (          -- rất lớn; chỉ nạp khi cần
    tconst     text    NOT NULL,
    ordering   integer NOT NULL,
    nconst     text    NOT NULL,
    category   text,
    job        text,
    characters text
);
