# ¿Cuánto vale cada atributo de un diamante?

**Tipo de trabajo:** análisis estadístico / modelo de precios hedónico
**Herramientas:** Python (pandas, NumPy, SciPy, Matplotlib)
**Pregunta de negocio:** un joyero quiere fijar precios de forma consistente y saber cuánto agrega cada característica (tamaño, corte, color y pureza) al precio de un diamante.

## Resultado en una línea

El tamaño explica la mayor parte del precio: **por cada 1% más de quilates el precio sube 1,88%**. A igual tamaño, la pureza es el atributo que más pesa: un diamante **IF vale un 203% más** que uno I1. El modelo predice precios de diamantes que no vio con un **error medio de 10,6%**.

## Datos

- 53.940 diamantes con precio, quilates, corte, color, pureza y dimensiones (dataset público `diamonds`, distribuido con ggplot2 y seaborn).
- Limpieza: se eliminaron 165 registros con dimensiones físicas en cero o duplicados, y quedaron 53.775.
- División: 80% para estimar el modelo y 20% para medir el error en datos nuevos (semilla fija).

## Método

Regresión lineal sobre el logaritmo del precio:

```
log(precio) = b0 + b1·log(quilates) + corte + color + pureza + error
```

- La forma log-log hace que `b1` se lea directamente como **elasticidad**: el % de cambio del precio por cada 1% de cambio en los quilates.
- Las variables de corte, color y pureza entran como indicadores con una categoría base, y cada coeficiente se transforma a **prima de precio en %** (`exp(b) − 1`).
- Los errores estándar son **robustos a heterocedasticidad (HC1)**, porque la dispersión de los precios no es constante entre tamaños.
- Al volver del logaritmo a dólares se aplica la corrección de sesgo (`exp(σ²/2)`).

## Resultados

![Precio vs quilates](figuras/precio_vs_quilates.png)

![Primas por atributo](figuras/primas_por_atributo.png)

| Comparación, a igual tamaño | Prima de precio | IC 95% |
|---|---|---|
| Pureza IF vs I1 | +203% | 196% a 209% |
| Color D vs J | +66% | 65% a 67% |
| Corte Ideal vs Fair | +18% | 17% a 19% |

| Calidad del modelo | Valor |
|---|---|
| R² (log precio), entrenamiento | 0,983 |
| R² (log precio), prueba | 0,982 |
| Error porcentual absoluto medio, prueba | 10,6% |

Los residuos están centrados y son simétricos (`figuras/residuos.png`). El R² casi idéntico en entrenamiento y prueba indica que el modelo no está sobreajustado.

## Recomendaciones para el negocio

1. **Usar el modelo como tasador de referencia**: un diamante que se ofrece muy por debajo del precio predicho es una oportunidad de compra, y uno muy por encima necesita una justificación.
2. **La pureza y el color justifican mejor una diferencia de precio que el corte.** Pasar de corte Fair a Ideal agrega solo 18%, mientras que la pureza puede triplicar el valor.
3. **El precio no crece en línea recta con el tamaño**: duplicar los quilates multiplica el precio por cerca de 3,7. Conviene comunicarlo así a los clientes.

## Limitaciones

- Los precios del dataset llegan hasta USD 18.823, así que el modelo no debe usarse para piedras más caras.
- Los datos son de un solo mercado y período. Para otro mercado habría que volver a estimar el modelo.
- Es un modelo explicativo: las primas son asociaciones manteniendo constantes los demás atributos, no efectos causales.

## Cómo reproducirlo

```bash
pip install -r requirements.txt
python 01-precios-diamantes-estadistica/analisis.py
```

El script regenera las figuras, `resultados_modelo.csv` (todos los coeficientes con su IC) y `resumen.json`.
