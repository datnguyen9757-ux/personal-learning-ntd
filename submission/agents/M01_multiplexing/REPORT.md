# REPORT M01 - Agent multiplexing (worktree)

- Sinh tu dong: 2026-12-30T10:06:59 boi `run_task.py` (khong sua tay)
- Ket qua test: **OK** (6 test, 1.247s)  |  Van de: khong

## 1. Dau ra chinh (output)

- [`evidence/branches.txt`](evidence/branches.txt) - 723 byte
- [`evidence/merge-result.log`](evidence/merge-result.log) - 1692 byte
- Ma nguon: [`multiplex.py`](multiplex.py)

## 2. Doi chieu tieu chi voi bang chung

| Tieu chi | Noi dung | Test chung minh | Ket qua |
|---|---|---|---|
| M01_C1 | Moi phien co worktree/branch rieng | test_M01_C1_each_branch_has_exactly_one_commit_ahead_of_main<br>test_M01_C1_each_session_has_own_branch_and_worktree | PASS |
| M01_C2 | Khong co hai phien cung sua mot file | test_M01_C2_merge_is_conflict_free_and_shared_tests_pass<br>test_M01_C2_no_two_sessions_modify_same_file<br>test_M01_C2_out_of_scope_write_blocked_and_not_in_diff<br>test_M01_C2_overlapping_partitions_rejected_before_running | PASS |

## 3. Bang chung (log)

| Loai | File |
|---|---|
| Log hoan thanh | [evidence/completion.log](evidence/completion.log) |
| Log chay thu | [evidence/trial-run.log](evidence/trial-run.log) |
| Log test | [evidence/test.log](evidence/test.log) |
| Bao cao tieu chi | [evidence/criteria-report.md](evidence/criteria-report.md) |
| San pham/bang chung rieng | [evidence/branches.txt](evidence/branches.txt) |
| San pham/bang chung rieng | [evidence/merge-result.log](evidence/merge-result.log) |

### Trich log chay thu (dau file)

```
# trial run M01
# cmd: python demo.py
# time: 2026-12-30T10:06:59
# exit: 0  (1.4s)
# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.

== 0. Kiem tra phan vung truoc khi chay
  TU CHOI (2 phien cung vung docs/): phan vung chong nhau: [('a', 'b', 'docs/', 'docs/API.md')]

== 1. Chay 3 phien song song, moi phien 1 worktree + 1 branch
  tests   branch=session/tests   stop=end_turn trace=0ff66f854056 bi-chan=0
  docs    branch=session/docs    stop=end_turn trace=05c41a5f2d39 bi-chan=0
  review  branch=session/review  stop=end_turn trace=ce950eba078f bi-chan=1

== 2. File moi phien da sua (git diff main...branch)
  tests  : ['tests/test_stats.py']
```

## 4. Gioi han da biet

- Model trong demo/test la ScriptedLLM (xac dinh): chung minh co che, KHONG chung minh chat luong model that.
