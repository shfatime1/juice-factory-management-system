from functools import wraps
from contextlib import closing
import csv
import os
from pathlib import Path
import secrets
import sqlite3

import click
from flask import Flask, abort, current_app, redirect, render_template, request, send_from_directory, session, url_for
from flask_login import LoginManager, UserMixin, current_user, login_required, login_user, logout_user
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash


ROOT = Path(__file__).resolve().parent.parent
app = Flask(__name__)
app.config.update(DATABASE=Path(os.environ.get("FACTORY_DATABASE", ROOT / "data" / "factory.db")), SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax",
                  # Zavodun adı: PLANT_NAME mühit dəyişəni ilə dəyişdirilə bilər.
                  PLANT_NAME=os.environ.get("PLANT_NAME", "Şəfəq Şirə Zavodu"))


def session_key():
    path = ROOT / "data" / ".session_key"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="ascii") as file:
            file.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return path.read_text(encoding="ascii").strip()


app.secret_key = session_key()
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = None

MODULES = {
    "novbe": "Növbə", "nasazliq": "Nasazlıqlar",
    "anbar": "Anbar", "struktur": "Struktur", "istifadeciler": "İstifadəçilər",
}
MODULE_ICONS = {"novbe": "clock", "nasazliq": "alert", "anbar": "box", "struktur": "layers", "istifadeciler": "users"}
LEVELS = {"read": {"O", "Y", "T"}, "write": {"Y", "T"}, "approve": {"T"}}
TECHNICIAN_ROLES = {"elektrik", "avtomatika", "mexanik"}
CLOSED_STATUSES = ("baglandi", "bağlandı", "baglanib", "bağlanıb", "closed")


def connect_db():
    uri = Path(current_app.config["DATABASE"]).resolve().as_uri() + "?mode=rw"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    return connection


class User(UserMixin):
    def __init__(self, row):
        self.id = str(row["id"])
        self.login = row["login"]
        self.name = row["ad"] or row["login"]
        self.role = row["platforma_rolu"]
        self.position = row["vezife_adi"] or row["platforma_rolu"]
        self.team = row["briqada"]
        self.password_hash = row["parol_hash"]
        # Köhnə lokal bazalarda "aktiv" sütunu olmaya bilər: onda hər kəs aktiv sayılır.
        self.active = bool(row["aktiv"]) if "aktiv" in row.keys() and row["aktiv"] is not None else True

    @property
    def is_active(self):
        return self.active

    @property
    def initials(self):
        parts = [part for part in self.name.split() if part]
        return "".join(part[0] for part in parts[:2]).upper() or "?"


def find_user(column, value):
    if column not in {"id", "login"}:
        raise ValueError("Invalid user lookup")
    with closing(connect_db()) as connection:
        row = connection.execute(
            f"SELECT users.*, positions.platforma_rolu, positions.ad AS vezife_adi FROM users "
            f"JOIN positions ON users.vezife_kodu = positions.kod WHERE users.{column} = ?",
            (value,),
        ).fetchone()
    return User(row) if row else None


@login_manager.user_loader
def load_user(user_id):
    try:
        user = find_user("id", user_id)
    except sqlite3.Error:
        return None
    # Bloklanmış hesabın açıq sessiyası növbəti sorğuda bağlanır.
    return user if user and user.active else None


def can_access(user, module, action="read"):
    if not user.is_authenticated or module not in MODULES or action not in LEVELS:
        return False
    with closing(connect_db()) as connection:
        row = connection.execute(f'SELECT "{module}" FROM permissions WHERE rol = ?', (user.role,)).fetchone()
    return bool(row and row[0] in LEVELS[action])


def permission_required(module, action="read"):
    if module not in MODULES or action not in LEVELS:
        raise ValueError("Unknown permission")

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not can_access(current_user, module, action):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def check_csrf():
    token = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")
    if not token or not supplied.isascii() or not secrets.compare_digest(token, supplied):
        abort(400)


