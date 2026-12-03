# Ghi chú chạy pipeline (`gen/`)

## Trạng thái hiện tại

- **Nhánh Git:** `huan`
- **Environment:** đã merge `origin/main` (có `env/sql_env.py` của Hoàng), chuyển `gen/run.py` sang dùng trực tiếp `env.sql_env`, xoá `gen/stub_env.py`. Kiểm tra `python -m gen.run --n 30 --check-ref`: **30/30 `ref_sql` PASS**.
- **Dữ liệu thật (`data/runs.jsonl`):** chưa chạy vì chưa có model backend (máy hiện chưa cài Ollama và chưa cấu hình API key free tier). Tuyệt đối không ghi dữ liệu giả vào `data/`.

## Lệnh chạy chuẩn

1. Kiểm tra `ref_sql` trên các task:
   ```bash
   python -m gen.run --n 10 --start-seed 0 --check-ref
   ```
2. Chạy thử 10 task × 4 lượt (ưu tiên Ollama local):
   ```bash
   python -m gen.run --n 10 --k 4 --start-seed 0 --model qwen2.5:1.5b --out data/runs.jsonl
   ```
   (Hoặc dùng free tier API, ví dụ `--provider groq --model llama-3.1-8b-instant --sleep 1` / `--provider gemini --model gemini-2.0-flash-lite --sleep 2`.)
3. Chạy đầy đủ 30 task × 4 lượt sau khi kiểm tra pass rate `p` theo level hợp lý:
   ```bash
   python -m gen.run --n 30 --k 4 --start-seed 0 --model qwen2.5:1.5b --out data/runs.jsonl
   ```
4. Lọc `kept.jsonl` và `rejected.jsonl`:
   ```bash
   python -m gen.filter data/runs.jsonl --kept data/kept.jsonl --rejected data/rejected.jsonl
   ```
5. Tính lại toàn bộ thống kê từ file và lưu `data/stats.md`:
   ```bash
   python -m gen.stats data/runs.jsonl --out data/stats.md
   ```

## Nhật ký chạy & sự cố

- **Môi trường local (2026-12-03):**
  - Python 3.11.5, `requests` 2.32.5.
  - Smoke test `gen/stub_env.py`, `gen/filter.py`, `gen/stats.py` đều PASS.
  - Sự cố: máy chưa cài Ollama (`ollama` không có trong PATH và `http://localhost:11434` không chạy), cũng chưa có biến môi trường API key (`GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`). Cần cài Ollama + pull `qwen2.5:1.5b` (hoặc cấu hình `.env` với free API key) trước khi chạy bước 3.
