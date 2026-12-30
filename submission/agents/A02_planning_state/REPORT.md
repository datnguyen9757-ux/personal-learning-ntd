# REPORT A02 - Planning & state

- Sinh tu dong: 2026-12-30T10:06:40 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (5 test, 0.293s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`evidence/resume.log`](evidence/resume.log) - 1644 byte
- [`evidence/sample-plan.md`](evidence/sample-plan.md) - 327 byte
- [`evidence/sample-state.json`](evidence/sample-state.json) - 743 byte
- Ma nguon: [`planning_state.py`](planning_state.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| A02_C1 | Ke hoach va tien do luu ra file | test_A02_C1_atomic_checkpoint_no_tmp_left<br>test_A02_C1_plan_and_state_written_to_files | PASS |
| A02_C2 | Dung giua chung van tiep tuc duoc tu checkpoint | test_A02_C2_changed_goal_refuses_resume<br>test_A02_C2_crash_mid_step_reruns_only_that_step<br>test_A02_C2_resume_in_separate_process_skips_done_steps | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/resume.log](evidence/resume.log) |
| San pham/bang chung rieng | [evidence/sample-plan.md](evidence/sample-plan.md) |
| San pham/bang chung rieng | [evidence/sample-state.json](evidence/sample-state.json) |

### Trich log chay thu (dau file)

```
# trial run A02
# cmd: python demo.py
# time: 2026-12-30T10:06:40
# exit: 0  (0.4s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

$ planning_state.py prepare --work C:\Users\Datng\AppData\Local\Temp\a02_sioyzvcp\proj  (pid rieng, exit=0)
prepared C:\Users\Datng\AppData\Local\Temp\a02_sioyzvcp\proj

$ planning_state.py run --work C:\Users\Datng\AppData\Local\Temp\a02_sioyzvcp\proj --stop-after 2  (pid rieng, exit=0)
PLAN moi: ['S1:api.py', 'S2:cli.py', 'S3:flights.py', 'S4:report.py']
  S1 api.py -> done (token 79)
  S2 cli.py -> done (token 79)
DUNG GIUA CHUNG sau 2 buoc (mo phong gian doan)
STATUS: interrupted

```

## 4. Gioi han da biet

- Buoc thuc thi dung ScriptedLLM; co che checkpoint/resume la that (2 tien trinh rieng).
- Ke hoach chia 1 buoc/file (quyet dinh co ghi trong trace); chua xu ly xung dot khi file bi sua ben ngoai giua 2 lan chay.
