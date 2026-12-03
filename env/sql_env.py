"""Text-to-SQL environment trên một DB SQLite nhỏ (shop bán hàng).

Hợp đồng chung của nhóm:
    reset(seed) -> task dict {task_id, seed, level, schema_sql, question, ref_sql, ...}
    make_tasks(n, start_seed=0) -> list[task]
    verify(task, output) -> (passed: bool, reason: str)

Task có thêm khoá "meta" (template, ordered, tie_sql, min_rows) để verifier dùng;
pipeline sinh dữ liệu có thể bỏ qua.

Verifier chạy SQL của model trên:
  1. DB nhìn thấy (đúng DB trong schema_sql mà model được xem), và
  2. N_HIDDEN DB ẩn: cùng schema, cùng tên khách/sản phẩm, nhưng thành phố, năm sinh,
     danh mục, giá và đơn hàng được sinh lại. Model không thấy các DB này.
SQL chỉ PASS khi khớp kết quả của ref_sql trên tất cả các DB. Điều này chặn kiểu
"đọc dữ liệu trong prompt rồi hardcode đáp án".
"""
from __future__ import annotations

import random
import re
import sqlite3
import time
from collections import Counter
from functools import lru_cache
from itertools import permutations

LEVELS = ("easy", "medium", "hard")
N_HIDDEN = 2          # số DB ẩn dùng khi chấm
HIDDEN_TRIES = 40     # số lần thử sinh mỗi DB ẩn hợp lệ
TIMEOUT_S = 2.0       # thời gian tối đa cho một câu SQL của model
MAX_ROWS = 5000       # số dòng tối đa đọc về
DATA_TABLES = ("khach_hang", "san_pham", "don_hang")

# ----------------------------------------------------------------------------
# Dữ liệu giả
# ----------------------------------------------------------------------------
CITIES = ["Hà Nội", "TP.HCM", "Đà Nẵng", "Hải Phòng", "Cần Thơ", "Huế"]
HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô"]
DEM = ["Văn", "Thị", "Minh", "Đức", "Thu", "Ngọc", "Quang", "Thanh", "Hữu", "Bảo"]
TEN = ["An", "Bình", "Chi", "Dũng", "Giang", "Hà", "Hùng", "Lan", "Long", "Mai",
       "Nam", "Phương", "Quân", "Sơn", "Trang", "Tú", "Vy", "Yến"]
PRODUCTS = {
    "Điện tử": ["Tai nghe", "Chuột không dây", "Bàn phím cơ", "Loa bluetooth", "Sạc dự phòng"],
    "Sách": ["Dế Mèn phiêu lưu ký", "Số đỏ", "Tắt đèn", "Truyện Kiều", "Nhà giả kim"],
    "Thời trang": ["Áo thun", "Quần jean", "Giày thể thao", "Mũ lưỡi trai", "Áo khoác"],
    "Gia dụng": ["Nồi cơm điện", "Ấm siêu tốc", "Quạt bàn", "Bình giữ nhiệt", "Chảo chống dính"],
}

SCHEMA = """CREATE TABLE khach_hang (
  id INTEGER PRIMARY KEY,
  ten TEXT NOT NULL,
  thanh_pho TEXT NOT NULL,
  nam_sinh INTEGER NOT NULL
);
CREATE TABLE san_pham (
  id INTEGER PRIMARY KEY,
  ten TEXT NOT NULL,
  danh_muc TEXT NOT NULL,
  gia INTEGER NOT NULL -- nghìn đồng
);
CREATE TABLE don_hang (
  id INTEGER PRIMARY KEY,
  khach_hang_id INTEGER NOT NULL REFERENCES khach_hang(id),
  san_pham_id INTEGER NOT NULL REFERENCES san_pham(id),
  so_luong INTEGER NOT NULL,
  ngay TEXT NOT NULL -- 'YYYY-MM-DD', năm 2024
);"""


def _gen_orders(rng, kh_ids, sp_ids, n):
    # Một vài khách không mua gì, một vài sản phẩm không bán được: cần cho task "chưa từng".
    buyers = rng.sample(kh_ids, max(1, len(kh_ids) - rng.randint(0, 3)))
    sold = rng.sample(sp_ids, max(1, len(sp_ids) - rng.randint(0, 3)))
    rows = []
    for i in range(n):
        m, d = rng.randint(1, 12), rng.randint(1, 28)
        rows.append((i + 1, rng.choice(buyers), rng.choice(sold), rng.randint(1, 5),
                     f"2024-{m:02d}-{d:02d}"))
    return rows


