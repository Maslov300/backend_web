"""Лабораторная работа 9. Семь вечеров у ёлки."""

import re

from flask import Blueprint, abort, render_template, request, url_for
from flask_login import current_user
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from db import db
from db.models import TreeStop

lab9 = Blueprint('lab9', __name__, url_prefix='/lab9')


@lab9.route('/', strict_slashes=False)
def main():
    return render_template('lab9/lab9.html')


@lab9.after_request
def prevent_caching(response):
    response.headers['Cache-Control'] = 'no-store'
    return response


@lab9.errorhandler(HTTPException)
def api_error(error):
    return {'error': error.description}, error.code


def is_owner(stop):
    return current_user.is_authenticated and stop.user_id == current_user.id


def require_account():
    if not current_user.is_authenticated:
        abort(401, description='Войдите, чтобы изменить календарь.')


def get_stop(stop_id, *, modify=False):
    if modify:
        require_account()

    stop = db.session.get(TreeStop, stop_id, with_for_update=modify)
    if stop is None or (not stop.is_public and not is_owner(stop)):
        abort(404, description='Точка прогулки не найдена.')
    if modify and not is_owner(stop):
        abort(403, description='Изменять можно только свои точки.')
    return stop


def serialize(stop):
    return {
        'id': stop.id,
        'title': stop.title,
        'address': stop.address,
        'evening': stop.evening,
        'is_public': stop.is_public,
        'is_owner': is_owner(stop),
    }


def validate_text(value, lower, upper, message):
    text = value.strip() if isinstance(value, str) else ''
    if not lower <= len(text) <= upper or re.search(r'[\x00\ud800-\udfff]', text):
        abort(400, description=message)
    return text


def apply_fields(stop):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description='Ожидается JSON-объект.')

    title = validate_text(data.get('title'), 3, 60,
                          'Название должно содержать от 3 до 60 символов.')
    address = validate_text(data.get('address'), 5, 120,
                            'Адрес должен содержать от 5 до 120 символов.')
    evening = data.get('evening')
    if type(evening) is not int or not 1 <= evening <= 7:
        abort(400, description='Укажите номер вечера от 1 до 7.')

    public = data.get('is_public', bool(stop.is_public))
    if not isinstance(public, bool):
        abort(400, description='Публикация должна быть логическим значением.')

    stop.title = title
    stop.address = address
    stop.evening = evening
    stop.is_public = public


def save_stop(stop):
    try:
        db.session.flush()
        saved = serialize(stop)
        db.session.commit()
    except IntegrityError as error:
        db.session.rollback()
        if error.orig.diag.constraint_name == 'lab9_tree_stops_owner_evening_key':
            abort(409, description='У тебя уже есть ёлка на этот вечер.')
        raise
    return saved


@lab9.route('/api/stops', methods=['GET'])
def list_stops():
    visible = TreeStop.is_public.is_(True)
    if current_user.is_authenticated:
        visible = visible | (TreeStop.user_id == current_user.id)
    stops = db.session.scalars(
        db.select(TreeStop).where(visible).order_by(TreeStop.evening, TreeStop.id.desc())
    )
    return {'stops': [serialize(stop) for stop in stops]}


@lab9.route('/api/stops/<int:stop_id>', methods=['GET'])
def read_stop(stop_id):
    return serialize(get_stop(stop_id))


@lab9.route('/api/stops', methods=['POST'])
def create_stop():
    require_account()
    stop = TreeStop(user_id=current_user.id)
    apply_fields(stop)
    db.session.add(stop)
    saved = save_stop(stop)
    location = url_for('lab9.read_stop', stop_id=saved['id'])
    return saved, 201, {'Location': location}


@lab9.route('/api/stops/<int:stop_id>', methods=['PUT'])
def update_stop(stop_id):
    stop = get_stop(stop_id, modify=True)
    apply_fields(stop)
    return save_stop(stop)


@lab9.route('/api/stops/<int:stop_id>', methods=['DELETE'])
def delete_stop(stop_id):
    stop = get_stop(stop_id, modify=True)
    db.session.delete(stop)
    db.session.commit()
    return '', 204
