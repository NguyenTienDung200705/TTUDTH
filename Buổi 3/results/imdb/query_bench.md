| Cặp | Mệnh đề | Output | Số dòng | Chậm (ms) | Nhanh (ms) | Nhanh hơn |
|---|---|---|---:|---:|---:|---:|
| W1 | WHERE | giống hệt | 2,059 | 714 | 4 | **189.8×** |
| W2 | WHERE | giống hệt | 13,852 | 871 | 24 | **36.8×** |
| W3 | WHERE | giống hệt | 10 | 430 | 24 | **18.0×** |
| G1 (đối chứng) | GROUP BY | giống hệt | 236,452 | 2,999 | 2,911 | **1.0×** |
| G2 | GROUP BY | giống hệt | 1,164 | 622 | 412 | **1.5×** |
| G3 | GROUP BY | giống hệt | 1,706,895 | 5,236 | 1,111 | **4.7×** |
| H1 | HAVING | giống hệt | 65,491 | 636 | 100 | **6.4×** |
| H2 | HAVING | giống hệt | 66 | 1,980 | 18 | **111.2×** |
| H3 (đối chứng) | HAVING | giống hệt | 1 | 34 | 35 | **1.0×** |
