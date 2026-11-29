-- Desempeño de los ejecutivos de soporte según las ventas de su cartera
SELECT e.FirstName || ' ' || e.LastName                  AS ejecutivo,
       COUNT(DISTINCT c.CustomerId)                      AS clientes,
       COUNT(i.InvoiceId)                                AS facturas,
       ROUND(SUM(i.Total), 2)                            AS ventas,
       ROUND(SUM(i.Total) / COUNT(DISTINCT c.CustomerId), 2) AS ventas_por_cliente,
       RANK() OVER (ORDER BY SUM(i.Total) DESC)          AS ranking
FROM Employee e
JOIN Customer c ON c.SupportRepId = e.EmployeeId
JOIN Invoice  i ON i.CustomerId   = c.CustomerId
GROUP BY e.EmployeeId
ORDER BY ranking;
