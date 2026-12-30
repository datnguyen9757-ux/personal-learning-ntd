# Reconciliation - A vs B cho GET /api/stats/by-country

- **Nguoi tich hop (chiu trach nhiem):** `integrator-agent`; nguoi duyet cuoi: chu du an
- Hai ket qua mau thuan: [proposal-A.md](proposal-A.md) (boc `{items,total}`) vs [proposal-B.md](proposal-B.md) (giu mang)

## Quyet dinh: **B**

Chi de xuat B khong lam vo 4 cho dang tieu thu mang; loi ich cua A (co tong) da dat qua summary.total_flights (stats.summary() da tra total_flights).

## Bang chung (chay duoc, khong phai y kien)

1. Hop dong thuc te: test that cua backend `pytest -k country` -> `1 passed, 19 deselected in 1.56s` (PASS) - baseline truoc khi doi.
2. Chay cung mot doan code tieu thu (`{x['name']: x['flights'] for x in payload}`, giong test backend va `get<Named[]>` o frontend) tren 2 mau:

| De xuat | Code tieu thu con chay? | Chi tiet |
|---|---|---|
| A | **KHONG** | TypeError: string indices must be integers, not 'str' (code tieu thu hien tai vo) |
| B | co | duyet duoc: {'Nga': 2} |

3. Cac cho dang coi ket qua la mang (4):

   - `frontend/src/components/PeriodReport.tsx:104: const co = useData(() => ok ? get<Named[]>("/stats/by-country", f) : Promise.resolve([]), key);`
   - `frontend/src/pages/Dashboard.tsx:12: const co = useData(() => get<Named[]>("/stats/by-country", f), [k, rev]);`
   - `backend/tests/test_all.py:30: o = {x["name"]: x["flights"] for x in S.by_country(db, S.Filters())}`
   - `backend/tests/test_all.py:249: assert sum(r["flights"] for r in S.by_country(db, S.Filters())) == n_all - n_irr`

4. Loi ich cua A (co tong): stats.summary() da tra total_flights -> `True`

## Ly do ghi lai
- Chon bang test/bang chung, khong theo y kien tac gia.
- A van dung cho client moi: de nghi xem xet lai khi co API v2 (khong lam trong dot nay).
- Neu khong quyet dinh duoc bang test (khong de xuat nao qua) -> `escalate` len nguoi duyet.
