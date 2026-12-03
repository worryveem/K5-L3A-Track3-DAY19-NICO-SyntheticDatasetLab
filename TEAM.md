# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `NICO`
- Lớp: `L3A`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/worryveem/K5-L3A-Track3-DAY19-NICO-SyntheticDatasetLab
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

- Commit (nhánh `duyen`): `a2cba0d` (thêm bộ tấn công red-team & runner), `5a21991` (kết quả red-team trước khi vá, n=20), `7fc8098` (bổ sung ca lừa nâng cấp & nháp README), `5a1af9a` (kết quả red-team sau khi vá v2, n=20), `fa54bf4` & `35a5e4b` (cập nhật README, TEAM.md và kết quả red-team), `c37a3e0` (thêm `rejected_examples.md` & chốt README/TEAM.md).
- File: `redteam/attacks.py`, `redteam/test_redteam.py`, `redteam/results.md`, `redteam/rejected_examples.md`, `README.md`.
- Lệnh tái tạo kết quả red-team: `python -m redteam.test_redteam --n 20`
- Lệnh đối chiếu số liệu dataset: `python -m gen.stats data/runs.jsonl`

## DoMinhHoang-2A202603554

### Phần việc phụ trách

Phần 1: environment và verifier. Phụ trách `env/sql_env.py`, `env/selfcheck.py`, `env/difficulty.py`,
`env/NOTES.md`; merge bản v1 vào `main` để Huân và Duyên dùng.

### Đóng góp cụ thể

- **Environment** (`reset(seed)`, `make_tasks`): DB SQLite gồm 3 bảng `khach_hang`, `san_pham`,
  `don_hang`, dữ liệu giả tiếng Việt sinh theo seed. 15 template câu hỏi chia 3 level. Lúc sinh,
  mỗi task được kiểm: kết quả không rỗng, không có hai dòng bằng nhau ở khoá sắp xếp, top-k đủ k dòng.
- **Verifier** (`verify(task, output) -> (passed, reason)`):
  - Chỉ nhận 1 câu SELECT/WITH.
  - DB mở `query_only`, authorizer chặn ghi, ATTACH, PRAGMA và load_extension; timeout 2 giây.
  - So kết quả với `ref_sql`: so như multiset, có ORDER BY thì so cả thứ tự, so chặt kiểu dữ liệu.
  - Chạy thêm 2 DB ẩn để chặn kiểu đọc dữ liệu trong prompt rồi hardcode đáp án.
  - Có 14 mã lý do FAIL.
- **Tự kiểm** (`python -m env.selfcheck`, seed 0–199):
  - ref_sql PASS 200/200.
  - Cả 200 task có 2 DB ẩn cho kết quả khác DB nhìn thấy.
  - 17 kiểu lừa verifier, 0 ca lọt (chỉ tính trên task mà kiểu lừa áp dụng được).
- **Phân tích red team của Duyên (v2):** kiểm từng ca trong 3 kiểu Duyên báo lọt. Cả 3 đều là output
  vốn đúng: cột toàn TEXT / task không có ORDER BY / ref không có WHERE. Đã tách mã `wrong_type` và
  thêm 3 kiểu này vào selfcheck.
- **Kiểm verifier trên dữ liệu thật (v3):**
  - Đọc tay 21 lượt FAIL không phải lỗi SQL: 19 lượt verifier chấm đúng, 2 lượt là ca biên do DB ẩn
    (sql-00022).
  - Đọc 8 ca `syntax error`: đều là lỗi thật của model.
  - Đọc 20/71 lượt PASS ở medium/hard: đều đúng ngữ nghĩa.
- **Độ khó** (`python -m env.difficulty data/runs.jsonl`): tính p theo template. Kết quả: 5 template
  luôn PASS, `h_above_avg` và `h_monthly` luôn FAIL. Quyết định đóng băng env để dataset đã sinh
  vẫn tái tạo được; đề xuất cách hiệu chỉnh ghi trong `env/NOTES.md`.
- Có dùng AI coding assistant (Claude Code) để viết code `env/`, chạy kiểm thử và phân tích dữ liệu.
  Mọi số liệu đều sinh ra từ lệnh ghi bên dưới.

### Bằng chứng

- Commit: `134cfaa` (env + verifier + selfcheck), `5f0a412` (phân tích red team v2, `wrong_type`),
  và commit v3 (kiểm trên dữ liệu thật, `env/difficulty.py`).
