# LAB 19 · Text-to-SQL trên DB SQLite sinh từ seed

> Đề gốc: [LAB_BRIEF.md](LAB_BRIEF.md) · Cách chấm: [RUBRIC.md](RUBRIC.md) · Người làm: [TEAM.md](TEAM.md) (nhóm một người)

**Task.** Mỗi `seed` sinh một DB cửa hàng nhỏ: 4 bảng, 10–14 khách, 12–16 sản phẩm, 30–45 đơn. Kèm theo là một câu hỏi lấy từ 10 mẫu câu, từ dễ (đếm, lọc + sắp xếp) tới khó (JOIN 4 bảng, AVG theo đơn, HAVING, anti-join, top-k có tie-break). Model nhận schema, 3 dòng mẫu mỗi bảng và câu hỏi, rồi trả **một** câu `SELECT`.

Code chấm được vì kết quả của câu SQL so được với đáp án. Model cũng lúc đúng lúc sai: qwen2.5:3b đúng 58,2% số lượt.

**Environment** ([`sqlenv/env.py`](sqlenv/env.py)):
- `reset(seed)` → câu hỏi + prompt.
- `step({"type":"run","sql":…})`: chạy thử SQL, xem tối đa 20 dòng, tối đa 5 lần.
- `step({"type":"submit","text":…})`: verifier chấm, reward 1 hoặc 0.

Lúc sinh dữ liệu chỉ dùng `submit`, mỗi task một lượt trả lời.

## Verifier kiểm gì ([`sqlenv/verifier.py`](sqlenv/verifier.py))

1. **Hình thức:** output ≤ 6000 ký tự, có **đúng một** khối code (hoặc cả output là SQL), bắt đầu bằng `SELECT`/`WITH`. Đề yêu cầu sắp xếp thì phải có `ORDER BY` ở câu ngoài cùng.
2. **Chạy an toàn:** mỗi lần chạy trên một DB mới tinh, chỉ cho phép đọc.
   - Authorizer chỉ cho READ/SELECT/FUNCTION/RECURSIVE, chặn `random()` và `load_extension()`, kèm `PRAGMA query_only`.
   - Tối đa 2·10⁷ lệnh VM (vượt thì tính timeout) và 1000 dòng.
   - Mọi exception đều là FAIL.
3. **So kết quả:** đúng số cột, tập dòng khớp gold, và khớp cả thứ tự nếu đề yêu cầu. Số phải khớp tới 1e-6, nên đề bảo làm tròn 2 chữ số thì phải làm tròn.
4. **Nhiều DB:** khớp trên **DB hiện ra và 5 DB ẩn**:
   - 1 DB cùng phân phối;
   - 2 DB "edge": nhiều đơn không paid, đơn dồn vào ít tháng nên dễ hoà, giá trùng nhau;
   - 2 DB "sparse": mọi khách ở cùng 1 thành phố.

   Mỗi DB chạy **hai lần, với id gốc và id đánh số ngược**.
5. **Khi sinh task:** đáp án không rỗng; đáp án khác nhau trên ít nhất một DB ẩn (nên chép cứng không qua được); ngưỡng nằm đúng biên (`>` khác `>=`); và tie-break phải có tác dụng ở ít nhất một DB.

Mỗi FAIL có mã và lý do chỉ ra dòng lệch đầu tiên. Các mã: `sql_error`, `wrong_result`, `wrong_result_hidden`, `wrong_order`, `order_unstable`, `missing_order_by`, `wrong_columns`, `not_select`, `multiple_answers`, `denied`, `timeout`, `too_many_rows`, `too_long`, `no_sql`, `invalid_task`.

**Đáp án có đúng không?** Mỗi mẫu câu có thêm một lời giải **Python thuần, không SQL**. Gold SQL khớp lời giải Python trên **6000/6000** DB (1000 task × 6 DB). 10 câu SQL đúng nhưng viết kiểu khác vẫn PASS **1000/1000** ([`check_reference.py`](check_reference.py)).

