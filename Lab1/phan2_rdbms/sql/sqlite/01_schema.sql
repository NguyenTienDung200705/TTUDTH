-- ============================================================
-- Quản lý sinh viên – SQLITE (dùng cho run_demo_sqlite.py)
-- ============================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS dang_ky;
DROP TABLE IF EXISTS mon_hoc;
DROP TABLE IF EXISTS sinh_vien;
DROP TABLE IF EXISTS khoa;

CREATE TABLE khoa (
    ma_khoa  TEXT PRIMARY KEY,
    ten_khoa TEXT NOT NULL
);

CREATE TABLE sinh_vien (
    ma_sv     INTEGER PRIMARY KEY AUTOINCREMENT,
    ho_ten    TEXT NOT NULL,
    ngay_sinh TEXT,
    ma_khoa   TEXT NOT NULL REFERENCES khoa(ma_khoa),
    email     TEXT UNIQUE
);

CREATE TABLE mon_hoc (
    ma_mh      TEXT PRIMARY KEY,
    ten_mon    TEXT NOT NULL,
    so_tin_chi INTEGER NOT NULL CHECK (so_tin_chi > 0),
    ma_khoa    TEXT NOT NULL REFERENCES khoa(ma_khoa)
);

CREATE TABLE dang_ky (
    ma_sv  INTEGER NOT NULL REFERENCES sinh_vien(ma_sv),
    ma_mh  TEXT    NOT NULL REFERENCES mon_hoc(ma_mh),
    hoc_ky TEXT    NOT NULL,
    diem   NUMERIC CHECK (diem BETWEEN 0 AND 10),
    PRIMARY KEY (ma_sv, ma_mh, hoc_ky)
);

CREATE INDEX idx_sv_khoa ON sinh_vien(ma_khoa);
CREATE INDEX idx_dk_mh   ON dang_ky(ma_mh);
