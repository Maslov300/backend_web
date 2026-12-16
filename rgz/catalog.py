"""Фильтрация и сортировка каталога РГЗ."""

import re

from db import db
from db.models import CatalogBook

PAGE_SIZE = 20
TEXT_FIELDS = {
    'title': (CatalogBook.title, 180, 'названия'),
    'author': (CatalogBook.author, 160, 'автора'),
    'publisher': (CatalogBook.publisher, 180, 'издательства'),
}
SORT_FIELDS = {
    'title': (db.func.lower(CatalogBook.title), 'Название'),
    'author': (db.func.lower(CatalogBook.author), 'Автор'),
    'pages': (CatalogBook.pages, 'Количество страниц'),
    'publisher': (db.func.lower(CatalogBook.publisher), 'Издательство'),
    'cover': (CatalogBook.cover_url, 'Обложка'),
}
DIRECTIONS = {'asc': 'По возрастанию', 'desc': 'По убыванию'}


def validate_text(value, limit, label, *, required=False):
    if (required and not value) or len(value) > limit or (value and not value.isprintable()):
        raise ValueError(f'Проверьте поле {label}. Допустимо до {limit} символов.')
    return value


def validate_number(value, minimum, maximum, message):
    if not re.fullmatch(r'[0-9]{1,6}', value):
        raise ValueError(message)
    number = int(value)
    if not minimum <= number <= maximum:
        raise ValueError(message)
    return number


def catalog_query(args):
    statement = db.select(CatalogBook)
    filters = {}

    for name, (column, length, label) in TEXT_FIELDS.items():
        value = validate_text(args.get(name, '').strip(), length, label)
        if value:
            statement = statement.where(column.icontains(value, autoescape=True))
            filters[name] = value

    bounds = {}
    for name in ('min_pages', 'max_pages'):
        value = args.get(name, '').strip()
        if value:
            bounds[name] = validate_number(value, 1, 99999,
                                           'Укажите количество страниц от 1 до 99999.')
            filters[name] = str(bounds[name])
    minimum = bounds.get('min_pages', 1)
    maximum = bounds.get('max_pages', 99999)
    if minimum > maximum:
        raise ValueError('Нижняя граница не может быть больше верхней.')
    if bounds:
        statement = statement.where(CatalogBook.pages.between(minimum, maximum))

    sort = args.get('sort', 'title')
    direction = args.get('direction', 'asc')
    if sort not in SORT_FIELDS or direction not in DIRECTIONS:
        raise ValueError('Укажите допустимое поле и направление сортировки.')
    filters.update(sort=sort, direction=direction)
    column = SORT_FIELDS[sort][0]
    ordering = column.asc() if direction == 'asc' else column.desc()
    page = validate_number(args.get('page', '1'), 1, 999999, 'Укажите положительный номер страницы.')
    return statement.order_by(ordering, CatalogBook.id), filters, page
