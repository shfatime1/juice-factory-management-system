"""İstifadəçilər modulu (admin paneli).

09_selahiyyet.csv-də yalnız `admin` rolunun `istifadeciler` modulunda `T` hüququ var.
Admin hesab yaradır, parol təyin edir, vəzifə (rol) və briqadanı dəyişir, hesabı bloklayır.
Hesab silinmir: nasazlıq, növbə və anbar hərəkətləri istifadəçi id-sinə istinad edir.
Hər dəyişiklik user_events jurnalına yazılır (kim, kimə, nə, nə vaxt).
"""

from contextlib import closing
import re
import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from werkzeug.security import generate_password_hash

from app import check_csrf, connect_db, permission_required, MODULES
from app.shifts import TEAMS, now


admin = Blueprint("admin", __name__, url_prefix="/istifadeciler")

LOGIN_PATTERN = re.compile(r"^[a-z][a-z0-9_.-]{2,31}$")
MIN_PASSWORD = 8
TEAM_ROLES = {"novbe_reisi", "operator", "elektrik", "avtomatika", "mexanik"}   # briqada məcburi
TECHNICIANS = {"elektrik", "avtomatika", "mexanik"}
CLOSED = ("baglandi", "bağlandı", "baglanib", "bağlanıb", "closed")
LEVEL_LABELS = {"-": "Görmür", "O": "Oxuyur", "Y": "Yazır", "T": "Təsdiqləyir"}
ACTION_LABELS = {"yaradildi": "Hesab yaradıldı", "deyisdirildi": "Məlumat dəyişdirildi",
                 "parol": "Parol təyin edildi", "bloklandi": "Hesab bloklandı", "acildi": "Blok götürüldü"}


def prepare(connection):
    """Köhnə lokal bazaya aktiv sütununu və jurnal cədvəlini əlavə edir; məlumat silinmir."""
    columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
    if "aktiv" not in columns:
        connection.execute("ALTER TABLE users ADD COLUMN aktiv INTEGER NOT NULL DEFAULT 1")
    connection.execute("""CREATE TABLE IF NOT EXISTS user_events (id INTEGER PRIMARY KEY,
        admin_id INTEGER NOT NULL, user_id INTEGER, action TEXT NOT NULL, details TEXT, vaxt TEXT NOT NULL)""")
    connection.commit()


def log(connection, user_id, action, details=None):
    connection.execute("INSERT INTO user_events (admin_id,user_id,action,details,vaxt) VALUES (?,?,?,?,?)",
                       (current_user.id, user_id, action, details, now()))


def positions(connection):
    return connection.execute("SELECT kod, ad, platforma_rolu, novbeli FROM positions ORDER BY kod").fetchall()


def get_user(connection, user_id):
    row = connection.execute("""SELECT u.*, p.ad AS vezife_adi, p.platforma_rolu FROM users u
        LEFT JOIN positions p ON p.kod = u.vezife_kodu WHERE u.id = ?""", (user_id,)).fetchone()
    if not row:
        abort(404)
    return row


def open_faults_of(connection, user_id):
    placeholders = ",".join("?" for _ in CLOSED)
    return connection.execute(f"""SELECT id FROM faults WHERE texnik_id = ?
        AND LOWER(TRIM(COALESCE(status, ''))) NOT IN ({placeholders})""", (user_id, *CLOSED)).fetchall()


def open_shift_of(connection, user_id):
    return connection.execute("""SELECT id, briqada, status FROM shifts
        WHERE novbe_reisi_id = ? AND status IN ('aciq','tehvil_gozleyir') ORDER BY id DESC LIMIT 1""", (user_id,)).fetchone()


