-- Pares "pagamento do sistema x linha do extrato", usados na conciliação (consultas 06 e 07).
-- Regra: mesmo valor e no máximo 3 dias de diferença (o boleto compensa no dia seguinte).
-- Cada pagamento casa com uma linha só, e cada linha com um pagamento só: fica o par de datas mais próximas.
-- No empate, vence a linha do banco que vem no mesmo dia ou depois do pagamento (o banco nunca debita antes).

CREATE VIEW vw_conciliacao AS
WITH candidatos AS (
    SELECT p.id AS pagamento_id,
           e.id AS extrato_id,
           ABS(julianday(e.data) - julianday(p.data_pagamento)) AS dias,
           e.data < p.data_pagamento AS banco_antes
    FROM pagamentos p
    JOIN extrato e
      ON e.valor_centavos = -p.valor_pago_centavos
     AND ABS(julianday(e.data) - julianday(p.data_pagamento)) <= 3
),
ranque AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY pagamento_id ORDER BY banco_antes, dias, extrato_id) AS ordem_pagamento,
           ROW_NUMBER() OVER (PARTITION BY extrato_id ORDER BY banco_antes, dias, pagamento_id) AS ordem_extrato
    FROM candidatos
)
SELECT pagamento_id, extrato_id, dias AS dias_de_diferenca
FROM ranque
WHERE ordem_pagamento = 1 AND ordem_extrato = 1;
