import csv
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import seed
from models import create_tables


class SeedTests(unittest.TestCase):
    def test_fault_catalog_with_teacher_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "14_nasazliqlar.csv"
            with source.open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["kod", "kateqoriya", "ad", "elamet", "kime_oturulur", "menbe"])
                writer.writerow(["N01", "motor", "Test", "Titreme", "elektrik", "test"])
            with closing(sqlite3.connect(":memory:")) as connection:
                create_tables(connection)
                with patch.object(seed, "DOCS", Path(directory)):
                    self.assertEqual(seed.import_csv(connection, source.name, "fault_types"), 1)
                self.assertEqual(connection.execute(
                    "SELECT kod, elamet, menbe FROM fault_types"
                ).fetchone(), ("N01", "Titreme", "test"))

    def test_malformed_positions_are_not_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "03_vezifeler.csv"
            source.write_text("kod,ad,tabedir,novbeli,vezifeler,platforma_rolu\n03_vezifeler.csv\n",
                              encoding="utf-8")
            with closing(sqlite3.connect(":memory:")) as connection:
                create_tables(connection)
                with patch.object(seed, "DOCS", Path(directory)):
                    with self.assertRaises(ValueError):
                        seed.import_csv(connection, source.name, "positions")


if __name__ == "__main__":
    unittest.main()
