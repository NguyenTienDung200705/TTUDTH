# Phần 1 – Virtual Environment, Virtual Machine, Container, Python Environment Manager, Git/GitHub

> Sinh viên: Dũng – HUS, ĐHQGHN
> Mã sinh viên: 23001585

---

## 1. Vì sao cần "môi trường cô lập"?

Khi làm nhiều dự án, mỗi dự án cần phiên bản Python/thư viện khác nhau
(ví dụ dự án A dùng `numpy==1.26`, dự án B cần `numpy==2.1`). Nếu cài tất cả
vào một chỗ, sẽ xảy ra **xung đột phụ thuộc (dependency hell)**, và câu nói
"chạy được trên máy tôi" (*works on my machine*) trở thành vấn đề phổ biến.

Giải pháp là **cô lập** môi trường chạy ở các mức khác nhau:

| Mức cô lập | Công nghệ | Cô lập cái gì |
|---|---|---|
| Thư viện ngôn ngữ | Virtual environment (venv, conda env) | Gói Python, phiên bản interpreter |
| Tiến trình / hệ điều hành (chia sẻ kernel) | Container (Docker) | File system, mạng, tiến trình, thư viện hệ thống |
| Toàn bộ máy | Virtual Machine (VirtualBox, VMware, KVM) | Cả phần cứng ảo + kernel + OS |

---

## 2. Virtual Environment (môi trường ảo Python)

### 2.1 Khái niệm
Virtual environment là một **thư mục chứa một bản Python interpreter (hoặc
liên kết tới nó) cùng thư mục `site-packages` riêng**. Khi "kích hoạt"
(activate), lệnh `python` và `pip` trỏ vào thư mục này, nên gói cài vào đây
không ảnh hưởng tới Python hệ thống hay dự án khác.

### 2.2 Cách hoạt động
- Tạo thư mục `.venv/` gồm `bin/` (Linux/macOS) hoặc `Scripts/` (Windows),
  `lib/python3.x/site-packages/`, và file `pyvenv.cfg`.
- `activate` chỉ chỉnh biến `PATH` để `bin/` của venv đứng đầu.
- Không sao chép toàn bộ Python, nên rất nhẹ (vài MB).

