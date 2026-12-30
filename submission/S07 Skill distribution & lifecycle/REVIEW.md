# Review PR S07: Skill distribution & lifecycle

- **PR được review:** `s07-skill-distribution-lifecycle` → `submission` (11 commit, 10 tag)
- **Reviewer:** Claude (Opus 5.5), thay cho "reviewer thứ hai" theo chính sách vòng đời vì PR có thay đổi major (2.0.0).
- **Ngày:** 2026-12-26

## Kết quả đánh giá theo yêu cầu bài

| # | Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|---|
| 1 | Có skill viết unit test trong `.claude/skills` | ✅ Đạt | `.claude/skills/unit-test-writer/SKILL.md` |
| 2 | Có skill viết test case trong `.claude/skills` | ✅ Đạt | `.claude/skills/test-case-writer/SKILL.md` |
| 3 | Chỉnh sửa qua 3–5 phiên bản | ✅ Đạt | Mỗi skill 5 phiên bản (1.0.0 → 2.0.1), 1 commit/phiên bản, có tag `<skill>/vX.Y.Z` |
| 4 | Có thông tin chủ (owner) | ✅ Đạt | `metadata.owner: datnt` ở cả hai skill |
| 5 | Có phiên bản | ✅ Đạt | `metadata.version` + `CHANGELOG.md` theo SemVer |
| 6 | Chỉ skill test case có ngày ngừng dùng | ✅ Đạt | `test-case-writer` có `deprecation_date: 2027-06-30`; `unit-test-writer` không có |
| 7 | Đã push lên git | ✅ Đạt | Nhánh và 10 tag đã có trên `origin` |

**Điểm: 9/10.** Đủ cả 7 tiêu chí. Trừ 1 điểm vì 4 điểm chưa nhất quán bên dưới (không chặn merge).

## Phát hiện

| # | Mức | File | Vấn đề | Xử lý |
|---|---|---|---|---|
| R1 | Nên sửa | `test-case-writer/SKILL.md` | Từ v2.0.0 output chính là JSON, nhưng phần Ví dụ chỉ có bảng Markdown; người dùng/mô hình không có mẫu JSON để bắt chước. Description vẫn nói "trả về bảng". | 2.0.2: thêm ví dụ JSON, sửa description |
| R2 | Nhỏ | `test-case-writer/SKILL.md` | Checklist yêu cầu "các bước đánh số" nhưng bảng ví dụ ghi "Nhập mật khẩu, bấm Đăng ký"; bảng thiếu cột ứng với trường `technique`. | 2.0.2: đánh số bước, thêm cột Kỹ thuật |
| R3 | Nhỏ | `test-case-writer/CHANGELOG.md` | Chính sách (README, bước 1) yêu cầu ghi ngừng dùng vào mục **Deprecated**, nhưng CHANGELOG 1.0.0 để ở mục Added. | 2.0.2: chuyển sang mục Deprecated |
| R4 | Nhỏ | `unit-test-writer/SKILL.md` | Bước 4 bắt buộc chú thích `# Arrange/# Act/# Assert`, nhưng ví dụ error case không có. Định dạng output v2.0.0 (bảng + dòng kết quả chạy) không có mẫu. | 2.0.2: sửa ví dụ, thêm output mẫu |

## Điểm tốt

- Description của hai skill loại trừ lẫn nhau rõ ràng (unit test bằng code ↔ test case thủ công), giảm kích hoạt nhầm.
- Bump version đúng SemVer: 2.0.0 là thay đổi định dạng output, đúng là breaking.
- Có quy trình ngừng dùng 3 bước, trường `replacement`, và cảnh báo hiển thị ngay đầu skill.

## Kết luận

**Approve (kèm góp ý).** Có thể merge PR này; các góp ý R1–R4 được sửa ở PR tiếp theo (nhánh `s07-review-fixes`, cả hai skill lên **2.0.2**, patch).
