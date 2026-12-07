from contextlib import closing
from datetime import datetime
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import seed
from app import app
from app.shifts import lab_active, prepare


class ShiftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.tmp.name) / "factory.db"
        seed.seed(cls.db)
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

    def post(self, client, path, data):
        with client.session_transaction() as session:
            token = session["csrf_token"]
        return client.post(path, data={**data, "csrf_token": token})

    def test_full_shift_lifecycle_and_authorization(self):
        chief_a = self.client("novbe_reisi_a")
        chief_b = self.client("novbe_reisi_b")
        operator = self.client("operator_a")
        other = self.client("operator_b")
        chief_a.get("/novbe/")
        self.assertEqual(self.post(chief_a, "/novbe/ac", {"briqada": "A"}).status_code, 302)
        self.assertEqual(self.post(chief_a, "/novbe/ac", {"briqada": "A"}).status_code, 409)
        with patch("app.shifts.lab_active", return_value=False):
            self.assertEqual(self.post(chief_a, "/novbe/laboratoriya-qeydi", {"qeyd": "Keyfiyyet qeyd"}).status_code, 302)
            self.assertEqual(operator.get("/novbe/qebul?post_kodu=P10").status_code, 403)
        self.assertEqual(operator.get("/novbe/qebul?post_kodu=P01").status_code, 200)
        self.assertEqual(other.get("/novbe/qebul?post_kodu=P01").status_code, 403)
        with closing(sqlite3.connect(self.db)) as connection, connection:
            items = connection.execute("SELECT sira,cavab_tipi FROM checklist WHERE post_kodu='P01'").fetchall()
            technician = connection.execute("SELECT id FROM users WHERE login='elektrik_a'").fetchone()[0]
            connection.execute("INSERT INTO faults (qurgu_tag,tesvir,status,nov_kodu,texnik_id) VALUES ('Z01-BNK-01','Test nasazliq','aciq','N-MOT-01',?)", (technician,))
        answers = {f"cavab_{number}": "he" if typ == "he_yox" else "12.5" for number, typ in items}
        first = next(number for number, typ in items if typ == "he_yox")
        answers[f"cavab_{first}"] = "yox"
        answers["post_kodu"] = "P01"
        self.assertEqual(self.post(operator, "/novbe/qebul", answers).status_code, 400)
        answers[f"qeyd_{first}"] = "Yoxlama lazimdir"
        self.assertEqual(self.post(operator, "/novbe/qebul", answers).status_code, 302)
        self.assertEqual(self.post(operator, "/novbe/qebul", answers).status_code, 400)
        handoff = {"novbeti_briqada": "B", "istehsal_miqdari": "1200", "dayanma_deqiqesi": "5",
                   "yarimciq_isler": "Yarimciq", "novbeti_novbeye_qeyd": "Qeyd"}
        self.assertEqual(self.post(operator, "/novbe/tehvil/1", handoff).status_code, 403)
        self.assertEqual(self.post(chief_a, "/novbe/tehvil/1", handoff).status_code, 302)
        handoff_page = chief_b.get("/novbe/tehvil/1").get_data(as_text=True)
        self.assertIn("Test nasazliq", handoff_page)
        self.assertIn("1200 butulka", handoff_page)
        self.assertNotIn("1200.0 butulka", handoff_page)
        self.assertIn("Keyfiyyet qeyd", chief_b.get("/novbe/tehvil/1").get_data(as_text=True))
        self.assertNotIn("Test nasazliq", operator.get("/novbe/tehvil/1").get_data(as_text=True))
        self.assertEqual(self.post(chief_b, "/novbe/ac", {"briqada": "B"}).status_code, 409)
        self.assertEqual(self.post(chief_a, "/novbe/tehvil/1/qebul", {}).status_code, 403)
        self.assertEqual(self.post(chief_b, "/novbe/tehvil/1/qebul", {}).status_code, 302)
        self.assertEqual(self.post(chief_b, "/novbe/ac", {"briqada": "B"}).status_code, 302)
        with closing(sqlite3.connect(self.db)) as connection:
            self.assertEqual(connection.execute("SELECT status FROM shifts ORDER BY id").fetchall(), [("baglandi",), ("aciq",)])
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM shift_checks").fetchone()[0], len(items))
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM shift_events").fetchone()[0], 7)
            self.assertTrue(connection.execute("SELECT tesdiq_vaxti FROM handovers").fetchone()[0])
        result = app.test_cli_runner().invoke(args=["sync-permissions"])
        self.assertEqual(result.exit_code, 0, result.output)
        with closing(sqlite3.connect(self.db)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM shifts").fetchone()[0], 2)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 19)

    def test_lab_schedule(self):
        self.assertTrue(lab_active({"baslama": datetime(2026, 12, 7, 8).isoformat()}))
        self.assertFalse(lab_active({"baslama": datetime(2026, 12, 7, 16).isoformat()}))
        self.assertFalse(lab_active({"baslama": datetime(2026, 12, 6, 8).isoformat()}))

    def test_existing_database_schema_is_upgraded_without_losing_records(self):
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.execute("CREATE TABLE handovers (id INTEGER PRIMARY KEY, qeyd TEXT)")
            connection.execute("INSERT INTO handovers (qeyd) VALUES ('old data')")
            prepare(connection)
            prepare(connection)
            self.assertEqual(connection.execute("SELECT qeyd FROM handovers").fetchone()[0], "old data")
            columns = {row[1] for row in connection.execute("PRAGMA table_info(handovers)")}
            self.assertTrue({"novbeti_briqada", "yarimciq_isler", "tesdiq_vaxti", "nasazliqlar_json"} <= columns)


if __name__ == "__main__":
    unittest.main()
