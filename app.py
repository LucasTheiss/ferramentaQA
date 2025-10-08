from flask import Flask, render_template, request, jsonify, redirect, session, url_for
from datetime import datetime, timedelta
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
import os
from flask_wtf.csrf import CSRFProtect

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
csrf = CSRFProtect(app)

app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", 587)),
    MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "true").lower() == "true",
    MAIL_USE_SSL=os.getenv("MAIL_USE_SSL", "false").lower() == "true",
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
)
mail = Mail(app)

def get_db_connection():
    return psycopg2.connect(os.getenv("DATABASE_URL"))

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.template_filter('to_datetime')
def to_datetime(value, fmt="%Y-%m-%d %H:%M:%S"):
    return datetime.strptime(value, fmt)

@app.route('/login', methods=['GET', 'POST'])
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
            return redirect(url_for('index'))
        else:
            # Adicionar mensagem de erro para o template
            return render_template('login.html', error="E-mail ou senha inválidos.")
            
    return render_template('login.html') # Você precisará criar este template

@app.route('/cadastrar', methods=['GET', 'POST'])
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
            return redirect(url_for('login'))
        except psycopg2.IntegrityError: 
            return render_template('cadastrar.html', error="Este e-mail já está em uso.")
        except Exception as e:
            print(f"Erro ao cadastrar: {e}")
            return render_template('cadastrar.html', error="Ocorreu um erro ao cadastrar.")

    return render_template('cadastrar.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# --- Rotas Principais da Aplicação ---

@app.route('/')
@login_required
def index():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute('''
        SELECT c.id, c.nome, c.descricao, c.categoria, COUNT(i.id) as total_itens
        FROM checklist c
        LEFT JOIN item i ON c.id = i.checklist_id
        WHERE c.usuario_id = %s
        GROUP BY c.id
        ORDER BY c.data_criacao DESC
    ''', (user_id,))
    checklists = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('index.html', dados=checklists)

@app.route('/criar', methods=['GET', 'POST'])
@login_required
def criar():
    if request.method == 'GET':
        return render_template('criar.html')
    
    dados = request.get_json()
    user_id = session['user_id']

    if not all(k in dados for k in ['name', 'items', 'severityLevels']):
        return jsonify({'bool': False, 'message': 'Dados incompletos recebidos.'}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Insere o checklist associado ao usuário
            sql_checklist = "INSERT INTO checklist (nome, descricao, categoria, usuario_id) VALUES (%s, %s, %s, %s) RETURNING id"
            cursor.execute(sql_checklist, (dados['name'], dados.get('description'), dados.get('category'), user_id))
            checklist_id = cursor.fetchone()[0]

            # Insere os itens e níveis
            items = [(item['question'], checklist_id) for item in dados['items']]
            if items:
                cursor.executemany("INSERT INTO item (question, checklist_id) VALUES (%s, %s)", items)

            niveis = [(nivel['name'], nivel['time'], checklist_id) for nivel in dados['severityLevels']]
            if niveis:
                cursor.executemany("INSERT INTO nivel (nome, tempo, checklist_id) VALUES (%s, %s, %s)", niveis)
        
        conn.commit()
        return jsonify({'bool': True, 'message': 'Checklist criado com sucesso!'})

    except Exception as e:
        conn.rollback()
        print(f"Erro no banco de dados: {e}")
        return jsonify({'bool': False, 'message': 'Ocorreu um erro interno no servidor.'}), 500
    finally:
        conn.close()


@app.route('/editar/<int:checklist_id>', methods=['GET', 'POST'])
@login_required
def editar(checklist_id):
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute("SELECT * FROM checklist WHERE id = %s AND usuario_id = %s", (checklist_id, user_id))
    checklist_data = cursor.fetchone()
    if not checklist_data:
        cursor.close()
        conn.close()
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        dados = request.get_json()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM item WHERE checklist_id = %s", (checklist_id,))
                cur.execute("DELETE FROM nivel WHERE checklist_id = %s", (checklist_id,))
                
                cur.execute("UPDATE checklist SET nome = %s, descricao = %s, categoria = %s WHERE id = %s",
                            (dados['name'], dados.get('description'), dados.get('category'), checklist_id))
                
                items = [(item['question'], checklist_id) for item in dados['items']]
                if items:
                    cur.executemany("INSERT INTO item (question, checklist_id) VALUES (%s, %s)", items)

                niveis = [(nivel['name'], nivel['time'], checklist_id) for nivel in dados['severityLevels']]
                if niveis:
                    cur.executemany("INSERT INTO nivel (nome, tempo, checklist_id) VALUES (%s, %s, %s)", niveis)
            
            conn.commit()
            return jsonify({'bool': True, 'message': 'Checklist atualizado com sucesso!'})

        except Exception as e:
            conn.rollback()
            print(f"Erro ao atualizar: {e}")
            return jsonify({'bool': False, 'message': 'Erro interno ao salvar.'}), 500
        finally:
            conn.close()

    cursor.execute("SELECT * FROM item WHERE checklist_id = %s", (checklist_id,))
    items_data = cursor.fetchall()
    cursor.execute("SELECT * FROM nivel WHERE checklist_id = %s", (checklist_id,))
    niveis_data = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('editar.html', checklist=checklist_data, items=items_data, niveis=niveis_data)


##

@app.route('/verificar/<int:checklist_id>', methods=['GET', 'POST'])
@login_required
def verificar(checklist_id):
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute("SELECT * FROM checklist WHERE id = %s AND usuario_id = %s", (checklist_id, user_id))
    checklist_data = cursor.fetchone()
    
    if not checklist_data:
        cursor.close()
        conn.close()
        return redirect(url_for('index'))

    if request.method == 'POST':
        respostas = request.get_json()
        if not respostas:
            return jsonify({'bool': False, 'message': 'Nenhuma resposta recebida.'}), 400

        try:
            total_sim = sum(1 for r in respostas if r['answer'] == 'Sim')
            total_nao = sum(1 for r in respostas if r['answer'] == 'Não')
            score = 100.0 if (total_sim + total_nao) == 0 else (total_sim / (total_sim + total_nao)) * 100.0

            cursor.execute("INSERT INTO verificacao (checklist_id, score_aprovacao) VALUES (%s, %s) RETURNING id",
                           (checklist_id, score))
            verificacao_id = cursor.fetchone()['id']

            respostas_para_inserir = [
                (verificacao_id, r['itemId'], r['answer'], r.get('severityId')) for r in respostas
            ]
            
            cursor.executemany("INSERT INTO resposta (verificacao_id, item_id, resposta_texto, nivel_id) VALUES (%s, %s, %s, %s)",
                               respostas_para_inserir)

            conn.commit()
            return jsonify({'bool': True, 'message': 'Checklist finalizado com sucesso!'})

        except Exception as e:
            conn.rollback()
            print(f"Erro ao salvar verificação: {e}")
            return jsonify({'bool': False, 'message': 'Ocorreu um erro interno ao salvar as respostas.'}), 500
        finally:
            cursor.close()
            conn.close()

    cursor.execute("SELECT * FROM item WHERE checklist_id = %s", (checklist_id,))
    items_data = cursor.fetchall()
    cursor.execute("SELECT * FROM nivel WHERE checklist_id = %s", (checklist_id,))
    niveis_data = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('verificar.html', checklist=checklist_data, items=items_data, niveis=niveis_data)

@app.route('/historico')
@login_required
def historico():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    cursor.execute('''
        SELECT v.id, v.data_verificacao, v.score_aprovacao, c.nome as checklist_nome
        FROM verificacao v
        JOIN checklist c ON v.checklist_id = c.id
        WHERE c.usuario_id = %s
        ORDER BY v.data_verificacao DESC
    ''', (user_id,))
    verificacoes = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('historico.html', verificacoes=verificacoes)

@app.route('/relatorio/<int:verificacao_id>')
@login_required
def relatorio(verificacao_id):
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute('''
        SELECT v.id, v.data_verificacao, v.score_aprovacao, c.nome as checklist_nome, c.descricao, c.categoria
        FROM verificacao v
        JOIN checklist c ON v.checklist_id = c.id
        WHERE v.id = %s AND c.usuario_id = %s
    ''', (verificacao_id, user_id))
    verificacao_info = cursor.fetchone()

    if not verificacao_info:
        cursor.close()
        conn.close()
        return redirect(url_for('historico'))

    cursor.execute('''
        SELECT r.id, r.resposta_texto, i.question, n.nome as nivel_nome, n.tempo as nivel_tempo
        FROM resposta r
        JOIN item i ON r.item_id = i.id
        LEFT JOIN nivel n ON r.nivel_id = n.id
        WHERE r.verificacao_id = %s
    ''', (verificacao_id,))
    respostas = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('relatorio.html', info=verificacao_info, respostas=respostas)

@app.route('/notificar', methods=['POST'])
@login_required
def notificar():
    user_id = session['user_id']
    dados = request.get_json()
    resposta_id = dados.get('resposta_id')

    if not all(dados.get(key) for key in ['resposta_id', 'destinatario', 'assunto', 'corpo']):
        return jsonify({'bool': False, 'message': 'Dados incompletos.'}), 400

    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor: #TODO
            cursor.execute('''
                SELECT n.tempo 
                FROM resposta r 
                JOIN nivel n ON r.nivel_id = n.id
                JOIN item i ON r.item_id = i.id
                JOIN checklist c ON i.checklist_id = c.id
                WHERE r.id = %s AND c.usuario_id = %s
            ''', (resposta_id, user_id))
            resposta_info = cursor.fetchone()

            if not resposta_info or not resposta_info['tempo']:
                return jsonify({'bool': False, 'message': 'Item não encontrado ou não autorizado.'}), 404
            
            dias_para_resolver = resposta_info['tempo']
            data_limite = datetime.now() + timedelta(days=dias_para_resolver)

            msg = Message(subject=dados['assunto'],
                          sender=('QA System', app.config['MAIL_USERNAME']),
                          recipients=[dados['destinatario']],
                          body=dados['corpo'])
            mail.send(msg)

            cursor.execute('''
                INSERT INTO notificacao (resposta_id, destinatario_email, data_limite, status)
                VALUES (%s, %s, %s, 'Pendente')
            ''', (resposta_id, dados['destinatario'], data_limite))
        
        conn.commit()
        return jsonify({'bool': True, 'message': 'Notificação enviada e registrada com sucesso!'})
    except Exception as e:
        conn.rollback()
        print(f"Erro ao notificar: {e}")
        return jsonify({'bool': False, 'message': 'Ocorreu um erro ao enviar a notificação.'}), 500
    finally:
        conn.close()

@app.route('/notificacoes')
@login_required
def notificacoes():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    cursor.execute('''
        SELECT 
            n.id, n.destinatario_email, n.data_envio, n.data_limite, n.status,
            c.nome as checklist_nome, i.question, nv.nome as nivel_nome
        FROM notificacao n
        JOIN resposta r ON n.resposta_id = r.id
        JOIN item i ON r.item_id = i.id
        JOIN checklist c ON i.checklist_id = c.id
        JOIN nivel nv ON r.nivel_id = nv.id
        WHERE c.usuario_id = %s
        ORDER BY n.data_limite ASC
    ''', (user_id,))
    lista_notificacoes = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('notificacoes.html', notificacoes=lista_notificacoes, agora=datetime.now())

@app.route('/notificacoes/resolver/<int:notificacao_id>', methods=['POST'])
@login_required
def resolver_notificacao(notificacao_id):
    user_id = session['user_id']
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor: # TODO
            # Validação CRÍTICA de propriedade: Verifica se a notificação pertence ao usuário antes de alterar
            cursor.execute('''
                UPDATE notificacao n
                SET status = 'Resolvido'
                FROM resposta r, item i, checklist c
                WHERE n.id = %s
                  AND n.resposta_id = r.id
                  AND r.item_id = i.id
                  AND i.checklist_id = c.id
                  AND c.usuario_id = %s
            ''', (notificacao_id, user_id))

            if cursor.rowcount == 0:
                conn.rollback()
                return jsonify({'bool': False, 'message': 'Notificação não encontrada ou não autorizada.'}), 404
        
        conn.commit()
        return jsonify({'bool': True, 'message': 'Status atualizado para Resolvido.'})
    except Exception as e:
        conn.rollback()
        print(f"Erro ao resolver notificação: {e}")
        return jsonify({'bool': False, 'message': 'Erro ao atualizar o status.'}), 500
    finally:
        conn.close()

@app.route('/checklist/delete/<int:checklist_id>', methods=['POST'])
@login_required
def delete_checklist(checklist_id):
    user_id = session['user_id']
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM checklist WHERE id = %s AND usuario_id = %s", (checklist_id, user_id))
            
            if cursor.rowcount == 0:
                 return jsonify({'bool': False, 'message': 'Checklist não encontrado ou não autorizado.'}), 404

        conn.commit()
        return jsonify({'bool': True, 'message': 'Checklist excluído com sucesso.'})
    except Exception as e:
        conn.rollback()
        print(f"Erro ao excluir: {e}")
        return jsonify({'bool': False, 'message': 'Erro interno ao excluir.'}), 500
    finally:
        conn.close()

if __name__ == '__main__':
    app.run(debug=True)