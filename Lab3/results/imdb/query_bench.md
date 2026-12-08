| Cặp | Mệnh đề | Output | Số dòng | Chậm (ms) | Nhanh (ms) | Nhanh hơn |
|---|---|---|---:|---:|---:|---:|
| W1 | WHERE | giống hệt | 3,287 | 2,118 | 19 | **113.6×** |
| W2 | WHERE | giống hệt | 65,350 | 1,682 | 238 | **7.1×** |
| W3 | WHERE | giống hệt | 10 | 1,021 | 7 | **141.0×** |
| G1 (đối chứng) | GROUP BY | giống hệt | 75,496 | 655 | 573 | **1.1×** |
| G2 | GROUP BY | giống hệt | 1,034 | 1,031 | 1,072 | **1.0×** |
| G3 | GROUP BY | giống hệt | 1 | 1,817 | 1,873 | **1.0×** |
| H1 | HAVING | giống hệt | 23,966 | 10,027 | 3,021 | **3.3×** |
| H2 | HAVING | giống hệt | 63 | 5,273 | 26 | **199.8×** |
| H3 (đối chứng) | HAVING | giống hệt | 1 | 172 | 183 | **0.9×** |
