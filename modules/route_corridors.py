"""Master jalur (koridor) appointment — murni, tanpa DB/Flask."""
DEFAULT_CORRIDORS = (
    'Ketintang', 'Rungkut', 'Kenjeran', 'Mayjen S', 'Perak',
    'Gresik Kota', 'Gresik Cerme', 'Sidoarjo Kota', 'Malang Kota',
    'Sampang', 'Bangkalan', 'Pamekasan', 'Sumenep', 'Pasuruan',
    'Pandaan', 'Malang Khusus Batu', 'Lamongan', 'Tuban', 'Bojonegoro',
    'Mojokerto', 'Jombang', 'Kediri', 'Nganjuk', 'Jember', 'Probolinggo',
    'Tulungagung', 'Lumajang', 'Situbondo', 'Madiun', 'Bondowoso',
    'Blitar', 'Luar Kota',
)


def normalize_corridor_name(value):
    return ' '.join(str(value or '').strip().lower().split())


def resolve_corridor(value, corridors):
    key = normalize_corridor_name(value)
    if not key:
        return None
    for row in corridors:
        if normalize_corridor_name(row.get('name')) == key:
            return row
        for alias in row.get('aliases') or []:
            if normalize_corridor_name(alias) == key:
                return row
    return None