# Hazır olan bölmələr: modul -> endpoint. Yeni bölmə hazır olanda bura əlavə edilir.
LIVE_MODULES = {"novbe": "shifts.panel", "struktur": "structure.index", "nasazliq": "fault_pages.index",
                "anbar": "warehouse.index", "istifadeciler": "admin.index"}


def low_stock_count():
    """Anbardar və baş mühəndis üçün minimumdan aşağı qalıqların sayı."""
    from app.warehouse import ALERT_ROLES, low_stock
    if current_user.role not in ALERT_ROLES:
        return 0
    try:
        with closing(connect_db()) as connection:
            return len(low_stock(connection))
    except sqlite3.Error:
        return 0


def is_active_path(url):
    path = request.path or "/"
    if url == "/":
        return path == "/"
    return path == url or path.startswith(url.rstrip("/") + "/")


def build_navigation():
    """Yan menyu: rola görə bölmələr (09_selahiyyet.csv) və əlavə səhifələr."""
    from app.alerts import ALERT_ROLES as ALERT_VIEWERS
    from app.reports import READERS as REPORT_READERS
    items = [{"group": "Ümumi", "label": "Ana panel", "url": url_for("home"), "icon": "home"},
             {"group": "Ümumi", "label": "Zavod planı", "url": url_for("plan"), "icon": "map"}]
    for module, label in MODULES.items():
        if not can_access(current_user, module):
            continue
        item = {"group": "İdarəetmə" if module == "istifadeciler" else "Bölmələr", "label": label,
                "url": url_for(LIVE_MODULES[module]), "icon": MODULE_ICONS[module], "module": module}
        if module == "anbar":
            count = low_stock_count()
            if count:
                item["badge"] = count
                item["title"] = f"{label} ({count} xəbərdarlıq)"
        items.append(item)
    if current_user.role in REPORT_READERS and can_access(current_user, "novbe"):
        items.append({"group": "Bölmələr", "label": "Hesabatlar", "url": url_for("reports.index"), "icon": "file"})
    if current_user.role == "baş_muhendis":
        items.append({"group": "İdarəetmə", "label": "İdarə paneli", "url": url_for("dashboard.index"), "icon": "gauge"})
    if current_user.role in ALERT_VIEWERS:
        items.append({"group": "İdarəetmə", "label": "Xəbərdarlıqlar", "url": url_for("alerts.index"), "icon": "bell"})
    # Ən uzun uyğun ünvan aktiv sayılır (məs. /novbe/hesabat/ "Hesabatlar"a aiddir, "Növbə"yə yox).
    matches = [item for item in items if is_active_path(item["url"])]
    active = max(matches, key=lambda item: len(item["url"]), default=None)
    for item in items:
        item["active"] = item is active
    return items


def shift_chip():
    """Başlıq zolağında cari növbənin qısa vəziyyəti (növbə modulunu oxuyan rollar üçün)."""
    if not can_access(current_user, "novbe"):
        return None
    from app.shifts import current_shift
    try:
        with closing(connect_db()) as connection:
            shift = current_shift(connection)
    except sqlite3.Error:
        return None
    url = url_for("shifts.panel")
    if not shift:
        return {"label": "Növbə yoxdur", "state": "off", "url": url, "title": "Açıq növbə yoxdur"}
    waiting = shift["status"] == "tehvil_gozleyir"
    return {"label": f"Növbə: {shift['briqada']} · {'Təhvil gözləyir' if waiting else 'Açıq'}",
            "state": "warn" if waiting else "on", "url": url,
            "title": f"{shift['briqada']} briqadası, başlama {shift['baslama']}"}


def alert_count():
    from app.alerts import ALERT_ROLES as ALERT_VIEWERS, alerts
    if current_user.role not in ALERT_VIEWERS:
        return None
    try:
        with closing(connect_db()) as connection:
            items = alerts(connection,
                           faults=current_user.role in {"baş_muhendis", "novbe_reisi"} and can_access(current_user, "nasazliq"),
                           stock=current_user.role in {"baş_muhendis", "anbardar"} and can_access(current_user, "anbar"),
                           handovers=current_user.role in {"baş_muhendis", "novbe_reisi"} and can_access(current_user, "novbe"))
    except sqlite3.Error:
        return 0
    return len(items)


