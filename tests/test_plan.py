import csv
import json
from pathlib import Path
import unittest


DOCS = Path(__file__).resolve().parent.parent / "docs"


def csv_rows(filename):
    with (DOCS / filename).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


class PlanDataTests(unittest.TestCase):
    def test_zone_cards_match_the_csv_files(self):
        html = (DOCS / "plan.html").read_text(encoding="utf-8-sig")
        _, marker, payload = html.partition("const DATA=")
        self.assertTrue(marker, "plan.html is missing its embedded zone card data")
        data, _ = json.JSONDecoder().raw_decode(payload.lstrip())

        zone_fields = {
            "ad": "ad", "sahe": "sahe_m2", "fn": "funksiya", "gi": "daxil_olan",
            "go": "cixan", "gs": "gigiyena_sinfi", "pv": "post_var",
        }
        expected_zones = {
            row["kod"]: {field: row[column] for field, column in zone_fields.items()}
            for row in csv_rows("01_zonalar.csv")
        }
        self.assertEqual(data["Z"], expected_zones, "Zone cards differ from 01_zonalar.csv")

        self.assertCountEqual(
            [(zone, *equipment) for zone, items in data["Q"].items() for equipment in items],
            [(row["zona_kodu"], row["tag"], row["ad"], row["kritiklik"], row["menbe"])
             for row in csv_rows("05_qurgular.csv")],
            "Plan equipment differs from 05_qurgular.csv",
        )
        self.assertCountEqual(
            [(post["k"], post["ad"], tuple(post["z"]), int(post["n"]), post["v"]) for post in data["P"]],
            [(row["kod"], row["ad"], tuple(row["zonalar"].split(";")),
              int(row["novbede_nefer"]), row["vezife_kodu"]) for row in csv_rows("06_postlar.csv")],
            "Plan posts differ from 06_postlar.csv",
        )


if __name__ == "__main__":
    unittest.main()
