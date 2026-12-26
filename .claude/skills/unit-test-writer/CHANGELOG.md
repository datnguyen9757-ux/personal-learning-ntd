# Changelog

Định dạng theo [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), đánh phiên bản theo [SemVer](https://semver.org/).

<!-- entries -->

## [2.0.2] - 2026-12-26

### Fixed
- Ví dụ error case thiếu chú thích Arrange/Act/Assert, trái với bước 4 của quy trình (review PR S07).
- Thêm output mẫu cho phần 2 (bảng tóm tắt + dòng kết quả chạy) để khớp định dạng v2.0.0.

## [2.0.1] - 2026-12-26

### Fixed
- Description: loại trừ rõ test snapshot giao diện để tránh kích hoạt nhầm.

## [2.0.0] - 2026-12-26

### Changed
- **BREAKING:** output gồm code test + bảng tóm tắt case + dòng kết quả chạy theo thứ tự cố định; nơi nào đọc output cũ (chỉ code + vài dòng tóm tắt) cần cập nhật.

## [1.2.0] - 2026-12-26

### Added
- Checklist tự kiểm 6 mục trước khi trả kết quả.

## [1.1.0] - 2026-12-26

### Added
- Ví dụ pytest hoàn chỉnh theo Arrange-Act-Assert.
- Danh sách edge case thường bị bỏ sót (rỗng, null, số thực, Unicode, thời gian).

## [1.0.0] - 2026-12-26

### Added
- Bản đầu: phát hiện framework, cấu trúc Arrange-Act-Assert, phủ happy path / edge / error, mock phụ thuộc ngoài, đặt tên test, chạy test.
