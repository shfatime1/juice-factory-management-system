from contextlib import closing, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import seed


SCRIPT = Path(__file__).resolve().parent.parent / "seed_demo.py"


class DemoSeedTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database = Path(self.directory.name) / "demo.db"
        with redirect_stdout(StringIO()):
            seed.seed(self.database)

    def run_demo(self, *args):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run([sys.executable, str(SCRIPT), "--database", str(self.database), *args],
                              capture_output=True, text=True, encoding="utf-8", env=env)

    def test_demo_has_closed_repeated_faults_and_linked_stock_moves(self):
        result = self.run_demo()
        self.assertEqual(result.returncode, 0, result.stderr)
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM shifts").fetchone()[0], 14)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM faults").fetchone()[0], 18)
            self.assertGreaterEqual(connection.execute("SELECT COUNT(*) FROM faults WHERE status='baglandi'").fetchone()[0], 15)
            self.assertTrue(connection.execute("SELECT 1 FROM faults GROUP BY qurgu_tag HAVING COUNT(*) > 1").fetchone())
            moves = connection.execute("SELECT nov, miqdar, nasazliq_id FROM stock_moves WHERE nov <> 'ilkin_qaliq' ORDER BY id").fetchall()
            self.assertEqual([row[0] for row in moves], ["medaxil", "mexaric", "inventar"])
            self.assertEqual([row[1] for row in moves], [5, -1, -1])
            self.assertTrue(connection.execute("SELECT 1 FROM faults WHERE id=?", (moves[1][2],)).fetchone())
        self.assertNotEqual(self.run_demo().returncode, 0)

    def test_existing_fault_without_shifts_is_preserved(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("INSERT INTO faults (tesvir, status) VALUES ('existing fault', 'aciq')")
        self.assertNotEqual(self.run_demo().returncode, 0)
        self.assertNotEqual(self.run_demo("--force").returncode, 0)
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("SELECT tesvir FROM faults").fetchall(), [("existing fault",)])
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM shifts").fetchone()[0], 0)

    def test_existing_stock_movement_is_preserved(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("INSERT INTO stock_moves (ehtiyat_hisse_kodu, miqdar, nov) VALUES ('existing', 1, 'medaxil')")
        self.assertNotEqual(self.run_demo().returncode, 0)
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM stock_moves WHERE ehtiyat_hisse_kodu='existing'").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM faults").fetchone()[0], 0)

    def test_app_can_select_demo_database(self):
        env = os.environ.copy()
        env["FACTORY_DATABASE"] = str(self.database)
        result = subprocess.run([sys.executable, "-c", "from app import app; print(app.config['DATABASE'])"],
                                capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Path(result.stdout.strip()), self.database)


if __name__ == "__main__":
    unittest.main()
