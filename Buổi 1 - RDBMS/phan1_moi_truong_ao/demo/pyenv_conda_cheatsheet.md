# Demo pyenv và conda (lệnh minh họa)

pyenv và conda cần cài đặt riêng nên phần này trình bày dưới dạng chuỗi lệnh
để chạy trên máy cá nhân.

## A. pyenv (Linux/macOS)

### Cài đặt
```bash
curl https://pyenv.run | bash
# Thêm vào ~/.bashrc hoặc ~/.zshrc:
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"
exec "$SHELL"
```
Windows: dùng `pyenv-win` (`pip install pyenv-win` hoặc qua Chocolatey/Scoop).

### Thực hành
```bash
pyenv install --list | grep " 3\.1[123]"   # xem các phiên bản có sẵn
pyenv install 3.11.9
pyenv install 3.12.4
pyenv versions                              # liệt kê đã cài

pyenv global 3.12.4                         # mặc định toàn máy
mkdir proj_a && cd proj_a
pyenv local 3.11.9                          # tạo file .python-version trong thư mục
python --version                            # -> 3.11.9
cd .. && python --version                   # -> 3.12.4

# Kết hợp với venv
cd proj_a
python -m venv .venv && source .venv/bin/activate
```
**Điểm cần thấy:** mỗi thư mục có thể dùng một phiên bản Python khác nhau
thông qua tệp `.python-version`.

## B. conda (Miniconda / Miniforge)

### Cài đặt
Tải Miniconda tại https://docs.conda.io/en/latest/miniconda.html rồi chạy
trình cài đặt. Kiểm tra: `conda --version`.

### Thực hành
```bash
conda create -n demo python=3.11 -y         # tạo môi trường tên "demo"
conda activate demo
conda install numpy pandas -y
conda list | grep -E "numpy|pandas"
python -c "import numpy; print(numpy.__version__)"

# Chia sẻ môi trường
conda env export --from-history > environment.yml
conda deactivate

# Tái tạo ở máy khác
conda env create -f environment.yml

# Dọn dẹp
conda env remove -n demo
conda env list
```

### Mẫu `environment.yml`
```yaml
name: demo
channels:
  - conda-forge
dependencies:
  - python=3.11
  - numpy
  - pandas
  - pip
  - pip:
      - requests
```

## C. So sánh nhanh khi chạy cùng một việc

| Việc | venv + pip | pyenv | conda | uv |
|---|---|---|---|---|
| Cài Python 3.12 | ✗ | `pyenv install 3.12` | `conda create -n x python=3.12` | `uv python install 3.12` |
| Tạo môi trường | `python -m venv .venv` | – | `conda create -n x` | `uv venv` |
| Cài gói | `pip install x` | – | `conda install x` | `uv add x` / `uv pip install x` |
| Lưu phụ thuộc | `pip freeze` | – | `conda env export` | `uv.lock` |
