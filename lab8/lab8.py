"""Лабораторная работа 8. База знаний на Flask и ORM."""

from flask import Blueprint, redirect, render_template, request, url_for
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from db import db
from db.models import Article, User

lab8 = Blueprint('lab8', __name__, url_prefix='/lab8')
login_manager = LoginManager()
login_manager.login_view = "lab8.login"
login_manager.login_message = None


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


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
    login_user(user)
    return redirect(url_for("lab8.main"))


@lab8.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('lab8/login.html')

    name, password, error = credentials()
    if error:
        return render_template('lab8/login.html', error=error), 400
    user = User.query.filter_by(login=name).first()
    if not user or not check_password_hash(user.password_hash, password):
        error = 'Неверный логин или пароль'
        return render_template('lab8/login.html', error=error), 401

    remember = request.form.get("remember") == "on"
    login_user(user, remember=remember)
    if request.args.get('next') == url_for('lab8.articles'):
        return redirect(url_for('lab8.articles'))
    return redirect(url_for('lab8.main'))


@lab8.route('/articles')
@login_required
def articles():
    items = Article.query.filter_by(user_id=current_user.id).order_by(Article.id.desc()).all()
    return render_template('lab8/articles.html', articles=items)


@lab8.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return redirect(url_for('lab8.main'))


def article_form(article):
    error = None
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        text = request.form.get('text', '').strip()
        if not title or not text:
            error = 'Заполните заголовок и текст статьи'
        elif len(title) > 200:
            error = 'Заголовок не должен превышать 200 символов'
        else:
            article.title = title
            article.text = text
            article.is_public = 'is_public' in request.form
            db.session.add(article)
            db.session.commit()
            return redirect(url_for('lab8.articles'))

    return render_template('lab8/form.html', article=article, error=error), 400 if error else 200


@lab8.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    return article_form(Article(user_id=current_user.id))


def own_article(article_id):
    return Article.query.filter_by(id=article_id, user_id=current_user.id).first_or_404()


@lab8.route('/edit/<int:article_id>', methods=['GET', 'POST'])
@login_required
def edit(article_id):
    return article_form(own_article(article_id))


@lab8.route('/delete/<int:article_id>', methods=['POST'])
@login_required
def delete(article_id):
    article = own_article(article_id)
    db.session.delete(article)
    db.session.commit()
    return redirect(url_for('lab8.articles'))


@lab8.route('/public')
def public():
    items = Article.query.filter_by(is_public=True).order_by(Article.id.desc()).all()
    return render_template('lab8/articles.html', articles=items, public=True)


@lab8.route('/search')
def search():
    q = request.args.get('q', '').strip()
    visible = Article.is_public.is_(True)
    if current_user.is_authenticated:
        visible = visible | (Article.user_id == current_user.id)

    items = Article.query.filter(visible).order_by(Article.id.desc())
    if q:
        term = q.casefold()
        items = [item for item in items if term in item.title.casefold()
                 or term in item.text.casefold()]
    return render_template('lab8/articles.html', articles=items, q=q)
