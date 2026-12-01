"""Các cặp query CÙNG OUTPUT nhưng KHÁC HIỆU NĂNG, chỉ khác nhau ở một mệnh đề (WHERE / GROUP BY / HAVING).

Mỗi cặp được sinh từ MỘT khuôn chung `base` có chỗ trống {X}: câu 'slow' và 'fast' chỉ khác đúng phần
thay vào {X}, nên chắc chắn không có khác biệt nào khác ngoài mệnh đề đang xét.
Cả hai câu chạy trên cùng bộ index (sql/imdb/03_indexes.sql).

Dữ liệu: bảng IMDb title_basics, title_ratings, title_episode (schema 'imdb').
"""

PAIRS = [
    # ------------------------------------------------------------------ WHERE
    dict(
        id="W1", clause="WHERE", title="Lọc theo tiền tố chuỗi: hàm trên cột (substr) so với LIKE 'tiền_tố%'",
        base="SELECT tconst, primary_title, start_year\nFROM title_basics\n{X}",
        slow="WHERE substr(primary_title, 1, 8) = 'The Kalo'",
        fast="WHERE primary_title LIKE 'The Kalo%'",
        why="`substr(cột, …)` bọc cột trong một hàm nên PostgreSQL không dùng được B-tree trên `primary_title`, "
            "buộc đọc tuần tự toàn bảng rồi tính hàm cho từng dòng. `LIKE 'tiền_tố%'` được chuyển thành khoảng "
            "`>= 'The Kalo' AND < 'The Kalp'` nên đi thẳng vào index (điều kiện: collation C hoặc index `text_pattern_ops`).",
    ),
    dict(
        id="W2", clause="WHERE", title="Phép tính trên cột (runtime*60 >= 10800) so với đưa phép tính sang vế hằng số (runtime >= 180)",
        base="SELECT tconst, primary_title, runtime_minutes\nFROM title_basics\n{X}",
        slow="WHERE runtime_minutes * 60 >= 10800",
        fast="WHERE runtime_minutes >= 180",
        why="Hai điều kiện tương đương về toán học (số nguyên, NULL đều bị loại ở cả hai), nhưng khi cột nằm trong biểu thức "
            "thì index trên `runtime_minutes` không còn dùng được. Quy tắc: giữ cột trần ở một vế, chuyển mọi phép tính sang vế hằng số (sargable).",
    ),
    dict(
        id="W3", clause="WHERE", title="Ép kiểu cột (start_year::text = '1994') so với so sánh đúng kiểu (start_year = 1994)",
        base="SELECT title_type, count(*) AS n\nFROM title_basics\n{X}\nGROUP BY title_type",
        slow="WHERE start_year::text = '1994'",
        fast="WHERE start_year = 1994",
        why="Ép kiểu *cột* sang text (lỗi thường gặp khi lẫn kiểu số/chuỗi) biến điều kiện thành một bộ lọc áp dụng lên TỪNG dòng: "
            "kế hoạch phải đọc hết ~10 triệu mục của index rồi loại bỏ gần hết (`Rows Removed by Filter` ~3,3 triệu mỗi worker). "
            "So sánh đúng kiểu `start_year = 1994` được đẩy thành điều kiện của index (`Index Cond`) nên chỉ đọc đúng phần cần thiết. "
            "Cách sửa: viết hằng số đúng kiểu của cột (hoặc ép kiểu hằng số, không ép cột).",
    ),
    # --------------------------------------------------------------- GROUP BY
    dict(
        id="G1", clause="GROUP BY", control=True,
        title="[Đối chứng] GROUP BY cả cụm cột mô tả so với chỉ GROUP BY khóa chính: PostgreSQL tự loại cột thừa",
        base="SELECT s.tconst, s.primary_title, s.original_title, s.genres, count(*) AS n_episodes\n"
             "FROM title_episode e\nJOIN title_basics s ON s.tconst = e.parent_tconst\n{X}",
        slow="GROUP BY s.tconst, s.primary_title, s.original_title, s.genres",
        fast="GROUP BY s.tconst",
        why="`tconst` là khóa chính của `title_basics`, nên các cột còn lại của bảng này phụ thuộc hàm vào nó. "
            "Ta dự đoán khóa nhóm rộng sẽ chậm hơn, nhưng đo thực tế cho thấy KHÔNG: từ PostgreSQL 9.6 planner tự bỏ các cột thừa "
            "khỏi GROUP BY khi đã nhóm theo khóa chính, nên hai câu có cùng kế hoạch. Giữ lại làm đối chứng (giả thuyết sai là một kết quả hợp lệ).",
    ),
    dict(
        id="G2", clause="GROUP BY", title="Thứ tự cột trong GROUP BY: khớp / không khớp với index (title_type, start_year)",
        base="SELECT title_type, start_year, count(*) AS n\nFROM title_basics\n{X}",
        slow="GROUP BY start_year, title_type",
        fast="GROUP BY title_type, start_year",
        why="Cả hai câu đều quét index-only trên `(title_type, start_year)`. Nhóm theo đúng thứ tự cột của index thì dữ liệu đi ra đã được "
            "sắp xếp sẵn và gom tuần tự luôn (GroupAggregate); đổi thứ tự cột thì kế hoạch phải thêm một bước Sort trước khi gom nhóm. "
            "Chênh lệch khiêm tốn vì chỉ có ~1.164 nhóm, nên bước thêm vào rẻ; xem G3 cho trường hợp nhiều nhóm.",
    ),
    dict(
        id="G3", clause="GROUP BY", title="Thứ tự cột GROUP BY khớp index (parent_tconst, season_number): gom tuần tự so với băm ~1,7 triệu nhóm",
        base="SELECT count(*) AS n_groups, sum(n) AS n_rows, max(n) AS max_n\n"
             "FROM (SELECT parent_tconst, season_number, count(*) AS n\nFROM title_episode\n{X}) q",
        verify_base="SELECT parent_tconst, season_number, count(*) AS n\nFROM title_episode\n{X}",
        slow="GROUP BY season_number, parent_tconst",
        fast="GROUP BY parent_tconst, season_number",
        why="Cả hai nhóm cùng một tập cột nên output như nhau. Khi thứ tự khớp index `(parent_tconst, season_number)`, dữ liệu đi ra đã "
            "được sắp xếp và PostgreSQL chỉ việc gom tuần tự (GroupAggregate), gần như không tốn bộ nhớ. Thứ tự ngược lại không khớp index "
            "nên phải băm/sắp xếp ~1,7 triệu nhóm; vượt `work_mem` (4 MB) nên bị chia lô (`Batches: 17`) và tràn ra đĩa (hàng chục MB). "
            "(Truy vấn được bọc `count(*)` ngoài cùng, giống nhau ở cả hai câu, để không tính thời gian truyền ~1 triệu dòng kết quả; "
            "output đầy đủ vẫn được so sánh riêng.)",
    ),
    # ----------------------------------------------------------------- HAVING
    dict(
        id="H1", clause="HAVING", title="Điều kiện trên giá trị gốc đặt ở HAVING max(...) so với chuyển xuống WHERE",
        base="SELECT parent_tconst\nFROM title_episode\n{X}",
        slow="GROUP BY parent_tconst\nHAVING max(season_number) >= 10",
        fast="WHERE season_number >= 10\nGROUP BY parent_tconst",
        why="`HAVING max(season_number) >= 10` chỉ lọc SAU khi đã gom nhóm toàn bộ 7,5 triệu dòng. Vì chỉ chọn `parent_tconst`, "
            "'có ít nhất một tập thuộc mùa ≥ 10' tương đương với việc lọc từng dòng ngay từ đầu bằng WHERE: "
            "lọc sớm thì lượng dữ liệu đi vào GROUP BY nhỏ hơn rất nhiều (và dùng được index `idx_episode_season`). "
            "Lưu ý: mức cải thiện phụ thuộc bộ index có sẵn, xem mục 'Độ nhạy' trong báo cáo.",
    ),
    dict(
        id="H2", clause="HAVING", title="HAVING max(...) sau JOIN so với lọc bằng WHERE trước JOIN",
        base="SELECT b.start_year\nFROM title_ratings r\nJOIN title_basics b ON b.tconst = r.tconst\n{X}",
        slow="GROUP BY b.start_year\nHAVING max(r.num_votes) >= 500000",
        fast="WHERE r.num_votes >= 500000\nGROUP BY b.start_year",
        why="Cùng nguyên lý như H1 nhưng có JOIN: HAVING buộc nối và gom hơn 1,6 triệu dòng rồi mới bỏ gần hết; "
            "WHERE cho phép đi theo `idx_ratings_votes`, chỉ lấy vài trăm dòng rồi nối bằng khóa chính.",
    ),
    dict(
        id="H3", clause="HAVING", control=True, title="[Đối chứng] HAVING trên cột nhóm so với WHERE: PostgreSQL tự tối ưu nên KHÔNG khác nhau",
        base="SELECT title_type, count(*) AS n\nFROM title_basics\n{X}",
        slow="GROUP BY title_type\nHAVING title_type = 'movie'",
        fast="WHERE title_type = 'movie'\nGROUP BY title_type",
        why="Điều kiện trong HAVING không chứa hàm tổng hợp được PostgreSQL tự chuyển xuống WHERE khi lập kế hoạch, "
            "nên hai câu cho cùng kế hoạch và cùng thời gian. Cặp này để nhấn mạnh: chỉ điều kiện CÓ hàm tổng hợp "
            "(max/min/count…) mới cần tự tay viết lại. Một số hệ khác (vd. MySQL cũ) không tự làm việc này.",
    ),
]


def render(pair: dict, which: str, verify: bool = False) -> str:
    base = pair.get("verify_base", pair["base"]) if verify else pair["base"]
    return base.replace("{X}", pair[which]) + ";"


if __name__ == "__main__":
    # Xuất mọi cặp query ra SQL thuần để chạy tay:  python src/query_pairs.py > sql/imdb/04_query_pairs.sql
    print("-- Các cặp query CÙNG OUTPUT, KHÁC HIỆU NĂNG (sinh tự động từ src/query_pairs.py).")
    print("-- Chạy:  psql -d bigdata -c 'SET search_path TO imdb' -f sql/imdb/04_query_pairs.sql")
    print("-- Hoặc từng câu:  EXPLAIN (ANALYZE, BUFFERS) <câu query>;\n")
    for p in PAIRS:
        tag = "  [ĐỐI CHỨNG: dự kiến KHÔNG khác nhau]" if p.get("control") else ""
        print(f"-- ====== {p['id']} ({p['clause']}): {p['title']}{tag}")
        for which, label in (("slow", "CHẬM"), ("fast", "NHANH")):
            print(f"-- {p['id']} – câu {label}")
            print(render(p, which))
            print()
