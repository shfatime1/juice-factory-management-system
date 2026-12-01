from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import generate_password_hash

import seed
from app import app


class StructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.database = Path(cls.directory.name) / "test.db"
        seed.seed(cls.database)
        cls.old_database = app.config["DATABASE"]
        app.config.update(TESTING=True, DATABASE=cls.database)
        with closing(sqlite3.connect(cls.database)) as connection, connection:
            connection.execute("UPDATE users SET parol_hash = ?", (generate_password_hash("test-password"),))
            cls.allowed = connection.execute(
                "SELECT MIN(u.login) FROM users u JOIN positions p ON u.vezife_kodu = p.kod "
                "JOIN permissions m ON m.rol = p.platforma_rolu WHERE m.struktur IN ('O','Y','T')").fetchone()[0]
            cls.denied = connection.execute(
                "SELECT MIN(u.login) FROM users u JOIN positions p ON u.vezife_kodu = p.kod "
                "JOIN permissions m ON m.rol = p.platforma_rolu WHERE m.struktur = '-'").fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        app.config.update(TESTING=False, DATABASE=cls.old_database)
        cls.directory.cleanup()

    def client_for(self, username):
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        client.post("/login", data={"username": username, "password": "test-password", "csrf_token": token})
        return client

    def test_login_and_permission_are_required(self):
        self.assertEqual(app.test_client().get("/struktur/").status_code, 302)
        self.assertEqual(self.client_for(self.denied).get("/struktur/").status_code, 403)

    def test_zone_equipment_component_chain(self):
        client = self.client_for(self.allowed)
        zones = client.get("/struktur/").get_data(as_text=True)
        self.assertIn("/struktur/zona/Z05", zones)
        zone = client.get("/struktur/zona/Z05").get_data(as_text=True)
        self.assertIn("/struktur/qurgu/Z05-PRS-01", zone)
        equipment = client.get("/struktur/qurgu/Z05-PRS-01").get_data(as_text=True)
        self.assertIn("/struktur/komponent/Z05-PRS-01-M01", equipment)
        card = client.get("/struktur/komponent/Z05-PRS-01-M01").get_data(as_text=True)
        self.assertIn("guc_kW", card)
        self.assertIn("SP-MOT-", card)

    def test_not_stocked_note_and_unknown_codes(self):
        client = self.client_for(self.allowed)
        self.assertIn("Saxlanmır", client.get("/struktur/komponent/Z05-PRS-01-GB01").get_data(as_text=True))
        for url in ("/struktur/zona/Z99", "/struktur/qurgu/yox", "/struktur/komponent/yox"):
            self.assertEqual(client.get(url).status_code, 404, url)

    def test_search_by_tag_and_name(self):
        client = self.client_for(self.allowed)
        self.assertIn("Z05-PRS-01", client.get("/struktur/axtaris?q=z05-prs-01").get_data(as_text=True))
        self.assertIn("Z05-PRS-01", client.get("/struktur/axtaris?q=pres").get_data(as_text=True))
        self.assertIn("Heç nə tapılmadı", client.get("/struktur/axtaris?q=yoxdur-belə-şey").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
