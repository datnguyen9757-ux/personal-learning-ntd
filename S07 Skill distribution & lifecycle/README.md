# S07 – Skill distribution & lifecycle

Quản lý skill như quản lý code: có chủ, có phiên bản, có ngày ngừng dùng.

## Các skill

| Skill | Owner | Version hiện tại | deprecation_date | Trạng thái |
|---|---|---|---|---|
| [unit-test-writer](../.claude/skills/unit-test-writer/SKILL.md) | datnt | 2.0.2 | — | active |
| [test-case-writer](../.claude/skills/test-case-writer/SKILL.md) | datnt | 2.0.2 | 2027-06-30 | deprecated-scheduled |

Mỗi skill có `CHANGELOG.md` (Keep a Changelog + SemVer) cạnh `SKILL.md`. Thông tin vòng đời nằm trong `metadata` của frontmatter.

## Lịch sử phiên bản (git tag dạng `<skill>/vX.Y.Z`)

| Version | Loại | unit-test-writer | test-case-writer |
|---|---|---|---|
| 1.0.0 | bản đầu | quy trình, AAA, mock, chạy test | bảng 7 cột, EP/BVA/negative, đánh dấu ngừng dùng |
| 1.1.0 | minor | ví dụ pytest, edge case hay sót | ví dụ bảng, nguyên tắc ưu tiên |
| 1.2.0 | minor | checklist tự kiểm | checklist tự kiểm + truy vết yêu cầu |
| 2.0.0 | **major** | output: code + bảng tóm tắt + kết quả chạy | output: JSON + bảng Markdown |
| 2.0.1 | patch | sửa description (loại trừ snapshot) | sửa description, quy tắc ID ổn định |
| 2.0.2 | patch | sửa ví dụ AAA, thêm output mẫu (theo review) | thêm ví dụ JSON, bước đánh số, mục Deprecated (theo review) |

Kết quả review PR đầu tiên: [REVIEW.md](REVIEW.md).

## Chính sách vòng đời

**Ai duyệt.** Owner (`metadata.owner`) tự duyệt thay đổi patch/minor. Thay đổi major và việc đặt hoặc dời ngày ngừng dùng cần thêm một reviewer thứ hai xem qua pull request.

**Cách tăng version (SemVer).**
- MAJOR: đổi định dạng output hoặc hành vi khiến nơi đang dùng phải sửa.
- MINOR: thêm khả năng, ví dụ, checklist mà không phá output cũ.
- PATCH: sửa lỗi, chỉnh description, sửa chính tả.
- Mỗi version = một commit, cập nhật `metadata.version` + `CHANGELOG.md`, rồi gắn tag `<skill>/vX.Y.Z`.

**Quy trình ngừng dùng.**
1. Thông báo: thêm `status: deprecated-scheduled`, `deprecation_date` và dòng cảnh báo đầu `SKILL.md`; ghi vào CHANGELOG (mục Deprecated). Báo trước tối thiểu 6 tháng.
2. Giai đoạn chuyển tiếp: chỉ nhận sửa lỗi, không thêm tính năng; chỉ rõ skill thay thế trong `replacement`.
3. Đến ngày ngừng dùng: đổi `status: deprecated`, bỏ khỏi `.claude/skills/` (bản cũ vẫn tra được qua tag), tag cuối `<skill>/vX.Y.Z-final`.

`test-case-writer` đang ở bước 1 (ngừng dùng 2027-06-30). `unit-test-writer` không có ngày ngừng dùng.
