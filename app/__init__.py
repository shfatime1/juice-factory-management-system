from pathlib import Path

from flask import Flask, render_template, send_from_directory

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("home.html")


@app.get("/login")
def login():
    return render_template("login.html")


@app.get("/plan")
def plan():
    return send_from_directory(Path(app.root_path).parent / "docs", "plan.html")