@app.context_processor
def layout_context():
    context = {"plant_name": current_app.config["PLANT_NAME"], "account": None, "navigation": [],
               "logout_url": url_for("logout"), "csrf_token": csrf_token, "shift_chip": None,
               "alerts_url": None, "alert_count": None}
    if current_user.is_authenticated:
        try:
            context.update(account=current_user, navigation=build_navigation(), shift_chip=shift_chip())
            count = alert_count()
            if count is not None:
                context.update(alerts_url=url_for("alerts.index"), alert_count=count)
        except sqlite3.Error:
            context.update(account=current_user)
    return context


# ---------------------------------------------------------------------------- Ana panel

def quick_actions(connection, shift):
    """B5 02-ci ekran: rola görə qısa yollar."""
    from app.shifts import leader
    role = current_user.role
    actions = []

    def add(label, url, icon, desc, tone="brand"):
        actions.append({"label": label, "url": url, "icon": icon, "desc": desc, "tone": tone})

    if role == "operator":
        if shift and shift["status"] == "aciq" and can_access(current_user, "novbe", "write"):
            add("Postu qəbul et", url_for("shifts.checklist"), "check", "Öz postunun qəbul çeklistini doldur.", "green")
        if can_access(current_user, "nasazliq", "write"):
            add("Nasazlıq aç", url_for("fault_pages.create"), "alert", "Qurğuda problem gördünsə, dərhal qeyd et.", "red")
        if can_access(current_user, "nasazliq"):
            add("Mənim nasazlıqlarım", url_for("fault_pages.index", menim=1), "list", "Açdığın nasazlıqların vəziyyəti.", "slate")
        if can_access(current_user, "novbe"):
            add("Növbə paneli", url_for("shifts.panel"), "clock", "Cari növbə və postlar.", "blue")
    elif role == "novbe_reisi":
        if can_access(current_user, "novbe"):
            add("Növbə paneli", url_for("shifts.panel"), "clock", "Növbəni aç, postları və çeklistləri izlə.", "blue")
            if shift and leader(connection, shift):
                add("Növbə təhvili", url_for("shifts.handoff", shift_id=shift["id"]), "swap", "Təhvili hazırla və növbəti briqadaya ver.", "amber")
            elif shift and shift["status"] == "tehvil_gozleyir":
                add("Təhvili qəbul et", url_for("shifts.handoff", shift_id=shift["id"]), "swap", "Əvvəlki növbənin təhvilini yoxla və qəbul et.", "amber")
        if can_access(current_user, "nasazliq", "write"):
            add("Nasazlıq aç", url_for("fault_pages.create"), "alert", "Postu olmayan zonalar üçün nasazlıq qeyd et.", "red")
        if can_access(current_user, "nasazliq"):
            add("Açıq nasazlıqlar", url_for("fault_pages.index", status="aciq"), "list", "Hələ qəbul edilməmiş işlər.", "slate")
        add("Hesabatlar", url_for("reports.index"), "file", "Növbə hesabatları, çapa uyğun.", "green")
    elif role in TECHNICIAN_ROLES:
        if can_access(current_user, "nasazliq"):
            add("Mənim nasazlıqlarım", url_for("fault_pages.index", menim=1), "wrench", "Sənə təyin edilmiş işlər: qəbul et, icra et, bağla.", "red")
        if can_access(current_user, "struktur"):
            add("Qurğu axtar", url_for("structure.search"), "search", "Qurğu, komponent və ehtiyat hissə kartları.", "blue")
        if can_access(current_user, "anbar"):
            add("Anbar qalıqları", url_for("warehouse.index"), "box", "Hansı hissədən nə qədər var.", "slate")
    elif role == "anbardar":
        if can_access(current_user, "anbar"):
            add("Qalıqlar", url_for("warehouse.index"), "box", "Bütün ehtiyat hissələrin cari qalığı.", "blue")
            if can_access(current_user, "anbar", "approve"):
                add("Mədaxil / düzəliş", url_for("warehouse.receive"), "plus", "Anbara gələn hissəni və ya sayım nəticəsini yaz.", "green")
            add("Hərəkət tarixçəsi", url_for("warehouse.history"), "history", "Kim, nə vaxt, hansı hissəni götürdü.", "slate")
            add("Anbar hesabatı", url_for("warehouse.report"), "file", "Sifariş siyahısı və sərfiyyat.", "amber")
    elif role == "laborant":
        if shift and shift["status"] == "aciq" and can_access(current_user, "novbe", "write"):
            add("P10 çeklisti", url_for("shifts.checklist", post_kodu="P10"), "lab", "Laboratoriya postunun qəbul çeklisti.", "green")
        if can_access(current_user, "novbe"):
            add("Növbə paneli", url_for("shifts.panel"), "clock", "Cari növbə və postlar.", "blue")
        add("Zavod planı", url_for("plan"), "map", "Laboratoriya zonası və planın canlı vəziyyəti.", "slate")
    elif role == "baş_muhendis":
        add("İdarə paneli", url_for("dashboard.index"), "gauge", "Cari növbə, açıq nasazlıqlar, dayanmalar.", "brand")
        if can_access(current_user, "nasazliq"):
            add("Açıq nasazlıqlar", url_for("fault_pages.index", status="aciq"), "alert", "Kritiklik üzrə sıralanmış açıq işlər.", "red")
        add("Xəbərdarlıqlar", url_for("alerts.index"), "bell", "Təkrar nasazlıq, az qalıq, gecikən təhvil.", "amber")
        add("Hesabatlar", url_for("reports.index"), "file", "Növbə hesabatları.", "green")
        add("Canlı plan", url_for("plan"), "map", "Zonaların vəziyyəti planda.", "blue")
    elif role == "admin":
        add("İstifadəçilər", url_for("admin.index"), "users", "Hesabları gör, rol və briqadanı dəyiş.", "brand")
        if can_access(current_user, "istifadeciler", "approve"):
            add("Yeni istifadəçi", url_for("admin.create"), "plus", "Yeni hesab yarat və parol təyin et.", "green")
        add("Səlahiyyətlər", url_for("admin.permissions"), "shield", "Hansı rol nəyi görür və edir.", "blue")
        add("Jurnal", url_for("admin.journal"), "list", "Hesablar üzrə edilən dəyişikliklər.", "slate")
    if not actions:
        add("Zavod planı", url_for("plan"), "map", "Zonalar, postlar və qurğular.", "slate")
    return actions


