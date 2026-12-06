"""E8: zavod planının canlı vəziyyəti.

docs/plan.html bu API-dən zonaların nasazlıq vəziyyətini, hər zonanın açıq
nasazlıqlarını və növbədəki operatoru alır. Plan səhifəsi hər daxil olmuş
istifadəçiyə açıqdır (10_is_axinlari.md), amma nasazlıq və növbə məlumatı
mövcud səlahiyyət qaydalarına uyğun süzülür:

- nasazlıq: app.faults.can_view ilə eyni qayda (operator yalnız öz açdığını,
  texnik yalnız ona təyin olunanı, anbardar yalnız anbar hərəkəti olanı görür;
  növbə rəisi və baş mühəndis hamısını görür; laborant və admin görmür);
- operatorun adı: yalnız novbe modulunu oxuya bilən rollara göstərilir.
"""

from contextlib import closing
import sqlite3

from flask import Blueprint, jsonify, url_for
from flask_login import current_user, login_required

from app import can_access, connect_db
from app.fault_pages import STATUS_LABELS
from app.faults import TECHNICIANS, can_view
from app.shifts import current_shift, lab_active, now


plan_live = Blueprint("plan_live", __name__, url_prefix="/api/plan")

# E1 təhvilindəki (app.shifts.open_faults) "bağlanmış" dəyərləri ilə eynidir:
# bunlardan başqa hər status açıq sayılır.
CLOSED = {"baglandi", "bağlandı", "baglanib", "bağlanıb", "closed"}
DESCRIPTION_LIMIT = 160

# Zonanın vəziyyəti: normal < nasazliq < dayanma
NORMAL, FAULT, STOPPAGE = "normal", "nasazliq", "dayanma"


def scope_note(role):
    """Nasazlıq məlumatının əhatəsi haqqında istifadəçiyə yazılan qeyd."""
    if role == "operator":
        return "Yalnız sizin açdığınız nasazlıqlar göstərilir."
    if role in TECHNICIANS:
        return "Yalnız sizə təyin edilmiş nasazlıqlar göstərilir."
    if role == "anbardar":
        return "Yalnız anbar hərəkəti ilə əlaqələndirilmiş nasazlıqlar göstərilir."
    return ""


def short(text):
    text = (text or "").strip()
    return text if len(text) <= DESCRIPTION_LIMIT else text[:DESCRIPTION_LIMIT - 1].rstrip() + "…"


def zone_state(faults):
    if any(fault["dayanma"] for fault in faults):
        return STOPPAGE
    return FAULT if faults else NORMAL


@plan_live.get("/veziyyet")
@login_required
def state():
    try:
        with closing(connect_db()) as connection:
            return build_response(connection)
    except sqlite3.Error:
        response = jsonify(xeta="Baza mövcud deyil və ya oxunmur. Əvvəlcə python seed.py işlədin.")
        response.status_code = 503
        response.headers["Cache-Control"] = "no-store"
        return response


def build_response(connection):
    zones = connection.execute("SELECT kod, post_var FROM zones ORDER BY kod").fetchall()
    sees_faults = can_access(current_user, "nasazliq")
    sees_names = can_access(current_user, "novbe")

    faults_by_zone = {row["kod"]: [] for row in zones}
    if sees_faults:
        rows = connection.execute("""SELECT f.id, f.qurgu_tag, f.tesvir, f.status, f.dayanma, f.acilma,
            f.acan_id, f.texnik_id, e.ad AS qurgu_ad, e.zona_kodu
            FROM faults f LEFT JOIN equipment e ON e.tag = f.qurgu_tag ORDER BY f.id""").fetchall()
        for row in rows:
            if (row["status"] or "").strip().casefold() in CLOSED or row["zona_kodu"] not in faults_by_zone:
                continue
            if not can_view(connection, row):
                continue
            faults_by_zone[row["zona_kodu"]].append({
                "id": row["id"], "qurgu_tag": row["qurgu_tag"], "qurgu_ad": row["qurgu_ad"],
                "tesvir": short(row["tesvir"]), "status": row["status"],
                "status_ad": STATUS_LABELS.get(row["status"], row["status"] or ""),
                "dayanma": row["dayanma"] == "he", "acilma": row["acilma"],
                "url": url_for("fault_pages.card", fault_id=row["id"]),
            })

    shift = current_shift(connection)
    leader = None
    workers = {}
    if shift and sees_names:
        row = connection.execute("SELECT ad FROM users WHERE id=?", (shift["novbe_reisi_id"],)).fetchone()
        leader = row["ad"] if row else None
        for row in connection.execute("""SELECT DISTINCT sc.post_kodu, u.ad FROM shift_checks sc
                JOIN users u ON u.id = sc.user_id WHERE sc.shift_id = ? ORDER BY u.ad""", (shift["id"],)):
            workers.setdefault(row["post_kodu"], []).append(row["ad"])

    posts = []
    for row in connection.execute("SELECT kod, ad, zonalar, novbede_nefer FROM posts ORDER BY kod"):
        posts.append({
            "kod": row["kod"], "ad": row["ad"], "nefer": row["novbede_nefer"],
            "zonalar": {code.strip() for code in (row["zonalar"] or "").split(";") if code.strip()},
            "aktiv": not (row["kod"] == "P10" and shift is not None and not lab_active(shift)),
            "isciler": workers.get(row["kod"], []),
        })

    result = {}
    for zone in zones:
        code = zone["kod"]
        faults = faults_by_zone[code]
        result[code] = {
            "veziyyet": zone_state(faults) if sees_faults else None,
            "nasazliqlar": faults,
            "postlar": [{"kod": p["kod"], "ad": p["ad"], "nefer": p["nefer"], "aktiv": p["aktiv"],
                         "isciler": p["isciler"], "izleyir": zone["post_var"] != "he"}
                        for p in posts if code in p["zonalar"]],
        }

    response = jsonify(
        yenilendi=now(),
        nasazliq_gorunur=sees_faults,
        nasazliq_qeyd=scope_note(current_user.role) if sees_faults else "",
        novbe_gorunur=sees_names,
        novbe={"aciq": shift is not None, "briqada": shift["briqada"] if shift else None,
               "status": shift["status"] if shift else None, "reis": leader},
        zonalar=result,
    )
    response.headers["Cache-Control"] = "no-store"
    return response
