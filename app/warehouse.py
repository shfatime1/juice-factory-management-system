"""E5 və E6: anbar qalıqları, hərəkətlər və nasazlığa bağlanan məxaric (T3).

Qalıq ayrıca saxlanmır: hər ehtiyat hissənin qalığı stock_moves.miqdar cəmidir.
Hərəkət növləri:
    ilkin_qaliq  seed.py-nin 15_qaliqlar.csv-dən yazdığı başlanğıc qalıq (+)
    medaxil      anbara daxil olan hissə (+), anbardar yazır
    mexaric      nasazlıq kartından götürülən hissə (−), təyin olunmuş texnik yazır
    inventar     sayımdan sonra düzəliş (+ və ya −), anbardar yazır
"""

from contextlib import closing
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import can_access, check_csrf, connect_db, permission_required
from app.shifts import now


warehouse = Blueprint("warehouse", __name__, url_prefix="/anbar")

MOVE_TYPES = {"ilkin_qaliq": "Başlanğıc qalıq", "medaxil": "Mədaxil",
              "mexaric": "Məxaric", "inventar": "İnventar düzəlişi"}
TECHNICIANS = {"elektrik", "avtomatika", "mexanik"}
ALERT_ROLES = {"anbardar", "baş_muhendis"}          # 10_is_axinlari.md, 3-cü bölmə
TAKE_STATUSES = {"qebul_edildi", "icrada"}          # hissə qəbuldan sonra, bağlanmadan əvvəl götürülür
WHOLE_UNITS = {"ədəd", "dəst"}                      # bu vahidlərdə miqdar tam ədəd olmalıdır
MAX_QUANTITY = Decimal("100000")


def prepare(connection):
    """Köhnə lokal bazaya qeyd sütununu əlavə edir; mövcud hərəkətlər silinmir."""
    columns = {row[1] for row in connection.execute("PRAGMA table_info(stock_moves)")}
    if "qeyd" not in columns:
        connection.execute("ALTER TABLE stock_moves ADD COLUMN qeyd TEXT")
        connection.commit()


def balances(connection, code=None):
    """Hər ehtiyat hissə: kod, ad, vahid, min, max, rəf və hərəkətlərdən hesablanan qalıq."""
    sql = """SELECT sp.kod, sp.ad, sp.kateqoriya, sp.vahid, sp.min_qaliq, sp.max_qaliq, sp.ref,
                    COALESCE(SUM(sm.miqdar), 0) AS qaliq
             FROM spare_parts sp LEFT JOIN stock_moves sm ON sm.ehtiyat_hisse_kodu = sp.kod"""
    args = ()
    if code is not None:
        sql += " WHERE sp.kod = ?"
        args = (code,)
    sql += " GROUP BY sp.kod ORDER BY sp.kod"
    result = []
    for row in connection.execute(sql, args):
        item = dict(row)
        item["qaliq"] = clean(item["qaliq"])
        item["asagi"] = item["min_qaliq"] is not None and item["qaliq"] < item["min_qaliq"]
        result.append(item)
    return result


def low_stock(connection):
    """Minimumdan aşağı düşən hissələr (E6 xəbərdarlığı; F2 və F4 də istifadə edə bilər)."""
    return [item for item in balances(connection) if item["asagi"]]


def clean(value):
    """5.0 -> 5, 2.5 -> 2.5 (ekranda və müqayisədə eyni görünsün)."""
    value = float(value or 0)
    return int(value) if value.is_integer() else round(value, 3)


def parse_quantity(raw, unit, allow_zero=False):
    try:
        value = Decimal((raw or "").strip().replace(",", "."))
    except InvalidOperation:
        return None
    if not value.is_finite() or value < 0 or value > MAX_QUANTITY or (value == 0 and not allow_zero):
        return None
    if unit in WHOLE_UNITS and value != value.to_integral_value():
        return None
    return value


def show_alerts():
    return current_user.is_authenticated and current_user.role in ALERT_ROLES


@warehouse.get("/")
@permission_required("anbar")
def index():
    query = request.args.get("q", "").strip()
    only_low = request.args.get("asagi") == "1"
    with closing(connect_db()) as connection:
        items = balances(connection)
    alerts = [item for item in items if item["asagi"]]
    if query:
        needle = query.casefold()
        items = [item for item in items if needle in f"{item['kod']} {item['ad']} {item['ref']}".casefold()]
    if only_low:
        items = [item for item in items if item["asagi"]]
    return render_template("anbar/index.html", items=items, alerts=alerts if show_alerts() else [],
                           q=query, only_low=only_low,
                           may_receive=can_access(current_user, "anbar", "approve"))


