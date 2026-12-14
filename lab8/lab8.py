"""Лабораторная работа 8. База знаний на Flask и ORM."""

from flask import Blueprint, render_template
from db.models import Article, User

lab8 = Blueprint('lab8', __name__, url_prefix='/lab8')


@lab8.route('/')
def main():
    return render_template('lab8/index.html')
