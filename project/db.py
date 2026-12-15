import psycopg2
from flask import current_app, g
from psycopg2.extras import RealDictCursor


def get_db():
    """Conexao unica por requisicao; fechada automaticamente no fim dela."""
    if 'db' not in g:
        g.db = psycopg2.connect(current_app.config['DATABASE_URL'], cursor_factory=RealDictCursor)
    return g.db


def close_db(exc=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_app(app):
    app.teardown_appcontext(close_db)
