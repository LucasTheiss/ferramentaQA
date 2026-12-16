from flask import (
    Blueprint, current_app, render_template, request, jsonify, redirect, session, url_for
)
from .db import get_db
from .decorators import login_required

bp = Blueprint('checklists', __name__)

RESPOSTAS_VALIDAS = {'Sim', 'Não', 'NA'}


def texto_preenchido(valor):
    return isinstance(valor, str) and valor.strip() != ''


def dados_checklist_validos(dados):
    return (
        isinstance(dados, dict)
        and texto_preenchido(dados.get('name'))
        and isinstance(dados.get('items'), list)
        and isinstance(dados.get('severityLevels'), list)
        and all(isinstance(item, dict) and texto_preenchido(item.get('question')) for item in dados['items'])
        and all(
            isinstance(nivel, dict) and texto_preenchido(nivel.get('name'))
            and type(nivel.get('time')) is int and nivel['time'] > 0
            for nivel in dados['severityLevels']
        )
    )


def buscar_checklist(cursor, checklist_id, user_id):
    cursor.execute("SELECT * FROM checklist WHERE id = %s AND usuario_id = %s", (checklist_id, user_id))
    return cursor.fetchone()


def buscar_itens_e_niveis(cursor, checklist_id):
    cursor.execute("SELECT * FROM item WHERE checklist_id = %s ORDER BY id", (checklist_id,))
    itens = cursor.fetchall()
    cursor.execute("SELECT * FROM nivel WHERE checklist_id = %s ORDER BY id", (checklist_id,))
    return itens, cursor.fetchall()


def salvar_itens_e_niveis(cursor, checklist_id, dados):
    itens = [(item['question'], checklist_id) for item in dados['items']]
    if itens:
        cursor.executemany("INSERT INTO item (question, checklist_id) VALUES (%s, %s)", itens)

    niveis = [(nivel['name'], nivel['time'], checklist_id) for nivel in dados['severityLevels']]
    if niveis:
        cursor.executemany("INSERT INTO nivel (nome, tempo, checklist_id) VALUES (%s, %s, %s)", niveis)


@bp.route('/')
@login_required
def index():
    with get_db().cursor() as cursor:
        cursor.execute('''
            SELECT c.id, c.nome, c.descricao, c.categoria, COUNT(i.id) as total_itens
            FROM checklist c
            LEFT JOIN item i ON c.id = i.checklist_id
            WHERE c.usuario_id = %s
            GROUP BY c.id
            ORDER BY c.data_criacao DESC
        ''', (session['user_id'],))
        checklists = cursor.fetchall()
    return render_template('index.html', dados=checklists)

