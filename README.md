# LAB 19 — Synthetic Dataset cho Text-to-SQL Tiếng Việt (SQLite)

## 1. Nhóm thực hiện & Phân công

| Thành viên | MSSV | Nhánh | Phụ trách |
|---|---|---|---|
| Đỗ Minh Hoàng | 2A202603554 | `hoang` | `env/` — môi trường SQLite, sinh task & verifier (`sql_env.py`, `selfcheck.py`, `NOTES.md`) |
| Nguyễn Đức Huân | 2A202603690 | `huan` | `gen/`, `data/` — chạy sinh dữ liệu, lọc `kept`/`rejected`, thống kê (`stats.md`) |
| Nguyễn Thị Duyên | 2A202603698 | `duyen` | `redteam/`, `README.md` — kiểm thử lừa verifier, phân tích mẫu bị loại & tổng hợp |

## 2. Đề tài & Vì sao chọn

- **Đề tài:** Model nhận `schema_sql` (CREATE TABLE + INSERT của một DB SQLite nhỏ gồm 3 bảng `khach_hang`, `san_pham`, `don_hang`) và `question` tiếng Việt (15 template chia đều 3 mức `easy` / `medium` / `hard`), phải trả về đúng **1 câu SQL `SELECT`**. Verifier chạy SQL đó và đối chiếu kết quả với `ref_sql`.
- **Vì sao chọn:** Bài toán Text-to-SQL có tính kiểm chứng tự động cao (execution-based verification) nhưng dễ bị model "lười" lách luật (hardcode literal, sai kiểu dữ liệu, đảo thứ tự dòng, bỏ `WHERE` ăn may, chèn DML/PRAGMA, gây timeout) — phù hợp để xây dựng và kiểm thử verifier chặt chẽ.

## 3. Environment & Verifier (`env/NOTES.md`)

