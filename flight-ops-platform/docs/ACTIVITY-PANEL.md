# Khung "Hoạt động trực tiếp"

Hiện bên phải mọi màn hình (không cần đăng nhập) (màn rộng ≥1280px; nút ✕ ẩn, "Hiện hoạt động" ở thanh bên để bật lại; lựa chọn nhớ trong localStorage).

| Mục | Nội dung |
|---|---|
| Đang chạy (n) | việc chưa kết thúc: job nền (sao lưu), request ghi đang xử lý, orchestrator; có đồng hồ giây |
| Dòng thời gian | mới nhất ở trên; click một dòng để mở chi tiết (trace_id, path, lý do quyết định) |
| Loại | `API` thao tác/request · `UI` hành động giao diện · `Job` · `Log` log server · `Agent` · `Tool` · `Quyết định` · `Skill` |
| Chip | người dùng, mã HTTP, thời gian ms, token (ước tính) |
| Điều khiển | Tạm dừng · Xóa danh sách (không xóa log) · "Hiện cả thao tác xem" (mặc định ẩn GET dữ liệu thường) |

Ví dụ khi bấm **Chạy phân tích**: `API POST Chạy orchestrator…` → `Job Orchestrator phân tích sự cố` (đang chạy) → `orchestrator quyết định «chia việc» → [3 facet]` →
`log-analyst nạp skill 'incident-triage'` → `log-analyst chạy tool error_report` → … → `kiểm chứng bằng chứng` → `orchestrator quyết định «kết quả» → ok`.

API: `GET /api/admin/live?since=<seq>&limit=300` → `{seq, events[], active[]}`. Chỉ admin (prefix `/api/admin/`).
Khung tự poll không được ghi vào nhật ký hoạt động và không gia hạn phiên.
