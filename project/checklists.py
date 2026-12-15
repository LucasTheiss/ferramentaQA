from flask import (
    Blueprint, render_template, request, jsonify, redirect, session, url_for
)
from .db import get_db_connection
from psycopg2.extras import RealDictCursor
from .decorators import login_required

bp = Blueprint('checklists', __name__)

@bp.route('/')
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

@bp.route('/criar', methods=['GET', 'POST'])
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

@bp.route('/editar/<int:checklist_id>', methods=['GET', 'POST'])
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
        return redirect(url_for('checklists.index'))
    
    if request.method == 'POST':
        dados = request.get_json()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM item WHERE checklist_id = %s", (checklist_id,))
                cur.execute("DELETE FROM nivel WHERE checklist_id = %s", (checklist_id,))
                
                cur.execute("UPDATE checklist SET nome = %s, descricao = %s, categoria = %s WHERE id = %s",
                            (dados['name'], dados.get('description'), dados.get('category'), checklist_id))
                
                itens = [(item['question'], checklist_id) for item in dados['items']]
                if itens:
                    cur.executemany("INSERT INTO item (question, checklist_id) VALUES (%s, %s)", itens)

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
    itens_data = cursor.fetchall()
    cursor.execute("SELECT * FROM nivel WHERE checklist_id = %s", (checklist_id,))
    niveis_data = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('editar.html', checklist=checklist_data, itens=itens_data, niveis=niveis_data)

@bp.route('/verificar/<int:checklist_id>', methods=['GET', 'POST'])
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
        return redirect(url_for('checklists.index'))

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

@bp.route('/historico')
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

@bp.route('/relatorio/<int:verificacao_id>')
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
        return redirect(url_for('checklists.historico'))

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

@bp.route('/checklist/delete/<int:checklist_id>', methods=['DELETE'])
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