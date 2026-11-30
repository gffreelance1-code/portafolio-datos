# Panel macroeconómico de Latinoamérica en Power BI

**Tipo de trabajo:** tablero de indicadores para análisis económico, finanzas o expansión regional
**Herramientas:** Power BI (Power Query, DAX), API del Banco Mundial y formato de proyecto `.pbip` versionado en Git
**Pregunta de negocio:** una empresa que evalúa expandirse o invertir en la región necesita comparar rápido el tamaño, el crecimiento, la estabilidad de precios y el mercado laboral de los países de Latinoamérica, y ver cómo han evolucionado desde el año 2000.

## Qué muestra

El informe tiene **4 páginas con navegación por botones** y usa un tema propio:

1. **Panorama:** indicadores clave del año elegido (PIB total, crecimiento, inflación, desempleo y PIB per cápita) y rankings por país, coloreados por subregión.
2. **Evolución 2000–2024:** crecimiento del PIB y desempleo de los países seleccionados, comparados con el promedio de América Latina y el Caribe.
3. **Animación 2000–2024:** un **gráfico de burbujas animado** al estilo Gapminder. Se pulsa ▶ y cada país se mueve año a año según su ingreso por persona y su crecimiento acumulado desde 2000. El tamaño de la burbuja es la población y el color, la subregión.
4. **Comparador de países:** una tabla con 7 indicadores del año elegido, mapa de calor por ingreso y un **minigráfico SVG generado con DAX** con el crecimiento del PIB de 2000 a 2024 de cada país.

## Hallazgos principales (2024)

1. **Los 17 países suman un PIB de US$ 6,5 billones (millones de millones) y 600 millones de habitantes.** En 2024 crecieron 2,1% ponderado por tamaño, en línea con el 2,3% de la región según el Banco Mundial.
2. **Panamá, Uruguay y Chile lideran el ingreso por persona**, con US$ 36.400, US$ 32.100 y US$ 30.300 (PPA, dólares de 2021). Honduras y Nicaragua están por debajo de US$ 8.000.
3. **La inflación mediana bajó a 4,3%**, desde 5,5% en 2023. Argentina es el caso extremo (220%). En el otro extremo, Costa Rica tuvo una leve deflación (−0,4%).
4. **El desempleo más alto está en Colombia (9,6%), Chile (8,7%) y Panamá (8,5%).** Guatemala y México tienen cifras bajo 3%, aunque con alta informalidad.
5. **Crecimiento acumulado desde 2000:** Panamá multiplicó su economía casi por 4 (+290%), seguido de República Dominicana (+210%) y Perú (+171%). México (+50%) y Argentina (+46%) son los que menos crecieron.

## Datos

- **Fuente:** [World Development Indicators](https://datatopics.worldbank.org/world-development-indicators/) del Banco Mundial (licencia CC BY 4.0), descargados desde su API pública con `descargar_datos.ps1`. La última actualización de la fuente es de noviembre de 2026.
- **Cobertura:** 17 países y el agregado "América Latina y el Caribe", entre 2000 y 2024, con 9 indicadores: crecimiento del PIB real, PIB per cápita PPA, PIB en dólares, inflación (IPC), desempleo (estimación OIT), cuenta corriente, exportaciones, inversión extranjera directa y población.
- **Datos faltantes:**
  - **Argentina no tiene inflación oficial entre 2000 y 2017.** El Banco Mundial no publica esos años por los cuestionamientos al índice de precios del INDEC.
  - El agregado regional no tiene cuenta corriente.
  - En ambos casos, las medidas ignoran los años sin dato en lugar de rellenarlos.

## Cómo se calculan los agregados

Cuando se seleccionan varios países, un promedio simple es engañoso: pesaría lo mismo Brasil que Nicaragua. Por eso cada indicador se combina según lo que mide:

| Indicador | Cómo se agrega |
|---|---|
| Crecimiento, exportaciones, IED, cuenta corriente | Promedio ponderado por PIB en dólares |
| Desempleo y PIB per cápita | Promedio ponderado por población |
| Inflación | **Mediana**, para que un caso extremo (Argentina) no distorsione el promedio |
| Crecimiento acumulado | Producto de las tasas anuales: (1+g₁)·(1+g₂)·…−1, calculado por país |

Las tarjetas y los rankings muestran **el último año seleccionado**. Sin selección, muestran 2024.

## Limitaciones

- El desempleo es una estimación modelada de la OIT, comparable entre países, y puede diferir de las cifras oficiales de cada país.
- Ponderar el crecimiento por el PIB del mismo año es una aproximación: lo estricto sería usar el PIB del año anterior.
- No se incluye Venezuela, porque las series del Banco Mundial para ese país están incompletas en los años recientes.

## Cómo abrirlo

1. Abre `PanelMacroLatam.pbip` en [Power BI Desktop](https://powerbi.microsoft.com/desktop/).
2. Ve a **Inicio → Transformar datos → Editar parámetros** y cambia `CarpetaDatos` por la ruta de la carpeta `datos` en tu equipo, terminada en `\`. Luego pulsa **Actualizar**.
3. Para traer datos nuevos del Banco Mundial, ejecuta en PowerShell:
   `.\descargar_datos.ps1 -out .\datos\banco_mundial_latam.csv`
