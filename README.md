# Portafolio de análisis de datos

**Guillermo Figueroa** · Analista de datos y estadística freelance · Chile
[GitHub](https://github.com/gffreelance1-code)

Ayudo a empresas a convertir sus datos en decisiones: análisis estadístico, dashboards y modelos predictivos, explicados en lenguaje de negocio. Trabajo en **Python, R, SQL, Power BI y Excel**, en español e inglés.

## Proyectos

| | Proyecto | Qué resuelve | Herramientas |
|---|---|---|---|
| 1 | [¿Cuánto vale cada atributo de un diamante?](01-precios-diamantes-estadistica/) | Modelo de precios con inferencia: cuánto agrega cada característica, con intervalos de confianza. Error medio de 10,6% en datos nuevos. | Python · regresión · SciPy |
| 2 | [Dashboard de taxis de Nueva York](02-dashboard-taxis-nyc/) | Tablero interactivo con indicadores, filtros y detalle al pasar el cursor, en un solo archivo HTML sin dependencias. | Python · HTML/JS · visualización |
| 3 | [¿Qué clientes se van a ir?](03-fuga-clientes-telco/) | Modelo de fuga de clientes y simulación de campaña: llamar al 40% de mayor riesgo deja ~USD 167 mil; llamar a todos, pérdidas. | Python · scikit-learn · clasificación |
| 4 | [Pronóstico de ventas de autos en Noruega](04-pronostico-autos-noruega/) | Pronóstico a 12 meses comparando 4 métodos con backtesting (error 5,9%) y seguimiento de la transición a eléctricos. | Python · series de tiempo · Holt-Winters |
| 5 | [SQL para negocio: tienda de música](05-sql-tienda-musica/) | 5 consultas analíticas y segmentación RFM: la mitad de las ventas viene de clientes que llevan ~10 meses sin comprar. | SQL · CTE · funciones de ventana |
| 6 | [¿Por qué los clientes no recomiendan?](06-texto-resenas-clientes/) | Análisis de 22 mil reseñas: detecta reseñas negativas (AUC 0,96) y cuantifica los temas de queja por departamento. | Python · NLP · TF-IDF |
| 7 | [Corregir el sesgo de una encuesta](07-calibracion-encuestas/) | Calibración por raking validada con 500 encuestas simuladas: el error baja 82% y se informa el n efectivo. | Python · muestreo · bootstrap · Monte Carlo |
| 8 | [¿Conviene hacer descuentos?](08-elasticidad-descuentos-retail/) | Elasticidad precio con efectos fijos en 172 tiendas: ningún descuento se paga; el análisis ingenuo decía lo contrario. | Python · econometría · pricing |
| 9 | [Centro de inteligencia comercial](09-dashboard-ventas-ecommerce-powerbi/) | 534 mil ventas en 4 páginas: KPI vs. mes anterior, segmentación RFM, retención por cohortes, Pareto ABC, canasta de mercado y simulador de devoluciones. | Power BI · DAX avanzado · Power Query · Python |
| 10 | [Panel macroeconómico de Latinoamérica](10-panel-macro-latam-powerbi/) | 17 países y 9 indicadores del Banco Mundial (2000–2024), con burbujas animadas, agregados bien ponderados y comparador con minigráficos. | Power BI · DAX · API Banco Mundial |
| 11 | [Agente analista de ventas con IA](11-agente-ventas-ia/) | Agente que responde preguntas de negocio en español con un modelo de IA local (Ollama) que llama a herramientas de pandas: las cifras salen de herramientas, explica cómo calculó y se evalúa contra respuestas conocidas (8 de 10 aciertos, con sus errores documentados). | Python · Ollama · Agentes de IA · pandas |

<p align="center">
  <img src="02-dashboard-taxis-nyc/captura.png" width="85%" alt="Dashboard de taxis de Nueva York">
</p>

<table>
<tr>
<td width="50%"><img src="03-fuga-clientes-telco/figuras/utilidad_campana.png" alt="Utilidad de la campaña de retención"></td>
<td width="50%"><img src="04-pronostico-autos-noruega/figuras/pronostico.png" alt="Pronóstico de ventas de autos"></td>
</tr>
<tr>
<td><img src="06-texto-resenas-clientes/figuras/temas_de_queja.png" alt="Temas de queja en reseñas"></td>
<td><img src="08-elasticidad-descuentos-retail/figuras/descuentos.png" alt="¿Se pagan los descuentos?"></td>
</tr>
</table>

### Qué tienen en común

- **Cada proyecto parte de una pregunta de negocio** y termina en recomendaciones concretas, con supuestos y limitaciones explícitos.
- **Validación honesta:** datos de prueba que el modelo no vio, backtesting, bootstrap o simulación, según el caso.
- **100% reproducibles:** un script regenera todos los números y gráficos. Se verifican automáticamente en cada cambio (GitHub Actions). Los proyectos de Power BI se guardan como texto (`.pbip`) y se revisa su estructura en cada cambio.

## Cómo trabajo

1. **Entender la pregunta de negocio** antes de tocar los datos.
2. **Revisar la calidad de los datos** (nulos, duplicados, valores imposibles) y documentar cada decisión de limpieza.
3. **Usar el método más simple que responda bien la pregunta**, comparado con alternativas y validado con datos que el modelo no vio.
4. **Traducir los resultados a acciones**: recomendaciones concretas, supuestos explícitos y limitaciones claras.
5. **Dejar todo reproducible**: un script que regenera todos los resultados desde los datos originales.

## Servicios

- Limpieza, consolidación y reportería de datos (Excel, SQL, Python)
- Dashboards en Power BI, Tableau o web
- Análisis estadístico: encuestas, pruebas A/B, regresión, inferencia (R o Python)
- Modelos predictivos: fuga de clientes, pronóstico de ventas, segmentación

## Reproducir los proyectos

```bash
git clone https://github.com/gffreelance1-code/portafolio-datos.git
cd portafolio-datos
python -m venv .venv && .venv\Scripts\activate      # en Windows
pip install -r requirements.txt
python ejecutar_todo.py                              # o cada script por separado
```

Los proyectos 9 y 10 se abren con Power BI Desktop. Las instrucciones están en el README de cada uno.

## Fuentes de datos

Todos los datos son públicos y se incluyen solo con fines demostrativos.

- **Diamantes:** dataset `diamonds` de [ggplot2](https://ggplot2.tidyverse.org/reference/diamonds.html), vía [seaborn-data](https://github.com/mwaskom/seaborn-data).
- **Taxis:** muestra de viajes de la [NYC Taxi & Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), vía [seaborn-data](https://github.com/mwaskom/seaborn-data).
- **Telecomunicaciones:** [Telco Customer Churn de IBM](https://github.com/IBM/telco-customer-churn-on-icp4d) (licencia Apache 2.0).
- **Autos en Noruega:** ventas mensuales de la Opplysningsrådet for Veitrafikken (OFV), vía [selva86/datasets](https://github.com/selva86/datasets).
- **Tienda de música:** base de datos [Chinook](https://github.com/lerocha/chinook-database) (licencia MIT, Luis Rocha).
- **Reseñas:** *Women's E-Commerce Clothing Reviews* (anonimizado), vía [selva86/datasets](https://github.com/selva86/datasets).
- **Encuestas:** dataset *Adult* del [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/2/adult) (CC BY 4.0).
- **Retail:** dataset de ejemplo de elasticidad precio, vía [selva86/datasets](https://github.com/selva86/datasets).
- **E-commerce:** [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) del UCI Machine Learning Repository (CC BY 4.0).
- **Macroeconomía:** [World Development Indicators](https://datatopics.worldbank.org/world-development-indicators/) del Banco Mundial (CC BY 4.0).

---

## English summary

Freelance data analyst and statistician based in Chile, working in Spanish and English. This portfolio contains 10 end-to-end, fully reproducible projects, each answering a business question:

1. **Hedonic pricing model** (diamonds): log-log regression with robust standard errors; 10.6% MAPE on held-out data.
2. **Interactive dashboard** (NYC taxis): single-file HTML/JS dashboard with filters, tooltips and dark mode.
3. **Customer churn** (telecom): logistic regression vs. gradient boosting with cross-validation, plus a profit curve for the retention campaign.
4. **Demand forecasting** (Norway car sales): Holt-Winters, seasonal regression and a forecast combination evaluated with rolling-origin backtesting.
5. **SQL analytics** (Chinook): CTEs and window functions, Pareto and RFM customer segmentation.
6. **Text analytics** (22k product reviews): TF-IDF + logistic regression (AUC 0.96) and complaint-theme lift by department.
7. **Survey weighting** (UCI Adult): raking calibration, bootstrap CIs, Kish design effect, validated with 500 Monte Carlo surveys.
8. **Price elasticity** (retail, 172 stores): two-way fixed effects with clustered SEs and bootstrap; shows that discounts destroy margin, and that a naive model would have concluded the opposite.
9. **Power BI commercial intelligence report** (UCI Online Retail, 534k rows): star schema, RFM segmentation, cohort retention heatmap, ABC/Pareto, market-basket analysis (Python → Power BI), what-if simulator, decomposition tree and DAX-generated SVG sparklines.
10. **Power BI macroeconomic panel** (World Bank, 17 Latin American countries, 2000–2024): animated Gapminder-style bubble chart, GDP- and population-weighted aggregates, median inflation and a country comparator.

Every Python script runs in CI on each push, and the Power BI projects (saved as text-based `.pbip`) are structurally validated. Contact: [GitHub](https://github.com/gffreelance1-code).
