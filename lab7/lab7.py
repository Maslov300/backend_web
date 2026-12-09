"""Лабораторная работа 7: API REST (список фильмов, хранение в PostgreSQL)."""

from datetime import date

from flask import Blueprint, jsonify, render_template, request

from lab5.routes import db_cursor

lab7 = Blueprint('lab7', __name__)


@lab7.route('/lab7/')
def main():
    ensure_films()
    return render_template('lab7/index.html')


# Начальные данные: при первом запуске переносятся в таблицу films.
films = [
    {
        "title": "Interstellar",
        "title_ru": "Интерстеллар",
        "year": 2014,
        "description": "Когда засуха, пыльные бури и вымирание растений приводят "
                       "человечество к продовольственному кризису, коллектив "
                       "исследователей и учёных отправляется сквозь червоточину "
                       "(которая предположительно соединяет области пространства-времени "
                       "через большое расстояние) в путешествие, чтобы превзойти прежние "
                       "ограничения для космических путешествий человека и найти планету "
                       "с подходящими для человечества условиями."
    },
    {
        "title": "The Shawshank Redemption",
        "title_ru": "Побег из Шоушенка",
        "year": 1994,
        "description": "Бухгалтер Энди Дюфрейн обвинён в убийстве собственной жены "
                       "и её любовника. Оказавшись в тюрьме под названием Шоушенк, он "
                       "сталкивается с жестокостью и беззаконием, царящими по обе стороны "
                       "решётки. Каждый, кто попадает в эти стены, становится их рабом до "
                       "конца жизни. Но Энди, обладающий живым умом и доброй душой, "
                       "находит подход как к заключённым, так и к охранникам, добиваясь их "
                       "особого к себе расположения."
    },
    {
        "title": "The Green Mile",
        "title_ru": "Зелёная миля",
        "year": 1999,
        "description": "Пол Эджкомб — начальник блока смертников в тюрьме "
                       "«Холодная гора». Каждый из узников, которых он однажды приводит "
                       "в блок, обвинён в страшном преступлении, и каждому по приговору "
                       "предстоит пройти по последнему в жизни коридору — «зелёной миле». "
                       "Но среди осуждённых появляется Джон Коффи, гигант с даром "
                       "исцелять, невиновный в том, за что его осудили."
    },
    {
        "title": "Fight Club",
        "title_ru": "Бойцовский клуб",
        "year": 1999,
        "description": "Уставший от скучной офисной жизни и хронической бессонницы "
                       "клерк знакомится с харизматичным мыловаром Тайлером Дёрденом, и "
                       "вместе они основывают подпольный бойцовский клуб — место, где "
                       "мужчины могут снова почувствовать себя живыми. Но клуб разрастается "
                       "и превращается во нечто гораздо большее, чем простые драки."
    },
    {
        "title": "Léon",
        "title_ru": "Леон",
        "year": 1994,
        "description": "Профессиональный киллер Леон живёт один и держится особняком, "
                       "никого не подпуская к себе. Когда кровожадный агент Управления по "
                       "борьбе с наркотиками Стэнсфилд убивает всю семью его соседей, "
                       "выжить удаётся только двенадцатилетней Матильде. Девочка остаётся "
                       "у Леона и просит научить её ремеслу убийцы."
    },
]

_schema_ready = False


def ensure_films():
    """Лениво создать таблицу films и наполнить её начальными данными."""
    global _schema_ready
    if _schema_ready:
        return
    with db_cursor() as cur:
        cur.execute("""CREATE TABLE IF NOT EXISTS films (
            id SERIAL PRIMARY KEY,
            title TEXT NOT NULL DEFAULT '',
            title_ru TEXT NOT NULL,
            year INTEGER NOT NULL,
            description TEXT NOT NULL
        )""")
        cur.execute("SELECT COUNT(*) AS n FROM films")
        if cur.fetchone()['n'] == 0:
            for film in films:
                cur.execute(
                    "INSERT INTO films (title, title_ru, year, description) "
                    "VALUES (%s, %s, %s, %s)",
                    (film['title'], film['title_ru'], film['year'], film['description']),
                )
    _schema_ready = True


def validate_film(film):
    """Проверить поля фильма, вернуть словарь ошибок (пустой, если всё верно)."""
    errors = {}

    title = (film.get('title') or '').strip()
    title_ru = (film.get('title_ru') or '').strip()
    if title_ru == '':
        errors['title_ru'] = 'Заполните русское название'
    if title == '' and title_ru == '':
        errors['title'] = 'Заполните хотя бы одно название'

    try:
        year = int(film.get('year'))
        if not 1895 <= year <= date.today().year:
            raise ValueError
    except (TypeError, ValueError):
        errors['year'] = f'Укажите год от 1895 до {date.today().year}'

    description = (film.get('description') or '').strip()
    if description == '':
        errors['description'] = 'Заполните описание'
    elif len(description) > 2000:
        errors['description'] = 'Описание не должно превышать 2000 символов'

    return errors


@lab7.route('/lab7/rest-api/films/', methods=['GET'])
def get_films():
    ensure_films()
    with db_cursor() as cur:
        cur.execute("SELECT id, title, title_ru, year, description FROM films ORDER BY id")
        rows = cur.fetchall()
    return jsonify([dict(row) for row in rows])


@lab7.route('/lab7/rest-api/films/<int:id>', methods=['GET'])
def get_film(id):
    ensure_films()
    with db_cursor() as cur:
        cur.execute(
            "SELECT id, title, title_ru, year, description FROM films WHERE id = %s",
            (id,),
        )
        row = cur.fetchone()
    if row is None:
        return '', 404
    return dict(row)


@lab7.route('/lab7/rest-api/films/<int:id>', methods=['DELETE'])
def del_film(id):
    ensure_films()
    with db_cursor() as cur:
        cur.execute("DELETE FROM films WHERE id = %s", (id,))
        deleted = cur.rowcount
    if deleted == 0:
        return '', 404
    return '', 204


@lab7.route('/lab7/rest-api/films/<int:id>', methods=['PUT'])
def put_film(id):
    ensure_films()
    film = request.get_json()
    errors = validate_film(film)
    if errors:
        return errors, 400
    if film['title'] == '' and film['title_ru'] != '':
        film['title'] = film['title_ru']
    with db_cursor() as cur:
        cur.execute(
            "UPDATE films SET title = %s, title_ru = %s, year = %s, description = %s "
            "WHERE id = %s",
            (film['title'], film['title_ru'], int(film['year']), film['description'], id),
        )
        updated = cur.rowcount
    if updated == 0:
        return '', 404
    return get_film(id)


@lab7.route('/lab7/rest-api/films/', methods=['POST'])
def add_film():
    ensure_films()
    film = request.get_json()
    errors = validate_film(film)
    if errors:
        return errors, 400
    if film['title'] == '' and film['title_ru'] != '':
        film['title'] = film['title_ru']
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO films (title, title_ru, year, description) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (film['title'], film['title_ru'], int(film['year']), film['description']),
        )
        new_id = cur.fetchone()['id']
    return jsonify(new_id)
