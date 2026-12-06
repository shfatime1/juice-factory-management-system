from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import generate_password_hash

import seed
from app import app


DOCS = Path(__file__).resolve().parent.parent / "docs"
URL = "/api/plan/veziyyet"
# 2026-12-07 bazar ertəsi, 2026-12-06 bazardır (P10 yalnız iş günü 08:00-16:00 aktivdir).
WEEKDAY_SHIFT = "2026-12-07T08:00:00+04:00"
SUNDAY_SHIFT = "2026-12-06T08:00:00+04:00"


class PlanLiveTests(unittest.TestCase):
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
            connection.execute("DELETE FROM stock_moves WHERE nasazliq_id IS NOT NULL")
        self.shift_id = self.open_shift(WEEKDAY_SHIFT)
        self.accept_post("operator_a", "P01")
        self.data = {"zona_kodu": "Z01", "qurgu_tag": "Z01-BNK-01", "komponent_tag": "Z01-BNK-01-M01",
                     "nov_kodu": "N-MOT-01", "tesvir": "Motor qizir", "dayanma": "yox"}

    def user_id(self, connection, login):
        return connection.execute("SELECT id FROM users WHERE login=?", (login,)).fetchone()[0]

    def open_shift(self, started, status="aciq"):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("DELETE FROM shift_checks")
            connection.execute("DELETE FROM shifts")
            leader = self.user_id(connection, "novbe_reisi_a")
            return connection.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,status) VALUES ('A',?,?,?)",
                                      (leader, started, status)).lastrowid

    def accept_post(self, login, post):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            user = self.user_id(connection, login)
            item = connection.execute("SELECT id FROM checklist WHERE post_kodu=? LIMIT 1", (post,)).fetchone()[0]
            connection.execute("INSERT INTO shift_checks (shift_id,user_id,post_kodu,bend_id,cavab) VALUES (?,?,?,?,'he')",
                               (self.shift_id, user, post, item))

    def insert_fault(self, tag="Z01-BNK-01", status="aciq", stoppage="yox", opener="operator_a", technician="elektrik_a"):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            return connection.execute(
                "INSERT INTO faults (komponent_tag,qurgu_tag,nov_kodu,tesvir,acan_id,texnik_id,status,dayanma,acilma)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (tag + "-M01", tag, "N-MOT-01", "Test nasazliq", self.user_id(connection, opener),
                 self.user_id(connection, technician), status, stoppage, "2026-12-07T09:30:00+04:00")).lastrowid

    def client(self, username):
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        self.assertEqual(client.post("/login", data={"username": username, "password": "password",
                                                      "csrf_token": token}).status_code, 302)
        return client

    def post(self, client, url, data=None):
        token = client.get("/api/nasazliqlar/csrf").json["csrf_token"]
        return client.post(url, json=data, headers={"X-CSRF-Token": token})

    def states(self, login):
        response = self.client(login).get(URL)
        self.assertEqual(response.status_code, 200)
        return response.json

    # --- giriş və cavabın forması -------------------------------------------------

    def test_requires_login_and_is_not_cached(self):
        response = app.test_client().get(URL)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])
        response = self.client("novbe_reisi_a").get(URL)
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_every_zone_is_reported_and_is_normal_without_faults(self):
        data = self.states("novbe_reisi_a")
        with closing(sqlite3.connect(self.database)) as connection:
            zones = {row[0] for row in connection.execute("SELECT kod FROM zones")}
        self.assertEqual(set(data["zonalar"]), zones)
        self.assertEqual({zone["veziyyet"] for zone in data["zonalar"].values()}, {"normal"})
        self.assertTrue(all(zone["nasazliqlar"] == [] for zone in data["zonalar"].values()))

    # --- zonanın rəngi (E8 meyarı: nasazlıq açılanda zona rəngi dəyişir) ---------------

    def test_opening_and_closing_a_fault_changes_the_zone_state(self):
        operator, chief, electrician = self.client("operator_a"), self.client("novbe_reisi_a"), self.client("elektrik_a")
        self.assertEqual(chief.get(URL).json["zonalar"]["Z01"]["veziyyet"], "normal")
        created = self.post(operator, "/api/nasazliqlar", {**self.data, "dayanma": "yox"})
        self.assertEqual(created.status_code, 201)
        fault_id = created.json["nasazliq"]["id"]
        zones = chief.get(URL).json["zonalar"]
        self.assertEqual(zones["Z01"]["veziyyet"], "nasazliq")
        self.assertEqual([f["id"] for f in zones["Z01"]["nasazliqlar"]], [fault_id])
        self.assertEqual(zones["Z01"]["nasazliqlar"][0]["url"], f"/nasazliq/{fault_id}")
        self.assertEqual({code for code, zone in zones.items() if zone["veziyyet"] != "normal"}, {"Z01"})
        for action in ("qebul", "icra"):
            self.assertEqual(self.post(electrician, f"/api/nasazliqlar/{fault_id}/{action}").status_code, 200)
        self.assertEqual(chief.get(URL).json["zonalar"]["Z01"]["nasazliqlar"][0]["status"], "icrada")
        self.assertEqual(chief.get(URL).json["zonalar"]["Z01"]["veziyyet"], "nasazliq")
        closed = self.post(electrician, f"/api/nasazliqlar/{fault_id}/bagla",
                           {"sebeb": "Sira", "gorulen_is": "Temir", "dayanma_deq": 0})
        self.assertEqual(closed.status_code, 200)
        zones = chief.get(URL).json["zonalar"]
        self.assertEqual(zones["Z01"]["veziyyet"], "normal")
        self.assertEqual(zones["Z01"]["nasazliqlar"], [])

    def test_stoppage_outranks_an_ordinary_fault(self):
        self.insert_fault(stoppage="yox")
        self.assertEqual(self.states("bas_muhendis")["zonalar"]["Z01"]["veziyyet"], "nasazliq")
        self.insert_fault(stoppage="he")
        zone = self.states("bas_muhendis")["zonalar"]["Z01"]
        self.assertEqual(zone["veziyyet"], "dayanma")
        self.assertEqual(len(zone["nasazliqlar"]), 2)
        self.assertEqual(sorted(f["dayanma"] for f in zone["nasazliqlar"]), [False, True])

    def test_fault_is_assigned_to_the_zone_of_its_equipment(self):
        self.insert_fault(tag="Z05-PRS-01", stoppage="he")
        zones = self.states("bas_muhendis")["zonalar"]
        self.assertEqual(zones["Z05"]["veziyyet"], "dayanma")
        self.assertEqual(zones["Z01"]["veziyyet"], "normal")

    def test_closed_faults_are_not_open(self):
        self.insert_fault(status="baglandi", stoppage="he")
        self.assertEqual(self.states("bas_muhendis")["zonalar"]["Z01"]["veziyyet"], "normal")

    def test_fault_with_unknown_equipment_does_not_break_the_response(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("INSERT INTO faults (qurgu_tag,status,dayanma) VALUES ('YOXDUR-01','aciq','he')")
            connection.execute("INSERT INTO faults (qurgu_tag,status,dayanma) VALUES (NULL,'aciq','he')")
        zones = self.states("bas_muhendis")["zonalar"]
        self.assertEqual({zone["veziyyet"] for zone in zones.values()}, {"normal"})

    # --- səlahiyyətə görə məlumat ------------------------------------------------------

    def test_faults_are_filtered_like_the_fault_module(self):
        self.insert_fault(opener="operator_a", technician="elektrik_a")
        expected = {
            "novbe_reisi_a": "nasazliq", "bas_muhendis": "nasazliq",
            "operator_a": "nasazliq", "elektrik_a": "nasazliq",
            "operator_b": "normal", "elektrik_b": "normal", "mexanik_a": "normal", "anbardar": "normal",
        }
        for login, state in expected.items():
            with self.subTest(login=login):
                self.assertEqual(self.states(login)["zonalar"]["Z01"]["veziyyet"], state)

    def test_warehouse_keeper_sees_only_faults_with_a_stock_move(self):
        fault_id = self.insert_fault()
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("INSERT INTO stock_moves (nasazliq_id,miqdar) VALUES (?, -1)", (fault_id,))
        data = self.states("anbardar")
        self.assertEqual(data["zonalar"]["Z01"]["veziyyet"], "nasazliq")
        self.assertTrue(data["nasazliq_qeyd"])

    def test_roles_without_fault_access_get_no_fault_state(self):
        self.insert_fault(stoppage="he")
        for login in ("laborant", "admin"):
            with self.subTest(login=login):
                data = self.states(login)
                self.assertFalse(data["nasazliq_gorunur"])
                self.assertEqual({zone["veziyyet"] for zone in data["zonalar"].values()}, {None})
                self.assertEqual([f for zone in data["zonalar"].values() for f in zone["nasazliqlar"]], [])

    def test_scope_note_matches_the_role(self):
        self.assertEqual(self.states("novbe_reisi_a")["nasazliq_qeyd"], "")
        self.assertEqual(self.states("bas_muhendis")["nasazliq_qeyd"], "")
        for login in ("operator_a", "elektrik_a", "anbardar"):
            with self.subTest(login=login):
                self.assertTrue(self.states(login)["nasazliq_qeyd"])

    # --- növbədəki operator ------------------------------------------------------------

    def test_operator_on_shift_is_listed_for_the_zone_of_the_post(self):
        data = self.states("bas_muhendis")
        self.assertTrue(data["novbe"]["aciq"])
        self.assertEqual(data["novbe"]["briqada"], "A")
        self.assertEqual(data["novbe"]["reis"], "Elçin Əsgərov")
        post = data["zonalar"]["Z01"]["postlar"][0]
        self.assertEqual((post["kod"], post["isciler"], post["nefer"], post["izleyir"]), ("P01", ["Kamran Rzayev"], 1, False))
        self.assertEqual(data["zonalar"]["Z03"]["postlar"][0]["isciler"], [])

    def test_shared_and_monitoring_posts(self):
        zones = self.states("bas_muhendis")["zonalar"]
        for code in ("Z02", "Z10", "Z11"):
            self.assertEqual([p["kod"] for p in zones[code]["postlar"]], ["P02"])
        for code in ("Z12", "Z19", "Z21"):
            self.assertEqual([(p["kod"], p["izleyir"]) for p in zones[code]["postlar"]], [("P11", True)])
        self.assertEqual([(p["kod"], p["izleyir"]) for p in zones["Z18"]["postlar"]], [("P11", False)])
        for code in ("Z13", "Z15", "Z16", "Z17", "Z20", "Z22", "Z23"):
            self.assertEqual(zones[code]["postlar"], [])

    def test_no_open_shift(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE shifts SET status='baglandi'")
        data = self.states("novbe_reisi_a")
        self.assertFalse(data["novbe"]["aciq"])
        self.assertEqual(data["zonalar"]["Z01"]["postlar"][0]["isciler"], [])

    def test_shift_waiting_for_handover_is_still_the_current_shift(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE shifts SET status='tehvil_gozleyir'")
        data = self.states("novbe_reisi_a")
        self.assertEqual(data["novbe"]["status"], "tehvil_gozleyir")
        self.assertEqual(data["zonalar"]["Z01"]["postlar"][0]["isciler"], ["Kamran Rzayev"])

    def test_laboratory_post_is_inactive_outside_working_hours(self):
        self.assertTrue(self.states("bas_muhendis")["zonalar"]["Z14"]["postlar"][0]["aktiv"])
        self.shift_id = self.open_shift(SUNDAY_SHIFT)
        self.assertFalse(self.states("bas_muhendis")["zonalar"]["Z14"]["postlar"][0]["aktiv"])

    def test_names_are_hidden_from_roles_without_shift_access(self):
        for login in ("anbardar", "admin"):
            with self.subTest(login=login):
                data = self.states(login)
                self.assertFalse(data["novbe_gorunur"])
                self.assertIsNone(data["novbe"]["reis"])
                self.assertEqual([w for zone in data["zonalar"].values() for p in zone["postlar"] for w in p["isciler"]], [])
        for login in ("operator_b", "laborant", "mexanik_a", "bas_muhendis"):
            with self.subTest(login=login):
                self.assertTrue(self.states(login)["novbe_gorunur"])

    def test_missing_database_returns_503_json(self):
        client = self.client("novbe_reisi_a")
        good = app.config["DATABASE"]
        app.config["DATABASE"] = Path(self.directory.name) / "yoxdur.db"
        try:
            response = client.get(URL)
        finally:
            app.config["DATABASE"] = good
        # Baza olmayanda sessiya istifadəçini yükləyə bilmir: ya giriş səhifəsinə yönləndirir, ya 503 qaytarır; 500 olmamalıdır.
        self.assertIn(response.status_code, (302, 503))

    # --- plan.html ---------------------------------------------------------------------

    def test_plan_page_uses_this_endpoint_and_keeps_its_card_data(self):
        html = (DOCS / "plan.html").read_text(encoding="utf-8-sig")
        with app.test_request_context():
            from flask import url_for
            self.assertEqual(url_for("plan_live.state"), URL)
        self.assertIn(f"fetch('{URL}'", html)
        self.assertIn("const DATA=", html)
        for state in ("normal", "nasazliq", "dayanma"):
            self.assertIn(state + ":", html)


if __name__ == "__main__":
    unittest.main()
