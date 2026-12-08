#!/usr/bin/env python3
"""Arsip & impor bertahap data APP legacy (Task 13).

Contoh:
  python3 scripts/import_legacy_app.py --csv tabel.csv --dry-run
  python3 scripts/import_legacy_app.py --csv tabel.csv --apply \
      --marketing-map marketing_map.json --batch 2026-12
  python3 scripts/import_legacy_app.py --csv tabel.csv --apply \
      --import-appointments --marketing-map marketing_map.json

`--dry-run` hanya membaca dan mencetak ringkasan. `--apply` menulis SEMUA
baris (siap, duplikat, karantina) ke arsip `legacy_app_visits` apa adanya;
`--import-appointments` menambahkan baris siap ke `appointments` dengan
`legacy_ref = fingerprint` (idempoten). Arsip dulu, impor bertahap kemudian:
baris yang sudah diarsip tetap bisa diimpor pada eksekusi terpisah.
"""
import argparse
import csv
import json
import os
import sys
from collections import Counter
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from modules.appointments_schema import ensure_appointments_schema  # noqa: E402
from modules.config import get_db_connection  # noqa: E402
from modules.helpers import detect_area, generate_appointment_display_id  # noqa: E402
from modules.legacy_app import archive_items, plan_import  # noqa: E402
from modules.route_corridors import DEFAULT_CORRIDORS  # noqa: E402


def _clip(value, limit):
    text = '' if value is None else str(value)
    return text[:limit]


def load_rows(path):
    with open(path, newline='', encoding='utf-8-sig') as fh:
        return list(csv.DictReader(fh))


def load_marketing_map(path):
    if not path:
        return {}
    with open(path, encoding='utf-8') as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise SystemExit('marketing map harus JSON object: {"NAMA LEGACY": "username"}')
    return data


def load_corridors(conn, branch_code):
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name FROM route_corridors WHERE branch_code=%s AND is_active=1",
            (branch_code,))
        rows = cursor.fetchall()
        if not rows:
            return [{'id': i + 1, 'name': name, 'aliases': []}
                    for i, name in enumerate(DEFAULT_CORRIDORS)]
        cursor.execute(
            """SELECT a.corridor_id, a.alias FROM route_corridor_aliases a
               JOIN route_corridors c ON c.id=a.corridor_id
               WHERE c.branch_code=%s""", (branch_code,))
        aliases = {}
        for row in cursor.fetchall():
            aliases.setdefault(row['corridor_id'], []).append(row['alias'])
        for row in rows:
            row['aliases'] = aliases.get(row['id'], [])
        return rows
    finally:
        cursor.close()


def load_existing(conn):
    """Fingerprint yang SUDAH diimpor ke `appointments` (legacy_ref).

    Bukan isi arsip: arsip boleh terisi lebih dulu, lalu impor appointment
    dijalankan bertahap tanpa kehilangan baris.
    """
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT legacy_ref FROM appointments WHERE legacy_ref IS NOT NULL")
        return {row[0] for row in cursor.fetchall()}
    finally:
        cursor.close()


