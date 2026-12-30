# Quyet dinh runtime & tool belt (A04)

## Chon: vong lap tu viet (`core/loop.py`) cho cac agent van hanh; giu `claude -p` / Agent SDK dang co cho chat

| Tieu chi | Tu viet (`core/loop.py`) | `claude -p` (issue-tracker-agent) | Claude Agent SDK (chat web app) |
|---|---|---|---|
| Gioi han luot/token/thoi gian + stop reason tuong minh | Co, tu kiem soat tung nhanh | Co (`--max-turns`, ngan sach), it kiem soat chi tiet | Co (max_turns, budget) |
| Guard bang code truoc MOI tool call | Co, ngay trong vong lap | Qua permissions.json + hook, phu thuoc CLI | Qua callback `can_use_tool` |
| Test xac dinh bang model gia lap | **De** (ScriptedLLM) | Kho (can goi model that) | Kho |
| Trace (token/tool/do tre/quyet dinh) cho dashboard | Ghi truc tiep | Phai parse stream-json | Phai parse message |
| Chi phi bao tri | Tu duy tri vong lap | Thap | Thap |
| Chat luong suy luan model that | Can adapter (chua co) | **Co san** | **Co san** |

Ly do: bai tap can *chung minh co che* (gioi han, checkpoint, guard, pass^k) mot cach lap lai duoc, nen vong lap tu viet voi model gia lap la phu hop. Khong thay the `claude -p`/SDK dang chay that; adapter model that la viec con lai (xem gioi han).

## Bo tool nho nhat du giai quyet viec (xem `runtime.json`)
- 6 tool doc/de xuat dung duoc 3 nhom viec (ci_debug, log_analysis, triage). Moi tool co `needed_for`; test kiem khong tool nao thua.
- Chi 1 tool ghi: `apply_patch`, **chi o che do execute**, khong hoan tac nen luon can nguoi duyet.
- Co y KHONG cap: `run_shell`, `delete_file`, `write_file`, `web_fetch`, `git_push`.

## Tach che do
- `plan` la mac dinh. `execute` chi bat duoc khi file ke hoach co dong `APPROVED-BY: <ten>` do nguoi them (agent khong tu duyet).
