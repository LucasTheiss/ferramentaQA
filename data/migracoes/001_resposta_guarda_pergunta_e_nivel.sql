-- Para bancos criados antes desta versao do schema.sql.
-- Respostas de verificacoes cujos itens ja foram apagados por uma edicao nao existem mais e nao podem ser recuperadas.
BEGIN;

ALTER TABLE resposta
    ADD COLUMN pergunta TEXT,
    ADD COLUMN nivel_nome TEXT,
    ADD COLUMN nivel_tempo INTEGER;

UPDATE resposta r SET pergunta = i.question FROM item i WHERE i.id = r.item_id;
UPDATE resposta r SET nivel_nome = n.nome, nivel_tempo = n.tempo FROM nivel n WHERE n.id = r.nivel_id;

ALTER TABLE resposta ALTER COLUMN pergunta SET NOT NULL;
ALTER TABLE resposta ALTER COLUMN item_id DROP NOT NULL;
ALTER TABLE resposta
    DROP CONSTRAINT resposta_item_id_fkey,
    ADD CONSTRAINT resposta_item_id_fkey FOREIGN KEY (item_id) REFERENCES item (id) ON DELETE SET NULL;

COMMIT;
