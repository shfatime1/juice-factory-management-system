from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from werkzeug.security import generate_password_hash

import seed
from app import app


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.tmp.name) / "factory.db"
        seed.seed(cls.db)
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        subprocess.run([sys.executable, "seed_demo.py", "--database", str(cls.db)],
                       check=True, capture_output=True, env=env)
        cls.original = app.config["DATABASE"]
        app.config.update(TESTING=True, DATABASE=cls.db)
        with closing(sqlite3.connect(cls.db)) as connection, connection:
            connection.execute("UPDATE users SET parol_hash=?", (generate_password_hash("password"),))

    @classmethod
    def tearDownClass(cls):
        app.config.update(TESTING=False, DATABASE=cls.original)
        cls.tmp.cleanup()

    def client(self, login):
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post("/login", data={"username": login, "password": "password", "csrf_token": token})
        self.assertEqual(response.status_code, 302)
        return client

    def test_report_for_leader_and_chief(self):
        for login in ("novbe_reisi_a", "bas_muhendis"):
            page = self.client(login).get("/novbe/hesabat/1")
            self.assertEqual(page.status_code, 200, login)
            text = page.get_data(as_text=True)
            self.assertIn("Növbə hesabatı", text)
            self.assertIn("butulka", text)
            self.assertNotIn(".0 butulka", text)

    def test_list_and_missing_shift(self):
        client = self.client("novbe_reisi_a")
        self.assertEqual(client.get("/novbe/hesabat/").status_code, 200)
        self.assertEqual(client.get("/novbe/hesabat/999").status_code, 404)

    def test_other_roles_are_denied(self):
        for login in ("operator_a", "elektrik_a", "laborant", "anbardar", "admin"):
            self.assertEqual(self.client(login).get("/novbe/hesabat/1").status_code, 403, login)

    def test_panel_has_report_button(self):
        text = self.client("novbe_reisi_a").get("/novbe/").get_data(as_text=True)
        self.assertIn("Növbə hesabatı", text)
        text = self.client("operator_a").get("/novbe/").get_data(as_text=True)
        self.assertNotIn("Növbə hesabatı", text)


if __name__ == "__main__":
    unittest.main()
