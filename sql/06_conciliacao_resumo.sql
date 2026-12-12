-- Conciliação: o que o sistema diz que pagou bate com o que saiu do banco?
SELECT 'Conciliado (sistema = banco)' AS situacao,
       COUNT(*) AS linhas,
       ROUND(SUM(p.valor_pago_centavos) / 100.0, 2) AS valor_reais
FROM vw_conciliacao c
JOIN pagamentos p ON p.id = c.pagamento_id
UNION ALL
SELECT 'Pago no sistema, ainda fora do extrato',
       COUNT(*),
       ROUND(COALESCE(SUM(valor_pago_centavos), 0) / 100.0, 2)
FROM pagamentos
WHERE id NOT IN (SELECT pagamento_id FROM vw_conciliacao)
UNION ALL
SELECT 'Saída no extrato sem pagamento no sistema',
       COUNT(*),
       ROUND(COALESCE(-SUM(valor_centavos), 0) / 100.0, 2)
FROM extrato
WHERE valor_centavos < 0
  AND id NOT IN (SELECT extrato_id FROM vw_conciliacao);