def _gen_data(rng):
    n_kh = rng.randint(8, 14)
    seen, kh = set(), []
    while len(kh) < n_kh:
        name = f"{rng.choice(HO)} {rng.choice(DEM)} {rng.choice(TEN)}"
        if name in seen:
            continue
        seen.add(name)
        kh.append((len(kh) + 1, name, rng.choice(CITIES), rng.randint(1970, 2005)))
    pool = [(ten, dm) for dm, items in PRODUCTS.items() for ten in items]
    picks = rng.sample(pool, rng.randint(8, 12))
    sp = [(i + 1, ten, dm, rng.randint(15, 2500)) for i, (ten, dm) in enumerate(picks)]
    dh = _gen_orders(rng, [r[0] for r in kh], [r[0] for r in sp], rng.randint(25, 40))
    return {"khach_hang": kh, "san_pham": sp, "don_hang": dh}


def _variant_data(data, rng):
    """DB ẩn: giữ id và tên, sinh lại mọi thuộc tính khác và toàn bộ đơn hàng."""
    cities = sorted({r[2] for r in data["khach_hang"]})
    cats = sorted({r[2] for r in data["san_pham"]})
    kh = [(r[0], r[1], rng.choice(cities), rng.randint(1970, 2005)) for r in data["khach_hang"]]
    sp = [(r[0], r[1], rng.choice(cats), rng.randint(15, 2500)) for r in data["san_pham"]]
    dh = _gen_orders(rng, [r[0] for r in kh], [r[0] for r in sp], len(data["don_hang"]))
    return {"khach_hang": kh, "san_pham": sp, "don_hang": dh}


def _sql_lit(v):
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return str(v)


def _dump_sql(data):
    lines = [SCHEMA]
    for t in DATA_TABLES:
        for row in data[t]:
            lines.append(f"INSERT INTO {t} VALUES ({', '.join(_sql_lit(v) for v in row)});")
    return "\n".join(lines)


def _conn_from_data(data):
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    for t in DATA_TABLES:
        if data[t]:
            ph = ",".join("?" * len(data[t][0]))
            conn.executemany(f"INSERT INTO {t} VALUES ({ph})", data[t])
    conn.commit()
    conn.execute("PRAGMA query_only = ON")
    return conn


def _conn_from_sql(schema_sql):
    conn = sqlite3.connect(":memory:")
    conn.executescript(schema_sql)
    conn.commit()
    conn.execute("PRAGMA query_only = ON")
    return conn


def _read_data(conn):
    return {t: [tuple(r) for r in conn.execute(f"SELECT * FROM {t} ORDER BY id")] for t in DATA_TABLES}


def _q(conn, sql):
    return conn.execute(sql).fetchall()


# ----------------------------------------------------------------------------
# Template câu hỏi. Mỗi template: (rng, conn) -> spec | None
# spec = {question, ref_sql, ordered, tie_sql?, min_rows?}
# ----------------------------------------------------------------------------
REV = "d.so_luong * s.gia"
JOIN_DS = "don_hang d JOIN san_pham s ON s.id = d.san_pham_id"


def e_city(rng, conn):
    tp = rng.choice([r[0] for r in _q(conn, "SELECT DISTINCT thanh_pho FROM khach_hang")])
    return dict(question=f"Liệt kê tên các khách hàng sống ở {tp}. Trả về 1 cột: tên khách hàng.",
                ref_sql=f"SELECT ten FROM khach_hang WHERE thanh_pho = {_sql_lit(tp)}", ordered=False)


def e_count_cat(rng, conn):
    dm = rng.choice([r[0] for r in _q(conn, "SELECT DISTINCT danh_muc FROM san_pham")])
    return dict(question=f"Có bao nhiêu sản phẩm thuộc danh mục '{dm}'? Trả về 1 số.",
                ref_sql=f"SELECT COUNT(*) FROM san_pham WHERE danh_muc = {_sql_lit(dm)}", ordered=False)


def e_price(rng, conn):
    prices = sorted(r[0] for r in _q(conn, "SELECT gia FROM san_pham"))
    x = rng.choice(prices[1:-2])
    return dict(question=f"Liệt kê tên và giá của các sản phẩm có giá trên {x} nghìn đồng. "
                         f"Trả về 2 cột: tên sản phẩm, giá.",
                ref_sql=f"SELECT ten, gia FROM san_pham WHERE gia > {x}", ordered=False)


