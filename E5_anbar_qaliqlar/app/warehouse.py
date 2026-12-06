"""E5: anbar qalıqları (T3).

Qalıq ayrıca saxlanmır: hər ehtiyat hissənin qalığı stock_moves.miqdar cəmidir.
Hərəkət növləri (stock_moves.nov):
    ilkin_qaliq  seed.py-nin 15_qaliqlar.csv-dən yazdığı başlanğıc qalıq (+)
    medaxil      anbara daxil olan hissə (+)
    mexaric      anbardan götürülən hissə (−)
    inventar     sayımdan sonra düzəliş (+ və ya −)
"""

from contextlib import closing

from flask import Blueprint, render_template, request

from app import connect_db, permission_required


warehouse = Blueprint("warehouse", __name__, url_prefix="/anbar")

MOVE_TYPES = {"ilkin_qaliq": "Başlanğıc qalıq", "medaxil": "Mədaxil",
              "mexaric": "Məxaric", "inventar": "İnventar düzəlişi"}


def clean(value):
    """5.0 -> 5, 2.5 -> 2.5 (ekranda və müqayisədə eyni görünsün)."""
    value = float(value or 0)
    return int(value) if value.is_integer() else round(value, 3)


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


@warehouse.get("/")
@permission_required("anbar")
def index():
    query = request.args.get("q", "").strip()
    only_low = request.args.get("asagi") == "1"
    with closing(connect_db()) as connection:
        items = balances(connection)
    if query:
        needle = query.casefold()
        items = [item for item in items if needle in f"{item['kod']} {item['ad']} {item['ref']}".casefold()]
    if only_low:
        items = [item for item in items if item["asagi"]]
    return render_template("anbar/index.html", items=items, q=query, only_low=only_low)
