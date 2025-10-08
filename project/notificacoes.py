from flask import (
    Blueprint, render_template, request, jsonify, session, current_app
)
from .db import get_db_connection
from psycopg2.extras import RealDictCursor
from datetime import datetime, timedelta
from flask_mail import Message
from . import mail
from .decortators import login_required
import pytz

bp = Blueprint('notificacoes', __name__)

@bp.route('/notificar', methods=['POST'])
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
                          sender=('QA System', current_app.config['MAIL_USERNAME']),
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

@bp.route('/notificacoes')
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
    return render_template('notificacoes.html', notificacoes=lista_notificacoes, agora=datetime.now(pytz.timezone('America/Sao_Paulo')))

@bp.route('/notificacoes/resolver/<int:notificacao_id>', methods=['POST'])
@login_required
def resolver_notificacao(notificacao_id):
    user_id = session['user_id']
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor: # TODO
            # Validação de propriedade: Verifica se a notificação pertence ao usuário antes de alterar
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
