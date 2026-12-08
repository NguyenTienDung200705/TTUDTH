#!/usr/bin/env bash
# Demo uv: tạo project, thêm gói, khóa phiên bản, chạy, đổi phiên bản Python.
set -euo pipefail

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"

echo "=== 1. Phiên bản uv ==="
uv --version
echo

echo "=== 2. Khởi tạo project ==="
uv init demo-uv --no-workspace >/dev/null
cd demo-uv
ls
echo

echo "=== 3. Thêm gói (tự tạo .venv và uv.lock) ==="
uv add requests
echo
echo "--- pyproject.toml ---"
cat pyproject.toml
echo

echo "=== 4. Chạy chương trình trong môi trường của project ==="
cat > main.py <<'EOF'
import sys, requests
print("Python :", sys.version.split()[0])
print("requests:", requests.__version__)
EOF
uv run main.py
echo

echo "=== 5. Chạy với một phiên bản Python khác (không cần pyenv) ==="
# --no-project: bỏ qua ràng buộc requires-python của project hiện tại
uv run --no-project --python 3.12 python -c "import sys; print('Python', sys.version.split()[0])" \
  || echo "(uv cần mạng để tải Python 3.12 nếu máy chưa có; bỏ qua nếu offline)"
echo "Các phiên bản Python uv tìm thấy:"
uv python list --only-installed 2>/dev/null | head -5 || true
echo

echo "=== 6. Tái tạo môi trường từ uv.lock trên máy khác ==="
rm -rf .venv
uv sync
uv pip list | head -5
echo
echo "Hoàn tất."
