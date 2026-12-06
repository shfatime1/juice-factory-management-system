"""E4 screens backed by the shared fault API."""

from contextlib import closing

from flask import Blueprint, abort, render_template, request
from flask_login import current_user

from app import can_access, connect_db, permission_required
from app.faults import TECHNICIANS, can_view, choices, detail, listing, permitted_equipment
from app.warehouse import fault_parts
from ai.oxsar import find_similar


fault_pages = Blueprint("fault_pages", __name__, url_prefix="/nasazliq")
REPORTERS = {"operator", "novbe_reisi"}
STATUS_LABELS = {"aciq": "Açıq", "qebul_edildi": "Qəbul edildi", "icrada": "İcrada", "baglandi": "Bağlandı"}
ACTIONS = {
    "aciq": ("faults.accept", "Qəbul et"),
    "qebul_edildi": ("faults.start_work", "İcraya başla"),
    "icrada": ("faults.close", "Bağla"),
}


@fault_pages.get("/")
@permission_required("nasazliq")
def index():
    records = listing().get_json()["nasazliqlar"]
    with closing(connect_db()) as connection:
        zones = connection.execute("SELECT kod,ad FROM zones ORDER BY kod").fetchall()
        if current_user.role == "operator":
            equipment = permitted_equipment(connection)
            zone_codes = {item["zona_kodu"] for item in equipment}
            zones = [zone for zone in zones if zone["kod"] in zone_codes]
        else:
            equipment = connection.execute("SELECT tag,ad FROM equipment ORDER BY tag").fetchall()
    may_report = current_user.role in REPORTERS and can_access(current_user, "nasazliq", "write")
    return render_template("faults/index.html", records=records, statuses=STATUS_LABELS, zones=zones,
                           equipment=equipment, filters=request.args, may_report=may_report)


@fault_pages.get("/yeni")
@permission_required("nasazliq", "write")
def create():
    if current_user.role not in REPORTERS:
        abort(403)
    data = choices().get_json()
    return render_template("faults/create.html", zones=data["zonalar"], equipment=data["qurgular"],
                           components=data["komponentler"], types=data["novler"])


@fault_pages.get("/<int:fault_id>")
@permission_required("nasazliq")
def card(fault_id):
    data = detail(fault_id).get_json()
    fault = data["nasazliq"]
    similar = []
    if fault["status"] != "baglandi":
        with closing(connect_db()) as connection:
            similar = find_similar(connection, fault, can_view)
    action = None
    if (current_user.role in TECHNICIANS and current_user.id == str(fault["texnik_id"])
            and can_access(current_user, "nasazliq", "write")):
        action = ACTIONS.get(fault["status"])
    return render_template("faults/detail.html", fault=fault, events=data["tarixce"],
                           statuses=STATUS_LABELS, action=action, similar=similar, **fault_parts(fault))
