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
from werkzeug.security import check_password_hash, generate_password_hash


ROOT = Path(__file__).resolve().parent.parent
app = Flask(__name__)
app.config.update(DATABASE=Path(os.environ.get("FACTORY_DATABASE", ROOT / "data" / "factory.db")), SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax")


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
LEVELS = {"read": {"O", "Y", "T"}, "write": {"Y", "T"}, "approve": {"T"}}


def connect_db():
    uri = Path(current_app.config["DATABASE"]).resolve().as_uri() + "?mode=rw"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    return connection


class User(UserMixin):
    def __init__(self, row):
        self.id = str(row["id"])
        self.name = row["ad"]
        self.role = row["platforma_rolu"]
        self.password_hash = row["parol_hash"]


def find_user(column, value):
    if column not in {"id", "login"}:
        raise ValueError("Invalid user lookup")
    with closing(connect_db()) as connection:
        row = connection.execute(
            f"SELECT users.*, positions.platforma_rolu FROM users "
            f"JOIN positions ON users.vezife_kodu = positions.kod WHERE users.{column} = ?",
            (value,),
        ).fetchone()
    return User(row) if row else None


@login_manager.user_loader
def load_user(user_id):
    try:
        return find_user("id", user_id)
    except sqlite3.Error:
        return None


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
                "anbar": "warehouse.index"}


def warehouse_label(label):
    """Anbardar və baş mühəndisə minimumdan aşağı qalıqların sayını göstərir."""
    from app.warehouse import ALERT_ROLES, low_stock
    if current_user.role not in ALERT_ROLES:
        return label
    try:
        with closing(connect_db()) as connection:
            count = len(low_stock(connection))
    except sqlite3.Error:
        return label
    return f"{label} ({count} xəbərdarlıq)" if count else label


@app.context_processor
def layout_context():
    navigation = []
    if current_user.is_authenticated:
        navigation.append({"label": "Zavod planı", "url": url_for("plan")})
        for module, label in MODULES.items():
            if can_access(current_user, module):
                if module == "anbar":
                    label = warehouse_label(label)
                navigation.append({"label": label, "url": url_for(LIVE_MODULES[module]) if module in LIVE_MODULES else None})
        if current_user.role == "baş_muhendis":
            navigation.append({"label": "İdarə paneli", "url": url_for("dashboard.index")})
        if current_user.role in {"baş_muhendis", "novbe_reisi", "anbardar"}:
            navigation.append({"label": "Xəbərdarlıqlar", "url": url_for("alerts.index")})
    return {"account": current_user if current_user.is_authenticated else None,
            "navigation": navigation, "logout_url": url_for("logout"), "csrf_token": csrf_token}


@app.route("/")
def home():
    return render_template("home.html")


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
            session.clear()
            login_user(user)
            return redirect(url_for("home"))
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
    return send_from_directory(ROOT / "docs", "plan.html")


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
from app.shifts import shifts as shifts_blueprint
app.register_blueprint(shifts_blueprint)
from . import structure  # noqa: E402  (circular import-a görə faylın sonunda)
app.register_blueprint(structure.bp)
from app.faults import faults as faults_blueprint
app.register_blueprint(faults_blueprint)
from app.fault_pages import fault_pages
app.register_blueprint(fault_pages)
from app.plan_live import plan_live  # E8: planın canlı vəziyyəti
app.register_blueprint(plan_live)
from app.warehouse import warehouse as warehouse_blueprint
app.register_blueprint(warehouse_blueprint)
from app.alerts import alerts_bp
app.register_blueprint(alerts_bp)
from app.dashboard import dashboard
app.register_blueprint(dashboard)

from app.reports import reports as reports_blueprint
app.register_blueprint(reports_blueprint)