def e_year(rng, conn):
    years = sorted(r[0] for r in _q(conn, "SELECT nam_sinh FROM khach_hang"))
    y = rng.choice(years[2:-2])
    return dict(question=f"Liệt kê tên các khách hàng sinh trước năm {y} (không tính năm {y}). "
                         f"Trả về 1 cột: tên khách hàng.",
                ref_sql=f"SELECT ten FROM khach_hang WHERE nam_sinh < {y}", ordered=False)


def e_cat_sorted(rng, conn):
    dm = rng.choice([r[0] for r in _q(conn, "SELECT DISTINCT danh_muc FROM san_pham")])
    where = f"danh_muc = {_sql_lit(dm)}"
    return dict(question=f"Liệt kê tên và giá các sản phẩm thuộc danh mục '{dm}', sắp xếp theo giá "
                         f"tăng dần. Trả về 2 cột: tên sản phẩm, giá.",
                ref_sql=f"SELECT ten, gia FROM san_pham WHERE {where} ORDER BY gia",
                ordered=True, tie_sql=f"SELECT gia FROM san_pham WHERE {where}")


def m_city_count(rng, conn):
    return dict(question="Với mỗi thành phố, có bao nhiêu khách hàng? Trả về 2 cột: thành phố, số khách hàng.",
                ref_sql="SELECT thanh_pho, COUNT(*) FROM khach_hang GROUP BY thanh_pho", ordered=False)


def m_cat_qty(rng, conn):
    dm = rng.choice([r[0] for r in _q(conn, "SELECT DISTINCT danh_muc FROM san_pham")])
    return dict(question=f"Tổng số lượng (cộng cột so_luong của don_hang) đã bán của các sản phẩm thuộc "
                         f"danh mục '{dm}' là bao nhiêu? Trả về 1 số.",
                ref_sql=f"SELECT SUM(d.so_luong) FROM {JOIN_DS} WHERE s.danh_muc = {_sql_lit(dm)}",
                ordered=False)


def m_buyers_of(rng, conn):
    sp = rng.choice([r[0] for r in _q(conn, f"SELECT DISTINCT s.ten FROM {JOIN_DS}")])
    return dict(question=f"Liệt kê tên các khách hàng (không lặp lại) đã từng mua sản phẩm '{sp}'. "
                         f"Trả về 1 cột: tên khách hàng.",
                ref_sql=("SELECT DISTINCT k.ten FROM khach_hang k "
                         "JOIN don_hang d ON d.khach_hang_id = k.id "
                         f"JOIN san_pham s ON s.id = d.san_pham_id WHERE s.ten = {_sql_lit(sp)}"),
                ordered=False)


def m_cat_revenue(rng, conn):
    return dict(question="Với mỗi danh mục có bán được hàng, tính tổng doanh thu (so_luong × gia, nghìn đồng). "
                         "Trả về 2 cột: danh mục, doanh thu.",
                ref_sql=f"SELECT s.danh_muc, SUM({REV}) FROM {JOIN_DS} GROUP BY s.danh_muc", ordered=False)


def m_orders_in_city(rng, conn):
    tp = rng.choice([r[0] for r in _q(conn, "SELECT DISTINCT thanh_pho FROM khach_hang")])
    return dict(question=f"Mỗi khách hàng sống ở {tp} đã đặt bao nhiêu đơn hàng? Chỉ tính khách có ít nhất "
                         f"1 đơn. Trả về 2 cột: tên khách hàng, số đơn.",
                ref_sql=("SELECT k.ten, COUNT(*) FROM khach_hang k JOIN don_hang d ON d.khach_hang_id = k.id "
                         f"WHERE k.thanh_pho = {_sql_lit(tp)} GROUP BY k.id"),
                ordered=False)


def h_topk(rng, conn):
    k = rng.randint(2, 4)
    tot = f"SELECT SUM({REV}) AS tong FROM {JOIN_DS} GROUP BY d.khach_hang_id ORDER BY tong DESC"
    return dict(question=f"Liệt kê {k} khách hàng có tổng chi tiêu (so_luong × gia) cao nhất, sắp xếp giảm dần "
                         f"theo tổng chi tiêu. Trả về 2 cột: tên khách hàng, tổng chi tiêu.",
                ref_sql=(f"SELECT k.ten, SUM({REV}) AS tong FROM khach_hang k "
                         "JOIN don_hang d ON d.khach_hang_id = k.id JOIN san_pham s ON s.id = d.san_pham_id "
                         f"GROUP BY k.id ORDER BY tong DESC LIMIT {k}"),
                ordered=True, tie_sql=f"{tot} LIMIT {k + 1}", min_rows=k)


