#!/usr/bin/env python3
"""CÁCH 2 – Nạp hàng loạt (bulk load) bằng sqlite3 CLI (.import).

Thay vì vòng lặp INSERT từng dòng trong Python, dữ liệu được đẩy thẳng vào bộ phân tích C
của `sqlite3` CLI thông qua `.import` (chế độ `ascii` tách TAB cho IMDb, `csv` cho dữ liệu shop),
rồi chuyển kiểu và đổi `\\N` -> NULL ngay trong SQLite.

Ví dụ:
    python src/load_method2_copy.py --schema m2
    python src/load_method2_copy.py --schema m3 --defer-constraints
"""
import subprocess
import tempfile
from pathlib import Path

from common import base_parser, find_sqlite3_cli, open_source, run


def _cast_expr(col: str, conv_name: str, is_tsv: bool) -> str:
    if is_tsv:
        base = f"NULLIF({col}, '\\N')"
    else:
        base = f"NULLIF({col}, '')"
    if conv_name == "int":
        return f"CAST({base} AS INTEGER)"
    if conv_name == "float":
        return f"CAST({base} AS REAL)"
    return base


def _conv_kind(fn) -> str:
    name = getattr(fn, "__name__", "")
    if fn is int or name in ("nint",):
        return "int"
    if fn is float or name in ("nfloat",):
        return "float"
    return "str"


def load_table(conn, table, path, limit, db_file):
    sqlite_bin = find_sqlite3_cli()
    is_tsv = table.get("fmt") == "tsv"
    cols = [c for c, _ in table["columns"]]
    stage_cols = ", ".join(f"{c} TEXT" for c in cols)
    select_exprs = ", ".join(_cast_expr(c, _conv_kind(fn), is_tsv) for c, fn in table["columns"])
    col_list = ", ".join(cols)

    # Ghi dữ liệu đã giải nén (và cắt --limit nếu có) ra file tạm để sqlite3 .import đọc thẳng
    conn.commit()
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_data = Path(tmpdir) / f"{table['name']}.dat"
        with open_source(path, binary=True) as fin, open(tmp_data, "wb") as fout:
            fin.readline()  # bỏ dòng tiêu đề
            if limit:
                for i, line in enumerate(fin):
                    if i >= limit:
                        break
                    fout.write(line)
            else:
                while chunk := fin.read(4 << 20):
                    fout.write(chunk)

        mode_cmds = (
            ".mode ascii\n.separator \"\\t\" \"\\n\"\n"
            if is_tsv else
            ".mode csv\n"
        )
        script = (
            "PRAGMA journal_mode = WAL;\n"
            "PRAGMA synchronous = NORMAL;\n"
            "PRAGMA temp_store = MEMORY;\n"
            f"CREATE TEMP TABLE _stage ({stage_cols});\n"
            f"{mode_cmds}"
            f".import {tmp_data.as_posix()} _stage\n"
            f"INSERT INTO {table['name']} ({col_list}) SELECT {select_exprs} FROM _stage;\n"
            "DROP TABLE _stage;\n"
        )
        proc = subprocess.run([sqlite_bin, db_file.name], cwd=str(db_file.parent), input=script, text=True, capture_output=True)
        if proc.returncode != 0:
            raise SystemExit(f"Lỗi sqlite3 .import bảng {table['name']}:\n{proc.stderr}")

    return conn.execute(f"SELECT count(*) FROM {table['name']}").fetchone()[0]


if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    method = "method2_copy"
    run(method, args, load_table)
