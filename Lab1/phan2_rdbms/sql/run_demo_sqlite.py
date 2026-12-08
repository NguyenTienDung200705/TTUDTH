#!/usr/bin/env python3
"""Chạy toàn bộ bài thực hành SQL bằng SQLite (không cần cài MySQL/PostgreSQL).

Cách dùng:  python3 sql/run_demo_sqlite.py            # in kết quả ra màn hình
            python3 sql/run_demo_sqlite.py --check    # chỉ báo lỗi / thành công
"""
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(rel: str) -> str:
    return (HERE / rel).read_text(encoding="utf-8")


def split_statements(sql: str):
    """Tách script thành (tiêu_đề, câu_lệnh). Tiêu đề lấy từ dòng '-- Q<n>: ...'."""
    title = None
    buf = []
    for line in sql.splitlines():
        m = re.match(r"--\s*(Q\d+:.*)", line)
        if m:
            title = m.group(1).strip()
        if line.strip().startswith("--"):
            continue
        buf.append(line)
        if sqlite3.complete_statement("\n".join(buf)):
            stmt = "\n".join(buf).strip()
            if stmt:
                yield title, stmt
            buf = []


def print_table(cur: sqlite3.Cursor) -> None:
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    cells = [[("NULL" if v is None else str(v)) for v in r] for r in rows]
    widths = [max([len(c)] + [len(r[i]) for r in cells]) for i, c in enumerate(cols)]
    line = " | ".join(c.ljust(w) for c, w in zip(cols, widths))
    print(line)
    print("-+-".join("-" * w for w in widths))
    for r in cells:
        print(" | ".join(v.ljust(w) for v, w in zip(r, widths)))
    print(f"({len(rows)} dòng)\n")


def run_script(conn, sql: str, show: bool) -> int:
    n = 0
    for title, stmt in split_statements(sql):
        cur = conn.cursor()
        cur.execute(stmt)
        if cur.description:  # là câu SELECT
            n += 1
            if show:
                print(f"### {title or 'Truy vấn'}")
                print_table(cur)
    return n


def main() -> int:
    show = "--check" not in sys.argv
    # isolation_level=None để tự quản lý BEGIN/COMMIT/ROLLBACK trong script SQL
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.executescript(read("sqlite/01_schema.sql"))
    conn.executescript(read("02_data.sql"))
    q = run_script(conn, read("03_queries.sql"), show)
    t = run_script(conn, read("04_transaction_demo.sql"), show)
    conn.close()
    print(f"OK: chạy thành công {q + t} truy vấn SELECT.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
