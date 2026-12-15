import os
from pathlib import Path

import psycopg2
import pytest

from project import create_app

SCHEMA = Path(__file__).resolve().parent.parent / 'data' / 'schema.sql'

# Banco separado de proposito: o schema e apagado e recriado a cada teste.
TEST_DATABASE_URL = os.getenv('TEST_DATABASE_URL')


@pytest.fixture
def app():
    if not TEST_DATABASE_URL:
        pytest.skip('TEST_DATABASE_URL nao definida')

    conn = psycopg2.connect(TEST_DATABASE_URL)
    with conn, conn.cursor() as cursor:
        cursor.execute('DROP SCHEMA public CASCADE; CREATE SCHEMA public;')
        cursor.execute(SCHEMA.read_text(encoding='utf-8'))
    conn.close()

    return create_app({
        'TESTING': True,
        'SECRET_KEY': 'teste',
        'DATABASE_URL': TEST_DATABASE_URL,
        'WTF_CSRF_ENABLED': False,
        'MAIL_SUPPRESS_SEND': True,
        'MAIL_USERNAME': 'qa@teste.local',
    })


@pytest.fixture
def client(app):
    return app.test_client()


def cadastrar_e_logar(client, email='ana@teste.local', senha='senha123'):
    client.post('/auth/cadastrar', data={'name': 'Ana', 'email': email, 'password': senha})
    return client.post('/auth/login', data={'email': email, 'password': senha})


def criar_checklist(client, nome='Login'):
    return client.post('/criar', json={
        'name': nome,
        'description': 'Fluxo de login',
        'category': 'Funcional',
        'items': [{'question': 'Mostra erro de senha?'}, {'question': 'Bloqueia e-mail duplicado?'}],
        'severityLevels': [{'name': 'Alta', 'time': 1}],
    })


@pytest.fixture
def logado(client):
    cadastrar_e_logar(client)
    return client


@pytest.fixture
def checklist(app, logado):
    """Cria um checklist para o usuario logado e devolve os ids dele."""
    criar_checklist(logado)
    conn = psycopg2.connect(app.config['DATABASE_URL'])
    with conn.cursor() as cursor:
        cursor.execute('SELECT id FROM checklist')
        checklist_id = cursor.fetchone()[0]
        cursor.execute('SELECT id FROM item WHERE checklist_id = %s ORDER BY id', (checklist_id,))
        itens = [row[0] for row in cursor.fetchall()]
        cursor.execute('SELECT id FROM nivel WHERE checklist_id = %s', (checklist_id,))
        nivel = cursor.fetchone()[0]
    conn.close()
    return {'id': checklist_id, 'itens': itens, 'nivel': nivel}
