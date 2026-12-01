#!/usr/bin/env python3
"""Đo CPU của tiến trình Python (phía client) khi nạp N dòng của một bảng vào SQLite bằng từng cách.

Dùng:
  python src/measure_cpu.py
  python src/measure_cpu.py --table title_basics --limit 500000
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from common import DATASET, RESULTS_DIR, db_path_for

HERE = Path(__file__).resolve().parent


def run_with_cpu(script_name: str, schema: str, table: str, rows: int) -> tuple[float, float]:
    t0 = time.perf_counter()
    cmd = [sys.executable, str(HERE / script_name), "--schema", schema, "--tables", table, "--limit", str(rows)]
    if hasattr(os, "wait4"):
        p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        _, status, ru = os.wait4(p.pid, 0)
        wall = time.perf_counter() - t0
        err = p.stderr.read().decode(errors="replace")
        if status != 0:
            raise SystemExit(f"{script_name} lỗi:\n{err[-600:]}")
        return wall, ru.ru_utime + ru.ru_stime

    wrapper = (
        "import runpy, sys, time; "
        "sys.argv = sys.argv[1:]; "
        "runpy.run_path(sys.argv[0], run_name='__main__'); "
        "print(f'__CPU__={time.process_time():.6f}', file=sys.stderr)"
    )
    proc = subprocess.run([sys.executable, "-c", wrapper, *cmd[1:]],
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    wall = time.perf_counter() - t0
    if proc.returncode != 0:
        raise SystemExit(f"{script_name} lỗi:\n{proc.stderr[-600:]}")
    cpu = 0.0
    for line in proc.stderr.splitlines():
        if line.startswith("__CPU__="):
            cpu = float(line.split("=", 1)[1])
    return wall, cpu


def main() -> None:
    default_table = "title_basics" if DATASET == "imdb" else "events"
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--table", default=default_table, help=f"bảng để đo (mặc định: {default_table})")
    ap.add_argument("--limit", type=int, default=500_000, help="số dòng cần nạp (mặc định: 500,000)")
    args = ap.parse_args()

    for script in ["load_method1_insert.py", "load_method2_copy.py"]:
        schema = "cpu_" + script.split("_")[1][:7]
        wall, cpu = run_with_cpu(script, schema, args.table, args.limit)
        print(f"{script:<24} wall={wall:5.1f}s  python_cpu={cpu:5.1f}s  => Python bận {100 * cpu / wall:3.0f}% thời gian")
        db = db_path_for(schema)
        for ext in ("", "-wal", "-shm"):
            p = Path(str(db) + ext)
            if p.exists():
                p.unlink()
        for f in RESULTS_DIR.glob(f"*limit{args.limit}*.json"):
            f.unlink()


if __name__ == "__main__":
    main()
