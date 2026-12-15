from flask import (
    Blueprint, render_template, request, redirect, session, url_for
)
from werkzeug.security import generate_password_hash, check_password_hash
from .db import get_db_connection
import psycopg2
from psycopg2.extras import RealDictCursor

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/cadastrar', methods=['GET', 'POST'])
def cadastrar():
    if request.method == 'POST':
        nome = request.form['name']
        email = request.form['email']
        senha = request.form['password']
        
        hashed_password = generate_password_hash(senha)

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO usuario (nome, email, senha) VALUES (%s, %s, %s)",
                (nome, email, hashed_password)
            )
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('auth.login'))
        except psycopg2.IntegrityError: 
            return render_template('cadastrar.html', error="Este e-mail já está em uso.")
        except Exception as e:
            print(f"Erro ao cadastrar: {e}")
            return render_template('cadastrar.html', error="Ocorreu um erro ao cadastrar.")

    return render_template('cadastrar.html')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM usuario WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user['senha'], senha):
            session['user_id'] = user['id']
            session['user_name'] = user['nome']
            return redirect(url_for('checklists.index'))
        else:
          
            return render_template('login.html', error="E-mail ou senha inválidos.")
            
    return render_template('login.html') 

@bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))