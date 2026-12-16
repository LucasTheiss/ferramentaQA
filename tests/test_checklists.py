import psycopg2

from conftest import cadastrar_e_logar, criar_checklist


def score_salvo(app):
    conn = psycopg2.connect(app.config['DATABASE_URL'])
    with conn.cursor() as cursor:
        cursor.execute('SELECT score_aprovacao FROM verificacao')
        scores = [row[0] for row in cursor.fetchall()]
    conn.close()
    return scores


def test_criar_checklist(logado):
    resposta = criar_checklist(logado)
    assert resposta.json['bool'] is True
    assert 'Login' in logado.get('/').get_data(as_text=True)


def test_criar_com_dados_incompletos(logado):
    resposta = logado.post('/criar', json={'name': 'Sem itens'})
    assert resposta.status_code == 400


def test_criar_rejeita_itens_e_niveis_invalidos(app, logado):
    invalidos = [
        {'items': ['texto solto'], 'severityLevels': []},
        {'items': [{}], 'severityLevels': []},
        {'items': [{'question': '  '}], 'severityLevels': []},
        {'items': [], 'severityLevels': [{'name': 'Alta', 'time': 'abc'}]},
        {'items': [], 'severityLevels': [{'name': 'Alta', 'time': 0}]},
        {'items': [], 'severityLevels': [{'name': '', 'time': 1}]},
    ]
    for dados in invalidos:
        assert logado.post('/criar', json={'name': 'X', **dados}).status_code == 400
    conn = psycopg2.connect(app.config['DATABASE_URL'])
    with conn.cursor() as cursor:
        cursor.execute('SELECT COUNT(*) FROM checklist')
        assert cursor.fetchone()[0] == 0
    conn.close()


def test_editar_checklist(logado, checklist):
    resposta = logado.post(f"/editar/{checklist['id']}", json={
        'name': 'Login revisado', 'items': [{'question': 'Nova pergunta'}], 'severityLevels': [],
    })
    assert resposta.json['bool'] is True
    assert 'Login revisado' in logado.get('/').get_data(as_text=True)


def test_editar_com_dados_incompletos(logado, checklist):
    resposta = logado.post(f"/editar/{checklist['id']}", json={'items': []})
    assert resposta.status_code == 400


def test_score_da_verificacao(app, logado, checklist):
    sim, nao = checklist['itens']
    resposta = logado.post(f"/verificar/{checklist['id']}", json=[
        {'itemId': sim, 'answer': 'Sim'},
        {'itemId': nao, 'answer': 'Não', 'severityId': checklist['nivel']},
    ])
    assert resposta.json['bool'] is True
    assert score_salvo(app) == [50.0]


def test_verificacao_so_com_na_vale_100(app, logado, checklist):
    logado.post(f"/verificar/{checklist['id']}", json=[
        {'itemId': item, 'answer': 'NA'} for item in checklist['itens']
    ])
    assert score_salvo(app) == [100.0]


def test_verificacao_rejeita_item_de_outro_checklist(app, logado, checklist):
    criar_checklist(logado, nome='Outro')
    conn = psycopg2.connect(app.config['DATABASE_URL'])
    with conn.cursor() as cursor:
        cursor.execute('SELECT MAX(id) FROM item')
        item_de_outro = cursor.fetchone()[0]
    conn.close()

    resposta = logado.post(f"/verificar/{checklist['id']}", json=[{'itemId': item_de_outro, 'answer': 'Sim'}])
    assert resposta.status_code == 400
    assert score_salvo(app) == []


def test_verificacao_exige_cada_item_uma_vez(app, logado, checklist):
    sim, nao = checklist['itens']
    for respostas in (
        [{'itemId': sim, 'answer': 'Sim'}],
        [{'itemId': sim, 'answer': 'Sim'}, {'itemId': sim, 'answer': 'Sim'}, {'itemId': nao, 'answer': 'NA'}],
    ):
        assert logado.post(f"/verificar/{checklist['id']}", json=respostas).status_code == 400
    assert score_salvo(app) == []


def test_verificacao_rejeita_ids_de_tipo_errado(app, logado, checklist):
    sim, nao = checklist['itens']
    for respostas in (
        [{'itemId': [sim], 'answer': 'Sim'}, {'itemId': nao, 'answer': 'Sim'}],
        [{'itemId': sim, 'answer': 'Sim'}, {'itemId': nao, 'answer': 'Não', 'severityId': {'id': 1}}],
    ):
        assert logado.post(f"/verificar/{checklist['id']}", json=respostas).status_code == 400
    assert score_salvo(app) == []


def test_nao_exige_nivel_de_gravidade(logado, checklist):
    resposta = logado.post(f"/verificar/{checklist['id']}", json=[{'itemId': checklist['itens'][0], 'answer': 'Não'}])
    assert resposta.status_code == 400


def test_excluir_checklist(logado, checklist):
    resposta = logado.delete(f"/checklist/delete/{checklist['id']}")
    assert resposta.json['bool'] is True
    assert logado.delete(f"/checklist/delete/{checklist['id']}").status_code == 404


def test_usuario_nao_acessa_checklist_de_outro(client, checklist):
    client.get('/auth/logout')
    cadastrar_e_logar(client, email='bruno@teste.local')

    assert client.get(f"/editar/{checklist['id']}").status_code == 302
    assert client.get(f"/verificar/{checklist['id']}").status_code == 302
    assert client.delete(f"/checklist/delete/{checklist['id']}").status_code == 404
    assert 'Login' not in client.get('/').get_data(as_text=True)


def test_editar_checklist_mantem_historico(app, logado, checklist):
    sim, nao = checklist['itens']
    logado.post(f"/verificar/{checklist['id']}", json=[
        {'itemId': sim, 'answer': 'Sim'},
        {'itemId': nao, 'answer': 'Não', 'severityId': checklist['nivel']},
    ])
    logado.post(f"/editar/{checklist['id']}", json={
        'name': 'Login', 'items': [{'question': 'Pergunta nova'}], 'severityLevels': [{'name': 'Baixa', 'time': 7}],
    })

    historico = logado.get('/historico').get_data(as_text=True)
    verificacao_id = historico.split('/relatorio/')[1].split('"')[0]
    relatorio = logado.get(f'/relatorio/{verificacao_id}').get_data(as_text=True)

    assert 'Mostra erro de senha?' in relatorio
    assert 'Bloqueia e-mail duplicado?' in relatorio
    assert 'Alta' in relatorio
    assert 'Pergunta nova' not in relatorio