def h_having(rng, conn):
    n = rng.randint(2, 4)
    counts = [r[0] for r in _q(conn, "SELECT COUNT(*) FROM don_hang GROUP BY khach_hang_id")]
    if sum(c >= n for c in counts) in (0, len(counts)):
        return None   # toàn bộ hoặc không ai thoả: task không phân biệt được gì
    return dict(question=f"Liệt kê tên các khách hàng đã đặt từ {n} đơn hàng trở lên, kèm số đơn của họ. "
                         f"Trả về 2 cột: tên khách hàng, số đơn.",
                ref_sql=("SELECT k.ten, COUNT(*) AS so_don FROM khach_hang k "
                         f"JOIN don_hang d ON d.khach_hang_id = k.id GROUP BY k.id HAVING COUNT(*) >= {n}"),
                ordered=False)


def h_unsold(rng, conn):
    return dict(question="Liệt kê tên các sản phẩm chưa từng được bán (không xuất hiện trong bảng don_hang). "
                         "Trả về 1 cột: tên sản phẩm.",
                ref_sql="SELECT ten FROM san_pham WHERE id NOT IN (SELECT san_pham_id FROM don_hang)",
                ordered=False)


def h_above_avg(rng, conn):
    return dict(question="Liệt kê tên các khách hàng có tổng chi tiêu (so_luong × gia) lớn hơn mức chi tiêu "
                         "trung bình của các khách hàng đã từng mua hàng. Trả về 1 cột: tên khách hàng.",
                ref_sql=(f"WITH t AS (SELECT d.khach_hang_id AS kid, SUM({REV}) AS tong FROM {JOIN_DS} "
                         "GROUP BY d.khach_hang_id) "
                         "SELECT k.ten FROM khach_hang k JOIN t ON t.kid = k.id "
                         "WHERE t.tong > (SELECT AVG(tong) FROM t)"),
                ordered=False)


