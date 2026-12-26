# Changelog

Định dạng theo [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), đánh phiên bản theo [SemVer](https://semver.org/).

<!-- entries -->

## [2.0.2] - 2026-12-26

### Fixed
- Ví dụ chỉ có bảng Markdown, thiếu khối JSON là output chính từ v2.0.0: thêm ví dụ JSON (review PR S07).
- Bảng ví dụ: các bước được đánh số (đúng checklist) và thêm cột Kỹ thuật khớp trường `technique`.
- Description nêu output JSON + bảng, thay vì chỉ "bảng".

### Deprecated
- Ghi rõ theo chính sách vòng đời: skill ngừng dùng ngày 2027-06-30 (đã đặt từ 1.0.0). Từ nay chỉ nhận sửa lỗi.

## [2.0.1] - 2026-12-26

### Fixed
- Description nhắc ngày ngừng dùng để người dùng biết trước khi chọn skill.
- Làm rõ quy tắc ID ổn định giữa các lần chạy lại.

## [2.0.0] - 2026-12-26

### Changed
- **BREAKING:** output chuyển từ bảng Markdown sang khối JSON (`test_cases[]`, có thêm trường `technique`) kèm bảng Markdown. Bảng 7 cột cũ không còn là output chính.

## [1.2.0] - 2026-12-26

### Added
- Checklist tự kiểm 6 mục, gồm kiểm tra truy vết yêu cầu - test case.

## [1.1.0] - 2026-12-26

### Added
- Ví dụ bảng test case áp dụng giá trị biên.
- Nguyên tắc chọn mức ưu tiên High/Medium/Low.

## [1.0.0] - 2026-12-26

### Added
- Bản đầu: bảng test case 7 cột, phân vùng tương đương, giá trị biên, negative case.

### Deprecated
- Đánh dấu ngừng dùng theo lịch: `deprecation_date: 2027-06-30`.
