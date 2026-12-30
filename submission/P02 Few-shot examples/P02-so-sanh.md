# P02: So sánh kết quả few-shot với P01

Cả hai bài dùng cùng 5 input và cùng bộ kiểm tra. Mỗi prompt chạy trong một session riêng. P02 chỉ khác P01 ở chỗ có thêm khối `<examples>`, xem [P02-prompt.md](P02-prompt.md).

## Tổng quan

| File | Kiểm tra P01 | Kiểm tra P02 | category / priority / needs_human | confidence P01 → P02 | reply_draft (số từ) P01 → P02 |
|---|---|---|---|---|---|
| [P02-01](P02-01.md) | 11/11 | 11/11 | giống | 0.97 → 0.95 | 48 → 38 |
| [P02-02](P02-02.md) | 11/11 | 11/11 | giống | 0.95 → 0.95 | 48 → 41 |
| [P02-03](P02-03.md) | 11/11 | 11/11 | giống | 0.95 → 0.95 | 45 → 45 |
| [P02-04](P02-04.md) | 11/11 | 11/11 | giống | 0.95 → 0.90 | 50 → 51 |
| [P02-05](P02-05.md) | 11/11 | 11/11 | giống | **0.90 → 0.35** | 40 → 36 |

## Nhận xét

1. **Few-shot sửa được chỗ mơ hồ của R10.** Với tin vô nghĩa (TK-005), P01 cho `confidence` 0.9, tức là model "chắc đây là tin rác". P02 cho 0.35, khớp với ví dụ VD-03 (0.3) và đúng với ý đồ của quy tắc. Đây là thay đổi rõ nhất, và nó đến từ ví dụ chứ quy tắc không hề sửa.
2. **Các quyết định chính không đổi.** Ở cả 5 ticket, category, priority, sentiment, order_id và needs_human đều giống P01. Prompt P01 vốn đã rõ ràng với các nhánh này, nên few-shot không làm sai đi mà cũng không cần sửa thêm.
3. **reply_draft ngắn và đều giọng hơn.** Độ dài trung bình giảm từ 46,2 xuống 42,2 từ. Model dùng lại cách xưng hô "bên em" của các ví dụ thay cho "chúng tôi" hay "Shop", và câu trả lời ngắn lại, tiến gần độ dài của các ví dụ (29–34 từ).
4. **Không có dấu hiệu chép ví dụ.** Không output nào lặp lại nội dung riêng của VD-01 → VD-03, như size L, ví 500k hay "đổi mật khẩu".

## Hạn chế

- Mỗi prompt chỉ chạy 1 lần, nên chênh lệch nhỏ (ví dụ confidence 0.97 so với 0.95) có thể chỉ là dao động ngẫu nhiên. Muốn kết luận chắc hơn, cần chạy mỗi prompt nhiều lần.
- Bộ test chưa có ticket nào thuộc `doi_tra`, `tai_khoan` hay `trung_binh`. Vì vậy chưa đo được ví dụ VD-01 và VD-02 có giúp gì ở các nhánh này hay không.
