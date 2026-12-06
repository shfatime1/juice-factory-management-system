"""E4 backend API; ekranlar T5 tərəfindən əlavə edilir."""

from contextlib import closing
from decimal import Decimal, InvalidOperation
import secrets

from flask import Blueprint, abort, jsonify, request, session
from flask_login import current_user

from app import connect_db, csrf_token, permission_required
from app.shifts import now


faults = Blueprint("faults", __name__, url_prefix="/api/nasazliqlar")
STATUSES = ("aciq", "qebul_edildi", "icrada", "baglandi")
TECHNICIANS = {"elektrik", "avtomatika", "mexanik"}


def prepare(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS fault_events (
        id INTEGER PRIMARY KEY, fault_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        status TEXT NOT NULL, vaxt TEXT NOT NULL)""")
    connection.commit()


def csrf_check():
    token = session.get("csrf_token", "")
    supplied = request.headers.get("X-CSRF-Token", "")
    if not token or not supplied.isascii() or not secrets.compare_digest(token, supplied):
        abort(400, "CSRF token yanlışdır.")


def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "JSON obyekt tələb olunur.")
    return data


def required_text(data, name, limit=2000):
    value = data.get(name)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        abort(400, f"{name} sahəsi düzgün doldurulmalıdır.")
    return value.strip()


def active_shift(connection):
    return connection.execute("SELECT * FROM shifts WHERE status='aciq' ORDER BY id DESC LIMIT 1").fetchone()


def permitted_equipment(connection):
    """Operator only accesses equipment assigned to a post they accepted."""
    shift = active_shift(connection)
    if not shift:
        return []
    if current_user.role == "novbe_reisi":
        if str(shift["novbe_reisi_id"]) != current_user.id:
            return []
        return connection.execute("SELECT * FROM equipment ORDER BY tag").fetchall()
    if current_user.role != "operator":
        return []
    posts = connection.execute("""SELECT DISTINCT p.qurgular FROM posts p
        JOIN shift_checks sc ON sc.post_kodu=p.kod
        WHERE sc.shift_id=? AND sc.user_id=?""", (shift["id"], current_user.id)).fetchall()
    allowed = {code.strip() for p in posts for code in (p["qurgular"] or "").split(";") if code.strip()}
    return [row for row in connection.execute("SELECT * FROM equipment ORDER BY tag") if row["tag"] in allowed]


def can_view(connection, row):
    role = current_user.role
    if role == "operator":
        return str(row["acan_id"]) == current_user.id
    if role in TECHNICIANS:
        return str(row["texnik_id"]) == current_user.id
    if role in {"novbe_reisi", "baş_muhendis"}:
        return True
    if role == "anbardar":
        return bool(connection.execute("SELECT 1 FROM stock_moves WHERE nasazliq_id=? LIMIT 1", (row["id"],)).fetchone())
    return False


def get_fault(connection, fault_id):
    row = connection.execute("""SELECT f.*, e.zona_kodu, u.ad AS acan_ad,
        t.ad AS texnik_ad, ft.ad AS nov_adi, ft.kime_oturulur
        FROM faults f LEFT JOIN equipment e ON e.tag=f.qurgu_tag
        LEFT JOIN users u ON u.id=f.acan_id LEFT JOIN users t ON t.id=f.texnik_id
        LEFT JOIN fault_types ft ON ft.kod=f.nov_kodu WHERE f.id=?""", (fault_id,)).fetchone()
    if not row:
        abort(404)
    if not can_view(connection, row):
        abort(403)
    return row


def record_event(connection, fault_id, status, timestamp):
    connection.execute("INSERT INTO fault_events (fault_id,user_id,status,vaxt) VALUES (?,?,?,?)",
                       (fault_id, current_user.id, status, timestamp))


@faults.get("/csrf")
@permission_required("nasazliq")
def token():
    return jsonify(csrf_token=csrf_token())


@faults.get("/secimler")
@permission_required("nasazliq", "write")
def choices():
    if current_user.role not in {"operator", "novbe_reisi"}:
        abort(403)
    with closing(connect_db()) as connection:
        equipment = permitted_equipment(connection)
        tags = {row["tag"] for row in equipment}
        zone_ids = {row["zona_kodu"] for row in equipment}
        components = [r for r in connection.execute("SELECT tag,qurgu_tag,kateqoriya,ad FROM components ORDER BY tag") if r["qurgu_tag"] in tags]
        categories = {r["kateqoriya"] for r in components}
        zones = [dict(r) for r in connection.execute("SELECT kod,ad FROM zones ORDER BY kod") if r["kod"] in zone_ids]
        types = [dict(r) for r in connection.execute("SELECT kod,kateqoriya,ad,elamet,kime_oturulur FROM fault_types ORDER BY kod") if r["kateqoriya"] in categories]
        return jsonify(zonalar=zones, qurgular=[{k: r[k] for k in ("tag", "ad", "zona_kodu")} for r in equipment],
                       komponentler=[dict(r) for r in components], novler=types, csrf_token=csrf_token())


@faults.get("")
@permission_required("nasazliq")
def listing():
    filters = {name: request.args.get(name, "").strip() for name in ("status", "zona_kodu", "qurgu_tag", "q", "menim")}
    if filters["status"] and filters["status"] not in STATUSES:
        abort(400, "Status yanlışdır.")
    if filters["menim"] not in ("", "0", "1"):
        abort(400, "menim 0 və ya 1 olmalıdır.")
    with closing(connect_db()) as connection:
        rows = connection.execute("""SELECT f.*, e.zona_kodu, u.ad AS acan_ad,
            t.ad AS texnik_ad, ft.ad AS nov_adi, ft.kime_oturulur
            FROM faults f LEFT JOIN equipment e ON e.tag=f.qurgu_tag
            LEFT JOIN users u ON u.id=f.acan_id LEFT JOIN users t ON t.id=f.texnik_id
            LEFT JOIN fault_types ft ON ft.kod=f.nov_kodu ORDER BY f.id DESC""").fetchall()
        result = []
        for row in rows:
            if not can_view(connection, row):
                continue
            if filters["menim"] == "1" and current_user.id not in {str(row["acan_id"]), str(row["texnik_id"])}:
                continue
            if any(filters[key] and filters[key] != (row[key] or "") for key in ("status", "zona_kodu", "qurgu_tag")):
                continue
            if filters["q"] and filters["q"].casefold() not in " ".join(str(row[k] or "") for k in ("id", "qurgu_tag", "tesvir", "nov_adi")).casefold():
                continue
            result.append(dict(row))
        return jsonify(nasazliqlar=result)


@faults.get("/<int:fault_id>")
@permission_required("nasazliq")
def detail(fault_id):
    with closing(connect_db()) as connection:
        prepare(connection)
        row = get_fault(connection, fault_id)
        events = connection.execute("SELECT user_id,status,vaxt FROM fault_events WHERE fault_id=? ORDER BY id", (fault_id,)).fetchall()
        return jsonify(nasazliq=dict(row), tarixce=[dict(event) for event in events])


@faults.post("")
@permission_required("nasazliq", "write")
def create():
    csrf_check()
    if current_user.role not in {"operator", "novbe_reisi"}:
        abort(403)
    data = payload()
    zone = required_text(data, "zona_kodu", 30)
    equipment_tag = required_text(data, "qurgu_tag", 80)
    component_tag = required_text(data, "komponent_tag", 100)
    type_code = required_text(data, "nov_kodu", 50)
    description = required_text(data, "tesvir")
    stoppage = data.get("dayanma")
    if stoppage not in ("he", "yox"):
        abort(400, "dayanma 'he' və ya 'yox' olmalıdır.")
    with closing(connect_db()) as connection:
        prepare(connection)
        connection.execute("BEGIN IMMEDIATE")
        shift = active_shift(connection)
        if not shift:
            abort(409, "Nasazlıq üçün açıq növbə lazımdır.")
        allowed = {row["tag"]: row for row in permitted_equipment(connection)}
        if equipment_tag not in allowed:
            abort(403, "Bu qurğuda nasazlıq açmağa icazəniz yoxdur.")
        if allowed[equipment_tag]["zona_kodu"] != zone:
            abort(400, "Qurğu seçilmiş zonaya aid deyil.")
        component = connection.execute("SELECT * FROM components WHERE tag=? AND qurgu_tag=?", (component_tag, equipment_tag)).fetchone()
        fault_type = connection.execute("SELECT * FROM fault_types WHERE kod=?", (type_code,)).fetchone()
        if not component or not fault_type or component["kateqoriya"] != fault_type["kateqoriya"]:
            abort(400, "Komponent və ya nasazlıq növü uyğun deyil.")
        role = fault_type["kime_oturulur"]
        if role not in TECHNICIANS:
            abort(400, "Nasazlıq növünün təyinatı yanlışdır.")
        technicians = connection.execute("""SELECT u.id FROM users u JOIN positions p ON p.kod=u.vezife_kodu
            WHERE p.platforma_rolu=? AND u.briqada=? ORDER BY u.id""", (role, shift["briqada"])).fetchall()
        if len(technicians) != 1:
            abort(409, "Cari briqadada uyğun texnik dəqiq müəyyən edilməyib.")
        timestamp = now()
        cursor = connection.execute("""INSERT INTO faults
            (komponent_tag,qurgu_tag,nov_kodu,tesvir,acan_id,texnik_id,status,dayanma,acilma)
            VALUES (?,?,?,?,?,?,?,?,?)""", (component_tag, equipment_tag, type_code, description,
            current_user.id, technicians[0]["id"], "aciq", stoppage, timestamp))
        record_event(connection, cursor.lastrowid, "aciq", timestamp)
        result = dict(get_fault(connection, cursor.lastrowid))
        connection.commit()
    return jsonify(nasazliq=result), 201


def transition(fault_id, expected, target):
    csrf_check()
    with closing(connect_db()) as connection:
        prepare(connection)
        connection.execute("BEGIN IMMEDIATE")
        row = get_fault(connection, fault_id)
        if current_user.role not in TECHNICIANS or str(row["texnik_id"]) != current_user.id:
            abort(403)
        if row["status"] != expected:
            abort(409, "Nasazlığın cari statusu bu əməliyyata uyğun deyil.")
        timestamp = now()
        if target == "baglandi":
            data = payload()
            reason = required_text(data, "sebeb")
            work = required_text(data, "gorulen_is")
            raw = data.get("dayanma_deq")
            if isinstance(raw, bool) or not isinstance(raw, (str, int, float)):
                abort(400, "Dayanma dəqiqəsi düzgün deyil.")
            try:
                minutes = Decimal(str(raw))
                if not minutes.is_finite() or minutes < 0 or minutes > 1000000:
                    raise InvalidOperation
            except InvalidOperation:
                abort(400, "Dayanma dəqiqəsi düzgün deyil.")
            if row["dayanma"] == "yox" and minutes != 0:
                abort(400, "Dayanma yoxdursa, dəqiqə 0 olmalıdır.")
            connection.execute("UPDATE faults SET status=?,sebeb=?,gorulen_is=?,dayanma_deq=?,baglanma=? WHERE id=?",
                               (target, reason, work, float(minutes), timestamp, fault_id))
        else:
            connection.execute("UPDATE faults SET status=? WHERE id=?", (target, fault_id))
        record_event(connection, fault_id, target, timestamp)
        result = dict(get_fault(connection, fault_id))
        connection.commit()
    return jsonify(nasazliq=result)


@faults.post("/<int:fault_id>/qebul")
@permission_required("nasazliq", "write")
def accept(fault_id):
    return transition(fault_id, "aciq", "qebul_edildi")


@faults.post("/<int:fault_id>/icra")
@permission_required("nasazliq", "write")
def start_work(fault_id):
    return transition(fault_id, "qebul_edildi", "icrada")


@faults.post("/<int:fault_id>/bagla")
@permission_required("nasazliq", "write")
def close(fault_id):
    return transition(fault_id, "icrada", "baglandi")
