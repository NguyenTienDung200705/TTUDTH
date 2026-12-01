"""Định nghĩa bảng cho dữ liệu THẬT: IMDb Non-Commercial Datasets (https://datasets.imdbws.com).

Định dạng file IMDb: TSV (phân tách bằng TAB), nén .gz, dòng đầu là tiêu đề, giá trị thiếu là '\\N'.
Trong dữ liệu có thể có dấu nháy kép '"' và dấu gạch chéo ngược '\\' nằm trong nội dung, nên
KHÔNG dùng quy tắc nháy CSV thông thường (xem load_method1/2).

Mỗi bảng: name, file, columns [(tên cột trong DB, hàm chuyển kiểu)], optional (bỏ qua nếu không chỉ định --tables).
Cột được ánh xạ THEO VỊ TRÍ với cột của file (đúng thứ tự trong tệp IMDb).
"""
from decimal import Decimal

NULL = "\\N"


def nstr(s):
    return None if s == NULL else s


def nint(s):
    return None if s == NULL else int(s)


def ndec(s):
    return None if s == NULL else Decimal(s)


IMDB_TABLES = [
    dict(name="title_basics", file="title.basics.tsv.gz", fmt="tsv", columns=[
        ("tconst", str), ("title_type", nstr), ("primary_title", nstr), ("original_title", nstr),
        ("is_adult", nint), ("start_year", nint), ("end_year", nint), ("runtime_minutes", nint),
        ("genres", nstr)]),
    dict(name="name_basics", file="name.basics.tsv.gz", fmt="tsv", columns=[
        ("nconst", str), ("primary_name", nstr), ("birth_year", nint), ("death_year", nint),
        ("primary_profession", nstr), ("known_for_titles", nstr)]),
    dict(name="title_ratings", file="title.ratings.tsv.gz", fmt="tsv", columns=[
        ("tconst", str), ("average_rating", ndec), ("num_votes", nint)]),
    dict(name="title_episode", file="title.episode.tsv.gz", fmt="tsv", columns=[
        ("tconst", str), ("parent_tconst", str), ("season_number", nint), ("episode_number", nint)]),
    # Rất lớn (hàng chục triệu dòng, vài GB): chỉ nạp khi chỉ định rõ --tables title_principals
    dict(name="title_principals", file="title.principals.tsv.gz", fmt="tsv", optional=True, columns=[
        ("tconst", str), ("ordering", nint), ("nconst", str), ("category", nstr),
        ("job", nstr), ("characters", nstr)]),
]
