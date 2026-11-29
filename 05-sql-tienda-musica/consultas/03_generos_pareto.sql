-- Qué géneros generan los ingresos (análisis de Pareto)
WITH genero AS (
    SELECT g.Name                                   AS genero,
           SUM(il.Quantity)                         AS unidades,
           ROUND(SUM(il.UnitPrice * il.Quantity), 2) AS ventas
    FROM InvoiceLine il
    JOIN Track t ON t.TrackId = il.TrackId
    JOIN Genre g ON g.GenreId = t.GenreId
    GROUP BY g.Name
)
SELECT genero,
       unidades,
       ventas,
       ROUND(100.0 * ventas / SUM(ventas) OVER (), 1)                   AS participacion_pct,
       ROUND(100.0 * SUM(ventas) OVER (ORDER BY ventas DESC, genero
             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
             / SUM(ventas) OVER (), 1)                                  AS acumulado_pct
FROM genero
ORDER BY ventas DESC;