@bp.route('/criar', methods=['GET', 'POST'])
@login_required
def criar():
    if request.method == 'GET':
        return render_template('criar.html')

    dados = request.get_json(silent=True)
    if not dados_checklist_validos(dados):
        return jsonify({'bool': False, 'message': 'Dados incompletos recebidos.'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO checklist (nome, descricao, categoria, usuario_id) VALUES (%s, %s, %s, %s) RETURNING id",
                (dados['name'], dados.get('description'), dados.get('category'), session['user_id'])
            )
            checklist_id = cursor.fetchone()['id']
            salvar_itens_e_niveis(cursor, checklist_id, dados)

        conn.commit()
        return jsonify({'bool': True, 'message': 'Checklist criado com sucesso!'})
    except Exception:
        conn.rollback()
        current_app.logger.exception("Erro ao criar checklist")
        return jsonify({'bool': False, 'message': 'Ocorreu um erro interno no servidor.'}), 500

@bp.route('/editar/<int:checklist_id>', methods=['GET', 'POST'])
@login_required
def editar(checklist_id):
    conn = get_db()
    with conn.cursor() as cursor:
        checklist_data = buscar_checklist(cursor, checklist_id, session['user_id'])
        if not checklist_data:
            return redirect(url_for('checklists.index'))

        if request.method == 'GET':
            itens, niveis = buscar_itens_e_niveis(cursor, checklist_id)
            return render_template('editar.html', checklist=checklist_data, itens=itens, niveis=niveis)

    dados = request.get_json(silent=True)
    if not dados_checklist_validos(dados):
        return jsonify({'bool': False, 'message': 'Dados incompletos recebidos.'}), 400

    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM item WHERE checklist_id = %s", (checklist_id,))
            cursor.execute("DELETE FROM nivel WHERE checklist_id = %s", (checklist_id,))
            cursor.execute(
                "UPDATE checklist SET nome = %s, descricao = %s, categoria = %s WHERE id = %s",
                (dados['name'], dados.get('description'), dados.get('category'), checklist_id)
            )
            salvar_itens_e_niveis(cursor, checklist_id, dados)

        conn.commit()
        return jsonify({'bool': True, 'message': 'Checklist atualizado com sucesso!'})
    except Exception:
        conn.rollback()
        current_app.logger.exception("Erro ao atualizar checklist")
        return jsonify({'bool': False, 'message': 'Erro interno ao salvar.'}), 500

@bp.route('/verificar/<int:checklist_id>', methods=['GET', 'POST'])
@login_required
def verificar(checklist_id):
    conn = get_db()
    with conn.cursor() as cursor:
        checklist_data = buscar_checklist(cursor, checklist_id, session['user_id'])
        if not checklist_data:
            return redirect(url_for('checklists.index'))

        if request.method == 'GET':
            itens, niveis = buscar_itens_e_niveis(cursor, checklist_id)
            return render_template('verificar.html', checklist=checklist_data, items=itens, niveis=niveis)

    respostas = request.get_json(silent=True)
    if not respostas or not isinstance(respostas, list):
        return jsonify({'bool': False, 'message': 'Nenhuma resposta recebida.'}), 400

    with conn.cursor() as cursor:
        cursor.execute("SELECT id, question FROM item WHERE checklist_id = %s", (checklist_id,))
        itens = {row['id']: row for row in cursor.fetchall()}
        cursor.execute("SELECT id, nome, tempo FROM nivel WHERE checklist_id = %s", (checklist_id,))
        niveis = {row['id']: row for row in cursor.fetchall()}

    for r in respostas:
        if (not isinstance(r, dict) or type(r.get('itemId')) is not int or r['itemId'] not in itens
                or type(r.get('severityId')) not in (int, type(None))
                or r.get('answer') not in RESPOSTAS_VALIDAS
                or (r['answer'] == 'Não' and r.get('severityId') not in niveis)
                or (r['answer'] != 'Não' and r.get('severityId') is not None)):
            return jsonify({'bool': False, 'message': 'Respostas inválidas.'}), 400

    ids_respondidos = [r['itemId'] for r in respostas]
    if len(ids_respondidos) != len(set(ids_respondidos)) or set(ids_respondidos) != set(itens):
        return jsonify({'bool': False, 'message': 'Responda cada item do checklist uma vez.'}), 400

    try:
        total_sim = sum(1 for r in respostas if r['answer'] == 'Sim')
        total_nao = sum(1 for r in respostas if r['answer'] == 'Não')
        score = 100.0 if (total_sim + total_nao) == 0 else (total_sim / (total_sim + total_nao)) * 100.0

        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO verificacao (checklist_id, score_aprovacao) VALUES (%s, %s) RETURNING id",
                (checklist_id, score)
            )
            verificacao_id = cursor.fetchone()['id']
            linhas = []
            for r in respostas:
                nivel = niveis.get(r.get('severityId'), {})
                linhas.append((verificacao_id, r['itemId'], r['answer'], r.get('severityId'),
                               itens[r['itemId']]['question'], nivel.get('nome'), nivel.get('tempo')))
            cursor.executemany('''
                INSERT INTO resposta (verificacao_id, item_id, resposta_texto, nivel_id, pergunta, nivel_nome, nivel_tempo)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            ''', linhas)

        conn.commit()
        return jsonify({'bool': True, 'message': 'Checklist finalizado com sucesso!'})
    except Exception:
        conn.rollback()
        current_app.logger.exception("Erro ao salvar verificacao")
        return jsonify({'bool': False, 'message': 'Ocorreu um erro interno ao salvar as respostas.'}), 500

@bp.route('/historico')
@login_required
def historico():
    with get_db().cursor() as cursor:
        cursor.execute('''
            SELECT v.id, v.data_verificacao, v.score_aprovacao, c.nome as checklist_nome
            FROM verificacao v
            JOIN checklist c ON v.checklist_id = c.id
            WHERE c.usuario_id = %s
            ORDER BY v.data_verificacao DESC
        ''', (session['user_id'],))
        verificacoes = cursor.fetchall()
    return render_template('historico.html', verificacoes=verificacoes)

@bp.route('/relatorio/<int:verificacao_id>')
@login_required
def relatorio(verificacao_id):
    with get_db().cursor() as cursor:
        cursor.execute('''
            SELECT v.id, v.data_verificacao, v.score_aprovacao, c.nome as checklist_nome, c.descricao, c.categoria
            FROM verificacao v
            JOIN checklist c ON v.checklist_id = c.id
            WHERE v.id = %s AND c.usuario_id = %s
        ''', (verificacao_id, session['user_id']))
        verificacao_info = cursor.fetchone()

        if not verificacao_info:
            return redirect(url_for('checklists.historico'))

        cursor.execute('''
            SELECT id, resposta_texto, pergunta, nivel_nome, nivel_tempo
            FROM resposta
            WHERE verificacao_id = %s
            ORDER BY id
        ''', (verificacao_id,))
        respostas = cursor.fetchall()

    return render_template('relatorio.html', info=verificacao_info, respostas=respostas)

@bp.route('/checklist/delete/<int:checklist_id>', methods=['DELETE'])
@login_required
def delete_checklist(checklist_id):
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM checklist WHERE id = %s AND usuario_id = %s", (checklist_id, session['user_id']))
            if cursor.rowcount == 0:
                return jsonify({'bool': False, 'message': 'Checklist não encontrado ou não autorizado.'}), 404

        conn.commit()
        return jsonify({'bool': True, 'message': 'Checklist excluído com sucesso.'})
    except Exception:
        conn.rollback()
        current_app.logger.exception("Erro ao excluir checklist")
        return jsonify({'bool': False, 'message': 'Erro interno ao excluir.'}), 500
