"""Định nghĩa bảng cho dữ liệu THẬT: IMDb Non-Commercial Datasets (https://datasets.imdbws.com).

Định dạng file IMDb: TSV (phân tách bằng TAB), nén .gz, dòng đầu là tiêu đề, giá trị thiếu là '\\N'.
Trong dữ liệu có thể có dấu nháy kép '"' và dấu gạch chéo ngược '\\' nằm trong nội dung, nên
KHÔNG dùng quy tắc nháy CSV thông thường (xem load_method1/2).

3 bảng mặc định (đều có sẵn trong data/imdb/, mỗi bảng > 1 triệu dòng, tổng > 60 triệu dòng):
  - title_basics  (title.basics.tsv.gz)
  - title_ratings (title.ratings.tsv.gz)
  - title_akas    (title.akas.tsv.gz)

Các bảng khác (optional=True) được nạp khi chỉ định rõ qua --tables.
"""
from pathlib import Path

NULL = "\\N"


def nstr(s):
    return None if s == NULL else s


def nint(s):
    return None if s == NULL else int(s)


def nfloat(s):
    return None if s == NULL else float(s)


IMDB_TABLES = [
    dict(name="title_basics", file="title.basics.tsv.gz", fmt="tsv", columns=[
        ("tconst", str), ("title_type", nstr), ("primary_title", nstr), ("original_title", nstr),
        ("is_adult", nint), ("start_year", nint), ("end_year", nint), ("runtime_minutes", nint),
        ("genres", nstr)]),
    dict(name="title_ratings", file="title.ratings.tsv.gz", fmt="tsv", columns=[
        ("tconst", str), ("average_rating", nfloat), ("num_votes", nint)]),
    dict(name="title_akas", file="title.akas.tsv.gz", fmt="tsv", columns=[
        ("title_id", str), ("ordering", int), ("title", nstr), ("region", nstr),
        ("language", nstr), ("types", nstr), ("attributes", nstr), ("is_original_title", nint)]),
    # Các bảng mở rộng (chỉ nạp khi chỉ định rõ --tables)
    dict(name="name_basics", file="name.basics.tsv.gz", fmt="tsv", optional=True, columns=[
        ("nconst", str), ("primary_name", nstr), ("birth_year", nint), ("death_year", nint),
        ("primary_profession", nstr), ("known_for_titles", nstr)]),
    dict(name="title_episode", file="title.episode.tsv.gz", fmt="tsv", optional=True, columns=[
        ("tconst", str), ("parent_tconst", str), ("season_number", nint), ("episode_number", nint)]),
    dict(name="title_crew", file="title.crew.tsv.gz", fmt="tsv", optional=True, columns=[
        ("tconst", str), ("directors", nstr), ("writers", nstr)]),
    dict(name="title_principals", file="title.principals.tsv.gz", fmt="tsv", optional=True, columns=[
        ("tconst", str), ("ordering", int), ("nconst", str), ("category", nstr),
        ("job", nstr), ("characters", nstr)]),
]
