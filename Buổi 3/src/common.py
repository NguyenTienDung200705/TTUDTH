"""Cấu hình và hàm dùng chung cho hai cách nạp dữ liệu.

Hai script load_method1_insert.py và load_method2_copy.py dùng CÙNG schema, CÙNG file CSV,
CÙNG cách đo thời gian; chỉ khác phần "nạp dữ liệu" nên so sánh là công bằng.
"""
import argparse
import json
import os
import platform
import re
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
# Chọn bộ dữ liệu bằng biến môi trường DATASET: "shop" (tổng hợp, mặc định) hoặc "imdb" (dữ liệu thật)
DATASET = os.environ.get("DATASET", "shop")
if DATASET not in ("shop", "imdb"):
    raise SystemExit(f"DATASET phải là 'shop' hoặc 'imdb', nhận được: {DATASET!r}")
_sub = "" if DATASET == "shop" else "imdb"
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data" / _sub))
SQL_DIR = ROOT / "sql" / _sub
RESULTS_DIR = ROOT / "results" / _sub

# Chuỗi kết nối; ghi đè bằng biến môi trường DATABASE_URL
# ví dụ: postgresql://user:pass@localhost:5432/bigdata
DSN = os.environ.get("DATABASE_URL", "host=127.0.0.1 port=5433 dbname=bigdata user=postgres")


def _nullable(fn):
    return lambda s: None if s == "" else fn(s)


# Mỗi bảng: tên, file CSV, danh sách (cột, hàm chuyển kiểu từ chuỗi CSV).
# Thứ tự trong TABLES là thứ tự nạp: bảng cha trước, bảng con sau (để thỏa khóa ngoại).
SHOP_TABLES = [
    dict(name="customers", file="customers.csv", columns=[
        ("customer_id", int), ("full_name", str), ("email", str), ("city", str), ("signup_date", str)]),
    dict(name="products", file="products.csv", columns=[
        ("product_id", int), ("name", str), ("category", str), ("price", Decimal)]),
    dict(name="orders", file="orders.csv", columns=[
        ("order_id", int), ("customer_id", int), ("order_date", str), ("status", str)]),
    dict(name="order_items", file="order_items.csv", columns=[
        ("item_id", int), ("order_id", int), ("product_id", int), ("quantity", int), ("unit_price", Decimal)]),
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
    import gzip
    if path.suffix == ".gz":
        return gzip.open(path, "rb") if binary else gzip.open(path, "rt", encoding="utf-8", newline="")
    return open(path, "rb") if binary else open(path, newline="", encoding="utf-8")


def base_parser(description: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--schema", required=True, help="tên schema PostgreSQL sẽ tạo mới (vd: m1)")
    ap.add_argument("--defer-constraints", action="store_true",
                    help="nạp dữ liệu TRƯỚC, rồi mới tạo khóa/ràng buộc/index (nhanh hơn)")
    ap.add_argument("--tables", nargs="*", help="chỉ nạp các bảng này (mặc định: tất cả)")
    ap.add_argument("--limit", type=int, default=0, help="chỉ nạp tối đa N dòng mỗi bảng (0 = tất cả); dùng để đo mẫu. "
                         "Chỉ dùng với bảng không phụ thuộc khóa ngoại (customers, products, events), "
                         "nếu không các bảng con sẽ vi phạm khóa ngoại. Cách 1 làm tròn LÊN theo kích thước lô (--batch-size)")
    return ap


def connect(schema: str) -> psycopg.Connection:
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", schema):
        raise SystemExit(f"Tên schema không hợp lệ: {schema!r}")
    conn = psycopg.connect(DSN, autocommit=True)
    conn.execute(f"SET search_path TO {schema}")
    return conn


def run_sql_file(conn, name: str) -> float:
    t = time.perf_counter()
    conn.execute((SQL_DIR / name).read_text(encoding="utf-8"))
    return time.perf_counter() - t


def run(method: str, args, load_table_fn) -> dict:
    """Khung chạy chung: tạo schema -> (ràng buộc) -> nạp từng bảng -> (ràng buộc) -> đo kích thước."""
    # Mặc định bỏ qua bảng "optional" (rất lớn) trừ khi được chỉ định rõ bằng --tables
    tables = [t for t in TABLES if (t["name"] in args.tables if args.tables else not t.get("optional"))]
    missing = [t["file"] for t in tables if not (DATA_DIR / t["file"]).exists()]
    if missing:
        raise SystemExit(f"Thiếu file dữ liệu trong {DATA_DIR}: {', '.join(missing)}")
    conn = connect("public")
    conn.execute(f"DROP SCHEMA IF EXISTS {args.schema} CASCADE")
    conn.execute(f"CREATE SCHEMA {args.schema}")
    conn.close()
    conn = connect(args.schema)

    result = {
        "method": method, "schema": args.schema, "defer_constraints": args.defer_constraints,
        "limit": args.limit, "started": datetime.now().isoformat(timespec="seconds"),
        "host": f"{platform.system()} {platform.release()}, Python {platform.python_version()}",
        "postgres": conn.execute("SHOW server_version").fetchone()[0],
        "tables": {}, "timing": {},
    }
    result["timing"]["create_tables_s"] = round(run_sql_file(conn, "01_create_tables.sql"), 3)
    if not args.defer_constraints:
        result["timing"]["constraints_before_load_s"] = round(run_sql_file(conn, "02_constraints.sql"), 3)

    t_load = time.perf_counter()
    for t in tables:
        path = DATA_DIR / t["file"]
        t0 = time.perf_counter()
        rows = load_table_fn(conn, t, path, args.limit)
        dt = time.perf_counter() - t0
        result["tables"][t["name"]] = {"rows": rows, "seconds": round(dt, 2), "rows_per_s": round(rows / dt)}
        print(f"[{method}] {t['name']:<12} {rows:>12,} dòng  {dt:8.1f}s  {rows/dt:>10,.0f} dòng/s", flush=True)
    result["timing"]["load_only_s"] = round(time.perf_counter() - t_load, 2)

    if args.defer_constraints:
        result["timing"]["constraints_after_load_s"] = round(run_sql_file(conn, "02_constraints.sql"), 2)
        print(f"[{method}] tạo khóa/ràng buộc/index sau khi nạp: {result['timing']['constraints_after_load_s']}s", flush=True)

    conn.execute("ANALYZE")
    # Tổng = tạo bảng + ràng buộc (trước hoặc sau) + nạp dữ liệu (ANALYZE không tính)
    result["timing"]["total_s"] = round(sum(v for k, v in result["timing"].items() if k != "total_s"), 2)
    size = conn.execute(
        "SELECT pg_size_pretty(sum(pg_total_relation_size(c.oid))), sum(pg_total_relation_size(c.oid)) "
        "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
        "WHERE n.nspname = %s AND c.relkind = 'r'", (args.schema,)).fetchone()
    result["db_size"], result["db_size_bytes"] = size[0], int(size[1])
    result["total_rows"] = sum(v["rows"] for v in result["tables"].values())
    conn.close()

    suffix = "_deferred" if args.defer_constraints else ""
    if args.limit:
        suffix += f"_limit{args.limit}"
    out = RESULTS_DIR / f"{method}{suffix}.json"
    RESULTS_DIR.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{method}] TỔNG (gồm tạo bảng + ràng buộc): {result['timing']['total_s']}s; "
          f"{result['total_rows']:,} dòng; dung lượng {result['db_size']} -> {out.name}", flush=True)
    return result
