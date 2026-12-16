from flask import (
    Blueprint, current_app, render_template, request, redirect, session, url_for
)
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg2
from .db import get_db

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/cadastrar', methods=['GET', 'POST'])
def cadastrar():
    if request.method == 'POST':
        nome = request.form['name']
        email = request.form['email'].strip().lower()
        senha = request.form['password']

        hashed_password = generate_password_hash(senha)

        conn = get_db()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO usuario (nome, email, senha) VALUES (%s, %s, %s)",
                    (nome, email, hashed_password)
                )
            conn.commit()
            return redirect(url_for('auth.login'))
        except psycopg2.IntegrityError:
            conn.rollback()
            return render_template('cadastrar.html', error="Este e-mail já está em uso.")
        except Exception:
            conn.rollback()
            current_app.logger.exception("Erro ao cadastrar")
            return render_template('cadastrar.html', error="Ocorreu um erro ao cadastrar.")

    return render_template('cadastrar.html')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        senha = request.form['password']

        with get_db().cursor() as cursor:
            cursor.execute("SELECT * FROM usuario WHERE lower(email) = %s", (email,))
            user = cursor.fetchone()

        if user and check_password_hash(user['senha'], senha):
            session.clear()
            session['user_id'] = user['id']
            session['user_name'] = user['nome']
            return redirect(url_for('checklists.index'))

        return render_template('login.html', error="E-mail ou senha inválidos.")

    return render_template('login.html')

@bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
