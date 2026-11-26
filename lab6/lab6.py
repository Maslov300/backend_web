from pathlib import Path
import sqlite3
from contextlib import closing
from flask import Blueprint, current_app, render_template, request, session

bp = Blueprint('lab6', __name__, template_folder='templates',
                 static_folder='static/lab6', static_url_path='/lab6/static')


def current_login():
    """Логин из сессии lab6 или из авторизации предыдущих лабораторных."""
    login = session.get('login')
    if login:
        return login

    # Лабораторная №5: пользователь хранится в PostgreSQL.
    if session.get('lab5_user_id'):
        try:
            from lab5.routes import current_user
            user = current_user()
        except Exception:
            user = None
        if user:
            return user['login']

    # Лабораторная №4: пользователи хранятся в памяти процесса.
    user_id = session.get('user_id')
    if user_id:
        from lab4.routes import users
        user = next((u for u in users if u['id'] == user_id), None)
        if user:
            return user['login']

    return ''


def get_db():
    path = Path(current_app.config.get(
        'LAB6_DATABASE', Path(current_app.instance_path) / 'offices.sqlite3'))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    with db:
        db.execute('''CREATE TABLE IF NOT EXISTS offices (
            number INTEGER PRIMARY KEY,
            tenant TEXT NOT NULL DEFAULT '',
            price INTEGER NOT NULL CHECK (price > 0)
        )''')
        db.executemany('''INSERT OR IGNORE INTO offices (number, tenant, price)
                          VALUES (?, '', ?)''',
                       [(i, 900 + i * 3) for i in range(1, 11)])
    return db


@bp.route('/lab6/')
def main():
    return render_template('lab6/lab6.html', login=current_login())


@bp.route('/lab6/json-rpc-api/', methods=['POST'])
def api():
    data = request.get_json(silent=True)
    rpc_id = data.get('id') if isinstance(data, dict) else None

    def success(result):
        return {'jsonrpc': '2.0', 'result': result, 'id': rpc_id}

    def error(code, message):
        return {'jsonrpc': '2.0', 'error': {'code': code,
                                           'message': message}, 'id': rpc_id}

    if not isinstance(data, dict) or data.get('jsonrpc') != '2.0' \
            or not isinstance(data.get('method'), str):
        return error(-32600, 'Invalid Request')

    method = data['method']
    if method == 'info':
        with closing(get_db()) as db:
            rows = db.execute('SELECT * FROM offices ORDER BY number')
            return success([dict(row) for row in rows])

    if method not in ('booking', 'cancellation'):
        return error(-32601, 'Method not found')

    login = current_login()
    if not login:
        return error(1, 'Unauthorized')

    number = data.get('params')
    # Число — по методичке; также принимаем стандартные формы params.
    if isinstance(number, list) and len(number) == 1:
        number = number[0]
    elif isinstance(number, dict):
        number = number.get('number')
    if type(number) is not int or not 1 <= number <= 10:
        return error(-32602, 'Invalid params')

    with closing(get_db()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        office = db.execute('SELECT tenant FROM offices WHERE number = ?',
                            (number,)).fetchone()
        if office is None:
            return error(-32602, 'Invalid params')
        if method == 'booking':
            if office['tenant']:
                return error(2, 'Already booked')
            db.execute('UPDATE offices SET tenant = ? WHERE number = ?',
                       (login, number))
        else:
            if not office['tenant']:
                return error(3, 'Not booked')
            if office['tenant'] != login:
                return error(4, 'Not your booking')
            db.execute("UPDATE offices SET tenant = '' WHERE number = ?",
                       (number,))
    return success('success')
