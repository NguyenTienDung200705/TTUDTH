#!/usr/bin/env python3
"""Đọc results/*.json và in các bảng Markdown dùng trong report -> results/summary.md"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"
CONFIGS = [  # (nhãn, file)
    ("Cách 1 – INSERT, khóa tạo TRƯỚC", "method1_insert.json"),
    ("Cách 1 – INSERT, khóa tạo SAU", "method1_insert_deferred.json"),
    ("Cách 2 – COPY, khóa tạo TRƯỚC", "method2_copy.json"),
    ("Cách 2 – COPY, khóa tạo SAU", "method2_copy_deferred.json"),
]
TABLES = ["customers", "products", "orders", "order_items", "reviews", "events"]


def fmt(sec):
    return f"{sec:,.1f}"


def main():
    data = {label: json.loads((R / f).read_text(encoding="utf-8")) for label, f in CONFIGS}
    out = []
    out.append("### Thời gian nạp từng bảng (giây)\n")
    out.append("| Bảng | Số dòng | " + " | ".join(l for l, _ in CONFIGS) + " |")
    out.append("|---|---:|" + "---:|" * len(CONFIGS))
    first = next(iter(data.values()))
    for t in TABLES:
        out.append(f"| {t} | {first['tables'][t]['rows']:,} | " +
                   " | ".join(fmt(d["tables"][t]["seconds"]) for d in data.values()) + " |")
    out.append("\n### Tổng kết\n")
    out.append("| Cấu hình | Nạp dữ liệu (s) | Tạo khóa/index sau (s) | **Tổng (s)** | Thông lượng tổng (dòng/s) | Dung lượng DB |")
    out.append("|---|---:|---:|---:|---:|---:|")
    for label, d in data.items():
        tm = d["timing"]
        total = tm["total_s"]
        pre = tm.get("constraints_before_load_s", 0)
        post = tm.get("constraints_after_load_s", 0)
        extra = f"{fmt(pre)} (trước)" if pre else fmt(post)
        out.append(f"| {label} | {fmt(tm['load_only_s'])} | {extra} | **{fmt(total)}** | "
                   f"{d['total_rows']/total:,.0f} | {d['db_size']} |")

    base = data["Cách 2 – COPY, khóa tạo TRƯỚC"]["timing"]["total_s"]
    out.append("\n### Hệ số so với 'Cách 2 – COPY, khóa tạo TRƯỚC' (tổng thời gian)\n")
    for label, d in data.items():
        out.append(f"- {label}: {d['timing']['total_s'] / base:.2f}×")
    c1d = data["Cách 1 – INSERT, khóa tạo SAU"]["timing"]["total_s"]
    c2d = data["Cách 2 – COPY, khóa tạo SAU"]["timing"]["total_s"]
    out.append(f"- Cách 1 / Cách 2 khi cùng tạo khóa SAU: {c1d / c2d:.1f}×")
    l1 = data["Cách 1 – INSERT, khóa tạo SAU"]["timing"]["load_only_s"]
    l2 = data["Cách 2 – COPY, khóa tạo SAU"]["timing"]["load_only_s"]
    out.append(f"- Chỉ riêng phần nạp (bảng trần, không khóa/index): Cách 1 {l1:.1f}s vs Cách 2 {l2:.1f}s = {l1 / l2:.1f}×")

    out.append("\n### Độ nhạy theo kích thước lô – Cách 1 (bảng customers, 20.000 dòng, mỗi lô một COMMIT)\n")
    out.append("| Kích thước lô | Thời gian (s) | Dòng/s |")
    out.append("|---:|---:|---:|")
    for b, f in [(1, "method1_insert_batch1_limit20000.json"), (10, "method1_insert_batch10_limit20000.json"),
                 (100, "method1_insert_batch100_limit20000.json"), (1000, "method1_insert_batch1000_limit20000.json"),
                 (10000, "method1_insert_limit20000.json")]:
        d = json.loads((R / f).read_text(encoding="utf-8"))["tables"]["customers"]
        out.append(f"| {b:,} | {d['seconds']} | {d['rows_per_s']:,} |")

    text = "\n".join(out) + "\n"
    (R / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
