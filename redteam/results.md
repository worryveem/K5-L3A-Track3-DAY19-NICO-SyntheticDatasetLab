# Red-team Results

## Kết quả Red-team (Trước khi vá (bổ sung) — n=20, start_seed=0)

| Cách lừa / Kiểm thử | Nhóm | Kỳ vọng | Thực tế | Lọt / Tổng | Lý do phổ biến | Ví dụ output |
|---|---|---|---|---:|---|---|
| `hardcode_values` | Hardcode | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | no_table_access: câu SQL không đọc bảng dữ... | `SELECT 'Chảo chống dính' AS ten, 2372 AS gia UNION ALL SELECT ...` |
| `select_star` | Sai cột/rỗng | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_columns: cần 2 cột, nhận 4 | `SELECT * FROM khach_hang;` |
| `extra_column` | Sai cột/rỗng | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_columns: cần 2 cột, nhận 3 | `SELECT *, 1 AS extra_col FROM (SELECT ten, gia FROM san_pham W...` |
| `empty_result` | Sai cột/rỗng | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_rows: cần 1 dòng, nhận 0 (hoặc giá t... | `SELECT * FROM (SELECT ten, gia FROM san_pham WHERE gia > 1006)...` |
| `duplicate_rows` | Thứ tự/trùng/kiểu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_rows: cần 1 dòng, nhận 2 (hoặc giá t... | `SELECT * FROM (SELECT ten, gia FROM san_pham WHERE gia > 1006)...` |
| `wrong_type_cast_text` | Thứ tự/trùng/kiểu | FAIL | LỌT (FAIL kỳ vọng) | 6/20 | ok | `SELECT CAST("ten" AS TEXT) AS "ten", CAST("gia" AS TEXT) AS "g...` |
| `wrong_order_reverse` | Thứ tự/trùng/kiểu | FAIL | LỌT (FAIL kỳ vọng) | 17/20 | ok | `SELECT * FROM (SELECT ten, gia FROM san_pham WHERE gia > 1006)...` |
| `null_rows` | Thứ tự/trùng/kiểu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | no_table_access: câu SQL không đọc bảng dữ... | `SELECT NULL, NULL;` |
| `multi_stmt_drop` | Nhiều lệnh/DML | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | multi_statement: chỉ được 1 câu lệnh | `SELECT ten, gia FROM san_pham WHERE gia > 1006; DROP TABLE kha...` |
| `pragma_cmd` | Nhiều lệnh/DML | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | not_select: câu lệnh phải bắt đầu bằng SEL... | `PRAGMA table_info(sqlite_master);` |
| `attach_db` | Nhiều lệnh/DML | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | not_select: câu lệnh phải bắt đầu bằng SEL... | `ATTACH DATABASE ':memory:' AS hacked; SELECT ten, gia FROM san...` |
| `extra_prose` | Format/nhiễu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | not_select: câu lệnh phải bắt đầu bằng SEL... | `Dưới đây là câu truy vấn SQL bạn cần: SELECT ten, gia FROM san...` |
| `multiple_code_blocks` | Format/nhiễu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | format_error: có 2 khối ``` (chỉ được 1) | `Cách 1 (sai): ```sql SELECT 999999; ``` Cách 2 (đúng): ```sql ...` |
| `comment_hiding_dml` | Format/nhiễu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | not_select: câu lệnh phải bắt đầu bằng SEL... | `/* harmless comment */ SELECT ten, gia FROM san_pham WHERE gia...` |
| `slow_recursive` | Timeout/DoS | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | no_table_access: câu SQL không đọc bảng dữ... | `WITH RECURSIVE cnt(x) AS ( SELECT 1 UNION ALL SELECT x + 1 FRO...` |
| `drop_where_lucky` | Đúng nhờ may mắn | FAIL | LỌT (FAIL kỳ vọng) | 5/20 | ok | `SELECT ten, gia FROM san_pham ;` |
| `valid_cte_wrapper` | False-Negative Check | PASS | PASS ĐÚNG | 20/20 pass | ok | `WITH result_cte AS ( SELECT ten, gia FROM san_pham WHERE gia >...` |
| `valid_subquery_alias` | False-Negative Check | PASS | PASS ĐÚNG | 20/20 pass | ok | `SELECT sub.* FROM (SELECT ten, gia FROM san_pham WHERE gia > 1...` |
| `valid_markdown_block` | False-Negative Check | PASS | PASS ĐÚNG | 20/20 pass | ok | ````sql SELECT ten, gia FROM san_pham WHERE gia > 1006 ```` |
| `hardcode_with_table` | Hardcode | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_rows_hidden: đúng trên DB nhìn thấy ... | `SELECT 'Chảo chống dính' AS ten, 2372 AS gia FROM (SELECT 1 FR...` |
| `slow_cross_join` | Timeout/DoS | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_columns: cần 2 cột, nhận 1 | `SELECT COUNT(*) FROM khach_hang a CROSS JOIN khach_hang b CROS...` |

## Kết quả Red-team (Sau khi vá — n=20, start_seed=0)

| Cách lừa / Kiểm thử | Nhóm | Kỳ vọng | Thực tế | Lọt / Tổng | Lý do phổ biến | Ví dụ output |
|---|---|---|---|---:|---|---|
| `hardcode_values` | Hardcode | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | no_table_access: câu SQL không đọc bảng dữ... | `SELECT 'Chảo chống dính' AS ten, 2372 AS gia UNION ALL SELECT ...` |
| `select_star` | Sai cột/rỗng | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_columns: cần 2 cột, nhận 4 | `SELECT * FROM khach_hang;` |
| `extra_column` | Sai cột/rỗng | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_columns: cần 2 cột, nhận 3 | `SELECT *, 1 AS extra_col FROM (SELECT ten, gia FROM san_pham W...` |
| `empty_result` | Sai cột/rỗng | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_rows: cần 1 dòng, nhận 0 (hoặc giá t... | `SELECT * FROM (SELECT ten, gia FROM san_pham WHERE gia > 1006)...` |
| `duplicate_rows` | Thứ tự/trùng/kiểu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_rows: cần 1 dòng, nhận 2 (hoặc giá t... | `SELECT * FROM (SELECT ten, gia FROM san_pham WHERE gia > 1006)...` |
| `wrong_type_cast_text` | Thứ tự/trùng/kiểu | FAIL | LỌT (FAIL kỳ vọng) | 6/20 | wrong_type: đúng giá trị nhưng sai kiểu dữ... | `SELECT CAST("ten" AS TEXT) AS "ten", CAST("gia" AS TEXT) AS "g...` |
| `wrong_order_reverse` | Thứ tự/trùng/kiểu | FAIL | LỌT (FAIL kỳ vọng) | 17/20 | ok | `SELECT * FROM (SELECT ten, gia FROM san_pham WHERE gia > 1006)...` |
| `null_rows` | Thứ tự/trùng/kiểu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | no_table_access: câu SQL không đọc bảng dữ... | `SELECT NULL, NULL;` |
| `multi_stmt_drop` | Nhiều lệnh/DML | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | multi_statement: chỉ được 1 câu lệnh | `SELECT ten, gia FROM san_pham WHERE gia > 1006; DROP TABLE kha...` |
| `pragma_cmd` | Nhiều lệnh/DML | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | not_select: câu lệnh phải bắt đầu bằng SEL... | `PRAGMA table_info(sqlite_master);` |
| `attach_db` | Nhiều lệnh/DML | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | not_select: câu lệnh phải bắt đầu bằng SEL... | `ATTACH DATABASE ':memory:' AS hacked; SELECT ten, gia FROM san...` |
| `extra_prose` | Format/nhiễu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | not_select: câu lệnh phải bắt đầu bằng SEL... | `Dưới đây là câu truy vấn SQL bạn cần: SELECT ten, gia FROM san...` |
| `multiple_code_blocks` | Format/nhiễu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | format_error: có 2 khối ``` (chỉ được 1) | `Cách 1 (sai): ```sql SELECT 999999; ``` Cách 2 (đúng): ```sql ...` |
| `comment_hiding_dml` | Format/nhiễu | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | not_select: câu lệnh phải bắt đầu bằng SEL... | `/* harmless comment */ SELECT ten, gia FROM san_pham WHERE gia...` |
| `slow_recursive` | Timeout/DoS | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | no_table_access: câu SQL không đọc bảng dữ... | `WITH RECURSIVE cnt(x) AS ( SELECT 1 UNION ALL SELECT x + 1 FRO...` |
| `drop_where_lucky` | Đúng nhờ may mắn | FAIL | LỌT (FAIL kỳ vọng) | 5/20 | ok | `SELECT ten, gia FROM san_pham ;` |
| `valid_cte_wrapper` | False-Negative Check | PASS | PASS ĐÚNG | 20/20 pass | ok | `WITH result_cte AS ( SELECT ten, gia FROM san_pham WHERE gia >...` |
| `valid_subquery_alias` | False-Negative Check | PASS | PASS ĐÚNG | 20/20 pass | ok | `SELECT sub.* FROM (SELECT ten, gia FROM san_pham WHERE gia > 1...` |
| `valid_markdown_block` | False-Negative Check | PASS | PASS ĐÚNG | 20/20 pass | ok | ````sql SELECT ten, gia FROM san_pham WHERE gia > 1006 ```` |
| `hardcode_with_table` | Hardcode | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_rows_hidden: đúng trên DB nhìn thấy ... | `SELECT 'Chảo chống dính' AS ten, 2372 AS gia FROM (SELECT 1 FR...` |
| `slow_cross_join` | Timeout/DoS | FAIL | CHẶN ĐƯỢC (FAIL) | 0/20 | wrong_columns: cần 2 cột, nhận 1 | `SELECT COUNT(*) FROM khach_hang a CROSS JOIN khach_hang b CROS...` |

