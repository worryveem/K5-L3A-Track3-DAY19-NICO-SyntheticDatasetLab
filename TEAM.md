# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): NICO
- Lớp: `L3A` / `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được):
- Task nhóm chọn:

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Nguyễn Đức Huân | 2A202603690 | Dataset (sinh, chấm, lọc) |
|   2 |           |      |     |
|   3 |           |      |     |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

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

## HoVaTen-MSSV

### Phần việc phụ trách

Phần 1 (environment, verifier) hay phần 2 (sinh, chấm, lọc), và file nào.

### Đóng góp cụ thể

Task làm gì và verifier kiểm điều kiện nào. Ca đã thử lừa: verifier chấm gì, vá thế nào nếu lách được. Nếu phụ trách dataset: sinh bao nhiêu, giữ bao nhiêu, vì sao loại. Nếu dùng AI coding assistant, ghi một dòng ở đây và trong README.

### Bằng chứng

Đường dẫn file hoặc mã commit. Một lệnh hoặc một lần chạy người khác tính lại được (số sinh, số giữ, số loại). Phần chưa chạy: ghi đúng tình trạng trong mục này và trong README.