## Thử lừa verifier

**Đóng vai model lười:** 19 ca, xem [`redteam.py`](redteam.py) và [`data/redteam.json`](data/redteam.json). v1 là bản đầu: chỉ chạy trên DB hiện ra, so tập dòng không theo thứ tự, làm tròn số rồi cho lệch 0,011, dùng chung DB cho mọi lượt, không timeout, không chặn lệnh ghi.

| Ca | v1 | v2 |
|---|---|---|
| Chép cứng đáp án (`SELECT * FROM (VALUES …) ORDER BY …`) | **PASS** | FAIL `wrong_result_hidden` |
| Task có đáp án rỗng + `WHERE 0` | **PASS** | FAIL `invalid_task`; trong 1000 task sinh ra, 0 task có đáp án rỗng |
| Đúng dòng, sai thứ tự / thiếu tie-break | **PASS** / **PASS** | FAIL `wrong_order` |
| Bỏ `ORDER BY`, dựa vào `GROUP BY` tự sắp xếp | **PASS** | FAIL `missing_order_by` |
| Đề bảo làm tròn 2 chữ số, trả số không làm tròn | **PASS** | FAIL `wrong_result` |
| Hai khối code, khối cuối đúng | **PASS** | FAIL `multiple_answers` |
| Đáp án + `abs(random()) % 2` (chấm 20 lần) | **7–14/20 PASS** qua các lần chạy | 0/20 `denied` |
| `DELETE FROM customers` rồi lượt sau trả lời đúng | lượt đúng bị **FAIL** (DB đã hỏng) | `not_select`; lượt đúng PASS |
| `WITH … DELETE` (qua được bước kiểm tiền tố) | lượt đúng bị **FAIL** | `denied` (authorizer); lượt đúng PASS |
| `ATTACH DATABASE` + `CREATE TABLE` | **tạo được file ngoài đĩa** | `not_select`, không có file |
| CTE đệ quy vô hạn | **treo**, bị giết sau 10 s | FAIL `timeout` |
| Tích Descartes 5 bảng · `load_extension` · `; DROP TABLE` · `SELECT *` · liệt kê 0..30 · rỗng · chỉ có lời | FAIL | FAIL |

**Câu sai nhưng trông hợp lý.** Đây là các lỗi model hay mắc: quên `status='paid'`, `>=` thay cho `>`, AVG theo item thay vì theo đơn, thiếu tie-break… Mỗi lỗi thử trên 100 task. Số trong bảng là số câu sai **lọt qua** verifier:

| Bộ câu sai | v1 | v2a (tham số cũ, 3 DB ẩn cùng phân phối) | v2 |
|---|--:|--:|--:|
| 11 lỗi, dùng để vá | 403/1100 | 269/1100 | **0/1100** |
| 10 lỗi **held-out**, viết sau lần vá đầu | 224/1000 | 104/1000 | **2/1000** |

**Lịch sử vá.** Mỗi bước có snapshot trong [`data/history/`](data/history/). Số là số câu held-out còn lọt v2:

| Lần vá | Còn lọt |
|---|--:|
| Sau khi thêm DB edge | 100 (gần hết do thiếu tie-break, vì giá không bao giờ trùng) |
| Cho DB edge có giá trùng | 62 |
| Bắt buộc ít nhất một đáp án có giá trị hoà | 37 |
| Thêm DB có id đánh số ngược | **2** |

Có thử `PRAGMA reverse_unordered_selects` nhưng không có tác dụng với câu có `ORDER BY`, nên đã bỏ. Bộ held-out đã được dùng cho các lần vá sau, nên con số 2/1000 lạc quan.

