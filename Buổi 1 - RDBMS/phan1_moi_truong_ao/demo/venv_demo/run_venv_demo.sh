#!/usr/bin/env bash
# Demo virtual environment với venv + pip.
set -euo pipefail
cd "$(dirname "$0")"

echo "=== 1. Chạy bằng Python HỆ THỐNG (chưa có venv) ==="
python3 app.py
echo

echo "=== 2. Tạo virtual environment ==="
python3 -m venv .venv
echo "Đã tạo .venv/ gồm: $(ls .venv | tr '\n' ' ')"
echo

echo "=== 3. Kích hoạt và cài gói từ requirements.txt ==="
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --quiet -r requirements.txt
pip list 2>/dev/null | grep -i -E "^(requests|urllib3|certifi) " || true
echo

echo "=== 4. Chạy lại bên TRONG venv ==="
python app.py
echo

echo "=== 5. Xuất danh sách phụ thuộc ==="
pip freeze > requirements.lock.txt
echo "Đã ghi requirements.lock.txt ($(wc -l < requirements.lock.txt) gói)"

deactivate
echo
echo "=== 6. Dọn dẹp ==="
rm -rf .venv
echo "Đã xóa .venv (có thể tái tạo bất cứ lúc nào từ requirements.txt)"