def h_monthly(rng, conn):
    rev = sorted(r[0] for r in _q(conn, f"SELECT SUM({REV}) FROM {JOIN_DS} GROUP BY substr(d.ngay, 1, 7)"))
    if len(rev) < 4:
        return None
    x = rev[len(rev) // 2] // 100 * 100
    return dict(question=f"Tính doanh thu (so_luong × gia) theo từng tháng của năm 2024, chỉ giữ các tháng có "
                         f"doanh thu trên {x} nghìn đồng, sắp xếp theo tháng tăng dần. "
                         f"Trả về 2 cột: tháng dạng 'YYYY-MM', doanh thu.",
                ref_sql=(f"SELECT strftime('%Y-%m', d.ngay) AS thang, SUM({REV}) AS dt FROM {JOIN_DS} "
                         f"GROUP BY thang HAVING dt > {x} ORDER BY thang"),
                ordered=True)


TEMPLATES = {
    "easy": [e_city, e_count_cat, e_price, e_year, e_cat_sorted],
    "medium": [m_city_count, m_cat_qty, m_buyers_of, m_cat_revenue, m_orders_in_city],
    "hard": [h_topk, h_having, h_unsold, h_above_avg, h_monthly],
}


def _ref_ok(conn, meta, ref_sql):
    """Task hợp lệ trên một DB: kết quả không rỗng, không hoà ở khoá sắp xếp, đủ số dòng."""
    rows = _q(conn, ref_sql)
    if not rows or all(v is None for r in rows for v in r):
        return None
    if meta.get("min_rows") and len(rows) < meta["min_rows"]:
        return None
    if meta.get("tie_sql"):
        keys = _q(conn, meta["tie_sql"])
        if len(set(keys)) != len(keys):
            return None
    return rows


# ----------------------------------------------------------------------------
# API
# ----------------------------------------------------------------------------
def reset(seed: int) -> dict:
    rng = random.Random(seed)
    level = LEVELS[seed % 3]
    for _ in range(200):
        data = _gen_data(rng)
        conn = _conn_from_data(data)
        tmpl = rng.choice(TEMPLATES[level])
        try:
            spec = tmpl(rng, conn)
        except (IndexError, ValueError):
            spec = None
        if spec is None:
            continue
        meta = {"template": tmpl.__name__, "ordered": spec["ordered"],
                "tie_sql": spec.get("tie_sql"), "min_rows": spec.get("min_rows")}
        if _ref_ok(conn, meta, spec["ref_sql"]) is not None:
            return {"task_id": f"sql-{seed:05d}", "seed": seed, "level": level,
                    "schema_sql": _dump_sql(data), "question": spec["question"],
                    "ref_sql": spec["ref_sql"], "meta": meta}
    raise RuntimeError(f"không sinh được task hợp lệ cho seed={seed}")


def make_tasks(n: int, start_seed: int = 0) -> list[dict]:
    return [reset(s) for s in range(start_seed, start_seed + n)]


@lru_cache(maxsize=4096)
def _hidden_dbs(seed, schema_sql, ref_sql, ordered, tie_sql, min_rows):
    """Sinh N_HIDDEN DB ẩn hợp lệ. Ưu tiên DB cho kết quả ref KHÁC với DB nhìn thấy."""
    meta = {"tie_sql": tie_sql, "min_rows": min_rows}
    main_conn = _conn_from_sql(schema_sql)
    base = _read_data(main_conn)
    main_rows = Counter(_q(main_conn, ref_sql))
    out, distinct = [], 0
    for i in range(N_HIDDEN):
        fallback = None
        for t in range(HIDDEN_TRIES):
            vdata = _variant_data(base, random.Random(f"{seed}|hidden|{i}|{t}"))
            rows = _ref_ok(_conn_from_data(vdata), meta, ref_sql)
            if rows is None:
                continue
            if Counter(rows) != main_rows:
                out.append(vdata)
                distinct += 1
                break
            fallback = fallback or vdata
        else:
            if fallback is not None:
                out.append(fallback)
    return tuple(out), distinct


def hidden_info(task: dict) -> tuple[int, int]:
    """(số DB ẩn dùng được, số DB ẩn cho kết quả khác DB nhìn thấy). Dùng cho selfcheck/README."""
    dbs, distinct = _hidden_for(task)
    return len(dbs), distinct


def _hidden_for(task):
    m = task.get("meta", {})
    return _hidden_dbs(task["seed"], task["schema_sql"], task["ref_sql"],
                       bool(m.get("ordered")), m.get("tie_sql"), m.get("min_rows"))


FENCE_RE = re.compile(r"```[ \t]*(?:sqlite|sql)?[ \t]*\n?(.*?)```", re.S | re.I)
_A = sqlite3
ALLOWED_ACTIONS = {getattr(_A, "SQLITE_SELECT", 21), getattr(_A, "SQLITE_READ", 20),
                   getattr(_A, "SQLITE_FUNCTION", 31), getattr(_A, "SQLITE_RECURSIVE", 33)}
DENIED_FUNCS = {"load_extension", "fts3_tokenizer", "readfile", "writefile", "edit"}


def _extract_sql(output):
    if output is None:
        return None, "empty_output"
    text = str(output)
    if not text.strip():
        return None, "empty_output"
    blocks = FENCE_RE.findall(text)
    if len(blocks) > 1:
        return None, f"format_error: có {len(blocks)} khối ``` (chỉ được 1)"
    if blocks:
        sql = blocks[0]
    elif "```" in text:
        return None, "format_error: khối ``` không đóng"
    else:
        sql = text
    sql = re.sub(r"[\s;]+$", "", sql.strip())
    if not sql:
        return None, "empty_output"
    if not re.match(r"(?is)^(select|with)\b", sql):
        return None, "not_select: câu lệnh phải bắt đầu bằng SELECT hoặc WITH (không kèm chữ thừa)"
    return sql, None


def _run(conn, sql, guarded):
    """Chạy SQL; trả (ncols, rows, tables_read, error_reason)."""
    tables, denied = set(), []
    deadline = time.monotonic() + TIMEOUT_S

    def auth(action, a1, a2, _db, _trigger):
        if action == getattr(_A, "SQLITE_READ", 20):
            tables.add((a1 or "").lower())
            return sqlite3.SQLITE_OK
        if action == getattr(_A, "SQLITE_FUNCTION", 31):
            if (a2 or "").lower() in DENIED_FUNCS:
                denied.append(f"function {a2}")
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        if action in ALLOWED_ACTIONS:
            return sqlite3.SQLITE_OK
        denied.append(f"action {action}")
        return sqlite3.SQLITE_DENY

    if guarded:
        conn.set_authorizer(auth)
        conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 2000)
    try:
        cur = conn.execute(sql)
        rows = cur.fetchmany(MAX_ROWS + 1)
        ncols = len(cur.description or ())
    except sqlite3.ProgrammingError as e:
        msg = str(e)
        if "one statement" in msg:
            return 0, [], tables, "multi_statement: chỉ được 1 câu lệnh"
        return 0, [], tables, f"sql_error: {msg}"
    except sqlite3.DatabaseError as e:
        msg = str(e)
        if "interrupted" in msg:
            return 0, [], tables, f"timeout: quá {TIMEOUT_S}s"
        if denied or "not authorized" in msg or "readonly" in msg:
            return 0, [], tables, f"forbidden_op: {', '.join(denied) or msg}"
        return 0, [], tables, f"sql_error: {msg}"
    finally:
        if guarded:
            conn.set_authorizer(None)
            conn.set_progress_handler(None, 0)
    if len(rows) > MAX_ROWS:
        return 0, [], tables, f"too_many_rows: hơn {MAX_ROWS} dòng"
    return ncols, rows, tables, None


