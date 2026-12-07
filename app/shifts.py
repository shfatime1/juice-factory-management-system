"""Növbənin açılması, post qəbulu və təhvili."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import json
import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import can_access, check_csrf, connect_db, permission_required


shifts = Blueprint("shifts", __name__, url_prefix="/novbe")
LOCAL_TZ = timezone(timedelta(hours=4))
TEAMS = ("A", "B", "C")


def now():
    return datetime.now(LOCAL_TZ).isoformat(timespec="seconds")


def prepare(connection):
    """Add E1 fields to older C6 databases without replacing existing data."""
    columns = {row[1] for row in connection.execute("PRAGMA table_info(handovers)")}
    for name, kind in (("novbeti_briqada", "TEXT"), ("yarimciq_isler", "TEXT"),
                       ("tesdiq_vaxti", "TEXT"), ("nasazliqlar_json", "TEXT")):
        if name not in columns:
            connection.execute(f"ALTER TABLE handovers ADD COLUMN {name} {kind}")
    connection.execute("""CREATE TABLE IF NOT EXISTS shift_events (
        id INTEGER PRIMARY KEY, shift_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        action TEXT NOT NULL, vaxt TEXT NOT NULL, details TEXT)""")
    connection.commit()


def transaction(connection):
    prepare(connection)
    connection.execute("BEGIN IMMEDIATE")


def event(connection, shift_id, action, details=None):
    connection.execute("INSERT INTO shift_events (shift_id,user_id,action,vaxt,details) VALUES (?,?,?,?,?)",
                       (shift_id, current_user.id, action, now(), details))


def current_shift(connection):
    return connection.execute("SELECT * FROM shifts WHERE status IN ('aciq','tehvil_gozleyir') ORDER BY id DESC LIMIT 1").fetchone()


def user_team(connection):
    row = connection.execute("SELECT briqada FROM users WHERE id = ?", (current_user.id,)).fetchone()
    return row[0] if row else None


def leader(connection, shift):
    return current_user.role == "novbe_reisi" and str(shift["novbe_reisi_id"]) == current_user.id


def lab_active(shift):
    start = datetime.fromisoformat(shift["baslama"])
    return start.weekday() < 5 and 8 <= start.hour < 16


def shift_view(row):
    return {"team": row["briqada"], "starts_at": row["baslama"],
            "ends_at": row["bitme"], "status": row["status"]}


def valid_post(connection, shift, post_code):
    post = connection.execute("SELECT * FROM posts WHERE kod=?", (post_code,)).fetchone()
    if not post or post["vezife_kodu"] != ("LABORANT" if current_user.role == "laborant" else "OPER"):
        return None
    if current_user.role == "operator" and user_team(connection) != shift["briqada"]:
        return None
    if current_user.role not in ("operator", "laborant"):
        return None
    if post_code == "P10" and not lab_active(shift):
        return None
    return post


def open_faults(connection):
    rows = connection.execute("SELECT id, qurgu_tag, tesvir, status, acan_id, texnik_id FROM faults ORDER BY id").fetchall()
    closed = {"baglandi", "bağlandı", "baglanib", "bağlanıb", "closed"}
    return [{"id": r["id"], "label": f"#{r['id']} · {r['qurgu_tag'] or '—'} · {r['tesvir'] or '—'}",
             "acan_id": r["acan_id"], "texnik_id": r["texnik_id"]}
            for r in rows if (r["status"] or "").strip().casefold() not in closed]


def visible_faults(connection, faults):
    if not can_access(current_user, "nasazliq"):
        return []
    if current_user.role == "operator":
        faults = [f for f in faults if str(f.get("acan_id")) == current_user.id]
    elif current_user.role in ("elektrik", "avtomatika", "mexanik"):
        assigned = {row["id"] for row in connection.execute("SELECT id FROM faults WHERE texnik_id=?", (current_user.id,))}
        faults = [f for f in faults if f.get("id") in assigned]
    return [{**fault, "url": url_for("fault_pages.card", fault_id=fault["id"])} for fault in faults]


def reassign_open_faults(connection, team):
    """Açıq işləri qəbul edən briqadanın eyni ixtisaslı texnikinə keçirir."""
    closed = {"baglandi", "bağlandı", "baglanib", "bağlanıb", "closed"}
    transfers = []
    rows = connection.execute("""SELECT f.id, f.status, f.texnik_id, ft.kime_oturulur
        FROM faults f LEFT JOIN fault_types ft ON ft.kod=f.nov_kodu ORDER BY f.id""").fetchall()
    for row in rows:
        if (row["status"] or "").strip().casefold() in closed:
            continue
        role = row["kime_oturulur"]
        if role not in {"elektrik", "avtomatika", "mexanik"}:
            abort(409, f"Nasazlıq #{row['id']} üçün texnik ixtisası müəyyən edilməyib; təhvil qəbul edilmədi.")
        technicians = connection.execute("""SELECT u.id FROM users u JOIN positions p ON p.kod=u.vezife_kodu
            WHERE p.platforma_rolu=? AND u.briqada=? ORDER BY u.id""", (role, team)).fetchall()
        if len(technicians) != 1:
            abort(409, f"{team} briqadasında {role} üçün bir uyğun texnik tapılmadı; təhvil qəbul edilmədi.")
        transfers.append((row["id"], row["texnik_id"], technicians[0]["id"], role))
    return transfers


@shifts.get("/")
@permission_required("novbe")
def panel():
    with closing(connect_db()) as connection:
        prepare(connection)
        shift = current_shift(connection)
        assignments = []
        actions = [{"label": "Tarixçə", "url": url_for("shifts.history")}]
        if current_user.role in ("novbe_reisi", "baş_muhendis"):
            report_shift = shift or connection.execute("SELECT id FROM shifts ORDER BY id DESC LIMIT 1").fetchone()
            if report_shift:
                actions.append({"label": "Növbə hesabatı", "url": url_for("reports.view", shift_id=report_shift["id"])})
        if shift:
            for post in connection.execute("SELECT * FROM posts ORDER BY kod"):
                users = connection.execute("""SELECT DISTINCT users.ad FROM shift_checks
                    JOIN users ON users.id=shift_checks.user_id WHERE shift_id=? AND post_kodu=? ORDER BY users.ad""",
                    (shift["id"], post["kod"])).fetchall()
                inactive = post["kod"] == "P10" and not lab_active(shift)
                assignments.append({"post": post["kod"] + " · " + post["ad"],
                                    "worker": ", ".join(u["ad"] for u in users) or "—",
                                    "checklist_status": "Bu növbədə işləmir" if inactive else
                                    (f"Qəbul: {len(users)}/{post['novbede_nefer']}" if users else "Gözləyir")})
            if shift["status"] == "aciq" and current_user.role in ("operator", "laborant"):
                actions.append({"label": "Postu qəbul et", "url": url_for("shifts.checklist")})
            if current_user.role == "novbe_reisi" and (leader(connection, shift) or shift["status"] == "tehvil_gozleyir"):
                actions.append({"label": "Növbə təhvili", "url": url_for("shifts.handoff", shift_id=shift["id"])})
        quality_notes = connection.execute("SELECT details,vaxt FROM shift_events WHERE shift_id=? AND action='laboratoriya_qeydi' ORDER BY id", (shift["id"],)).fetchall() if shift else []
        return render_template("shifts/panel.html", shift=shift_view(shift) if shift else None,
                               assignments=assignments, actions=actions,
                               can_open=not shift and current_user.role == "novbe_reisi", teams=TEAMS,
                               user_team=user_team(connection), quality_notes=quality_notes,
                               can_note=bool(shift and shift["status"] == "aciq" and leader(connection, shift) and not lab_active(shift)))


@shifts.post("/ac")
@permission_required("novbe", "approve")
def open_shift():
    check_csrf()
    if current_user.role != "novbe_reisi":
        abort(403)
    with closing(connect_db()) as connection:
        transaction(connection)
        team = request.form.get("briqada", "")
        if team not in TEAMS or team != user_team(connection):
            abort(400, "Yalnız öz briqadanızın növbəsini aça bilərsiniz.")
        if current_shift(connection):
            abort(409, "Açıq və ya təhvil gözləyən növbə var.")
        last = connection.execute("SELECT novbeti_briqada FROM handovers ORDER BY id DESC LIMIT 1").fetchone()
        if last and last["novbeti_briqada"] and last["novbeti_briqada"] != team:
            abort(409, "Növbəni təhvili qəbul etmiş briqada açmalıdır.")
        cursor = connection.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,status) VALUES (?,?,?,?)",
                                    (team, current_user.id, now(), "aciq"))
        event(connection, cursor.lastrowid, "novbe_acildi", team)
        connection.commit()
    return redirect(url_for("shifts.panel"))


@shifts.route("/qebul", methods=["GET", "POST"])
@permission_required("novbe", "write")
def checklist():
    with closing(connect_db()) as connection:
        prepare(connection)
        if request.method == "POST":
            check_csrf()
            connection.execute("BEGIN IMMEDIATE")
        shift = current_shift(connection)
        if not shift or shift["status"] != "aciq":
            abort(409, "Açıq növbə yoxdur.")
        selected = (request.form if request.method == "POST" else request.args).get("post_kodu", "")
        posts = [p for p in connection.execute("SELECT * FROM posts ORDER BY kod") if valid_post(connection, shift, p["kod"])]
        if selected and not valid_post(connection, shift, selected):
            abort(403)
        items = [dict(r) for r in connection.execute("SELECT * FROM checklist WHERE post_kodu=? ORDER BY sira", (selected,))]
        error = None
        if request.method == "POST":
            if not items:
                abort(400)
            answers = []
            for item in items:
                answer = request.form.get(f"cavab_{item['sira']}", "").strip()
                note = request.form.get(f"qeyd_{item['sira']}", "").strip()
                item.update(answer=answer, note=note)
                if item["cavab_tipi"] == "he_yox":
                    if answer not in ("he", "yox") or (answer == "yox" and not note):
                        error = "Bütün cavabları doldurun; ‘Yox’ cavabı üçün qeyd məcburidir."
                elif item["cavab_tipi"] == "reqem":
                    try:
                        if not Decimal(answer).is_finite():
                            raise InvalidOperation
                    except InvalidOperation:
                        error = "Rəqəm tələb olunan bəndlərə düzgün rəqəm yazın."
                else:
                    abort(400)
                answers.append((item, answer, note))
            existing = connection.execute("SELECT DISTINCT post_kodu FROM shift_checks WHERE shift_id=? AND user_id=?",
                                          (shift["id"], current_user.id)).fetchall()
            if existing:
                error = "Siz bu növbədə artıq post qəbul etmisiniz."
            count = connection.execute("SELECT COUNT(DISTINCT user_id) FROM shift_checks WHERE shift_id=? AND post_kodu=?",
                                       (shift["id"], selected)).fetchone()[0]
            post = valid_post(connection, shift, selected)
            if count >= post["novbede_nefer"]:
                error = "Bu post üçün bütün yerlər doludur."
            if not error:
                timestamp = now()
                connection.executemany("INSERT INTO shift_checks (shift_id,user_id,post_kodu,bend_id,cavab,qeyd,vaxt) VALUES (?,?,?,?,?,?,?)",
                    [(shift["id"], current_user.id, selected, item["id"], answer, note or None, timestamp)
                     for item, answer, note in answers])
                event(connection, shift["id"], "post_qebulu", selected)
                connection.commit()
                flash("Post qəbul edildi.")
                return redirect(url_for("shifts.panel"))
        return render_template("shifts/checklist.html", shift=shift_view(shift), posts=posts,
                               selected_post=selected, items=items, error=error,
                               checklist_url=url_for("shifts.checklist"), submit_url=url_for("shifts.checklist")), 400 if error else 200


@shifts.route("/tehvil/<int:shift_id>", methods=["GET", "POST"])
@permission_required("novbe")
def handoff(shift_id):
    with closing(connect_db()) as connection:
        prepare(connection)
        if request.method == "POST":
            check_csrf()
            connection.execute("BEGIN IMMEDIATE")
        shift = connection.execute("SELECT * FROM shifts WHERE id=?", (shift_id,)).fetchone()
        if not shift:
            abort(404)
        handover = connection.execute("SELECT * FROM handovers WHERE shift_id=?", (shift_id,)).fetchone()
        if request.method == "POST":
            if shift["status"] != "aciq" or not leader(connection, shift) or not can_access(current_user, "novbe", "approve"):
                abort(403)
            team = request.form.get("novbeti_briqada", "")
            output = request.form.get("istehsal_miqdari", "").strip()
            downtime = request.form.get("dayanma_deqiqesi", "").strip()
            if (team not in TEAMS or team == shift["briqada"] or not output.isascii() or not output.isdigit()
                    or not downtime.isascii() or not downtime.isdigit() or len(output) > 15 or len(downtime) > 15):
                abort(400, "Briqada, istehsal və dayanma məlumatlarını düzgün daxil edin.")
            faults = open_faults(connection)
            connection.execute("""INSERT INTO handovers
                (shift_id,veren_id,istehsal,dayanmalar,qeyd,vaxt,novbeti_briqada,yarimciq_isler,nasazliqlar_json)
                VALUES (?,?,?,?,?,?,?,?,?)""", (shift_id, current_user.id, int(output), downtime,
                request.form.get("novbeti_novbeye_qeyd", "").strip(), now(), team,
                request.form.get("yarimciq_isler", "").strip(), json.dumps(faults, ensure_ascii=False)))
            connection.execute("UPDATE shifts SET status='tehvil_gozleyir' WHERE id=?", (shift_id,))
            event(connection, shift_id, "tehvil_verildi", team)
            connection.commit()
            return redirect(url_for("shifts.handoff", shift_id=shift_id))
        if not handover and not leader(connection, shift):
            abort(403)
        can_submit = shift["status"] == "aciq" and leader(connection, shift)
        can_accept = bool(handover and shift["status"] == "tehvil_gozleyir" and
                          current_user.role == "novbe_reisi" and user_team(connection) == handover["novbeti_briqada"] and
                          str(handover["veren_id"]) != current_user.id)
        faults = json.loads(handover["nasazliqlar_json"] or "[]") if handover else open_faults(connection)
        view = {"from_team": shift["briqada"], "to_team": handover["novbeti_briqada"] if handover else "Seçin",
                "output": handover["istehsal"] if handover else "", "downtime": handover["dayanmalar"] if handover else "",
                "unfinished": handover["yarimciq_isler"] if handover else "", "note": handover["qeyd"] if handover else ""}
        quality_notes = connection.execute("SELECT details,vaxt FROM shift_events WHERE shift_id=? AND action='laboratoriya_qeydi' ORDER BY id", (shift_id,)).fetchall()
        return render_template("shifts/handoff.html", handoff=view, open_faults=visible_faults(connection, faults), teams=TEAMS,
            current_team=shift["briqada"], submit_url=url_for("shifts.handoff", shift_id=shift_id) if can_submit else None,
            accept_url=url_for("shifts.accept", shift_id=shift_id) if can_accept else None, quality_notes=quality_notes)


@shifts.post("/tehvil/<int:shift_id>/qebul")
@permission_required("novbe", "approve")
def accept(shift_id):
    check_csrf()
    with closing(connect_db()) as connection:
        transaction(connection)
        shift = connection.execute("SELECT * FROM shifts WHERE id=?", (shift_id,)).fetchone()
        handover = connection.execute("SELECT * FROM handovers WHERE shift_id=?", (shift_id,)).fetchone()
        if not shift or not handover:
            abort(404)
        if (current_user.role != "novbe_reisi" or user_team(connection) != handover["novbeti_briqada"]
                or str(handover["veren_id"]) == current_user.id):
            abort(403)
        if shift["status"] != "tehvil_gozleyir":
            abort(409)
        transfers = reassign_open_faults(connection, handover["novbeti_briqada"])
        timestamp = now()
        for fault_id, previous_id, technician_id, role in transfers:
            if previous_id != technician_id:
                connection.execute("UPDATE faults SET texnik_id=? WHERE id=?", (technician_id, fault_id))
                event(connection, shift_id, "nasazliq_teyinati", json.dumps({
                    "nasazliq_id": fault_id, "evvelki_texnik_id": previous_id,
                    "yeni_texnik_id": technician_id, "ixtisas": role,
                }, ensure_ascii=False))
        connection.execute("UPDATE handovers SET qebul_eden_id=?,tesdiq_vaxti=? WHERE id=?", (current_user.id, timestamp, handover["id"]))
        connection.execute("UPDATE shifts SET status='baglandi',bitme=? WHERE id=?", (timestamp, shift_id))
        event(connection, shift_id, "tehvil_qebul_edildi")
        connection.commit()
    return redirect(url_for("shifts.panel"))


@shifts.post("/laboratoriya-qeydi")
@permission_required("novbe", "approve")
def quality_note():
    check_csrf()
    with closing(connect_db()) as connection:
        transaction(connection)
        shift = current_shift(connection)
        if not shift or shift["status"] != "aciq":
            abort(409)
        if not leader(connection, shift) or lab_active(shift):
            abort(403)
        note = request.form.get("qeyd", "").strip()
        if not note:
            abort(400)
        event(connection, shift["id"], "laboratoriya_qeydi", note)
        connection.commit()
    flash("Laboratoriya qeydi saxlanıldı.")
    return redirect(url_for("shifts.panel"))


@shifts.get("/tarixce")
@permission_required("novbe")
def history():
    with closing(connect_db()) as connection:
        prepare(connection)
        rows = connection.execute("SELECT * FROM shifts ORDER BY id DESC").fetchall()
        values = []
        for row in rows:
            item = shift_view(row)
            exists = connection.execute("SELECT 1 FROM handovers WHERE shift_id=?", (row["id"],)).fetchone()
            item["url"] = url_for("shifts.handoff", shift_id=row["id"]) if exists else None
            values.append(item)
    return render_template("shifts/history.html", shifts=values)
