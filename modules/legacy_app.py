"""Arsip & impor bertahap data APP legacy (APP 2.0) — parser murni.

Data lama diekspor dari Access (`mdb-export`) dengan kolom:
MARKETING, JAM, TGL, NAMA, JALUR, ALAMAT, TUJUAN, DRIVER, PLAT MOBIL,
HASIL, CATAT. Modul ini hanya menormalisasi dan merencanakan impor; penulisan
DB dilakukan CLI `scripts/import_legacy_app.py`.
"""
import hashlib
import re
from datetime import datetime, time

RESULT_MAP = {
    'TIDAK KETEMU': 'gagal',
    'DITEMUI': 'ditemui',
    'KETEMU': 'ditemui',
    'PROSPEK': 'prospek',
}


def _text(value):
    return ' '.join(str(value if value is not None else '').strip().split())


def _identity(value):
    """Normalisasi untuk fingerprint: buang beda huruf, spasi, dan tanda baca."""
    text = _text(value).upper()
    text = re.sub(r'[^A-Z0-9]+', ' ', text)
    return ' '.join(text.split())


def parse_legacy_date(value):
    """'09/14/22 00:00:00' / '9/4/2023' -> 'YYYY-MM-DD'; None bila invalid."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    text = _text(value)
    if not text:
        return None
    candidate = text.split(' ')[0]
    for fmt in ('%m/%d/%y', '%m/%d/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(candidate, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_legacy_time(value):
    """'12' / '1200' / '9' / '930' -> 'HH:MM'; None bila invalid."""
    if value is None:
        return None
    if isinstance(value, time):
        return f'{value.hour:02d}:{value.minute:02d}'
    text = _text(value)
    if not text:
        return None
    if ':' in text:
        parts = text.split(':')
        hour_text, minute_text = parts[0], parts[1][:2]
    elif text.isdigit():
        if len(text) <= 2:
            hour_text, minute_text = text, '0'
        elif len(text) == 3:
            hour_text, minute_text = text[:1], text[1:]
        elif len(text) == 4:
            hour_text, minute_text = text[:2], text[2:]
        else:
            return None
    else:
        return None
    try:
        hour = int(hour_text)
        minute = int(minute_text)
    except (TypeError, ValueError):
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return f'{hour:02d}:{minute:02d}'


def normalize_legacy_result(value):
    """HASIL legacy -> enum visit_result; nama driver/JALAN SENDIRI -> None."""
    return RESULT_MAP.get(_identity(value))


def legacy_fingerprint(row):
    """sha256 data bisnis satu kunjungan, stabil untuk dedup.

    Jam, sesi, driver, plat, dan hasil ikut dihitung: satu nasabah bisa
    dikunjungi beberapa kali pada tanggal yang sama, dan baris dengan hasil
    berbeda bukan duplikat. Catatan (`CATAT`) tidak diikutkan karena sering
    berisi timestamp teknis yang berbeda untuk baris yang sama.
    """
    date = parse_legacy_date(row.get('TGL')) or _identity(row.get('TGL'))
    visit_time = parse_legacy_time(row.get('JAM')) or _identity(row.get('JAM'))
    marketing = _identity(row.get('MARKETING'))
    name = _identity(row.get('NAMA'))
    address = _identity(row.get('ALAMAT'))
    sesi = _identity(row.get('TUJUAN'))
    driver = _identity(row.get('DRIVER'))
    plat = _identity(row.get('PLAT MOBIL'))
    hasil = _identity(row.get('HASIL'))
    payload = '|'.join((date, visit_time, marketing, name + ' ' + address,
                        sesi, driver, plat, hasil))
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _parse_sesi(tujuan):
    key = _identity(tujuan)
    if key in ('1', 'SESI 1', 'SESI1'):
        return '1'
    if key in ('2', 'SESI 2', 'SESI2'):
        return '2'
    return None


def _sesi_from_time(visit_time):
    if not visit_time:
        return None
    return '1' if visit_time < '12:00' else '2'


def _marketing_lookup(marketing_map):
    return {_identity(key): value
            for key, value in (marketing_map or {}).items() if value}


def plan_import(rows, corridors, marketing_map, existing=None):
    """Pisahkan baris legacy menjadi ready / quarantine / duplicates.

    `corridors` = list `{'id','name','aliases'}`; `marketing_map` memetakan
    nama marketing legacy ke username WorkHub; `existing` = set fingerprint
    yang sudah diimpor ke `appointments` (kolom `legacy_ref`).
    """
    from modules.route_corridors import resolve_corridor

    marketing = _marketing_lookup(marketing_map)
    existing = set(existing or ())
    ready = []
    quarantine = []
    duplicates = []
    seen = set()

    for row in rows or []:
        appointment_date = parse_legacy_date(row.get('TGL'))
        visit_time = parse_legacy_time(row.get('JAM'))
        sesi = _parse_sesi(row.get('TUJUAN')) or _sesi_from_time(visit_time)
        corridor = resolve_corridor(row.get('JALUR'), corridors or [])
        username = marketing.get(_identity(row.get('MARKETING')))
        fingerprint = legacy_fingerprint(row)

        reasons = []
        if not appointment_date:
            reasons.append('Tanggal tidak valid')
        if not visit_time:
            reasons.append('Jam tidak valid')
        if not _text(row.get('NAMA')):
            reasons.append('Nama nasabah kosong')
        if not corridor:
            reasons.append('Jalur tidak dikenal')
        if not username:
            reasons.append('Marketing tidak dikenal')

        item = {
            'fingerprint': fingerprint,
            'appointment_date': appointment_date,
            'visit_time': visit_time,
            'sesi': sesi,
            'corridor_id': corridor.get('id') if corridor else None,
            'marketing_username': username,
            'visit_result': normalize_legacy_result(row.get('HASIL')),
            'raw': dict(row),
        }
        if reasons:
            item['reasons'] = reasons
            quarantine.append(item)
        elif fingerprint in existing:
            duplicates.append(item)
        elif fingerprint in seen:
            # Duplikat di dalam file CSV yang sama: cukup satu yang diimpor.
            duplicates.append(item)
        else:
            seen.add(fingerprint)
            ready.append(item)

    return {
        'ready': ready,
        'quarantine': quarantine,
        'duplicates': duplicates,
    }


def archive_items(plan):
    """Semua baris yang harus masuk arsip: siap + duplikat + karantina."""
    return plan['ready'] + plan['duplicates'] + plan['quarantine']
