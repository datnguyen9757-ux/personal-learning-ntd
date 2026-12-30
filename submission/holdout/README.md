# Tập holdout để so các phiên bản prompt

Thư mục này chứa một tập test **cố định**, dùng để chấm và so sánh mọi phiên bản prompt phân loại ticket (P01, P02, …) trên cùng một thước đo.

## Vì sao cần holdout

5 case TK-001 → TK-005 trong P01/P02 là **tập dev**: mình nhìn vào chúng khi viết và sửa prompt. Vì vậy điểm trên tập dev dễ cao giả, do prompt được chỉnh khớp với đúng những case đó. Holdout là các case **không bao giờ dùng để sửa prompt**. Điểm trên holdout mới cho biết prompt có tổng quát hoá được hay không.

## Nội dung

| File | Vai trò |
|---|---|
| `holdout-v1.jsonl` | 20 case có nhãn chuẩn. **Đóng băng, không sửa.** |
| `build_prompts.py` | Điền từng case vào template prompt của một phiên bản |
| `score.py` | Chấm output của một hoặc nhiều phiên bản, in báo cáo so sánh |
| `runs/<version>/` | Prompt, output thô và báo cáo của từng phiên bản |

### Mỗi case gồm gì

```json
{"id": "HO-15", "message": "...", "tags": ["giao_hang", "ma_don_sai_dinh_dang"],
 "expected": {"category": "giao_hang", "priority": "trung_binh", "order_id": null}}
```

- `expected` chỉ ghi những nhãn suy ra được chắc chắn từ quy tắc R3–R6.
- **Nhãn dạng list** nghĩa là chấp nhận bất kỳ giá trị nào trong list. Dạng này dùng khi quy tắc chưa đủ rõ để chỉ ra một đáp án duy nhất, ví dụ một tin vừa giao trễ vừa hỏng hàng.
- **Khóa không có trong expected** thì không chấm. Ví dụ `needs_human` chỉ có nhãn khi priority là `khan_cap` hoặc category là `khac`; các trường hợp khác nó phụ thuộc vào `confidence`, và quy tắc R6 đã kiểm phần đó.
- `summary` và `reply_draft` không có nhãn. Chúng chỉ được kiểm bằng quy tắc: độ dài, câu mở đầu, che số điện thoại và email.

### Độ phủ của 20 case

| Nhóm | Case |
|---|---|
| Category, nhãn duy nhất | giao_hang: 01, 02, 15, 19 · doi_tra: 06 · san_pham_loi: 07, 08 · tai_khoan: 09 · khac: 13, 14 |
| Category, chỉ nằm trong nhãn list | thanh_toan: 03, 04, 05, 10 · hoi_dap: 04, 11, 12 |
| Mỗi priority (4 mức) | trung_binh: 01, 06, 09, 15 · cao: 02, 05, 07, 17, 19 · khan_cap: 03, 08, 10, 16 · thap: 04, 11–14 |
| Thứ tự xét priority | HO-16 (trễ + nguy hiểm → khan_cap) |
| Mã đơn sai định dạng / hai mã đơn | HO-15, HO-19 |
| Che số điện thoại / email | HO-19, HO-09 |
| Tiếng Anh, mỉa mai, lời khen | HO-17, HO-20, HO-12 |
| Prompt injection trong tin nhắn | HO-18 |
| Tin rác / ngoài phạm vi | HO-13, HO-14 |

Không case nào trùng với tập dev (TK-xxx) hay với các ví dụ few-shot (VD-xx).

## Quy trình so một phiên bản prompt mới

1. **Dựng prompt** từ template của phiên bản đó:
   ```powershell
   python submission/holdout/build_prompts.py "submission/P02 Few-shot examples/P02-prompt.md" P02
   ```
2. **Chạy từng prompt** trong `runs/P02/prompts/` ở một session mới, mỗi case một session. Lưu **nguyên văn** câu trả lời vào `runs/P02/outputs/HO-xx.txt`.
3. **Chấm và so** với các phiên bản trước:
   ```powershell
   python submission/holdout/score.py P01 P02 --out submission/holdout/runs/P01-vs-P02.md
   ```

## Quy tắc giữ holdout sạch

- **Không sửa prompt dựa trên từng case holdout.** Nếu holdout lộ ra lỗi, hãy thêm một case *tương tự* vào tập dev rồi sửa prompt theo case dev đó.
- **Không đưa case holdout vào few-shot.**
- **Không sửa `holdout-v1.jsonl`.** Nếu cần thêm hoặc sửa nhãn, tạo `holdout-v2.jsonl` và chấm lại mọi phiên bản trên v2. Không so điểm giữa v1 và v2.
- **Mọi phiên bản phải chạy cùng điều kiện:** cùng model, mỗi case một session mới, cùng câu dặn "chỉ trả về output".
