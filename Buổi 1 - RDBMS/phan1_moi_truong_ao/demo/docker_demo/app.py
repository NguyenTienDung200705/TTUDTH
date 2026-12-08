"""Ứng dụng nhỏ để demo container: in thông tin môi trường đang chạy."""
import os
import platform
import socket
import sys


def main() -> None:
    print("=== Ứng dụng đang chạy ===")
    print("Hostname (id container) :", socket.gethostname())
    print("Hệ điều hành            :", platform.platform())
    print("Python                  :", sys.version.split()[0])
    print("Người dùng              :", os.getenv("USER") or os.getuid())
    print("Biến APP_MESSAGE        :", os.getenv("APP_MESSAGE", "(chưa đặt)"))
    in_container = os.path.exists("/.dockerenv")
    print("Trong container?        :", "CÓ" if in_container else "KHÔNG")


if __name__ == "__main__":
    main()
