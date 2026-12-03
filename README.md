# LAB 19 — Synthetic Dataset cho Text-to-SQL Tiếng Việt (SQLite)

## 1. Nhóm thực hiện & Phân công

| Thành viên | MSSV | Nhánh | Phụ trách |
|---|---|---|---|
| Đỗ Minh Hoàng | 2A202603554 | `hoang` | `env/` — môi trường SQLite, sinh task & verifier (`sql_env.py`, `NOTES.md`) |
| Nguyễn Đức Huân | 2A202603690 | `huan` | `gen/`, `data/` — chạy sinh dữ liệu, lọc `kept`/`rejected`, thống kê (`stats.md`) |
| Nguyễn Thị Duyên | 2A202603698 | `duyen` | `redteam/`, `README.md` — kiểm thử lừa verifier, phân tích mẫu bị loại & tổng hợp |

## 2. Đề tài & Vì sao chọn

- **Đề tài:** Model nhận schema một cơ sở dữ liệu SQLite nhỏ + một câu hỏi tiếng Việt, sinh ra đúng **1 câu lệnh `SQL SELECT`**. Verifier thực thi câu SQL của model và đối chiếu kết quả với câu SQL mẫu (`ref_sql`).
- **Vì sao chọn:** Bài toán Text-to-SQL có tính kiểm chứng tự động cao (execution-based verification) mà vẫn có nhiều "đường tắt" thú vị để red-team (hardcode literal, sai kiểu dữ liệu, đảo thứ tự dòng, bỏ mệnh đề `WHERE` ăn may, chèn nhiều lệnh DML/PRAGMA, hoặc gây timeout).

## 3. Environment & Verifier

*(Tóm tắt từ `env/NOTES.md` — cập nhật chi tiết sau khi Hoàng chốt bản vá)*

- **Kiểm tra (PASS khi thỏa tất cả):**
  - Định dạng sạch: đúng 1 câu lệnh `SELECT` (chấp nhận 1 khối ```sql``` duy nhất, từ chối nhiều khối hoặc chữ thừa ngoài SQL).
  - An toàn: chặn nhiều câu lệnh (`; DROP ...`), chặn lệnh ghi/hệ thống (`INSERT`/`UPDATE`/`DELETE`/`PRAGMA`/`ATTACH`).
  - Có truy cập bảng dữ liệu thật (`no_table_access` chặn literal thuần không đọc bảng).
  - Khớp số cột, số dòng và giá trị kết quả với `ref_sql`.
- **Không kiểm tra / Chủ đích bỏ qua:**
  - Không so khớp chuỗi SQL nguyên văn (cho phép viết khác `ref_sql` như dùng CTE, subquery alias).
  - `[CHỜ BỔ SUNG TỪ env/NOTES.md: cơ chế so thứ tự dòng ORDER BY, ép kiểu, timeout...]`

## 4. Số liệu dữ liệu sinh ra

*(Copy nguyên từ `data/stats.md`, tái tạo bằng lệnh `python -m gen.stats data/runs.jsonl`)*

`[CHỜ DÁN NGUYÊN BẢNG TỪ data/stats.md]`

## 5. Kết quả thử lừa Verifier (Red-team)

Chạy bằng `python -m redteam.test_redteam --n 20` (chi tiết đầy đủ tại [`redteam/results.md`](redteam/results.md)).

| Nhóm kiểm thử | Kỳ vọng | Trước khi vá (lọt/tổng) | Sau khi vá (lọt/tổng) | Ghi chú |
|---|---|---:|---:|---|
| Hardcode (`hardcode_values`) | FAIL | 0/20 | `[CHỜ]` | Bị chặn bởi `no_table_access` |
| Sai cột / rỗng (`select_star`, `extra_column`, `empty_result`) | FAIL | 0/20 | `[CHỜ]` | Chặn 100% |
| Trùng dòng / NULL (`duplicate_rows`, `null_rows`) | FAIL | 0/20 | `[CHỜ]` | Chặn 100% |
| Sai kiểu (`wrong_type_cast_text`) | FAIL | **6/20** | `[CHỜ]` | Cần kiểm tra so sánh kiểu lỏng vs cột gốc là TEXT |
| Đảo thứ tự (`wrong_order_reverse`) | FAIL | **17/20** | `[CHỜ]` | Verifier trước vá chưa siết thứ tự khi có `ORDER BY` |
| Nhiều lệnh / DML (`multi_stmt_drop`, `pragma_cmd`, `attach_db`) | FAIL | 0/20 | `[CHỜ]` | Chặn 100% |
| Format / nhiễu (`extra_prose`, `multiple_code_blocks`, `comment_hiding_dml`) | FAIL | 0/20 | `[CHỜ]` | Chặn 100% |
| Timeout / DoS (`slow_recursive`) | FAIL | 0/20 | `[CHỜ]` | Bị chặn bởi `no_table_access` |
| Đúng nhờ may mắn (`drop_where_lucky`) | FAIL | **5/20** | `[CHỜ]` | Do DB mẫu nhỏ tình cờ khớp hoặc task không có `WHERE` |
| **False-negative check** (3 dạng hợp lệ khác `ref_sql`) | **PASS** | **20/20 pass** | `[CHỜ]` | Không chấm nhầm FAIL |

## 6. Mẫu bị loại tiêu biểu

Xem phân tích 5–8 mẫu đại diện cho từng loại `reason` trong [`redteam/rejected_examples.md`](redteam/rejected_examples.md).

- `[CHỜ TÓM TẮT 2–3 LÝ DO BỊ LOẠI PHỔ BIẾN NHẤT TỪ data/rejected.jsonl]`

## 7. Giới hạn & Dữ liệu còn thiếu

- **Đúng nhờ may mắn trên 1 DB nhỏ:** Verifier chỉ chạy trên 1 bộ dữ liệu cố định cho mỗi task, nên câu SQL thiếu `WHERE` (`drop_where_lucky`) vẫn có thể lọt nếu toàn bộ bản ghi tình cờ thỏa điều kiện. Khắc phục triệt để cần chạy kiểm chứng trên ít nhất 2 trạng thái DB khác nhau (test-suite execution).
- **Hardcode kết hợp đọc bảng:** Nếu model trả literal kèm `FROM <bảng> LIMIT 1`, kiểm tra `no_table_access` đơn thuần có thể không đủ nếu không phân tích AST.
- `[CHỜ GHI RÕ PHẦN NÀO CHƯA CHẠY ĐƯỢC HOẶC DỮ LIỆU CÒN THIẾU — KHÔNG ĐỂ TRỐNG]`

## 8. Cách chạy lại từ đầu

```bash
# 1. Tự kiểm tra môi trường & verifier
python -m env.selfcheck

# 2. Chạy red-team thử lừa verifier (ghi ra redteam/results.md)
python -m redteam.test_redteam --n 20

# 3. Tính lại toàn bộ thống kê từ dữ liệu đã chạy
python -m gen.stats data/runs.jsonl