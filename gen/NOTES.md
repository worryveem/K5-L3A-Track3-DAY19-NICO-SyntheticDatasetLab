# Ghi chú chạy pipeline (`gen/`)

## Trạng thái hiện tại
- Đã hoàn thiện pipeline sinh, lọc và thống kê dataset trong `gen/`:
  - `gen/__init__.py`
  - `gen/stub_env.py` (stub tạm theo đúng hợp đồng `env/sql_env.py`, sẽ xoá sau khi Hoàng merge `env/sql_env.py` vào `main`)
  - `gen/run.py` (tự ưu tiên `env.sql_env`, fallback tạm sang `gen.stub_env`; hỗ trợ Ollama local và các API free-tier như Groq / Gemini / OpenRouter)
  - `gen/filter.py` (tách `data/runs.jsonl` → `data/kept.jsonl` và `data/rejected.jsonl`)
  - `gen/stats.py` (tính lại toàn bộ thống kê từ `data/runs.jsonl` và lưu ra `data/stats.md`)

## Lệnh chạy chuẩn

1. Kiểm tra nhanh `ref_sql` trên `n` task:
```bash
python -m gen.run --n 10 --check-ref
```

2. Chạy thử 10 task × 4 lượt (Ollama local):
```bash
python -m gen.run --n 10 --k 4 --start-seed 0 --model qwen2.5-coder:1.5b --temperature 0.7 --out data/runs.jsonl
```
Hoặc dùng free API (ví dụ Groq / Gemini):
```bash
python -m gen.run --n 10 --k 4 --start-seed 0 --provider groq --model llama-3.1-8b-instant --temperature 0.7 --sleep 1 --out data/runs.jsonl
```

3. Chạy chính thức 30 task × 4 lượt (sau khi `env/sql_env.py` merge và pass rate `p` ở bước thử hợp lý):
```bash
python -m gen.run --n 30 --k 4 --start-seed 0 --model <tên-model> --temperature 0.7 --out data/runs.jsonl
```

4. Lọc dataset và tính thống kê:
```bash
python -m gen.filter data/runs.jsonl
python -m gen.stats data/runs.jsonl
```

## Nhật ký các lần chạy thực tế
_(Sẽ cập nhật model, lệnh chạy chính xác, thời gian chạy và sự cố gặp phải sau khi chạy thử 10×4 và chạy chính thức 30×4.)_
