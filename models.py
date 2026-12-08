"""SQLite tables for the structure in the project task map."""

import sqlite3


def create_tables(connection: sqlite3.Connection) -> None:
    """Create the project tables in a new SQLite database.

    Extra columns retain information present in the team's CSV files.
    Relationships are intentionally not enforced until the team's source
    data and reference codes have been reviewed together in D5.
    """
    connection.executescript("""
    CREATE TABLE users (id INTEGER PRIMARY KEY, login TEXT UNIQUE, ad TEXT,
        parol_hash TEXT, vezife_kodu TEXT, briqada TEXT, aktiv INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE zones (kod TEXT PRIMARY KEY, ad TEXT, sahe_m2 REAL, funksiya TEXT,
        gigiyena_sinfi TEXT, daxil_olan TEXT, cixan TEXT, post_var TEXT);
    CREATE TABLE posts (kod TEXT PRIMARY KEY, ad TEXT, zonalar TEXT, novbede_nefer INTEGER,
        vezife_kodu TEXT, qurgular TEXT, yer TEXT, sebeb TEXT);
    CREATE TABLE checklist (id INTEGER PRIMARY KEY, post_kodu TEXT, sira INTEGER,
        bend TEXT, cavab_tipi TEXT, vahid TEXT, UNIQUE(post_kodu, sira));
    CREATE TABLE equipment (tag TEXT PRIMARY KEY, ad TEXT, zona_kodu TEXT, tip TEXT,
        kritiklik TEXT, funksiya TEXT, menbe TEXT);
    CREATE TABLE components (tag TEXT PRIMARY KEY, qurgu_tag TEXT, kateqoriya TEXT,
        ad TEXT, atributlar TEXT, ehtiyat_hisse_kodu TEXT, menbe TEXT);
    CREATE TABLE spare_parts (kod TEXT PRIMARY KEY, ad TEXT, kateqoriya TEXT,
        atributlar TEXT, vahid TEXT, min_qaliq REAL, max_qaliq REAL, ref TEXT, sebeb TEXT);
    CREATE TABLE stock_moves (id INTEGER PRIMARY KEY, ehtiyat_hisse_kodu TEXT,
        miqdar REAL, nov TEXT, nasazliq_id INTEGER, user_id INTEGER, vaxt TEXT, qeyd TEXT);
    CREATE TABLE shifts (id INTEGER PRIMARY KEY, briqada TEXT, novbe_reisi_id INTEGER,
        baslama TEXT, bitme TEXT, status TEXT);
    CREATE TABLE shift_checks (id INTEGER PRIMARY KEY, shift_id INTEGER, user_id INTEGER,
        post_kodu TEXT, bend_id INTEGER, cavab TEXT, qeyd TEXT, vaxt TEXT);
    CREATE TABLE handovers (id INTEGER PRIMARY KEY, shift_id INTEGER, veren_id INTEGER,
        qebul_eden_id INTEGER, istehsal REAL, dayanmalar TEXT, qeyd TEXT, vaxt TEXT,
        novbeti_briqada TEXT, yarimciq_isler TEXT, tesdiq_vaxti TEXT, nasazliqlar_json TEXT);
    CREATE TABLE shift_events (id INTEGER PRIMARY KEY, shift_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL, action TEXT NOT NULL, vaxt TEXT NOT NULL, details TEXT);
    CREATE TABLE fault_types (kod TEXT PRIMARY KEY, kateqoriya TEXT, ad TEXT,
        elamet TEXT, kime_oturulur TEXT, menbe TEXT);
    CREATE TABLE faults (id INTEGER PRIMARY KEY, komponent_tag TEXT, qurgu_tag TEXT,
        nov_kodu TEXT, tesvir TEXT, acan_id INTEGER, texnik_id INTEGER, status TEXT,
        dayanma TEXT, dayanma_deq REAL, sebeb TEXT, gorulen_is TEXT, acilma TEXT, baglanma TEXT);
    CREATE TABLE fault_events (id INTEGER PRIMARY KEY, fault_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL, status TEXT NOT NULL, vaxt TEXT NOT NULL);
    CREATE TABLE work_logs (id INTEGER PRIMARY KEY, shift_id INTEGER, user_id INTEGER,
        qurgu_tag TEXT, "is" TEXT, baslama TEXT, bitme TEXT, qeyd TEXT);
    CREATE TABLE positions (kod TEXT PRIMARY KEY, ad TEXT, tabedir TEXT, novbeli TEXT,
        vezifeler TEXT, platforma_rolu TEXT);
    CREATE TABLE shift_schedule (gun INTEGER PRIMARY KEY, I_novbe TEXT, II_novbe TEXT, istirahet TEXT);
    CREATE TABLE permissions (rol TEXT PRIMARY KEY, novbe TEXT, nasazliq TEXT,
        anbar TEXT, struktur TEXT, istifadeciler TEXT);
    -- İstifadəçi hesabları üzrə admin əməlləri (kim, kimə, nə, nə vaxt).
    CREATE TABLE user_events (id INTEGER PRIMARY KEY, admin_id INTEGER NOT NULL,
        user_id INTEGER, action TEXT NOT NULL, details TEXT, vaxt TEXT NOT NULL);
    """)
