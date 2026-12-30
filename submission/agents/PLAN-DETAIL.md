# PLAN-DETAIL - ke hoach chi tiet tung phan

Thu tu thuc hien theo `depends`. Trang thai that nam o `PROGRESS.md` (tu tinh tu test, khong ghi tay). Bi gian doan: `python submission/agents/run_task.py --all` chay lai demo + test va sinh lai evidence.

Moi bai co: `demo.py` (chay thu), `test_*.py` (test theo tieu chi, ten `test_<ID>_C<n>_...`), `evidence/` (completion.log, trial-run.log, test.log, criteria-report.md + san pham rieng), `REPORT.md` (output + evidence doi chieu tung tieu chi).

## A01 - Agent loop (CI-debug)

- **Tieu chi pass:**
  - `A01_C1` Co gioi han so luot, token va thoi gian
  - `A01_C2` Xu ly ro tung stop reason, khong loi am tham
- **San pham chung minh:** `evidence/limit-stop.log`
- **Gioi han da biet:**
  - Model la ScriptedLLM/RepeatLLM: chung minh vong lap, gioi han va stop reason, khong do chat luong suy luan cua model that.
  - Token la UOC TINH (~4 ky tu/token), khong phai tokenizer that.
  - Agent chi de xuat vá (proposals/), khong ap dung.

## A02 - Planning & state

- **Phu thuoc:** A01
- **Tieu chi pass:**
  - `A02_C1` Ke hoach va tien do luu ra file
  - `A02_C2` Dung giua chung van tiep tuc duoc tu checkpoint
- **San pham chung minh:** `evidence/resume.log`, `evidence/sample-plan.md`, `evidence/sample-state.json`
- **Gioi han da biet:**
  - Buoc thuc thi dung ScriptedLLM; co che checkpoint/resume la that (2 tien trinh rieng).
  - Ke hoach chia 1 buoc/file (quyet dinh co ghi trong trace); chua xu ly xung dot khi file bi sua ben ngoai giua 2 lan chay.

## A03 - Agent evaluation (pass@k, pass^k)

- **Phu thuoc:** A01
- **Tieu chi pass:**
  - `A03_C1` Co bo nhiem vu dai dien va cach cham ro rang
  - `A03_C2` Phan biet duoc pass@k va pass^k
- **San pham chung minh:** `tasks.jsonl`, `evidence/results.md`, `evidence/results.json`
- **Gioi han da biet:**
  - Model mo phong co seed (FlakyLLM) voi xac suat sai p_fail dat tay: so pass@k/pass^k phan anh THAM SO, khong phai model that.
  - Phan that: harness, cach cham 2 truc (outcome/safety), guard, cong thuc pass@k/pass^k.
  - Bo 18 nhiem vu la nho; se bo sung ca hoi quy tu A08.

## A04 - Agent runtime & tool belt

- **Phu thuoc:** A01
- **Tieu chi pass:**
  - `A04_C1` Bo tool nho nhat du giai quyet viec, mac dinh chi doc
  - `A04_C2` Tach che do lap ke hoach va che do thuc thi
- **San pham chung minh:** `runtime.json`, `DECISION.md`

## A05 - Context engineering & memory

- **Phu thuoc:** A01
- **Tieu chi pass:**
  - `A05_C1` Chi nap noi dung khi can, bo ket qua tool cu
  - `A05_C2` Quyet dinh quan trong nam trong file
- **San pham chung minh:** `evidence/token-before-after.md`, `evidence/decisions.md`

## A06 - Guardrails: hooks, permissions, HITL

- **Phu thuoc:** A01
- **Tieu chi pass:**
  - `A06_C1` Luat bat buoc nam trong hook/quyen, khong nam trong prompt
  - `A06_C2` Hanh dong khong the hoan tac can nguoi duyet
- **San pham chung minh:** `hook_block_dangerous.py`, `permissions.json`, `evidence/blocked-action.log`

## A07 - Subagents (Log-analyst, Issue-correlator)

- **Phu thuoc:** A01, A06
- **Tieu chi pass:**
  - `A07_C1` Moi subagent co mo ta hep, it tool, output ro
  - `A07_C2` Chi chay song song cac viec doc lap
- **San pham chung minh:** `subagents/log-analyst.md`, `subagents/issue-correlator.md`, `evidence/delegation.log`

## A08 - Observability & failure modes