def home_stats(connection, shift):
    """Ana paneldəki rəqəmlər; hər biri rolun oxuya bildiyi məlumata əsaslanır."""
    from app.faults import can_view
    role = current_user.role
    stats = []
    if can_access(current_user, "novbe"):
        if shift:
            leader_row = connection.execute("SELECT ad FROM users WHERE id=?", (shift["novbe_reisi_id"],)).fetchone()
            waiting = shift["status"] == "tehvil_gozleyir"
            stats.append({"label": "Cari növbə", "value": f"{shift['briqada']} briqadası",
                          "note": ("Təhvil gözləyir" if waiting else "Açıq") + (f" · {leader_row['ad']}" if leader_row else ""),
                          "tone": "warn" if waiting else "ok", "url": url_for("shifts.panel")})
        else:
            stats.append({"label": "Cari növbə", "value": "Yoxdur", "note": "Açıq növbə yoxdur", "tone": "plain",
                          "url": url_for("shifts.panel")})
    if can_access(current_user, "nasazliq") and role != "anbardar":
        placeholders = ",".join("?" for _ in CLOSED_STATUSES)
        rows = connection.execute(f"""SELECT f.id, f.acan_id, f.texnik_id, f.status, f.dayanma FROM faults f
            WHERE LOWER(TRIM(COALESCE(f.status, ''))) NOT IN ({placeholders})""", CLOSED_STATUSES).fetchall()
        visible = [row for row in rows if can_view(connection, row)]
        stoppages = sum(1 for row in visible if row["dayanma"] == "he")
        label = "Açıq nasazlıqlar"
        if role == "operator":
            label = "Açdığım nasazlıqlar"
        elif role in TECHNICIAN_ROLES:
            label = "Mənim işlərim"
        stats.append({"label": label, "value": str(len(visible)),
                      "note": f"{stoppages} dayanma ilə" if stoppages else "Dayanma yoxdur",
                      "tone": "danger" if stoppages else ("warn" if visible else "ok"),
                      "url": url_for("fault_pages.index", menim=1) if role in TECHNICIAN_ROLES | {"operator"} else url_for("fault_pages.index")})
    if role in {"anbardar", "baş_muhendis"} and can_access(current_user, "anbar"):
        from app.warehouse import low_stock
        low = low_stock(connection)
        stats.append({"label": "Minimumdan aşağı", "value": str(len(low)), "note": "ehtiyat hissə",
                      "tone": "danger" if low else "ok", "url": url_for("warehouse.index", asagi=1)})
    if role == "admin":
        from app.admin import prepare as prepare_users
        prepare_users(connection)
        total, no_password, blocked = connection.execute("""SELECT COUNT(*),
            SUM(CASE WHEN parol_hash IS NULL OR parol_hash = '' THEN 1 ELSE 0 END),
            SUM(CASE WHEN aktiv = 0 THEN 1 ELSE 0 END) FROM users""").fetchone()
        stats.append({"label": "İstifadəçilər", "value": str(total), "note": f"{blocked or 0} bloklanmış", "tone": "info",
                      "url": url_for("admin.index")})
        stats.append({"label": "Parolsuz hesablar", "value": str(no_password or 0), "note": "giriş edə bilmir",
                      "tone": "warn" if no_password else "ok", "url": url_for("admin.index", parol="yoxdur")})
    return stats


