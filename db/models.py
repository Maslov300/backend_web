from flask_login import UserMixin

from db import db


class User(UserMixin, db.Model):
    __tablename__ = 'lab8_users'

    id = db.Column(db.Integer, primary_key=True)
    login = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Article(db.Model):
    __tablename__ = 'lab8_articles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('lab8_users.id'),
                        nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    text = db.Column(db.Text, nullable=False)
    is_public = db.Column(db.Boolean, nullable=False, default=False)
    author = db.relationship(User)


class TreeStop(db.Model):
    __tablename__ = 'lab9_tree_stops'
    __table_args__ = (
        db.CheckConstraint('evening BETWEEN 1 AND 7', name='lab9_tree_stops_evening_check'),
        db.UniqueConstraint('user_id', 'evening', name='lab9_tree_stops_owner_evening_key'),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('lab8_users.id'), nullable=False)
    title = db.Column(db.String(60), nullable=False)
    address = db.Column(db.String(120), nullable=False)
    evening = db.Column(db.SmallInteger, nullable=False)
    is_public = db.Column(db.Boolean, nullable=False, default=False)

    author = db.relationship(User, backref='tree_stops')


class CatalogBook(db.Model):
    __tablename__ = 'rgz_books'
    __table_args__ = (
        db.CheckConstraint('pages BETWEEN 1 AND 99999', name='rgz_books_pages_check'),
    )

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    author = db.Column(db.String(160), nullable=False)
    pages = db.Column(db.Integer, nullable=False)
    publisher = db.Column(db.String(180), nullable=False)
    cover_url = db.Column(db.String(600), nullable=False)
    source_id = db.Column(db.String(24), unique=True)
    source_url = db.Column(db.String(300))
