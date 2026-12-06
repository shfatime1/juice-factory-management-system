from contextlib import redirect_stdout
from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest

import seed
from app import app
from app.shifts import LOCAL_TZ


class DashboardTests(unittest.TestCase):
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
        for table in ("faults", "shifts", "shift_checks"):
            self.connection.execute(f"DELETE FROM {table}")
        self.connection.execute("DELETE FROM stock_moves WHERE nov <> 'ilkin_qaliq'")
        self.connection.commit()

    def user(self, login):
        return self.connection.execute("SELECT id, ad FROM users WHERE login=?", (login,)).fetchone()

    def client(self, login):
        client = app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = str(self.user(login)["id"])
            session["_fresh"] = True
        return client

    def test_only_chief_engineer_can_open_panel(self):
        self.assertEqual(app.test_client().get("/idare-paneli/").status_code, 302)
        for login in ("operator_a", "novbe_reisi_a", "anbardar", "admin"):
            with self.subTest(login=login):
                self.assertEqual(self.client(login).get("/idare-paneli/").status_code, 403)
        chief = self.client("bas_muhendis")
        self.assertEqual(chief.get("/idare-paneli/").status_code, 200)
        self.assertIn('href="/idare-paneli/"', chief.get("/").get_data(as_text=True))

    def test_empty_panel_shows_clear_states(self):
        page = self.client("bas_muhendis").get("/idare-paneli/").get_data(as_text=True)
        self.assertIn("Açıq və ya təhvil gözləyən növbə yoxdur", page)
        self.assertIn("Açıq nasazlıq yoxdur", page)
        self.assertIn("Aktiv xəbərdarlıq yoxdur", page)
        self.assertIn('href="/plan"', page)

    def test_current_shift_faults_zone_downtime_and_f2_alerts(self):
        moment = datetime.now(LOCAL_TZ)
        leader, worker = self.user("novbe_reisi_a"), self.user("operator_a")
        shift_id = self.connection.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,status) VALUES ('A',?,?,'aciq')",
                          (leader["id"], (moment - timedelta(hours=9)).isoformat())).lastrowid
        self.connection.execute("INSERT INTO shift_checks (shift_id,user_id,post_kodu,bend_id,cavab) VALUES (?,?,'P01',1,'he')",
                                (shift_id, worker["id"]))
        for i in range(3):
            self.connection.execute("""INSERT INTO faults (qurgu_tag,tesvir,status,dayanma,acilma)
                VALUES ('Z01-BNK-01',?,'aciq','he',?)""", (f"Open fault {i}", moment.isoformat()))
        self.connection.execute("""INSERT INTO faults (qurgu_tag,tesvir,status,dayanma,dayanma_deq)
            VALUES ('Z01-BNK-01','Closed fault','baglandi','he',25)""")
        self.connection.execute("""INSERT INTO faults (qurgu_tag,tesvir,status,dayanma,acilma)
            VALUES ('Z01-TRZ-01','B priority','aciq','yox',?)""", (moment.isoformat(),))
        self.connection.execute("INSERT INTO stock_moves (ehtiyat_hisse_kodu,miqdar,nov) VALUES ('SP-RUL-0005',-1,'mexaric')")
        self.connection.commit()
        page = self.client("bas_muhendis").get("/idare-paneli/").get_data(as_text=True)
        for text in (leader["ad"], worker["ad"], "Open fault 0", "25 dəq", "SP-RUL-0005",
                     "Təkrar nasazlıq", "Gecikən təhvil"):
            self.assertIn(text, page)
        self.assertNotIn("Closed fault", page)
        self.assertLess(page.index("Open fault 0"), page.index("B priority"))
        self.assertIn('href="/nasazliq/', page)
        self.assertIn('href="/xeberdarliqlar/"', page)


if __name__ == "__main__":
    unittest.main()
