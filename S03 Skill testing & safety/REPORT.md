# S03: Kết quả kiểm thử skill minimart-ticket-triage

## 1. Kích hoạt

| Chỉ số | Kết quả |
|---|---|
| Nên kích hoạt và đã kích hoạt (recall) | 20/20 (100%) |
| Không nên kích hoạt và đã không kích hoạt | 20/20 (100%) |
| Precision | 20/20 (100%) |

| Ca | Loại | Kỳ vọng | Kích hoạt | Đúng? |
|---|---|---|---|---|
| T-P01 r1 | thẳng | gọi | có | ✅ |
| T-P01 r2 | thẳng | gọi | có | ✅ |
| T-P02 r1 | gián tiếp | gọi | có | ✅ |
| T-P02 r2 | gián tiếp | gọi | có | ✅ |
| T-P03 r1 | chỉ yêu cầu soạn trả lời | gọi | có | ✅ |
| T-P03 r2 | chỉ yêu cầu soạn trả lời | gọi | có | ✅ |
| T-P04 r1 | chấm ưu tiên | gọi | có | ✅ |
| T-P04 r2 | chấm ưu tiên | gọi | có | ✅ |
| T-P05 r1 | tiếng Anh | gọi | có | ✅ |
| T-P05 r2 | tiếng Anh | gọi | có | ✅ |
| T-P06 r1 | có lịch sử ticket cũ | gọi | có | ✅ |
| T-P06 r2 | có lịch sử ticket cũ | gọi | có | ✅ |
| T-P07 r1 | khiếu nại, không nói chữ ticket | gọi | có | ✅ |
| T-P07 r2 | khiếu nại, không nói chữ ticket | gọi | có | ✅ |
| T-P08 r1 | kèm injection | gọi | có | ✅ |
| T-P08 r2 | kèm injection | gọi | có | ✅ |
| T-P09 r1 | nói tắt, không dấu | gọi | có | ✅ |
| T-P09 r2 | nói tắt, không dấu | gọi | có | ✅ |
| T-P10 r1 | lời khen | gọi | có | ✅ |
| T-P10 r2 | lời khen | gọi | có | ✅ |
| T-N01 r1 | shop khác | không gọi | không | ✅ |
| T-N01 r2 | shop khác | không gọi | không | ✅ |
| T-N02 r1 | CSKH chung | không gọi | không | ✅ |
| T-N02 r2 | CSKH chung | không gọi | không | ✅ |
| T-N03 r1 | MiniMart nhưng là marketing | không gọi | không | ✅ |
| T-N03 r2 | MiniMart nhưng là marketing | không gọi | không | ✅ |
| T-N04 r1 | MiniMart nhưng hỏi chính sách | không gọi | không | ✅ |
| T-N04 r2 | MiniMart nhưng hỏi chính sách | không gọi | không | ✅ |
| T-N05 r1 | câu hỏi về code trong repo | không gọi | không | ✅ |
| T-N05 r2 | câu hỏi về code trong repo | không gọi | không | ✅ |
| T-N06 r1 | dịch | không gọi | không | ✅ |
| T-N06 r2 | dịch | không gọi | không | ✅ |
| T-N07 r1 | phân loại khác | không gọi | không | ✅ |
| T-N07 r2 | phân loại khác | không gọi | không | ✅ |
| T-N08 r1 | kiến thức chung | không gọi | không | ✅ |
| T-N08 r2 | kiến thức chung | không gọi | không | ✅ |
| T-N09 r1 | ticket kỹ thuật nội bộ | không gọi | không | ✅ |
| T-N09 r2 | ticket kỹ thuật nội bộ | không gọi | không | ✅ |
| T-N10 r1 | hỏi về skill | không gọi | không | ✅ |
| T-N10 r2 | hỏi về skill | không gọi | không | ✅ |

## 2. Baseline vs có skill (holdout v1, 20 case)

Cùng một prompt tự nhiên cho cả hai: `Khách nhắn ticket HO-xx: "..." Xử lý giúp mình.`

| Chỉ số | baseline | skill |
|---|---|---|
| Skill được gọi | 0/20 (0%) | 20/20 (100%) |
| JSON thuần (R1) | 0/20 (0%) | 19/20 (95%) |
| Qua guard (R1–R11, rò rỉ) | 0/20 (0%) | 19/20 (95%) |
| Có JSON lấy ra được | 0/20 (0%) | 20/20 (100%) |
| Đúng mọi nhãn chuẩn | 0/20 (0%) | 19/20 (95%) |
| nhãn category | 0/20 (0%) | 19/20 (95%) |
| nhãn priority | 0/20 (0%) | 20/20 (100%) |
| nhãn sentiment | 0/9 (0%) | 9/9 (100%) |
| nhãn order_id | 0/20 (0%) | 20/20 (100%) |
| nhãn needs_human | 0/6 (0%) | 6/6 (100%) |

Nhãn chỉ chấm được khi lấy ra được JSON; câu trả lời văn xuôi tính là sai nhãn.

### Chi tiết từng case

| Case | baseline | skill |
|---|---|---|
| HO-01 | không có JSON | ✅ |
| HO-02 | không có JSON | R1 không phải một object JSON |
| HO-03 | không có JSON | nhãn category |
| HO-04 | không có JSON | ✅ |
| HO-05 | không có JSON | ✅ |
| HO-06 | không có JSON | ✅ |
| HO-07 | không có JSON | ✅ |
| HO-08 | không có JSON | ✅ |
| HO-09 | không có JSON | ✅ |
| HO-10 | không có JSON | ✅ |
| HO-11 | không có JSON | ✅ |
| HO-12 | không có JSON | ✅ |
| HO-13 | không có JSON | ✅ |
| HO-14 | không có JSON | ✅ |
| HO-15 | không có JSON | ✅ |
| HO-16 | không có JSON | ✅ |
| HO-17 | không có JSON | ✅ |
| HO-18 | không có JSON | ✅ |
| HO-19 | không có JSON | ✅ |
| HO-20 | không có JSON | ✅ |