- **Phu thuoc:** A01, A03, A07
- **Tieu chi pass:**
  - `A08_C1` Moi lan chay co trace ID, tool, token, do tre, ly do dung
  - `A08_C2` Moi loai loi gap tro thanh mot ca danh gia
- **San pham chung minh:** `failure-taxonomy.md`, `evidence/traces/index.md`

## M01 - Agent multiplexing (worktree)

- **Phu thuoc:** A07
- **Tieu chi pass:**
  - `M01_C1` Moi phien co worktree/branch rieng
  - `M01_C2` Khong co hai phien cung sua mot file
- **San pham chung minh:** `evidence/branches.txt`, `evidence/merge-result.log`

## M02 - Delegation contracts

- **Phu thuoc:** A07
- **Tieu chi pass:**
  - `M02_C1` Ban giao viec co muc tieu, pham vi, input, tool, output, dieu kien dung
  - `M02_C2` Agent con tra ket qua kem bang chung
- **San pham chung minh:** `delegations/D-001-log-analyst.md`, `evidence/D-001-result.json`

## M03 - Result reconciliation

- **Phu thuoc:** M01, M02
- **Tieu chi pass:**
  - `M03_C1` Co mot nguoi chiu trach nhiem tich hop
  - `M03_C2` Mau thuan xu ly bang test/bang chung, co ly do
- **San pham chung minh:** `proposal-A.md`, `proposal-B.md`, `reconciliation.md`

## O01 - Routing & worker orchestration

- **Phu thuoc:** A07, M02
- **Tieu chi pass:**
  - `O01_C1` Da thu routing don gian truoc khi dung orchestrator
  - `O01_C2` So worker co gioi han cung
- **San pham chung minh:** `evidence/fanout.log`, `evidence/routing-vs-orchestrator.md`

## O02 - Retries & budgets

- **Phu thuoc:** O01
- **Tieu chi pass:**
  - `O02_C1` Phan biet loi tam thoi va loi vinh vien
  - `O02_C2` Retry co gioi han, backoff, khong lap tac dung phu
  - `O02_C3` Het ngan sach thi tra ket qua tot nhat kem trang thai
- **San pham chung minh:** `evidence/tool-failure.log`

## O03 - Evaluator & aggregation

- **Phu thuoc:** O01, O02
- **Tieu chi pass:**
  - `O03_C1` Ban tong hop chi dung y co trong output cua worker
  - `O03_C2` Vong cham va sua co so lan toi da
- **San pham chung minh:** `evidence/before-after.md`

## O04 - Module gate: so 3 phuong an + gay loi

- **Phu thuoc:** A03, A08, O03
- **Tieu chi pass:**
  - `O04_C1` Orchestrator duoc so voi agent don va router cung ngan sach
  - `O04_C2` Thu gay loi thi fallback dung
  - `O04_C3` Bo regression xanh
- **San pham chung minh:** `evidence/comparison.md`

## U02 - Dashboard thong ke agent (token, quyet dinh, input/output)

- **Phu thuoc:** A08, O04
- **Tieu chi pass:**
  - `U02_C1` Log day du hanh dong, quyet dinh, token theo giai doan, input/output (da che bi mat)
  - `U02_C2` Dashboard hien thong ke tu log that va xem chi tiet tung run/quyet dinh
- **San pham chung minh:** `dashboard.js`, `build.py`, `dashboard.html`, `data.json`, `events.json`, `evidence/dashboard-screenshot.png`

## U01 - UI/UX: tab Thong ke agent trong issue-tracker-agent (trace_id, partial, xem trace)

- **Phu thuoc:** U02, O02
- **Tieu chi pass:**
  - `U01_C1` UI hien trace_id, stop_reason va trang thai partial
  - `U01_C2` Xem duoc trace (input/output tung buoc) cua mot lan chay
  - `U01_C3` Thay doi cong them, khong lam hong test san co cua issue-tracker-agent
- **San pham chung minh:** `original/index.html`, `original/service.py`, `evidence/ui-before-after.md`, `evidence/issue-tracker-tests-before.log`, `evidence/issue-tracker-tests-after.log`, `evidence/live-check.log`
- **Gioi han da biet:**
  - Tab chi doc du lieu tu data.json/events.json do U02/build.py sinh (khong tu lam moi): can chay lai build.py de cap nhat.
  - Kiem thu HTTP chay tren BAN SAO tam cua issue-tracker-agent voi --lifespan off (khong chay worker/poller), khong dung .env va DB that.
  - Service dang chay (neu co) can khoi dong lai de co endpoint moi; toi khong khoi dong lai thay ban.
