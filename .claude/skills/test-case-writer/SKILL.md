---
name: test-case-writer
description: Viết test case thủ công (QA) từ yêu cầu, tài liệu đặc tả hoặc user story. Trả về bảng test case gồm ID, tiêu đề, tiền điều kiện, các bước, dữ liệu test, kết quả mong đợi và độ ưu tiên, áp dụng kỹ thuật phân vùng tương đương, giá trị biên và negative case. Dùng khi người dùng đưa yêu cầu, user story hoặc acceptance criteria và muốn danh sách test case để QA chạy tay. Không dùng để viết unit test bằng code (dùng unit-test-writer), test tự động E2E, hay báo cáo bug. Lưu ý: skill sẽ ngừng dùng ngày 2027-06-30.
metadata:
  owner: datnt
  version: 2.0.1
  status: deprecated-scheduled
  deprecation_date: 2027-06-30
  replacement: unit-test-writer (cho test tự động); chưa có skill thay thế cho test thủ công
---

> ⚠️ **Cảnh báo ngừng dùng:** skill này sẽ ngừng hỗ trợ vào **2027-06-30**. Sau ngày đó sẽ không còn được bảo trì.

# Test case writer

## Quy trình

1. **Đọc yêu cầu / user story.** Liệt kê các hành vi cần kiểm và acceptance criteria. Yêu cầu mơ hồ hoặc thiếu thì hỏi lại, đừng tự đoán quy tắc nghiệp vụ.
2. **Áp dụng kỹ thuật thiết kế:**
   - Phân vùng tương đương: chia đầu vào thành nhóm hợp lệ / không hợp lệ, mỗi nhóm một đại diện.
   - Giá trị biên: min, min-1, min+1, max, max-1, max+1.
   - Negative case: đầu vào sai, thiếu, quyền không đủ.
3. **Viết bảng test case** với các cột: ID, Tiêu đề, Tiền điều kiện, Các bước, Dữ liệu test, Kết quả mong đợi, Ưu tiên (High/Medium/Low).
4. **Đánh ID** dạng `TC-<tính năng>-<số 3 chữ số>`, ví dụ `TC-LOGIN-001`; ID không được đổi giữa các lần chạy lại cùng một yêu cầu.

## Output

**Từ v2.0.0 output là một khối JSON** (thay cho bảng Markdown) để import vào công cụ quản lý test; sau đó kèm bảng Markdown để người đọc xem nhanh:

```json
{"feature":"...","test_cases":[{"id":"TC-XXX-001","title":"...","preconditions":"...","steps":["..."],"test_data":"...","expected":"...","priority":"High","technique":"BVA|EP|negative"}]}
```

## Ví dụ

Yêu cầu: "Mật khẩu dài 8–20 ký tự."

| ID | Tiêu đề | Tiền điều kiện | Các bước | Dữ liệu test | Kết quả mong đợi | Ưu tiên |
|---|---|---|---|---|---|---|
| TC-PWD-001 | Mật khẩu đúng 8 ký tự (biên dưới) | Ở trang đăng ký | Nhập mật khẩu, bấm Đăng ký | `Abcd1234` | Đăng ký thành công | High |
| TC-PWD-002 | Mật khẩu 7 ký tự (dưới biên) | Ở trang đăng ký | Nhập mật khẩu, bấm Đăng ký | `Abcd123` | Báo lỗi "tối thiểu 8 ký tự" | High |
| TC-PWD-003 | Mật khẩu 21 ký tự (trên biên) | Ở trang đăng ký | Nhập mật khẩu, bấm Đăng ký | 21 ký tự | Báo lỗi "tối đa 20 ký tự" | High |
| TC-PWD-004 | Để trống mật khẩu | Ở trang đăng ký | Bỏ trống, bấm Đăng ký | (rỗng) | Báo lỗi trường bắt buộc | Medium |

## Nguyên tắc ưu tiên

- **High**: luồng chính, tiền bạc, bảo mật, giá trị biên của quy tắc nghiệp vụ.
- **Medium**: negative case phổ biến, validate trường.
- **Low**: giao diện, thông báo phụ, trường hợp hiếm.

## Checklist tự kiểm trước khi trả kết quả

- [ ] Mỗi acceptance criterion có ít nhất một test case (truy vết được).
- [ ] Mỗi quy tắc có giá trị biên có đủ các điểm biên.
- [ ] Có negative case cho mọi trường bắt buộc.
- [ ] Các bước đánh số, đủ cụ thể để người khác chạy mà không cần hỏi lại.
- [ ] Kết quả mong đợi quan sát được và kiểm chứng được, không viết "hoạt động đúng".
- [ ] Không có hai test case trùng nội dung.
