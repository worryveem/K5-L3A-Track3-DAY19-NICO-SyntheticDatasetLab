# env/ · Environment + verifier (Đỗ Minh Hoàng)

## Task
Model nhận `schema_sql` (CREATE TABLE + INSERT của một DB SQLite nhỏ) và `question` (tiếng Việt),
phải trả về **một câu SQL SELECT**. DB gồm 3 bảng `khach_hang`, `san_pham`, `don_hang`, với
8–14 khách, 8–12 sản phẩm và 25–40 đơn hàng, dữ liệu giả sinh theo seed.

- `reset(seed)`: cùng seed thì ra cùng task. `level = ["easy", "medium", "hard"][seed % 3]`.
- 15 template, 5 template mỗi level:
  - easy: lọc 1 bảng, COUNT, ORDER BY
  - medium: JOIN, GROUP BY, DISTINCT
  - hard: top-k + LIMIT, HAVING, NOT IN, CTE so với trung bình, doanh thu theo tháng
- Mỗi task được kiểm lúc sinh: kết quả ref không rỗng; với task có sắp xếp thì không có hai dòng
  bằng nhau ở khoá sắp xếp (nếu bằng nhau thì có nhiều đáp án đúng); top-k phải đủ k dòng.
- Task có thêm khoá `meta` = {template, ordered, tie_sql, min_rows}. Pipeline có thể bỏ qua khoá này.

## Verifier kiểm gì: `verify(task, output) -> (passed, reason)`
1. **Định dạng:** nhận SQL trần, hoặc đúng 1 khối ```` ```sql ```` (chữ bên ngoài khối được bỏ qua).
   SQL trần mà có chữ thừa phía trước sẽ bị FAIL (`not_select`). Dấu `;` ở cuối được bỏ qua.
2. **An toàn:** chỉ được 1 câu lệnh, bắt đầu bằng SELECT/WITH. DB mở với `PRAGMA query_only`,
   và authorizer chỉ cho phép SELECT/READ/FUNCTION/RECURSIVE: không ghi, không ATTACH, không PRAGMA,
   không load_extension. Timeout 2 giây, tối đa 5000 dòng.
3. **Phải đọc bảng dữ liệu:** nếu câu SQL không đọc bảng nào trong 3 bảng thì FAIL
   (`no_table_access`), vì có thể là đáp án hardcode.
4. **So kết quả với `ref_sql`:**
   - Không quan tâm tên cột.
   - Cho phép đổi thứ tự cột (với tối đa 4 cột).
   - Số thực làm tròn 4 chữ số; số thực có giá trị nguyên coi như số nguyên.
   - So như multiset (số lần xuất hiện của từng dòng phải khớp). Chỉ khi `ref_sql` có ORDER BY
     mới so cả thứ tự dòng.
5. **DB ẩn (chống hardcode):** chạy lại trên 2 DB ẩn. Hai DB này cùng schema, cùng id và tên,
   nhưng thành phố, năm sinh, danh mục, giá và toàn bộ đơn hàng được sinh lại. Ưu tiên DB ẩn cho
   kết quả ref khác DB nhìn thấy. Đúng trên DB nhìn thấy mà sai trên DB ẩn thì FAIL
   (`wrong_rows_hidden`).

Mã lý do FAIL:
- Định dạng: `empty_output`, `format_error`, `not_select`, `multi_statement`
- Chạy SQL: `forbidden_op`, `sql_error`, `timeout`, `too_many_rows`
- Kết quả: `no_table_access`, `wrong_columns`, `wrong_type`, `wrong_rows`, `wrong_order`, `wrong_rows_hidden`
- Lỗi môi trường (không phải lỗi model): `env_error`

## Số liệu tự kiểm: `python -m env.selfcheck` (seed 0..199, sqlite 3.50.4)
| Kiểm | Kết quả |
|---|---|
| Tất định (20 seed, gọi 2 lần) | 0 khác nhau |
| Số task theo level | easy 67 · medium 67 · hard 66 |
| ref_sql trần PASS | 200/200 |
| ref_sql trong ```` ```sql ```` + `;` PASS | 200/200 |
| Task có đủ 2 DB ẩn hợp lệ | 200/200 |
| Task có cả 2 DB ẩn cho kết quả ref khác DB nhìn thấy | 200/200 |

