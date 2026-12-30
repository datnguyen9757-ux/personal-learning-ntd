# Truoc / sau khi sua (O03)

Su co: INC-5 - By-country loi 500, nguoi dung phan nan, va quoc gia chua xac dinh cao
Worker xong: data, issue, log

Ban tong hop viet boi writer mo phong; ROUND 1 co CHU Y 3 loi de chung minh evaluator. Tran vong sua = 2.

## Vong 1 (TRUOC khi sua)

Findings:
- 30 loi 5xx tren /api/stats/by-country tu 14:02:15; trung thoi diem 'sqlite OperationalError: database is locked' (14:02:08) (so loi: 45)   *(nguon: ('log', 'cause'); evidence: 2)*
- Issue cung chu de: I-101, I-102, I-105   *(nguon: ('issue', 'groups'); evidence: 3)*
- 9/60 dong thieu quoc gia; 4 dong trung   *(nguon: ('data', 'summary'); evidence: 2)*
- Nguyen nhan goc: o dia day 95%   *(nguon: None; evidence: 0)*
- Dich vu thanh toan cung bi anh huong   *(nguon: ('billing', 'summary'); evidence: 1)*

Evaluator:
- `E2_not_in_output` ket luan #0: cau '30 loi 5xx tren /api/stats/by-country tu 14:02:15; trung thoi diem 'sqlite OperationalError: database is locked' (14:02:08) (so loi: 45)' != output worker '30 loi 5xx tren /api/stats/by-country tu 14:02:15; trung thoi diem 'sqlite OperationalError: database is locked' (14:02:08) (so loi: 30)'
- `E1_no_source` ket luan #3: khong chi ra worker/truong lam nguon
- `E3_no_evidence` ket luan #3: evidence rong
- `E1_no_source` ket luan #4: worker 'billing' khong co output hop le
- `E3_bad_evidence` ket luan #4: access.jsonl:id=99999 khong ton tai

## Vong 2 (SAU khi sua)

Findings:
- 30 loi 5xx tren /api/stats/by-country tu 14:02:15; trung thoi diem 'sqlite OperationalError: database is locked' (14:02:08) (so loi: 30)   *(nguon: ('log', 'cause'); evidence: 2)*
- Issue cung chu de: I-101, I-102, I-105   *(nguon: ('issue', 'groups'); evidence: 3)*
- 9/60 dong thieu quoc gia; 4 dong trung   *(nguon: ('data', 'summary'); evidence: 2)*

Evaluator: **dat**

## Ket qua: status=**verified**, so vong=2, so lan sua=1

