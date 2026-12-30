# REPORT A02 - Planning & state

- Sinh tự động: 2026-12-30T10:06:40 bởi `run_task.py` (không sửa tay)
- Kết quả test: **OK** (5 test, 0.293s)  |  Vấn đề: không

## 1. Đầu ra chính (output)

- [`evidence/resume.log`](evidence/resume.log) - 1644 byte
- [`evidence/sample-plan.md`](evidence/sample-plan.md) - 327 byte
- [`evidence/sample-state.json`](evidence/sample-state.json) - 743 byte
- Mã nguồn: [`planning_state.py`](planning_state.py)

## 2. Đối chiếu tiêu chí với bằng chứng

| Tiêu chí | Nội dung | Test chứng minh | Kết quả |
|---|---|---|---|
| A02_C1 | Kế hoạch và tiến độ lưu ra file | test_A02_C1_atomic_checkpoint_no_tmp_left<br>test_A02_C1_plan_and_state_written_to_files | PASS |
| A02_C2 | Dừng giữa chừng vẫn tiếp tục được từ checkpoint | test_A02_C2_changed_goal_refuses_resume<br>test_A02_C2_crash_mid_step_reruns_only_that_step<br>test_A02_C2_resume_in_separate_process_skips_done_steps | PASS |

## 3. Bằng chứng (log)

| Loại | File |
|---|---|
| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |
| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |
| Sản phẩm/bằng chứng riêng | [evidence/resume.log](evidence/resume.log) |
| Sản phẩm/bằng chứng riêng | [evidence/sample-plan.md](evidence/sample-plan.md) |
| Sản phẩm/bằng chứng riêng | [evidence/sample-state.json](evidence/sample-state.json) |

### Trích log chạy thử (đầu file)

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

## 4. Giới hạn đã biết

- Bước thực thi dùng ScriptedLLM; cơ chế checkpoint/resume là thật (2 tiến trình riêng).
- Kế hoạch chia 1 bước/file (quyết định có ghi trong trace); chưa xử lý xung đột khi file bị sửa bên ngoài giữa 2 lần chạy.
