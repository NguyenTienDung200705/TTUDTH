# Bài tập: Môi trường ảo, Container, Git/GitHub và RDBMS

Sinh viên: Dũng – 23001585 – HUS, ĐHQGHN

## Cấu trúc

```
bai_tap/
├── README.md
├── .gitignore
├── phan1_moi_truong_ao/
│   ├── BAO_CAO_PHAN1.md            # Lý thuyết: venv, VM, container, uv/pyenv/conda, Git
│   └── demo/
│       ├── venv_demo/              # venv + pip (app.py, requirements.txt, run_venv_demo.sh)
│       ├── uv_demo.sh              # uv: init, add, lock, run, đổi phiên bản Python
│       ├── pyenv_conda_cheatsheet.md
│       └── docker_demo/            # Dockerfile, app.py, run_docker_demo.sh
└── phan2_rdbms/
    ├── BAO_CAO_PHAN2.md            # Lý thuyết RDBMS, SQL; cài MySQL/PostgreSQL
    └── sql/
        ├── mysql/01_schema.sql
        ├── postgres/01_schema.sql
        ├── sqlite/01_schema.sql
        ├── 02_data.sql             # dữ liệu mẫu dùng chung
        ├── 03_queries.sql          # Q1–Q20
        ├── 04_transaction_demo.sql # Q21–Q24
        └── run_demo_sqlite.py
```

## Chạy nhanh

```bash
# Phần 1
bash phan1_moi_truong_ao/demo/venv_demo/run_venv_demo.sh
bash phan1_moi_truong_ao/demo/uv_demo.sh                    
bash phan1_moi_truong_ao/demo/docker_demo/run_docker_demo.sh 

# Phần 2 (không cần cài server)
python3 phan2_rdbms/sql/run_demo_sqlite.py
```

