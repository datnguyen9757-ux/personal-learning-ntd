# Changelog

Định dạng theo [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), đánh phiên bản theo [SemVer](https://semver.org/).

<!-- entries -->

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
- Đánh dấu ngừng dùng theo lịch: `deprecation_date: 2027-06-30`.
