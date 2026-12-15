"""Лабораторная работа 9. Новогоднее задание от ИИ."""

from flask import Blueprint, render_template

lab9 = Blueprint('lab9', __name__, url_prefix='/lab9')


@lab9.route('/', strict_slashes=False)
def main():
    return render_template('lab9/lab9.html')
