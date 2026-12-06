"""E3: struktur səhifələri (zona -> qurğu -> komponent kartı) və axtarış."""
import sqlite3
from contextlib import closing

from flask import Blueprint, abort, render_template, request, url_for

from . import connect_db, permission_required

bp = Blueprint("structure", __name__, url_prefix="/struktur")


def rows(sql, args=()):
    try:
        with closing(connect_db()) as connection:
            return connection.execute(sql, args).fetchall()
    except sqlite3.Error:
        abort(503)


def one(sql, args=()):
    found = rows(sql, args)
    return found[0] if found else None


def stock(code):
    """Qalıq = stock_moves.miqdar cəmi (ayrıca saxlanmır). Hərəkət qeydi yoxdursa None."""
    try:
        with closing(connect_db()) as connection:
            count, total = connection.execute(
                "SELECT COUNT(*), COALESCE(SUM(miqdar), 0) FROM stock_moves WHERE ehtiyat_hisse_kodu = ?", (code,)
            ).fetchone()
        return total if count else None
    except sqlite3.Error:
        return None


def not_stocked(code):
    """12_ehtiyat_hisseler.csv-də saxlanmayan hissə komponentin ehtiyat_hisse_kodu xanasında 'saxlanmır: səbəb' kimi yazılıb."""
    return (code or "").strip().casefold().startswith("saxlanm")


def fold(text):
    """Azərbaycan hərfləri üçün axtarış normallaşdırması: İ/I/ı/i eyni sayılır.
    str.casefold() 'İ'-ni 'i̇' (i + nöqtə) edir və 'istilik' sorğusu 'İstilik'-i tapmır."""
    return (text or "").replace("İ", "i").replace("I", "i").replace("ı", "i").lower()


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_attrs(text):
    """'guc_kW=5.5; dovr_rpm=1450' -> [('guc_kW', '5.5'), ('dovr_rpm', '1450')]"""
    pairs = []
    for part in (text or "").split(";"):
        key, sep, value = part.partition("=")
        if part.strip():
            pairs.append((key.strip(), value.strip()) if sep else ("", part.strip()))
    return pairs


@bp.get("/")
@permission_required("struktur")
def index():
    zones = rows(
        "SELECT z.kod, z.ad, z.gigiyena_sinfi, z.sahe_m2, "
        "(SELECT COUNT(*) FROM equipment e WHERE e.zona_kodu = z.kod) AS n FROM zones z ORDER BY z.kod"
    )
    return render_template("structure.html", view="index", zones=zones)


@bp.get("/zona/<kod>")
@permission_required("struktur")
def zone(kod):
    zone_row = one("SELECT * FROM zones WHERE kod = ?", (kod,)) or abort(404)
    items = rows(
        "SELECT e.tag, e.ad, e.tip, e.kritiklik, "
        "(SELECT COUNT(*) FROM components c WHERE c.qurgu_tag = e.tag) AS n "
        "FROM equipment e WHERE e.zona_kodu = ? ORDER BY e.tag", (kod,)
    )
    return render_template("structure.html", view="zone", zone=zone_row, items=items)


@bp.get("/qurgu/<tag>")
@permission_required("struktur")
def equipment(tag):
    item = one("SELECT * FROM equipment WHERE tag = ?", (tag,)) or abort(404)
    zone_row = one("SELECT * FROM zones WHERE kod = ?", (item["zona_kodu"],))
    parts = rows(
        "SELECT tag, kateqoriya, ad, ehtiyat_hisse_kodu FROM components WHERE qurgu_tag = ? ORDER BY tag", (tag,)
    )
    parts = [{**dict(p), "spare": "saxlanmır" if not_stocked(p["ehtiyat_hisse_kodu"]) else (p["ehtiyat_hisse_kodu"] or "—")}
             for p in parts]
    return render_template("structure.html", view="equipment", zone=zone_row, equipment=item, parts=parts)


@bp.get("/komponent/<tag>")
@permission_required("struktur")
def component(tag):
    part = one("SELECT * FROM components WHERE tag = ?", (tag,)) or abort(404)
    item = one("SELECT * FROM equipment WHERE tag = ?", (part["qurgu_tag"],))
    zone_row = one("SELECT * FROM zones WHERE kod = ?", (item["zona_kodu"],)) if item else None
    code = (part["ehtiyat_hisse_kodu"] or "").strip()
    skipped = not_stocked(code)
    spare = one("SELECT * FROM spare_parts WHERE kod = ?", (code,)) if code and not skipped else None
    balance = stock(code) if spare else None
    low = bool(spare and balance is not None and number(spare["min_qaliq"]) is not None
               and balance < number(spare["min_qaliq"]))
    return render_template("structure.html", view="component", zone=zone_row, equipment=item, component=part,
                           attrs=parse_attrs(part["atributlar"]), spare=spare, spare_code=code, skipped=skipped,
                           skipped_reason=code.partition(":")[2].strip() or code,
                           spare_attrs=parse_attrs(spare["atributlar"]) if spare else [], balance=balance, low=low)


@bp.get("/axtaris")
@permission_required("struktur")
def search():
    q = request.args.get("q", "").strip()
    hits = []
    if q:
        needle = fold(q)
        for r in rows("SELECT tag, ad, zona_kodu FROM equipment ORDER BY tag"):
            if needle in fold(r["tag"]) or needle in fold(r["ad"]):
                hits.append(("Qurğu", r["tag"], r["ad"], url_for("structure.equipment", tag=r["tag"])))
        for r in rows("SELECT tag, ad, qurgu_tag FROM components ORDER BY tag"):
            if needle in fold(r["tag"]) or needle in fold(r["ad"]):
                hits.append(("Komponent", r["tag"], r["ad"], url_for("structure.component", tag=r["tag"])))
    return render_template("structure.html", view="search", q=q, hits=hits)
