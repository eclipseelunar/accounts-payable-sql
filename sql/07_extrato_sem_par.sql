-- O que saiu do banco e não está no sistema? Cada tipo pede uma ação diferente.
SELECT CASE WHEN historico LIKE 'TARIFA%'                THEN 'Tarifa bancária'
            WHEN historico LIKE '%SEM IDENTIFICACAO%'    THEN 'Débito sem identificação'
            ELSE 'Pagamento sem título no sistema' END AS tipo,
       CASE WHEN historico LIKE 'TARIFA%'                THEN 'Lançar como despesa bancária'
            WHEN historico LIKE '%SEM IDENTIFICACAO%'    THEN 'Investigar com o banco e as áreas'
            ELSE 'Achar o título ou registrar o pagamento' END AS acao,
       COUNT(*) AS linhas,
       ROUND(-SUM(valor_centavos) / 100.0, 2) AS valor_reais
FROM extrato
WHERE valor_centavos < 0
  AND id NOT IN (SELECT extrato_id FROM vw_conciliacao)
GROUP BY tipo, acao
ORDER BY valor_reais DESC;
