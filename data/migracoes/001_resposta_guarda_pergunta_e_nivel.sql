-- para bancos criados antes da copia da pergunta e do nivel em resposta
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