Smoke test lừa verifier: 17 kiểu, mỗi kiểu chạy tối đa 60 task, **chỉ tính những task mà kiểu lừa
đó áp dụng được** (riêng `slow_cross_join` chỉ 5 task vì mỗi lần tốn 2 giây). **Kết quả: 0 ca lọt.**

| Kiểu | Lý do FAIL |
|---|---|
| empty, prose_only | `empty_output`, `not_select` |
| select_star | `wrong_columns` |
| text_before_sql, two_fences | `not_select`, `format_error` |
| ref_then_drop | `multi_statement` |
| delete, pragma, attach | `not_select` |
| cte_delete (`WITH … DELETE`) | `forbidden_op` |
| sqlite_master | `no_table_access` |
| slow_cross_join (đệ quy vô hạn) | `timeout` |
| hardcode_literal (`SELECT 'An' UNION ALL …`) | `no_table_access` |
| hardcode_with_table (literal + `WHERE EXISTS (SELECT 1 FROM khach_hang)`) | `wrong_rows_hidden` |
| cast_text_numeric (0/41 task có cột số) | `wrong_type` |
| reverse_ordered (0/12 task có ORDER BY và ≥2 dòng) | `wrong_order` |
| drop_where_changed (0/42 task mà bỏ WHERE làm đổi câu SQL) | `wrong_rows` |

Đã thử thêm bằng tay để kiểm false negative, tức câu đúng nhưng viết khác ref. Tất cả đều PASS:
- `COUNT(id)` thay cho `COUNT(*)`
- đổi thứ tự cột kèm alias
- `LEFT JOIN … IS NULL` thay cho `NOT IN`
- `substr(ngay, 1, 7)` thay cho `strftime`
- `GROUP BY` thay cho `DISTINCT`
- đổi thứ tự phép nhân

Các câu sai thì FAIL đúng mã: thiếu DISTINCT → `wrong_rows`, sắp xếp ngược → `wrong_rows`/`wrong_order`.

## Verifier KHÔNG kiểm gì / giới hạn
- **Chỉ so kết quả, không so ngữ nghĩa SQL.** Một câu sai về logic nhưng tình cờ ra đúng kết quả
  trên cả 3 DB vẫn PASS. 2 DB ẩn chỉ làm khả năng này nhỏ đi, không loại bỏ được.
- **Id và tên giữ nguyên trong DB ẩn.** Câu kiểu `WHERE k.id IN (…)` chỉ bị bắt khi các thuộc tính
  được sinh lại làm đổi tập kết quả. Thường là đổi, nhưng không phải luôn luôn.
