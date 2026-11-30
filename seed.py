"""Build the SQLite database from the team's CSV files and sample data."""

import argparse
from contextlib import closing
import csv
import os
from pathlib import Path
import secrets
import sqlite3
import tempfile

from werkzeug.security import generate_password_hash

from models import create_tables


ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
SAMPLES = ROOT / "data" / "samples"
DEFAULT_DB = ROOT / "data" / "factory.db"

# CSVs outside the 14 core tables are also retained in separate tables.
SOURCES = (
    ("01_zonalar.csv", "zones"),
    ("03_vezifeler.csv", "positions"),
    ("05_qurgular.csv", "equipment"),
    ("06_postlar.csv", "posts"),
    ("07_ceklist.csv", "checklist"),
    ("08_novbe_qrafiki.csv", "shift_schedule"),
    ("09_selahiyyet.csv", "permissions"),
    ("11_komponentler.csv", "components"),
    ("12_ehtiyat_hisseler.csv", "spare_parts"),
    ("13_istifadeciler.csv", "users"),
    ("14_nasazliqlar.csv", "fault_types"),
    ("15_qaliqlar.csv", "stock_moves"),
)

REQUIRED_COLUMNS = {
    "zones": "kod ad sahe_m2 funksiya daxil_olan cixan gigiyena_sinfi post_var",
    "positions": "kod ad tabedir novbeli vezifeler platforma_rolu",
    "equipment": "tag ad zona_kodu tip funksiya kritiklik menbe",
    "posts": "kod ad zonalar qurgular yer novbede_nefer vezife_kodu sebeb",
    "checklist": "post_kodu sira bend cavab_tipi vahid",
    "shift_schedule": "gun I_novbe II_novbe istirahet",
    "permissions": "rol novbe nasazliq is_jurnali anbar struktur istifadeciler",
    "components": "tag qurgu_tag kateqoriya ad atributlar ehtiyat_hisse_kodu menbe",
    "spare_parts": "kod ad kateqoriya atributlar vahid min_qaliq max_qaliq ref sebeb",
    "users": "login ad_soyad rol_kodu briqada",
    "fault_types": "kod kateqoriya ad kime_oturulur",
    "stock_moves": "ehtiyat_hisse_kodu miqdar",
}


def import_csv(connection: sqlite3.Connection, filename: str, table: str) -> int:
    source = DOCS / filename
    if not source.exists():
        source = SAMPLES / filename
        if not source.exists():
            raise FileNotFoundError(f"CSV source not found: {filename}")
        print(f"Using sample data: {source.relative_to(ROOT)}")
    with source.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or any(not name for name in reader.fieldnames):
            raise ValueError(f"CSV başlıqları yanlışdır: {source}")
        fields = reader.fieldnames
        table_columns = {row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')}
        if len(fields) != len(set(fields)) or not set(fields) <= table_columns:
            raise ValueError(f"{source.name}: təkrarlanan və ya tanınmayan sütunlar: {fields}")
        required = set(REQUIRED_COLUMNS[table].split())
        if not required <= set(fields):
            raise ValueError(f"{source.name}: çatışmayan sütunlar: {sorted(required - set(fields))}")
        count = 0
        for row in reader:
            if (filename == "03_vezifeler.csv" and row.get(fields[0]) == filename
                    and all(row[field] is None for field in fields[1:])):
                print(f"Warning: skipped filename-only line {reader.line_num} in {filename}")
                continue
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{source.name}: {reader.line_num}-ci sətirdə sütun sayı yanlışdır")
            if table == "users":
                row.update(ad=row["ad_soyad"], vezife_kodu=row["rol_kodu"],
                           parol_hash=generate_password_hash(secrets.token_urlsafe(32)))
            if table == "stock_moves":
                row["nov"] = "ilkin_qaliq"
            columns = list(row)
            quoted = ", ".join(f'"{column}"' for column in columns)
            placeholders = ", ".join("?" for _ in columns)
            connection.execute(f'INSERT INTO "{table}" ({quoted}) VALUES ({placeholders})',
                               [row[column] if row[column] != "" else None for column in columns])
            count += 1
        return count


def seed(database: Path, force: bool = False) -> None:
    database = database.resolve()
    if database.exists() and not force:
        raise FileExistsError(f"Baza artıq mövcuddur: {database}. Yeniləmək üçün --force istifadə edin.")
    database.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".seed-", suffix=".db", dir=database.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        with closing(sqlite3.connect(temporary)) as connection:
            with connection:
                create_tables(connection)
                for filename, table in SOURCES:
                    count = import_csv(connection, filename, table)
                    print(f"{filename} -> {table}: {count} rows")
        os.replace(temporary, database)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Database created: {database}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CSV fayllarından SQLite bazası qurur.")
    parser.add_argument("--database", type=Path, default=DEFAULT_DB, help="Baza faylının yolu")
    parser.add_argument("--force", action="store_true", help="Mövcud bazanı yeni baza ilə əvəz et")
    args = parser.parse_args()
    try:
        seed(args.database, args.force)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Xəta: {error}\n")


if __name__ == "__main__":
    main()
