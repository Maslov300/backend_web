from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    from db.models import Article, Garland, User
    from lab5.routes import db_connect

    # Через тот же SSH-туннель и с теми же настройками, что в ЛР5.
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql+psycopg2://'
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'creator': db_connect,
        'pool_pre_ping': True,
    }
    db.init_app(app)

    @app.cli.command('init-lab8')
    def create_tables():
        """Создать таблицы восьмой лабораторной."""
        db.metadata.create_all(db.engine, tables=[User.__table__, Article.__table__])
        print('Таблицы lab8_users и lab8_articles готовы.')

    @app.cli.command('init-lab9')
    def create_lab9_table():
        """Создать таблицу гирлянд после инициализации пользователей ЛР8."""
        Garland.__table__.create(db.engine, checkfirst=True)
        print('Таблица lab9_garlands готова.')
