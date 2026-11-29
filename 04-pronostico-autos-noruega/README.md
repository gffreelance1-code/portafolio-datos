# Pronóstico de ventas de autos y transición eléctrica en Noruega

**Tipo de trabajo:** series de tiempo / pronóstico de demanda
**Herramientas:** Python (pandas, NumPy, SciPy, Matplotlib); Holt-Winters programado desde cero
**Pregunta de negocio:** un importador de autos necesita saber cuántos autos nuevos se venderán en los próximos 12 meses para planificar stock, y hacia dónde se mueve la mezcla de motorizaciones.

## Resultado en una línea

Se esperan **~162 mil autos nuevos en los próximos 12 meses**, un 3% más que el año anterior. El método elegido se equivoca en promedio un **5,9% por mes**. Mientras tanto, **el diésel bajó del 76% al 32% de las ventas** entre 2011 y 2016, y los eléctricos más los híbridos ya son el 40%.

![Pronóstico](figuras/pronostico.png)

## Datos

- Ventas mensuales de autos nuevos en Noruega entre enero de 2007 y enero de 2017 (121 meses, sin meses faltantes), con el detalle por motorización y las emisiones promedio de CO₂. Fuente pública: Opplysningsrådet for Veitrafikken (OFV), vía el repositorio de datasets de Selva Prabhakaran.

## Método: comparación honesta antes de elegir

Se compararon 4 métodos con **validación de origen móvil**: se "viaja al pasado" 24 veces, se pronostican los 12 meses siguientes con lo que se sabía en ese momento y se mide el error contra lo que realmente pasó.

| Método | Error medio (MAPE) |
|---|---|
| Naive estacional (repetir el mismo mes del año anterior) | 6,5% |
| Regresión con tendencia y efecto de cada mes | 6,8% |
| Holt-Winters (nivel, tendencia y estacionalidad) | 6,6% |
| **Combinación de los tres (promedio)** | **5,9%** |

![Comparación de métodos](figuras/comparacion_metodos.png)

**Lección para el cliente:** ningún método complejo superó por sí solo a la referencia simple. Combinar los tres sí la mejoró. Por eso conviene comparar siempre contra una referencia simple antes de vender un modelo "sofisticado".

Los intervalos de predicción al 80% se calculan a partir de los errores reales del backtesting para cada horizonte, no con supuestos teóricos (`pronostico_12_meses.csv`).

## Transición energética

![Transición energética](figuras/transicion_energetica.png)

| Motorización | 2011 | 2016 |
|---|---|---|
| Diésel | 75,6% | 31,6% |
| Híbridos | 2,8% | 24,5% |
| Eléctricos | 1,4% | 15,7% |
| CO₂ promedio (g/km) | 134 | 93 |

## Recomendaciones

1. **Planificar el stock mes a mes con el pronóstico y su rango**: el límite superior del intervalo sirve para el stock de seguridad y el inferior para no sobrecomprar.
2. **Reducir de forma gradual la exposición al diésel**: en 5 años perdió más de la mitad de su participación.
3. **Actualizar el pronóstico cada mes** con el dato nuevo. El script tarda segundos.

## Limitaciones

- Los datos llegan hasta enero de 2017. El pronóstico ilustra el método y no es una predicción vigente.
- Cambios de política, como impuestos o incentivos a los eléctricos, pueden romper el patrón histórico. Conviene incorporarlos como escenarios.

## Cómo reproducirlo

```bash
python 04-pronostico-autos-noruega/pronostico.py
```
