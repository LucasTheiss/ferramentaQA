from conftest import cadastrar_e_logar


def test_rotas_protegidas_redirecionam_para_login(client):
    resposta = client.get('/')
    assert resposta.status_code == 302
    assert '/auth/login' in resposta.location


def test_cadastro_e_login(client):
    resposta = cadastrar_e_logar(client)
    assert resposta.status_code == 302
    assert resposta.location == '/'
    assert client.get('/').status_code == 200


def test_senha_errada(client):
    cadastrar_e_logar(client)
    client.get('/auth/logout')
    resposta = client.post('/auth/login', data={'email': 'ana@teste.local', 'password': 'errada'})
    assert 'E-mail ou senha inválidos.' in resposta.get_data(as_text=True)


def test_email_duplicado(client):
    cadastrar_e_logar(client)
    resposta = client.post('/auth/cadastrar', data={'name': 'Outra', 'email': 'ana@teste.local', 'password': 'x'})
    assert 'Este e-mail já está em uso.' in resposta.get_data(as_text=True)


def test_logout_limpa_sessao(client):
    cadastrar_e_logar(client)
    client.get('/auth/logout')
    assert client.get('/').status_code == 302


def test_formularios_tem_token_csrf(app):
    app.config['WTF_CSRF_ENABLED'] = True
    pagina = app.test_client().get('/auth/login').get_data(as_text=True)
    assert 'name="csrf_token"' in pagina


def test_email_nao_diferencia_maiusculas(client):
    client.post('/auth/cadastrar', data={'name': 'Ana', 'email': ' Ana@Teste.local ', 'password': 'senha123'})

    duplicado = client.post('/auth/cadastrar', data={'name': 'Outra', 'email': 'ana@teste.local', 'password': 'x'})
    assert 'já está em uso' in duplicado.get_data(as_text=True)

    login = client.post('/auth/login', data={'email': 'ANA@teste.LOCAL', 'password': 'senha123'})
    assert login.status_code == 302
