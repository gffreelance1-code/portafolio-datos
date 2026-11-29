-- Segmentación RFM (Recencia, Frecuencia, Monto) con cuartiles y reglas de negocio
WITH ref AS (
    SELECT DATE(MAX(InvoiceDate), '+1 day') AS fecha_corte FROM Invoice
),
base AS (
    SELECT i.CustomerId,
           c.FirstName || ' ' || c.LastName                                    AS cliente,
           c.Country                                                           AS pais,
           CAST(JULIANDAY((SELECT fecha_corte FROM ref)) - JULIANDAY(MAX(i.InvoiceDate)) AS INT) AS recencia_dias,
           COUNT(*)                                                            AS frecuencia,
           ROUND(SUM(i.Total), 2)                                              AS monto
    FROM Invoice i
    JOIN Customer c ON c.CustomerId = i.CustomerId
    GROUP BY i.CustomerId
),
puntajes AS (
    SELECT *,
           NTILE(4) OVER (ORDER BY recencia_dias DESC)          AS r,   -- 4 = compró hace poco
           NTILE(4) OVER (ORDER BY frecuencia, monto)           AS f,
           NTILE(4) OVER (ORDER BY monto)                       AS m
    FROM base
)
SELECT CustomerId, cliente, pais, recencia_dias, frecuencia, monto, r, f, m,
       CASE
           WHEN r >= 3 AND m >= 3 THEN 'Campeones'
           WHEN r <= 2 AND m >= 3 THEN 'En riesgo (valiosos que se enfrían)'
           WHEN r >= 3 AND m <= 2 THEN 'Prometedores'
           ELSE 'Dormidos'
       END AS segmento
FROM puntajes
ORDER BY m DESC, r DESC;
