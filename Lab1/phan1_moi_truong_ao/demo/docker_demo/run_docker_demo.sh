#!/usr/bin/env bash
# Demo Docker: build image, chạy container, truyền biến môi trường, xem layer.
set -euo pipefail
cd "$(dirname "$0")"

IMAGE=demo-container-app

echo "=== 1. Phiên bản Docker ==="
docker --version
echo

echo "=== 2. Build image từ Dockerfile ==="
docker build -t "$IMAGE" .
echo

echo "=== 3. Chạy container ==="
docker run --rm "$IMAGE"
echo

echo "=== 4. Chạy lại với biến môi trường ==="
docker run --rm -e APP_MESSAGE="Xin chao tu container" "$IMAGE"
echo

echo "=== 5. Cô lập: Python trong container khác Python máy host ==="
echo -n "Host     : "; python3 --version
echo -n "Container: "; docker run --rm "$IMAGE" python --version
echo

echo "=== 6. Các layer của image ==="
docker history "$IMAGE" | head -10
echo

echo "=== 7. Giới hạn tài nguyên bằng cgroups ==="
docker run --rm --memory=64m --cpus=0.5 "$IMAGE" python -c \
  "print('Chạy với RAM tối đa 64MB và 0.5 CPU')"
echo

echo "=== 8. Dọn dẹp ==="
docker rmi "$IMAGE"
