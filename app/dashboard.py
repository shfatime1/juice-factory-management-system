"""F4: baş mühəndis üçün mövcud məlumatlardan idarə paneli."""

from contextlib import closing

from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required

from app import can_access, connect_db
from app.alerts import alerts
from app.shifts import current_shift


dashboard = Blueprint("dashboard", __name__, url_prefix="/idare-paneli")


@dashboard.get("/")
@login_required
def index():
    if current_user.role != "baş_muhendis":
        abort(403)
    sees_shifts = can_access(current_user, "novbe")
    sees_faults = can_access(current_user, "nasazliq")
    sees_stock = can_access(current_user, "anbar")
    with closing(connect_db()) as connection:
        shift = current_shift(connection) if sees_shifts else None
        workers = []
        if shift:
            workers = connection.execute("""SELECT DISTINCT u.ad, p.kod, p.ad AS post_ad
                FROM shift_checks sc JOIN users u ON u.id = sc.user_id
                JOIN posts p ON p.kod = sc.post_kodu WHERE sc.shift_id = ?
                ORDER BY p.kod, u.ad""", (shift["id"],)).fetchall()
            leader = connection.execute("SELECT ad FROM users WHERE id = ?", (shift["novbe_reisi_id"],)).fetchone()
        else:
            leader = None
        faults, zones = [], []
        if sees_faults:
            faults = connection.execute("""SELECT f.id, f.qurgu_tag, f.tesvir, f.status, f.dayanma,
                e.kritiklik, e.zona_kodu FROM faults f LEFT JOIN equipment e ON e.tag = f.qurgu_tag
                WHERE LOWER(TRIM(COALESCE(f.status, ''))) NOT IN ('baglandi','bağlandı','baglanib','bağlanıb','closed')
                ORDER BY CASE UPPER(e.kritiklik) WHEN 'A' THEN 0 WHEN 'B' THEN 1 WHEN 'C' THEN 2 ELSE 3 END, f.id DESC""").fetchall()
            zones = connection.execute("""SELECT z.kod, z.ad,
                COALESCE(SUM(CASE WHEN f.status = 'baglandi' AND f.dayanma = 'he'
                                  THEN COALESCE(f.dayanma_deq, 0) ELSE 0 END), 0) AS deqiqe,
                SUM(CASE WHEN f.dayanma = 'he' AND LOWER(TRIM(COALESCE(f.status, ''))) NOT IN
                    ('baglandi','bağlandı','baglanib','bağlanıb','closed') THEN 1 ELSE 0 END) AS aktiv
                FROM zones z LEFT JOIN equipment e ON e.zona_kodu = z.kod
                LEFT JOIN faults f ON f.qurgu_tag = e.tag GROUP BY z.kod, z.ad ORDER BY z.kod""").fetchall()
        warnings = alerts(connection, faults=sees_faults, stock=sees_stock, handovers=sees_shifts)
    return render_template("dashboard.html", shift=shift, leader=leader, workers=workers,
                           faults=faults, zones=zones, warnings=warnings,
                           sees_shifts=sees_shifts, sees_faults=sees_faults, sees_stock=sees_stock)
