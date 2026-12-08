"""API master jalur (koridor) appointment — APP 2.0.

Pembacaan terbuka untuk role yang memakai jalur (marketing, chief driver,
GA, admin); pengelolaan hanya GA/admin. Semua tulisan masuk activity_logs.
"""
from flask import request, jsonify, session

from modules.config import get_db_connection
from modules.helpers import role_required, log_activity_async
from modules.route_corridors import resolve_corridor

_READ_ROLES = ['marketing', 'chief_driver', 'ga', 'admin']
_WRITE_ROLES = ['ga', 'admin']


def _branch_code():
    return (session.get('branch_code') or 'SBY').strip() or 'SBY'


def _load_corridors(conn, active_only=True):
    """Koridor satu cabang + alias, digabung di Python (dua query)."""
    cursor = conn.cursor(dictionary=True)
    sql = "SELECT id, name, is_active FROM route_corridors WHERE branch_code=%s"
    if active_only:
        sql += " AND is_active=1"
    sql += " ORDER BY name"
    cursor.execute(sql, (_branch_code(),))
    rows = cursor.fetchall()
    cursor.execute("SELECT corridor_id, alias FROM route_corridor_aliases")
    aliases = cursor.fetchall()
    cursor.close()

    by_id = {}
    for row in rows:
        by_id[row['id']] = {
            'id': row['id'],
            'name': row['name'],
            'is_active': row.get('is_active', 1),
            'aliases': [],
        }
    for alias in aliases:
        target = by_id.get(alias.get('corridor_id'))
        if target is not None:
            target['aliases'].append(alias['alias'])
    return list(by_id.values())


def register_corridor_routes(app):

    @app.route('/api/corridors')
    @role_required(_READ_ROLES)
    def api_corridors():
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            data = _load_corridors(conn)
            conn.close()
            return jsonify({'data': data})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/corridors/resolve')
    @role_required(_READ_ROLES)
    def api_corridor_resolve():
        try:
            q = (request.args.get('q') or '').strip()
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            data = _load_corridors(conn)
            conn.close()
            return jsonify({'corridor': resolve_corridor(q, data)})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/corridors', methods=['POST'])
    @role_required(_WRITE_ROLES)
    def api_corridor_create():
        try:
            data = request.get_json(silent=True) or {}
            name = str(data.get('name') or '').strip()
            if not name:
                return jsonify({'status': 'error', 'msg': 'Nama jalur wajib diisi'}), 400

            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id FROM route_corridors WHERE branch_code=%s AND name=%s",
                (_branch_code(), name))
            if cursor.fetchone():
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': 'Jalur sudah ada'}), 400
            cursor.execute(
                "INSERT INTO route_corridors (branch_code, name) VALUES (%s, %s)",
                (_branch_code(), name))
            conn.commit()
            new_id = cursor.lastrowid
            cursor.close(); conn.close()

            log_activity_async(new_id, 'corridor_create', 'user',
                               session.get('user_name') or '', None,
                               {'name': name})
            return jsonify({'status': 'success', 'msg': 'Jalur ditambahkan',
                            'corridor': {'id': new_id, 'name': name,
                                         'is_active': 1, 'aliases': []}})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/corridors/<int:corridor_id>', methods=['PATCH'])
    @role_required(_WRITE_ROLES)
    def api_corridor_update(corridor_id):
        try:
            data = request.get_json(silent=True) or {}
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, name, is_active FROM route_corridors WHERE id=%s AND branch_code=%s",
                (corridor_id, _branch_code()))
            row = cursor.fetchone()
            if not row:
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': 'Jalur tidak ditemukan'}), 404

            fields, params = [], []
            if 'name' in data:
                name = str(data.get('name') or '').strip()
                if not name:
                    cursor.close(); conn.close()
                    return jsonify({'status': 'error', 'msg': 'Nama jalur wajib diisi'}), 400
                cursor.execute(
                    "SELECT id FROM route_corridors WHERE branch_code=%s AND name=%s AND id<>%s",
                    (_branch_code(), name, corridor_id))
                if cursor.fetchone():
                    cursor.close(); conn.close()
                    return jsonify({'status': 'error', 'msg': 'Jalur sudah ada'}), 400
                fields.append('name=%s')
                params.append(name)
            if 'is_active' in data:
                fields.append('is_active=%s')
                params.append(1 if data.get('is_active') else 0)
            if not fields:
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': 'Tidak ada perubahan'}), 400

            params.append(corridor_id)
            cursor.execute(
                f"UPDATE route_corridors SET {', '.join(fields)} WHERE id=%s", tuple(params))
            conn.commit()
            cursor.close(); conn.close()

            log_activity_async(corridor_id, 'corridor_update', 'user',
                               session.get('user_name') or '',
                               {'name': row['name'], 'is_active': row['is_active']},
                               {k: data[k] for k in data if k in ('name', 'is_active')})
            return jsonify({'status': 'success', 'msg': 'Jalur diperbarui'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500
