"""Deteksi bentrok penugasan driver/kendaraan — murni, tanpa DB/Flask.

Satu kunjungan diasumsikan berdurasi 60 menit. Jam kosong memakai jam
mulai sesi (1 = 08:30, 2 = 14:30). Buffer 15 menit memberi ruang pindah.
"""
SESI_START = {'1': '08:30', '2': '14:30'}
VISIT_MINUTES = 60
DEFAULT_BUFFER_MINUTES = 15


def time_to_minutes(value):
    """'09:00' / '9:00' -> menit sejak tengah malam; None bila kosong/invalid."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    parts = text.split(':')
    if len(parts) < 2:
        return None
    try:
        hours = int(parts[0])
        minutes = int(parts[1][:2])
    except (TypeError, ValueError):
        return None
    if hours < 0 or hours > 23 or minutes < 0 or minutes > 59:
        return None
    return hours * 60 + minutes


def _start_minutes(row):
    start = time_to_minutes(row.get('visit_time'))
    if start is None:
        start = time_to_minutes(SESI_START.get(str(row.get('sesi') or '').strip()))
    return start


def _norm(value):
    return ' '.join(str(value or '').strip().upper().split())


def _overlaps(a_start, b_start, buffer_minutes):
    a_end = a_start + VISIT_MINUTES
    b_end = b_start + VISIT_MINUTES
    return a_start < b_end + buffer_minutes and b_start < a_end + buffer_minutes


def find_assignment_conflict(candidate, existing, buffer_minutes=DEFAULT_BUFFER_MINUTES):
    """Return konflik pertama (driver diprioritaskan), atau None.

    Baris `cancelled` dan baris dengan id yang sama diabaikan.
    """
    cand_start = _start_minutes(candidate)
    if cand_start is None:
        return None
    cand_driver = _norm(candidate.get('driver_name'))
    cand_nopol = _norm(candidate.get('nopol'))
    cand_date = str(candidate.get('appointment_date') or '')
    cand_id = candidate.get('id')

    rows = []
    for row in existing or []:
        if not row:
            continue
        if str(row.get('status') or '').lower() == 'cancelled':
            continue
        if cand_id is not None and row.get('id') == cand_id:
            continue
        if str(row.get('appointment_date') or '') != cand_date:
            continue
        row_start = _start_minutes(row)
        if row_start is None:
            continue
        if _overlaps(cand_start, row_start, buffer_minutes):
            rows.append(row)

    if cand_driver:
        for row in rows:
            if _norm(row.get('driver_name')) == cand_driver:
                return {'kind': 'driver', 'id': row.get('id'),
                        'display_id': row.get('display_id') or ''}
    if cand_nopol:
        for row in rows:
            if _norm(row.get('nopol')) == cand_nopol:
                return {'kind': 'nopol', 'id': row.get('id'),
                        'display_id': row.get('display_id') or ''}
    return None
