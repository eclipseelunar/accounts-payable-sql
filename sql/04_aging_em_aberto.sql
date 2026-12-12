-- Aging: há quanto tempo estão vencidos os títulos que ninguém pagou?
WITH corte AS (SELECT '2026-11-30' AS hoje),
aberto AS (
    SELECT t.valor_centavos,
           CAST(julianday((SELECT hoje FROM corte)) - julianday(t.vencimento) AS INTEGER) AS dias_vencido
    FROM titulos t
    WHERE NOT EXISTS (SELECT 1 FROM pagamentos p WHERE p.titulo_id = t.id)
),
faixas AS (
    SELECT valor_centavos,
           CASE WHEN dias_vencido <= 0  THEN 1
                WHEN dias_vencido <= 30 THEN 2
                WHEN dias_vencido <= 60 THEN 3
                WHEN dias_vencido <= 90 THEN 4
                ELSE 5 END AS ordem
    FROM aberto
)
SELECT CASE ordem WHEN 1 THEN 'A vencer'
                  WHEN 2 THEN 'Vencido de 1 a 30 dias'
                  WHEN 3 THEN 'Vencido de 31 a 60 dias'
                  WHEN 4 THEN 'Vencido de 61 a 90 dias'
                  ELSE 'Vencido há mais de 90 dias' END AS faixa,
       COUNT(*) AS titulos,
       ROUND(SUM(valor_centavos) / 100.0, 2) AS valor_reais,
       ROUND(100.0 * SUM(valor_centavos) / SUM(SUM(valor_centavos)) OVER (), 1) AS pct
FROM faixas
GROUP BY ordem
ORDER BY ordem;
