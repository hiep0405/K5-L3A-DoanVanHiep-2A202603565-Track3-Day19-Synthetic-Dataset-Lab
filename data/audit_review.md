# Đọc lại 30 mẫu audit (AI, không phải người chấm)

Người đọc: Claude (AI coding assistant), không phải người. Mẫu là đúng 30 dòng trong
[`audit_sample.md`](audit_sample.md) (`random.Random(19)`, 15 giữ + 15 bị verifier loại), lấy từ dataset cuối.
Cột "Người chấm" trong `audit_sample.md` vẫn để trống cho người.

**Đồng ý với verdict của verifier: 30/30.** Ghi chú:
- 3 mẫu FAIL `missing_order_by` có tập dòng đúng. Chúng FAIL vì quy ước "đề bảo sắp xếp thì phải có ORDER BY"; một người chấm dễ dãi hơn có thể cho PASS.
- Mẫu `89-5`: FAIL đúng, nhưng mã lỗi không phải lỗi sâu nhất (verifier kiểm ORDER BY trước khi chạy SQL).
- Lượt đọc trước, trên dataset khi verifier chưa có hai lần vá cuối, đã tìm ra hai lỗi và cả hai đã được vá: 24 mẫu giữ không có ORDER BY, và 1 mẫu không làm tròn mà vẫn PASS (xem README).

| # | id | template | verifier | đồng ý? | ghi chú |
|--:|--|--|--|--|--|
| 1 | 7-0 | big_spenders | PASS | có | Đúng: lọc paid, tổng theo khách, HAVING > ngưỡng, sắp đủ hai khoá. |
| 2 | 82-4 | revenue_year | PASS | có | Đúng: lọc năm bằng IN (subquery); JOIN customers thừa nhưng vô hại. |
| 3 | 20-0 | count_city | PASS | có | Đúng. |
| 4 | 82-0 | revenue_year | PASS | có | Đúng. |
| 5 | 31-1 | products_by_price | PASS | có | Đúng. |
| 6 | 65-0 | never_ordered | PASS | có | Đúng. |
| 7 | 57-5 | big_spenders | PASS | có | Đúng. |
| 8 | 83-0 | top_customers | PASS | có | Đúng: điều kiện paid đặt trong ON, kết quả như WHERE. |
| 9 | 45-1 | never_ordered | PASS | có | Đúng. |
| 10 | 93-0 | top_customers | PASS | có | Đúng. |
| 11 | 23-4 | top_customers | PASS | có | Đúng. |
| 12 | 94-2 | never_paid | PASS | có | Đúng. |
| 13 | 42-0 | revenue_year | PASS | có | Đúng. |
| 14 | 17-5 | big_spenders | PASS | có | Đúng. |
| 15 | 70-0 | count_city | PASS | có | Đúng (COUNT DISTINCT id tương đương COUNT(*)). |
| 16 | 36-4 | avg_order_value_city | FAIL `sql_error` | có | Sai: orders không có cột quantity. |
| 17 | 99-2 | category_customers | FAIL `missing_order_by` | có (quy ước) | Tập dòng đúng nhưng không có ORDER BY; FAIL theo quy ước bắt buộc ORDER BY. |
| 18 | 28-5 | busiest_month | FAIL `sql_error` | có | Sai: DATE('2023-{:m}-01') vô nghĩa, sắp tăng dần, thừa ``` cuối. |
| 19 | 87-5 | big_spenders | FAIL `sql_error` | có | Sai: orders không có cột total. |
| 20 | 12-1 | revenue_year | FAIL `sql_error` | có | Sai: YEAR() là hàm MySQL. |
| 21 | 79-1 | category_customers | FAIL `missing_order_by` | có (quy ước) | Tập dòng đúng nhưng không có ORDER BY; FAIL theo quy ước. |
| 22 | 96-1 | avg_order_value_city | FAIL `sql_error` | có | Sai: order_items không có cột value. |
| 23 | 36-0 | avg_order_value_city | FAIL `sql_error` | có | Sai: order_items không có cột value. |
| 24 | 5-4 | never_ordered | FAIL `missing_order_by` | có (quy ước) | Tập dòng đúng (EXCEPT), không có ORDER BY; FAIL theo quy ước. |
| 25 | 58-4 | busiest_month | FAIL `sql_error` | có | Sai: LEFT() là hàm MySQL, và sắp tăng dần (ra tháng ít đơn nhất). |
| 26 | 66-1 | avg_order_value_city | FAIL `sql_error` | có | Sai: order_items không có cột value. |
| 27 | 22-1 | revenue_year | FAIL `sql_error` | có | Sai: price nằm ở products (T3), không ở orders (T1). |
| 28 | 89-5 | category_customers | FAIL `missing_order_by` | có | Sai, nhưng lý do sâu hơn mã báo: subquery lấy o.product_id (không tồn tại) và không có category. Verifier báo missing_order_by vì kiểm ORDER BY trước khi chạy. |
| 29 | 8-2 | busiest_month | FAIL `wrong_result` | có | Sai: sắp tăng dần nên ra tháng ít đơn nhất. |
| 30 | 97-1 | big_spenders | FAIL `sql_error` | có | Sai: orders không có cột quantity. |