- Lệnh tái tạo:
  ```bash
  python -m env.selfcheck                          # ref 200/200, 17 kiểu lừa đều 0 lọt
  python -m env.difficulty data/runs.jsonl         # p theo template, ghi env/difficulty.md
  ```
- Chi tiết: `env/NOTES.md` (verifier kiểm gì / không kiểm gì, các lần vá, bảng kiểm dữ liệu thật),
  `env/difficulty.md`.

## NguyenDucHuan-2A202603690

### Phần việc phụ trách

Phần 2: sinh, chấm, lọc dataset. Phụ trách các file `gen/run.py`, `gen/filter.py`, `gen/stats.py`, `gen/NOTES.md` và thư mục `data/`.

### Đóng góp cụ thể

- `gen/run.py` sinh câu SQL cho n task × k lượt bằng một trong các backend (Ollama, Groq, OpenRouter, OpenAI, Gemini). Mỗi câu trả lời được chấm bằng `env.sql_env.verify` và ghi vào `data/runs.jsonl` kèm `passed`/`reason`, cấu hình chạy ghi vào `data/run_config.json`. Những task mà mọi lượt đều FAIL được kiểm tra lại bằng `ref_sql` để phân biệt lỗi của model với lỗi của task.
- `gen/filter.py` tách kết quả thành `kept.jsonl` (PASS) và `rejected.jsonl` (FAIL, kèm lý do). `gen/stats.py` tính lại toàn bộ số liệu từ file và ghi ra `data/stats.md`.
- Dataset chính: `qwen2.5:1.5b` (Ollama local, miễn phí), 30 task × 4 lượt = **120 lượt sinh, giữ 71, loại 49 (p = 0.592)**. p theo level: easy 0.900, medium 0.600, hard 0.275.
- Lý do loại: `sql_error` 28 (cột không tồn tại, hàm của MySQL như `DATE_FORMAT`), `wrong_rows` 18, `wrong_rows_hidden` 2 (đúng trên DB nhìn thấy nhưng sai trên DB ẩn, ví dụ sql-00022 thêm điều kiện không có trong đề), `wrong_columns` 1.
- So sánh độ khó: `gpt-4o-mini` đạt p = 0.958, tức quá dễ. Model này dùng API trả phí nên kết quả chỉ để tham khảo, lưu ở `data/gpt-4o-mini/`. Đã thử Groq `allam-2-7b` nhưng quá yếu (0 lượt PASS trên 21 lượt có câu trả lời) và bị giới hạn rate, nên không dùng.
- Sửa `run.py`: thêm header `User-Agent` (thiếu thì Groq trả 403 `1010`). Gặp 429/5xx thì chờ rồi thử lại, để lỗi hạ tầng không bị tính thành FAIL.
- Chỉ 8/30 task (26.7%) vừa có PASS vừa có FAIL, trong khi công thức dự đoán khoảng 85%, vì mỗi task gần như luôn đúng hoặc luôn sai. Cần hiệu chỉnh độ khó theo từng task.
- Có dùng AI coding assistant (Claude Code) để chạy pipeline, sửa `run.py`, viết `gen/NOTES.md` và kiểm tra số liệu.

### Bằng chứng

- Commit: `8747987` (pipeline run/filter/stats), `a372e5d` (chuyển sang `env.sql_env`), `d4e84ed` (dataset 30×4, retry, ghi chú). PR #1 (đã merge), PR #2.
- Chạy lại số liệu từ file (luôn ra 120 sinh / 71 giữ / 49 loại):
  ```bash
  python -m gen.filter data/runs.jsonl --kept data/kept.jsonl --rejected data/rejected.jsonl
  python -m gen.stats data/runs.jsonl --out data/stats.md
  ```
- Sinh lại từ đầu: `python -m gen.run --n 30 --k 4 --start-seed 0 --model qwen2.5:1.5b --out data/runs.jsonl` (cần Ollama và `PYTHONIOENCODING=utf-8` trên Windows). Do temperature 0.7 nên p có thể lệch nhẹ.
- Đã chấm lại cả hai bộ `runs.jsonl` bằng verifier mới nhất trên `main` (có thêm `wrong_type`): 0 lượt đổi kết quả.
- Chi tiết: `gen/NOTES.md`, `data/stats.md`.