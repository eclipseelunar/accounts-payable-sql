-- Curva ABC: poucos fornecedores concentram a maior parte do gasto?
WITH total AS (
    SELECT f.nome AS fornecedor, SUM(t.valor_centavos) AS v
    FROM titulos t
    JOIN fornecedores f ON f.id = t.fornecedor_id
    GROUP BY f.nome
),
acumulado AS (
    SELECT fornecedor, v,
           100.0 * v / SUM(v) OVER () AS pct,
           100.0 * SUM(v) OVER (ORDER BY v DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / SUM(v) OVER () AS pct_acum
    FROM total
)
SELECT fornecedor,
       ROUND(v / 100.0, 2) AS valor_reais,
       ROUND(pct, 1) AS pct,
       ROUND(pct_acum, 1) AS pct_acumulado,
       CASE WHEN pct_acum - pct < 80 THEN 'A'
            WHEN pct_acum - pct < 95 THEN 'B'
            ELSE 'C' END AS classe
FROM acumulado
ORDER BY v DESC;
