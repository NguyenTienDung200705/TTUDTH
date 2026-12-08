#!/usr/bin/env python3
"""Sinh dữ liệu GIẢ LẬP có cùng schema và định dạng file với IMDb Non-Commercial Datasets.

>>> Đây KHÔNG phải dữ liệu IMDb thật. Dùng khi không tải được datasets.imdbws.com. <<<
Nếu có file thật, chỉ cần đặt title.basics.tsv.gz, title.ratings.tsv.gz, title.episode.tsv.gz
(và tùy chọn name.basics.tsv.gz) vào data/imdb/ và bỏ qua script này; mọi script khác chạy y nguyên.

Mô phỏng (xấp xỉ, theo hiểu biết chung về dữ liệu IMDb, không phải số liệu đã kiểm chứng):
  * ~75% tiêu đề là tập phim (tvEpisode); số ít là movie/short/tvSeries/...
  * chỉ một phần nhỏ tiêu đề có rating; num_votes phân phối đuôi dài (Pareto)
  * title.episode nối tập phim -> series (một số series có rất nhiều tập)
  * mã tconst dạng 'tt0000001', giá trị thiếu là '\\N', dòng đầu là tiêu đề, TAB phân tách, nén gzip
  * một phần nhỏ tiêu đề chứa dấu nháy kép '"' và dấu '\\' (để kiểm tra loader không xử lý sai)

Dùng:  python src/generate_imdb_like.py                # 10 triệu title.basics (~19,6 triệu dòng tổng)
       python src/generate_imdb_like.py --titles 200000   # bản nhỏ
"""
import argparse
import csv
import gzip
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CHUNK = 1_000_000
NULL = "\\N"

TYPES = np.array(["tvEpisode", "short", "movie", "video", "tvSeries", "tvMovie", "tvMiniSeries",
                  "tvSpecial", "videoGame", "tvShort"])
TYPE_P = np.array([.70, .085, .065, .03, .022, .014, .006, .004, .003, .001])
RATED_P = np.array([.12, .06, .55, .25, .60, .40, .60, .30, .30, .10])   # xác suất có rating theo loại
GENRES = np.array(["Drama", "Comedy", "Documentary", "Action", "Romance", "Thriller", "Crime", "Horror",
                   "Adventure", "Family", "Animation", "Mystery", "Fantasy", "Sci-Fi", "Biography", "History",
                   "Music", "Musical", "War", "Western", "Sport", "News", "Reality-TV", "Talk-Show",
                   "Game-Show", "Adult", "Film-Noir", "Short"])
GENRE_P = np.array([.20, .16, .10, .07, .06, .05, .05, .04, .04, .03, .03, .03, .02, .02, .02, .015,
                    .015, .01, .01, .01, .01, .01, .01, .01, .005, .005, .003, .004])