def insert_archive(cursor, item, source_file, batch):
    raw = item['raw']
    cursor.execute(
        """INSERT IGNORE INTO legacy_app_visits
           (raw_marketing, raw_jam, raw_tgl, raw_nama, raw_jalur, raw_alamat,
            raw_tujuan, raw_driver, raw_plat, raw_hasil, raw_catat,
            appointment_date, visit_time, sesi, corridor_id,
            marketing_username, visit_result, fingerprint,
            source_file, import_batch)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (_clip(raw.get('MARKETING'), 100), _clip(raw.get('JAM'), 20),
         _clip(raw.get('TGL'), 40), _clip(raw.get('NAMA'), 150),
         _clip(raw.get('JALUR'), 150), _clip(raw.get('ALAMAT'), 500),
         _clip(raw.get('TUJUAN'), 50), _clip(raw.get('DRIVER'), 100),
         _clip(raw.get('PLAT MOBIL'), 30), _clip(raw.get('HASIL'), 100),
         _clip(raw.get('CATAT'), 40), item['appointment_date'],
         item['visit_time'], item['sesi'], item['corridor_id'],
         item['marketing_username'], item['visit_result'],
         item['fingerprint'], source_file, batch))


def import_appointment(conn, cursor, item):
    raw = item['raw']
    alamat = _clip(raw.get('ALAMAT'), 500)
    display_id = generate_appointment_display_id(conn)
    cursor.execute(
        """INSERT INTO appointments
           (display_id, marketing_username, marketing_name, team_name,
            nasabah_name, nasabah_phone, alamat, area, corridor_id,
            visit_time, appointment_date, sesi, status, driver_name, nopol,
            notes, visit_result, visit_note, completed_at, legacy_ref)
           VALUES (%s,%s,%s,'',%s,'',%s,%s,%s,%s,%s,%s,'completed',
                   %s,%s,%s,%s,%s,TIMESTAMP(%s,%s),%s)
           ON DUPLICATE KEY UPDATE id=id""",
        (display_id, item['marketing_username'],
         _clip(raw.get('MARKETING'), 100), _clip(raw.get('NAMA'), 150),
         alamat, detect_area(alamat), item['corridor_id'],
         item['visit_time'], item['appointment_date'], item['sesi'],
         _clip(raw.get('DRIVER'), 100).upper() or None,
         _clip(raw.get('PLAT MOBIL'), 20).upper() or None,
         'Impor legacy APP', item['visit_result'],
         _clip(raw.get('CATAT'), 255),
         item['appointment_date'], item['visit_time'], item['fingerprint']))
    return cursor.rowcount > 0


def connect(branch_code):
    """Koneksi DB; None bila tidak tersedia (dry-run tetap bisa jalan)."""
    try:
        return get_db_connection(branch_code=branch_code)
    except Exception as exc:
        print(f"[warn] DB tidak tersedia: {exc}")
        return None


def print_summary(rows, plan):
    print(f"Total baris      : {len(rows)}")
    print(f"Siap impor       : {len(plan['ready'])}")
    print(f"Karantina        : {len(plan['quarantine'])}")
    print(f"Sudah diimpor    : {len(plan['duplicates'])}")
    if plan['quarantine']:
        reasons = Counter(reason for item in plan['quarantine']
                          for reason in item.get('reasons', []))
        print("Alasan karantina :")
        for reason, count in reasons.most_common(8):
            print(f"  - {reason}: {count}")


def main():
    parser = argparse.ArgumentParser(description='Arsip & impor data APP legacy')
    parser.add_argument('--csv', required=True, help='CSV hasil mdb-export Tabel')
    parser.add_argument('--dry-run', action='store_true', help='hanya laporan (default)')
    parser.add_argument('--apply', action='store_true', help='tulis arsip ke DB')
    parser.add_argument('--import-appointments', action='store_true',
                        dest='import_appointments',
                        help='setelah arsip, impor baris siap ke appointments')
    parser.add_argument('--marketing-map', help='JSON {"NAMA LEGACY": "username"}')
    parser.add_argument('--branch-code', default='SBY')
    parser.add_argument('--batch', default=date.today().isoformat())
    parser.add_argument('--limit', type=int, default=0, help='batasi jumlah baris')
    args = parser.parse_args()

    if args.apply and args.dry_run:
        parser.error('--apply dan --dry-run tidak bisa bersamaan')
    if args.import_appointments and not args.apply:
        parser.error('--import-appointments memerlukan --apply')

    rows = load_rows(args.csv)
    if args.limit > 0:
        rows = rows[:args.limit]
    marketing_map = load_marketing_map(args.marketing_map)
    source_file = os.path.basename(args.csv)

    conn = connect(args.branch_code)
    if not conn and args.apply:
        raise SystemExit('DB tidak tersedia untuk --apply')
    try:
        corridors = [{'id': i + 1, 'name': name, 'aliases': []}
                     for i, name in enumerate(DEFAULT_CORRIDORS)]
        existing = set()
        if conn:
            if args.apply:
                ensure_appointments_schema(conn=conn)
            try:
                corridors = load_corridors(conn, args.branch_code)
                existing = load_existing(conn)
            except Exception as exc:
                print(f"[warn] master koridor/arsip belum siap: {exc}")

        plan = plan_import(rows, corridors, marketing_map, existing)
        print_summary(rows, plan)
        if not args.apply:
            print('Mode dry-run — tidak ada yang ditulis.')
            return

        cursor = conn.cursor()
        try:
            # Arsip = seluruh baris apa adanya, termasuk yang masuk karantina.
            archived = 0
            for item in archive_items(plan):
                insert_archive(cursor, item, source_file, args.batch)
                archived += cursor.rowcount
            imported = 0
            if args.import_appointments:
                for item in plan['ready']:
                    if import_appointment(conn, cursor, item):
                        imported += 1
            conn.commit()
        finally:
            cursor.close()
        print(f"Arsip ditulis    : {archived}")
        if args.import_appointments:
            print(f"Appointment impor: {imported}")
    finally:
        if conn:
            conn.close()


if __name__ == '__main__':
    main()
