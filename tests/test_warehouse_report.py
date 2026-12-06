"""F5 testləri: sərfiyyat (hissə, miqdar, qurğu) və sifariş siyahısı (max − qalıq)."""

from contextlib import closing
from datetime import date
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import generate_password_hash

import seed
from app import app
from app.warehouse import balances, consumption, order_list


DEMO_PART = "SP-RUL-0005"          # presin rulmanı: min 3, max 6, başlanğıc qalıq 3


class WarehouseReportTests(unittest.TestCase):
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
            connection.execute("DELETE FROM faults")
            connection.execute("DELETE FROM stock_moves WHERE nov <> 'ilkin_qaliq'")
            mechanic = connection.execute("SELECT id FROM users WHERE login='mexanik_a'").fetchone()[0]
            press1 = connection.execute(
                "INSERT INTO faults (komponent_tag, qurgu_tag, status) VALUES ('Z05-PRS-01-BR01','Z05-PRS-01','baglandi')"
            ).lastrowid
            press2 = connection.execute(
                "INSERT INTO faults (komponent_tag, qurgu_tag, status) VALUES ('Z05-PRS-02-BR01','Z05-PRS-02','icrada')"
            ).lastrowid
            moves = [
                (DEMO_PART, -1, "mexaric", press1, "2026-12-01T10:00:00+04:00"),
                (DEMO_PART, -1, "mexaric", press1, "2026-12-03T11:00:00+04:00"),
                (DEMO_PART, -1, "mexaric", press2, "2026-12-05T09:00:00+04:00"),
                ("SP-YAG-0003", -0.5, "mexaric", press2, "2026-12-05T09:30:00+04:00"),
                (DEMO_PART, 2, "medaxil", None, "2026-12-04T12:00:00+04:00"),   # sərfiyyata düşmür
            ]
            connection.executemany("INSERT INTO stock_moves (ehtiyat_hisse_kodu, miqdar, nov, nasazliq_id, user_id, vaxt) "
                                   "VALUES (?,?,?,?,?,?)", [m[:4] + (mechanic, m[4]) for m in moves])

    def connection(self):
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        return closing(connection)

    def client(self, username):
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post("/login", data={"username": username, "password": "password", "csrf_token": token})
        self.assertEqual(response.status_code, 302)
        return client

    def test_consumption_by_part_and_equipment(self):
        with self.connection() as connection:
            rows = {(r["kod"], r["qurgu_tag"]): r for r in consumption(connection)}
        self.assertEqual(rows[(DEMO_PART, "Z05-PRS-01")]["miqdar"], 2)
        self.assertEqual(rows[(DEMO_PART, "Z05-PRS-01")]["nasazliq_sayi"], 1)
        self.assertEqual(rows[(DEMO_PART, "Z05-PRS-02")]["miqdar"], 1)
        self.assertEqual(rows[("SP-YAG-0003", "Z05-PRS-02")]["miqdar"], 0.5)
        self.assertEqual(len(rows), 3)                       # mədaxil sərfiyyata düşmür

    def test_consumption_date_filter(self):
        with self.connection() as connection:
            rows = consumption(connection, date(2026, 12, 3), date(2026, 12, 4))
        self.assertEqual([(r["kod"], r["qurgu_tag"], r["miqdar"]) for r in rows], [(DEMO_PART, "Z05-PRS-01", 1)])

    def test_order_list_matches_balances(self):
        with self.connection() as connection:
            orders = {o["kod"]: o for o in order_list(connection)}
            for item in balances(connection):
                if item["qaliq"] < item["min_qaliq"]:
                    self.assertIn(item["kod"], orders)
                    self.assertEqual(orders[item["kod"]]["sifaris"], item["max_qaliq"] - item["qaliq"])
                else:
                    self.assertNotIn(item["kod"], orders)
            demo = balances(connection, DEMO_PART)[0]
        self.assertEqual(demo["qaliq"], 2)                   # 3 − 3 + 2
        self.assertEqual(orders[DEMO_PART]["sifaris"], 4)    # max 6 − qalıq 2

    def test_report_page_and_access(self):
        page = self.client("anbardar").get("/anbar/hesabat").get_data(as_text=True)
        self.assertIn("Sifariş siyahısı", page)
        self.assertIn("Sərfiyyat", page)
        self.assertIn(DEMO_PART, page)
        self.assertIn("Z05-PRS-02", page)
        filtered = self.client("bas_muhendis").get("/anbar/hesabat?baslama=2026-12-03&bitme=2026-12-04")
        self.assertEqual(filtered.status_code, 200)
        self.assertNotIn("Z05-PRS-02 ·", filtered.get_data(as_text=True))
        self.assertIn('href="/anbar/hesabat"', self.client("anbardar").get("/anbar/").get_data(as_text=True))
        self.assertEqual(self.client("anbardar").get("/anbar/hesabat?baslama=yanlis").status_code, 400)
        self.assertEqual(self.client("anbardar").get("/anbar/hesabat?baslama=2026-12-05&bitme=2026-12-01").status_code, 400)
        self.assertEqual(self.client("operator_a").get("/anbar/hesabat").status_code, 403)


if __name__ == "__main__":
    unittest.main()
