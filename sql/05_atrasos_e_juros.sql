-- Quais fornecedores a empresa paga atrasado, e quanto isso custa em multa e juros?
WITH pagos AS (
    SELECT f.nome AS fornecedor,
           p.valor_pago_centavos,
           t.valor_centavos,
           julianday(p.data_pagamento) - julianday(t.vencimento) AS dias_atraso,
           julianday(p.data_pagamento) - julianday(t.emissao)    AS dias_ate_pagar,
           ROW_NUMBER() OVER (PARTITION BY p.titulo_id ORDER BY p.data_pagamento, p.id) AS n
    FROM pagamentos p
    JOIN titulos t      ON t.id = p.titulo_id
    JOIN fornecedores f ON f.id = t.fornecedor_id
)
SELECT fornecedor,
       COUNT(*) AS pagamentos,
       SUM(dias_atraso > 0) AS pagos_com_atraso,
       ROUND(100.0 * SUM(dias_atraso > 0) / COUNT(*), 1) AS pct_com_atraso,
       ROUND(AVG(CASE WHEN dias_atraso > 0 THEN dias_atraso END), 1) AS atraso_medio_dias,
       ROUND(SUM(CASE WHEN dias_atraso > 0 THEN valor_pago_centavos - valor_centavos ELSE 0 END) / 100.0, 2) AS multa_e_juros_reais
FROM pagos
WHERE n = 1                      -- só o primeiro pagamento de cada título; os duplicados estão na consulta 08
GROUP BY fornecedor
HAVING SUM(dias_atraso > 0) > 0
ORDER BY multa_e_juros_reais DESC;