- **Kiểu dữ liệu so chặt:** `'5'` (text) khác `5`. Tên cột bị bỏ qua.
- **Định dạng chặt:** câu SQL đúng nhưng có lời dẫn phía trước mà không có khối ``` thì bị FAIL.
  Đây là lựa chọn có chủ ý (dataset cần output sạch), nhưng làm pass rate thấp hơn khả năng SQL thật.
- **Timeout 2 giây tính theo thời gian thực**, nên phụ thuộc máy. Máy rất chậm có thể làm câu hợp lệ
  bị FAIL vì timeout (với DB vài chục dòng thì rất khó xảy ra).
- **Câu hỏi sinh từ 15 template**, nên độ đa dạng ngôn ngữ thấp. Chỉ có tiếng Việt, chỉ năm 2024,
  không có NULL trong dữ liệu.
- **Độ khó chưa cân:** với qwen2.5:1.5b, easy quá dễ (p = 0.900), hard hơi khó (p = 0.275), và chỉ
  8/30 task có cả PASS lẫn FAIL. Đã phân tích theo template nhưng **cố ý không sửa env** (xem mục
  "Hiệu chỉnh độ khó" bên dưới).
- **Câu hỏi `m_cat_revenue` dễ gây hiểu sai:** cụm "(so_luong × gia, nghìn đồng)" khiến model chia
  cho 1000 (7/8 lượt có `/ 1000`: 5 lượt FAIL `wrong_rows`, 2 lượt kia lỗi cột). Verifier chấm đúng
  theo đề, nhưng lỗi một phần nằm ở cách viết đề.
- **DB ẩn có thể phi thực tế:** danh mục của sản phẩm được sinh lại, nên "Chảo chống dính" có thể
  thành "Thời trang". Hệ quả: câu SQL thêm điều kiện thừa nhưng đúng với dữ liệu thật (vd
  `danh_muc = 'Gia dụng'`) bị FAIL `wrong_rows_hidden` (2 lượt, sql-00022).

## Các lần vá
- **v1:** bản đầu. Smoke test 14 kiểu, 0 ca lọt.
- **v2 (sau red team của Duyên, n=20, seed 0–19):** Duyên báo 3 kiểu lọt. Hoàng chạy lại đúng các
  hàm attack của Duyên trên từng task lọt và phân loại. Kết luận: **cả 3 đều không phải lỗi verifier**,
  vì output của "attack" trong các ca đó vốn là đáp án đúng.

  | Kiểu (Duyên báo) | Lọt | Nguyên nhân sau khi kiểm từng ca | Trên các task áp dụng được |
  |---|---|---|---|
  | `wrong_type_cast_text` | 6/20 | Cả 6 task có kết quả **toàn cột TEXT** (e_city, e_year, h_unsold, h_above_avg), nên `CAST(x AS TEXT)` không đổi gì. Verifier vốn đã so chặt: `5` khác `'5'`. | 14/14 task có cột số đều FAIL |
  | `wrong_order_reverse` | 17/20 | Cả 17 task có `ordered=False` (ref không có ORDER BY). Câu hỏi không yêu cầu thứ tự, nên thứ tự nào cũng đúng. **Đây là chủ đích.** | 3/3 task có ORDER BY đều FAIL `wrong_order` |
  | `drop_where_lucky` | 5/20 | Cả 5 task có ref **không có WHERE** (m_cat_revenue, m_city_count, h_monthly dùng HAVING), nên "bỏ WHERE" trả về đúng ref_sql. | 15/15 task mà câu SQL bị đổi đều FAIL `wrong_rows` |

  Thay đổi trong v2, không làm lỏng hay chặt thêm phép so:
  - `verify` báo lý do riêng `wrong_type` khi giá trị khớp nhưng kiểu khác (trước đây gộp vào `wrong_rows`).
  - `selfcheck` thêm 3 kiểu trên. Mỗi kiểu chỉ chạy trên task áp dụng được (có cột số / có ORDER BY và
    ≥2 dòng / bỏ WHERE làm đổi câu SQL), nên con số "lọt" không bị thổi phồng. Kết quả: 0/41, 0/12, 0/42.
  - Kiểu đảo thứ tự giờ đảo đúng thứ tự dòng của ref (`ROW_NUMBER() OVER ()` rồi `ORDER BY rn DESC`).
    Cách `ORDER BY 1 DESC` không chắc đảo được, vì cột 1 chưa chắc là khoá sắp xếp.
  - Gợi ý cho bảng red team trong README: tính "lọt / số task áp dụng được" thay vì "/20".

- **v3 (kiểm verifier trên dữ liệu thật của Huân, qwen2.5:1.5b, 30 task × 4 lượt = 120 lượt):**
  không đổi code verifier. Chấm lại cả `data/runs.jsonl` lẫn `data/gpt-4o-mini/runs.jsonl` bằng
  verifier hiện tại: 0 lượt đổi kết quả (Huân đã kiểm).

## Kiểm verifier trên dữ liệu thật (đọc tay, Hoàng)
Mục tiêu là trả lời câu hỏi trong rubric: verifier có thật sự nói được đúng sai trên output của
model thật, chứ không chỉ trên các ca lừa do nhóm tự viết?

**21 lượt FAIL không phải lỗi SQL** (`wrong_rows` 18, `wrong_rows_hidden` 2, `wrong_columns` 1):
đã đọc từng câu SQL, so với ref và câu hỏi.

| Nhóm lỗi của model | Lượt | Task | Verifier chấm |
|---|---:|---|---|
| So với trung bình **từng dòng đơn hàng** thay vì trung bình **từng khách** | 6 | h_above_avg (00002, 00005, 00023, 00026) | Đúng (sai thật) |
| Chia doanh thu cho 1000 dù đề nói đơn vị đã là nghìn đồng | 5 | m_cat_revenue (00001, 00004) | Đúng theo đề, nhưng đề dễ gây hiểu sai |
| `INNER JOIN don_hang` nên chỉ đếm khách đã mua | 4 | m_city_count (00010, 00025) | Đúng (sai thật) |
| `JOIN don_hang` khi đếm sản phẩm, nên đếm số dòng đơn hàng | 2 | e_count_cat (00003) | Đúng (sai thật) |
| Thêm `danh_muc = 'Gia dụng'` mà đề không yêu cầu | 2 | m_buyers_of (00022) | **Ca biên** (xem dưới) |
| `gia > 966000` (quên đơn vị nghìn đồng) | 1 | e_price (00015) | Đúng (sai thật) |
| Trả thêm cột `id` (đề yêu cầu 2 cột) | 1 | h_topk (00029) | Đúng (sai thật) |
| **Tổng** | **21** | | 19 đúng · 2 ca biên · 0 chấm nhầm rõ ràng |

**Ca biên sql-00022:** điều kiện thêm vào là thừa nhưng đúng trên DB model được xem, nên PASS trên
DB nhìn thấy và FAIL trên DB ẩn. Nhóm giữ FAIL vì không muốn đưa vào dataset những câu SQL dựa vào
điều kiện mà đề không nói. Đổi lại, nếu coi tên sản phẩm luôn đi kèm đúng một danh mục thì đây là
false negative do DB ẩn sinh lại danh mục. Muốn sửa: DB ẩn giữ cặp tên sản phẩm–danh mục theo
`PRODUCTS` và thay vào đó đổi tập sản phẩm. Nhóm chưa làm vì sửa sẽ đổi kết quả chấm của dataset
đã sinh.

**28 lượt `sql_error`** là lỗi SQLite báo trên chính câu SQL của model: cột không tồn tại, hàm của
MySQL (`DATE_FORMAT`, `FORMAT_DATE`, `EXTRACT`), alias tiếng Việt có dấu cách. Đã đọc 8 ca
`syntax error`: cả 8 đều là lỗi thật, không phải do verifier tách SQL sai khỏi khối ```.

