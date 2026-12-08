# Image nền nhỏ gọn, cố định phiên bản Python để tái lập môi trường
FROM python:3.12-slim

# Không tạo file .pyc, in log ngay lập tức
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Copy requirements trước để tận dụng cache layer khi code đổi mà gói không đổi
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# Chạy bằng user thường thay vì root
RUN useradd --create-home appuser
USER appuser

CMD ["python", "app.py"]
