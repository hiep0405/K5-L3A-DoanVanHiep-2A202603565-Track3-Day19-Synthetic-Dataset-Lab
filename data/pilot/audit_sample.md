# Mẫu để chấm tay

15 mẫu giữ + 15 mẫu bị verifier loại, chọn ngẫu nhiên bằng `random.Random(19)`.
Điền cột **Người chấm** (Đúng/Sai) rồi đếm số ca đồng ý với verifier.

| # | id | template | verifier | lý do | SQL | Người chấm |
|--:|--|--|--|--|--|--|
| 1 | 1013-1 | top_customers | PASS |  | `SELECT c.name, COUNT(o.id) AS paid_orders FROM customers c JOIN orders o ON c.id = o.customer_id AND o.status = 'paid' GROUP BY c.id ORDER BY paid_orders DESC, c.name ASC LIMIT 2` | |
| 2 | 1000-3 | count_city | PASS |  | `SELECT COUNT(id) AS n_customers  FROM customers  WHERE city = 'Can Tho'` | |
| 3 | 1015-3 | never_ordered | PASS |  | `SELECT name FROM products WHERE id NOT IN (SELECT DISTINCT product_id FROM order_items) ORDER BY name` | |
| 4 | 1011-0 | products_by_price | PASS |  | `SELECT p.name, p.price FROM products AS p WHERE p.category = 'electronics' AND p.price > 82 ORDER BY p.price DESC, p.name ASC` | |
| 5 | 1001-1 | products_by_price | PASS |  | `SELECT p.name, p.price FROM products AS p JOIN (SELECT name, price FROM products WHERE category = 'sports' AND price > 104) AS filtered_products ON p.name = filtered_products.name ORDER BY p.price DESC, p.name ASC` | |
| 6 | 1015-1 | never_ordered | PASS |  | `SELECT name FROM products WHERE id NOT IN (SELECT product_id FROM order_items) ORDER BY name` | |
| 7 | 1003-0 | top_customers | PASS |  | `SELECT c.name, COUNT(o.id) AS paid_orders FROM customers c JOIN orders o ON c.id = o.customer_id AND o.status = 'paid' GROUP BY c.id ORDER BY paid_orders DESC, c.name ASC LIMIT 3` | |
| 8 | 1007-2 | big_spenders | PASS |  | `SELECT c.name, SUM(i.quantity * p.price) AS total_spent FROM customers c JOIN orders o ON c.id = o.customer_id JOIN order_items i ON o.id = i.order_id JOIN products p ON i.product_id = p.id WHERE o.status = 'paid' GROUP ` | |
| 9 | 1005-2 | never_ordered | PASS |  | `SELECT name FROM products WHERE id NOT IN (SELECT DISTINCT product_id FROM order_items) ORDER BY name ASC` | |
| 10 | 1014-0 | never_paid | PASS |  | `SELECT name FROM customers WHERE id NOT IN (SELECT DISTINCT customer_id FROM orders WHERE status = 'paid') ORDER BY name ASC` | |
| 11 | 1005-0 | never_ordered | PASS |  | `SELECT name FROM products WHERE id NOT IN (SELECT product_id FROM order_items) ORDER BY name ASC` | |
| 12 | 1002-0 | revenue_year | PASS |  | `SELECT SUM(quantity * p.price) AS revenue FROM order_items oi JOIN orders o ON oi.order_id = o.id JOIN products p ON oi.product_id = p.id WHERE o.status = 'paid' AND strftime('%Y', o.order_date) = '2024'` | |
| 13 | 1004-1 | never_paid | PASS |  | `SELECT name FROM customers WHERE id NOT IN (SELECT DISTINCT customer_id FROM orders WHERE status = 'paid') ORDER BY name` | |
| 14 | 1017-1 | big_spenders | PASS |  | `SELECT c.name, SUM(i.quantity * p.price) AS total_spent FROM customers c JOIN orders o ON c.id = o.customer_id JOIN order_items i ON o.id = i.order_id JOIN products p ON i.product_id = p.id WHERE o.status = 'paid' GROUP ` | |
| 15 | 1011-2 | products_by_price | PASS |  | `SELECT name, price FROM products WHERE category = 'electronics' AND price > 82 ORDER BY price DESC, name ASC` | |
| 16 | 1017-2 | big_spenders | FAIL | sql_error | `SELECT      c.name,      SUM(o.quantity * p.price) AS total_spent FROM      customers c JOIN      orders o ON c.id = o.customer_id JOIN      order_items oi ON o.id = oi.order_id JOIN      products p ON oi.product_id = p.` | |
| 17 | 1012-3 | revenue_year | FAIL | wrong_result | `SELECT SUM(OI.quantity * P.price) AS revenue FROM orders O JOIN order_items OI ON O.id = OI.order_id JOIN products P ON OI.product_id = P.id JOIN customers C ON O.customer_id = C.id WHERE O.status = 'paid' AND O.order_da` | |
| 18 | 1010-1 | count_city | FAIL | wrong_result_hidden | `SELECT SUM(CASE WHEN city = 'Hue' THEN 1 ELSE 0 END) AS n_customers FROM customers WHERE city = 'Hue'` | |
| 19 | 1006-3 | avg_order_value_city | FAIL | sql_error | `SELECT      c.city,     CAST(SUM(o.value) AS REAL) / COUNT(o.id) AS avg_order_value FROM      customers c JOIN      orders o ON c.id = o.customer_id JOIN      order_items oi ON o.id = oi.order_id JOIN      products p ON ` | |
| 20 | 1016-3 | avg_order_value_city | FAIL | sql_error | `SELECT c.city, CAST(SUM(oiv.value) AS REAL) / COUNT(o.id) AS avg_order_value FROM customers c JOIN orders o ON c.id = o.customer_id JOIN order_items oiv ON o.id = oiv.order_id WHERE o.status = 'paid' GROUP BY c.city HAVI` | |
| 21 | 1008-0 | busiest_month | FAIL | wrong_result | `SELECT strftime('%Y-%m', order_date) AS month, COUNT(*) AS n_orders FROM orders WHERE strftime('%Y', order_date) = '2024' GROUP BY strftime('%Y-%m', order_date) ORDER BY n_orders ASC, strftime('%Y-%m', order_date) ASC LI` | |
| 22 | 1018-1 | busiest_month | FAIL | sql_error | `SELECT LEFT(order_date, 7) AS month, COUNT(*) AS n_orders FROM orders WHERE order_date >= '2023-01-01' AND order_date < '2024-01-01' GROUP BY month ORDER BY n_orders ASC LIMIT 1` | |
| 23 | 1007-3 | big_spenders | FAIL | sql_error | `SELECT c.name, SUM(o.quantity * p.price) AS total_spent FROM customers c JOIN orders o ON c.id = o.customer_id JOIN order_items oi ON o.id = oi.order_id JOIN products p ON oi.product_id = p.id WHERE o.status = 'paid' GRO` | |
| 24 | 1001-3 | products_by_price | FAIL | sql_error | `SELECT p.name, p.price FROM products p JOIN categories c ON p.category_id = c.id WHERE c.name = 'sports' AND p.price > 104 ORDER BY p.price DESC, p.name ASC` | |
| 25 | 1012-1 | revenue_year | FAIL | sql_error | `SELECT SUM(quantity * p.price) AS revenue FROM order_items oi JOIN orders o ON oi.order_id = o.id JOIN products p ON oi.product_id = p.id JOIN customers c ON o.customer_id = c.id WHERE o.status = 'paid' AND YEAR(o.order_` | |
| 26 | 1012-2 | revenue_year | FAIL | sql_error | `SELECT SUM(quantity * p.price) AS revenue  FROM order_items oi  JOIN orders o ON oi.order_id = o.id  JOIN products p ON oi.product_id = p.id  WHERE o.status = 'paid' AND LEFT(o.order_date, 4) = '2023'` | |
| 27 | 1019-0 | category_customers | FAIL | missing_order_by | `SELECT p.category, COUNT(DISTINCT o.customer_id) AS n_customers FROM products p JOIN order_items oi ON p.id = oi.product_id JOIN orders o ON oi.order_id = o.id WHERE o.status = 'paid' GROUP BY p.category HAVING n_custome` | |
| 28 | 1002-3 | revenue_year | FAIL | wrong_result | `SELECT SUM(quantity * price) AS revenue FROM orders JOIN order_items ON orders.id = order_items.order_id JOIN products ON order_items.product_id = products.id WHERE orders.status = 'paid' AND orders.order_date LIKE '%-04` | |
| 29 | 1016-2 | avg_order_value_city | FAIL | sql_error | `SELECT      c.city,      CAST(SUM(oiv.value) AS REAL) / COUNT(DISTINCT o.id) AS avg_order_value FROM      customers c JOIN      orders o ON c.id = o.customer_id JOIN      order_items oiv ON o.id = oiv.order_id WHERE     ` | |
| 30 | 1006-0 | avg_order_value_city | FAIL | wrong_result | `SELECT c.city, CAST(SUM(oq.quantity * p.price) AS REAL) / COUNT(oq.order_id) AS avg_order_value FROM customers c JOIN orders o ON c.id = o.customer_id JOIN order_items oq ON o.id = oq.order_id JOIN products p ON oq.produ` | |
