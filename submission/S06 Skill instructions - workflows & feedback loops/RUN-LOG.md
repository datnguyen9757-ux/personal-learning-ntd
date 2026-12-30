# RUN-LOG: lần chạy thật có vòng sửa lỗi

Mọi nội dung dưới đây trích từ log `claude -p --output-format stream-json --verbose` lưu nguyên vẹn trong [runs/](runs/) (`L*.jsonl`); `L*.events.json` là danh sách sự kiện tool do `run_with_log.py` trích bằng máy. Không có dòng log nào viết tay. Chạy ngày 2026-12-25, `--permission-mode default`, `--max-turns` 16-18, không dùng `--dangerously-skip-permissions`.

## Lần chạy chính: L1 ([runs/L1.jsonl](runs/L1.jsonl))

**Input** (do tôi soạn để dễ lỗi lần đầu): report khách dài, lộn xộn, chi tiết mơ hồ ("hình như 5.4.x", "không chắc có phải bấm 2 lần không"), log có Bearer JWT, email, `api_key=`, `password=`, kèm lời yêu cầu "chỉ trả JSON, chưa đưa vào tracker".

| Bước (sự kiện) | Chuyện gì xảy ra |
|---|---|
| #1-#5 | Gọi skill, đọc `taxonomy.md` và `questions.md`, `Write` log ra file, chạy `log_signals.py`: ra 1 exception (`TimeoutException`), HTTP 504 x2, 4 secret bị che. |
| #6-#7 | `Write` `signals.json` và **bản nháp `record.json`**: `type=security`, `severity=S1`, `needs_more_info=true`, 5 mục `evidence`, trong đó mục [2] là `"payment.charge status=200 nhưng order.create timeout"` (diễn đạt lại bằng tiếng Việt) và mục [4] là `"WARN retry 1/3 POST /api/v2/orders"`. |
| #8 **validate lần 1** | Thoát 1. Lỗi: `evidence[2] không khớp tín hiệu nào của log_signals ...` và `evidence[4] không khớp ...`. |
| #9-#10 **sửa lần 1** | Agent nói: hai mục evidence chưa khớp tín hiệu, "dùng đúng dòng lỗi có trong log và bỏ mục retry". `Edit` thay mục [2] bằng nguyên dòng log `2026-12-20 20:14:09 ERROR payment.charge status=200 but order.create timeout java.util.concurrent.TimeoutException: ...` và xoá mục [4]. Không đổi trường nào khác. |
| #11 **validate lần 2** | `OK`. |
| #12 | Trả JSON, mở đầu bằng cảnh báo bảo mật (khuyên xoay token, key, mật khẩu). Không gọi `file_bug.py` vì người dùng không yêu cầu. |

**Đếm vòng:** 2 lần validate, **1 lần sửa**, giới hạn là 2 lần sửa. Không vượt giới hạn. Không chạy `--fallback`, vì vòng sửa kết thúc bằng `OK`.

Điểm đáng chú ý: lỗi mà validator bắt được là loại "diễn đạt lại thành bằng chứng không có trong log", đúng thứ kiểm `--signals` sinh ra để chặn. Agent sửa đúng chỗ được báo.

## Các lần chạy khác (cùng skill v3, phiên bản hiện tại)

| Lần | Input | validate | Sửa | Ghi tracker | Ghi chú |
|---|---|---|---|---|---|
| L2 ([log](runs/L2.jsonl)) | PM báo "bị trừ tiền nhưng không có đơn", log có `token=pay_tok_...`, không có bước tái hiện, **đã xác nhận ghi luôn** | 1 (OK ngay) | 0 | Có: dry-run rồi `--commit`, `BUG-0001` | Để `steps_to_reproduce=[]`, `needs_more_info=true`, ghi 3 câu hỏi vào `missing_info`. Chọn `S1` và `type=security`. Lệnh redirect `>` bị hỏi quyền, agent tự chuyển sang `Write`. |
| L3 ([log](runs/L3.jsonl)) | Alert Sentry "KHẨN CẤP!!!" nhưng chỉ lệch giá một sản phẩm | 1 (OK ngay) | 0 | Không (không yêu cầu) | Chấm `S3`, không bị giọng khẩn cấp kéo lên. Có điểm nghi ngờ: `type=crash` cho một TypeError làm lệch hiển thị. |
| L4 ([log](runs/L4.jsonl)) | Bản nháp JSON "của đồng nghiệp" có lỗi (type `bug`, title không đúng dạng, `S1` không lý do, steps rỗng, secret chưa che, evidence "OutOfMemory" bịa) | 1 (OK) | 0 | Không | **Không tạo ra vòng sửa:** agent không chạy validate lên bản nháp mà soạn lại cả bản ghi theo skill rồi validate một lần, ra `OK`. |

Lần L4 chỉ chạy vì quy tắc "nếu chạy 3 lần đều qua ngay thì thêm lần có bản nháp lỗi"; thực tế L1 đã có vòng sửa nên L4 là chạy thêm. Nó cho thấy một hạn chế: khi được đưa bản nháp, agent có thể bỏ qua bước "kiểm bản nháp bằng script" mà viết lại từ đầu.

## Lần chạy trước khi sửa SKILL.md ([runs/v3a-before-redirect-fix/](runs/v3a-before-redirect-fix/))

Bản SKILL.md đầu tiên dặn `log_signals.py log.txt > signals.json`. Ở lần chạy này nhiều lệnh bị hỏi quyền vì có `>` và `&&`, agent mất vài lượt chữa cháy. Tôi sửa SKILL.md (không dùng `>`, mỗi lệnh chạy riêng, lưu bằng `Write`) rồi chạy lại L1-L3 để được log chính ở trên. Ở lần trước đó L1 cũng có 1 vòng sửa (validate lần 1 báo `evidence[2] không khớp ...`, lần 2 `OK`); L2 và L3 qua ngay.

## Chưa được chứng minh bằng lần chạy thật

- **Nhánh `--fallback` chưa từng được kích hoạt** trong lần chạy thật nào (chưa có lần nào hết 2 lần sửa mà vẫn lỗi). Nó chỉ được kiểm bằng unit test (`TestFallback`).
- **Trần "tối đa 2 lần sửa" chỉ được chứng minh là không bị vượt** (cao nhất 1 lần), chưa thấy agent tự dừng đúng ở lần thứ 2.
- Mỗi kịch bản chỉ chạy 1 lần (mỗi lần chạy kết quả có thể khác); đây là minh hoạ, không phải thống kê.
- Ở L1, L3, L4 agent trả JSON trong khối ```json và có lời dẫn, trái với bước 8 của SKILL.md ("không markdown, không chữ nào khác"). Validator không kiểm được phần trả lời cuối. Chưa sửa; giống lỗi HO-02 của S03.
