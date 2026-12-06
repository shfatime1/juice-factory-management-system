"""E4 fault reporting and repair workflow."""

from contextlib import closing
from math import isfinite

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import can_access, check_csrf, connect_db, permission_required
from app.shifts import current_shift, now, user_team


faults = Blueprint("faults", __name__, url_prefix="/nasazliq")
REPORTERS = {"operator", "novbe_reisi"}
TECHNICIANS = {"elektrik", "avtomatika", "mexanik"}
STATUSES = {"aciq": "Açıq", "qebul_edildi": "Qəbul edildi", "icrada": "İcrada", "baglandi": "Bağlandı"}
TRANSITIONS = {
    "aciq": ("qebul_edildi", "Qəbul et"),
    "qebul_edildi": ("icrada", "İcraya başla"),
    "icrada": ("baglandi", "Bağla"),
}
FAULT_QUERY = """
    SELECT f.*, e.zona_kodu, e.ad AS qurgu_adi, c.ad AS komponent_adi,
           t.ad AS nov_adi, t.kime_oturulur, reporter.ad AS acan, tech.ad AS texnik
    FROM faults AS f
    LEFT JOIN equipment AS e ON e.tag = f.qurgu_tag
    LEFT JOIN components AS c ON c.tag = f.komponent_tag
    LEFT JOIN fault_types AS t ON t.kod = f.nov_kodu
    LEFT JOIN users AS reporter ON reporter.id = f.acan_id
    LEFT JOIN users AS tech ON tech.id = f.texnik_id
"""


def visibility():
    if current_user.role == "operator":
        return "f.acan_id = ?", [current_user.id]
    if current_user.role in TECHNICIANS:
        return "f.texnik_id = ?", [current_user.id]
    if current_user.role == "anbardar":
        return "EXISTS (SELECT 1 FROM stock_moves WHERE nasazliq_id = f.id)", []
    return "1 = 1", []


def get_fault(connection, fault_id):
    clause, values = visibility()
    fault = connection.execute(f"{FAULT_QUERY} WHERE f.id = ? AND ({clause})", [fault_id, *values]).fetchone()
    if fault is None:
        abort(404)
    return fault


def reportable_equipment(connection, shift):
    equipment = connection.execute("SELECT tag,ad,zona_kodu FROM equipment ORDER BY tag").fetchall()
    if current_user.role == "novbe_reisi":
        return equipment
    if shift is None or shift["status"] != "aciq":
        return []
    posts = connection.execute("""
        SELECT DISTINCT p.qurgular FROM posts AS p
        JOIN shift_checks AS sc ON sc.post_kodu = p.kod
        WHERE sc.user_id = ? AND sc.shift_id = ? AND p.vezife_kodu = 'OPER'
    """, (current_user.id, shift["id"]))
    allowed = {tag for row in posts for tag in (row["qurgular"] or "").split(";")}
    return [item for item in equipment if item["tag"] in allowed]


def assigned_technician(connection, role, team):
    if role not in TECHNICIANS:
        return None
    return connection.execute("""
        SELECT u.id FROM users AS u
        JOIN positions AS p ON p.kod = u.vezife_kodu
        JOIN permissions AS m ON m.rol = p.platforma_rolu
        WHERE p.platforma_rolu = ? AND m.nasazliq IN ('Y', 'T')
        ORDER BY CASE WHEN u.briqada = ? THEN 0 ELSE 1 END, u.id LIMIT 1
    """, (role, team)).fetchone()


@faults.get("/")
@permission_required("nasazliq")
def index():
    filters = {name: request.args.get(name, "") for name in ("status", "zona", "qurgu", "menim")}
    clause, values = visibility()
    conditions = [clause]
    for key, column in (("status", "f.status"), ("zona", "e.zona_kodu"), ("qurgu", "f.qurgu_tag")):
        if filters[key]:
            conditions.append(f"{column} = ?")
            values.append(filters[key])
    if filters["menim"] == "1":
        conditions.append("(f.acan_id = ? OR f.texnik_id = ?)")
        values.extend([current_user.id, current_user.id])
    with closing(connect_db()) as connection:
        records = connection.execute(f"{FAULT_QUERY} WHERE {' AND '.join(conditions)} ORDER BY f.id DESC", values).fetchall()
        zones = connection.execute("SELECT kod,ad FROM zones ORDER BY kod").fetchall()
        equipment = connection.execute("SELECT tag,ad FROM equipment ORDER BY tag").fetchall()
    return render_template("faults/index.html", records=records, statuses=STATUSES, zones=zones,
                           equipment=equipment, filters=filters,
                           may_report=current_user.role in REPORTERS and can_access(current_user, "nasazliq", "write"))


