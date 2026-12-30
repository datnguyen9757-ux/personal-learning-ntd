# Token truoc va sau khi don ngu canh (A05)

Token = UOC TINH (~4 ky tu/token), cung mot phep do cho ca hai ben. Cung nhiem vu, cung dap an cuoi.

- Nhiem vu: Tim gia tri cua muc 12, 37 va 58 trong tai lieu
- Stop reason: baseline=`end_turn`, quan ly=`end_turn`. LUU Y: neu baseline doc nguyen tai lieu 6 lan thi cham tran 30000 token va dung giua chung (max_tokens); o day chi doc 3 lan de so sanh cong bang.
- Dap an baseline: `muc 12 = 84, muc 37 = 259, muc 58 = 406` | dap an quan ly: `muc 12 = 84, muc 37 = 259, muc 58 = 406` | giong nhau: **True**

| Luot | Ngu canh KHONG quan ly (token uoc tinh) | Ngu canh CO quan ly (token uoc tinh) |
|---|---|---|
| 1 | 19 | 19 |
| 2 | 6211 | 173 |
| 3 | 12403 | 258 |
| 4 | 18595 | 160 |
| 5 | - | 186 |
| 6 | - | 221 |
| 7 | - | 247 |

- Tong token ngu canh gui qua cac luot: **37228 -> 1264** (giam 97%)
- Dinh ngu canh: **18595 -> 258**
- Ket qua tool cu da bo: 4

## decisions.md luc ket thuc

```
- D1: muc 12 = 84
- D2: muc 37 = 259
```