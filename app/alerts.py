"""F2 xəbərdarlıqları; F4 eyni qaydaları alerts() ilə istifadə edə bilər."""

from collections import Counter
from contextlib import closing
from datetime import datetime, timedelta

from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required

from app import can_access, connect_db
from app.shifts import LOCAL_TZ
from app.warehouse import low_stock


alerts_bp = Blueprint("alerts", __name__, url_prefix="/xeberdarliqlar")
FAULT_WINDOW = timedelta(days=7)
FAULT_COUNT = 3
SHIFT_DURATION = timedelta(hours=8)
HANDOVER_DELAY = timedelta(minutes=30)
ALERT_ROLES = {"baş_muhendis", "novbe_reisi", "anbardar"}


def parse_time(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed.replace(tzinfo=LOCAL_TZ) if parsed.tzinfo is None else parsed


def alerts(connection, moment=None, *, faults=True, stock=True, handovers=True):
    """Aktiv xəbərdarlıqları qaytarır; verilənlər bazasına heç nə yazmır."""
    moment = moment or datetime.now(LOCAL_TZ)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=LOCAL_TZ)
    result = []
    if faults:
        counts = Counter()
        for row in connection.execute("SELECT qurgu_tag, acilma FROM faults WHERE qurgu_tag IS NOT NULL"):
            opened = parse_time(row["acilma"])
            if row["qurgu_tag"] and opened and moment - FAULT_WINDOW <= opened <= moment:
                counts[row["qurgu_tag"]] += 1
        for tag, count in sorted(counts.items()):
            if count >= FAULT_COUNT:
                result.append({"nov": "tekrar_nasazliq", "qurgu_tag": tag, "say": count})
    if stock:
        for item in low_stock(connection):
            result.append({"nov": "asagi_qaliq", "kod": item["kod"], "ad": item["ad"],
                           "qaliq": item["qaliq"], "minimum": item["min_qaliq"], "vahid": item["vahid"]})
    if handovers:
        rows = connection.execute("SELECT id, briqada, baslama, status FROM shifts WHERE status IN ('aciq', 'tehvil_gozleyir')")
        for shift in rows:
            start = parse_time(shift["baslama"])
            if start and moment >= start + SHIFT_DURATION + HANDOVER_DELAY:
                minutes = int((moment - start - SHIFT_DURATION).total_seconds() // 60)
                result.append({"nov": "geciken_tehvil", "shift_id": shift["id"],
                               "briqada": shift["briqada"], "deqiqe": minutes, "status": shift["status"]})
    return result


@alerts_bp.get("/")
@login_required
def index():
    if current_user.role not in ALERT_ROLES:
        abort(403)
    with closing(connect_db()) as connection:
        items = alerts(connection,
                       faults=current_user.role in {"baş_muhendis", "novbe_reisi"} and can_access(current_user, "nasazliq"),
                       stock=current_user.role in {"baş_muhendis", "anbardar"} and can_access(current_user, "anbar"),
                       handovers=current_user.role in {"baş_muhendis", "novbe_reisi"} and can_access(current_user, "novbe"))
    return render_template("alerts.html", items=items)
