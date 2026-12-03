# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `DoanVanHiep` (nhóm một người)
- Lớp: `L3A`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): repo này, xem [README.md](README.md)
- Task nhóm chọn: Text-to-SQL trên một DB SQLite cửa hàng nhỏ sinh từ seed. Model (qwen2.5:3b qua Ollama) viết một câu `SELECT`; verifier chạy câu đó trên DB hiện ra và 5 DB ẩn, so với đáp án.

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Doan Van Hiep | 2A202603565 | Environment, verifier, dataset, README |
|   2 |           |      |     |
|   3 |           |      |     |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## DoanVanHiep-2A202603565

### Phần việc phụ trách

Cả hai phần (làm một mình).
- Phần 1: [`sqlenv/db.py`](sqlenv/db.py), [`sqlenv/tasks.py`](sqlenv/tasks.py), [`sqlenv/env.py`](sqlenv/env.py), [`sqlenv/verifier.py`](sqlenv/verifier.py), [`check_reference.py`](check_reference.py), [`redteam.py`](redteam.py).
- Phần 2: [`generate.py`](generate.py), [`filter.py`](filter.py), [`audit.py`](audit.py), thư mục [`data/`](data/).

### Đóng góp cụ thể

- **Task:** 10 mẫu câu hỏi SQL (đếm, lọc + sắp xếp, JOIN 3–4 bảng, GROUP BY/HAVING, anti-join, top-k có tie-break). Mỗi mẫu có hai lời giải độc lập: SQL gold và Python thuần. Hai lời giải khớp nhau trên 6000/6000 DB.
- **Verifier** kiểm: đúng một câu SELECT/WITH; chạy read-only (authorizer + `query_only`); giới hạn lệnh VM và số dòng; đúng số cột; đúng tập dòng, đúng thứ tự nếu đề yêu cầu; khớp trên DB hiện ra và 5 DB ẩn, mỗi DB chạy hai lần (id gốc và id đánh số ngược).
- **Thử lừa:** 17 ca. v1 bị lách ở 7 ca: chép cứng đáp án, task có đáp án rỗng, sai thứ tự, thiếu tie-break, hai khối đáp án, `random()` đúng 10/20 lần, và `DELETE` làm hỏng DB khiến lượt đúng sau đó bị FAIL. v1 còn tạo được file ngoài bằng `ATTACH` và bị treo với CTE vô hạn. v2 chặn cả 17 ca. Bộ câu sai held-out: v1 lọt 224/1000, v2 lọt 2/1000. Chi tiết trong README.
- **Dataset:** sinh 600 lượt (100 task × 6, qwen2.5:3b). 389 lượt PASS, giữ 182 sau khi bỏ 207 lượt trùng. Loại 211 lượt (`sql_error` 145, `wrong_result` 66), có 37 cặp DPO. Audit: 0/182 mẫu giữ bị lệch trên 40 DB mới. Số liệu nằm trong [`data/stats.json`](data/stats.json).
- **AI coding assistant:** code và README được viết cùng Claude Code (Claude Opus 5.5).

### Bằng chứng

```
python check_reference.py   # gold vs Python, câu đúng viết khác, câu sai lọt qua
python redteam.py           # 17 ca thử lừa, v1 vs v2
python filter.py            # chấm lại data/rollouts.jsonl -> kept / rejected / pairs / stats
python audit.py             # chạy lại mẫu giữ trên 40 DB mới
```
Phần chưa làm: chưa có người chấm tay [`data/audit_sample.md`](data/audit_sample.md).
