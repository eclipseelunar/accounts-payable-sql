-- Algum título foi pago mais de uma vez? (a conciliação não pega: o banco e o sistema registraram os dois)
SELECT t.id AS titulo,
       f.nome AS fornecedor,
       ROUND(t.valor_centavos / 100.0, 2) AS valor_titulo_reais,
       COUNT(p.id) AS vezes_pago,
       MIN(p.data_pagamento) AS primeiro_pagamento,
       MAX(p.data_pagamento) AS ultimo_pagamento,
       ROUND((SUM(p.valor_pago_centavos) - MIN(p.valor_pago_centavos)) / 100.0, 2) AS pago_a_mais_reais
FROM titulos t
JOIN pagamentos p   ON p.titulo_id = t.id
JOIN fornecedores f ON f.id = t.fornecedor_id
GROUP BY t.id, f.nome, t.valor_centavos
HAVING COUNT(p.id) > 1
ORDER BY pago_a_mais_reais DESC;
