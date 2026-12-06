"""E7: 1 həftəlik nümunə (demo) məlumat.

İstifadə: əvvəlcə ayrıca, boş test bazasını `seed.py` ilə yaradın:
    python seed.py --database data/demo.db
    python seed_demo.py --database data/demo.db

Yazılanlar: 14 növbə (qrafik 08_novbe_qrafiki.csv-dən), post qəbulları,
təhvillər, nasazlıqlar və onların tarixçəsi. Parollar təyin edilmir
(giriş üçün `flask set-password LOGIN`). Məlumat uydurmadır.
"""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import random
import sqlite3

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "data" / "factory.db"
TZ = timezone(timedelta(hours=4))
FIRST_DAY = datetime(2026, 11, 23, tzinfo=TZ)  # bazar ertəsi; 7 gün
TABLES = ("shifts", "shift_checks", "handovers", "shift_events", "faults", "fault_events", "work_logs")

DO_BY_ROLE = {
    "elektrik": "Elektrik bağlantıları yoxlanıldı, nasaz element dəyişdirildi",
    "avtomatika": "Sensor və idarəetmə dövrəsi yoxlanıldı, kalibrə edildi",
    "mexanik": "Mexaniki hissə yoxlanıldı, yeyilmiş detal dəyişdirildi",
}
# (qurğu etiketi, neçə dəfə) - bəzi qurğularda nasazlıq təkrarlanır
REPEATED = {"Z07-NAS-01": 3, "Z05-PRS-01": 2, "Z08-DOL-01": 3}


def iso(moment):
    return moment.isoformat(timespec="seconds")


def user_ids(connection):
    return {r["login"]: r["id"] for r in connection.execute("SELECT id, login FROM users")}


def build_shifts(connection, rng, users):
    schedule = connection.execute("SELECT * FROM shift_schedule ORDER BY gun LIMIT 7").fetchall()
    plan = []  # (briqada, start, end)
    for index, row in enumerate(schedule):
        day = FIRST_DAY + timedelta(days=index)
        plan.append((row["I_novbe"], day + timedelta(hours=8), day + timedelta(hours=16)))
        plan.append((row["II_novbe"], day + timedelta(hours=16), day + timedelta(hours=24)))
    return plan


def operator_posts(connection):
    posts = connection.execute("SELECT * FROM posts WHERE vezife_kodu='OPER' ORDER BY kod").fetchall()
    return [p for p in posts if (p["qurgular"] or "").strip()]


def pick_fault_plan(connection, rng, shifts_count, posts):
    """Hər nasazlıq üçün: növbə indeksi, qurğu, növ. 18 nasazlıq, 3 qurğuda təkrar."""
    equipment_post = {}
    for post in posts:
        for tag in (post["qurgular"] or "").split(";"):
            if tag.strip():
                equipment_post.setdefault(tag.strip(), post["kod"])
    items = []
    for tag, times in REPEATED.items():
        if tag in equipment_post:
            items += [tag] * times
    others = [t for t in sorted(equipment_post) if t not in REPEATED]
    rng.shuffle(others)
    items += others[: 18 - len(items)]
    rng.shuffle(items)
    return items, equipment_post