@app.route("/")
def home():
    if not current_user.is_authenticated:
        return redirect(url_for("login"))
    from app.shifts import current_shift, prepare
    try:
        with closing(connect_db()) as connection:
            prepare(connection)
            shift = current_shift(connection)
            actions = quick_actions(connection, shift)
            stats = home_stats(connection, shift)
            recent = []
            if can_access(current_user, "nasazliq") and current_user.role in {"novbe_reisi", "baş_muhendis"}:
                recent = connection.execute("""SELECT f.id, f.qurgu_tag, f.tesvir, f.status, f.acilma, t.ad AS texnik_ad
                    FROM faults f LEFT JOIN users t ON t.id=f.texnik_id ORDER BY f.id DESC LIMIT 5""").fetchall()
    except sqlite3.Error:
        return render_template("home.html", actions=[], stats=[], recent=[], db_error=True)
    return render_template("home.html", actions=actions, stats=stats, recent=recent)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home"))
    error = None
    username = ""
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "").strip()
        try:
            user = find_user("login", username)
        except sqlite3.Error:
            return render_template("login.html", login_action=url_for("login"),
                                   error="Baza mövcud deyil. Əvvəlcə python seed.py işlədin."), 503
        if user and user.password_hash and check_password_hash(user.password_hash, request.form.get("password", "")):
            if not user.active:
                error = "Bu hesab bloklanıb. Sistem administratoruna müraciət edin."
            else:
                session.clear()
                login_user(user)
                return redirect(url_for("home"))
        else:
            error = "İstifadəçi adı və ya parol yanlışdır."
    return render_template("login.html", login_action=url_for("login"), error=error, username=username)


@app.post("/logout")
@login_required
def logout():
    check_csrf()
    logout_user()
    session.clear()
    return redirect(url_for("home"))


@app.get("/plan")
@login_required
def plan():
    return render_template("plan.html", frame_url=url_for("plan_sxem"))


@app.get("/plan/sxem")
@login_required
def plan_sxem():
    """İzahlı planın özü (docs/plan.html); /plan səhifəsi onu çərçivədə göstərir."""
    return send_from_directory(ROOT / "docs", "plan.html")


