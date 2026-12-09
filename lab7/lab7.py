"""Лабораторная работа 7: API REST (список фильмов)."""

from flask import Blueprint, render_template, request

lab7 = Blueprint('lab7', __name__)


@lab7.route('/lab7/')
def main():
    return render_template('lab7/index.html')
