-- DDL SQLite cho IMDb Non-Commercial Datasets (https://datasets.imdbws.com).
-- Bảng trần (chưa có index/unique index để hỗ trợ đo nạp trước và nạp sau).

CREATE TABLE title_basics (
    tconst          TEXT     NOT NULL,
    title_type      TEXT,
    primary_title   TEXT,
    original_title  TEXT,
    is_adult        INTEGER,
    start_year      INTEGER,
    end_year        INTEGER,
    runtime_minutes INTEGER,
    genres          TEXT
);

CREATE TABLE title_ratings (
    tconst         TEXT    NOT NULL,
    average_rating REAL,
    num_votes      INTEGER
);

CREATE TABLE title_akas (
    title_id          TEXT     NOT NULL,
    ordering          INTEGER  NOT NULL,
    title             TEXT,
    region            TEXT,
    language          TEXT,
    types             TEXT,
    attributes        TEXT,
    is_original_title INTEGER
);

CREATE TABLE name_basics (
    nconst             TEXT    NOT NULL,
    primary_name       TEXT,
    birth_year         INTEGER,
    death_year         INTEGER,
    primary_profession TEXT,
    known_for_titles   TEXT
);

CREATE TABLE title_episode (
    tconst         TEXT    NOT NULL,
    parent_tconst  TEXT    NOT NULL,
    season_number  INTEGER,
    episode_number INTEGER
);

CREATE TABLE title_crew (
    tconst    TEXT NOT NULL,
    directors TEXT,
    writers   TEXT
);

CREATE TABLE title_principals (
    tconst     TEXT    NOT NULL,
    ordering   INTEGER NOT NULL,
    nconst     TEXT    NOT NULL,
    category   TEXT,
    job        TEXT,
    characters TEXT
);