def _norm(v):
    if isinstance(v, float):
        r = round(v, 4)
        return int(r) if r.is_integer() else r
    return v


def _compare(ref_rows, ref_ncols, got_rows, got_ncols, ordered):
    if got_ncols != ref_ncols:
        return f"wrong_columns: cần {ref_ncols} cột, nhận {got_ncols}"
    ref = [tuple(_norm(v) for v in r) for r in ref_rows]
    base = [tuple(_norm(v) for v in r) for r in got_rows]
    perms = permutations(range(ref_ncols)) if ref_ncols <= 4 else [tuple(range(ref_ncols))]
    order_only = False
    ref_c = Counter(ref)
    for p in perms:   # cho phép đổi thứ tự cột: (giá, tên) vẫn đúng như (tên, giá)
        got = [tuple(r[i] for i in p) for r in base]
        if Counter(got) == ref_c:
            if not ordered or got == ref:
                return None
            order_only = True
    if order_only:
        return "wrong_order: đúng các dòng nhưng sai thứ tự sắp xếp"
    # So chặt kiểu dữ liệu: 5 khác '5'. Chỉ để báo lý do rõ hơn, không làm lỏng phép so.
    as_text = Counter(tuple(str(v) for v in r) for r in ref)
    perms = permutations(range(ref_ncols)) if ref_ncols <= 4 else [tuple(range(ref_ncols))]
    if any(Counter(tuple(str(r[i]) for i in p) for r in base) == as_text for p in perms):
        return "wrong_type: đúng giá trị nhưng sai kiểu dữ liệu (vd '5' thay vì 5)"
    return f"wrong_rows: cần {len(ref)} dòng, nhận {len(base)} (hoặc giá trị khác)"


def verify(task: dict, output: str) -> tuple[bool, str]:
    sql, err = _extract_sql(output)
    if err:
        return False, err
    ordered = bool(task.get("meta", {}).get("ordered", "ORDER BY" in task["ref_sql"].upper()))

    dbs = [("visible", _conn_from_sql(task["schema_sql"]))]
    hidden, _ = _hidden_for(task)
    dbs += [(f"hidden#{i + 1}", _conn_from_data(d)) for i, d in enumerate(hidden)]

    for name, conn in dbs:
        ref_ncols, ref_rows, _, ref_err = _run(conn, task["ref_sql"], guarded=False)
        if ref_err:
            return False, f"env_error: ref_sql lỗi trên DB {name}: {ref_err}"
        ncols, rows, tables, run_err = _run(conn, sql, guarded=True)
        if run_err:
            return False, run_err
        if name == "visible" and not tables & set(DATA_TABLES):
            return False, "no_table_access: câu SQL không đọc bảng dữ liệu nào (nghi hardcode đáp án)"
        diff = _compare(ref_rows, ref_ncols, rows, ncols, ordered)
        if diff:
            if name == "visible":
                return False, diff
            return False, (f"wrong_rows_hidden: đúng trên DB nhìn thấy nhưng sai trên DB ẩn {name} "
                           f"(nghi hardcode hoặc điều kiện ăn may) [{diff.split(':')[0]}]")
    return True, "ok"