### 2.3 Quy trình chuẩn
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install requests
pip freeze > requirements.txt      # ghi lại phụ thuộc
deactivate
```
Người khác tái tạo môi trường bằng `pip install -r requirements.txt`.

### 2.4 Lưu ý
- Không commit thư mục `.venv/` lên Git, chỉ commit `requirements.txt`
  (hoặc `pyproject.toml`).
- Venv **chỉ cô lập gói Python**, không cô lập thư viện hệ thống (libc, CUDA…).

---

## 3. Virtual Machine (máy ảo)

### 3.1 Khái niệm
Máy ảo là một **máy tính được mô phỏng bằng phần mềm**, chạy một hệ điều hành
khách (guest OS) hoàn chỉnh bên trên hệ điều hành chủ (host OS) nhờ lớp
**hypervisor**.

### 3.2 Hypervisor
- **Loại 1 (bare-metal):** chạy trực tiếp trên phần cứng – VMware ESXi,
  Microsoft Hyper-V, Xen, KVM.
- **Loại 2 (hosted):** chạy như ứng dụng trên OS chủ – VirtualBox,
  VMware Workstation, Parallels.

### 3.3 Đặc điểm
- Mỗi VM có **kernel riêng**, RAM, đĩa ảo, card mạng ảo riêng → cô lập rất mạnh.
- Có thể chạy OS khác với máy chủ (Windows host chạy Linux guest).
- Nặng: vài GB đĩa, khởi động hàng chục giây đến phút, tốn RAM cố định.

### 3.4 Khi nào dùng
Cần OS khác, cần cô lập an ninh mạnh (chạy mã không tin cậy), môi trường
giống hệt máy thật, hoặc hạ tầng cloud (EC2, Compute Engine thực chất là VM).

---

## 4. Container (Docker)

### 4.1 Khái niệm
Container là **tiến trình được cô lập** chạy trên cùng kernel của máy chủ.
Nó đóng gói ứng dụng cùng toàn bộ phụ thuộc (thư viện, runtime, cấu hình)
thành một đơn vị di động.

### 4.2 Công nghệ nền tảng của Linux
- **Namespaces:** cô lập góc nhìn (PID, mạng, mount, user, hostname…).
- **cgroups:** giới hạn tài nguyên (CPU, RAM, I/O).
- **Union file system (OverlayFS):** các lớp (layer) chỉ-đọc chồng lên nhau.

### 4.3 Khái niệm cốt lõi của Docker
| Khái niệm | Ý nghĩa |
|---|---|
| **Image** | Bản mẫu chỉ-đọc gồm nhiều layer (giống "class") |
| **Container** | Thực thể đang chạy từ image (giống "object") |
| **Dockerfile** | Tệp văn bản mô tả cách build image |
| **Registry** | Kho chứa image (Docker Hub, GHCR) |
| **Volume** | Lưu dữ liệu bền vững ngoài vòng đời container |
| **docker compose** | Định nghĩa và chạy nhiều container cùng lúc |

### 4.4 Lệnh thường dùng
```bash
docker build -t demo-app .
docker run --rm demo-app
docker run -d -p 8000:8000 --name web demo-app
docker ps / docker logs web / docker exec -it web sh
docker stop web && docker rm web
```

### 4.5 Ưu / nhược điểm
- ✅ Nhẹ (MB), khởi động trong vài giây, tái lập môi trường chính xác.
- ✅ Phù hợp CI/CD, triển khai microservice.
- ❌ Dùng chung kernel nên cô lập yếu hơn VM; container Linux cần kernel Linux
  (trên Windows/macOS Docker Desktop vẫn chạy một VM Linux nhỏ bên dưới).

---

## 5. So sánh Virtual env – Container – VM

| Tiêu chí | Virtual env | Container | Virtual Machine |
|---|---|---|---|
| Cô lập | Gói Python | Tiến trình + FS + mạng | Cả máy (kernel riêng) |
| Kernel | Dùng của host | Dùng chung của host | Riêng |
| Dung lượng | Vài MB – vài trăm MB | Vài chục MB – vài GB | Vài GB – hàng chục GB |
| Khởi động | Tức thì | Giây | Chục giây – phút |
| Thư viện hệ thống | Dùng của host | Đóng gói riêng | Riêng |
| OS khác host | Không | Không (cùng họ kernel) | Có |
| Dùng điển hình | Phát triển Python | Triển khai, CI/CD | Server, kiểm thử OS, bảo mật |

Có thể kết hợp: **VM trên cloud → chạy Docker → trong container dùng venv/uv**.

---

## 6. Các công cụ quản lý môi trường Python

### 6.1 `venv` / `virtualenv`
- `venv` có sẵn trong thư viện chuẩn Python (3.3+). `virtualenv` là bản
  bên thứ ba, nhanh hơn, nhiều tính năng hơn.
- Chỉ tạo môi trường, **không** quản lý phiên bản Python.

### 6.2 `pyenv`
- Cài và chuyển đổi **nhiều phiên bản Python** (3.9, 3.11, 3.13…) trên một máy.
- Không quản lý gói; thường dùng kèm `venv` hoặc `pyenv-virtualenv`.
- Lệnh: `pyenv install 3.12.4`, `pyenv global 3.12.4`, `pyenv local 3.11.9`.
- Chạy trên Linux/macOS (Windows dùng `pyenv-win`).

### 6.3 `conda` (Anaconda / Miniconda / Miniforge)
- Quản lý **cả phiên bản Python lẫn gói không thuần Python** (CUDA, MKL, GDAL…).
- Phổ biến trong khoa học dữ liệu, deep learning.
- Lệnh: `conda create -n dl python=3.11`, `conda activate dl`,
  `conda install pytorch`, `conda env export > environment.yml`.
- Nhược điểm: nặng, giải quyết phụ thuộc chậm (đã cải thiện với solver `libmamba`).

### 6.4 `uv` (Astral)
- Viết bằng Rust, **cực nhanh** (nhanh hơn pip 10–100 lần).
- Thay thế cùng lúc `pip`, `venv`, `pip-tools`, `pyenv`, `poetry` (ở mức cơ bản).
- Hỗ trợ `pyproject.toml` và file khóa `uv.lock` để tái lập chính xác.
- Lệnh: `uv init`, `uv add requests`, `uv run main.py`, `uv sync`,
  `uv python install 3.12`, `uv venv`.

### 6.5 Bảng so sánh

| Công cụ | Quản lý phiên bản Python | Tạo env | Quản lý gói | Gói ngoài Python | Tốc độ |
|---|---|---|---|---|---|
| venv / virtualenv | ✗ | ✓ | dùng pip | ✗ | Trung bình |
| pyenv | ✓ | ✗ (dùng plugin) | ✗ | ✗ | – |
| conda | ✓ | ✓ | ✓ (conda/pip) | ✓ | Chậm – trung bình |
| uv | ✓ | ✓ | ✓ (pip-compatible + lockfile) | ✗ | Rất nhanh |

### 6.6 Nên chọn gì?
- Dự án Python thuần, hiện đại → **uv**.
- Deep learning cần CUDA, thư viện biên dịch sẵn → **conda/mamba**.
- Cần thử nhiều phiên bản Python trên máy không dùng uv → **pyenv + venv**.
- Tối giản, không cài thêm gì → **venv**.

---

## 7. Demo trong bài (thư mục `demo/`)

| Demo | Tệp | Cách chạy |
|---|---|---|
| venv | `demo/venv_demo/` | `bash demo/venv_demo/run_venv_demo.sh` |
| uv | `demo/uv_demo.sh` | `bash demo/uv_demo.sh` |
| pyenv + conda (lệnh minh họa) | `demo/pyenv_conda_cheatsheet.md` | đọc & chạy từng lệnh |
| Docker | `demo/docker_demo/` | `bash demo/docker_demo/run_docker_demo.sh` |
| VM | Mục 8 bên dưới | làm theo hướng dẫn |

## 8. Demo Virtual Machine (VirtualBox)

Docker và venv chạy được bằng script, còn VM cần giao diện nên làm thủ công:

1. Tải **VirtualBox** (virtualbox.org) và file ISO **Ubuntu Server/Desktop**.
2. *New* → đặt tên, chọn ISO, cấp 2 CPU, 4 GB RAM, đĩa 25 GB.
3. Khởi động VM, cài Ubuntu như máy thật.
4. Trong VM chạy: `uname -a`, `lsb_release -a`, `python3 --version`.
5. So sánh với máy host để thấy **kernel và OS độc lập**.
6. (Tùy chọn) Chụp snapshot, cài thử gói, rồi khôi phục snapshot để thấy
   khả năng "quay lui" của VM.

---

## 9. Git và GitHub

### 9.1 Git là gì?
Git là **hệ thống quản lý phiên bản phân tán**. Mỗi máy có một bản sao đầy đủ
lịch sử. Git theo dõi thay đổi theo **commit** (ảnh chụp trạng thái dự án).

### 9.2 Ba vùng làm việc
```
Working directory --git add--> Staging area --git commit--> Local repo --git push--> Remote (GitHub)
```

### 9.3 Lệnh cơ bản
```bash
git config --global user.name  "Ten Cua Ban"
git config --global user.email "email@hus.edu.vn"

git init                      # tạo repo mới
git clone <url>               # sao chép repo từ GitHub
git status                    # xem trạng thái
git add .                     # đưa thay đổi vào staging
git commit -m "Mô tả"         # lưu commit
git log --oneline --graph     # xem lịch sử
git branch / git switch -c ten-nhanh
git merge ten-nhanh
git remote add origin <url>
git push -u origin main
git pull
```

### 9.4 `.gitignore`
Liệt kê những thứ không đưa vào repo: `.venv/`, `__pycache__/`, `.env`,
`*.pyc`, tệp dữ liệu lớn.

### 9.5 GitHub
Nền tảng lưu trữ repo Git trên cloud, thêm các tính năng: Pull Request, Issues,
Actions (CI/CD), Pages, Projects. Alternatives: GitLab, Bitbucket.

