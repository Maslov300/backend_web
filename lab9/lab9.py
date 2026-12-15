"""Лабораторная работа 9. Мастерская новогодних фонариков."""

import re

from flask import Blueprint, abort, render_template, request, url_for
from flask_login import current_user
from werkzeug.exceptions import HTTPException

from db import db
from db.models import Garland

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


def is_owner(garland):
    return current_user.is_authenticated and garland.user_id == current_user.id


def require_account():
    if not current_user.is_authenticated:
        abort(401, description='Войдите, чтобы изменить гирлянды.')


def get_garland(garland_id, *, modify=False):
    if modify:
        require_account()

    garland = db.session.get(Garland, garland_id, with_for_update=modify)
    if garland is None:
        abort(404, description='Гирлянда не найдена.')

    owner = is_owner(garland)
    if not garland.is_public and not owner:
        abort(404, description='Гирлянда не найдена.')
    if modify and not owner:
        abort(403, description='Изменять можно только свои гирлянды.')

    return garland


def serialize(garland):
    return {
        'id': garland.id,
        'title': garland.title,
        'lantern_count': garland.lantern_count,
        'is_public': garland.is_public,
        'is_owner': is_owner(garland),
    }


def apply_fields(garland):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description='Ожидается JSON-объект.')

    title = data.get('title')
    title = title.strip() if isinstance(title, str) else ''
    if not 3 <= len(title) <= 80 or re.search(r'[\x00\ud800-\udfff]', title):
        abort(400, description='Название должно содержать от 3 до 80 символов.')

    count = data.get('lantern_count')
    if type(count) is not int or not 1 <= count <= 24:
        abort(400, description='Укажите целое число фонариков от 1 до 24.')

    public = data.get('is_public', bool(garland.is_public))
    if not isinstance(public, bool):
        abort(400, description='Видимость должна быть логическим значением.')

    garland.title = title
    garland.lantern_count = count
    garland.is_public = public


@lab9.route('/api/garlands', methods=['GET'])
def list_garlands():
    visible = Garland.is_public.is_(True)
    if current_user.is_authenticated:
        visible = visible | (Garland.user_id == current_user.id)
    garlands = db.session.scalars(
        db.select(Garland).where(visible).order_by(Garland.id.desc())
    )
    return {'garlands': [serialize(garland) for garland in garlands]}


@lab9.route('/api/garlands/<int:garland_id>', methods=['GET'])
def read_garland(garland_id):
    return serialize(get_garland(garland_id))


@lab9.route('/api/garlands', methods=['POST'])
def create_garland():
    require_account()
    garland = Garland(user_id=current_user.id)
    apply_fields(garland)
    db.session.add(garland)
    db.session.flush()
    payload = serialize(garland)
    location = url_for('lab9.read_garland', garland_id=garland.id)
    db.session.commit()
    return payload, 201, {'Location': location}


@lab9.route('/api/garlands/<int:garland_id>', methods=['PUT'])
def update_garland(garland_id):
    garland = get_garland(garland_id, modify=True)
    apply_fields(garland)
    payload = serialize(garland)
    db.session.commit()
    return payload


@lab9.route('/api/garlands/<int:garland_id>', methods=['DELETE'])
def delete_garland(garland_id):
    garland = get_garland(garland_id, modify=True)
    db.session.delete(garland)
    db.session.commit()
    return '', 204
