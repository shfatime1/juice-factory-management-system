"""İstifadəçilər modulu (admin paneli): hesab yaratma, parol, rol/briqada, bloklama, jurnal."""

from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import check_password_hash, generate_password_hash

import seed
from app import app


class AdminTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.database = Path(cls.directory.name) / "test.db"
        with redirect_stdout(StringIO()):
            seed.seed(cls.database)
        cls.previous = app.config["DATABASE"]
        app.config.update(TESTING=True, DATABASE=cls.database)
        with closing(sqlite3.connect(cls.database)) as connection, connection:
            connection.execute("UPDATE users SET parol_hash = ?", (generate_password_hash("test-password"),))

    @classmethod
    def tearDownClass(cls):
        app.config.update(TESTING=False, DATABASE=cls.previous)
        cls.directory.cleanup()

    def setUp(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("DELETE FROM users WHERE login LIKE 'yeni_%'")
            connection.execute("UPDATE users SET aktiv = 1")
            for table in ("faults", "shifts", "user_events"):
                connection.execute(f"DELETE FROM {table}")

    def query(self, sql, *args):
        with closing(sqlite3.connect(self.database)) as connection:
            connection.row_factory = sqlite3.Row
            return connection.execute(sql, args).fetchall()

    def user_id(self, login):
        return self.query("SELECT id FROM users WHERE login=?", login)[0]["id"]

    def client(self, login, password="test-password"):
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post("/login", data={"username": login, "password": password, "csrf_token": token})
        self.assertEqual(response.status_code, 302, login)
        return client

    def token(self, client):
        client.get("/")
        with client.session_transaction() as session:
            return session["csrf_token"]

    def post(self, client, url, **data):
        return client.post(url, data={**data, "csrf_token": self.token(client)}, follow_redirects=True)

    # --- giriş və səlahiyyət -----------------------------------------------------------

    def test_only_admin_sees_and_opens_module(self):
        self.assertEqual(app.test_client().get("/istifadeciler/").status_code, 302)
        for login in ("operator_a", "novbe_reisi_a", "bas_muhendis", "anbardar", "laborant", "mexanik_a"):
            with self.subTest(login=login):
                client = self.client(login)
                self.assertEqual(client.get("/istifadeciler/").status_code, 403)
                self.assertNotIn('data-module="istifadeciler"', client.get("/").get_data(as_text=True))
        admin = self.client("admin")
        page = admin.get("/istifadeciler/").get_data(as_text=True)
        self.assertEqual(admin.get("/istifadeciler/").status_code, 200)
        self.assertIn('data-module="istifadeciler"', admin.get("/").get_data(as_text=True))
        for login in ("operator_a", "bas_muhendis", "admin"):
            self.assertIn(login, page)
        self.assertEqual(admin.get("/istifadeciler/selahiyyetler").status_code, 200)
        self.assertEqual(admin.get("/istifadeciler/jurnal").status_code, 200)
        self.assertEqual(admin.get("/istifadeciler/999").status_code, 404)
        # Admin başqa bölmələri görmür (09_selahiyyet.csv).
        self.assertEqual(admin.get("/novbe/").status_code, 403)
        self.assertEqual(admin.get("/anbar/").status_code, 403)

    # --- hesab yaratma -----------------------------------------------------------------

    def test_create_user_with_password_and_team_rules(self):
        admin = self.client("admin")
        # Növbəli vəzifə briqadasız qəbul edilmir.
        response = admin.post("/istifadeciler/yeni", data={"login": "yeni_oper", "ad": "Test Operator", "vezife_kodu": "OPER",
                                                           "briqada": "", "csrf_token": self.token(admin)})
        self.assertEqual(response.status_code, 400)
        self.assertIn("briqada", response.get_data(as_text=True))
        # Gündüz vəzifəsinə briqada verilmir.
        response = admin.post("/istifadeciler/yeni", data={"login": "yeni_lab", "ad": "Test Laborant", "vezife_kodu": "LABORANT",
                                                           "briqada": "A", "csrf_token": self.token(admin)})
        self.assertEqual(response.status_code, 400)
        # Pis login və qısa parol.
        for bad in ({"login": "Yeni Oper"}, {"parol": "123", "parol2": "123"}, {"parol": "uzun-parol-1", "parol2": "uzun-parol-2"}):
            data = {"login": "yeni_oper", "ad": "Test Operator", "vezife_kodu": "OPER", "briqada": "A", **bad}
            self.assertEqual(admin.post("/istifadeciler/yeni", data={**data, "csrf_token": self.token(admin)}).status_code, 400, bad)
        # Düzgün hesab.
        response = self.post(admin, "/istifadeciler/yeni", login="yeni_oper", ad="Test Operator", vezife_kodu="OPER",
                             briqada="A", parol="gizli-parol-1", parol2="gizli-parol-1")
        self.assertEqual(response.status_code, 200)
        row = self.query("SELECT * FROM users WHERE login='yeni_oper'")[0]
        self.assertEqual((row["ad"], row["vezife_kodu"], row["briqada"], row["aktiv"]), ("Test Operator", "OPER", "A", 1))
        self.assertTrue(check_password_hash(row["parol_hash"], "gizli-parol-1"))
        self.assertEqual(self.query("SELECT action FROM user_events WHERE user_id=?", row["id"])[0]["action"], "yaradildi")
        # Yeni hesab daxil olur və operator kimi menyu görür.
        page = self.client("yeni_oper", "gizli-parol-1").get("/").get_data(as_text=True)
        self.assertIn('data-module="nasazliq"', page)
        self.assertNotIn('data-module="istifadeciler"', page)
        # Eyni login təkrar yaradılmır.
        response = admin.post("/istifadeciler/yeni", data={"login": "yeni_oper", "ad": "X", "vezife_kodu": "OPER", "briqada": "B",
                                                           "csrf_token": self.token(admin)})
        self.assertEqual(response.status_code, 400)
        # Parolsuz hesab yaranır, amma daxil ola bilmir.
        self.post(admin, "/istifadeciler/yeni", login="yeni_anbar", ad="Test Anbardar", vezife_kodu="ANBARDAR", briqada="")
        self.assertIsNone(self.query("SELECT parol_hash FROM users WHERE login='yeni_anbar'")[0]["parol_hash"])
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        self.assertEqual(client.post("/login", data={"username": "yeni_anbar", "password": "", "csrf_token": token}).status_code, 200)

    # --- parol, rol, briqada -----------------------------------------------------------

    def test_password_reset_and_edit(self):
        admin = self.client("admin")
        target = self.user_id("operator_b")
        page = self.post(admin, f"/istifadeciler/{target}/parol", parol="yeni-parol-99", parol2="yeni-parol-99")
        self.assertIn("yeni parol", page.get_data(as_text=True))
        self.assertEqual(self.client("operator_b", "yeni-parol-99").get("/").status_code, 200)
        self.assertIn("Parollar eyni deyil", self.post(admin, f"/istifadeciler/{target}/parol", parol="abcdefgh1", parol2="abcdefgh2").get_data(as_text=True))
        # Ad və briqada dəyişir, jurnala yazılır.
        self.post(admin, f"/istifadeciler/{target}", ad="Vüqar Əhmədov (B)", vezife_kodu="OPER", briqada="C")
        row = self.query("SELECT ad, briqada FROM users WHERE id=?", target)[0]
        self.assertEqual((row["ad"], row["briqada"]), ("Vüqar Əhmədov (B)", "C"))
        self.assertIn("briqada: B → C", self.query("SELECT details FROM user_events WHERE user_id=? AND action='deyisdirildi'", target)[0]["details"])
        self.post(admin, f"/istifadeciler/{target}", ad="Vüqar Əhmədov", vezife_kodu="OPER", briqada="B")
        # Admin öz vəzifəsini dəyişə bilmir.
        me = self.user_id("admin")
        response = admin.post(f"/istifadeciler/{me}", data={"ad": "Əli Hüseynov", "vezife_kodu": "OPER", "briqada": "A",
                                                            "csrf_token": self.token(admin)})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.query("SELECT vezife_kodu FROM users WHERE id=?", me)[0]["vezife_kodu"], "ADMIN")

    def test_open_work_blocks_role_change_and_blocking(self):
        admin = self.client("admin")
        mechanic, leader = self.user_id("mexanik_a"), self.user_id("novbe_reisi_a")
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("INSERT INTO faults (qurgu_tag,tesvir,status,texnik_id) VALUES ('Z05-PRS-01','Test','icrada',?)", (mechanic,))
            connection.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,status) VALUES ('A',?,'2026-12-08T08:00:00+04:00','aciq')", (leader,))
        for user_id, team in ((mechanic, "B"), (leader, "B")):
            with self.subTest(user=user_id):
                row = self.query("SELECT ad, vezife_kodu, briqada FROM users WHERE id=?", user_id)[0]
                response = admin.post(f"/istifadeciler/{user_id}", data={"ad": row["ad"], "vezife_kodu": row["vezife_kodu"], "briqada": team,
                                                                        "csrf_token": self.token(admin)})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self.query("SELECT briqada FROM users WHERE id=?", user_id)[0]["briqada"], row["briqada"])
                self.post(admin, f"/istifadeciler/{user_id}/veziyyet")
                self.assertEqual(self.query("SELECT aktiv FROM users WHERE id=?", user_id)[0]["aktiv"], 1)
                # Yalnız ad dəyişməyə icazə var.
                self.post(admin, f"/istifadeciler/{user_id}", ad=row["ad"] + " *", vezife_kodu=row["vezife_kodu"], briqada=row["briqada"])
                self.assertEqual(self.query("SELECT ad FROM users WHERE id=?", user_id)[0]["ad"], row["ad"] + " *")

    # --- bloklama -----------------------------------------------------------------------

    def test_blocked_user_cannot_login_and_session_ends(self):
        admin = self.client("admin")
        target = self.user_id("laborant")
        laborant = self.client("laborant")
        self.assertEqual(laborant.get("/").status_code, 200)
        self.post(admin, f"/istifadeciler/{target}/veziyyet")
        self.assertEqual(self.query("SELECT aktiv FROM users WHERE id=?", target)[0]["aktiv"], 0)
        self.assertEqual(self.query("SELECT action FROM user_events WHERE user_id=?", target)[-1]["action"], "bloklandi")
        # Açıq sessiya bağlanır: qorunan səhifə girişə yönləndirir.
        self.assertEqual(laborant.get("/plan").status_code, 302)
        # Yeni giriş rədd edilir, səhv mesajı göstərilir.
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post("/login", data={"username": "laborant", "password": "test-password", "csrf_token": token})
        self.assertEqual(response.status_code, 200)
        self.assertIn("bloklanıb", response.get_data(as_text=True))
        # Blok götürülür və giriş yenidən işləyir.
        self.post(admin, f"/istifadeciler/{target}/veziyyet")
        self.assertEqual(self.client("laborant").get("/").status_code, 200)
        # Admin özünü bloklaya bilmir.
        self.post(admin, f"/istifadeciler/{self.user_id('admin')}/veziyyet")
        self.assertEqual(self.query("SELECT aktiv FROM users WHERE login='admin'")[0]["aktiv"], 1)

    def test_journal_lists_events_and_old_database_is_upgraded(self):
        admin = self.client("admin")
        target = self.user_id("operator_c")
        self.post(admin, f"/istifadeciler/{target}/parol", parol="yeni-parol-77", parol2="yeni-parol-77")
        page = admin.get("/istifadeciler/jurnal").get_data(as_text=True)
        self.assertIn("Parol təyin edildi", page)
        self.assertIn("operator_c", page) if "operator_c" in page else self.assertIn("Orxan Qasımov", page)
        # Köhnə baza: aktiv sütunu və jurnal cədvəli yoxdur; prepare onları əlavə edir, giriş işləyir.
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("DROP TABLE user_events")
            connection.execute("CREATE TABLE users_old AS SELECT id, login, ad, parol_hash, vezife_kodu, briqada FROM users")
            connection.execute("DROP TABLE users")
            connection.execute("ALTER TABLE users_old RENAME TO users")
        try:
            self.assertEqual(self.client("operator_a").get("/").status_code, 200)
            self.assertEqual(self.client("admin").get("/istifadeciler/").status_code, 200)
            self.assertIn("aktiv", {row["name"] for row in self.query("PRAGMA table_info(users)")})
        finally:
            with closing(sqlite3.connect(self.database)) as connection, connection:
                columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
                if "aktiv" not in columns:
                    connection.execute("ALTER TABLE users ADD COLUMN aktiv INTEGER NOT NULL DEFAULT 1")


if __name__ == "__main__":
    unittest.main()
