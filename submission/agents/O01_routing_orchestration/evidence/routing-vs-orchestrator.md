# Router don gian vs Orchestrator (O01)

8 su co co dap an. Model/worker mo phong; do tre moi tool = 0.1s. Router = 1 tu khoa -> 1 worker.

| Su co | Can facet | Router: tim duoc | cov | Orchestrator: tim duoc | cov | worker orch |
|---|---|---|---|---|---|---|
| INC-1 | log | log | 1.00 | log | 1.00 | 1 |
| INC-2 | issue | issue | 1.00 | issue | 1.00 | 1 |
| INC-3 | data | data | 1.00 | data | 1.00 | 1 |
| INC-4 | log,issue | log | 0.50 | issue,log | 1.00 | 2 |
| INC-5 | log,issue,data | log | 0.33 | data,issue,log | 1.00 | 3 |
| INC-6 | data | data | 1.00 | data | 1.00 | 1 |
| INC-7 | log,data | log | 0.50 | data,log | 1.00 | 2 |
| INC-8 | log,issue | log | 0.50 | issue,log | 1.00 | 2 |

| Phuong an | Coverage TB | Su co dat 100% | Tong token (uoc tinh) | Tong thoi gian |
|---|---|---|---|---|
| Router | 0.73 | 4/8 | 6736 | 1.3s |
| Orchestrator | 1.00 | 8/8 | 7993 | 1.4s |

## Ket luan (do duoc, khong phai y kien)
- Router **re hon** (6736 vs 7993 token) va du cho su co 1 facet (4 su co).
- Router chi tim duoc 1 facet nen **bo sot** o su co da facet: coverage 0.73 vs 1.00.
- => Dung router truoc; chi bat orchestrator khi router khong du (nhieu facet khop). Day la thiet ke O04 se danh gia.
- Luu y: ke hoach cua orchestrator o day la luat tu khoa (khong phai model that); so sanh phan anh co che chia viec, khong phai chat luong suy luan.
