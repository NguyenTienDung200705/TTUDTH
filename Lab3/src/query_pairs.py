"""Các cặp query CÙNG OUTPUT nhưng KHÁC HIỆU NĂNG trên SQLite, chỉ khác nhau ở một mệnh đề (WHERE / GROUP BY / HAVING).

Mỗi cặp được sinh từ MỘT khuôn chung `base` có chỗ trống {X}: câu 'slow' và 'fast' chỉ khác đúng phần
thay vào {X}, nên chắc chắn không có khác biệt nào khác ngoài mệnh đề đang xét.
Cả hai câu chạy trên cùng bộ index (sql/imdb/03_indexes.sql), với PRAGMA case_sensitive_like = ON.

Dữ liệu: bộ IMDb thật (title_basics, title_ratings, title_akas trong SQLite DB data/db/imdb.db).
"""

PAIRS = [
    # ------------------------------------------------------------------ WHERE
    dict(
        id="W1", clause="WHERE", title="Lọc theo tiền tố chuỗi: hàm trên cột (substr) so với LIKE 'tiền_tố%'",
        base="SELECT tconst, primary_title, start_year\nFROM title_basics\n{X}",
        slow="WHERE substr(primary_title, 1, 8) = 'Star War'",
        fast="WHERE primary_title LIKE 'Star War%'",
        why="`substr(cột, …)` bọc cột trong một hàm nên SQLite không dùng được B-tree trên `primary_title`, "
            "buộc quét tuần tự toàn bảng (`SCAN title_basics`). Với `PRAGMA case_sensitive_like = ON`, "
            "`LIKE 'Star War%'` được tối ưu thành tìm kiếm theo khoảng trên `idx_basics_title` (`SEARCH ... USING INDEX`).",
    ),
    dict(
        id="W2", clause="WHERE", title="Phép tính trên cột (runtime*60 >= 10800) so với đưa phép tính sang vế hằng số (runtime >= 180)",
        base="SELECT tconst, primary_title, runtime_minutes\nFROM title_basics\n{X}",
        slow="WHERE runtime_minutes * 60 >= 10800",
        fast="WHERE runtime_minutes >= 180",
        why="Hai điều kiện tương đương về toán học (số nguyên, NULL đều bị loại ở cả hai), "
            "nhưng khi cột nằm trong biểu thức thì index `idx_basics_runtime` không dùng được. "
            "Giữ cột trần ở một vế, chuyển phép tính sang vế hằng số để SQLite dùng `SEARCH ... USING INDEX`.",
    ),
    dict(
        id="W3", clause="WHERE", title="Ép kiểu cột (CAST(start_year AS TEXT) = '1994') so với so sánh đúng kiểu (start_year = 1994)",
        base="SELECT title_type, count(*) AS n\nFROM title_basics\n{X}\nGROUP BY title_type",
        slow="WHERE CAST(start_year AS TEXT) = '1994'",
        fast="WHERE start_year = 1994",
        why="Ép kiểu *cột* sang TEXT khiến điều kiện không còn khớp index `idx_basics_year` / `idx_basics_type_year`, "
            "buộc quét toàn bộ bảng/index rồi lọc từng dòng. So sánh đúng kiểu `start_year = 1994` đi thẳng vào `idx_basics_year`.",
    ),
    # --------------------------------------------------------------- GROUP BY
    dict(
        id="G1", clause="GROUP BY", control=True,
        title="[Đối chứng] GROUP BY cả cụm cột mô tả so với chỉ GROUP BY khóa duy nhất: so sánh thực tế trên SQLite",
        base="SELECT b.tconst, b.primary_title, b.original_title, b.genres, count(*) AS n_akas\n"
             "FROM title_akas a\nJOIN title_basics b ON b.tconst = a.title_id\nWHERE b.start_year = 1994\n{X}",
        slow="GROUP BY b.tconst, b.primary_title, b.original_title, b.genres",
        fast="GROUP BY b.tconst",
        why="Các cột mô tả đều phụ thuộc hàm vào `b.tconst` (khóa duy nhất của `title_basics`). "
            "Cặp đối chứng này kiểm tra xem SQLite có xử lý tương đương nhau khi khóa nhóm rộng hơn hay không (trên tập 75.498 phim năm 1994).",
    ),
    dict(
        id="G2", clause="GROUP BY", title="Thứ tự cột trong GROUP BY: khớp / không khớp với index (title_type, start_year)",
        base="SELECT title_type, start_year, count(*) AS n\nFROM title_basics\n{X}",
        slow="GROUP BY start_year, title_type",
        fast="GROUP BY title_type, start_year",
        why="Khi thứ tự cột khớp index `idx_basics_type_year (title_type, start_year)`, SQLite quét `COVERING INDEX` đã sắp sẵn "
            "và gom nhóm trực tiếp mà không cần `USE TEMP B-TREE FOR GROUP BY` như khi đảo ngược thứ tự cột.",
    ),
    dict(
        id="G3", clause="GROUP BY",
        title="Thứ tự cột GROUP BY khớp index (title_id, region): quét covering index so với tạo B-tree tạm trên ~3M dòng",
        base="SELECT count(*) AS n_groups, sum(n) AS n_rows, max(n) AS max_n\n"
             "FROM (SELECT title_id, region, count(*) AS n\nFROM title_akas\nWHERE title_id < 'tt0500000'\n{X}) q",
        slow="GROUP BY region, title_id",
        fast="GROUP BY title_id, region",
        why="Khi thứ tự khớp `idx_akas_title_region (title_id, region)`, dữ liệu từ covering index đã sắp sẵn theo nhóm nên gom tuần tự rất gọn. "
            "Thứ tự ngược lại buộc SQLite dựng thêm `TEMP B-TREE FOR GROUP BY` cho hàng chục triệu nhóm.",
    ),
    # ----------------------------------------------------------------- HAVING
    dict(
        id="H1", clause="HAVING", title="Điều kiện trên giá trị gốc đặt ở HAVING max(...) so với chuyển xuống WHERE",
        base="SELECT title_id\nFROM title_akas\n{X}",
        slow="GROUP BY title_id\nHAVING max(ordering) >= 30",
        fast="WHERE ordering >= 30\nGROUP BY title_id",
        why="`HAVING max(ordering) >= 30` buộc quét và gom nhóm toàn bộ `title_akas` (>45 triệu dòng) rồi mới lọc. "
            "Vì `ordering` là `NOT NULL`, lọc sớm ở `WHERE ordering >= 30` giúp SQLite dùng `idx_akas_ordering`, chỉ gom nhóm tập con rất nhỏ.",
    ),
    dict(
        id="H2", clause="HAVING", title="HAVING max(...) sau JOIN so với lọc bằng WHERE trước JOIN",
        base="SELECT b.start_year\nFROM title_ratings r\nJOIN title_basics b ON b.tconst = r.tconst\n{X}",
        slow="GROUP BY b.start_year\nHAVING max(r.num_votes) >= 500000",
        fast="WHERE r.num_votes >= 500000\nGROUP BY b.start_year",
        why="`HAVING` buộc JOIN toàn bộ `title_ratings` (1,74M dòng) với `title_basics` (13M dòng) và gom nhóm rồi mới lọc. "
            "`WHERE r.num_votes >= 500000` dùng `idx_ratings_votes` lấy đúng 435 dòng rồi mới JOIN.",
    ),
    dict(
        id="H3", clause="HAVING", control=True, title="[Đối chứng] HAVING trên cột nhóm so với WHERE: SQLite tự tối ưu hay không",
        base="SELECT title_type, count(*) AS n\nFROM title_basics\n{X}",
        slow="GROUP BY title_type\nHAVING title_type = 'movie'",
        fast="WHERE title_type = 'movie'\nGROUP BY title_type",
        why="Điều kiện trên cột nhóm không chứa hàm tổng hợp; trình tối ưu có thể đẩy xuống trước khi gom nhóm hoặc giữ nguyên kế hoạch tùy phiên bản SQLite.",
    ),
]


def render(pair: dict, which: str, verify: bool = False) -> str:
    base = pair.get("verify_base", pair["base"]) if verify else pair["base"]
    return base.replace("{X}", pair[which]) + ";"


if __name__ == "__main__":
    print("-- Các cặp query CÙNG OUTPUT, KHÁC HIỆU NĂNG trên SQLite (sinh tự động từ src/query_pairs.py).")
    print("-- Chạy bằng python src/query_bench.py --runs 3\n")
    for p in PAIRS:
        tag = "  [ĐỐI CHỨNG]" if p.get("control") else ""
        print(f"-- ====== {p['id']} ({p['clause']}): {p['title']}{tag}")
        for which, label in (("slow", "CHẬM"), ("fast", "NHANH")):
            print(f"-- {p['id']} – câu {label}")
            print(render(p, which))
            print()
