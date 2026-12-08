"""Demo virtual environment: in thông tin interpreter và phiên bản gói.

Chạy trong venv sẽ thấy sys.prefix trỏ vào thư mục .venv,
chạy bằng Python hệ thống thì sys.prefix khác.
"""
import sys
from importlib import metadata


def main() -> None:
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    print("Python executable :", sys.executable)
    print("Python version    :", sys.version.split()[0])
    print("sys.prefix        :", sys.prefix)
    print("sys.base_prefix   :", sys.base_prefix)
    print("Đang trong venv?  :", "CÓ" if in_venv else "KHÔNG")

    try:
        import requests  # noqa: F401
        print("requests version  :", metadata.version("requests"))
    except ModuleNotFoundError:
        print("requests          : CHƯA được cài trong môi trường này")


if __name__ == "__main__":
    main()
