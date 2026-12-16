# Ferramenta QA

Aplicação web desenvolvida para gerenciamento de checklists voltados à área de Quality Assurance (QA), com autenticação segura e banco de dados hospedado na nuvem.

## Visão Geral
O sistema permite criar, responder e monitorar checklists personalizados voltados à garantia de qualidade, integrando controle de pendências, envio automático de notificações por e-mail e relatórios completos de verificação.

---

## Como rodar o projeto

### Instalar dependências
Após ter o Python instalado, execute:

```bash
pip install -r requirements.txt
```

### Configurar variáveis de ambiente
Copie o `.env.example` para `.env` e preencha os valores. `SECRET_KEY` e `DATABASE_URL` são obrigatórias; as variáveis `MAIL_*` são usadas no envio das notificações.

### Criar o banco de dados
Com o `DATABASE_URL` configurado, crie as tabelas:

```bash
python data/db_create.py
```

Se o banco foi criado antes de existir a pasta `data/migracoes/`, rode os scripts dela em ordem (no `psql` ou no editor SQL do Neon):

```bash
psql "$DATABASE_URL" -f data/migracoes/001_resposta_guarda_pergunta_e_nivel.sql
psql "$DATABASE_URL" -f data/migracoes/002_email_sem_diferenca_de_maiusculas.sql
```

### Executar o servidor
Inicie a aplicação com:

```bash
python run.py
```

Acesse em: [http://127.0.0.1:5000](http://127.0.0.1:5000). Para ativar o modo debug, use `FLASK_DEBUG=1` no `.env`.

### Rodar os testes
Os testes usam um banco PostgreSQL separado, definido em `TEST_DATABASE_URL`. **O schema desse banco é apagado e recriado a cada teste**, então nunca aponte para o banco real.

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Para subir um Postgres local só para os testes:

```bash
docker run -d --name ferramentaqa-pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=qa_test -p 55432:5432 postgres:16
# TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:55432/qa_test
```

Os mesmos testes rodam no GitHub Actions a cada push (`.github/workflows/testes.yml`).

---

## Estrutura do Projeto

### `project/`
Framework: Flask, organizado com *application factory* (`create_app`) e Blueprints.
- `__init__.py` – Cria o app, carrega a configuração e registra extensões e Blueprints.
- `auth.py` – Cadastro, login e logout (senhas com hash do Werkzeug).
- `checklists.py` – Criação, edição, verificação, histórico e relatórios.
- `notificacoes.py` – Envio de e-mails de pendência (`Flask-Mail`) e controle de status.
- `db.py` – Uma conexão `psycopg2` por requisição, fechada automaticamente.
- `decorators.py` – `login_required` para as rotas protegidas.

### `tests/`
Testes com `pytest` cobrindo autenticação, isolamento de dados entre usuários, validação das entradas, cálculo da pontuação e notificações.

### Banco de Dados
Banco: **PostgreSQL (Neon Cloud)**  
\
Controla logins, checklists, respostas, verificações e notificações.  

Tabelas principais:
- **usuario** – Armazena logins e credenciais.  
- **checklist** – Metadados de cada checklist (nome, categoria, descrição).  
- **nivel** – Define níveis de gravidade e prazos.  
- **item** – Perguntas associadas aos checklists.  
- **verificacao** – Sessões de preenchimento de checklists.  
- **resposta** – Respostas individuais de cada item, com cópia da pergunta e do nível no momento da verificação (o histórico não muda quando o checklist é editado).  
- **notificacao** – Log de e-mails enviados e status (“Pendente”, “Resolvido”).  

### `templates/`
Motor de templates: **Jinja2**  
- Estrutura visual do site.  
- `base.html` atua como layout principal para todas as páginas.  
- As páginas dinâmicas exibem dados vindos diretamente do Flask.  

### `static/`
- **CSS (`style.css`)** → Identidade visual.  
- **JavaScript (.js)** → Manipulação do DOM, requisições assíncronas e pop-ups (SweetAlert2).  

---

## Funcionalidades Principais

### Autenticação de Usuários
- Sistema de login e cadastro seguro com hash de senha.  
- Sessões gerenciadas com Flask Session e proteção CSRF (Flask-WTF).  
- Diferenciação de dados por usuário.  

### Gestão de Checklists
- Criar, editar e excluir checklists personalizados.  
- Definir itens e níveis de gravidade com prazos.  
- Pesquisar e filtrar checklists dinamicamente.  

### Verificação e Relatórios
- Responder checklists e atribuir gravidades a respostas “Não”.  
- Cálculo automático da pontuação.  
- Histórico completo de verificações e relatórios detalhados.  

### Notificações e Pendências
- Envio automático de e-mails de pendências.  
- Controle de prazos e status de resolução.  
- Interface dedicada para acompanhamento de notificações.  

---

## Tecnologias Utilizadas
- **Flask** — Framework backend principal  
- **PostgreSQL (Neon Cloud)** — Banco de dados em nuvem  
- **Flask-Mail** — Envio de e-mails  
- **psycopg2** — Conexão com o banco de dados  
- **dotenv** — Gerenciamento de variáveis de ambiente  
- **Jinja2** — Renderização de templates HTML  
- **SweetAlert2** — Alertas e confirmações visuais  
- **pytest + GitHub Actions** — Testes automatizados e CI  
