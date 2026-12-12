-- Qual área gasta mais, e quanto isso representa do total?
SELECT c.nome AS centro_de_custo,
       COUNT(*) AS titulos,
       ROUND(SUM(t.valor_centavos) / 100.0, 2) AS valor_reais,
       ROUND(100.0 * SUM(t.valor_centavos) / SUM(SUM(t.valor_centavos)) OVER (), 1) AS pct_do_total,
       ROUND(SUM(t.valor_centavos) / 100.0 / COUNT(DISTINCT t.competencia), 2) AS media_mensal_reais
FROM titulos t
JOIN centros_custo c ON c.id = t.centro_custo_id
GROUP BY c.nome
ORDER BY SUM(t.valor_centavos) DESC;