def blockers(connection, user):
    """Rol, briqada və blok dəyişikliyinə mane olan açıq işlər."""
    reasons = []
    faults = open_faults_of(connection, user["id"])
    if faults:
        reasons.append(f"{len(faults)} açıq nasazlıq bu texnikə təyin edilib (növbə təhvili ilə başqa texnikə keçirilə bilər)")
    shift = open_shift_of(connection, user["id"])
    if shift:
        reasons.append(f"{shift['briqada']} briqadasının növbəsi (#{shift['id']}) bu növbə rəisinin üzərindədir")
    return reasons


def validate_form(connection, form, existing=None):
    """Forma sahələrini yoxlayır; (dəyərlər, xəta) qaytarır."""
    name = form.get("ad", "").strip()
    position_code = form.get("vezife_kodu", "").strip()
    team = form.get("briqada", "").strip().upper()
    position = connection.execute("SELECT * FROM positions WHERE kod = ?", (position_code,)).fetchone()
    if not name or len(name) > 80:
        return None, "Ad soyad boş ola bilməz (ən çox 80 simvol)."
    if not position:
        return None, "Vəzifəni siyahıdan seçin."
    role = position["platforma_rolu"]
    if role in TEAM_ROLES:
        if team not in TEAMS:
            return None, f"{position['ad']} vəzifəsi üçün briqada (A, B və ya C) seçilməlidir."
    else:
        if team:
            return None, f"{position['ad']} gündüz vəzifəsidir; briqada seçilmir."
        team = None
    values = {"ad": name, "vezife_kodu": position_code, "briqada": team, "rol": role, "vezife_adi": position["ad"]}
    if existing is None:
        login = form.get("login", "").strip().lower()
        if not LOGIN_PATTERN.match(login):
            return None, "İstifadəçi adı 3–32 simvol: kiçik latın hərfi ilə başlayır, hərf, rəqəm, _ . - ola bilər."
        if connection.execute("SELECT 1 FROM users WHERE login = ?", (login,)).fetchone():
            return None, "Bu istifadəçi adı artıq var."
        values["login"] = login
    return values, None


def validate_password(form, required):
    password = form.get("parol", "")
    repeat = form.get("parol2", "")
    if not password and not repeat:
        return None, None if not required else "Parol daxil edin."
    if len(password) < MIN_PASSWORD or not password.strip():
        return None, f"Parol ən azı {MIN_PASSWORD} simvol olmalıdır."
    if password != repeat:
        return None, "Parollar eyni deyil."
    return password, None


def listing_filters():
    return {name: request.args.get(name, "").strip() for name in ("q", "rol", "briqada", "veziyyet", "parol")}


@admin.get("/")
@permission_required("istifadeciler")
def index():
    filters = listing_filters()
    with closing(connect_db()) as connection:
        prepare(connection)
        rows = connection.execute("""SELECT u.id, u.login, u.ad, u.briqada, u.aktiv, u.vezife_kodu,
            (u.parol_hash IS NOT NULL AND u.parol_hash <> '') AS parol_var, p.ad AS vezife_adi, p.platforma_rolu
            FROM users u LEFT JOIN positions p ON p.kod = u.vezife_kodu ORDER BY p.kod, u.briqada, u.login""").fetchall()
        roles = connection.execute("SELECT DISTINCT platforma_rolu AS rol, ad FROM positions ORDER BY kod").fetchall()
        counts = connection.execute("""SELECT COUNT(*) AS cem, SUM(CASE WHEN aktiv = 0 THEN 1 ELSE 0 END) AS bloklanmis,
            SUM(CASE WHEN parol_hash IS NULL OR parol_hash = '' THEN 1 ELSE 0 END) AS parolsuz FROM users""").fetchone()
    users = []
    needle = filters["q"].casefold()
    for row in rows:
        if needle and needle not in f"{row['login']} {row['ad']} {row['vezife_adi']}".casefold():
            continue
        if filters["rol"] and row["platforma_rolu"] != filters["rol"]:
            continue
        if filters["briqada"] and (row["briqada"] or "") != filters["briqada"]:
            continue
        if filters["veziyyet"] == "aktiv" and not row["aktiv"]:
            continue
        if filters["veziyyet"] == "blok" and row["aktiv"]:
            continue
        if filters["parol"] == "yoxdur" and row["parol_var"]:
            continue
        if filters["parol"] == "var" and not row["parol_var"]:
            continue
        users.append(row)
    return render_template("admin/index.html", users=users, roles=roles, teams=TEAMS, filters=filters, counts=counts)


