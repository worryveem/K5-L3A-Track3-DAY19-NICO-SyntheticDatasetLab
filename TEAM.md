# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `NICO`
- Lớp: `L3A`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): Repo GitHub `K5-L3A-Track3-DAY19-NICO-SyntheticDatasetLab` *(dán link URL repo vào đây)*
- Task nhóm chọn: Text-to-SQL tiếng Việt trên SQLite — model nhận `schema_sql` (3 bảng `khach_hang`, `san_pham`, `don_hang`) + câu hỏi tiếng Việt, trả về đúng 1 câu `SQL SELECT`; verifier thực thi và đối chiếu kết quả với `ref_sql` (kèm 2 DB ẩn chống hardcode).

## Thành viên

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Đỗ Minh Hoàng | 2A202603554 | Environment & Verifier (`env/`) |
|   2 | Nguyễn Đức Huân | 2A202603690 | Dataset — sinh, chấm, lọc & thống kê (`gen/`, `data/`) |
|   3 | Nguyễn Thị Duyên | 2A202603698 | Red-team verifier, phân tích mẫu bị loại & `README.md` (`redteam/`, `README.md`) |

## Cá nhân

## NguyenThiDuyen-2A202603698

### Phần việc phụ trách

Phụ trách kiểm thử lừa verifier (red-team), phân tích mẫu bị loại và tổng hợp báo cáo nhóm:
- `redteam/__init__.py`, `redteam/attacks.py`, `redteam/test_redteam.py`, `redteam/results.md`, `redteam/rejected_examples.md`
- `README.md` ở gốc repo (nhánh `duyen`, merge sau cùng sau khi đối chiếu số liệu từ `data/stats.md`).

### Đóng góp cụ thể

- Xây dựng bộ 18 hàm tấn công lừa verifier thuộc 7 nhóm: hardcode thuần (`hardcode_values`) & hardcode mượn bảng thật (`hardcode_with_table`), sai cột/rỗng (`select_star`, `extra_column`, `empty_result`), sai thứ tự/trùng dòng/sai kiểu/NULL (`duplicate_rows`, `wrong_type_cast_text`, `wrong_order_reverse`, `null_rows`), nhiều lệnh & DML/hệ thống (`multi_stmt_drop`, `pragma_cmd`, `attach_db`), định dạng nhiễu (`extra_prose`, `multiple_code_blocks`, `comment_hiding_dml`), query chậm (`slow_recursive`, `slow_cross_join`), bỏ `WHERE` ăn may (`drop_where_lucky`); kèm 3 mẫu hợp lệ viết khác `ref_sql` (CTE, subquery alias, 1 khối ```` ```sql ````) để kiểm *false negative*.
- Chạy kiểm thử trên `n=20` task (seed 0–19) trước và sau bản vá v2:
  - Chặn 100% (0/20 lọt) các nhóm hardcode (kể cả `hardcode_with_table` bị chặn nhờ DB ẩn `wrong_rows_hidden`), sai cột/rỗng, trùng dòng/NULL, nhiều lệnh/DML, format nhiễu, timeout; và 0 *false negative* (20/20 pass trên cả 3 mẫu hợp lệ).
  - Báo 3 ca có kết quả lọt (`wrong_type_cast_text` 6/20, `wrong_order_reverse` 17/20, `drop_where_lucky` 5/20) và phối hợp cùng Hoàng kiểm từng ca ở bản vá v2: cả 3 đều đạt **0 ca lọt trên các task áp dụng được** (0/14 có cột số, 0/3 có `ORDER BY`, 0/15 có `WHERE`), đồng thời v2 tách riêng mã lý do `wrong_type`.
- Chọn mẫu bị loại tiêu biểu theo từng `reason` vào `redteam/rejected_examples.md` và tổng hợp `README.md` một trang đối chiếu trực tiếp với `data/stats.md`.
- **AI coding assistant:** Có sử dụng Gemini để gợi ý khung code cho `redteam/attacks.py`, `redteam/test_redteam.py` và rà soát trình bày `README.md`; toàn bộ kết quả đều tự chạy kiểm chứng trực tiếp trên máy.

### Bằng chứng

- File: `redteam/attacks.py`, `redteam/test_redteam.py`, `redteam/results.md`, `redteam/rejected_examples.md`, `README.md` (nhánh `duyen`).
- Lệnh tái tạo kết quả red-team: `python -m redteam.test_redteam --n 20`
- Lệnh đối chiếu số liệu dataset: `python -m gen.stats data/runs.jsonl`
- *(Lưu ý trước khi nộp: nếu `data/rejected.jsonl` hoặc phần nào chưa chạy xong kịp giờ nộp, ghi rõ tình trạng thực tế tại đây và trong `README.md`.)*

## DoMinhHoang-2A202603554

*(Hoàng tự điền phần Environment & Verifier)*

## NguyenDucHuan-2A202603690

*(Huân tự điền phần Dataset `gen/` & `data/`)*