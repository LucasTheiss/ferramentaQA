-- para bancos criados antes do e-mail ser gravado em minusculas
-- se dois usuarios tiverem o mesmo e-mail com caixa diferente, o indice falha e nada muda:
-- resolva esses usuarios a mao e rode de novo
BEGIN;

UPDATE usuario SET email = lower(trim(email)) WHERE email <> lower(trim(email));
CREATE UNIQUE INDEX IF NOT EXISTS usuario_email_minusculo ON usuario (lower(email));

COMMIT;
