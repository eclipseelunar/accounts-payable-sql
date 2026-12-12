-- Na data de corte, quanto está pago, vencido e a vencer?
WITH corte AS (SELECT '2026-11-30' AS hoje),
situacao AS (
    SELECT t.valor_centavos,
           CASE WHEN EXISTS (SELECT 1 FROM pagamentos p WHERE p.titulo_id = t.id) THEN 'Pago'
                WHEN t.vencimento < (SELECT hoje FROM corte) THEN 'Vencido'
                ELSE 'A vencer' END AS status
    FROM titulos t
)
SELECT status,
       COUNT(*) AS titulos,
       ROUND(SUM(valor_centavos) / 100.0, 2) AS valor_reais,
       ROUND(100.0 * SUM(valor_centavos) / SUM(SUM(valor_centavos)) OVER (), 1) AS pct_do_valor
FROM situacao
GROUP BY status
ORDER BY CASE status WHEN 'Pago' THEN 1 WHEN 'Vencido' THEN 2 ELSE 3 END;