@warehouse.get("/hereketler")
@permission_required("anbar")
def history():
    code = request.args.get("kod", "").strip()
    kind = request.args.get("nov", "").strip()
    if kind and kind not in MOVE_TYPES:
        abort(400)
    sql = """SELECT sm.*, sp.ad AS hisse_adi, sp.vahid, u.ad AS istifadeci, f.qurgu_tag
             FROM stock_moves sm LEFT JOIN spare_parts sp ON sp.kod = sm.ehtiyat_hisse_kodu
             LEFT JOIN users u ON u.id = sm.user_id LEFT JOIN faults f ON f.id = sm.nasazliq_id
             WHERE 1=1"""
    args = []
    if code:
        sql += " AND sm.ehtiyat_hisse_kodu = ?"
        args.append(code)
    if kind:
        sql += " AND sm.nov = ?"
        args.append(kind)
    sql += " ORDER BY sm.id DESC LIMIT 500"
    with closing(connect_db()) as connection:
        prepare(connection)
        moves = [{**dict(row), "miqdar": clean(row["miqdar"])} for row in connection.execute(sql, args)]
        parts = connection.execute("SELECT kod, ad FROM spare_parts ORDER BY kod").fetchall()
    return render_template("anbar/history.html", moves=moves, parts=parts, code=code, kind=kind,
                           types=MOVE_TYPES)


@warehouse.route("/medaxil", methods=["GET", "POST"])
@permission_required("anbar", "approve")
def receive():
    """Mədaxil və inventar düzəlişi (anbardar, 10_is_axinlari.md 4-cü bölmə)."""
    with closing(connect_db()) as connection:
        prepare(connection)
        parts = balances(connection)
        if request.method == "GET":
            return render_template("anbar/receive.html", parts=parts, form={}, error=None)
        check_csrf()
        form = request.form
        kind = form.get("nov", "")
        code = form.get("ehtiyat_hisse_kodu", "").strip()
        note = form.get("qeyd", "").strip()
        error = None
        connection.execute("BEGIN IMMEDIATE")
        part = balances(connection, code)
        if kind not in ("medaxil", "inventar"):
            error = "Hərəkət növünü seçin."
        elif not part:
            error = "Ehtiyat hissəni seçin."
        elif len(note) > 500:
            error = "Qeyd 500 simvoldan uzun ola bilməz."
        else:
            part = part[0]
            quantity = parse_quantity(form.get("miqdar"), part["vahid"], allow_zero=(kind == "inventar"))
            if quantity is None:
                error = ("Miqdar müsbət ədəd olmalıdır." if part["vahid"] not in WHOLE_UNITS
                         else f"Miqdar müsbət tam ədəd olmalıdır ({part['vahid']}).")
            elif kind == "inventar":
                if not note:
                    error = "İnventar düzəlişində qeyd (səbəb) məcburidir."
                else:
                    change = quantity - Decimal(str(part["qaliq"]))
                    if change == 0:
                        error = "Sayılan miqdar cari qalıqla eynidir, düzəliş lazım deyil."
            else:
                change = quantity
        if error:
            connection.rollback()
            return render_template("anbar/receive.html", parts=parts, form=form, error=error), 400
        connection.execute("""INSERT INTO stock_moves
            (ehtiyat_hisse_kodu, miqdar, nov, nasazliq_id, user_id, vaxt, qeyd) VALUES (?,?,?,?,?,?,?)""",
            (code, float(change), kind, None, current_user.id, now(), note or None))
        connection.commit()
        new_balance = balances(connection, code)[0]
    flash(f"{MOVE_TYPES[kind]} yazıldı: {code}, yeni qalıq {new_balance['qaliq']} {part['vahid']}.")
    return redirect(url_for("warehouse.history", kod=code))


def fault_for_take(connection, fault_id):
    fault = connection.execute("SELECT * FROM faults WHERE id = ?", (fault_id,)).fetchone()
    if not fault:
        abort(404)
    if current_user.role not in TECHNICIANS or str(fault["texnik_id"]) != current_user.id:
        abort(403)
    return fault


@warehouse.post("/mexaric/<int:fault_id>")
@permission_required("anbar", "write")
def take(fault_id):
    """Nasazlıq kartından hissə götürmək (E6): hərəkət nasazlığa bağlanır."""
    check_csrf()
    if not can_access(current_user, "nasazliq", "write"):
        abort(403)
    card = url_for("fault_pages.card", fault_id=fault_id)
    with closing(connect_db()) as connection:
        prepare(connection)
        connection.execute("BEGIN IMMEDIATE")
        fault = fault_for_take(connection, fault_id)
        if fault["status"] not in TAKE_STATUSES:
            connection.rollback()
            flash("Hissə yalnız qəbul edilmiş və ya icrada olan nasazlıq üçün götürülür.")
            return redirect(card)
        code = request.form.get("ehtiyat_hisse_kodu", "").strip()
        part = balances(connection, code)
        if not part:
            connection.rollback()
            flash("Ehtiyat hissəni seçin.")
            return redirect(card)
        part = part[0]
        quantity = parse_quantity(request.form.get("miqdar"), part["vahid"])
        if quantity is None:
            connection.rollback()
            flash("Miqdar müsbət ədəd olmalıdır (ədəd və dəst üçün tam ədəd).")
            return redirect(card)
        if quantity > Decimal(str(part["qaliq"])):
            connection.rollback()
            flash(f"Anbarda kifayət qədər yoxdur: {code} qalığı {part['qaliq']} {part['vahid']}.")
            return redirect(card)
        connection.execute("""INSERT INTO stock_moves
            (ehtiyat_hisse_kodu, miqdar, nov, nasazliq_id, user_id, vaxt, qeyd) VALUES (?,?,?,?,?,?,?)""",
            (code, -float(quantity), "mexaric", fault_id, current_user.id, now(), None))
        connection.commit()
        after = balances(connection, code)[0]
    message = f"{code}: {clean(quantity)} {part['vahid']} götürüldü, qalıq {after['qaliq']}."
    if after["asagi"]:
        message += f" Qalıq minimumdan ({clean(after['min_qaliq'])}) aşağıdır — anbardar və baş mühəndis xəbərdar edildi."
    flash(message)
    return redirect(card)


