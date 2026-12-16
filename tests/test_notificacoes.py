import psycopg2

from project import mail


def resposta_nao_conforme(app, logado, checklist):
    logado.post(f"/verificar/{checklist['id']}", json=[
        {'itemId': checklist['itens'][0], 'answer': 'Não', 'severityId': checklist['nivel']},
        {'itemId': checklist['itens'][1], 'answer': 'Sim'},
    ])
    conn = psycopg2.connect(app.config['DATABASE_URL'])
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM resposta WHERE resposta_texto = 'Não'")
        resposta_id = cursor.fetchone()[0]
    conn.close()
    return resposta_id


def test_notificar_envia_email_e_registra(app, logado, checklist):
    resposta_id = resposta_nao_conforme(app, logado, checklist)

    with mail.record_messages() as enviados:
        resposta = logado.post('/notificar', json={
            'resposta_id': resposta_id, 'destinatario': 'dev@teste.local',
            'assunto': 'Correcao', 'corpo': 'Corrigir item',
        })

    assert resposta.json['bool'] is True
    assert [m.recipients for m in enviados] == [['dev@teste.local']]
    assert 'dev@teste.local' in logado.get('/notificacoes').get_data(as_text=True)


def test_notificar_com_dados_incompletos(logado):
    assert logado.post('/notificar', json={}).status_code == 400


def test_resolver_notificacao_inexistente(logado):
    assert logado.post('/notificacoes/resolver/999').status_code == 404


def test_notificacao_continua_valida_apos_editar_checklist(app, logado, checklist):
    resposta_id = resposta_nao_conforme(app, logado, checklist)
    logado.post(f"/editar/{checklist['id']}", json={'name': 'Login', 'items': [], 'severityLevels': []})

    resposta = logado.post('/notificar', json={
        'resposta_id': resposta_id, 'destinatario': 'dev@teste.local',
        'assunto': 'Correcao', 'corpo': 'Corrigir item',
    })

    assert resposta.json['bool'] is True
    assert 'Mostra erro de senha?' in logado.get('/notificacoes').get_data(as_text=True)


def test_notificar_rejeita_campos_de_tipo_errado(app, logado, checklist):
    resposta_id = resposta_nao_conforme(app, logado, checklist)
    base = {'resposta_id': resposta_id, 'destinatario': 'dev@teste.local', 'assunto': 'Correcao', 'corpo': 'Corrigir'}

    with mail.record_messages() as enviados:
        for campo, valor in (('resposta_id', 'abc'), ('destinatario', ['dev@teste.local']), ('destinatario', 'sem-arroba')):
            assert logado.post('/notificar', json={**base, campo: valor}).status_code == 400

    assert enviados == []


def test_prazo_da_notificacao_conta_a_partir_do_envio(app, logado, checklist):
    resposta_id = resposta_nao_conforme(app, logado, checklist)
    logado.post('/notificar', json={
        'resposta_id': resposta_id, 'destinatario': 'dev@teste.local', 'assunto': 'Correcao', 'corpo': 'Corrigir',
    })

    conn = psycopg2.connect(app.config['DATABASE_URL'])
    with conn.cursor() as cursor:
        cursor.execute("SET TIME ZONE 'America/Sao_Paulo'")
        cursor.execute('SELECT data_limite - data_envio FROM notificacao')
        assert cursor.fetchone()[0].days == 1  # nivel 'Alta' do fixture tem prazo de 1 dia
    conn.close()


def test_texto_do_email_e_montado_no_servidor(app, logado, checklist):
    resposta_id = resposta_nao_conforme(app, logado, checklist)

    with mail.record_messages() as enviados:
        logado.post('/notificar', json={
            'resposta_id': resposta_id, 'destinatario': 'dev@teste.local',
            'assunto': 'Promocao imperdivel', 'corpo': 'Clique aqui',
        })

    assert len(enviados) == 1
    assert 'Promocao' not in enviados[0].subject and 'Clique' not in enviados[0].body
    assert 'Mostra erro de senha?' in enviados[0].body
    assert 'Enviado por Ana' in enviados[0].body


def test_limite_diario_de_notificacoes(app, logado, checklist):
    resposta_id = resposta_nao_conforme(app, logado, checklist)
    app.config['NOTIFICACOES_POR_DIA'] = 2
    dados = {'resposta_id': resposta_id, 'destinatario': 'dev@teste.local'}

    with mail.record_messages() as enviados:
        assert logado.post('/notificar', json=dados).status_code == 200
        assert logado.post('/notificar', json=dados).status_code == 200
        assert logado.post('/notificar', json=dados).status_code == 429

    assert len(enviados) == 2
