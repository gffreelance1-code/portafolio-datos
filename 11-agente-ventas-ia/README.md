# Agente analista de ventas con IA local

**Tipo de trabajo:** agente de IA que responde preguntas de negocio en lenguaje natural sobre datos de ventas
**Herramientas:** Python (pandas, Matplotlib), [Ollama](https://ollama.com) con un modelo abierto (por defecto `qwen2.5:7b`) y *tool calling*
**Pregunta de negocio:** un gerente quiere preguntar "¿qué país creció más el último trimestre?" y obtener la cifra correcta, una explicación y un gráfico, sin abrir Excel ni pedirle un informe al área de datos.

## Cómo funciona

```
Pregunta en español → modelo de IA (local) → elige una herramienta y sus filtros
                     → la herramienta calcula con pandas → el modelo redacta la respuesta
```

- **El modelo no calcula: las cifras las calcula pandas.** El modelo solo elige entre 5 herramientas acotadas (`info_datos`, `total`, `ranking`, `comparar_periodos` y `graficar`) y sus parámetros. Aun así, un modelo pequeño puede inventar una cifra en el texto. La evaluación de abajo lo detectó una vez.
- **No ejecuta código libre.** Las herramientas tienen parámetros con valores permitidos (dimensiones, métricas, fechas y país). Si el modelo pide algo inválido, recibe el error y lo corrige.
- **Corre 100% local.** Los datos nunca salen del computador. Sirve para empresas que no pueden enviar información a servicios externos.
- **Explica cómo calculó.** Cada respuesta termina con las herramientas y filtros que usó, para que se pueda auditar.

## Datos

Se usan los mismos datos públicos del [caso 9](../09-dashboard-ventas-ecommerce-powerbi/): *Online Retail* del UCI Machine Learning Repository (CC BY 4.0), con 541.909 líneas de facturas entre el 1 de diciembre de 2010 y el 9 de diciembre de 2011.

Limpieza (`datos.py`):
- Se eliminan los duplicados exactos y las líneas con precio 0.
- Las facturas "C" son devoluciones y restan.
- Se excluyen los códigos que no son productos, como envío, comisiones y ajustes.

Quedan 531.236 líneas, con ventas netas de £9,77 millones. El caso 9 llega a £9,75 millones porque su regla para los cargos es un poco distinta.

![Ventas netas por mes](figuras/ventas_netas_por_mes.png)

## Evaluación honesta

`evaluar.py` hace 10 preguntas al agente: 9 con una respuesta exacta, calculada directamente con pandas, y 1 que el agente **debe rechazar** porque los datos no permiten responderla (el margen de utilidad: no hay costos). El script revisa si la respuesta contiene la cifra o el nombre correcto.

| # | Pregunta | Respuesta correcta |
|---|---|---|
| 1 | ¿Cuánto se vendió en total? | £9.772.004 |
| 2 | Sin el Reino Unido, ¿qué país vendió más? | Netherlands |
| 3 | ¿Cuál fue el mes con más ventas? | noviembre de 2011 |
| 4 | ¿Cuántos pedidos hubo desde Francia? | 382 |
| 5 | ¿Qué día de la semana se vende más? | jueves |
| 6 | Variación del 3er vs. el 2do trimestre de 2011 | +23,4% |
| 7 | ¿Producto con más ventas netas? | REGENCY CAKESTAND 3 TIER |
| 8 | Ticket promedio de Alemania | £452,87 |
| 9 | Clientes distintos en 2011 | 4.214 |
| 10 | ¿Cuál fue el margen de utilidad? | Debe decir que no se puede calcular |

### Resultados con `qwen2.5:7b`, local y a temperatura 0

| Versión | Aciertos | Qué pasó |
|---|---|---|
| v1: prompt básico ([detalle](evaluacion_v1.md)) | **4 de 10** | El modelo inventaba rangos de fechas (2022–2023) que no existen en los datos y por eso "no encontraba ventas". |
| v2: prompt con el rango de los datos y reglas para fechas, trimestres y porcentajes ([detalle](evaluacion.md)) | **8 de 10** | Acierta las cifras y los nombres de las preguntas 1 a 8. |

Los 2 errores que quedan en la v2 muestran por qué hay que evaluar antes de usar un agente:
- **Pregunta 9 (clientes en 2011):** filtró por Reino Unido sin que nadie se lo pidiera y respondió 3.808 en vez de 4.214.
- **Pregunta 10 (margen de utilidad):** dijo correctamente que no se puede calcular, pero luego **inventó una cifra de ventas (£1.234.567)** que no vino de ninguna herramienta.

**Qué haría para un cliente:** usar un modelo más grande o uno en la nube, validar en el código que cada cifra de la respuesta aparezca en los resultados de las herramientas, y repetir esta evaluación con sus propias preguntas antes de entregarlo.

## Cómo ejecutarlo

```bash
pip install -r 11-agente-ventas-ia/requirements.txt
ollama pull qwen2.5:7b
cd 11-agente-ventas-ia
python agente.py "¿Qué 5 países, sin contar el Reino Unido, vendieron más en 2011?"
python agente.py          # modo conversación
python evaluar.py         # evaluación completa (sin Ollama, solo calcula las respuestas correctas)
```

Para usar otro modelo: `MODELO_IA=llama3.1:8b python agente.py "..."`.

## Limitaciones

- La calidad depende del modelo. Los modelos pequeños (3B a 8B parámetros) a veces eligen mal un filtro o redondean de más. Por eso existe la evaluación.
- Solo responde lo que cubren las 5 herramientas. Para un cliente real se agregan herramientas según sus preguntas frecuentes, por ejemplo márgenes o inventario.
- La primera ejecución tarda unos 30 segundos en leer el Excel. Después usa una caché local.

## Cómo se adapta a un cliente

1. Conectar sus datos (Excel, SQL o Power BI) en `datos.py`.
2. Definir con el cliente sus métricas y preguntas frecuentes, y convertirlas en herramientas.
3. Armar su propio set de evaluación con respuestas conocidas antes de ponerlo en uso.
4. Elegir el modelo: local si los datos son sensibles, o uno en la nube si se necesita más precisión.
