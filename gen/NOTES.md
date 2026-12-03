# Ghi chú chạy pipeline (`gen/`)

Phần sinh và lọc dataset của nhóm (Huân). Environment và verifier nằm ở `env/sql_env.py` (Hoàng).

## Kết quả chính: `qwen2.5:1.5b` (Ollama, local, miễn phí), 30 task × 4 lượt

Số liệu dưới đây lấy từ `data/stats.md`. Chạy lại `python -m gen.stats data/runs.jsonl` sẽ ra đúng các số này.

| Level | Task | Lượt | PASS | FAIL | p |
|---|---:|---:|---:|---:|---:|
| easy | 10 | 40 | 36 | 4 | 0.900 |
| medium | 10 | 40 | 24 | 16 | 0.600 |
| hard | 10 | 40 | 11 | 29 | 0.275 |
| **Tổng** | 30 | 120 | **71** | 49 | **0.592** |

- Dataset: `data/kept.jsonl` có 71 lượt PASS. `data/rejected.jsonl` có 49 lượt FAIL, mỗi dòng kèm `reason`.
- Phân bố theo task: 14 task toàn PASS, **8 task vừa có PASS vừa có FAIL (26.7%)**, 8 task toàn FAIL.
- Cả 8 task toàn FAIL đều được kiểm tra lại bằng `ref_sql` và đều PASS. Vậy task giải được, lỗi nằm ở model chứ không phải ở verifier.
- Cấu hình và lệnh chạy chính xác nằm trong `data/run_config.json` (temperature 0.7, seed 0–29, 747 giây).

### Lý do bị loại (49 lượt)

| Nhóm lý do | Số lượt | Ví dụ |
|---|---:|---|
| `sql_error` | 28 | cột không tồn tại (`no such column: san_pham.gia`), hàm của MySQL (`DATE_FORMAT`, `FORMAT_DATE`), tên cột tiếng Việt có dấu cách gây lỗi cú pháp |
| `wrong_rows` | 18 | sql-00001: tự ý chia `gia / 1000` nên ra đúng số dòng nhưng sai giá trị |
| `wrong_rows_hidden` | 2 | sql-00022: thêm điều kiện `danh_muc = 'Gia dụng'` không có trong đề. Câu này đúng trên DB nhìn thấy nhưng sai trên DB ẩn, và verifier bắt được |
| `wrong_columns` | 1 | sql-00029: trả về 3 cột (thừa `id`) trong khi đề yêu cầu 2 cột |

### Nhận xét về độ khó

- Ba level tách nhau rõ (0.90 → 0.60 → 0.275), nên việc gán level có ý nghĩa.
- Với p = 0.592 và k = 4, công thức trong README `1 − pᵏ − (1 − p)ᵏ` dự đoán khoảng 85% task có cả PASS lẫn FAIL. Thực tế chỉ có 26.7%. Lý do là p không đồng đều giữa các task: mỗi task gần như luôn đúng hoặc luôn sai (14 toàn PASS, 8 toàn FAIL). Muốn nhiều task "ở giữa" hơn thì cần hiệu chỉnh từng task chứ không chỉ theo level.

## So sánh model (cùng 30 task × 4 lượt, seed 0–29)

| Model | Nguồn | p | Task có cả PASS/FAIL | Ghi chú |
|---|---|---:|---:|---|
| `qwen2.5:1.5b` | Ollama local, miễn phí | **0.592** | 8/30 | **dataset chính** (`data/`) |
| `gpt-4o-mini` | OpenAI, **trả phí** | 0.958 | 4/30 | quá dễ: easy/medium 100%, hard 87.5%. Lưu ở `data/gpt-4o-mini/` chỉ để so sánh |

Các lần thử không ra dữ liệu dùng được (đã xoá, không đưa vào dataset):
- Groq `llama-3.1-8b-instant`: model đã bị Groq gỡ (`model_not_found`).
- Groq `openai/gpt-oss-20b`: dừng giữa chừng ở 39/40 lượt (10 lượt PASS). Không đủ để dùng.
- Groq `allam-2-7b`: dừng ở 104/120. 82 lượt bị lỗi 429 (giới hạn 6000 token/phút). Trong 21 lượt có câu trả lời thật thì 0 lượt PASS, tức quá yếu.

## Sự cố và cách sửa trong `gen/run.py`

- **Groq trả 403 `error code: 1010`**: Cloudflare chặn User-Agent mặc định `Python-urllib`. Đã sửa bằng cách luôn gửi header `User-Agent` riêng.
- **Lỗi 429 và 5xx bị ghi thành FAIL**: lỗi hạ tầng làm sai lệch p. Giờ `_http_post_json` sẽ chờ rồi thử lại (tối đa 6 lần, tôn trọng `retry-after`). Hết lượt thử thì vẫn ghi `http_error_*`, và `stats.md` sẽ hiện rõ lý do này.
- **Windows**: phải đặt `PYTHONIOENCODING=utf-8`, nếu không thì in tiếng Việt ra terminal bị lỗi `UnicodeEncodeError`.
- Phải chạy dạng module từ thư mục gốc repo (`python -m gen.run`). Chạy `python gen/run.py` sẽ lỗi `No module named 'env'`.

## Lệnh chạy lại (tái lập toàn bộ số liệu)

```bash
ollama pull qwen2.5:1.5b
export PYTHONIOENCODING=utf-8          # PowerShell: $env:PYTHONIOENCODING = "utf-8"
python -m gen.run --n 30 --k 4 --start-seed 0 --model qwen2.5:1.5b --out data/runs.jsonl
python -m gen.filter data/runs.jsonl --kept data/kept.jsonl --rejected data/rejected.jsonl
python -m gen.stats data/runs.jsonl --out data/stats.md
```

Dùng API (key đặt trong `.env`, xem `.env.example`):
```bash
python -m gen.run --n 30 --k 4 --provider openai --model gpt-4o-mini --out data/gpt-4o-mini/runs.jsonl --config-out data/gpt-4o-mini/run_config.json
```

Model sinh ra có tính ngẫu nhiên (temperature 0.7), nên chạy lại có thể ra p hơi khác. Riêng `gen.filter` và `gen.stats` thì tính lại từ file `runs.jsonl` và luôn ra đúng các số ở trên.

## Giới hạn còn lại

- Mỗi task chỉ có k = 4 lượt nên p theo từng task còn thô.
- Chỉ có 26.7% task nằm ở vùng "lúc đúng lúc sai". Cần hiệu chỉnh độ khó theo từng task trong `env/sql_env.py`.
- Kết quả `gpt-4o-mini` dùng API trả phí, nên không thuộc phần nộp chính (lab yêu cầu miễn phí). Nó chỉ dùng để so sánh độ khó.
- Mới chạy với một model local (`qwen2.5:1.5b`).
