# Centro de inteligencia comercial en Power BI: e-commerce de regalos

**Tipo de trabajo:** dashboard ejecutivo y analítico para gerencia comercial
**Herramientas:** Power BI (Power Query, modelo estrella, DAX avanzado, tema propio), Python para el análisis de canasta, formato `.pbip` versionado en Git
**Pregunta de negocio:** una tienda online quiere saber cuánto vende y cómo evoluciona, qué clientes valen más y cuáles se están perdiendo, qué productos sostienen el negocio y se venden juntos, y cuánto le cuestan las devoluciones.

## Qué tiene el informe (4 páginas con navegación por botones)

| Página | Contenido | Técnica destacada |
|---|---|---|
| **Resumen ejecutivo** | KPI del último mes completo vs. el anterior, con tendencia. Resumen del período en texto generado por DAX. Cascada de ventas brutas a netas. Ventas mensuales con promedio móvil. | **Árbol de descomposición** (visual de IA) por país, segmento, clase ABC, día y hora |
| **Clientes: RFM y cohortes** | Segmentación RFM (Campeones, Leales, En riesgo, Hibernando…). Gráfico de cintas con el ranking de segmentos mes a mes. Tabla de segmentos. | **Matriz de retención por cohorte** con mapa de calor y **minigráficos SVG generados con DAX** dentro de la tabla |
| **Productos: ABC y canasta** | Pareto ABC: % de productos vs. % de ventas. Top productos coloreados por clase. | **Análisis de canasta de mercado** (soporte, confianza y *lift*), calculado en Python y cargado en Power BI |
| **Devoluciones y simulador** | % de devoluciones con y sin pedidos atípicos, productos más devueltos y patrón por hora y día. | **Simulador "¿y si…?"**: elige cuánto reducir las devoluciones y ve el impacto en ventas |

## Hallazgos principales

1. **Ventas netas de £9,75 millones** en 13 meses, con 19.960 pedidos y un ticket promedio de £533. Es un perfil **mayorista**: el ticket es alto, la actividad se concentra de lunes a viernes entre 10:00 y 15:00, y no hay ventas los sábados.
2. **Reino Unido concentra el 84% de las ventas.** La expansión internacional es la principal oportunidad de crecimiento.
3. **Estacionalidad fuerte:** noviembre de 2011 vendió casi el triple que febrero. La preparación de inventario y campañas debe empezar en agosto.
4. **Pareto en productos:** el **22% de los productos (clase A) genera el 80% de las ventas**, y el 53% (clase C) aporta solo el 5%. Hay margen para depurar el catálogo.
5. **Pareto en clientes:** el 20% de los clientes genera el 75% de las ventas identificadas, y el **66% de los clientes compra 2 o más veces**. La retención al mes siguiente de la primera compra promedia 21% por cohorte. La cohorte de diciembre de 2010, que incluye clientes antiguos, retiene mucho más (37% al mes 1 y 50% al mes 11).
6. **Canasta:** hay productos que se compran juntos decenas de veces más de lo esperado por azar. Por ejemplo, los marcadores de hierbas *Rosemary* y *Thyme* (lift 77: el 93% de quienes compran uno compra el otro). **Son candidatos directos a packs y recomendaciones.**
7. **Devoluciones de 8,4%, pero 6,2% sin atípicos.** Dos pedidos de más de 74 mil unidades se cancelaron el mismo día y distorsionan la cifra. Recomendación: poner un control de aprobación para pedidos fuera de rango.

## Datos y limpieza (Power Query)

- **Fuente:** [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), del UCI Machine Learning Repository (Chen, Sain y Guo, 2012; CC BY 4.0). Son 541.909 líneas de facturas entre el 1 de diciembre de 2010 y el 9 de diciembre de 2011. El original está en `datos/online_retail.xlsx`, sin modificar.
- Se eliminan 5.268 líneas duplicadas exactas.
- Se excluyen las líneas con precio 0 o negativo y las cantidades que no calzan con su tipo de documento.
- Las facturas "C" son devoluciones.
- Los códigos de envío, comisiones y ajustes se clasifican como cargos, no como productos.
- El modelo final tiene 534.129 filas.
- El 25% de las líneas no tiene ID de cliente. Cuentan en las ventas, pero no en las métricas de clientes.

## Modelo y técnicas

- **Modelo estrella:** `Ventas` con `Calendario` (tabla de fechas propia), `Productos` (con clase ABC) y `Clientes` (con RFM y cohorte). Además hay dos tablas auxiliares: `Canasta` (salida del script de Python) y `Simulador devoluciones` (parámetro "¿y si…?").
- **RFM en Power Query:** puntajes de 1 a 5 por quintiles de recencia, frecuencia y monto al 10 de diciembre de 2011, y 6 segmentos con reglas explícitas.
- **ABC en Power Query:** participación acumulada de ventas netas por producto, con cortes en 80% y 95%.
- **36 medidas DAX en carpetas,** entre ellas:
  - *Clientes nuevos*, con `TREATAS` sobre la fecha de primera compra.
  - *Retención por cohorte*.
  - *% de clientes con recompra*.
  - Comparación con el mes anterior.
  - Un **minigráfico SVG** construido con `CONCATENATEX`.
  - El texto de resumen dinámico.
- **Tema propio reutilizable** (`TemaGFAnalytics.json`): paleta validada para daltonismo, tarjetas con borde redondeado y encabezado con navegación.

## Limitaciones

- Diciembre de 2011 es parcial (9 días): está marcado con `*` y excluido de los KPI de "último mes".
- RFM y ABC se calculan sobre todo el período. No cambian al filtrar por país.
- En la cohorte de diciembre de 2010 hay clientes antiguos que aparecen como "nuevos", porque es el primer mes de datos.
- Los importes están en libras esterlinas nominales.

## Cómo abrirlo

1. Abre `VentasEcommerce.pbip` en [Power BI Desktop](https://powerbi.microsoft.com/desktop/).
2. Ve a **Inicio → Transformar datos → Editar parámetros** y cambia `CarpetaDatos` por la ruta de la carpeta `datos` en tu equipo, terminada en `\`. Luego pulsa **Actualizar**.
3. Para regenerar el análisis de canasta: `python 09-dashboard-ventas-ecommerce-powerbi/analisis_canasta.py`. Solo usa la biblioteca estándar.

> El formato `.pbip` guarda el modelo (TMDL) y el informe (PBIR) como texto revisable en Git. `verificar_powerbi.py` comprueba en cada cambio que cada gráfico, relación y fórmula apunte a objetos existentes.