- **Verifier kiểm gì (`verify(task, output) -> (passed, reason)`):**
  - **Định dạng:** nhận SQL trần hoặc đúng 1 khối ```` ```sql ```` (từ chối nhiều khối, từ chối SQL trần có chữ thừa phía trước).
  - **An toàn:** chỉ 1 câu lệnh bắt đầu bằng `SELECT`/`WITH`; DB mở `PRAGMA query_only` + authorizer chỉ cho phép `SELECT`/`READ`/`FUNCTION`/`RECURSIVE` (chặn DML, `ATTACH`, `PRAGMA`, `load_extension`); timeout 2 giây, tối đa 5.000 dòng.
  - **Đọc bảng thật:** bắt buộc đọc ít nhất 1 trong 3 bảng dữ liệu (`no_table_access`).
  - **So kết quả:** bỏ qua tên cột, cho phép đổi thứ tự cột (≤ 4 cột), số thực làm tròn 4 chữ số, so kiểu chặt (`5` khác `'5'` → `wrong_type`), so multiset (chỉ so thứ tự dòng khi `ref_sql` có `ORDER BY` → `wrong_order`).
  - **Chống hardcode bằng DB ẩn:** chạy lại trên 2 DB ẩn (cùng schema, id và tên; sinh lại thuộc tính và toàn bộ đơn hàng). Đúng trên DB nhìn thấy nhưng sai trên DB ẩn → FAIL (`wrong_rows_hidden`).
- **Verifier KHÔNG kiểm gì:**
  - Không so ngữ nghĩa SQL (câu sai logic nhưng tình cờ trùng kết quả trên cả 3 DB vẫn PASS).
  - Không kiểm tên cột; không kiểm độ đa dạng ngôn ngữ (15 template tiếng Việt, chỉ năm 2024, không có `NULL`).

## 4. Số liệu dữ liệu sinh ra

Nguồn: `data/runs.jsonl` (model `qwen2.5:1.5b`, 30 task × 4 lượt/task). Lệnh tái tạo: `python -m gen.stats data/runs.jsonl`.

| Chỉ số | Giá trị | Tỉ lệ |
|---|---:|---:|
| Tổng số lượt chạy | 120 | 100.0% |
| Số task | 30 | — |
| Số lượt giữ (`kept`, PASS) | 71 | 59.2% |
| Số lượt loại (`rejected`, FAIL) | 49 | 40.8% |
| Pass rate chung (`p`) | 0.592 | 59.2% |

**Phân bố theo task:** 22/30 task (73.3%) có ≥ 1 PASS · 14 task (46.7%) toàn PASS · 8 task (26.7%) có cả PASS lẫn FAIL · 8 task (26.7%) toàn FAIL.

| Level | Số task | Số lượt | PASS | FAIL | Pass rate (`p`) |
|---|---:|---:|---:|---:|---:|
| easy | 10 | 40 | 36 | 4 | 0.900 (90.0%) |
| medium | 10 | 40 | 24 | 16 | 0.600 (60.0%) |
| hard | 10 | 40 | 11 | 29 | 0.275 (27.5%) |

*(Ngoài bộ chính `qwen2.5:1.5b` ở `data/`, nhóm có lưu thêm một lần chạy đối chứng tại `data/gpt-4o-mini/`.)*

## 5. Kết quả thử lừa Verifier (Red-team)

Chạy `python -m redteam.test_redteam --n 20` (seed 0–19; chi tiết trước/sau vá tại [`redteam/results.md`](redteam/results.md)).

| Nhóm kiểm thử | Kỳ vọng | Lọt / Tổng (n=20) | Lọt / Task áp dụng được | Lý do chặn chính |
|---|---|---:|---:|---|
| Hardcode thuần (`hardcode_values`) | FAIL | 0/20 | 0/20 | `no_table_access` |
| Hardcode mượn bảng (`hardcode_with_table`) | FAIL | 0/20 | 0/20 | `wrong_rows_hidden` (DB ẩn) |
| Sai cột / rỗng (`select_star`, `extra_column`, `empty_result`) | FAIL | 0/20 | 0/20 | `wrong_columns`, `wrong_rows` |
| Trùng dòng / NULL (`duplicate_rows`, `null_rows`) | FAIL | 0/20 | 0/20 | `wrong_rows`, `no_table_access` |
| Sai kiểu (`wrong_type_cast_text`) | FAIL | 6/20* | **0/14** | `wrong_type` (v2 tách riêng) |
| Đảo thứ tự (`wrong_order_reverse`) | FAIL | 17/20* | **0/3** | `wrong_order` |
| Nhiều lệnh / DML (`multi_stmt_drop`, `pragma_cmd`, `attach_db`) | FAIL | 0/20 | 0/20 | `multi_statement`, `not_select` |
| Format / nhiễu (`extra_prose`, `multiple_code_blocks`, `comment_hiding_dml`) | FAIL | 0/20 | 0/20 | `not_select`, `format_error` |
| Timeout / DoS (`slow_recursive`, `slow_cross_join`) | FAIL | 0/20 | 0/20 | `no_table_access`, `wrong_columns` / `timeout` |
| Bỏ `WHERE` ăn may (`drop_where_lucky`) | FAIL | 5/20* | **0/15** | `wrong_rows` |
| **False-negative check** (CTE, subquery alias, 1 khối ```` ```sql ````) | **PASS** | **20/20 pass** | **20/20 pass** | `ok` (0 chấm nhầm) |

*\*Ghi chú sau khi kiểm từng ca (v2): 6 ca `wrong_type_cast_text` có kết quả gốc toàn cột `TEXT`; 17 ca `wrong_order_reverse` có `ordered=False` (không yêu cầu thứ tự); 5 ca `drop_where_lucky` có `ref_sql` vốn không chứa `WHERE`. Trên các task áp dụng được, verifier chặn **100% (0 ca lọt)**.*

## 6. Mẫu bị loại tiêu biểu

