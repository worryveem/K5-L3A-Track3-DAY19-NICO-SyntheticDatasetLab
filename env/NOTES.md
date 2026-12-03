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
- **Độ khó chưa được hiệu chỉnh:** pass rate *p* theo level phụ thuộc model Huân chạy, chưa đo.
  Nếu *p* lệch khỏi khoảng 0.3–0.7 thì chỉnh bằng cách đổi template trong `TEMPLATES`.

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
