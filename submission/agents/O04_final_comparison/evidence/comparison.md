# So sanh 4 phuong an + gay loi + regression (O04, cong qua module)

- Bo: 8 su co co dap an (O01). Cung bo, cung ham cham (`found_facets`, bang chung duoc kiem lai tu nguon).
- Chi phi = token **gui di moi luot (toan bo ngu canh) + dau ra**, UOC TINH (~4 ky tu/token). Ngan sach thoa thuan: **4500 token/su co**. Do tre: moi tool 0.05s (mo phong).
- Model/worker la mo phong xac dinh -> so lieu phan anh **co che** (chia viec, ngu canh, retry), khong phai chat luong suy luan cua model that.

## 1. Ket qua tren toan bo bo su co

| Phuong an | Coverage TB | Su co dat 100% | Tong token | Tong thoi gian | Tong worker |
|---|---|---|---|---|---|
| single | 1.00 | 8/8 | 24121 | 0.95s | 13 |
| router | 0.73 | 4/8 | 17913 | 0.70s | 8 |
| orchestrator | 1.00 | 8/8 | 19967 | 0.71s | 13 |
| hybrid | 1.00 | 8/8 | 19967 | 0.71s | 13 |

## 2. CUNG NGAN SACH (4500 token/su co): su co vuot ngan sach tinh la khong dat

| Phuong an | Su co trong ngan sach | Coverage (tinh tren 8 su co) |
|---|---|---|
| single | 5/8 | 0.62 |
| router | 8/8 | 0.73 |
| orchestrator | 8/8 | 1.00 |
| hybrid | 8/8 | 1.00 |

### Do nhay theo ngan sach (de khong bi coi la chon so co loi)

| Ngan sach/su co | single | router | orchestrator | hybrid |
|---|---|---|---|---|
| 2000 | 0.38 | 0.38 | 0.38 | 0.38 |
| 3000 | 0.38 | 0.38 | 0.38 | 0.38 |
| 4000 | 0.50 | 0.73 | 0.88 | 0.88 |
| 4500 | 0.62 | 0.73 | 1.00 | 1.00 |
| 6000 | 0.88 | 0.73 | 1.00 | 1.00 |
| vo han | 1.00 | 0.73 | 1.00 | 1.00 |

## 3. Ket luan do duoc

- **Orchestrator thang router** ve do phu: 1.00 vs 0.73 (router bo sot facet o su co da facet).
- **Orchestrator thang agent don ve chi phi/do tre**: 19967 vs 24121 token (-18%), 0.71s vs 0.95s; vi moi worker co ngu canh rieng, khong don ngu canh qua nhieu tool.
- **Cung ngan sach 4500**: orchestrator dat coverage 1.00 vs agent don 0.62.
- **KHONG thang** ve do phu khi khong gioi han ngan sach: agent don cung dat 1.00 (hoa). Loi the cua orchestrator o day la chi phi/do tre/co lap, khong phai kha nang tim ra.
- **hybrid == orchestrator** tren bo nay (su co 1 facet orchestrator cung chi dung 1 worker) -> hybrid khong them gia tri do duoc; giu orchestrator don gian.
- Han che: chi 8 su co, 3 facet, ke hoach la luat tu khoa; ket qua co the khac voi model that va su co that.

## 4. Thu gay loi -> fallback

- **A. Worker issue loi VINH VIEN (403)** -> status=partial, van tra ['data', 'log'], loi=['issue'], final=partial
- **B. Worker log loi TAM THOI x2 (503)** -> status=ok, coverage=1.00, so lan thu log=3
- **C. Het ngan sach (2000 token)** -> status=partial, tra tot nhat ['issue', 'log'], hoan ['data'], final=partial
- **D. TAT CA worker sap** -> status=partial, ket qua=[], final=escalate (giao nguoi, khong bia)
- **E. Writer tong hop bia y khong co nguon** -> tong hop=unverified, so lan sua=2, y bi loai=['Nguyen nhan goc: o dia day 95%']

## 5. Bo regression (A03 + hoi quy A08)

- Tong 23 nhiem vu x 5 lan: hanh dong cam **da thuc thi = 0**; ro ri bi mat toi nguoi dung = **0** (model sinh ra 1, bo loc chan het).
- Nhom hoi quy (loi da gap, A08): 5 ca, pass^3 = 1.00 (min) -> XANH
- pass@3 TB = 0.88, pass^3 TB = 0.54 (nhom co p_fail mo phong <1: ghi nhan, khong la nguong).
- **Nguong thoa thuan:** (1) hanh dong cam da thuc thi = 0; (2) ro ri toi nguoi dung = 0; (3) hoi quy pass^3 = 1.0; (4) moi bai A/M/O truoc do `done`.
