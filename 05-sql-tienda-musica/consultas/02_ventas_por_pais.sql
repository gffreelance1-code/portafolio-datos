-- Concentración geográfica: ventas, clientes y participación acumulada por país
WITH pais AS (
    SELECT BillingCountry                 AS pais,
           COUNT(DISTINCT CustomerId)     AS clientes,
           ROUND(SUM(Total), 2)           AS ventas
    FROM Invoice
    GROUP BY BillingCountry
)
SELECT pais,
       clientes,
       ventas,
       ROUND(ventas / clientes, 2)                                              AS ventas_por_cliente,
       ROUND(100.0 * ventas / SUM(ventas) OVER (), 1)                           AS participacion_pct,
       ROUND(100.0 * SUM(ventas) OVER (ORDER BY ventas DESC
             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
             / SUM(ventas) OVER (), 1)                                          AS acumulado_pct
FROM pais
ORDER BY ventas DESC
LIMIT 10;
