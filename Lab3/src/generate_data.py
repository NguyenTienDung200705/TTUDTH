#!/usr/bin/env python3
"""Sinh bộ dữ liệu tổng hợp (e-commerce) dạng CSV với quy mô lớn.

Đây là dữ liệu GIẢ LẬP, được thiết kế để:
  * có nhiều file, mỗi file > 1 triệu dòng
  * có một file > 10 triệu dòng (events)
  * có quan hệ khóa ngoại nhất quán giữa các file (dùng cho nhiều bảng)
  * có giá trị NULL (events.product_id, reviews.comment) để kiểm thử xử lý NULL

Dùng:
    python src/generate_data.py                 # scale = 1.0 (~22.8 triệu dòng)
    python src/generate_data.py --scale 0.05    # bản nhỏ để chạy thử nhanh
    python src/generate_data.py --out /duong/dan/khac

Kết quả: các file *.csv và manifest.json trong thư mục data/.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# Số dòng ở scale = 1.0
BASE_ROWS = {
    "customers": 1_200_000,
    "products": 1_100_000,
    "orders": 2_000_000,
    "order_items": 5_000_000,
    "reviews": 1_500_000,
    "events": 12_000_000,
}

FIRST = ["Anh", "Bình", "Châu", "Dũng", "Hà", "Hải", "Hiền", "Hùng", "Huy", "Khánh",
         "Lan", "Linh", "Long", "Mai", "Minh", "Nam", "Nga", "Ngọc", "Phong", "Phúc",
         "Quân", "Quỳnh", "Sơn", "Thảo", "Thành", "Trang", "Trung", "Tú", "Uyên", "Vy"]
LAST = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô",
        "Dương", "Lý", "Phan", "Võ", "Trương", "Đinh", "Hồ", "Cao", "Lương", "Tạ"]
CITIES = ["Hà Nội", "TP. Hồ Chí Minh", "Đà Nẵng", "Hải Phòng", "Cần Thơ", "Huế",
          "Nha Trang", "Vinh", "Biên Hòa", "Thái Nguyên", "Quy Nhơn", "Đà Lạt"]
CATEGORIES = ["Điện thoại", "Laptop", "Sách", "Thời trang", "Gia dụng", "Thể thao",
              "Mỹ phẩm", "Đồ chơi", "Thực phẩm", "Văn phòng phẩm"]
ADJ = ["Cao cấp", "Tiết kiệm", "Mini", "Pro", "Lite", "Classic", "Smart", "Eco"]
NOUN = ["Bình", "Ba lô", "Tai nghe", "Bàn phím", "Chuột", "Đèn", "Quạt", "Ốp lưng",
        "Giày", "Áo", "Sổ tay", "Bút", "Kệ", "Ghế", "Máy xay", "Loa"]
COMMENTS = ["Sản phẩm tốt", "Giao hàng nhanh", "Đúng mô tả", "Chất lượng ổn",
            "Hơi đắt nhưng đáng tiền", "Đóng gói cẩn thận", "Sẽ mua lại",
            "Không như kỳ vọng", "Pin yếu", "Rất hài lòng", "Tạm được", "Hàng lỗi"]
STATUS = ["completed", "shipped", "pending", "cancelled", "returned"]
EVENT_TYPES = ["view", "click", "add_to_cart", "purchase", "login"]

D0 = np.datetime64("2022-01-01")
SPAN_DAYS = 4 * 365  # 2022-01-01 .. 2025-12-30
CHUNK = 1_000_000


def pick(rng, arr, n, p=None):
    return np.asarray(arr, dtype=object)[rng.choice(len(arr), size=n, p=p)]


def rand_dates(rng, n):
    return (D0 + rng.integers(0, SPAN_DAYS, n).astype("timedelta64[D]")).astype(str)


def write_chunked(path: Path, n: int, make_chunk) -> None:
    first = True
    for start in range(0, n, CHUNK):
        m = min(CHUNK, n - start)
        df = make_chunk(start, m)
        df.to_csv(path, mode="w" if first else "a", header=first, index=False)
        first = False


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scale", type=float, default=1.0, help="hệ số nhân số dòng (mặc định 1.0)")
    ap.add_argument("--seed", type=int, default=20261119)
    ap.add_argument("--out", type=Path, default=ROOT / "data")
    args = ap.parse_args()

    rows = {k: max(1, int(v * args.scale)) for k, v in BASE_ROWS.items()}
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    t0 = time.perf_counter()

    n_cust, n_prod, n_ord = rows["customers"], rows["products"], rows["orders"]

    # ---- customers ----
    def customers(start, m):
        ids = np.arange(start + 1, start + m + 1)
        name = np.char.add(np.char.add(pick(rng, LAST, m).astype(str), " "), pick(rng, FIRST, m).astype(str))
        email = np.char.add(np.char.add("user", ids.astype(str)), "@example.com")
        return pd.DataFrame({"customer_id": ids, "full_name": name, "email": email,
                             "city": pick(rng, CITIES, m), "signup_date": rand_dates(rng, m)})
    write_chunked(out / "customers.csv", n_cust, customers)
    print(f"customers   {n_cust:>12,}  {time.perf_counter()-t0:6.1f}s", flush=True)

    # ---- products (giữ mảng giá trong RAM để order_items dùng lại) ----
    prices = np.clip(np.round(rng.lognormal(3.0, 1.0, n_prod), 2), 0.5, 5000.0)

    def products(start, m):
        ids = np.arange(start + 1, start + m + 1)
        name = np.char.add(np.char.add(np.char.add(pick(rng, NOUN, m).astype(str), " "),
                                       np.char.add(pick(rng, ADJ, m).astype(str), " #")), ids.astype(str))
        return pd.DataFrame({"product_id": ids, "name": name, "category": pick(rng, CATEGORIES, m),
                             "price": prices[start:start + m]})
    write_chunked(out / "products.csv", n_prod, products)
    print(f"products    {n_prod:>12,}  {time.perf_counter()-t0:6.1f}s", flush=True)

    # ---- orders ----
    def orders(start, m):
        ids = np.arange(start + 1, start + m + 1)
        return pd.DataFrame({"order_id": ids, "customer_id": rng.integers(1, n_cust + 1, m),
                             "order_date": rand_dates(rng, m),
                             "status": pick(rng, STATUS, m, p=[.70, .12, .08, .07, .03])})
    write_chunked(out / "orders.csv", n_ord, orders)
    print(f"orders      {n_ord:>12,}  {time.perf_counter()-t0:6.1f}s", flush=True)

    # ---- order_items: mỗi đơn có ~2.5 mặt hàng, sắp theo order_id ----
    n_items = rows["order_items"]

    def order_items(start, m):
        idx = np.arange(start, start + m)
        pid = np.minimum((n_prod * rng.random(m) ** 2).astype(np.int64) + 1, n_prod)  # sản phẩm "hot" xuất hiện nhiều hơn
        return pd.DataFrame({"item_id": idx + 1, "order_id": idx * n_ord // n_items + 1,
                             "product_id": pid, "quantity": rng.integers(1, 6, m),
                             "unit_price": prices[pid - 1]})
    write_chunked(out / "order_items.csv", n_items, order_items)
    print(f"order_items {n_items:>12,}  {time.perf_counter()-t0:6.1f}s", flush=True)

    # ---- reviews (comment có NULL ~25%) ----
    n_rev = rows["reviews"]

    def reviews(start, m):
        ids = np.arange(start + 1, start + m + 1)
        comment = pd.Series(pick(rng, COMMENTS, m))
        comment[rng.random(m) < 0.25] = None
        return pd.DataFrame({"review_id": ids, "customer_id": rng.integers(1, n_cust + 1, m),
                             "product_id": rng.integers(1, n_prod + 1, m),
                             "rating": rng.choice([1, 2, 3, 4, 5], m, p=[.05, .07, .15, .30, .43]),
                             "comment": comment, "created_at": rand_dates(rng, m)})
    write_chunked(out / "reviews.csv", n_rev, reviews)
    print(f"reviews     {n_rev:>12,}  {time.perf_counter()-t0:6.1f}s", flush=True)

    # ---- events: file > 10 triệu dòng, product_id NULL với sự kiện 'login' ----
    n_ev = rows["events"]

    def events(start, m):
        ids = np.arange(start + 1, start + m + 1, dtype=np.int64)
        et = pick(rng, EVENT_TYPES, m, p=[.50, .25, .10, .05, .10])
        pid = pd.array(rng.integers(1, n_prod + 1, m), dtype="Int64")
        pid[et == "login"] = pd.NA
        ts = (np.datetime64("2022-01-01T00:00:00") +
              rng.integers(0, SPAN_DAYS * 86400, m).astype("timedelta64[s]")).astype(str)
        return pd.DataFrame({"event_id": ids, "customer_id": rng.integers(1, n_cust + 1, m),
                             "event_type": et, "product_id": pid,
                             "event_ts": np.char.replace(ts, "T", " ")})
    write_chunked(out / "events.csv", n_ev, events)
    print(f"events      {n_ev:>12,}  {time.perf_counter()-t0:6.1f}s", flush=True)

    (out / "manifest.json").write_text(json.dumps(
        {"scale": args.scale, "seed": args.seed, "rows": rows,
         "total_rows": sum(rows.values())}, indent=2), encoding="utf-8")
    print(f"Xong: {sum(rows.values()):,} dòng trong {time.perf_counter()-t0:.1f}s -> {out}")


if __name__ == "__main__":
    main()
