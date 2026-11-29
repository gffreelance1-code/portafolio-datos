-- Ventas, clientes activos y ticket promedio por año, con crecimiento vs año anterior
WITH anual AS (
    SELECT strftime('%Y', InvoiceDate)      AS anio,
           COUNT(*)                         AS facturas,
           COUNT(DISTINCT CustomerId)       AS clientes_activos,
           ROUND(SUM(Total), 2)             AS ventas
    FROM Invoice
    GROUP BY anio
)
SELECT anio,
       facturas,
       clientes_activos,
       ventas,
       ROUND(ventas / facturas, 2)                                         AS ticket_promedio,
       ROUND(100.0 * (ventas - LAG(ventas) OVER (ORDER BY anio))
             / LAG(ventas) OVER (ORDER BY anio), 1)                        AS crecimiento_pct
FROM anual
ORDER BY anio;
