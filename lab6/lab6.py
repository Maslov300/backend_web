"""Лабораторная работа №6: JSON-RPC API аренды офисов (PostgreSQL)."""
import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Blueprint, render_template, request, session

bp = Blueprint('lab6', __name__, template_folder='templates',
                 static_folder='static/lab6', static_url_path='/lab6/static')


def db_connect():
    """Подключиться к той же PostgreSQL-базе, что и в лабораторной №5.

    Параметры берутся из тех же переменных окружения (LAB5_DB_*), которые
    задаются на хостинге в /etc/backend_web.env, поэтому отдельные креды
    для lab6 не нужны.
    """
    return psycopg2.connect(
        host=os.environ.get('LAB5_DB_HOST', '127.0.0.1'),
        port=int(os.environ.get('LAB5_DB_PORT', '5432')),
        dbname=os.environ.get('LAB5_DB_NAME', 'matvey_mavrin_knowledge_base'),
        user=os.environ.get('LAB5_DB_USER', 'matvey_mavrin_knowledge_base'),
        password=os.environ.get('LAB5_DB_PASSWORD', ''),
        connect_timeout=5,
    )


@contextmanager
def db_cursor():
    """Всегда закрывать соединение; commit только при успехе."""
    conn = db_connect()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                yield cur
    finally:
        conn.close()


_schema_ready = False


def ensure_offices():
    """Создать таблицу offices и 10 кабинетов при первом обращении к API."""
    global _schema_ready
    if _schema_ready:
        return
    with db_cursor() as cur:
        cur.execute('''CREATE TABLE IF NOT EXISTS offices (
            number INTEGER PRIMARY KEY,
            tenant TEXT NOT NULL DEFAULT '',
            price INTEGER NOT NULL CHECK (price > 0)
        )''')
        cur.execute('''INSERT INTO offices (number, tenant, price)
                       SELECT n, '', 900 + n * 3 FROM generate_series(1, 10) AS n
                       ON CONFLICT (number) DO NOTHING''')
    _schema_ready = True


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
        ensure_offices()
        with db_cursor() as cur:
            cur.execute('SELECT number, tenant, price FROM offices ORDER BY number')
            return success([dict(row) for row in cur.fetchall()])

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

    ensure_offices()
    with db_cursor() as cur:
        # FOR UPDATE — блокировка строки, чтобы два запроса не арендовали
        # один кабинет одновременно.
        cur.execute('SELECT tenant FROM offices WHERE number = %s FOR UPDATE',
                    (number,))
        office = cur.fetchone()
        if office is None:
            return error(-32602, 'Invalid params')
        if method == 'booking':
            if office['tenant']:
                return error(2, 'Already booked')
            cur.execute('UPDATE offices SET tenant = %s WHERE number = %s',
                        (login, number))
        else:
            if not office['tenant']:
                return error(3, 'Not booked')
            if office['tenant'] != login:
                return error(4, 'Not your booking')
            cur.execute("UPDATE offices SET tenant = '' WHERE number = %s",
                        (number,))
    return success('success')
