from contextlib import closing, redirect_stdout
from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest

import seed
from app import app
from app.alerts import alerts
from app.shifts import LOCAL_TZ


class AlertTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.database = Path(cls.directory.name) / "test.db"
        with redirect_stdout(StringIO()):
            seed.seed(cls.database)
        cls.previous = app.config["DATABASE"]
        app.config.update(TESTING=True, DATABASE=cls.database)

    @classmethod
    def tearDownClass(cls):
        app.config.update(TESTING=False, DATABASE=cls.previous)
        cls.directory.cleanup()

    def setUp(self):
        self.connection = sqlite3.connect(self.database)
        self.connection.row_factory = sqlite3.Row
        self.addCleanup(self.connection.close)
        self.connection.execute("DELETE FROM faults")
        self.connection.execute("DELETE FROM shifts")
        self.connection.execute("DELETE FROM stock_moves WHERE nov <> 'ilkin_qaliq'")
        self.connection.commit()
        self.moment = datetime(2026, 12, 10, 12, tzinfo=LOCAL_TZ)

    def fault(self, tag, moment):
        self.connection.execute("INSERT INTO faults (qurgu_tag, acilma, status) VALUES (?, ?, 'aciq')",
                                (tag, moment.isoformat()))

    def test_repeated_fault_threshold_window_and_equipment(self):
        self.fault("Q1", self.moment - timedelta(days=7))
        self.fault("Q1", self.moment - timedelta(days=1))
        self.fault("Q1", self.moment - timedelta(days=7, seconds=1))
        self.fault("Q1", self.moment + timedelta(seconds=1))
        self.fault("Q2", self.moment)
        self.assertEqual(alerts(self.connection, self.moment, stock=False, handovers=False), [])
        self.fault("Q1", self.moment)
        result = alerts(self.connection, self.moment, stock=False, handovers=False)
        self.assertEqual(result, [{"nov": "tekrar_nasazliq", "qurgu_tag": "Q1", "say": 3}])

    def test_stock_minimum_and_delay_boundary(self):
        code = "SP-RUL-0005"  # ilkin qalıq 3, minimum 3
        self.connection.execute("INSERT INTO stock_moves (ehtiyat_hisse_kodu, miqdar, nov) VALUES (?, -1, 'mexaric')", (code,))
        start = self.moment - timedelta(hours=8, minutes=29, seconds=59)
        self.connection.execute("INSERT INTO shifts (briqada, baslama, status) VALUES ('A', ?, 'aciq')", (start.isoformat(),))
        result = alerts(self.connection, self.moment, faults=False)
        self.assertEqual([item["nov"] for item in result], ["asagi_qaliq"])
        result = alerts(self.connection, self.moment + timedelta(seconds=1), faults=False)
        self.assertEqual([item["nov"] for item in result], ["asagi_qaliq", "geciken_tehvil"])
        self.assertEqual(result[-1]["deqiqe"], 30)
        self.connection.execute("UPDATE shifts SET status='tehvil_gozleyir'")
        self.assertEqual(alerts(self.connection, self.moment + timedelta(seconds=1), faults=False, stock=False)[0]["nov"], "geciken_tehvil")
        self.connection.execute("UPDATE shifts SET status='baglandi'")
        self.assertEqual(alerts(self.connection, self.moment + timedelta(seconds=1), faults=False, stock=False), [])
        self.connection.execute("INSERT INTO stock_moves (ehtiyat_hisse_kodu, miqdar, nov) VALUES (?, 1, 'medaxil')", (code,))
        self.assertEqual(alerts(self.connection, self.moment, faults=False, handovers=False), [])

    def test_page_roles_and_module_permissions(self):
        now = datetime.now(LOCAL_TZ)
        for days in (0, 1, 2):
            self.fault("Q-TEST", now - timedelta(days=days))
        self.connection.execute("INSERT INTO stock_moves (ehtiyat_hisse_kodu, miqdar, nov) VALUES ('SP-RUL-0005', -1, 'mexaric')")
        self.connection.execute("INSERT INTO shifts (briqada, baslama, status) VALUES ('A', ?, 'aciq')",
                                ((now - timedelta(hours=9)).isoformat(),))
        self.connection.commit()
        self.assertEqual(app.test_client().get('/xeberdarliqlar/').status_code, 302)
        for login, expected, hidden in (
            ("bas_muhendis", ("Təkrar nasazlıq", "Az qalıq", "Gecikən təhvil"), ()),
            ("novbe_reisi_a", ("Təkrar nasazlıq", "Gecikən təhvil"), ("Az qalıq",)),
            ("anbardar", ("Az qalıq",), ("Təkrar nasazlıq", "Gecikən təhvil")),
        ):
            with self.subTest(login=login):
                user_id = self.connection.execute("SELECT id FROM users WHERE login=?", (login,)).fetchone()[0]
                client = app.test_client()
                with client.session_transaction() as session:
                    session["_user_id"] = str(user_id)
                    session["_fresh"] = True
                response = client.get("/xeberdarliqlar/")
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                for text in expected:
                    self.assertIn(text, page)
                for text in hidden:
                    self.assertNotIn(text, page)
        operator = self.connection.execute("SELECT id FROM users WHERE login='operator_a'").fetchone()[0]
        client = app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = str(operator)
            session["_fresh"] = True
        self.assertEqual(client.get("/xeberdarliqlar/").status_code, 403)


if __name__ == "__main__":
    unittest.main()
