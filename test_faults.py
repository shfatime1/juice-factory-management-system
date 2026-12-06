from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import generate_password_hash

import seed
from app import app
from app.faults import prepare
from app.shifts import open_faults


class FaultTests(unittest.TestCase):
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
            connection.execute("UPDATE users SET briqada='A' WHERE login='elektrik_a'")
            connection.execute("UPDATE users SET briqada='B' WHERE login='elektrik_b'")
            for table in ("fault_events", "faults", "shift_checks", "shifts"):
                connection.execute(f"DELETE FROM {table}")
            leader = connection.execute("SELECT id FROM users WHERE login='novbe_reisi_a'").fetchone()[0]
            operator = connection.execute("SELECT id FROM users WHERE login='operator_a'").fetchone()[0]
            shift = connection.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,status) VALUES ('A',?,'2026-12-07T08:00:00+04:00','aciq')", (leader,)).lastrowid
            checklist_id = connection.execute("SELECT id FROM checklist WHERE post_kodu='P01' LIMIT 1").fetchone()[0]
            connection.execute("INSERT INTO shift_checks (shift_id,user_id,post_kodu,bend_id,cavab) VALUES (?,?,'P01',?,'he')", (shift, operator, checklist_id))
        self.data = {"zona_kodu": "Z01", "qurgu_tag": "Z01-BNK-01", "komponent_tag": "Z01-BNK-01-M01",
                     "nov_kodu": "N-MOT-01", "tesvir": "Nasos dayandi", "dayanma": "he"}

    def client(self, username):
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        self.assertEqual(client.post("/login", data={"username": username, "password": "password", "csrf_token": token}).status_code, 302)
        return client

    def post(self, client, url, data=None):
        response = client.get("/api/nasazliqlar/csrf")
        self.assertEqual(response.status_code, 200)
        return client.post(url, json=data, headers={"X-CSRF-Token": response.json["csrf_token"]})

    def test_screens_follow_api_access_and_repair_actions(self):
        operator = self.client("operator_a")
        self.assertIn(b'href="/nasazliq/"', operator.get("/").data)
        filters = operator.get("/nasazliq/").data
        self.assertIn(b'value="Z01-BNK-01"', filters)
        self.assertNotIn(b'value="Z05-PRS-01"', filters)
        self.assertIn(b'value="Z01"', filters)
        self.assertNotIn(b'value="Z05"', filters)
        other_operator = self.client("operator_b")
        self.assertNotIn(b'value="Z01-BNK-01"', other_operator.get("/nasazliq/").data)
        self.assertIn(b'value="Z05-PRS-01"', self.client("novbe_reisi_a").get("/nasazliq/").data)
        form = operator.get("/nasazliq/yeni").get_data(as_text=True)
        self.assertIn('action="/api/nasazliqlar"', form)
        self.assertIn('value="Z01-BNK-01"', form)
        self.assertNotIn('value="Z05-PRS-01"', form)
        data = {**self.data, "dayanma": "yox"}
        response = self.post(operator, "/api/nasazliqlar", data)
        self.assertEqual(response.status_code, 201)
        fault_id = response.json["nasazliq"]["id"]
        api = f"/api/nasazliqlar/{fault_id}"
        card = f"/nasazliq/{fault_id}"
        results = operator.get("/nasazliq/?status=aciq&zona_kodu=Z01&menim=1")
        self.assertIn(f'href="{card}"'.encode(), results.data)
        self.assertNotIn(f'href="{card}"'.encode(), operator.get("/nasazliq/?status=baglandi").data)
        self.assertEqual(other_operator.get(card).status_code, 403)
        self.assertNotIn(b'data-fault-api', operator.get(card).data)

        technician = self.client("elektrik_a")
        for action in ("qebul", "icra", "bagla"):
            page = technician.get(card).get_data(as_text=True)
            self.assertIn(f'action="{api}/{action}"', page)
            if action == "bagla":
                self.assertIn('value="0" readonly', page)
                payload = {"sebeb": "Açar", "gorulen_is": "Dəyişdirildi", "dayanma_deq": 0}
            else:
                payload = None
            self.assertEqual(self.post(technician, f"{api}/{action}", payload).status_code, 200)
        closed = operator.get(card).get_data(as_text=True)
        self.assertIn("Bağlandı", closed)
        self.assertIn("Dəyişdirildi", closed)
        self.assertIn("0 dəq", closed)
        self.assertIn("Status tarixçəsi", closed)

    def test_full_lifecycle_assignment_and_shift_integration(self):
        operator = self.client("operator_a")
        choices = operator.get("/api/nasazliqlar/secimler").json
        self.assertIn("Z01-BNK-01", [e["tag"] for e in choices["qurgular"]])
        self.assertNotIn("Z05-PRS-01", [e["tag"] for e in choices["qurgular"]])
        created = self.post(operator, "/api/nasazliqlar", self.data)
        self.assertEqual(created.status_code, 201)
        fault = created.json["nasazliq"]
        self.assertEqual(fault["status"], "aciq")
        self.assertEqual(fault["zona_kodu"], "Z01")
        with closing(sqlite3.connect(self.database)) as connection:
            technician = connection.execute("SELECT login FROM users WHERE id=?", (fault["texnik_id"],)).fetchone()[0]
        self.assertEqual(technician, "elektrik_a")
        fault_id = fault["id"]
        with app.test_request_context(), closing(sqlite3.connect(self.database)) as connection:
            connection.row_factory = sqlite3.Row
            self.assertEqual([f["id"] for f in open_faults(connection)], [fault_id])
        self.assertEqual(self.client("operator_b").get(f"/api/nasazliqlar/{fault_id}").status_code, 403)
        self.assertEqual(self.client("elektrik_b").get(f"/api/nasazliqlar/{fault_id}").status_code, 403)
        self.assertEqual(self.client("laborant").get("/api/nasazliqlar").status_code, 403)
        electrician = self.client("elektrik_a")
        self.assertEqual(len(electrician.get('/api/nasazliqlar?menim=1').json['nasazliqlar']), 1)
        self.assertEqual(self.post(electrician, f"/api/nasazliqlar/{fault_id}/icra").status_code, 409)
        self.assertEqual(self.post(electrician, f"/api/nasazliqlar/{fault_id}/qebul").json["nasazliq"]["status"], "qebul_edildi")
        self.assertEqual(self.post(electrician, f"/api/nasazliqlar/{fault_id}/qebul").status_code, 409)
        self.assertEqual(self.post(electrician, f"/api/nasazliqlar/{fault_id}/icra").json["nasazliq"]["status"], "icrada")
        self.assertEqual(self.post(electrician, f"/api/nasazliqlar/{fault_id}/bagla", {"sebeb": "", "gorulen_is": "Temir", "dayanma_deq": 2}).status_code, 400)
        closed = self.post(electrician, f"/api/nasazliqlar/{fault_id}/bagla", {"sebeb": "Sira", "gorulen_is": "Temir", "dayanma_deq": 2})
        self.assertEqual(closed.json["nasazliq"]["status"], "baglandi")
        detail = operator.get(f"/api/nasazliqlar/{fault_id}").json
        self.assertEqual([x['status'] for x in detail['tarixce']], ['aciq', 'qebul_edildi', 'icrada', 'baglandi'])
        with app.test_request_context(), closing(sqlite3.connect(self.database)) as connection:
            connection.row_factory = sqlite3.Row
            self.assertEqual(open_faults(connection), [])

    def test_validation_and_privacy(self):
        operator = self.client("operator_a")
        self.assertEqual(operator.post("/api/nasazliqlar", json=self.data).status_code, 400)
        for update, code in (({"zona_kodu": "Z02"}, 400), ({"qurgu_tag": "Z05-PRS-01"}, 403),
                             ({"komponent_tag": "Z01-BNK-01-GB01"}, 400), ({"dayanma": "maybe"}, 400)):
            self.assertEqual(self.post(operator, "/api/nasazliqlar", {**self.data, **update}).status_code, code)
        other = self.client("operator_b")
        self.assertEqual(self.post(other, "/api/nasazliqlar", self.data).status_code, 403)
        created = self.post(operator, "/api/nasazliqlar", self.data).json["nasazliq"]
        fault_id = created["id"]
        warehouse = self.client("anbardar")
        self.assertEqual(warehouse.get(f"/api/nasazliqlar/{fault_id}").status_code, 403)
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("INSERT INTO stock_moves (nasazliq_id,miqdar) VALUES (?, -1)", (fault_id,))
        self.assertEqual(warehouse.get(f"/api/nasazliqlar/{fault_id}").status_code, 200)
        self.assertEqual(self.client("bas_muhendis").get(f"/api/nasazliqlar/{fault_id}").status_code, 200)

    def test_missing_or_ambiguous_technician_is_not_silently_assigned(self):
        operator = self.client("operator_a")
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE users SET briqada='B' WHERE login='elektrik_a'")
        self.assertEqual(self.post(operator, "/api/nasazliqlar", self.data).status_code, 409)
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE users SET briqada='A' WHERE login IN ('elektrik_a','elektrik_b')")
        self.assertEqual(self.post(operator, "/api/nasazliqlar", self.data).status_code, 409)

    def test_old_database_upgrade_does_not_delete_faults(self):
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.execute("CREATE TABLE faults (id INTEGER PRIMARY KEY, tesvir TEXT)")
            connection.execute("INSERT INTO faults (tesvir) VALUES ('existing')")
            prepare(connection)
            prepare(connection)
            self.assertEqual(connection.execute("SELECT tesvir FROM faults").fetchone()[0], 'existing')
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM fault_events").fetchone()[0], 0)

    def test_shift_leader_can_open_but_no_open_shift_blocks_creation(self):
        chief = self.client("novbe_reisi_a")
        self.assertEqual(self.post(chief, "/api/nasazliqlar", self.data).status_code, 201)
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE shifts SET status='baglandi'")
        self.assertEqual(self.post(chief, "/api/nasazliqlar", self.data).status_code, 409)


if __name__ == "__main__":
    unittest.main()
