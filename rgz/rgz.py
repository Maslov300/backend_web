"""РГЗ по WEB-программированию. Вариант 6 — каталог книг."""

import json
from pathlib import Path

from flask import Blueprint, g, redirect, render_template, request, url_for
from sqlalchemy.dialects.postgresql import insert
from werkzeug.exceptions import HTTPException

from db import db
from db.models import CatalogBook
from rgz.admin import CatalogAdmin, admin, create_admin, csrf_token, prepare_request
from rgz.catalog import DIRECTIONS, PAGE_SIZE, SORT_FIELDS, catalog_query

rgz = Blueprint('rgz', __name__, url_prefix='/rgz')
rgz.register_blueprint(admin)
rgz.before_request(prepare_request)
rgz.cli.add_command(create_admin)


@rgz.context_processor
def layout_context():
    return {'rgz_admin': g.get('rgz_admin'), 'csrf_token': csrf_token}


@rgz.after_request
def no_cache(response):
    response.headers['Cache-Control'] = 'no-store'
    return response


@rgz.errorhandler(404)
@rgz.errorhandler(HTTPException)
def error_page(error):
    return render_template('rgz/error.html', error=error), error.code


@rgz.route('/', strict_slashes=False)
def main():
    context = {'sort_fields': SORT_FIELDS, 'directions': DIRECTIONS}
    try:
        statement, filters, page = catalog_query(request.args)
    except ValueError as error:
        return render_template('rgz/catalog.html', filters=request.args, page=None,
                               error=str(error), **context), 400

    books = db.paginate(statement, page=page, per_page=PAGE_SIZE,
                        max_per_page=PAGE_SIZE, error_out=False)
    if page > max(1, books.pages):
        return redirect(url_for('rgz.main', page=max(1, books.pages), **filters))
    return render_template('rgz/catalog.html', filters=filters, page=books, **context)


@rgz.cli.command('init-db')
def init_db():
    """Создать таблицы каталога и администратора РГЗ."""
    db.metadata.create_all(db.engine, tables=[CatalogBook.__table__, CatalogAdmin.__table__])
    print('Таблицы rgz_books и rgz_admins готовы.')


@rgz.cli.command('seed')
def seed_catalog():
    """Добавить стартовые записи Open Library."""
    fixture = Path(__file__).with_name('data') / 'catalog.json'
    books = json.loads(fixture.read_text(encoding='utf-8'))
    statement = insert(CatalogBook).values(books)
    result = db.session.execute(statement.on_conflict_do_nothing(index_elements=['source_id']))
    db.session.commit()
    print(f'Добавлено книг: {result.rowcount}.')
