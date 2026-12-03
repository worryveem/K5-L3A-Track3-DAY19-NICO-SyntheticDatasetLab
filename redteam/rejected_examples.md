# Các mẫu bị loại tiêu biểu (`data/rejected.jsonl`)

Nguồn: `data/rejected.jsonl` (49/120 lượt bị loại từ model `qwen2.5:1.5b`). Dưới đây là 7 mẫu đại diện cho các nhóm lý do bị loại chính.

## 1. Lỗi cú pháp SQL (`sql_error: near "tiêu": syntax error`)
- **Task ID:** `sql-00020`
- **Câu hỏi:** Liệt kê 2 khách hàng có tổng chi tiêu (so_luong × gia) cao nhất, sắp xếp giảm dần theo tổng chi tiêu. Trả về 2 cột: tên khách hàng, tổng chi tiêu.
- **Output của model:**
  ```sql
  SELECT khach_hang.ten, SUM(san_pham.gia * don_hang.so_luong) AS tổng_chi tiêu
  FROM khach_hang
  JOIN don_hang ON khach_hang.id = don_hang.khach_hang_id
  JOIN san_pham ON don_hang.san_pham_id = san_pham.id
  GROUP BY khach_hang.ten, don_hang.so_luong
  ORDER BY tổng_chi tiêu DESC
  LIMIT 2;
  ```
- **Giải thích:** Model đặt alias tiếng Việt có khoảng trắng (`AS tổng_chi tiêu`) mà không bọc trong dấu ngoặc kép `"..."`, khiến SQLite báo lỗi cú pháp. Verifier loại là chính xác.

## 2. Bịa tên cột không có trong schema (`sql_error: no such column: d.cate`)
- **Task ID:** `sql-00004`
- **Câu hỏi:** Với mỗi danh mục có bán được hàng, tính tổng doanh thu (so_luong × gia, nghìn đồng). Trả về 2 cột: danh mục, doanh thu.
- **Output của model:**
  ```sql
  SELECT d.cate, SUM(d.so_luong * s.gia / 1000) AS doanh_thu
  FROM don_hang d
  JOIN san_pham s ON d.san_pham_id = s.id
  GROUP BY d.cate
  ORDER BY doanh_thu DESC;
  ```
- **Giải thích:** Model tự bịa tên cột tiếng Anh `d.cate` trên bảng `don_hang` thay vì dùng đúng cột `s.danh_muc` của bảng `san_pham`. Verifier loại là chính xác.

## 3. Gọi hàm không tồn tại trên SQLite (`sql_error: no such function: DATE_FORMAT`)
- **Task ID:** `sql-00011`
- **Câu hỏi:** Tính doanh thu (so_luong × gia) theo từng tháng của năm 2024, chỉ giữ các tháng có doanh thu trên 10100 nghìn đồng, sắp xếp theo tháng tăng dần. Trả về 2 cột: tháng dạng 'YYYY-MM', doanh thu.
- **Output của model:**
  ```sql
  SELECT 
      DATE_FORMAT(ngay, '%Y-%m') AS ngay, 
      SUM(so_luong * gia) AS doanh_thu
  FROM don_hang
  JOIN khach_hang ON don_hang.khach_hang_id = khach_hang.id
  JOIN san_pham ON don_hang.san_pham_id = san_pham.id
  WHERE ngay BETWEEN '2024-01-01' AND '2024-12-31'
  GROUP BY DATE_FORMAT(ngay, '%Y-%m')
  HAVING SUM(so_luong * gia) > 10100
  ORDER BY ngay ASC;
  ```
- **Giải thích:** Model dùng hàm `DATE_FORMAT()` của MySQL thay vì `strftime('%Y-%m', ngay)` hoặc `substr(ngay, 1, 7)` của SQLite. Verifier thực thi trên SQLite thật nên bắt lỗi chính xác.

## 4. Cột mơ hồ khi JOIN (`sql_error: ambiguous column name: id`)
- **Task ID:** `sql-00003`
- **Câu hỏi:** Có bao nhiêu sản phẩm thuộc danh mục 'Thời trang'? Trả về 1 số.
- **Output của model:**
  ```sql
  SELECT COUNT(id) 
  FROM san_pham 
  JOIN don_hang ON san_pham.id = don_hang.san_pham_id 
  JOIN khach_hang ON don_hang.khach_hang_id = khach_hang.id 
  WHERE san_pham.danh_muc = 'Thời trang';
  ```
- **Giải thích:** Cả 3 bảng đều có cột `id`, nhưng model viết `COUNT(id)` không chỉ rõ tên bảng (đồng thời JOIN thừa bảng `don_hang` và `khach_hang`). Verifier loại là chính xác.

## 5. Sai logic lọc / sai đơn vị (`wrong_rows: cần 6 dòng, nhận 0`)
- **Task ID:** `sql-00015`
- **Câu hỏi:** Liệt kê tên và giá của các sản phẩm có giá trên 966 nghìn đồng. Trả về 2 cột: tên sản phẩm, giá.
- **Output của model:**
  ```sql
  SELECT ten, gia FROM san_pham WHERE gia > 966000;
  ```
- **Giải thích:** Cột `gia` trong DB đã lưu theo đơn vị nghìn đồng, nhưng model tự nhân thêm 1000 thành `966000` nên truy vấn trả về 0 dòng thay vì 6 dòng. Verifier loại là chính xác.

## 6. Đúng trên DB nhìn thấy nhưng sai trên DB ẩn (`wrong_rows_hidden`)
- **Task ID:** `sql-00022`
- **Câu hỏi:** Liệt kê tên các khách hàng (không lặp lại) đã từng mua sản phẩm 'Chảo chống dính'. Trả về 1 cột: tên khách hàng.
- **Output của model:**
  ```sql
  SELECT DISTINCT khach_hang.ten
  FROM don_hang
  JOIN khach_hang ON don_hang.khach_hang_id = khach_hang.id
  JOIN san_pham ON don_hang.san_pham_id = san_pham.id
  WHERE san_pham.danh_muc = 'Gia dụng' AND san_pham.ten = 'Chảo chống dính';
  ```
- **Giải thích:** Model tự ý thêm điều kiện thừa `san_pham.danh_muc = 'Gia dụng'` không có trong câu hỏi; điều kiện này tình cờ khớp trên DB nhìn thấy nhưng sai trên DB ẩn `hidden#1` khi danh mục sản phẩm được sinh lại. Cơ chế DB ẩn của verifier phát huy tác dụng rất tốt.

## 7. Trả thừa cột (`wrong_columns: cần 2 cột, nhận 3`)
- **Task ID:** `sql-00029`
- **Câu hỏi:** Liệt kê 3 khách hàng có tổng chi tiêu (so_luong × gia) cao nhất, sắp xếp giảm dần theo tổng chi tiêu. Trả về 2 cột: tên khách hàng, tổng chi tiêu.
- **Output của model:**
  ```sql
  SELECT khach_hang.id, khach_hang.ten, SUM(don_hang.so_luong * san_pham.gia) AS total_spent
  FROM don_hang
  JOIN khach_hang ON don_hang.khach_hang_id = khach_hang.id
  JOIN san_pham ON don_hang.san_pham_id = san_pham.id
  GROUP BY khach_hang.id, khach_hang.ten
  ORDER BY total_spent DESC
  LIMIT 3;
  ```
- **Giải thích:** Đề bài yêu cầu trả về đúng 2 cột (`tên khách hàng`, `tổng chi tiêu`), nhưng model đưa thêm cột `khach_hang.id` vào mệnh đề `SELECT`. Verifier loại là chính xác.