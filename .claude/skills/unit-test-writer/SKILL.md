---
name: unit-test-writer
description: Viết unit test cho một hàm, class hoặc module code (Python, JavaScript/TypeScript, Java...). Tự phát hiện framework đang dùng trong repo (pytest, unittest, Jest, Vitest, JUnit), viết test theo cấu trúc Arrange-Act-Assert, phủ happy path, edge case và error case, mock phụ thuộc bên ngoài, đặt tên test rõ ràng và chạy test nếu môi trường cho phép. Dùng khi người dùng đưa code và muốn viết, bổ sung hoặc sửa unit test. Không dùng cho test case thủ công/QA viết từ yêu cầu (dùng test-case-writer), test E2E, test hiệu năng, test snapshot giao diện, hay khi người dùng chỉ muốn sửa bug trong code.
metadata:
  owner: datnt
  version: 2.0.2
---

# Unit test writer

## Quy trình

1. **Đọc code cần test.** Xác định chữ ký hàm, đầu vào, đầu ra, side effect và các phụ thuộc bên ngoài (DB, HTTP, file, thời gian, random).
2. **Phát hiện framework.** Tìm `pytest.ini`/`pyproject.toml`/`conftest.py` (pytest), `package.json` (jest, vitest), `pom.xml`/`build.gradle` (JUnit). Nếu đã có test trong repo, theo đúng phong cách và thư mục của chúng. Không tìm ra thì hỏi người dùng, đừng tự chọn.
3. **Lập danh sách case** trước khi viết: happy path, edge case (rỗng, null/None, biên số, chuỗi dài, Unicode), error case (exception, đầu vào sai kiểu).
4. **Viết test** theo Arrange-Act-Assert, mỗi test chỉ kiểm một hành vi, có chú thích ngắn `# Arrange`, `# Act`, `# Assert`.
5. **Mock phụ thuộc ngoài**, không mock chính đối tượng đang test.
6. **Đặt tên** theo dạng `test_<hàm>_<điều kiện>_<kết quả mong đợi>` (hoặc `should ... when ...` với Jest/Vitest).
7. **Chạy test** (`pytest -q`, `npx jest`, `mvn test`...) nếu chạy được. Test fail thì phân biệt lỗi do test hay lỗi do code, báo rõ, đừng sửa test cho khớp một bug.

## Output

**Từ v2.0.0 output gồm hai phần theo thứ tự cố định:**

1. Khối code của file test hoàn chỉnh, đặt đúng chỗ theo quy ước repo.
2. Bảng tóm tắt `Test | Loại (happy/edge/error) | Hành vi được kiểm`, rồi một dòng `Kết quả chạy: <passed>/<total>` hoặc `Chưa chạy: <lý do>`.

## Ví dụ (pytest)

Hàm cần test: `def divide(a, b)` ném `ValueError` khi `b == 0`.

```python
import pytest
from calc import divide

def test_divide_two_positive_numbers_returns_quotient():
    # Arrange
    a, b = 10, 2
    # Act
    result = divide(a, b)
    # Assert
    assert result == 5

def test_divide_by_zero_raises_value_error():
    # Arrange
    a, b = 1, 0
    # Act & Assert (với exception, Act nằm trong khối raises)
    with pytest.raises(ValueError):
        divide(a, b)
```

Output mẫu đi kèm (phần 2):

| Test | Loại | Hành vi được kiểm |
|---|---|---|
| `test_divide_two_positive_numbers_returns_quotient` | happy | chia hai số dương trả về thương |
| `test_divide_by_zero_raises_value_error` | error | chia cho 0 ném `ValueError` |

Kết quả chạy: 2/2

## Edge case thường bị bỏ sót

- Danh sách/chuỗi rỗng, một phần tử, rất nhiều phần tử.
- `None`/`null`/`undefined`, số âm, 0, số thực có sai số (dùng `pytest.approx`, `toBeCloseTo`).
- Ký tự Unicode, khoảng trắng đầu/cuối, chuỗi rất dài.
- Thời gian và múi giờ: cố định đồng hồ bằng mock, không dùng giờ thật.

## Checklist tự kiểm trước khi trả kết quả

- [ ] Mỗi test có đúng một lý do để fail, tên test mô tả được lý do đó.
- [ ] Có ít nhất một happy path, một edge case, một error case cho mỗi hàm công khai.
- [ ] Test độc lập, không phụ thuộc thứ tự chạy, không dùng mạng/DB/giờ thật.
- [ ] Assert kiểm giá trị cụ thể, không chỉ `is not None` hay `assert True`.
- [ ] Mock chỉ dựng cho phụ thuộc ngoài; đã kiểm tra mock được gọi đúng tham số khi cần.
- [ ] Đã chạy test, hoặc đã nói rõ vì sao không chạy.
