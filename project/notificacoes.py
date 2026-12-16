import re
from flask import (
    Blueprint, render_template, request, jsonify, session, current_app
)
from datetime import datetime
from flask_mail import Message
import pytz
from . import mail
from .db import get_db
from .decorators import login_required

bp = Blueprint('notificacoes', __name__)

EMAIL_VALIDO = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')


def corpo_notificacao(info, remetente):
    return f"""Olá,

Uma não conformidade foi identificada e requer sua atenção:

Checklist: {info['checklist_nome']}
Item: {info['pergunta']}
Gravidade: {info['nivel_nome']}
Prazo para Resolução: {info['nivel_tempo']} dia(s)

Por favor, verifique e tome as ações necessárias.

Enviado por {remetente} pelo Sistema de QA"""

@bp.route('/notificar', methods=['POST'])
@login_required
def notificar():
    dados = request.get_json(silent=True) or {}

    destinatario = dados.get('destinatario')
    if (type(dados.get('resposta_id')) is not int
            or not isinstance(destinatario, str) or not EMAIL_VALIDO.fullmatch(destinatario.strip())):
        return jsonify({'bool': False, 'message': 'Dados incompletos.'}), 400
    destinatario = destinatario.strip()

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('''
                SELECT r.nivel_tempo, r.nivel_nome, r.pergunta, c.nome AS checklist_nome
                FROM resposta r
                JOIN verificacao v ON r.verificacao_id = v.id
                JOIN checklist c ON v.checklist_id = c.id
                WHERE r.id = %s AND c.usuario_id = %s
            ''', (dados['resposta_id'], session['user_id']))
            resposta_info = cursor.fetchone()

            if not resposta_info or not resposta_info['nivel_tempo']:
                return jsonify({'bool': False, 'message': 'Item não encontrado ou não autorizado.'}), 404

            # o cadastro e aberto: limite diario por usuario para o app nao virar envio de spam
            cursor.execute('''
                SELECT COUNT(*) AS total
                FROM notificacao n
                JOIN resposta r ON n.resposta_id = r.id
                JOIN verificacao v ON r.verificacao_id = v.id
                JOIN checklist c ON v.checklist_id = c.id
                WHERE c.usuario_id = %s AND n.data_envio > CURRENT_TIMESTAMP - INTERVAL '1 day'
            ''', (session['user_id'],))
            if cursor.fetchone()['total'] >= current_app.config['NOTIFICACOES_POR_DIA']:
                return jsonify({'bool': False, 'message': 'Limite diário de notificações atingido.'}), 429

            cursor.execute('''
                INSERT INTO notificacao (resposta_id, destinatario_email, data_limite, status)
                VALUES (%s, %s, CURRENT_TIMESTAMP + %s * INTERVAL '1 day', 'Pendente')
            ''', (dados['resposta_id'], destinatario, resposta_info['nivel_tempo']))

            # texto montado no servidor: o usuario escolhe so o destinatario
            mail.send(Message(subject=f'Ação Necessária: Não Conformidade em "{resposta_info["checklist_nome"]}"',
                              sender=('QA System', current_app.config['MAIL_USERNAME']),
                              recipients=[destinatario],
                              body=corpo_notificacao(resposta_info, session.get('user_name', 'um usuário'))))

        conn.commit()
        return jsonify({'bool': True, 'message': 'Notificação enviada e registrada com sucesso!'})
    except Exception:
        conn.rollback()
        current_app.logger.exception("Erro ao notificar")
        return jsonify({'bool': False, 'message': 'Ocorreu um erro ao enviar a notificação.'}), 500

@bp.route('/notificacoes')
@login_required
def notificacoes():
    with get_db().cursor() as cursor:
        cursor.execute('''
            SELECT
                n.id, n.destinatario_email, n.data_envio, n.data_limite, n.status,
                c.nome as checklist_nome, r.pergunta, r.nivel_nome
            FROM notificacao n
            JOIN resposta r ON n.resposta_id = r.id
            JOIN verificacao v ON r.verificacao_id = v.id
            JOIN checklist c ON v.checklist_id = c.id
            WHERE c.usuario_id = %s
            ORDER BY n.data_limite ASC
        ''', (session['user_id'],))
        lista_notificacoes = cursor.fetchall()

    return render_template('notificacoes.html', notificacoes=lista_notificacoes, agora=datetime.now(pytz.timezone('America/Sao_Paulo')))

@bp.route('/notificacoes/resolver/<int:notificacao_id>', methods=['POST'])
@login_required
def resolver_notificacao(notificacao_id):
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('''
                UPDATE notificacao n
                SET status = 'Resolvido'
                FROM resposta r, verificacao v, checklist c
                WHERE n.id = %s
                  AND n.resposta_id = r.id
                  AND r.verificacao_id = v.id
                  AND v.checklist_id = c.id
                  AND c.usuario_id = %s
            ''', (notificacao_id, session['user_id']))

            if cursor.rowcount == 0:
                conn.rollback()
                return jsonify({'bool': False, 'message': 'Notificação não encontrada ou não autorizada.'}), 404

        conn.commit()
        return jsonify({'bool': True, 'message': 'Status atualizado para Resolvido.'})
    except Exception:
        conn.rollback()
        current_app.logger.exception("Erro ao resolver notificacao")
        return jsonify({'bool': False, 'message': 'Erro ao atualizar o status.'}), 500