def write_tsv_gz(path: Path, n: int, make_chunk, label: str) -> None:
    t0 = time.perf_counter()
    with gzip.open(path, "wt", encoding="utf-8", newline="", compresslevel=3) as f:
        for i, start in enumerate(range(0, n, CHUNK)):
            df = make_chunk(start, min(CHUNK, n - start))
            # quotechar là ký tự điều khiển không xuất hiện trong dữ liệu -> '"' và '\' được ghi nguyên văn
            df.to_csv(f, sep="\t", index=False, header=(i == 0), na_rep=NULL, lineterminator="\n",
                      quoting=csv.QUOTE_NONE, quotechar="\x01")
    print(f"{path.name:<24}{n:>12,} dòng  {time.perf_counter() - t0:6.1f}s  {path.stat().st_size / 2**20:7.1f} MiB", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--titles", type=int, default=10_000_000, help="số dòng title.basics")
    ap.add_argument("--seed", type=int, default=20261130)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "imdb")
    args = ap.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    N = args.titles

    # ---- khung dữ liệu chung: id (đã sắp), loại, cờ có rating ----
    ids = np.sort(rng.choice(int(N * 1.3), size=N, replace=False) + 1).astype(np.int32)
    tcode = rng.choice(len(TYPES), size=N, p=TYPE_P / TYPE_P.sum()).astype(np.int8)
    tconst_str = lambda a: np.char.add("tt", np.char.zfill(np.asarray(a).astype(str), 7))

    # từ vựng giả: ghép âm tiết
    syl = np.array(["ka", "lo", "mi", "ra", "ve", "to", "su", "ni", "da", "po", "zi", "he", "wa", "gu", "fe", "bo",
                    "ly", "ron", "mar", "tin", "sel", "dor", "van", "kes", "or", "an", "el", "is"])
    vocab = np.char.add(np.char.add(rng.choice(syl, 6000), rng.choice(syl, 6000)), rng.choice(syl, 6000))
    vocab = np.char.capitalize(vocab)

    def titles(m):
        w1, w2, w3 = (vocab[rng.integers(0, len(vocab), m)] for _ in range(3))
        pat = rng.choice(4, m, p=[.40, .25, .20, .15])
        t = np.where(pat == 0, np.char.add(np.char.add(w1, " "), w2),
            np.where(pat == 1, np.char.add(np.char.add(np.char.add("The ", w1), " "), w2),
            np.where(pat == 2, w1, np.char.add(np.char.add(np.char.add(np.char.add(w1, " "), w2), " "), w3))))
        t = t.astype(object)
        q = rng.random(m)
        t[q < 0.005] = ['"' + x + '"' for x in t[q < 0.005]]                 # 0,5%: tiêu đề bọc nháy kép
        t[(q >= 0.005) & (q < 0.0055)] = [x + " \\N x" for x in t[(q >= 0.005) & (q < 0.0055)]]  # 0,05%: có '\N' bên trong
        return t

    def genres(m):
        k = rng.choice([1, 2, 3], m, p=[.55, .30, .15])
        g = [GENRES[rng.choice(len(GENRES), m, p=GENRE_P / GENRE_P.sum())] for _ in range(3)]
        s = np.where(k == 1, g[0], np.where(k == 2, np.char.add(np.char.add(g[0], ","), g[1]),
                     np.char.add(np.char.add(np.char.add(np.char.add(g[0], ","), g[1]), ","), g[2]))).astype(object)
        s[rng.random(m) < 0.10] = None
        return s

    # ---- title.basics ----
    def basics(start, m):
        sl = slice(start, start + m)
        tc = tcode[sl]
        title = titles(m)
        year = np.minimum(1900 + (127 * rng.beta(5, 1.4, m)).astype(int), 2026)
        year_n = pd.array(year, dtype="Int64"); year_n[rng.random(m) < 0.05] = pd.NA
        end = pd.array(np.minimum(year + rng.integers(0, 15, m), 2026), dtype="Int64")
        end[(TYPES[tc] != "tvSeries") | (rng.random(m) < 0.5)] = pd.NA
        base = np.select([TYPES[tc] == "movie", TYPES[tc] == "short", TYPES[tc] == "tvEpisode"],
                         [rng.normal(100, 25, m), rng.normal(12, 8, m), rng.normal(40, 18, m)], rng.normal(60, 30, m))
        long_movie = (TYPES[tc] == "movie") & (rng.random(m) < 0.03)
        base = np.where(long_movie, rng.uniform(180, 450, m), base)
        rt = pd.array(np.clip(base, 1, 600).astype(int), dtype="Int64"); rt[rng.random(m) < 0.35] = pd.NA
        return pd.DataFrame({"tconst": tconst_str(ids[sl]), "titleType": TYPES[tc], "primaryTitle": title,
                             "originalTitle": title, "isAdult": (rng.random(m) < 0.03).astype(int),
                             "startYear": year_n, "endYear": end, "runtimeMinutes": rt, "genres": genres(m)})
    write_tsv_gz(out / "title.basics.tsv.gz", N, basics, "basics")

    # ---- title.ratings: Bernoulli theo loại ----
    rated = np.nonzero(rng.random(N) < RATED_P[tcode])[0]
    K = len(rated)

    def ratings(start, m):
        idx = rated[start:start + m]
        return pd.DataFrame({"tconst": tconst_str(ids[idx]),
                             "averageRating": np.round(np.clip(rng.normal(6.8, 1.3, m), 1, 10), 1),
                             "numVotes": np.minimum(5 + (rng.pareto(0.8, m) * 6).astype(np.int64), 3_000_000)})
    write_tsv_gz(out / "title.ratings.tsv.gz", K, ratings, "ratings")

    # ---- title.episode: mỗi tvEpisode thuộc một tvSeries (phân phối lệch: vài series có rất nhiều tập) ----
    ep_idx = np.nonzero(TYPES[tcode] == "tvEpisode")[0]
    series_idx = np.nonzero(TYPES[tcode] == "tvSeries")[0]
    E = len(ep_idx)

    def episodes(start, m):
        idx = ep_idx[start:start + m]
        parent = series_idx[(len(series_idx) * rng.random(m) ** 1.5).astype(int)]
        season = pd.array(1 + rng.exponential(2.0, m).astype(int), dtype="Int64"); season[rng.random(m) < 0.05] = pd.NA
        epno = pd.array(1 + rng.exponential(8.0, m).astype(int), dtype="Int64"); epno[rng.random(m) < 0.03] = pd.NA
        return pd.DataFrame({"tconst": tconst_str(ids[idx]), "parentTconst": tconst_str(ids[parent]),
                             "seasonNumber": season, "episodeNumber": epno})
    write_tsv_gz(out / "title.episode.tsv.gz", E, episodes, "episode")
    print(f"Xong. Tổng {N + K + E:,} dòng trong {out}")


if __name__ == "__main__":
    main()
