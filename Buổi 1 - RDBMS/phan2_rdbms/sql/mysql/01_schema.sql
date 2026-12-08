-- ============================================================
-- Quản lý sinh viên – MYSQL 8
-- Chạy: mysql -u root -p < sql/mysql/01_schema.sql
-- ============================================================
DROP DATABASE IF EXISTS qlsv;
CREATE DATABASE qlsv CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE qlsv;

CREATE TABLE khoa (
    ma_khoa  VARCHAR(10)  PRIMARY KEY,
    ten_khoa VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE sinh_vien (
    ma_sv      INT          AUTO_INCREMENT PRIMARY KEY,
    ho_ten     VARCHAR(100) NOT NULL,
    ngay_sinh  DATE,
    ma_khoa    VARCHAR(10)  NOT NULL,
    email      VARCHAR(120) UNIQUE,
    CONSTRAINT fk_sv_khoa FOREIGN KEY (ma_khoa) REFERENCES khoa(ma_khoa)
) ENGINE=InnoDB;

CREATE TABLE mon_hoc (
    ma_mh      VARCHAR(10)  PRIMARY KEY,
    ten_mon    VARCHAR(100) NOT NULL,
    so_tin_chi INT          NOT NULL CHECK (so_tin_chi > 0),
    ma_khoa    VARCHAR(10)  NOT NULL,
    CONSTRAINT fk_mh_khoa FOREIGN KEY (ma_khoa) REFERENCES khoa(ma_khoa)
) ENGINE=InnoDB;

CREATE TABLE dang_ky (
    ma_sv  INT         NOT NULL,
    ma_mh  VARCHAR(10) NOT NULL,
    hoc_ky VARCHAR(10) NOT NULL,
    diem   DECIMAL(4,2) CHECK (diem BETWEEN 0 AND 10),
    PRIMARY KEY (ma_sv, ma_mh, hoc_ky),
    CONSTRAINT fk_dk_sv FOREIGN KEY (ma_sv) REFERENCES sinh_vien(ma_sv),
    CONSTRAINT fk_dk_mh FOREIGN KEY (ma_mh) REFERENCES mon_hoc(ma_mh)
) ENGINE=InnoDB;

CREATE INDEX idx_sv_khoa ON sinh_vien(ma_khoa);
CREATE INDEX idx_dk_mh   ON dang_ky(ma_mh);
