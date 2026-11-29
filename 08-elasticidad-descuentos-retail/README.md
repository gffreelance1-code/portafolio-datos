# ¿Conviene hacer descuentos? Elasticidad precio y margen en retail

**Tipo de trabajo:** econometría aplicada / pricing
**Herramientas:** Python (pandas, NumPy). Regresión con efectos fijos, errores agrupados y bootstrap por tienda, todo programado desde cero.
**Pregunta de negocio:** una cadena vende un producto en 172 tiendas y lo pone en promoción con frecuencia. ¿Cuánto sube la venta cuando baja el precio? ¿Los descuentos pagan el margen que sacrifican?

## Resultado en una línea

Cuando el precio baja 10%, las unidades suben **~13%**. Para que ese descuento no reduzca el margen harían falta **+33%**. **Ningún nivel de descuento entre 5% y 25% se paga**, ni siquiera en el escenario más favorable del intervalo de confianza. Un análisis ingenuo, sin controles, habría concluido justo lo contrario.

## Datos

- 2.342 registros semanales de ventas (monto y unidades) de un producto, 174 tiendas, julio 2017 a noviembre 2019 (dataset público de ejemplo de pricing).
- Precio efectivo = monto / unidades. Varía entre 2,88 y 5,97 por promociones.
- Se excluyen 24 registros con precios fuera de los percentiles 0,5 y 99,5 y las tiendas con menos de 3 semanas. Quedan 2.318 registros de 172 tiendas.

## Método

1. **Modelo log-log con efectos fijos de tienda y de semana:**
   `log(unidades) = β · log(precio) + efecto tienda + efecto semana`.
   β es la elasticidad. Los efectos de tienda absorben el tamaño de cada local y los de semana la estacionalidad y los shocks comunes.
2. **Errores estándar agrupados por tienda** y **bootstrap por tienda** (400 réplicas). Las semanas de una misma tienda no son independientes.
3. **Análisis de punto de equilibrio de descuentos:** con un margen de 40% sobre el precio de lista, un descuento d necesita un alza de unidades de `m / (m − d) − 1` para no perder margen. Esa alza se compara con la que predice el modelo.

## Resultados

![Elasticidad](figuras/elasticidad.png)

| | Elasticidad | IC 95% |
|---|---|---|
| **Con efectos fijos (modelo final)** | **−1,15** | −1,60 a −0,76 (bootstrap) |
| Sin controles (análisis ingenuo) | −2,72 | — |

**Por qué el análisis ingenuo se equivoca:** las tiendas grandes venden más y además cobran más barato (la correlación entre precio medio y venta media por tienda es −0,28). Sin controlar por tienda, ese efecto tamaño se confunde con el efecto precio y **la elasticidad se exagera más del doble**.

### ¿Se pagan los descuentos?

![Descuentos](figuras/descuentos.png)

| Descuento | Alza necesaria | Alza estimada (IC 95%) | Cambio en margen total | Prob. de que se pague |
|---|---|---|---|---|
| 5% | +14% | +6% (+4 a +9) | −7% | 0% |
| 10% | +33% | +13% (+8 a +18) | −15% | 0% |
| 15% | +60% | +21% (+13 a +30) | −25% | 0% |
| 20% | +100% | +29% (+19 a +43) | −35% | 0% |
| 25% | +167% | +39% (+25 a +59) | −48% | 0% |

Para que un descuento de 10% se pague, la elasticidad tendría que ser **−2,73 o más elástica**. Es casi exactamente la cifra del análisis ingenuo (−2,72). Con ese número, alguien habría concluido que las promociones "se pagan solas", y estaría perdiendo ~15% del margen en cada una.

![Margen por precio](figuras/margen_por_precio.png)

Dentro del rango de precios observado, el margen estimado **crece siempre con el precio**. El precio mediano pagado (4,97) está 12% bajo el de lista (5,64): gran parte del volumen se vende con descuento.

## Recomendaciones

1. **Reducir la profundidad y frecuencia de las promociones** de este producto. Si el objetivo es margen, cada punto de descuento destruye valor.
2. **Si la promoción tiene otro objetivo** (atraer tráfico, liquidar inventario, competir), medirlo explícitamente. Este análisis solo mide el margen del producto.
3. **Probar alzas moderadas (+5% a +10%) con un experimento** en un grupo de tiendas de control. El modelo predice +6% a +12% de margen, pero precios sobre el de lista nunca se observaron.
4. **Nunca estimar elasticidades sin controles por tienda y tiempo.** El sesgo puede invertir la decisión.

## Limitaciones

- **El costo es un supuesto** (60% del precio de lista; editable en `COSTO_RELATIVO`). Con el costo real la conclusión puede cambiar en magnitud, aunque con esta elasticidad un descuento de 10% solo se pagaría con un margen bruto sobre ~87%, algo muy poco habitual en retail.
- **No se observa el efecto en otros productos**: canibalización, venta cruzada ni adelantamiento de compras (la gente compra en la promoción y deja de comprar después). El adelantamiento haría los descuentos aún menos rentables.
- **Elasticidad constante:** con β = −1,15 la fórmula teórica de precio óptimo da 25,2, absurdo y muy fuera del rango observado. Por eso no se extrapola: la recomendación se limita a alzas pequeñas y verificables con un experimento.
- Las variaciones de precio pueden no ser aleatorias (por ejemplo, promociones en semanas de baja demanda local). Los efectos fijos controlan buena parte de eso, pero no todo.

## Cómo reproducirlo

```bash
pip install -r requirements.txt
python 08-elasticidad-descuentos-retail/elasticidad.py
```

Genera `figuras/`, `escenarios_descuento.csv` y `resumen.json` en ~30 segundos.
