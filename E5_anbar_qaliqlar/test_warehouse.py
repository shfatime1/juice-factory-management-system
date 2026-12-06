"""E5 testləri: qalıq yalnız hərəkətlərdən hesablanır, minimumdan aşağı qalıq qırmızı göstərilir."""

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import generate_password_hash

import seed
from app import app
from app.warehouse import balances


DEMO_PART = "SP-RUL-0005"          # presin şnek valı rulmanı, 15_qaliqlar.csv-də minimumdadır (3)


class WarehouseStockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.database = Path(cls.directory.name) / "test.db"
        seed.seed(cls.database)
        cls.original = app.config["DATABASE"]
        app.config.update(TESTING=True, DATABASE=cls.database)
        with closing(sqlite3.connect(cls.database)) as connection, connection:
            connection.execute("UPDATE users SET parol_hash=?", (generate_password_hash("password"),))

    @classmethod
    def tearDownClass(cls):
        app.config.update(TESTING=False, DATABASE=cls.original)
        cls.directory.cleanup()

    def setUp(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("DELETE FROM stock_moves WHERE nov <> 'ilkin_qaliq'")

    def client(self, username):
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post("/login", data={"username": username, "password": "password", "csrf_token": token})
        self.assertEqual(response.status_code, 302)
        return client

    def balance(self, code):
        with closing(sqlite3.connect(self.database)) as connection:
            connection.row_factory = sqlite3.Row
            return balances(connection, code)[0]

    def add_move(self, code, quantity, kind):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("INSERT INTO stock_moves (ehtiyat_hisse_kodu, miqdar, nov) VALUES (?,?,?)",
                               (code, quantity, kind))

    def test_balance_is_sum_of_moves(self):
        with closing(sqlite3.connect(self.database)) as connection:
            connection.row_factory = sqlite3.Row
            rows = {row["kod"]: row for row in balances(connection)}
            totals = dict(connection.execute(
                "SELECT ehtiyat_hisse_kodu, SUM(miqdar) FROM stock_moves GROUP BY ehtiyat_hisse_kodu"))
            parts = connection.execute("SELECT COUNT(*) FROM spare_parts").fetchone()[0]
        self.assertEqual(len(rows), parts)                   # hər ehtiyat hissə ekrandadır
        for code, total in totals.items():
            self.assertEqual(rows[code]["qaliq"], total)
        start = self.balance(DEMO_PART)["qaliq"]
        self.add_move(DEMO_PART, 2, "medaxil")
        self.add_move(DEMO_PART, -1, "mexaric")
        self.add_move(DEMO_PART, -1, "inventar")
        self.assertEqual(self.balance(DEMO_PART)["qaliq"], start + 2 - 1 - 1)

    def test_below_minimum_is_red(self):
        self.assertFalse(self.balance(DEMO_PART)["asagi"])     # qalıq = min, hələ aşağı deyil
        page = self.client("anbardar").get("/anbar/").get_data(as_text=True)
        self.assertIn(DEMO_PART, page)
        self.assertNotIn('class="stock-low"', page)
        self.add_move(DEMO_PART, -1, "mexaric")
        self.assertTrue(self.balance(DEMO_PART)["asagi"])
        page = self.client("anbardar").get("/anbar/").get_data(as_text=True)
        self.assertIn('class="stock-low"', page)
        low_only = self.client("anbardar").get("/anbar/?asagi=1").get_data(as_text=True)
        self.assertIn(DEMO_PART, low_only)
        self.assertNotIn("SP-MOT-0001", low_only)
        self.assertIn(DEMO_PART, self.client("anbardar").get("/anbar/?q=22210").get_data(as_text=True))

    def test_access_follows_permission_matrix(self):
        for login in ("anbardar", "bas_muhendis", "mexanik_a", "elektrik_a"):
            client = self.client(login)
            self.assertEqual(client.get("/anbar/").status_code, 200)
            self.assertIn('href="/anbar/"', client.get("/").get_data(as_text=True))
        for login in ("operator_a", "laborant", "novbe_reisi_a"):
            self.assertEqual(self.client(login).get("/anbar/").status_code, 403)
        self.assertEqual(app.test_client().get("/anbar/").status_code, 302)   # girişsiz -> login


if __name__ == "__main__":
    unittest.main()
