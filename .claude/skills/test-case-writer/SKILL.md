---
name: test-case-writer
description: Viết test case thủ công (QA) từ yêu cầu, tài liệu đặc tả hoặc user story. Trả về bảng test case gồm ID, tiêu đề, tiền điều kiện, các bước, dữ liệu test, kết quả mong đợi và độ ưu tiên, áp dụng kỹ thuật phân vùng tương đương, giá trị biên và negative case. Dùng khi người dùng đưa yêu cầu, user story hoặc acceptance criteria và muốn danh sách test case để QA chạy tay. Không dùng để viết unit test bằng code (dùng unit-test-writer), test tự động E2E, hay báo cáo bug.
metadata:
  owner: datnt
  version: 1.0.0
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
4. **Đánh ID** dạng `TC-<tính năng>-<số 3 chữ số>`, ví dụ `TC-LOGIN-001`.

## Output

Một bảng Markdown, mỗi hàng một test case, mỗi test case chỉ kiểm một ý.