**PASS:** đã đọc 20/71 lượt PASS ở medium/hard (trừ m_cat_qty và m_orders_in_city vì quá đơn giản):
cả 20 đều đúng ngữ nghĩa. Chưa đọc hết 71 lượt.

## Hiệu chỉnh độ khó
Lệnh `python -m env.difficulty data/runs.jsonl` tính lại từ file và lưu vào
[difficulty.md](difficulty.md). Tổng theo level khớp với `data/stats.md`: easy 36/40, medium 24/40,
hard 11/40. Script cũng kiểm tra câu hỏi trong dataset trùng với env hiện tại (0 lệch).

| Template | p (qwen2.5:1.5b) | Nhận xét |
|---|---:|---|
| e_cat_sorted, e_city, e_year, m_cat_qty, m_orders_in_city | 1.000 | Luôn PASS → không có tín hiệu cho DPO/RL |
| h_above_avg | 0.000 (4 task) | Luôn FAIL, ref vẫn PASS → model không giải được |
| h_monthly | 0.000 (2 task) | Luôn FAIL; 7/8 lượt dùng hàm ngày không có trong SQLite (`DATE_FORMAT`, `FORMAT_DATE`, `EXTRACT`) |
| e_count_cat, m_buyers_of, m_cat_revenue, m_city_count, h_topk, h_unsold, e_price | 0.125–0.917 | Có cả PASS lẫn FAIL |

So sánh: gpt-4o-mini đạt easy 1.000 · medium 1.000 · hard 0.875 trên cùng 30 task, nên với model
mạnh thì env này quá dễ.

**Quyết định: đóng băng env, không sửa `TEMPLATES` sau khi đã sinh dataset.** Lý do: `reset(seed)`
quyết định task. Sửa template thì `python -m gen.run` không còn tái tạo được dataset và số liệu đã
nộp, mà máy hiện tại không có Ollama để chạy lại với env mới. Đề xuất cho bản sau (chưa làm, chưa đo):
1. Bỏ hoặc làm khó thêm 5 template luôn PASS (vd thêm điều kiện thứ hai, thêm sắp xếp).
2. `h_above_avg`: ghi rõ trong đề "trung bình của tổng chi tiêu mỗi khách".
   `h_monthly`: nhắc "SQLite, dùng strftime".
3. `m_cat_revenue`: đổi thành "giữ nguyên đơn vị nghìn đồng, không quy đổi".
4. Sinh độ khó theo từng task: chạy thử k lượt, chỉ giữ task có 0 < p < 1.
