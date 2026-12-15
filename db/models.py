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


class Garland(db.Model):
    __tablename__ = 'lab9_garlands'
    __table_args__ = (
        db.CheckConstraint('lantern_count BETWEEN 1 AND 24',
                           name='lab9_garlands_lantern_count_range'),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('lab8_users.id'),
                        nullable=False, index=True)
    title = db.Column(db.String(80), nullable=False)
    lantern_count = db.Column(db.Integer, nullable=False)
    is_public = db.Column(db.Boolean, nullable=False, default=False)

    author = db.relationship(User, backref='garlands')