def main():
    parser = argparse.ArgumentParser(description="1 həftəlik nümunə məlumat yazır.")
    parser.add_argument("--database", type=Path, default=DEFAULT_DB)
    parser.add_argument("--force", action="store_true", help="Dəstəklənmir: mövcud məlumatlar silinmir")
    args = parser.parse_args()
    if args.force:
        parser.exit(1, "Xəta: --force dəstəklənmir. Nümunə üçün ayrıca boş baza yaradın.\n")
    if not args.database.is_file():
        parser.exit(1, "Xəta: baza tapılmadı. Əvvəlcə ayrıca test bazası yaradın.\n")
    rng = random.Random(2026)
    with closing(sqlite3.connect(args.database)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("BEGIN IMMEDIATE")
        existing = any(connection.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone() for table in TABLES)
        existing_moves = connection.execute(
            "SELECT 1 FROM stock_moves WHERE nov IS NULL OR nov != 'ilkin_qaliq' LIMIT 1"
        ).fetchone()
        if existing or existing_moves:
            parser.exit(1, "Xəta: bazada mövcud əməliyyatlar var. Ayrıca boş test bazası istifadə edin.\n")
        users = user_ids(connection)
        plan = build_shifts(connection, rng, users)
        posts = operator_posts(connection)
        fault_equipment, equipment_post = pick_fault_plan(connection, rng, len(plan), posts)
        checklist = {}
        for row in connection.execute("SELECT * FROM checklist ORDER BY post_kodu, sira"):
            checklist.setdefault(row["post_kodu"], []).append(row)
        fault_types = connection.execute("SELECT * FROM fault_types ORDER BY kod").fetchall()
        components = connection.execute("SELECT * FROM components ORDER BY tag").fetchall()
        technician = {}
        for row in connection.execute("""SELECT u.id, u.briqada, p.platforma_rolu FROM users u
                JOIN positions p ON p.kod=u.vezife_kodu WHERE u.briqada IS NOT NULL"""):
            technician[(row["platforma_rolu"], row["briqada"])] = row["id"]

        # nasazlıqları növbələrə payla: 18 nasazlıq 14 növbəyə, son 2-si açıq qalır
        last = len(plan) - 1
        fault_shift = sorted([last, last] + [rng.randrange(0, last) for _ in range(16)])
        faults_by_shift = {}
        for index, equipment_tag in enumerate(fault_equipment):
            faults_by_shift.setdefault(fault_shift[index], []).append(equipment_tag)

        fault_total = 0
        closed_total = 0
        for index, (team, start, end) in enumerate(plan):
            leader = users[f"novbe_reisi_{team.lower()}"]
            operator = users[f"operator_{team.lower()}"]
            cursor = connection.execute("INSERT INTO shifts (briqada,novbe_reisi_id,baslama,bitme,status) VALUES (?,?,?,?,?)",
                                        (team, leader, iso(start), iso(end), "baglandi"))
            shift_id = cursor.lastrowid
            connection.execute("INSERT INTO shift_events (shift_id,user_id,action,vaxt,details) VALUES (?,?,?,?,?)",
                               (shift_id, leader, "novbe_acildi", iso(start), team))
            # operator növbə üzrə dövr edən postu qəbul edir
            post = posts[index % len(posts)]
            moment = start + timedelta(minutes=10)
            for item in checklist.get(post["kod"], []):
                if item["cavab_tipi"] == "reqem":
                    answer, note = f"{rng.uniform(5, 95):.1f}", None
                else:
                    answer, note = "he", None
                    if rng.random() < 0.05:
                        answer, note = "yox", "Kiçik uyğunsuzluq, növbə rəisinə bildirildi"
                connection.execute("INSERT INTO shift_checks (shift_id,user_id,post_kodu,bend_id,cavab,qeyd,vaxt) VALUES (?,?,?,?,?,?,?)",
                                   (shift_id, operator, post["kod"], item["id"], answer, note, iso(moment)))
            connection.execute("INSERT INTO shift_events (shift_id,user_id,action,vaxt,details) VALUES (?,?,?,?,?)",
                               (shift_id, operator, "post_qebulu", iso(moment), post["kod"]))
            # laborant yalnız iş günü I növbədə (P10)
            if start.weekday() < 5 and start.hour == 8:
                lab = users["laborant"]
                moment = start + timedelta(minutes=15)
                for item in checklist.get("P10", []):
                    if item["cavab_tipi"] == "reqem":
                        answer = f"{rng.uniform(3, 14):.1f}"
                    else:
                        answer = "he"
                    connection.execute("INSERT INTO shift_checks (shift_id,user_id,post_kodu,bend_id,cavab,qeyd,vaxt) VALUES (?,?,?,?,?,?,?)",
                                       (shift_id, lab, "P10", item["id"], answer, None, iso(moment)))
                connection.execute("INSERT INTO shift_events (shift_id,user_id,action,vaxt,details) VALUES (?,?,?,?,?)",
                                   (shift_id, lab, "post_qebulu", iso(moment), "P10"))
            elif start.weekday() >= 5 or start.hour != 8:
                if rng.random() < 0.6:
                    connection.execute("INSERT INTO shift_events (shift_id,user_id,action,vaxt,details) VALUES (?,?,?,?,?)",
                                       (shift_id, leader, "laboratoriya_qeydi", iso(start + timedelta(hours=6)),
                                        "Hazır məhsulun görünüşü və dadı normal, ətraflı yoxlama növbəti iş günü"))

            # nasazlıqlar
            minutes_total = 0
            open_now = []
            last_shift = index == len(plan) - 1
            for k, equipment_tag in enumerate(faults_by_shift.get(index, [])):
                comps = [c for c in components if c["qurgu_tag"] == equipment_tag]
                if not comps:
                    continue
                component = rng.choice(comps)
                types = [t for t in fault_types if t["kateqoriya"] == component["kateqoriya"]]
                if not types:
                    continue
                fault_type = rng.choice(types)
                role = fault_type["kime_oturulur"]
                tech = technician.get((role, team))
                if not tech:
                    continue
                opened_by = operator if (equipment_post.get(equipment_tag) == post["kod"]) else leader
                opened = start + timedelta(minutes=40 + 55 * k + rng.randrange(20))
                stoppage = "he" if rng.random() < 0.6 else "yox"
                minutes = rng.choice([10, 15, 20, 30, 45, 60]) if stoppage == "he" else 0
                description = f"{fault_type['ad']}: {equipment_tag}"
                # sonuncu növbədə 2 nasazlıq açıq qalır (biri icrada, biri açıq)
                if last_shift and k < 2:
                    status = ("icrada", "aciq")[k]
                    cur = connection.execute("""INSERT INTO faults (komponent_tag,qurgu_tag,nov_kodu,tesvir,acan_id,texnik_id,
                        status,dayanma,acilma) VALUES (?,?,?,?,?,?,?,?,?)""",
                        (component["tag"], equipment_tag, fault_type["kod"], description, opened_by, tech, status, stoppage, iso(opened)))
                    fid = cur.lastrowid
                    steps = ["aciq", "qebul_edildi", "icrada"][: 3 if status == "icrada" else 1]
                    for s, status_name in enumerate(steps):
                        who = opened_by if s == 0 else tech
                        connection.execute("INSERT INTO fault_events (fault_id,user_id,status,vaxt) VALUES (?,?,?,?)",
                                           (fid, who, status_name, iso(opened + timedelta(minutes=8 * s))))
                    open_now.append({"id": fid, "label": f"#{fid} · {equipment_tag} · {description}",
                                     "acan_id": opened_by, "texnik_id": tech})
                else:
                    accepted = opened + timedelta(minutes=6)
                    started = accepted + timedelta(minutes=5)
                    closed = started + timedelta(minutes=max(minutes, 10) + 10)
                    cur = connection.execute("""INSERT INTO faults (komponent_tag,qurgu_tag,nov_kodu,tesvir,acan_id,texnik_id,
                        status,dayanma,dayanma_deq,sebeb,gorulen_is,acilma,baglanma) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (component["tag"], equipment_tag, fault_type["kod"], description, opened_by, tech, "baglandi",
                         stoppage, float(minutes), fault_type["ad"], DO_BY_ROLE[role], iso(opened), iso(closed)))
                    fid = cur.lastrowid
                    for who, status_name, when in ((opened_by, "aciq", opened), (tech, "qebul_edildi", accepted),
                                                  (tech, "icrada", started), (tech, "baglandi", closed)):
                        connection.execute("INSERT INTO fault_events (fault_id,user_id,status,vaxt) VALUES (?,?,?,?)",
                                           (fid, who, status_name, iso(when)))
                    minutes_total += minutes
                    closed_total += 1
                fault_total += 1

            # təhvil: növbəti növbənin briqadası
            next_team = plan[index + 1][0] if index + 1 < len(plan) else {"A": "B", "B": "C", "C": "A"}[team]
            if next_team == team:
                raise SystemExit("Qrafikdə ardıcıl eyni briqada var")
            receiver = users[f"novbe_reisi_{next_team.lower()}"]
            output = rng.randrange(9000, 14500, 50)
            connection.execute("""INSERT INTO handovers (shift_id,veren_id,qebul_eden_id,istehsal,dayanmalar,qeyd,vaxt,
                novbeti_briqada,yarimciq_isler,tesdiq_vaxti,nasazliqlar_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (shift_id, leader, receiver, output, str(minutes_total),
                 "Növbə sakit keçdi" if not open_now else "Açıq nasazlıqlara diqqət",
                 iso(end - timedelta(minutes=10)), next_team, None, iso(end),
                 json.dumps(open_now, ensure_ascii=False)))
            connection.execute("INSERT INTO shift_events (shift_id,user_id,action,vaxt,details) VALUES (?,?,?,?,?)",
                               (shift_id, leader, "tehvil_verildi", iso(end - timedelta(minutes=10)), next_team))
            connection.execute("INSERT INTO shift_events (shift_id,user_id,action,vaxt,details) VALUES (?,?,?,?,?)",
                               (shift_id, receiver, "tehvil_qebul_edildi", iso(end), None))
        # Mədaxil, nasazlığa bağlı məxaric və inventar düzəlişi bir hissə üzrə.
        part = connection.execute("""SELECT f.id, f.texnik_id, f.acilma, c.ehtiyat_hisse_kodu
            FROM faults f JOIN components c ON c.tag = f.komponent_tag
            JOIN spare_parts sp ON sp.kod = c.ehtiyat_hisse_kodu
            WHERE f.status = 'baglandi' ORDER BY f.id LIMIT 1""").fetchone()
        if part is None:
            raise SystemExit("Xəta: anbar nümunəsi üçün ehtiyat hissəsi olan nasazlıq tapılmadı.")
        opened = datetime.fromisoformat(part["acilma"])
        for kind, amount, fault_id, user_id, delay in (
            ("medaxil", 5, None, users["anbardar"], 2),
            ("mexaric", -1, part["id"], part["texnik_id"], 15),
            ("inventar", -1, None, users["anbardar"], 30),
        ):
            connection.execute("""INSERT INTO stock_moves
                (ehtiyat_hisse_kodu, miqdar, nov, nasazliq_id, user_id, vaxt)
                VALUES (?,?,?,?,?,?)""", (part["ehtiyat_hisse_kodu"], amount, kind,
                                         fault_id, user_id, iso(opened + timedelta(minutes=delay))))
        connection.commit()
        print(f"Növbə: {len(plan)}, nasazlıq: {fault_total} (bağlı: {closed_total}, açıq: {fault_total - closed_total}), anbar hərəkəti: 3")


if __name__ == "__main__":
    main()
