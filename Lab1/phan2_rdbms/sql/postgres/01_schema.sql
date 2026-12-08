-- ============================================================
-- Quản lý sinh viên – POSTGRESQL
-- Chạy: createdb -U postgres qlsv
--       psql -U postgres -d qlsv -f sql/postgres/01_schema.sql
-- ============================================================
DROP TABLE IF EXISTS dang_ky  CASCADE;
DROP TABLE IF EXISTS mon_hoc  CASCADE;
DROP TABLE IF EXISTS sinh_vien CASCADE;
DROP TABLE IF EXISTS khoa     CASCADE;

CREATE TABLE khoa (
    ma_khoa  VARCHAR(10)  PRIMARY KEY,
    ten_khoa VARCHAR(100) NOT NULL
);

CREATE TABLE sinh_vien (
    ma_sv      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ho_ten     VARCHAR(100) NOT NULL,
    ngay_sinh  DATE,
    ma_khoa    VARCHAR(10)  NOT NULL REFERENCES khoa(ma_khoa),
    email      VARCHAR(120) UNIQUE
);

CREATE TABLE mon_hoc (
    ma_mh      VARCHAR(10)  PRIMARY KEY,
    ten_mon    VARCHAR(100) NOT NULL,
    so_tin_chi INT          NOT NULL CHECK (so_tin_chi > 0),
    ma_khoa    VARCHAR(10)  NOT NULL REFERENCES khoa(ma_khoa)
);

CREATE TABLE dang_ky (
    ma_sv  INT         NOT NULL REFERENCES sinh_vien(ma_sv),
    ma_mh  VARCHAR(10) NOT NULL REFERENCES mon_hoc(ma_mh),
    hoc_ky VARCHAR(10) NOT NULL,
    diem   NUMERIC(4,2) CHECK (diem BETWEEN 0 AND 10),
    PRIMARY KEY (ma_sv, ma_mh, hoc_ky)
);

CREATE INDEX idx_sv_khoa ON sinh_vien(ma_khoa);
CREATE INDEX idx_dk_mh   ON dang_ky(ma_mh);
