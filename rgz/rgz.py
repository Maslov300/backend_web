"""РГЗ по WEB-программированию. Вариант 6 — каталог книг."""

import json
from pathlib import Path

from flask import Blueprint, redirect, render_template, request, url_for
from sqlalchemy.dialects.postgresql import insert

from db import db
from db.models import CatalogBook
from rgz.catalog import DIRECTIONS, PAGE_SIZE, SORT_FIELDS, catalog_query

rgz = Blueprint('rgz', __name__, url_prefix='/rgz')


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
    """Создать таблицу каталога РГЗ."""
    CatalogBook.__table__.create(db.engine, checkfirst=True)
    print('Таблица rgz_books готова.')


@rgz.cli.command('seed')
def seed_catalog():
    """Добавить стартовые записи Open Library."""
    fixture = Path(__file__).with_name('data') / 'catalog.json'
    books = json.loads(fixture.read_text(encoding='utf-8'))
    statement = insert(CatalogBook).values(books)
    result = db.session.execute(statement.on_conflict_do_nothing(index_elements=['source_id']))
    db.session.commit()
    print(f'Добавлено книг: {result.rowcount}.')
