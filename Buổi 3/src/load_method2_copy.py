#!/usr/bin/env python3
"""CÁCH 2 – Nạp hàng loạt (bulk load) bằng lệnh COPY của PostgreSQL.

Python chỉ còn làm nhiệm vụ "ống dẫn": đọc file theo khối 1 MB và đẩy nguyên khối
vào luồng COPY ... FROM STDIN. Việc phân tích CSV, chuyển kiểu, ghi trang dữ liệu
đều do PostgreSQL làm bằng mã C, không qua vòng lặp từng dòng của Python.

Mỗi bảng được nạp trong MỘT giao dịch duy nhất (tất cả hoặc không gì cả).

Ví dụ:
    python src/load_method2_copy.py --schema m2
    python src/load_method2_copy.py --schema m3 --defer-constraints   # nạp trước, tạo khóa/index sau
"""
import itertools

from common import base_parser, open_source, run

CHUNK_BYTES = 1 << 20  # 1 MB


def load_tsv(conn, table, path, limit):
    """File TSV kiểu IMDb (có thể .gz): TAB phân tách, '\\N' là NULL, dòng đầu là tiêu đề.

    Dùng FORMAT csv với QUOTE là ký tự điều khiển \\b (không bao giờ xuất hiện trong dữ liệu) để TẮT quy tắc
    nháy kép, đồng thời KHÔNG dùng FORMAT text vì text coi '\\' là ký tự thoát và sẽ làm mất dấu gạch chéo ngược.
    Dòng tiêu đề được bỏ ở phía Python để chạy được trên mọi phiên bản PostgreSQL.
    """
    cols = ", ".join(c for c, _ in table["columns"])
    stmt = (f"COPY {table['name']} ({cols}) FROM STDIN "
            f"WITH (FORMAT csv, DELIMITER E'\\t', QUOTE E'\\b', NULL '\\N')")
    conn.autocommit = False
    with open_source(path, binary=True) as f, conn.cursor() as cur:
        f.readline()  # bỏ tiêu đề
        with cur.copy(stmt) as cp:
            if limit:
                cp.write(b"".join(itertools.islice(f, limit)))
            else:
                while chunk := f.read(CHUNK_BYTES):
                    cp.write(chunk)
        n = cur.rowcount
    conn.commit()
    conn.autocommit = True
    return n


def load_table(conn, table, path, limit):
    if table.get("fmt") == "tsv":
        return load_tsv(conn, table, path, limit)
    cols = ", ".join(c for c, _ in table["columns"])
    # CSV có dòng tiêu đề; chuỗi rỗng không có dấu nháy được hiểu là NULL
    stmt = f"COPY {table['name']} ({cols}) FROM STDIN WITH (FORMAT csv, HEADER true)"
    conn.autocommit = False
    with open(path, "rb") as f, conn.cursor() as cur:
        if limit:  # chế độ đo mẫu: chỉ lấy tiêu đề + N dòng đầu
            data = b"".join(f.readline() for _ in range(limit + 1))
            with cur.copy(stmt) as cp:
                cp.write(data)
        else:
            with cur.copy(stmt) as cp:
                while chunk := f.read(CHUNK_BYTES):
                    cp.write(chunk)
        n = cur.rowcount
    conn.commit()
    conn.autocommit = True
    return n


if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    method = "method2_copy"
    run(method, args, load_table)
