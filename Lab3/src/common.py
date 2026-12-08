"""Cấu hình và hàm dùng chung cho hai cách nạp dữ liệu vào SQLite.

Hai script load_method1_insert.py và load_method2_copy.py dùng CÙNG schema, CÙNG file dữ liệu,
CÙNG cách đo thời gian; chỉ khác phần "nạp dữ liệu" nên so sánh là công bằng.
"""
import argparse
import gzip
import json
import os
import platform
import re
import shutil
import sqlite3
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Chọn bộ dữ liệu bằng biến môi trường DATASET: "imdb" (dữ liệu thật, mặc định) hoặc "shop" (tổng hợp)
DATASET = os.environ.get("DATASET", "imdb")
if DATASET not in ("shop", "imdb"):
    raise SystemExit(f"DATASET phải là 'shop' hoặc 'imdb', nhận được: {DATASET!r}")
_sub = "" if DATASET == "shop" else "imdb"
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data" / _sub))
DB_DIR = Path(os.environ.get("DB_DIR", ROOT / "data" / "db"))
SQL_DIR = ROOT / "sql" / _sub
RESULTS_DIR = ROOT / "results" / _sub


def find_sqlite3_cli() -> str:
    """Tìm binary sqlite3 CLI để dùng cho bulk import (.import)."""
    candidates = [
        os.environ.get("SQLITE3_BIN"),
        shutil.which("sqlite3"),
        r"C:\msys64\mingw64\bin\sqlite3.exe",
        r"D:\Application\miniconda\Library\bin\sqlite3.exe",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    raise SystemExit("Không tìm thấy sqlite3 CLI. Đặt biến môi trường SQLITE3_BIN hoặc thêm sqlite3 vào PATH.")


def _nullable(fn):
    return lambda s: None if s == "" else fn(s)


SHOP_TABLES = [
    dict(name="customers", file="customers.csv", columns=[
        ("customer_id", int), ("full_name", str), ("email", str), ("city", str), ("signup_date", str)]),
    dict(name="products", file="products.csv", columns=[
        ("product_id", int), ("name", str), ("category", str), ("price", float)]),
    dict(name="orders", file="orders.csv", columns=[
        ("order_id", int), ("customer_id", int), ("order_date", str), ("status", str)]),
    dict(name="order_items", file="order_items.csv", columns=[
        ("item_id", int), ("order_id", int), ("product_id", int), ("quantity", int), ("unit_price", float)]),
    dict(name="reviews", file="reviews.csv", columns=[
        ("review_id", int), ("customer_id", int), ("product_id", int), ("rating", int),
        ("comment", _nullable(str)), ("created_at", str)]),
    dict(name="events", file="events.csv", columns=[
        ("event_id", int), ("customer_id", int), ("event_type", str),
        ("product_id", _nullable(int)), ("event_ts", str)]),
]

from imdb_tables import IMDB_TABLES  # noqa: E402

TABLES = SHOP_TABLES if DATASET == "shop" else IMDB_TABLES


def open_source(path: Path, binary: bool = False):
    """Mở file nguồn; tự giải nén nếu là .gz (giải nén dạng luồng, không nạp cả file vào RAM)."""
    if path.suffix == ".gz":
        return gzip.open(path, "rb") if binary else gzip.open(path, "rt", encoding="utf-8", newline="")
    return open(path, "rb") if binary else open(path, newline="", encoding="utf-8")


def base_parser(description: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--schema", required=True, help="tên file CSDL SQLite trong data/db/<schema>.db (vd: m1, imdb)")
    ap.add_argument("--defer-constraints", action="store_true",
                    help="nạp dữ liệu TRƯỚC, rồi mới tạo khóa/index (nhanh hơn)")
    ap.add_argument("--tables", nargs="*", help="chỉ nạp các bảng này (mặc định: các bảng cốt lõi)")
    ap.add_argument("--limit", type=int, default=0,
                    help="chỉ nạp tối đa N dòng mỗi bảng (0 = tất cả); dùng để đo mẫu nhanh")
    return ap


def db_path_for(schema: str) -> Path:
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", schema):
        raise SystemExit(f"Tên schema/DB không hợp lệ: {schema!r}")
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return DB_DIR / f"{schema}.db"


def connect(schema: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path_for(schema))
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA cache_size = -131072")  # ~128 MB cache
    conn.execute("PRAGMA case_sensitive_like = ON")
    return conn


def run_sql_file(conn: sqlite3.Connection, name: str) -> float:
    t = time.perf_counter()
    conn.executescript((SQL_DIR / name).read_text(encoding="utf-8"))
    return time.perf_counter() - t


def _fmt_bytes(n: int) -> str:
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def run(method: str, args, load_table_fn) -> dict:
    """Khung chạy chung: tạo DB mới -> (khóa/index) -> nạp từng bảng -> (khóa/index) -> ANALYZE."""
    tables = [t for t in TABLES if (t["name"] in args.tables if args.tables else not t.get("optional"))]
    missing = [t["file"] for t in tables if not (DATA_DIR / t["file"]).exists()]
    if missing:
        hint = "\nHãy chạy: python src/download_imdb.py" if DATASET == "imdb" else ""
        raise SystemExit(f"Thiếu file dữ liệu trong {DATA_DIR}: {', '.join(missing)}{hint}")

    db_file = db_path_for(args.schema)
    for ext in ("", "-wal", "-shm"):
        p = Path(str(db_file) + ext)
        if p.exists():
            p.unlink()

    conn = connect(args.schema)
    result = {
        "method": method, "schema": args.schema, "defer_constraints": args.defer_constraints,
        "limit": args.limit, "started": datetime.now().isoformat(timespec="seconds"),
        "host": f"{platform.system()} {platform.release()}, Python {platform.python_version()}",
        "sqlite": sqlite3.sqlite_version,
        "tables": {}, "timing": {},
    }
    result["timing"]["create_tables_s"] = round(run_sql_file(conn, "01_create_tables.sql"), 3)
    if not args.defer_constraints:
        result["timing"]["constraints_before_load_s"] = round(run_sql_file(conn, "02_constraints.sql"), 3)

    t_load = time.perf_counter()
    for t in tables:
        path = DATA_DIR / t["file"]
        t0 = time.perf_counter()
        rows = load_table_fn(conn, t, path, args.limit, db_file)
        dt = max(time.perf_counter() - t0, 0.0001)
        result["tables"][t["name"]] = {"rows": rows, "seconds": round(dt, 2), "rows_per_s": round(rows / dt)}
        print(f"[{method}] {t['name']:<14} {rows:>12,} dòng  {dt:8.1f}s  {rows/dt:>10,.0f} dòng/s", flush=True)
    result["timing"]["load_only_s"] = round(time.perf_counter() - t_load, 2)

    if args.defer_constraints:
        result["timing"]["constraints_after_load_s"] = round(run_sql_file(conn, "02_constraints.sql"), 2)
        print(f"[{method}] tạo khóa/index sau khi nạp: {result['timing']['constraints_after_load_s']}s", flush=True)

    conn.execute("ANALYZE")
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()

    result["timing"]["total_s"] = round(sum(v for k, v in result["timing"].items() if k != "total_s"), 2)
    size_bytes = db_file.stat().st_size
    result["db_size"], result["db_size_bytes"] = _fmt_bytes(size_bytes), size_bytes
    result["total_rows"] = sum(v["rows"] for v in result["tables"].values())

    suffix = "_deferred" if args.defer_constraints else ""
    if args.limit:
        suffix += f"_limit{args.limit}"
    out = RESULTS_DIR / f"{method}{suffix}.json"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{method}] TỔNG (gồm tạo bảng + khóa): {result['timing']['total_s']}s; "
          f"{result['total_rows']:,} dòng; dung lượng {result['db_size']} -> {out.name}", flush=True)
    return result