ERROR_TEXTS = {
    400: ("Sorğu düzgün deyil", "Göndərilən məlumat tam və ya düzgün deyil. Formaya qayıdıb yenidən yoxlayın."),
    403: ("Bu bölməyə icazəniz yoxdur", "Rolunuz bu səhifəni görməyə imkan vermir. Lazımdırsa, sistem administratoruna müraciət edin."),
    404: ("Səhifə tapılmadı", "Belə ünvan yoxdur və ya qeyd silinib."),
    409: ("Əməliyyat mümkün deyil", "Cari vəziyyət bu əməliyyata uyğun deyil."),
    503: ("Baza mövcud deyil", "Verilənlər bazası açılmadı. Əvvəlcə python seed.py işlədin."),
}


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(503)
def http_error(error):
    title, generic = ERROR_TEXTS.get(error.code, ("Xəta", ""))
    custom = isinstance(error, HTTPException) and error.description != type(error).description
    description = error.description if custom else generic
    try:
        return render_template("error.html", code=error.code, title=title, description=description), error.code
    except sqlite3.Error:
        return f"<h1>{title}</h1><p>{description}</p>", error.code


@app.cli.command("set-password")
@click.argument("username")
@click.password_option(prompt="Yeni parol", confirmation_prompt="Parolu təkrar daxil edin")
def set_password(username, password):
    if not password.strip():
        raise click.ClickException("Parol boş ola bilməz.")
    try:
        with closing(connect_db()) as connection:
            with connection:
                cursor = connection.execute("UPDATE users SET parol_hash = ? WHERE login = ?",
                                            (generate_password_hash(password), username))
                if cursor.rowcount != 1:
                    raise click.ClickException("İstifadəçi tapılmadı.")
    except sqlite3.Error as error:
        raise click.ClickException(f"Baza xətası: {error}") from error
    click.echo("Parol yeniləndi.")


@app.cli.command("sync-permissions")
def sync_permissions():
    """Update role permissions from the team's CSV without resetting users or shifts."""
    try:
        with (ROOT / "docs" / "09_selahiyyet.csv").open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            columns = ["rol", *MODULES]
            if set(reader.fieldnames or []) != set(columns):
                raise click.ClickException("Səlahiyyət CSV sütunları uyğun deyil.")
            rows = list(reader)
        if not rows or any(not row.get("rol") or any(row.get(c) not in {"-", "O", "Y", "T"} for c in MODULES) for row in rows):
            raise click.ClickException("Səlahiyyət CSV məlumatları düzgün deyil.")
        with closing(connect_db()) as connection, connection:
            connection.execute("DELETE FROM permissions")
            connection.executemany(
                'INSERT INTO permissions (rol,novbe,nasazliq,anbar,struktur,istifadeciler) VALUES (?,?,?,?,?,?)',
                [tuple(row[column] for column in columns) for row in rows],
            )
    except (OSError, sqlite3.Error) as error:
        raise click.ClickException(f"Səlahiyyətlər yenilənmədi: {error}") from error
    click.echo("Səlahiyyətlər yeniləndi; istifadəçilər və növbələr saxlanıldı.")


from app.shifts import shifts as shifts_blueprint  # noqa: E402  (circular import-a görə faylın sonunda)
app.register_blueprint(shifts_blueprint)
from . import structure  # noqa: E402
app.register_blueprint(structure.bp)
from app.faults import faults as faults_blueprint  # noqa: E402
app.register_blueprint(faults_blueprint)
from app.fault_pages import fault_pages  # noqa: E402
app.register_blueprint(fault_pages)
from app.plan_live import plan_live  # noqa: E402  E8: planın canlı vəziyyəti
app.register_blueprint(plan_live)
from app.warehouse import warehouse as warehouse_blueprint  # noqa: E402
app.register_blueprint(warehouse_blueprint)
from app.alerts import alerts_bp  # noqa: E402
app.register_blueprint(alerts_bp)
from app.dashboard import dashboard  # noqa: E402
app.register_blueprint(dashboard)
from app.reports import reports as reports_blueprint  # noqa: E402
app.register_blueprint(reports_blueprint)
from app.admin import admin as admin_blueprint  # noqa: E402  İstifadəçilər modulu (admin paneli)
app.register_blueprint(admin_blueprint)
