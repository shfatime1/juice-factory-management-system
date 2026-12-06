from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest

import seed
from ai.oxsar import find_similar
from app import app


class SimilarFaultTests(unittest.TestCase):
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
        self.connection = sqlite3.connect(self.database)
        self.connection.row_factory = sqlite3.Row
        self.addCleanup(self.connection.close)
        self.connection.execute("DELETE FROM faults")
        self.connection.commit()

    def insert(self, description, status="baglandi", login="operator_a", work="Hissə dəyişdirildi"):
        user = self.connection.execute("SELECT id FROM users WHERE login=?", (login,)).fetchone()[0]
        cursor = self.connection.execute("""INSERT INTO faults
            (qurgu_tag, tesvir, status, acan_id, sebeb, gorulen_is)
            VALUES ('Z01-BNK-01', ?, ?, ?, 'Səbəb', ?)""", (description, status, user, work))
        self.connection.commit()
        return cursor.lastrowid

    def fault(self, fault_id):
        return dict(self.connection.execute("SELECT * FROM faults WHERE id=?", (fault_id,)).fetchone())

    def test_ten_matching_descriptions_rank_first(self):
        descriptions = ["motor həddindən artıq qızır", "rulman səsli işləyir", "sensor siqnal göndərmir",
                        "kəmər sürüşərək dayanır", "nasos təzyiqi azalır", "mühərrik işə düşmür",
                        "klapan açıq vəziyyətdə qalıb", "konveyer zənciri qırılıb",
                        "sızma su borusunda yaranıb", "elektrik kabeli zədələnib"]
        expected = [self.insert(text) for text in descriptions]
        queries = ["motor qızır", "rulman işləyir", "sensor siqnalı yoxdur", "kəmər dayanır",
                   "nasos təzyiqi aşağıdır", "mühərrik düşmür", "klapan açıq qalıb", "zənciri qırılıb",
                   "sızma borusunda var", "elektrik kabeli yanıb"]
        for text, expected_id in zip(queries, expected):
            with self.subTest(description=text):
                target = {"id": -1, "qurgu_tag": "Z01-BNK-01", "tesvir": text}
                matches = find_similar(self.connection, target, lambda connection, row: True)
                self.assertEqual(matches[0]["id"], expected_id)
                self.assertLessEqual(len(matches), 3)

    def test_no_candidates_and_empty_description(self):
        target = {"id": -1, "qurgu_tag": "Z01-BNK-01", "tesvir": "motor"}
        self.assertEqual(find_similar(self.connection, target, lambda connection, row: True), [])
        self.insert("motor qızır", status="aciq")
        self.assertEqual(find_similar(self.connection, target, lambda connection, row: True), [])
        self.insert("kəmər qırılıb")
        self.assertEqual(find_similar(self.connection, target, lambda connection, row: True), [])
        self.assertEqual(find_similar(self.connection, {**target, "tesvir": "  "}, lambda c, r: True), [])

    def test_equipment_tag_fragments_do_not_count_as_matching_symptoms(self):
        self.insert("Mexaniki kipləyicidən sızma: Z07-NAS-01")
        self.insert("Klapanın ilişməsi: Z08-NAS-02")
        relevant = self.insert("Sensorun çirklənməsi: Z06-UFQ-03")
        target = {"id": -1, "qurgu_tag": "Z01-BNK-01", "tesvir": "Sensorun çirklənməsi: Z07-NAS-01"}
        matches = find_similar(self.connection, target, lambda c, r: True)
        self.assertEqual([row["id"] for row in matches], [relevant])
        self.assertEqual(find_similar(self.connection, {**target, "tesvir": "Z07-NAS-01"}, lambda c, r: True), [])

    def test_card_filters_inaccessible_faults_and_links_to_sources(self):
        visible = self.insert("motor qızır", login="operator_a", work="Görünən həll")
        hidden = self.insert("motor qızır", login="operator_b", work="Gizli həll")
        target = self.insert("motor qızır", status="aciq", login="operator_a")
        user = self.connection.execute("SELECT id FROM users WHERE login='operator_a'").fetchone()[0]
        client = app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = str(user)
            session["_fresh"] = True
        page = client.get(f"/nasazliq/{target}")
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        self.assertIn(f'href="/nasazliq/{visible}"', html)
        self.assertIn("Görünən həll", html)
        self.assertNotIn(f'href="/nasazliq/{hidden}"', html)
        self.assertNotIn("Gizli həll", html)
        self.assertEqual(client.get(f"/nasazliq/{hidden}").status_code, 403)


if __name__ == "__main__":
    unittest.main()