def fault_parts(fault):
    """Nasazlıq kartı üçün: götürülmüş hissələr və hissə götürmə formu (E6)."""
    try:
        with closing(connect_db()) as connection:
            prepare(connection)
            taken = [{**dict(row), "miqdar": clean(-row["miqdar"])} for row in connection.execute(
                """SELECT sm.ehtiyat_hisse_kodu, sm.miqdar, sm.vaxt, sp.ad, sp.vahid, u.ad AS istifadeci
                   FROM stock_moves sm LEFT JOIN spare_parts sp ON sp.kod = sm.ehtiyat_hisse_kodu
                   LEFT JOIN users u ON u.id = sm.user_id
                   WHERE sm.nasazliq_id = ? AND sm.nov = 'mexaric' ORDER BY sm.id""", (fault["id"],))]
            may_take = (current_user.role in TECHNICIANS and current_user.id == str(fault["texnik_id"])
                        and fault["status"] in TAKE_STATUSES and can_access(current_user, "anbar", "write")
                        and can_access(current_user, "nasazliq", "write"))
            parts, suggested = [], None
            if may_take:
                parts = [item for item in balances(connection) if item["qaliq"] > 0]
                row = connection.execute("SELECT ehtiyat_hisse_kodu FROM components WHERE tag = ?",
                                         (fault["komponent_tag"],)).fetchone()
                suggested = row["ehtiyat_hisse_kodu"] if row else None
    except sqlite3.Error:
        return {"taken_parts": [], "may_take": False, "stock_parts": [], "suggested_part": None}
    return {"taken_parts": taken, "may_take": may_take, "stock_parts": parts, "suggested_part": suggested}


# ---------------------------------------------------------------- F5: anbar hesabatı

def consumption(connection, start=None, end=None):
    """Sərfiyyat: hansı hissə, nə qədər, hansı qurğuya (yalnız məxaric hərəkətləri).

    start və end daxil olmaqla günlərdir (datetime.date); None olduqda məhdudiyyət yoxdur.
    """
    sql = """SELECT sm.ehtiyat_hisse_kodu AS kod, sp.ad, sp.vahid, f.qurgu_tag, e.ad AS qurgu_adi,
                    -SUM(sm.miqdar) AS miqdar, COUNT(DISTINCT sm.nasazliq_id) AS nasazliq_sayi
             FROM stock_moves sm
             LEFT JOIN spare_parts sp ON sp.kod = sm.ehtiyat_hisse_kodu
             LEFT JOIN faults f ON f.id = sm.nasazliq_id
             LEFT JOIN equipment e ON e.tag = f.qurgu_tag
             WHERE sm.nov = 'mexaric'"""
    args = []
    if start:
        sql += " AND sm.vaxt >= ?"
        args.append(start.isoformat())
    if end:
        sql += " AND sm.vaxt < ?"
        args.append((end + timedelta(days=1)).isoformat())
    sql += " GROUP BY sm.ehtiyat_hisse_kodu, f.qurgu_tag ORDER BY sm.ehtiyat_hisse_kodu, f.qurgu_tag"
    return [{**dict(row), "miqdar": clean(row["miqdar"])} for row in connection.execute(sql, args)]


def order_list(connection):
    """Sifariş siyahısı: minimumdan aşağı olan hissələr, sifariş miqdarı = max − qalıq."""
    result = []
    for item in low_stock(connection):
        item["sifaris"] = clean((item["max_qaliq"] or 0) - item["qaliq"])
        result.append(item)
    return result


def parse_day(raw):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        abort(400)


@warehouse.get("/hesabat")
@permission_required("anbar")
def report():
    start = parse_day(request.args.get("baslama"))
    end = parse_day(request.args.get("bitme"))
    if start and end and start > end:
        abort(400)
    with closing(connect_db()) as connection:
        used = consumption(connection, start, end)
        orders = order_list(connection)
    totals = {}
    for row in used:
        key = (row["kod"], row["ad"], row["vahid"])
        totals[key] = clean(totals.get(key, 0) + row["miqdar"])
    return render_template("anbar/report.html", used=used, totals=totals, orders=orders,
                           start=start, end=end)
