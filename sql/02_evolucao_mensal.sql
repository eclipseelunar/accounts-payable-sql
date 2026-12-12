-- Quanto a empresa gastou em cada mês (competência) e quanto variou contra o mês anterior?
WITH mensal AS (
    SELECT competencia, SUM(valor_centavos) AS v
    FROM titulos
    GROUP BY competencia
)
SELECT competencia,
       ROUND(v / 100.0, 2) AS valor_reais,
       ROUND(100.0 * (v - LAG(v) OVER (ORDER BY competencia)) / LAG(v) OVER (ORDER BY competencia), 1) AS variacao_pct,
       ROUND(AVG(v) OVER (ORDER BY competencia ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) / 100.0, 2) AS media_3_meses_reais
FROM mensal
ORDER BY competencia;
