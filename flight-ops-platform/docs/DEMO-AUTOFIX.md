# Demo: user báo lỗi → orchestrator tự sửa ở nhánh riêng → admin duyệt mới merge

```
user báo lỗi (nút "Báo lỗi")
   └─> Orchestrator nhận ticket (autopilot)            nhánh chính: mock-project  (KHÔNG bị agent chạm)
         ├─ triage: log-analyst / issue-correlator / data-quality (song song)
         ├─ root-cause: đọc mã, tìm nguyên nhân gốc, bằng chứng file:dòng được kiểm với mã thật
         ├─ fixer: sửa tối thiểu + test hồi quy, trong WORKTREE riêng, nhánh agent/fix-<n>-…
         ├─ verify: pipeline TỰ chạy lại test, đọc diff thật, kiểm chứng HEAD nhánh chính không đổi
         ├─ review (BẮT BUỘC, trước khi admin thấy báo cáo): kiểm tra tất định + agent reviewer độc lập
         │     code change · bảo mật · test (test mới phải FAIL trên mã gốc) · triển khai
         └─ báo cáo + CHỜ ADMIN  ──(admin bấm Phê duyệt)──> merge --no-ff vào mock-project
                                  └(admin Từ chối)──> không gì đổi; nhánh agent được giữ lại
```

## Chạy
1. Bật autopilot (mặc định tắt vì mỗi ticket tốn lượt model và gửi log/mã nguồn tới Claude/DeepSeek): `TICKET_AUTOPILOT=true` trong `.env`, hoặc `.\start.ps1 -Autopilot`.
2. Nhánh chính = nhánh đang checkout (ví dụ `mock-project`), đổi bằng `FIX_BASE_BRANCH`. Repo gốc: `FIX_REPO_DIR` (mặc định repo chứa dự án). Worktree của agent ở `.agent-worktrees/` (gitignored).
3. Kịch bản: `python scripts/demo_autofix.py` (đóng vai user, theo dõi tiến trình). Hoặc tự báo lỗi trên UI. Khung bên phải hiện từng bước; tab **Quản trị → Ticket tự động** hiện tiến trình, báo cáo, diff và nút Phê duyệt / Từ chối.
4. Lỗi dùng cho demo là lỗi **thật** trong dữ liệu nguồn: "Russia" (14 chuyến) và "Russian Federation" cùng là Nga nhưng báo cáo theo quốc gia tách hai dòng, do `COUNTRY_ALIASES` trong `backend/app/normalize.py` thiếu một ánh xạ. Việc chọn tên chuẩn là quyết định nghiệp vụ nên báo cáo nêu rõ cho admin.

## Stage review (trước khi báo cáo tới admin)
- Kiểm tra tất định (`agents/reviewchecks.py`, không LLM): quét dòng thêm vào tìm bí mật/eval/tắt TLS/shell/URL ngoài; phạm vi file; đổi phụ thuộc/Docker; biên dịch; kích thước diff; test hồi quy mới có **fail trên mã gốc** không (checkout tạm detached) và không xóa test cũ; yếu tố triển khai (restart, build, schema, nạp lại dữ liệu).
- Agent `reviewer` (chỉ đọc) đọc diff + kết quả check, đánh giá 4 khía cạnh, bằng chứng được kiểm với diff/mã thật.
- Kết luận `reject` nếu có check **fail** (agent không bỏ qua được), reviewer từ chối, hoặc reviewer trả kết quả không hợp lệ ⇒ ticket `needs_human`, không đề nghị merge. `approve_with_notes` nếu có cảnh báo (vẫn chờ admin, kèm lưu ý trong báo cáo).

## Các ràng buộc (cứng, ở code — không dựa vào prompt)
| Ràng buộc | Nơi thực thi |
|---|---|
| Agent chỉ làm việc ở nhánh `agent/*` trong worktree riêng | `gitops.create_worktree` (từ chối tên khác), `gitops.commit_all` (từ chối nhánh không phải `agent/`) |
| Mọi thay đổi vào nhánh chính cần admin | `gitops.merge_into_base` bắt buộc `Approval`; chỉ endpoint `/approve` (cần `confirm:true`) tạo được |
| Agent không có công cụ git | `codetools.make_tools`: chỉ đọc/tìm/sửa file/chạy test |
| Phạm vi file | ghi chỉ trong `backend/app`, `backend/tests`, `agents`, `orchestrator`, `frontend/src`; cấm `conftest.py`, `auth.py`, `adminlog.py`, `gitops.py`, `codetools.py`, `fixflow.py`, `.env`, dữ liệu |
| Không tin lời agent | pipeline tự chạy test, tự đọc diff, kiểm bằng chứng `file:dòng` với mã thật; sửa ngoài phạm vi ⇒ từ chối |
| Nhánh chính nguyên vẹn | báo cáo ghi HEAD trước/sau; đổi giữa chừng ⇒ dừng, `needs_human` |
| Merge an toàn | từ chối nếu thư mục chính không ở nhánh chính hoặc file sẽ merge đang có thay đổi chưa commit |

## Giới hạn trung thực
- Chất lượng sửa phụ thuộc model (mặc định Haiku). Test tự động dùng client Claude GIẢ trên repo git tạm: chứng minh luồng và ràng buộc, không chứng minh Haiku sửa đúng.
- Không có đăng nhập, nên "admin" là bất kỳ ai truy cập được cổng server (chỉ lắng nghe 127.0.0.1). Nút Phê duyệt có hộp xác nhận và `confirm:true` ở API nhưng không phải xác thực.
- Sau khi merge cần khởi động lại backend để nạp mã; dữ liệu đã nạp trước đó cần nạp lại để hưởng bản sửa alias.
- Một ticket tại một thời điểm (semaphore 1).