@admin.route("/yeni", methods=["GET", "POST"])
@permission_required("istifadeciler", "approve")
def create():
    with closing(connect_db()) as connection:
        prepare(connection)
        options = positions(connection)
        form = request.form if request.method == "POST" else {}
        error = None
        if request.method == "POST":
            check_csrf()
            values, error = validate_form(connection, form)
            password = None
            if not error:
                password, error = validate_password(form, required=False)
            if not error:
                connection.execute("BEGIN IMMEDIATE")
                try:
                    cursor = connection.execute("INSERT INTO users (login, ad, parol_hash, vezife_kodu, briqada, aktiv) VALUES (?,?,?,?,?,1)",
                                                (values["login"], values["ad"], generate_password_hash(password) if password else None,
                                                 values["vezife_kodu"], values["briqada"]))
                except sqlite3.IntegrityError:
                    # Eyni login paralel sorğuda artıq yaradılıb.
                    connection.rollback()
                    error = "Bu istifadəçi adı artıq var."
                    return render_template("admin/form.html", mode="create", user=None, form=form, positions=options,
                                           teams=TEAMS, team_roles=sorted(TEAM_ROLES), error=error), 400
                log(connection, cursor.lastrowid, "yaradildi",
                    f"{values['login']} · {values['vezife_adi']}" + (f" · {values['briqada']}" if values["briqada"] else "")
                    + (" · parol təyin edildi" if password else " · parolsuz"))
                connection.commit()
                flash(f"{values['login']} hesabı yaradıldı." + ("" if password else " Parol hələ təyin edilməyib."))
                return redirect(url_for("admin.edit", user_id=cursor.lastrowid))
        return render_template("admin/form.html", mode="create", user=None, form=form, positions=options,
                               teams=TEAMS, team_roles=sorted(TEAM_ROLES), error=error), 400 if error else 200


@admin.route("/<int:user_id>", methods=["GET", "POST"])
@permission_required("istifadeciler")
def edit(user_id):
    with closing(connect_db()) as connection:
        prepare(connection)
        user = get_user(connection, user_id)
        options = positions(connection)
        error = None
        form = {"ad": user["ad"], "vezife_kodu": user["vezife_kodu"], "briqada": user["briqada"] or ""}
        if request.method == "POST":
            if not current_user_can_write():
                abort(403)
            check_csrf()
            form = request.form
            values, error = validate_form(connection, form, existing=user)
            if not error:
                role_changed = values["vezife_kodu"] != user["vezife_kodu"]
                team_changed = (values["briqada"] or None) != (user["briqada"] or None)
                if str(user_id) == current_user.id and role_changed:
                    error = "Öz vəzifənizi dəyişə bilməzsiniz; başqa admin dəyişməlidir."
                elif (role_changed or team_changed) and blockers(connection, user):
                    error = "Dəyişiklik mümkün deyil: " + "; ".join(blockers(connection, user)) + "."
            if not error:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("UPDATE users SET ad = ?, vezife_kodu = ?, briqada = ? WHERE id = ?",
                                   (values["ad"], values["vezife_kodu"], values["briqada"], user_id))
                changes = []
                if values["ad"] != user["ad"]:
                    changes.append(f"ad: {user['ad']} → {values['ad']}")
                if role_changed:
                    changes.append(f"vəzifə: {user['vezife_kodu']} → {values['vezife_kodu']}")
                if team_changed:
                    changes.append(f"briqada: {user['briqada'] or '—'} → {values['briqada'] or '—'}")
                if changes:
                    log(connection, user_id, "deyisdirildi", "; ".join(changes))
                connection.commit()
                flash("Məlumat yeniləndi." if changes else "Dəyişiklik yoxdur.")
                return redirect(url_for("admin.edit", user_id=user_id))
        events = connection.execute("""SELECT e.*, a.ad AS admin_ad FROM user_events e
            LEFT JOIN users a ON a.id = e.admin_id WHERE e.user_id = ? ORDER BY e.id DESC LIMIT 20""", (user_id,)).fetchall()
        reasons = blockers(connection, user)
        return render_template("admin/form.html", mode="edit", user=user, form=form, positions=options, teams=TEAMS,
                               team_roles=sorted(TEAM_ROLES), error=error, events=events, action_labels=ACTION_LABELS,
                               blockers=reasons, is_self=str(user_id) == current_user.id,
                               can_write=current_user_can_write()), 400 if error else 200