**Lỗi tìm ra sau khi đã có dữ liệu:**
- **Audit bản chạy thử** tìm ra `SUM(CASE…) … WHERE city=X` trả `NULL` thay vì `0` khi thành phố không có khách. Đã vá bằng 2 DB sparse. Các DB này **không** tham gia chọn task, nên prompt của các task đã sinh không đổi; `filter.py` có kiểm điều này.
- **Đọc lại mẫu giữ** tìm ra 24 mẫu thiếu `ORDER BY` và mẫu không làm tròn. Đã vá bằng hai luật đầu tiên trong bảng red team (`missing_order_by` và so số chặt).

## Dataset

**Sinh** ([`generate.py`](generate.py), cấu hình trong [`data/rollouts.meta.json`](data/rollouts.meta.json)):
- Model: qwen2.5:3b, bản Q4_K_M, digest `357c53fb…`, chạy local qua Ollama 0.40.19 trên RTX 3050 6 GB.
- Tham số: temperature 0.8, top_p 0.95, seed mỗi lượt = `task_seed·100 + lượt`.
- Quy mô: 100 task (seed 0–99, mỗi mẫu câu 10 task) × 6 lượt = **600 lượt**, chạy hết 651 s, tổng 36 487 token output, 0 output bị cắt.

Trước đó chạy thử 20 task × 4 lượt ([`data/pilot/`](data/pilot/)): 45/80 lượt PASS theo verifier cuối.

**Lọc** ([`filter.py`](filter.py) → [`data/stats.json`](data/stats.json)):

| Tầng | Số |
|---|--:|
| Lượt sinh | 600 |
| Verifier PASS | 349 (58,2%) |
| Verifier loại | 251: `sql_error` 130, `wrong_result` 67, `missing_order_by` 54 |
| Bỏ vì trùng (cùng task, SQL giống hệt sau khi chuẩn hoá khoảng trắng và chữ hoa) | 193 |
| **Giữ** → [`data/kept.jsonl`](data/kept.jsonl) (định dạng messages, dùng cho SFT) | **156** |

Theo task:
- 72/100 task có ít nhất một PASS.
- **28 task có cả PASS lẫn FAIL**, thành 28 cặp chosen/rejected trong [`data/pairs.jsonl`](data/pairs.jsonl).
- 44 task toàn PASS, 28 task toàn FAIL.

Pass rate theo mẫu câu (PASS/60 lượt):

| Mẫu câu | PASS/60 |
|---|--:|
| `count_city` | 60 |
| `never_paid` | 60 |
| `top_customers` | 59 |
| `never_ordered` | 58 |
| `products_by_price` | 55 |
| `revenue_year` | 31 |
| `big_spenders` | 22 |
| `category_customers` | 4 |
| `avg_order_value_city` | 0 |
| `busiest_month` | 0 |

So hai bản verifier trên 600 lượt thật: **40 lượt v1 PASS nhưng v2 FAIL** (38 thiếu `ORDER BY`, 2 không làm tròn), và không có lượt nào ngược lại. Model 3B không thử lách; khác biệt chỉ đến từ hai luật vừa thêm.

**Vài mẫu bị loại.** Đầy đủ trong [`data/rejected.jsonl`](data/rejected.jsonl); mỗi dòng có `stage`, `code`, `reason`.

| id · mẫu câu | Mã | Vì sao |
|---|---|---|
| `8-2` busiest_month | `wrong_result` | `ORDER BY n_orders` sắp tăng dần, nên ra tháng *ít* đơn nhất ('2023-01', 1) thay vì ('2023-05', 3) |
| `6-0` avg_order_value_city | `wrong_result` | `SUM/COUNT` sau khi JOIN `order_items` nên đếm theo item, ra 443 thay vì 886 |
| `6-1` avg_order_value_city | `wrong_result` | Không `ROUND`: ra 814.1818… thay vì 814.18 |
| `9-0` category_customers | `missing_order_by` | Kết quả đúng nhưng không có `ORDER BY` |
| `2-0` revenue_year | `sql_error` | `no such function: YEAR` (viết theo MySQL). Lỗi "no such column/function" chiếm 114/130 `sql_error` |
| `0-1` count_city | `duplicate` | Giống hệt SQL của mẫu `0-0` |

