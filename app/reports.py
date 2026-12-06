"""F6: növbə hesabatı (bir klikdə, çapa uyğun səhifə)."""

from contextlib import closing
import json

from flask import Blueprint, abort, render_template, url_for
from flask_login import current_user

from app import connect_db, permission_required


reports = Blueprint("reports", __name__, url_prefix="/novbe/hesabat")
READERS = {"novbe_reisi", "baş_muhendis"}
STATUS = {"aciq": "Açıq", "tehvil_gozleyir": "Təhvil gözləyir", "baglandi": "Bağlandı"}
FAULT_STATUS = {"aciq": "Açıq", "qebul_edildi": "Qəbul edildi", "icrada": "İcrada", "baglandi": "Bağlandı"}


def whole(value):
    """Butulka ədəd olduğu üçün 12000.0 yox, 12000 göstərilir."""
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return value


def build_report(connection, shift_id):
    """Növbənin hesabat məlumatını yığır; tapılmasa None qaytarır."""
    shift = connection.execute("""SELECT s.*, u.ad AS reis_ad FROM shifts s
        LEFT JOIN users u ON u.id=s.novbe_reisi_id WHERE s.id=?""", (shift_id,)).fetchone()
    if not shift:
        return None
    end = shift["bitme"] or "9999"

    posts = []
    for post in connection.execute("SELECT kod, ad FROM posts ORDER BY kod"):
        rows = connection.execute("""SELECT sc.cavab, sc.qeyd, sc.vaxt, u.ad, c.bend, c.cavab_tipi, c.vahid
            FROM shift_checks sc JOIN users u ON u.id=sc.user_id
            LEFT JOIN checklist c ON c.id=sc.bend_id
            WHERE sc.shift_id=? AND sc.post_kodu=? ORDER BY sc.id""", (shift_id, post["kod"])).fetchall()
        people = sorted({r["ad"] for r in rows})
        problems = [{"bend": r["bend"], "qeyd": r["qeyd"]} for r in rows if r["cavab"] == "yox"]
        posts.append({"kod": post["kod"], "ad": post["ad"], "people": people, "items": len(rows),
                      "problems": problems, "time": rows[0]["vaxt"] if rows else None})

    notes = connection.execute("""SELECT vaxt, details FROM shift_events
        WHERE shift_id=? AND action='laboratoriya_qeydi' ORDER BY id""", (shift_id,)).fetchall()

    faults = connection.execute("""SELECT f.*, ft.ad AS nov_adi, a.ad AS acan_ad, t.ad AS texnik_ad
        FROM faults f LEFT JOIN fault_types ft ON ft.kod=f.nov_kodu
        LEFT JOIN users a ON a.id=f.acan_id LEFT JOIN users t ON t.id=f.texnik_id
        WHERE (f.acilma >= ? AND f.acilma < ?) OR (f.baglanma >= ? AND f.baglanma < ?)
        ORDER BY f.acilma, f.id""", (shift["baslama"], end, shift["baslama"], end)).fetchall()
    fault_rows = [dict(f, status_ad=FAULT_STATUS.get(f["status"], f["status"]),
                       opened_here=bool(f["acilma"] and shift["baslama"] <= f["acilma"] < end),
                       closed_here=bool(f["baglanma"] and shift["baslama"] <= f["baglanma"] < end))
                  for f in faults]
    downtime = sum(f["dayanma_deq"] or 0 for f in fault_rows if f["closed_here"])

    handover = connection.execute("""SELECT h.*, g.ad AS veren_ad, q.ad AS qebul_ad FROM handovers h
        LEFT JOIN users g ON g.id=h.veren_id LEFT JOIN users q ON q.id=h.qebul_eden_id
        WHERE h.shift_id=?""", (shift_id,)).fetchone()
    handover_view = None
    if handover:
        try:
            open_faults = json.loads(handover["nasazliqlar_json"] or "[]")
        except ValueError:
            open_faults = []
        handover_view = {
            "veren": handover["veren_ad"], "qebul": handover["qebul_ad"], "istehsal": whole(handover["istehsal"]),
            "dayanma": handover["dayanmalar"], "qeyd": handover["qeyd"], "yarimciq": handover["yarimciq_isler"],
            "novbeti": handover["novbeti_briqada"], "vaxt": handover["vaxt"], "tesdiq": handover["tesdiq_vaxti"],
            "open_faults": open_faults}

    return {"shift": {"id": shift["id"], "team": shift["briqada"], "leader": shift["reis_ad"],
                      "start": shift["baslama"], "end": shift["bitme"],
                      "status": STATUS.get(shift["status"], shift["status"])},
            "posts": posts, "accepted": sum(1 for p in posts if p["people"]),
            "notes": [dict(n) for n in notes], "faults": fault_rows,
            "opened": sum(1 for f in fault_rows if f["opened_here"]),
            "closed": sum(1 for f in fault_rows if f["closed_here"]),
            "downtime": downtime, "handover": handover_view}


@reports.get("/")
@permission_required("novbe")
def index():
    if current_user.role not in READERS:
        abort(403)
    with closing(connect_db()) as connection:
        rows = connection.execute("""SELECT id, briqada, baslama, bitme, status FROM shifts
            ORDER BY id DESC""").fetchall()
    return render_template("shifts/report_list.html",
                           shifts=[dict(r, status_ad=STATUS.get(r["status"], r["status"]),
                                        url=url_for("reports.view", shift_id=r["id"])) for r in rows])


@reports.get("/<int:shift_id>")
@permission_required("novbe")
def view(shift_id):
    if current_user.role not in READERS:
        abort(403)
    with closing(connect_db()) as connection:
        data = build_report(connection, shift_id)
    if not data:
        abort(404)
    return render_template("shifts/report.html", report=data)
