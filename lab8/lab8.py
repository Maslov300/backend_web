"""Лабораторная работа 8. База знаний на Flask и ORM."""

from flask import Blueprint, abort, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from db import db
from db.models import Article, User

lab8 = Blueprint('lab8', __name__, url_prefix='/lab8')


@lab8.route('/')
def main():
    return render_template('lab8/index.html')


def credentials():
    login = request.form.get('login', '').strip()
    password = request.form.get('password', '')
    error = None
    if not login or not password.strip():
        error = 'Заполните логин и пароль'
    elif len(login) > 80:
        error = 'Логин не должен превышать 80 символов'
    return login, password, error


@lab8.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('lab8/register.html')

    login, password, error = credentials()
    if not error and User.query.filter_by(login=login).first():
        error = 'Этот логин уже занят'
    if error:
        return render_template('lab8/register.html', error=error), 400

    password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    user = User(login=login, password_hash=password_hash)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return render_template('lab8/register.html', error='Этот логин уже занят'), 409
    return redirect(url_for('lab8.main'))
