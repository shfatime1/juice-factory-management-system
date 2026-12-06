from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import generate_password_hash

from app import app
from seed import seed


class FaultTests(unittest.TestCase):
    def test_press_fault_from_report_to_repair(self):
        with tempfile.TemporaryDirectory() as temporary:
            database = Path(temporary) / "factory.db"
            seed(database)
            config = {key: app.config[key] for key in ("DATABASE", "TESTING")}
            self.addCleanup(app.config.update, config)
            app.config.update(DATABASE=database, TESTING=True)
            with closing(sqlite3.connect(database)) as connection, connection:
                connection.execute("UPDATE users SET parol_hash = ?", (generate_password_hash("demo-test"),))
                users = dict(connection.execute("SELECT login,id FROM users"))
                connection.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,status) VALUES (?,?,?,'aciq')",
                                   ("A", users["novbe_reisi_a"], "2026-12-07T08:00:00+04:00"))
                connection.execute("""INSERT INTO shift_checks (shift_id,user_id,post_kodu,bend_id,cavab)
                    SELECT 1,?,'P05',id,'he' FROM checklist WHERE post_kodu='P05'""", (users["operator_a"],))

            operator = self.login("operator_a")
            other_operator = self.login("operator_b")
            chief = self.login("novbe_reisi_a")
            mechanic = self.login("mexanik_a")
            other_mechanic = self.login("mexanik_b")
            self.assertEqual(app.test_client().get("/nasazliq/").status_code, 302)
            self.assertIn(b'href="/nasazliq/"', operator.get("/").data)
            self.assertEqual(mechanic.get("/nasazliq/yeni").status_code, 403)
            self.assertNotIn(b'Z05-PRS-01', other_operator.get("/nasazliq/yeni").data)

            report = {"zona_kodu": "Z05", "qurgu_tag": "Z05-PRS-01", "komponent_tag": "Z05-PRS-01-BR01",
                      "nov_kodu": "N-RUL-02", "tesvir": "Pres rulmaninda titreyis", "dayanma": "he"}
            self.assertEqual(operator.post("/nasazliq/yeni", data=report).status_code, 400)
            self.assertEqual(self.post(other_operator, "/nasazliq/yeni", report).status_code, 400)
            self.assertEqual(self.post(operator, "/nasazliq/yeni", {**report, "nov_kodu": "N-MOT-01"}).status_code, 400)
            opened = self.post(operator, "/nasazliq/yeni", report)
            self.assertEqual(opened.status_code, 302, opened.get_data(as_text=True))
            path = opened.headers["Location"]
            self.assertIn(b"Pres rulmaninda titreyis", chief.get(path).data)
            self.assertIn(b"#1", mechanic.get("/nasazliq/?menim=1&zona=Z05&status=aciq").data)
            self.assertEqual(other_mechanic.get(path).status_code, 404)
            self.assertEqual(self.post(chief, path + "/status", {"status": "qebul_edildi"}).status_code, 403)
            self.assertEqual(self.post(mechanic, path + "/status", {"status": "baglandi"}).status_code, 409)
            for status in ("qebul_edildi", "icrada"):
                self.assertEqual(self.post(mechanic, path + "/status", {"status": status}).status_code, 302)
            self.assertEqual(self.post(mechanic, path + "/status", {"status": "baglandi"}).status_code, 400)
            close = {"status": "baglandi", "sebeb": "Rulman yeyilib", "gorulen_is": "Rulman deyisdirildi", "dayanma_deq": "15"}
            self.assertEqual(self.post(mechanic, path + "/status", {**close, "dayanma_deq": "NaN"}).status_code, 400)
            self.assertEqual(self.post(mechanic, path + "/status", close).status_code, 302)
            self.assertIn(b"Rulman deyisdirildi", operator.get(path).data)
            with closing(sqlite3.connect(database)) as connection:
                actual = connection.execute("SELECT status,texnik_id,dayanma_deq,baglanma FROM faults").fetchone()
                self.assertEqual(actual[:3], ("baglandi", users["mexanik_a"], 15))
                self.assertTrue(actual[3])

    def login(self, username):
        client = app.test_client()
        client.get("/login")
        result = self.post(client, "/login", {"username": username, "password": "demo-test"})
        self.assertEqual(result.status_code, 302)
        return client

    def post(self, client, path, data):
        with client.session_transaction() as session:
            token = session.get("csrf_token")
        if token is None:
            client.get(path.removesuffix("/status"))
            with client.session_transaction() as session:
                token = session["csrf_token"]
        return client.post(path, data={**data, "csrf_token": token})
