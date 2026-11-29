# SQL para negocio: ventas y segmentación de clientes de una tienda de música

**Tipo de trabajo:** análisis con SQL / inteligencia de negocios
**Herramientas:** SQL (SQLite: CTE, funciones de ventana `LAG`, `NTILE`, `RANK`, `SUM() OVER`), Python para ejecutar las consultas y graficar
**Pregunta de negocio:** una tienda de música digital quiere saber cómo evolucionan sus ventas, dónde están sus clientes, qué vende y a qué clientes debe priorizar.

## Resultado en una línea

Las ventas están **estancadas en ~USD 450–480 por año**. **3 géneros concentran el 63%** del ingreso. Y **la mitad de las ventas viene de 30 clientes que llevan unos 10 meses sin comprar**, lo que hace que una campaña de reactivación sea la oportunidad más rápida.

## Datos

Base de datos **Chinook**: un modelo relacional de 11 tablas (clientes, facturas, líneas de factura, canciones, géneros, empleados) muy usado para practicar SQL. Tiene 59 clientes y 412 facturas entre 2021 y 2025. Licencia MIT, de Luis Rocha.

## Las consultas

| Archivo | Pregunta | Técnicas SQL |
|---|---|---|
| [`01_ventas_anuales.sql`](consultas/01_ventas_anuales.sql) | ¿Crecemos? | CTE, `LAG()` para el crecimiento año contra año |
| [`02_ventas_por_pais.sql`](consultas/02_ventas_por_pais.sql) | ¿Dónde están las ventas? | `SUM() OVER ()` para participación y acumulado |
| [`03_generos_pareto.sql`](consultas/03_generos_pareto.sql) | ¿Qué vendemos? | `JOIN` de 3 tablas, Pareto con ventana acumulada |
| [`04_desempeno_ejecutivos.sql`](consultas/04_desempeno_ejecutivos.sql) | ¿Cómo rinde cada ejecutivo? | `RANK()` sobre agregados |
| [`05_segmentacion_rfm.sql`](consultas/05_segmentacion_rfm.sql) | ¿A quién priorizar? | Recencia, frecuencia y monto con `NTILE(4)` y reglas de negocio con `CASE` |

Todos los resultados están en [`resultados/informe.md`](resultados/informe.md) y en archivos CSV.

## Hallazgos

**1. Ventas planas.** Entre 2021 y 2025 la venta anual se mueve entre USD 449 y USD 482, y el crecimiento oscila entre −5,6% y +7,1%. El ticket promedio está estable en ~USD 5,6. El negocio no crece por precio ni por frecuencia.

**2. Concentración por país.** Estados Unidos y Canadá suman el 35,5% de las ventas. El gasto por cliente es muy parecido entre países (USD 37–46), así que crecer depende de **sumar clientes**, no de vender más a cada uno.

![Pareto de géneros](figuras/generos_pareto.png)

**3. El catálogo se concentra.** Rock (36%), Latin (16%) y Metal (11%) suman el 63% del ingreso, y 4 géneros superan el 73%.

**4. Segmentación RFM.**

![Segmentos RFM](figuras/segmentos_rfm.png)

| Segmento | Clientes | % de ventas | Días desde la última compra (mediana) | Acción |
|---|---|---|---|---|
| Campeones | 15 | 26,7% | 50 | Programa de fidelización y acceso anticipado |
| En riesgo (valiosos que se enfrían) | 14 | 24,9% | 318 | **Reactivación prioritaria** con oferta personalizada |
| Prometedores | 14 | 22,6% | 74 | Venta cruzada de géneros relacionados |
| Dormidos | 16 | 25,8% | 333 | Campaña de bajo costo (correo) |

**5. Ejecutivos parejos.** Los tres ejecutivos generan entre USD 39 y 40 por cliente. Las diferencias en sus ventas totales vienen del tamaño de su cartera, no del rendimiento.

## Recomendaciones

1. **Lanzar ya una campaña de reactivación** para los 14 clientes "en riesgo", que valen el 25% de las ventas.
2. **Invertir en captar clientes nuevos en Norteamérica y Europa**, porque cada cliente vale lo mismo en todos los mercados.
3. **Usar los 3 géneros líderes como gancho de entrada** y recomendar desde ahí el resto del catálogo.

## Nota de honestidad

Chinook es una base de demostración con un comportamiento de compra muy parejo entre clientes. En datos reales los segmentos RFM suelen estar mucho más desbalanceados (pocos clientes concentran la mayoría de las ventas), y las mismas consultas funcionan sin cambios.

## Cómo reproducirlo

```bash
python 05-sql-tienda-musica/ejecutar.py
```

La base se abre en modo de **solo lectura**. Las consultas también se pueden ejecutar directamente en DB Browser for SQLite, DBeaver o la línea de comandos `sqlite3`.
