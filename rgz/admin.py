"""Авторизация и управление книжным каталогом РГЗ."""

from functools import wraps
import re
import secrets
from urllib.parse import urlsplit

import click
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from flask.cli import with_appcontext
from sqlalchemy.dialects.postgresql import insert
from werkzeug.security import check_password_hash, generate_password_hash

from db import db
from db.models import CatalogBook
from rgz.catalog import validate_number, validate_text

admin = Blueprint('admin', __name__, url_prefix='/admin')
LOGIN_PATTERN = re.compile(r'[A-Za-z0-9._-]{3,48}')
PASSWORD_PATTERN = re.compile(r'[!-~]{8,128}')
BOOK_FIELDS = ('title', 'author', 'publisher', 'pages', 'cover_url')


class CatalogAdmin(db.Model):
    __tablename__ = 'rgz_admins'
    __table_args__ = (
        db.CheckConstraint('id = 1', name='rgz_admins_single_account'),
    )

    id = db.Column(db.SmallInteger, primary_key=True, autoincrement=False)
    login = db.Column(db.String(48), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    session_token = db.Column(db.String(64), nullable=False)


def csrf_token():
    token = session.get('rgz_csrf')
    if not token:
        token = secrets.token_urlsafe(32)
        session['rgz_csrf'] = token
    return token


def prepare_request():
    g.rgz_admin = None
    token = session.get('rgz_admin_token')
    if token:
        account = db.session.get(CatalogAdmin, 1)
        if account and secrets.compare_digest(token, account.session_token):
            g.rgz_admin = account
        else:
            session.pop('rgz_admin_token', None)

    if request.method == 'POST':
        expected = session.get('rgz_csrf')
        received = request.form.get('csrf_token', '')
        if not expected or not received.isascii() or not secrets.compare_digest(expected, received):
            abort(400, description='Форма устарела. Обновите страницу и повторите действие.')


def require_admin(view):
    @wraps(view)
    def protected(*args, **kwargs):
        if g.rgz_admin is None:
            return redirect(url_for('rgz.admin.login'))
        return view(*args, **kwargs)
    return protected


def validate_credentials(login, password):
    if not LOGIN_PATTERN.fullmatch(login):
        raise ValueError('Логин должен содержать 3–48 латинских букв, цифр или знаков . _ -.')
    if not PASSWORD_PATTERN.fullmatch(password):
        raise ValueError('Пароль должен содержать 8–128 латинских букв, цифр или знаков без пробелов.')


@admin.route('/login', methods=['GET', 'POST'])
def login():
    if g.rgz_admin is not None:
        return redirect(url_for('rgz.main'))
    if request.method == 'GET':
        return render_template('rgz/login.html', login='')

    name = request.form.get('login', '').strip()
    password = request.form.get('password', '')
    try:
        validate_credentials(name, password)
    except ValueError as error:
        return render_template('rgz/login.html', login=name, error=str(error)), 400

    account = db.session.get(CatalogAdmin, 1)
    if not account or account.login != name or not check_password_hash(account.password_hash, password):
        return render_template('rgz/login.html', login=name,
                               error='Неверный логин или пароль.'), 401

    session['rgz_admin_token'] = account.session_token
    session['rgz_csrf'] = secrets.token_urlsafe(32)
    flash('Вы вошли как администратор.', 'rgz-success')
    return redirect(url_for('rgz.main'))


@admin.route('/logout', methods=['POST'])
@require_admin
def logout():
    session.pop('rgz_admin_token', None)
    session.pop('rgz_csrf', None)
    flash('Вы вышли из учётной записи.', 'rgz-success')
    return redirect(url_for('rgz.main'))


@admin.route('/account', methods=['GET', 'POST'])
@require_admin
def account():
    if request.method == 'GET':
        return render_template('rgz/account.html')
    password = request.form.get('password', '')
    if not PASSWORD_PATTERN.fullmatch(password):
        return render_template('rgz/account.html', error='Введите текущий пароль.'), 400
    if not check_password_hash(g.rgz_admin.password_hash, password):
        return render_template('rgz/account.html', error='Неверный пароль.'), 401

    db.session.delete(g.rgz_admin)
    db.session.commit()
    session.pop('rgz_admin_token', None)
    session.pop('rgz_csrf', None)
    flash('Учётная запись удалена.', 'rgz-success')
    return redirect(url_for('rgz.main'))


def validate_cover(value):
    message = 'Укажите действительный HTTPS-адрес изображения обложки.'
    if not value or len(value) > 600 or not value.isprintable() or any(char.isspace() for char in value):
        raise ValueError(message)
    try:
        url = urlsplit(value)
        valid = url.scheme == 'https' and url.hostname and not url.username and not url.password
        if not valid or (url.port is not None and not 1 <= url.port <= 65535):
            raise ValueError(message)
    except ValueError:
        raise ValueError(message) from None
    return value


def book_form(book):
    values = {name: getattr(book, name) if book else '' for name in BOOK_FIELDS}
    if request.method == 'GET':
        return render_template('rgz/book_form.html', book=book, values=values)

    values = {name: request.form.get(name, '').strip() for name in BOOK_FIELDS}
    try:
        cleaned = {
            'title': validate_text(values['title'], 180, 'названия', required=True),
            'author': validate_text(values['author'], 160, 'автора', required=True),
            'publisher': validate_text(values['publisher'], 180, 'издательства', required=True),
            'pages': validate_number(values['pages'], 1, 99999,
                                     'Укажите количество страниц от 1 до 99999.'),
            'cover_url': validate_cover(values['cover_url']),
        }
    except ValueError as error:
        return render_template('rgz/book_form.html', book=book, values=values, error=str(error)), 400

    if book is None:
        db.session.add(CatalogBook(**cleaned))
        notice = 'Книга добавлена.'
    else:
        for name, value in cleaned.items():
            setattr(book, name, value)
        notice = 'Изменения сохранены.'
    db.session.commit()
    flash(notice, 'rgz-success')
    return redirect(url_for('rgz.main'))


@admin.route('/books/new', methods=['GET', 'POST'])
@require_admin
def create_book():
    return book_form(None)


@admin.route('/books/<int:book_id>/edit', methods=['GET', 'POST'])
@require_admin
def edit_book(book_id):
    return book_form(db.get_or_404(CatalogBook, book_id))


@admin.route('/books/<int:book_id>/delete', methods=['GET', 'POST'])
@require_admin
def delete_book(book_id):
    book = db.get_or_404(CatalogBook, book_id)
    if request.method == 'GET':
        return render_template('rgz/delete_book.html', book=book)
    db.session.delete(book)
    db.session.commit()
    flash('Книга удалена.', 'rgz-success')
    return redirect(url_for('rgz.main'))


@click.command('create-admin')
@click.argument('login')
@click.password_option()
@with_appcontext
def create_admin(login, password):
    """Создать единственного администратора каталога."""
    try:
        validate_credentials(login, password)
    except ValueError as error:
        raise click.ClickException(str(error)) from error

    statement = insert(CatalogAdmin).values(
        id=1, login=login, password_hash=generate_password_hash(password, method='pbkdf2:sha256'),
        session_token=secrets.token_urlsafe(32),
    )
    result = db.session.execute(statement.on_conflict_do_nothing(index_elements=['id']))
    if result.rowcount == 0:
        db.session.rollback()
        raise click.ClickException('В каталоге уже есть администратор.')
    db.session.commit()
    click.echo(f'Администратор {login} создан.')
