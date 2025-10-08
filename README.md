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
Crie um arquivo `.env` na raiz do projeto com as seguintes variáveis:

```
FLASK_SECRET_KEY
MAIL_USERNAME
MAIL_PASSWORD
MAIL_DEFAULT_SENDER
DATABASE_URL
```

### Criar o banco de dados
O banco é criado a partir do script `data/db_create.py`.

### Executar o servidor
Inicie a aplicação com:

```bash
python app.py
```

Acesse em: [https://127.0.0.1:5000](https://127.0.0.1:5000)

---

## Estrutura do Projeto

### `app.py`
Framework: Flask  
- Gerencia rotas, autenticação e sessão de usuários.  
- Renderiza templates e processa as requisições.  
- Realiza operações no banco PostgreSQL via `psycopg2`.  
- Envia e-mails de notificação com `Flask-Mail`.

### Banco de Dados
Banco: **PostgreSQL (Neon Cloud)**  
\
Controla logins, checklists, respostas, verificações e notificações.  

Tabelas principais:
- **usuarios** – Armazena logins e credenciais.  
- **checklist** – Metadados de cada checklist (nome, categoria, descrição).  
- **nivel** – Define níveis de gravidade e prazos.  
- **item** – Perguntas associadas aos checklists.  
- **verificacao** – Sessões de preenchimento de checklists.  
- **resposta** – Respostas individuais de cada item.  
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
- Sessões gerenciadas com Flask Session.  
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