@faults.route("/yeni", methods=["GET", "POST"])
@permission_required("nasazliq", "write")
def create():
    if current_user.role not in REPORTERS:
        abort(403)
    if request.method == "POST":
        check_csrf()
    values = {name: request.form.get(name, "").strip() for name in
              ("zona_kodu", "qurgu_tag", "komponent_tag", "nov_kodu", "tesvir", "dayanma")}
    with closing(connect_db()) as connection, connection:
        if request.method == "POST":
            connection.execute("BEGIN IMMEDIATE")
        shift = current_shift(connection)
        equipment = reportable_equipment(connection, shift)
        tags = {row["tag"]: row["zona_kodu"] for row in equipment}
        zones = [row for row in connection.execute("SELECT kod,ad FROM zones ORDER BY kod") if row["kod"] in tags.values()]
        components = {row["tag"]: row for row in connection.execute(
            "SELECT tag,qurgu_tag,kateqoriya,ad FROM components ORDER BY tag") if row["qurgu_tag"] in tags}
        types = {row["kod"]: row for row in connection.execute("SELECT * FROM fault_types ORDER BY ad")}
        error = None
        if request.method == "POST":
            component = components.get(values["komponent_tag"])
            fault_type = types.get(values["nov_kodu"])
            if not values["zona_kodu"] or tags.get(values["qurgu_tag"]) != values["zona_kodu"]:
                error = "Seçilmiş zonada sizin üçün əlçatan qurğu seçin."
            elif not component or component["qurgu_tag"] != values["qurgu_tag"]:
                error = "Seçilmiş qurğuya aid komponent seçin."
            elif not fault_type or fault_type["kateqoriya"] != component["kateqoriya"]:
                error = "Komponent kateqoriyasına uyğun nasazlıq növü seçin."
            elif not values["tesvir"] or values["dayanma"] not in {"he", "yox"}:
                error = "Təsviri yazın və dayanmanın olub-olmadığını seçin."
            else:
                team = shift["briqada"] if shift and shift["status"] == "aciq" else user_team(connection)
                technician = assigned_technician(connection, fault_type["kime_oturulur"], team)
                if not technician:
                    error = "Bu nasazlıq üçün uyğun texnik tapılmadı."
                else:
                    saved = connection.execute("""
                        INSERT INTO faults (qurgu_tag,komponent_tag,nov_kodu,tesvir,acan_id,texnik_id,status,dayanma,acilma)
                        VALUES (?,?,?,?,?,?,'aciq',?,?)
                    """, (values["qurgu_tag"], values["komponent_tag"], values["nov_kodu"], values["tesvir"],
                          current_user.id, technician["id"], values["dayanma"], now()))
                    flash("Nasazlıq qeydə alındı.")
                    return redirect(url_for("faults.detail", fault_id=saved.lastrowid))
    return render_template("faults/create.html", zones=zones, equipment=equipment, components=components.values(),
                           types=types.values(), values=values, error=error), 400 if error else 200


def card(fault, error=None):
    action = None
    if (current_user.role in TECHNICIANS and str(fault["texnik_id"]) == current_user.id
            and can_access(current_user, "nasazliq", "write")):
        action = TRANSITIONS.get(fault["status"])
    return render_template("faults/detail.html", fault=fault, statuses=STATUSES, action=action, error=error)


@faults.get("/<int:fault_id>")
@permission_required("nasazliq")
def detail(fault_id):
    with closing(connect_db()) as connection:
        return card(get_fault(connection, fault_id))


@faults.post("/<int:fault_id>/status")
@permission_required("nasazliq", "write")
def change_status(fault_id):
    check_csrf()
    with closing(connect_db()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        fault = get_fault(connection, fault_id)
        if current_user.role not in TECHNICIANS or str(fault["texnik_id"]) != current_user.id:
            abort(403)
        target = request.form.get("status")
        action = TRANSITIONS.get(fault["status"])
        if not action or target != action[0]:
            return card(fault, "Nasazlığın statusu dəyişib. Mövcud mərhələyə uyğun əməli seçin."), 409
        if target == "baglandi":
            cause = request.form.get("sebeb", "").strip()
            work = request.form.get("gorulen_is", "").strip()
            try:
                downtime = float(request.form.get("dayanma_deq", ""))
            except ValueError:
                downtime = None
            if not cause or not work or downtime is None or not isfinite(downtime) or downtime < 0:
                return card(fault, "Səbəbi, görülən işi və düzgün dayanma müddətini daxil edin."), 400
            connection.execute("UPDATE faults SET status=?,sebeb=?,gorulen_is=?,dayanma_deq=?,baglanma=? WHERE id=?",
                               (target, cause, work, downtime, now(), fault_id))
        else:
            connection.execute("UPDATE faults SET status=? WHERE id=?", (target, fault_id))
    flash("Nasazlığın statusu yeniləndi.")
    return redirect(url_for("faults.detail", fault_id=fault_id))
