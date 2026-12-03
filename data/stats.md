# Thống kê dataset (`gen/stats.py`)

- Nguồn dữ liệu: `data/runs.jsonl`
- Model: `qwen2.5:1.5b`

## Tổng quan

| Chỉ số | Giá trị | Tỉ lệ |
|---|---:|---:|
| Tổng số lượt chạy | 120 | 100.0% |
| Số task | 30 | — |
| Số lượt giữ (`kept`, PASS) | 71 | 59.2% |
| Số lượt loại (`rejected`, FAIL) | 49 | 40.8% |
| Pass rate chung (`p`) | 0.592 | 59.2% |

## Phân bố theo task

| Nhóm task | Số task | Tỉ lệ |
|---|---:|---:|
| Task có ≥ 1 PASS | 22 | 73.3% |
| Task có cả PASS lẫn FAIL | 8 | 26.7% |
| Task toàn PASS | 14 | 46.7% |
| Task toàn FAIL | 8 | 26.7% |

## Pass rate theo level

| Level | Số task | Số lượt | PASS | FAIL | Pass rate (`p`) |
|---|---:|---:|---:|---:|---:|
| easy | 10 | 40 | 36 | 4 | 0.900 (90.0%) |
| medium | 10 | 40 | 24 | 16 | 0.600 (60.0%) |
| hard | 10 | 40 | 11 | 29 | 0.275 (27.5%) |

## Đếm theo `reason`

| Reason | Số lượt | Tỉ lệ |
|---|---:|---:|
| `ok` | 71 | 59.2% |
| `sql_error: near "FROM": syntax error` | 4 | 3.3% |
| `wrong_rows: cần 3 dòng, nhận 3 (hoặc giá trị khác)` | 3 | 2.5% |
| `wrong_rows: cần 5 dòng, nhận 9 (hoặc giá trị khác)` | 3 | 2.5% |
| `sql_error: no such column: khach_hang.ten` | 3 | 2.5% |
| `sql_error: near "tiêu": syntax error` | 3 | 2.5% |
| `sql_error: no such column: gia` | 2 | 1.7% |
| `sql_error: no such column: san_pham.gia` | 2 | 1.7% |
| `wrong_rows: cần 1 dòng, nhận 1 (hoặc giá trị khác)` | 2 | 1.7% |
| `sql_error: ambiguous column name: id` | 2 | 1.7% |
| `wrong_rows: cần 4 dòng, nhận 4 (hoặc giá trị khác)` | 2 | 1.7% |
| `sql_error: no such column: don_hang.gia` | 2 | 1.7% |
| `wrong_rows: cần 6 dòng, nhận 4 (hoặc giá trị khác)` | 2 | 1.7% |
| `sql_error: no such function: FORMAT_DATE` | 2 | 1.7% |
| `wrong_rows_hidden: đúng trên DB nhìn thấy nhưng sai trên DB ẩn hidden#1 (nghi hardcode hoặc điều kiện ăn may) [wrong_rows]` | 2 | 1.7% |
| `wrong_rows: cần 6 dòng, nhận 5 (hoặc giá trị khác)` | 2 | 1.7% |
| `sql_error: no such column: d.cate` | 1 | 0.8% |
| `sql_error: no such column: d.muc.danh_muc` | 1 | 0.8% |
| `sql_error: no such function: DATE_FORMAT` | 1 | 0.8% |
| `sql_error: no such column: ten` | 1 | 0.8% |
| `wrong_rows: cần 6 dòng, nhận 0 (hoặc giá trị khác)` | 1 | 0.8% |
| `sql_error: no such column: san_pham.dan_muc` | 1 | 0.8% |
| `sql_error: no such column: san_pham.khach_hang_id` | 1 | 0.8% |
| `wrong_rows: cần 4 dòng, nhận 6 (hoặc giá trị khác)` | 1 | 0.8% |
| `sql_error: no such column: khach_hang_id` | 1 | 0.8% |
| `wrong_rows: cần 4 dòng, nhận 8 (hoặc giá trị khác)` | 1 | 0.8% |
| `wrong_rows: cần 4 dòng, nhận 9 (hoặc giá trị khác)` | 1 | 0.8% |
| `sql_error: near "AS": syntax error` | 1 | 0.8% |
| `wrong_columns: cần 2 cột, nhận 3` | 1 | 0.8% |
