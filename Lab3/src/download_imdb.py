#!/usr/bin/env python3
"""Tải bộ dữ liệu thật IMDb Non-Commercial Datasets từ https://datasets.imdbws.com/.

Mặc định tải 5 file cốt lõi vào data/imdb/ (tổng ~694 MiB nén, >45 triệu dòng;
mỗi file đều > 1 triệu dòng và có nhiều file > 10 triệu dòng):
  - title.basics.tsv.gz
  - name.basics.tsv.gz
  - title.ratings.tsv.gz
  - title.episode.tsv.gz
  - title.crew.tsv.gz

Dùng --all để tải thêm 2 file rất lớn (optional):
  - title.principals.tsv.gz (~793 MiB)
  - title.akas.tsv.gz (~525 MiB)

Ví dụ:
  python src/download_imdb.py
  python src/download_imdb.py --all
  python src/download_imdb.py --tables title.basics title.ratings title.episode
"""
import argparse
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = Path(os.environ.get("DATA_DIR", ROOT / "data" / "imdb"))
IMDB_BASE_URL = "https://datasets.imdbws.com"

CORE_FILES = [
    "title.basics.tsv.gz",
    "name.basics.tsv.gz",
    "title.ratings.tsv.gz",
    "title.episode.tsv.gz",
    "title.crew.tsv.gz",
]

OPTIONAL_FILES = [
    "title.principals.tsv.gz",
    "title.akas.tsv.gz",
]

ALL_FILES = CORE_FILES + OPTIONAL_FILES


def _normalize_name(name: str) -> str:
    base = name.removesuffix(".gz").removesuffix(".tsv")
    fname = f"{base}.tsv.gz"
    if fname not in ALL_FILES:
        raise ValueError(f"Không nhận diện được file IMDb: {name!r}. Hợp lệ: {', '.join(ALL_FILES)}")
    return fname


def download_file(url: str, dest: Path, force: bool = False) -> None:
    if dest.exists() and not force:
        print(f"[SKIP] Đã có {dest.name} ({dest.stat().st_size / 2**20:.1f} MiB)")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    t0 = time.perf_counter()
    last_print = 0.0

    def hook(block_num: int, block_size: int, total_size: int) -> None:
        nonlocal last_print
        now = time.perf_counter()
        downloaded = block_num * block_size
        if now - last_print < 0.5 and (total_size <= 0 or downloaded < total_size):
            return
        last_print = now
        speed = (downloaded / 2**20) / max(now - t0, 0.001)
        if total_size > 0:
            pct = min(100.0, downloaded * 100.0 / total_size)
            sys.stdout.write(
                f"\r  {dest.name}: {pct:5.1f}% ({downloaded / 2**20:.1f}/{total_size / 2**20:.1f} MiB, {speed:.2f} MiB/s)   "
            )
        else:
            sys.stdout.write(f"\r  {dest.name}: {downloaded / 2**20:.1f} MiB ({speed:.2f} MiB/s)   ")
        sys.stdout.flush()

    print(f"[GET] {url}", flush=True)
    try:
        urllib.request.urlretrieve(url, tmp, reporthook=hook)
        print("", flush=True)
        tmp.replace(dest)
        print(f"  OK {dest.name} ({dest.stat().st_size / 2**20:.1f} MiB trong {time.perf_counter() - t0:.1f}s)", flush=True)
    except Exception as exc:
        if tmp.exists():
            tmp.unlink()
        raise RuntimeError(f"Lỗi khi tải {url}: {exc}") from exc


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Thư mục đích (mặc định: data/imdb/)")
    ap.add_argument("--tables", nargs="*", help="Chỉ tải các file/bảng này (vd: title.basics title.ratings)")
    ap.add_argument("--all", action="store_true", help="Tải thêm title.principals và title.akas")
    ap.add_argument("--force", action="store_true", help="Tải lại dù file đã tồn tại")
    args = ap.parse_args()

    if args.tables:
        targets = [_normalize_name(t) for t in args.tables]
    elif args.all:
        targets = ALL_FILES
    else:
        targets = CORE_FILES

    print(f"Tải {len(targets)} file IMDb thật vào {args.out}")
    for fname in targets:
        download_file(f"{IMDB_BASE_URL}/{fname}", args.out / fname, force=args.force)
    print("Hoàn tất tải dữ liệu IMDb thật.")


if __name__ == "__main__":
    main()
