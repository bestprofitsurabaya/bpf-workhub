"""Check-in per titik kunjungan (APP 2.0) — tiba & selesai dengan bukti GPS.

Idempoten: satu baris per `(appointment_id, kind)`; kiriman ulang (retry
offline) memperbarui waktu/posisi, bukan membuat baris ganda.
"""


def record_checkin(cursor, appointment_id, driver_name, kind,
                   lat=None, lng=None, accuracy=None,
                   note='', photo_path=None):
    """INSERT ... ON DUPLICATE KEY UPDATE ke appointment_checkins."""
    cursor.execute(
        """INSERT INTO appointment_checkins
               (appointment_id, driver_name, kind, recorded_at, lat, lng,
                accuracy, note, photo_path)
           VALUES (%s, %s, %s, NOW(), %s, %s, %s, %s, %s)
           ON DUPLICATE KEY UPDATE
               driver_name=VALUES(driver_name), recorded_at=NOW(),
               lat=VALUES(lat), lng=VALUES(lng), accuracy=VALUES(accuracy),
               note=VALUES(note), photo_path=VALUES(photo_path)""",
        (appointment_id, (driver_name or '')[:100], kind,
         lat, lng, accuracy, (note or '')[:255], photo_path))