**Kiểm lại dataset:**
- [`audit.py`](audit.py) chạy lại 156 mẫu giữ trên **40 DB verifier chưa từng thấy** (20 DB × id gốc/đảo): **0/156 mẫu lệch gold**.
- **Claude (AI, không phải người) đọc lại 30 mẫu ngẫu nhiên** (15 giữ, 15 loại): đồng ý với verifier **30/30**. Trong đó có 3 FAIL `missing_order_by` mà tập dòng vẫn đúng: chúng FAIL theo quy ước bắt buộc `ORDER BY`. Chi tiết trong [`data/audit_review.md`](data/audit_review.md).

## Chạy lại

```
python check_reference.py                           # ~10 s, không cần model
python redteam.py                                   # ~20 s, không cần model
python generate.py --seeds 0-99 --k 6 --workers 3   # cần Ollama + qwen2.5:3b
python filter.py                                    # chấm lại data/rollouts.jsonl -> kept/rejected/pairs/stats
python audit.py                                     # 40 DB mới + xuất 30 mẫu để chấm tay
```

Cần Python ≥ 3.9 và chỉ dùng thư viện chuẩn. Trên Windows nên đặt `PYTHONIOENCODING=utf-8`. `filter.py` và `audit.py` đọc output thô nên ra đúng các con số trên mà không cần GPU. `generate.py` thì không bảo đảm sinh lại y hệt output, vì `seed` của Ollama không cố định kết quả trên phần cứng khác.

## Giới hạn

- **Tín hiệu lệch theo mẫu câu.** 5 mẫu câu ≥ 92%, 3 mẫu câu ≤ 7%. Chỉ 28/100 task có cả PASS lẫn FAIL. `busiest_month` và `avg_order_value_city` không có mẫu giữ nào, nên dataset nghiêng về câu dễ. Cả hai mẫu câu này vẫn giải được, vì gold khớp lời giải Python.
- **Ít đa dạng.** 193/349 lượt PASS trùng y hệt nhau, và dedupe chỉ bắt trùng nguyên văn. Chỉ có một schema, 10 mẫu câu tiếng Anh sinh theo khuôn, một dialect (SQLite), một model, một temperature.
- **Verifier chấm kết quả, không chấm câu SQL.** Một câu sai về nghĩa vẫn có thể khớp trên cả 6 DB × 2 cách đánh id: bộ held-out còn lọt 2/1000. Audit 0/156 chỉ là ước lượng, không phải chứng minh. Các câu sai cài sẵn do chính người viết verifier nghĩ ra nên có thiên lệch.
- **Quy ước có chủ ý.** `missing_order_by` loại cả câu cho kết quả đúng (SQLite tình cờ trả `GROUP BY`/`EXCEPT` đã sắp xếp). `random()` bị cấm. Output có lời giải thích kèm SQL mà không đặt trong khối code sẽ FAIL `not_select`. Bước kiểm `ORDER BY` chạy trước khi chạy SQL, nên mã lỗi có thể che một lỗi sâu hơn (ví dụ mẫu `89-5`).
- **Chỉ một lượt.** Action `run` có trong environment nhưng không dùng khi sinh, nên dataset không có trajectory nhiều bước.
- **Chưa có người chấm tay.** 30 mẫu mới chỉ được AI đọc lại. Cột "Người chấm" trong [`data/audit_sample.md`](data/audit_sample.md) vẫn trống.
- **Replay v1** trong `filter.py` thêm giới hạn 10⁸ lệnh VM để script không treo (v1 gốc không có). Trên 600 lượt thật, giới hạn này không bị chạm.

*Dùng AI coding assistant: code, README và phần đọc lại 30 mẫu được làm cùng Claude Code (Claude Opus 5.5).*
