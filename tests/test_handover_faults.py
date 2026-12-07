from contextlib import closing, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

import seed
from app import app


class HandoverFaultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.database = Path(cls.directory.name) / "test.db"
        with redirect_stdout(StringIO()):
            seed.seed(cls.database)
        cls.original = app.config["DATABASE"]
        app.config.update(TESTING=True, DATABASE=cls.database)

    @classmethod
    def tearDownClass(cls):
        app.config.update(TESTING=False, DATABASE=cls.original)
        cls.directory.cleanup()

    def setUp(self):
        self.db = sqlite3.connect(self.database)
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        for table in ("shift_events", "handovers", "shift_checks", "shifts", "fault_events", "faults"):
            self.db.execute(f"DELETE FROM {table}")
        self.db.execute("DELETE FROM stock_moves WHERE nov <> 'ilkin_qaliq'")
        self.db.commit()

    def uid(self, login):
        return self.db.execute("SELECT id FROM users WHERE login=?", (login,)).fetchone()[0]

    def client(self, login):
        client = app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = str(self.uid(login))
            session["_fresh"] = True
            session["csrf_token"] = "test-token"
        return client

    def add_fault(self, status="aciq", code="N-MOT-01", technician="elektrik_a"):
        return self.db.execute("""INSERT INTO faults
            (qurgu_tag, komponent_tag, nov_kodu, tesvir, status, texnik_id, acan_id, dayanma)
            VALUES ('Z01-BNK-01','Z01-BNK-01-M01',?,'test',?,?,?,'yox')""",
            (code, status, self.uid(technician), self.uid("operator_a"))).lastrowid

    def handover(self, fault_id):
        shift = self.db.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,status) VALUES ('A',?,'2026-12-08T08:00:00+04:00','tehvil_gozleyir')", (self.uid("novbe_reisi_a"),)).lastrowid
        snapshot = json.dumps([{"id": fault_id, "label": "test", "acan_id": self.uid("operator_a"),
                                "texnik_id": self.uid("elektrik_a")}])
        self.db.execute("INSERT INTO handovers (shift_id,veren_id,novbeti_briqada,nasazliqlar_json) VALUES (?,?,'B',?)",
                        (shift, self.uid("novbe_reisi_a"), snapshot))
        self.db.commit()
        return shift

    def accept(self, shift):
        return self.client("novbe_reisi_b").post(f"/novbe/tehvil/{shift}/qebul", data={"csrf_token": "test-token"})

    def test_accepting_handover_transfers_open_work_and_keeps_closed_and_history(self):
        open_id = self.add_fault()
        ongoing = self.add_fault("icrada")
        closed_id = self.add_fault("baglandi")
        self.db.execute("INSERT INTO fault_events (fault_id,user_id,status,vaxt) VALUES (?,?,'aciq','2026-12-08')", (open_id, self.uid("operator_a")))
        shift = self.handover(open_id)
        self.assertEqual(self.accept(shift).status_code, 302)
        rows = {row["id"]: row for row in self.db.execute("SELECT id,status,texnik_id FROM faults")}
        self.assertEqual((rows[open_id]["texnik_id"], rows[open_id]["status"]), (self.uid("elektrik_b"), "aciq"))
        self.assertEqual((rows[ongoing]["texnik_id"], rows[ongoing]["status"]), (self.uid("elektrik_b"), "icrada"))
        self.assertEqual(rows[closed_id]["texnik_id"], self.uid("elektrik_a"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM fault_events WHERE fault_id=?", (open_id,)).fetchone()[0], 1)
        audit = [json.loads(row[0]) for row in self.db.execute("SELECT details FROM shift_events WHERE action='nasazliq_teyinati'")]
        self.assertTrue(any(item["nasazliq_id"] == open_id and item["evvelki_texnik_id"] == self.uid("elektrik_a") and item["yeni_texnik_id"] == self.uid("elektrik_b") for item in audit))
        old, new = self.client("elektrik_a"), self.client("elektrik_b")
        self.assertEqual(old.get(f"/api/nasazliqlar/{open_id}").status_code, 403)
        self.assertEqual(new.get(f"/api/nasazliqlar/{open_id}").status_code, 200)
        self.assertIn("test", new.get(f"/novbe/tehvil/{shift}").get_data(as_text=True))
        self.assertEqual(new.post(f"/api/nasazliqlar/{open_id}/qebul", headers={"X-CSRF-Token": "test-token"}).status_code, 200)
        self.assertEqual(new.post(f"/api/nasazliqlar/{ongoing}/bagla", json={"sebeb": "Səbəb", "gorulen_is": "Təmir", "dayanma_deq": 0}, headers={"X-CSRF-Token": "test-token"}).status_code, 200)

    def test_missing_or_ambiguous_technician_blocks_entire_handover(self):
        fault_id = self.add_fault()
        shift = self.handover(fault_id)
        self.db.execute("UPDATE users SET briqada='C' WHERE login='elektrik_b'")
        self.db.commit()
        self.assertEqual(self.accept(shift).status_code, 409)
        self.assertEqual(self.db.execute("SELECT status FROM shifts WHERE id=?", (shift,)).fetchone()[0], "tehvil_gozleyir")
        self.assertEqual(self.db.execute("SELECT texnik_id FROM faults WHERE id=?", (fault_id,)).fetchone()[0], self.uid("elektrik_a"))
        self.assertIsNone(self.db.execute("SELECT tesdiq_vaxti FROM handovers WHERE shift_id=?", (shift,)).fetchone()[0])
        self.db.execute("UPDATE users SET briqada='B' WHERE login IN ('elektrik_b', 'elektrik_c')")
        self.db.commit()
        self.assertEqual(self.accept(shift).status_code, 409)
        self.db.execute("UPDATE users SET briqada='C' WHERE login='elektrik_c'")
        self.db.commit()

    def test_warehouse_keeper_sees_only_linked_faults_and_cannot_change_them(self):
        linked, other = self.add_fault(), self.add_fault()
        self.db.commit()
        client = self.client("anbardar")
        self.assertEqual(client.get("/api/nasazliqlar").get_json()["nasazliqlar"], [])
        self.db.execute("INSERT INTO stock_moves (ehtiyat_hisse_kodu,miqdar,nov,nasazliq_id) VALUES ('SP-RUL-0005',-1,'mexaric',?)", (linked,))
        self.db.commit()
        self.assertEqual([row["id"] for row in client.get("/api/nasazliqlar").get_json()["nasazliqlar"]], [linked])
        self.assertEqual(client.get(f"/api/nasazliqlar/{linked}").status_code, 200)
        self.assertEqual(client.get(f"/api/nasazliqlar/{other}").status_code, 403)
        self.assertEqual(client.post(f"/api/nasazliqlar/{linked}/qebul", headers={"X-CSRF-Token": "test-token"}).status_code, 403)

    def test_unknown_fault_type_does_not_partially_transfer_other_faults(self):
        valid = self.add_fault()
        self.add_fault(code="unknown")
        shift = self.handover(valid)
        self.assertEqual(self.accept(shift).status_code, 409)
        self.assertEqual(self.db.execute("SELECT texnik_id FROM faults WHERE id=?", (valid,)).fetchone()[0], self.uid("elektrik_a"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM shift_events WHERE action='nasazliq_teyinati'").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