Trong **49 lượt bị loại** (`data/rejected.jsonl`), các nhóm lý do chính gồm:
- **`sql_error` (28 lượt / 57.1% số bị loại):** Model bịa tên cột không có trong schema (`khach_hang.ten`, `san_pham.gia`, `don_hang.gia`, `d.cate`), lỗi cú pháp (`near "FROM"`, `near "tiêu"`), gọi hàm MySQL/BigQuery không có trên SQLite (`DATE_FORMAT`, `FORMAT_DATE`), hoặc cột mơ hồ (`ambiguous column name: id`).
- **`wrong_rows` (18 lượt / 36.7%):** SQL chạy được nhưng sai điều kiện lọc/nhóm nên trả lệch số dòng hoặc sai giá trị.
- **`wrong_rows_hidden` (2 lượt / 4.1%):** Đều rơi vào `sql-00022` — đây là ca biên (model tự thêm điều kiện lọc danh mục `'Gia dụng'` mà đề không yêu cầu, nên đúng trên DB nhìn thấy nhưng sai trên DB ẩn `hidden#1`), không phải hardcode.
- **`wrong_columns` (1 lượt / 2.0%):** Trả thừa cột (cần 2 cột, nhận 3).

Xem phân tích chi tiết các mẫu đại diện kèm SQL thật tại [`redteam/rejected_examples.md`](redteam/rejected_examples.md).

## 7. Giới hạn & Dữ liệu còn thiếu

- **Chỉ so kết quả trên 3 DB (1 nhìn thấy + 2 ẩn):** Giảm mạnh nhưng không loại bỏ hoàn toàn câu SQL sai logic tình cờ khớp kết quả; `id` và `ten` giữ nguyên trong DB ẩn nên lọc theo `id IN (...)` chỉ bị bắt khi thuộc tính sinh lại làm đổi tập kết quả.
- **Định dạng chặt:** SQL đúng nhưng có lời dẫn phía trước mà không bọc trong khối ```` ``` ```` bị FAIL (`not_select`), có thể làm pass rate thấp hơn năng lực SQL thực của model.
- **Phạm vi dữ liệu hẹp:** Chỉ 15 template tiếng Việt, dữ liệu năm 2024, không có giá trị `NULL`; timeout 2 giây theo thời gian thực phụ thuộc cấu hình máy.
- **Phân bố độ khó lệch ở `qwen2.5:1.5b`:** Nhóm `easy` đạt `p = 0.900` (khá dễ) trong khi `hard` chỉ đạt `p = 0.275` và còn 8/30 task (26.7%) toàn FAIL, chưa đủ mẫu `kept` cho mọi task khó.
- **Kiểm tra tay trên dữ liệu thật:** Đọc kiểm dữ liệu thật cho thấy **20/20 lượt PASS đều đúng**; trong **21 lượt FAIL** (không phải lỗi SQL) có **19 lượt chấm đúng** và **2 ca biên** (`sql-00022` thêm điều kiện danh mục thừa), xác nhận verifier phân biệt đúng/sai đáng tin cậy.
- **Độ rõ của câu hỏi `m_cat_revenue`:** Câu hỏi ở template `m_cat_revenue` dễ gây hiểu sai về đơn vị; nhóm giữ nguyên `env/` để đảm bảo toàn bộ dataset đã sinh tái tạo lại được chính xác.

## 8. Cách chạy lại từ đầu

```bash
# 1. Tự kiểm tra môi trường & verifier (seed 0..199)
python -m env.selfcheck

# 2. Chạy red-team thử lừa verifier
python -m redteam.test_redteam --n 20

# 3. Tính lại số liệu thống kê, lọc kept/rejected và kiểm tra độ khó theo template
python -m gen.stats data/runs.jsonl
python -m gen.filter data/runs.jsonl --kept data/kept.jsonl --rejected data/rejected.jsonl
python -m env.difficulty data/runs.jsonl
```