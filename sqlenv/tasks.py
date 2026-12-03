"""Mẫu câu hỏi (template). Mỗi template có hai lời giải độc lập:
- `gold`: câu SQL tham chiếu, verifier dùng kết quả của nó làm đáp án.
- `reference`: code Python thuần, không dùng SQL. check_reference.py so hai cái này với nhau.
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from .db import CATEGORIES, CITIES, YEARS, Data, build_db, gen_data

Rows = List[Tuple]


@dataclass
class Template:
    name: str
    difficulty: str
    columns: List[str]
    ordered: bool                     # True: thứ tự dòng là một phần của đáp án
    question: str
    gold: str
    sample_params: Callable[[random.Random, Data, bool], dict]  # (rng, data, hardened)
    reference: Callable[[Data, dict], Rows]
    require: Optional[Callable[["Task"], bool]] = None  # điều kiện thêm khi hardened


# ---------- helpers cho lời giải Python ----------

def _paid_orders(d: Data):
    return [o for o in d["orders"] if o[3] == "paid"]


def _order_value(d: Data) -> Dict[int, int]:
    price = {p[0]: p[3] for p in d["products"]}
    v: Dict[int, int] = defaultdict(int)
    for oid, pid, q in d["order_items"]:
        v[oid] += q * price[pid]
    return v


def _cust_name(d: Data) -> Dict[int, str]:
    return {c[0]: c[1] for c in d["customers"]}


def _paid_spend(d: Data) -> Dict[int, int]:
    val = _order_value(d)
    s: Dict[int, int] = defaultdict(int)
    for o in _paid_orders(d):
        s[o[1]] += val[o[0]]
    return s


# ---------- templates ----------

def _ref_count_city(d, p):
    return [(sum(1 for c in d["customers"] if c[2] == p["city"]),)]


def _ref_products(d, p):
    rows = [(x[1], x[3]) for x in d["products"] if x[2] == p["cat"] and x[3] > p["price"]]
    return sorted(rows, key=lambda r: (-r[1], r[0]))


def _par_products(rng, d, hardened):
    def prices_of(c):
        return sorted({x[3] for x in d["products"] if x[2] == c})
    if hardened:
        # Ngưỡng = đúng giá của một sản phẩm (không phải giá cao nhất): '>' và '>=' cho kết quả khác.
        cats = [c for c in CATEGORIES if len(prices_of(c)) >= 2]
        if cats:
            cat = rng.choice(cats)
            return {"cat": cat, "price": rng.choice(prices_of(cat)[:-1])}
    cat = rng.choice(CATEGORIES)
    prices = prices_of(cat)
    top = max(prices) if prices else 5
    return {"cat": cat, "price": 5 * rng.randint(0, max(0, (top - 1) // 5))}


def _ref_revenue(d, p):
    val = _order_value(d)
    tot = [val[o[0]] for o in _paid_orders(d) if o[2][:4] == str(p["year"])]
    return [(sum(tot) if tot else None,)]


def _ref_top_customers(d, p):
    names = _cust_name(d)
    cnt = Counter(o[1] for o in _paid_orders(d))
    rows = sorted(((names[c], n) for c, n in cnt.items()), key=lambda r: (-r[1], r[0]))
    return rows[: p["k"]]


def _ref_never_paid(d, p):
    paid = {o[1] for o in _paid_orders(d)}
    return sorted((c[1],) for c in d["customers"] if c[0] not in paid)


def _ref_never_ordered(d, p):
    sold = {i[1] for i in d["order_items"]}
    return sorted((x[1],) for x in d["products"] if x[0] not in sold)


def _round2(x: float) -> float:
    """Làm tròn 2 chữ số kiểu half-up như ROUND của SQLite (round() của Python làm tròn về chẵn)."""
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _ref_avg_city(d, p):
    val = _order_value(d)
    city = {c[0]: c[2] for c in d["customers"]}
    per: Dict[str, List[int]] = defaultdict(list)
    for o in _paid_orders(d):
        per[city[o[1]]].append(val[o[0]])
    return [(c, _round2(sum(v) / len(v))) for c, v in sorted(per.items())]


def _ref_big_spenders(d, p):
    names = _cust_name(d)
    rows = [(names[c], s) for c, s in _paid_spend(d).items() if s > p["t"]]
    return sorted(rows, key=lambda r: (-r[1], r[0]))


def _par_big_spenders(rng, d, hardened):
    totals = sorted(_paid_spend(d).values())
    if len(totals) < 2:
        return {"t": 0}
    pick = totals[rng.randint(0, len(totals) - 2)]  # chừa ít nhất một người vượt ngưỡng
    # hardened: ngưỡng = đúng tổng chi của một khách, để '>' và '>=' khác nhau.
    return {"t": pick if hardened else 50 * (pick // 50)}


def _ref_busiest_month(d, p):
    cnt = Counter(o[2][:7] for o in d["orders"] if o[2][:4] == str(p["year"]))
    if not cnt:
        return []
    m = sorted(cnt.items(), key=lambda r: (-r[1], r[0]))[0]
    return [m]


def _gold_has_tie(col: int):
    """Ít nhất một DB có đáp án chứa hai dòng trùng giá trị ở cột `col`, để tie-break có tác dụng."""
    def check(task) -> bool:
        for rows in [task.gold_visible] + task.gold_hidden[:N_SELECT]:
            vals = [r[col] for r in rows]
            if len(vals) != len(set(vals)):
                return True
        return False
    return check


def _busiest_tie(task) -> bool:
    """Ít nhất một DB có hai tháng hoà nhau ở vị trí cao nhất, để tie-break có tác dụng."""
    for seed, prof in [(task.db_seed, "normal")] + task.hidden_dbs()[:N_SELECT]:
        d = gen_data(seed, prof)
        cnt = Counter(o[2][:7] for o in d["orders"] if o[2][:4] == str(task.params["year"]))
        top = sorted(cnt.values(), reverse=True)
        if len(top) >= 2 and top[0] == top[1]:
            return True
    return False


def _ref_cat_customers(d, p):
    cat = {x[0]: x[2] for x in d["products"]}
    paid = {o[0]: o[1] for o in _paid_orders(d)}
    who: Dict[str, set] = defaultdict(set)
    for oid, pid, _ in d["order_items"]:
        if oid in paid:
            who[cat[pid]].add(paid[oid])
    return [(c, len(s)) for c, s in sorted(who.items())]


_JOIN = ("orders o JOIN order_items oi ON oi.order_id = o.id "
         "JOIN products p ON p.id = oi.product_id")

TEMPLATES: List[Template] = [
    Template(
        "count_city", "easy", ["n_customers"], False,
        "How many customers live in {city}?",
        "SELECT COUNT(*) FROM customers WHERE city = '{city}'",
        lambda rng, d, h: {"city": rng.choice(CITIES)}, _ref_count_city),
    Template(
        "products_by_price", "easy", ["name", "price"], True,
        "List the products in category '{cat}' whose price is greater than {price}. "
        "Sort by price descending, then by name ascending.",
        "SELECT name, price FROM products WHERE category = '{cat}' AND price > {price} "
        "ORDER BY price DESC, name ASC",
        _par_products, _ref_products, _gold_has_tie(1)),
    Template(
        "revenue_year", "medium", ["revenue"], False,
        "What is the total revenue of paid orders placed in {year}? "
        "Revenue is the sum of quantity * price over the order items.",
        "SELECT SUM(oi.quantity * p.price) FROM " + _JOIN +
        " WHERE o.status = 'paid' AND substr(o.order_date, 1, 4) = '{year}'",
        lambda rng, d, h: {"year": rng.choice(YEARS)}, _ref_revenue),
    Template(
        "top_customers", "medium", ["name", "paid_orders"], True,
        "Find the top {k} customers by number of paid orders. Return each customer's name and "
        "their number of paid orders, sorted by that number descending, then by name ascending.",
        "SELECT c.name, COUNT(*) AS n FROM customers c JOIN orders o ON o.customer_id = c.id "
        "WHERE o.status = 'paid' GROUP BY c.id ORDER BY n DESC, c.name ASC LIMIT {k}",
        lambda rng, d, h: {"k": rng.randint(2, 4)}, _ref_top_customers, _gold_has_tie(1)),
    Template(
        "never_paid", "medium", ["name"], True,
        "List the names of customers who have no paid order (they may have pending or "
        "cancelled orders, or no orders at all), sorted alphabetically.",
        "SELECT name FROM customers WHERE id NOT IN "
        "(SELECT customer_id FROM orders WHERE status = 'paid') ORDER BY name",
        lambda rng, d, h: {}, _ref_never_paid),
    Template(
        "never_ordered", "easy", ["name"], True,
        "List the names of products that never appear in any order, sorted alphabetically.",
        "SELECT name FROM products WHERE id NOT IN (SELECT product_id FROM order_items) "
        "ORDER BY name",
        lambda rng, d, h: {}, _ref_never_ordered),
    Template(
        "avg_order_value_city", "hard", ["city", "avg_order_value"], True,
        "For each city, compute the average value of paid orders placed by customers from that "
        "city. The value of an order is the sum of quantity * price over its items. Return the "
        "city and the average rounded to 2 decimals, sorted by city. Only include cities with "
        "at least one paid order.",
        "SELECT c.city, ROUND(AVG(t.v), 2) FROM (SELECT o.id, o.customer_id, "
        "SUM(oi.quantity * p.price) AS v FROM " + _JOIN + " WHERE o.status = 'paid' "
        "GROUP BY o.id) t JOIN customers c ON c.id = t.customer_id GROUP BY c.city ORDER BY c.city",
        lambda rng, d, h: {}, _ref_avg_city),
    Template(
        "big_spenders", "hard", ["name", "total_spent"], True,
        "List the customers whose total spending on paid orders is greater than {t}. Spending is "
        "the sum of quantity * price over the items of their paid orders. Return the name and the "
        "total, sorted by total descending, then by name ascending.",
        "SELECT c.name, SUM(oi.quantity * p.price) AS total FROM " + _JOIN +
        " JOIN customers c ON c.id = o.customer_id WHERE o.status = 'paid' "
        "GROUP BY c.id HAVING total > {t} ORDER BY total DESC, c.name ASC",
        _par_big_spenders, _ref_big_spenders),
    Template(
        "busiest_month", "medium", ["month", "n_orders"], False,
        "In {year}, which month had the most orders (any status)? Return the month as "
        "'YYYY-MM' and the number of orders. If several months tie, return only the earliest.",
        "SELECT substr(order_date, 1, 7) AS m, COUNT(*) AS n FROM orders "
        "WHERE substr(order_date, 1, 4) = '{year}' GROUP BY m ORDER BY n DESC, m ASC LIMIT 1",
        lambda rng, d, h: {"year": rng.choice(YEARS)}, _ref_busiest_month, _busiest_tie),
    Template(
        "category_customers", "medium", ["category", "n_customers"], True,
        "For each product category, count the distinct customers who bought at least one "
        "product of that category in a paid order. Return the category and the count, sorted by "
        "category. Only include categories with at least one such customer.",
        "SELECT p.category, COUNT(DISTINCT o.customer_id) FROM " + _JOIN +
        " WHERE o.status = 'paid' GROUP BY p.category ORDER BY p.category",
        lambda rng, d, h: {}, _ref_cat_customers),
]
BY_NAME = {t.name: t for t in TEMPLATES}

# DB ẩn của v2: 1 cùng phân phối + 2 "edge" + 2 "sparse".
# Chỉ N_SELECT DB đầu tham gia chọn tham số task. DB "sparse" được thêm sau khi audit bản chạy thử
# tìm ra lỗi SUM/COUNT trên thành phố không có khách; chúng không tham gia chọn task để các task
# (và prompt) đã sinh không đổi.
# hardened=False (chỉ để tái hiện lịch sử red team): 3 DB cùng phân phối, tham số kiểu cũ.
HIDDEN_PROFILES = ["normal", "edge", "edge", "sparse", "sparse"]
LEGACY_PROFILES = ["normal", "normal", "normal"]
N_HIDDEN = len(HIDDEN_PROFILES)
N_SELECT = 3


@dataclass
class Task:
    seed: int
    template: str
    difficulty: str
    params: dict
    question: str
    columns: List[str]
    ordered: bool
    gold_sql: str
    db_seed: int
    hidden_db_seeds: List[int]
    hidden_profiles: List[str]
    gold_visible: Rows = field(repr=False)
    gold_hidden: List[Rows] = field(repr=False)

    def hidden_dbs(self) -> List[Tuple[int, str]]:
        return list(zip(self.hidden_db_seeds, self.hidden_profiles))


def run_gold(sql: str, data: Data) -> Rows:
    conn = build_db(data)
    try:
        return [tuple(r) for r in conn.execute(sql).fetchall()]
    finally:
        conn.close()


def _trivial(rows: Rows) -> bool:
    return not rows or all(all(v is None for v in r) for r in rows)


def build_task(seed: int, template: str, params: dict, db_seed: Optional[int] = None,
               hidden: Optional[List[int]] = None,
               profiles: Optional[List[str]] = None) -> Task:
    """Dựng task từ tham số cho trước, không kiểm điều kiện. Dùng cho red team."""
    t = BY_NAME[template]
    db_seed = seed if db_seed is None else db_seed
    profiles = profiles if profiles is not None else HIDDEN_PROFILES
    hidden = hidden if hidden is not None else [1_000_000 + seed * 10 + j for j in range(len(profiles))]
    sql = t.gold.format(**params)
    return Task(seed, t.name, t.difficulty, params, t.question.format(**params), t.columns,
                t.ordered, sql, db_seed, hidden, list(profiles), run_gold(sql, gen_data(db_seed)),
                [run_gold(sql, gen_data(h, pr)) for h, pr in zip(hidden, profiles)])


def make_task(seed: int, hardened: bool = True) -> Task:
    """Task cho seed. Template = seed % 10. Chọn lại tham số tới khi:
    (1) đáp án trên DB hiện ra không rỗng; (2) đáp án khác nhau trên ít nhất một DB ẩn,
    để một câu trả lời chép cứng (hằng số) không thể khớp cả bốn DB."""
    t = TEMPLATES[seed % len(TEMPLATES)]
    profiles = HIDDEN_PROFILES if hardened else LEGACY_PROFILES
    for attempt in range(20):
        # Template không có tham số thì đổi DB hiện ra khi không đạt điều kiện.
        db_seed = seed if attempt == 0 else 5_000_000 + seed * 100 + attempt
        data = gen_data(db_seed)
        rng = random.Random(f"params-{seed}-{attempt}")
        for _ in range(30):
            task = build_task(seed, t.name, t.sample_params(rng, data, hardened),
                              db_seed=db_seed, profiles=profiles)
            if _trivial(task.gold_visible):
                continue
            if all(g == task.gold_visible for g in task.gold_hidden[:N_SELECT]):
                continue
            if hardened and t.require and not t.require(task):
                continue
            return task
    raise RuntimeError(f"seed {seed}: không tìm được tham số hợp lệ cho {t.name}")