def current_user_can_write():
    from app import can_access
    return can_access(current_user, "istifadeciler", "approve")


@admin.post("/<int:user_id>/parol")
@permission_required("istifadeciler", "approve")
def set_password(user_id):
    check_csrf()
    with closing(connect_db()) as connection:
        prepare(connection)
        user = get_user(connection, user_id)
        password, error = validate_password(request.form, required=True)
        if error:
            flash(error)
            return redirect(url_for("admin.edit", user_id=user_id))
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("UPDATE users SET parol_hash = ? WHERE id = ?", (generate_password_hash(password), user_id))
        log(connection, user_id, "parol")
        connection.commit()
    flash(f"{user['login']} üçün yeni parol təyin edildi.")
    return redirect(url_for("admin.edit", user_id=user_id))


@admin.post("/<int:user_id>/veziyyet")
@permission_required("istifadeciler", "approve")
def toggle(user_id):
    check_csrf()
    with closing(connect_db()) as connection:
        prepare(connection)
        user = get_user(connection, user_id)
        if str(user_id) == current_user.id:
            flash("Öz hesabınızı bloklaya bilməzsiniz.")
            return redirect(url_for("admin.edit", user_id=user_id))
        activate = not user["aktiv"]
        if not activate:
            reasons = blockers(connection, user)
            if reasons:
                flash("Hesab bloklanmadı: " + "; ".join(reasons) + ".")
                return redirect(url_for("admin.edit", user_id=user_id))
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("UPDATE users SET aktiv = ? WHERE id = ?", (1 if activate else 0, user_id))
        log(connection, user_id, "acildi" if activate else "bloklandi")
        connection.commit()
    flash(f"{user['login']} hesabı {'yenidən açıldı' if activate else 'bloklandı'}.")
    return redirect(url_for("admin.edit", user_id=user_id))


@admin.get("/selahiyyetler")
@permission_required("istifadeciler")
def permissions():
    with closing(connect_db()) as connection:
        rows = connection.execute("SELECT * FROM permissions ORDER BY rol").fetchall()
        names = {row["platforma_rolu"]: row["ad"] for row in connection.execute("SELECT platforma_rolu, ad FROM positions")}
    return render_template("admin/permissions.html", rows=rows, modules=MODULES, names=names, levels=LEVEL_LABELS)


@admin.get("/jurnal")
@permission_required("istifadeciler")
def journal():
    with closing(connect_db()) as connection:
        prepare(connection)
        events = connection.execute("""SELECT e.*, a.ad AS admin_ad, a.login AS admin_login, u.login AS user_login, u.ad AS user_ad
            FROM user_events e LEFT JOIN users a ON a.id = e.admin_id LEFT JOIN users u ON u.id = e.user_id
            ORDER BY e.id DESC LIMIT 300""").fetchall()
    return render_template("admin/journal.html", events=events, action_labels=ACTION_LABELS)
