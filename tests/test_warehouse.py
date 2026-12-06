"""E5 və E6 testləri.

E5: qalıq yalnız hərəkətlərdən hesablanır, minimumdan aşağı qalıq qırmızı göstərilir.
E6: məxaric nasazlığa bağlanır, minimumdan aşağı düşəndə anbardar və baş mühəndis
xəbərdar olur (demo addımları 4–5), mədaxil və inventar düzəlişi işləyir."""

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import generate_password_hash

import seed
from app import app
from app.warehouse import balances, prepare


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



class WarehouseMovementTests(unittest.TestCase):
    """E6: məxaric nasazlıq kartından, xəbərdarlıq, mədaxil və inventar, hərəkət tarixçəsi."""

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
            for table in ("fault_events", "faults", "shift_checks", "shifts"):
                connection.execute(f"DELETE FROM {table}")
            connection.execute("DELETE FROM stock_moves WHERE nov <> 'ilkin_qaliq'")
            leader = connection.execute("SELECT id FROM users WHERE login='novbe_reisi_a'").fetchone()[0]
            operator = connection.execute("SELECT id FROM users WHERE login='operator_a'").fetchone()[0]
            shift = connection.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,status) "
                                       "VALUES ('A',?,'2026-12-07T08:00:00+04:00','aciq')", (leader,)).lastrowid
            item = connection.execute("SELECT id FROM checklist WHERE post_kodu='P05' LIMIT 1").fetchone()[0]
            connection.execute("INSERT INTO shift_checks (shift_id,user_id,post_kodu,bend_id,cavab) "
                               "VALUES (?,?,'P05',?,'he')", (shift, operator, item))

    def client(self, username):
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        response = client.post("/login", data={"username": username, "password": "password", "csrf_token": token})
        self.assertEqual(response.status_code, 302)
        return client

    def token(self, client):
        client.get("/")                     # girişdən sonra sessiya təmizlənir; səhifə yeni token yaradır
        with client.session_transaction() as session:
            return session["csrf_token"]

    def api(self, client, url, data=None):
        token = client.get("/api/nasazliqlar/csrf").json["csrf_token"]
        return client.post(url, json=data, headers={"X-CSRF-Token": token})

    def balance(self, code):
        with closing(sqlite3.connect(self.database)) as connection:
            connection.row_factory = sqlite3.Row
            return balances(connection, code)[0]["qaliq"]

    def press_fault(self):
        """Demo 2-3: operator presin rulmanında nasazlıq açır, mexanik qəbul edir."""
        operator = self.client("operator_a")
        created = self.api(operator, "/api/nasazliqlar", {
            "zona_kodu": "Z05", "qurgu_tag": "Z05-PRS-01", "komponent_tag": "Z05-PRS-01-BR01",
            "nov_kodu": "N-RUL-01", "tesvir": "Rulman qızır, səs var", "dayanma": "he"})
        self.assertEqual(created.status_code, 201)
        fault = created.json["nasazliq"]
        with closing(sqlite3.connect(self.database)) as connection:
            login = connection.execute("SELECT login FROM users WHERE id=?", (fault["texnik_id"],)).fetchone()[0]
        self.assertEqual(login, "mexanik_a")
        return fault["id"]

    def test_demo_steps_4_and_5_take_part_from_fault_card(self):
        fault_id = self.press_fault()
        card = f"/nasazliq/{fault_id}"
        mechanic = self.client("mexanik_a")
        # Qəbuldan əvvəl hissə götürmək olmur.
        self.assertNotIn('action="/anbar/mexaric/', mechanic.get(card).get_data(as_text=True))
        self.assertEqual(self.api(mechanic, f"/api/nasazliqlar/{fault_id}/qebul").status_code, 200)
        page = mechanic.get(card).get_data(as_text=True)
        self.assertIn(f'action="/anbar/mexaric/{fault_id}"', page)
        self.assertIn(f'value="{DEMO_PART}" selected', page)       # komponentin öz ehtiyat kodu təklif olunur

        before = self.balance(DEMO_PART)
        form = {"csrf_token": self.token(mechanic), "ehtiyat_hisse_kodu": DEMO_PART, "miqdar": "1"}
        self.assertEqual(self.client("mexanik_b").post(f"/anbar/mexaric/{fault_id}", data=form).status_code, 400)
        other = self.client("mexanik_b")
        self.assertEqual(other.post(f"/anbar/mexaric/{fault_id}",
                                    data={**form, "csrf_token": self.token(other)}).status_code, 403)
        result = mechanic.post(f"/anbar/mexaric/{fault_id}", data=form, follow_redirects=True).get_data(as_text=True)
        self.assertIn("minimumdan", result)
        self.assertEqual(self.balance(DEMO_PART), before - 1)
        with closing(sqlite3.connect(self.database)) as connection:
            move = connection.execute("SELECT miqdar, nov, nasazliq_id FROM stock_moves WHERE nov='mexaric'").fetchone()
        self.assertEqual(move, (-1.0, "mexaric", fault_id))

        # Demo 5: anbardar və baş mühəndis xəbərdarlığı görür, mexanik görmür.
        for login in ("anbardar", "bas_muhendis"):
            client = self.client(login)
            self.assertIn("Anbar (1 xəbərdarlıq)", client.get("/").get_data(as_text=True))
            page = client.get("/anbar/").get_data(as_text=True)
            alert = page.split('<div class="form-error" role="alert">', 1)[1].split("</div>", 1)[0]
            self.assertIn(DEMO_PART, alert)
        self.assertNotIn("xəbərdarlıq", mechanic.get("/").get_data(as_text=True))
        # Anbardar hərəkət tarixçəsində nasazlığa keçid görür və nasazlıq kartını açır.
        warehouse = self.client("anbardar")
        self.assertIn(f'href="/nasazliq/{fault_id}"', warehouse.get(f"/anbar/hereketler?kod={DEMO_PART}").get_data(as_text=True))
        self.assertEqual(warehouse.get(card).status_code, 200)
        self.assertIn(DEMO_PART, warehouse.get(card).get_data(as_text=True))

    def test_take_is_validated(self):
        fault_id = self.press_fault()
        mechanic = self.client("mexanik_a")
        url = f"/anbar/mexaric/{fault_id}"
        form = {"csrf_token": self.token(mechanic), "ehtiyat_hisse_kodu": DEMO_PART, "miqdar": "1"}
        mechanic.post(url, data=form)                                     # status 'aciq' - qəbul edilməyib
        self.assertEqual(self.balance(DEMO_PART), 3)
        self.api(mechanic, f"/api/nasazliqlar/{fault_id}/qebul")
        for bad in ("0", "-1", "1.5", "abc", "100"):                     # 100 > qalıq
            mechanic.post(url, data={**form, "miqdar": bad})
        mechanic.post(url, data={**form, "ehtiyat_hisse_kodu": "SP-YOX-0000"})
        self.assertEqual(self.balance(DEMO_PART), 3)
        operator = self.client("operator_a")
        self.assertEqual(operator.post(url, data={**form, "csrf_token": self.token(operator)}).status_code, 403)
        self.assertEqual(self.client("mexanik_a").post("/anbar/mexaric/99999",
                         data=form).status_code, 400)                      # yeni sessiya, köhnə token

    def test_receive_and_inventory_adjustment(self):
        warehouse = self.client("anbardar")
        url = "/anbar/medaxil"
        self.assertEqual(warehouse.get(url).status_code, 200)
        self.assertEqual(self.client("mexanik_a").get(url).status_code, 403)
        self.assertEqual(self.client("bas_muhendis").get(url).status_code, 403)
        token = self.token(warehouse)
        start = self.balance(DEMO_PART)
        response = warehouse.post(url, data={"csrf_token": token, "nov": "medaxil",
                                             "ehtiyat_hisse_kodu": DEMO_PART, "miqdar": "2", "qeyd": "Təchizatçı"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.balance(DEMO_PART), start + 2)
        self.assertEqual(warehouse.post(url, data={"csrf_token": token, "nov": "medaxil",
                         "ehtiyat_hisse_kodu": DEMO_PART, "miqdar": "0.5"}).status_code, 400)
        self.assertEqual(warehouse.post(url, data={"csrf_token": token, "nov": "inventar",
                         "ehtiyat_hisse_kodu": DEMO_PART, "miqdar": "4"}).status_code, 400)   # qeyd yoxdur
        self.assertEqual(warehouse.post(url, data={"csrf_token": token, "nov": "inventar",
                         "ehtiyat_hisse_kodu": DEMO_PART, "miqdar": "4", "qeyd": "Sayım"}).status_code, 302)
        self.assertEqual(self.balance(DEMO_PART), 4)
        with closing(sqlite3.connect(self.database)) as connection:
            moves = connection.execute("SELECT nov, miqdar, qeyd FROM stock_moves WHERE nov IN ('medaxil','inventar') "
                                       "ORDER BY id").fetchall()
        self.assertEqual(moves, [("medaxil", 2.0, "Təchizatçı"), ("inventar", -1.0, "Sayım")])
        # Litrlə ölçülən materialda kəsr miqdar olar.
        self.assertEqual(warehouse.post(url, data={"csrf_token": token, "nov": "medaxil",
                         "ehtiyat_hisse_kodu": "SP-KIM-0001", "miqdar": "12.5"}).status_code, 302)
        history = warehouse.get("/anbar/hereketler").get_data(as_text=True)
        self.assertIn("Mədaxil", history)
        self.assertIn("İnventar düzəlişi", history)

    def test_old_database_gets_note_column_without_losing_moves(self):
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.execute("CREATE TABLE stock_moves (id INTEGER PRIMARY KEY, ehtiyat_hisse_kodu TEXT, "
                               "miqdar REAL, nov TEXT, nasazliq_id INTEGER, user_id INTEGER, vaxt TEXT)")
            connection.execute("INSERT INTO stock_moves (ehtiyat_hisse_kodu, miqdar) VALUES ('SP-X', 5)")
            prepare(connection)
            prepare(connection)
            self.assertEqual(connection.execute("SELECT miqdar, qeyd FROM stock_moves").fetchone(), (5.0, None))



if __name__ == "__main__":
    unittest.main()
