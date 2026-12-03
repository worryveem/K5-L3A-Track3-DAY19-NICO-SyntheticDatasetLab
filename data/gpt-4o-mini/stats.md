# Thống kê dataset (`gen/stats.py`)

- Nguồn dữ liệu: `data/runs.jsonl`
- Model: `gpt-4o-mini`

## Tổng quan

| Chỉ số | Giá trị | Tỉ lệ |
|---|---:|---:|
| Tổng số lượt chạy | 120 | 100.0% |
| Số task | 30 | — |
| Số lượt giữ (`kept`, PASS) | 115 | 95.8% |
| Số lượt loại (`rejected`, FAIL) | 5 | 4.2% |
| Pass rate chung (`p`) | 0.958 | 95.8% |

## Phân bố theo task

| Nhóm task | Số task | Tỉ lệ |
|---|---:|---:|
| Task có ≥ 1 PASS | 30 | 100.0% |
| Task có cả PASS lẫn FAIL | 4 | 13.3% |
| Task toàn PASS | 26 | 86.7% |
| Task toàn FAIL | 0 | 0.0% |

## Pass rate theo level

| Level | Số task | Số lượt | PASS | FAIL | Pass rate (`p`) |
|---|---:|---:|---:|---:|---:|
| easy | 10 | 40 | 40 | 0 | 1.000 (100.0%) |
| medium | 10 | 40 | 40 | 0 | 1.000 (100.0%) |
| hard | 10 | 40 | 35 | 5 | 0.875 (87.5%) |

## Đếm theo `reason`

| Reason | Số lượt | Tỉ lệ |
|---|---:|---:|
| `ok` | 115 | 95.8% |
| `wrong_rows: cần 5 dòng, nhận 9 (hoặc giá trị khác)` | 2 | 1.7% |
| `wrong_rows: cần 4 dòng, nhận 6 (hoặc giá trị khác)` | 2 | 1.7% |
| `wrong_rows: cần 4 dòng, nhận 9 (hoặc giá trị khác)` | 1 | 0.8% |
