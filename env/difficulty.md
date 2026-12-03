# Độ khó theo template (`python -m env.difficulty data/runs.jsonl`)

- 120 lượt, 30 task; câu hỏi lệch với env hiện tại: 0

| level | template | task | lượt | PASS | p | toàn PASS | toàn FAIL | có cả hai |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| easy | e_cat_sorted | 2 | 8 | 8 | 1.000 | 2 | 0 | 0 |
| easy | e_city | 1 | 4 | 4 | 1.000 | 1 | 0 | 0 |
| easy | e_count_cat | 1 | 4 | 1 | 0.250 | 0 | 0 | 1 |
| easy | e_price | 3 | 12 | 11 | 0.917 | 2 | 0 | 1 |
| easy | e_year | 3 | 12 | 12 | 1.000 | 3 | 0 | 0 |
| easy | **easy (tổng)** | 10 | 40 | 36 | 0.900 | 8 | 0 | 2 |
| medium | m_buyers_of | 1 | 4 | 1 | 0.250 | 0 | 0 | 1 |
| medium | m_cat_qty | 3 | 12 | 12 | 1.000 | 3 | 0 | 0 |
| medium | m_cat_revenue | 2 | 8 | 1 | 0.125 | 0 | 1 | 1 |
| medium | m_city_count | 3 | 12 | 6 | 0.500 | 1 | 1 | 1 |
| medium | m_orders_in_city | 1 | 4 | 4 | 1.000 | 1 | 0 | 0 |
| medium | **medium (tổng)** | 10 | 40 | 24 | 0.600 | 5 | 2 | 3 |
| hard | h_above_avg | 4 | 16 | 0 | 0.000 | 0 | 4 | 0 |
| hard | h_monthly | 2 | 8 | 0 | 0.000 | 0 | 2 | 0 |
| hard | h_topk | 2 | 8 | 4 | 0.500 | 0 | 0 | 2 |
| hard | h_unsold | 2 | 8 | 7 | 0.875 | 1 | 0 | 1 |
| hard | **hard (tổng)** | 10 | 40 | 11 | 0.275 | 1 | 6 | 3 |
