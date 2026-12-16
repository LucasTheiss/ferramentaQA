CREATE TABLE usuario (
    id SERIAL PRIMARY KEY,
    nome TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL, 
    senha TEXT NOT NULL, 
    data_criacao TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX usuario_email_minusculo ON usuario (lower(email));


CREATE TABLE checklist (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL, 
    nome TEXT NOT NULL,
    descricao TEXT,
    categoria TEXT,
    data_criacao TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuario (id) ON DELETE CASCADE 
);

CREATE TABLE item (
    id SERIAL PRIMARY KEY,
    question TEXT NOT NULL,
    checklist_id INTEGER NOT NULL,
    FOREIGN KEY (checklist_id) REFERENCES checklist (id) ON DELETE CASCADE
);

CREATE TABLE nivel (
    id SERIAL PRIMARY KEY,
    nome TEXT NOT NULL,
    tempo INTEGER NOT NULL,
    checklist_id INTEGER NOT NULL,
    FOREIGN KEY (checklist_id) REFERENCES checklist (id) ON DELETE CASCADE
);

CREATE TABLE verificacao (
    id SERIAL PRIMARY KEY,
    checklist_id INTEGER NOT NULL,
    data_verificacao TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    score_aprovacao REAL,
    FOREIGN KEY (checklist_id) REFERENCES checklist (id) ON DELETE CASCADE
);

CREATE TABLE resposta (
    id SERIAL PRIMARY KEY,
    verificacao_id INTEGER NOT NULL,
    item_id INTEGER,
    resposta_texto TEXT NOT NULL,
    nivel_id INTEGER,
    -- copia do item e do nivel na hora da verificacao
    pergunta TEXT NOT NULL,
    nivel_nome TEXT,
    nivel_tempo INTEGER,
    FOREIGN KEY (verificacao_id) REFERENCES verificacao (id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item (id) ON DELETE SET NULL,
    FOREIGN KEY (nivel_id) REFERENCES nivel (id) ON DELETE SET NULL 
);

CREATE TABLE notificacao (
    id SERIAL PRIMARY KEY,
    resposta_id INTEGER NOT NULL,
    destinatario_email TEXT NOT NULL,
    data_envio TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    data_limite TIMESTAMP WITH TIME ZONE NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pendente',
    FOREIGN KEY (resposta_id) REFERENCES resposta (id) ON DELETE CASCADE
);