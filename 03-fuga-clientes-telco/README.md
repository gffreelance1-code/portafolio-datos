# ¿Qué clientes se van a ir y a cuáles conviene llamar?

**Tipo de trabajo:** modelo predictivo (clasificación) con evaluación de impacto en el negocio
**Herramientas:** Python (pandas, scikit-learn, Matplotlib)
**Pregunta de negocio:** una empresa de telecomunicaciones pierde al 26,5% de sus clientes. Quiere saber quiénes tienen más riesgo de irse y a cuántos le conviene ofrecer un descuento de retención.
**Demo en vivo:** [¿conviene llamar a este cliente?](https://huggingface.co/spaces/gfAnalytics/churn-demo-gf) en Hugging Face. Corre en el navegador y la primera carga tarda cerca de 1 minuto.

## Resultado en una línea

Si la empresa llama solo al **20% de clientes con mayor riesgo**, encuentra a **la mitad (51%) de los que se van a ir**. La campaña que más utilidad deja es llamar al **40% de mayor riesgo**, con una ganancia estimada de **USD 167 mil**. Llamar a todos, en cambio, **deja pérdidas por USD 30 mil**.

## Datos

- 7.043 clientes con su contrato, servicios contratados, cargos y si se fueron o no (dataset público *Telco Customer Churn* de IBM).
- 11 clientes nuevos, con antigüedad 0, tenían el total facturado vacío. Se completó con 0, que es su valor real.
- División: 75% para entrenar y 25% para evaluar, manteniendo la proporción de fuga (semilla fija).

## Lo que muestran los datos

![Fuga por contrato y antigüedad](figuras/fuga_por_contrato_y_antiguedad.png)

- Con **contrato mes a mes se va el 43%** de los clientes; con **contrato a 2 años, solo el 3%**.
- Los primeros 6 meses son el período más crítico.

## Método

1. Se compararon dos modelos con **validación cruzada de 5 particiones**:

   | Modelo | AUC validación cruzada | AUC en prueba |
   |---|---|---|
   | Regresión logística | 0,844 ± 0,015 | 0,847 |
   | Gradient boosting | 0,838 ± 0,013 | 0,840 |

2. Se eligió la **regresión logística**: rinde igual o mejor, es más simple de mantener y se puede explicar a la gerencia.
3. La importancia de cada variable se midió **por permutación** sobre los datos de prueba: cuánto empeora el modelo si se desordena esa variable.

![Importancia de variables](figuras/importancia_variables.png)

## Del modelo a la decisión

![Curva de ganancia](figuras/curva_ganancia.png)

Se simuló una campaña de retención ordenando a los clientes de mayor a menor riesgo, con estos **supuestos, que se ajustan con el cliente**:

| Supuesto | Valor |
|---|---|
| Costo de contactar a un cliente | USD 10 |
| Oferta | 1 mes de servicio gratis |
| Clientes en riesgo que aceptan y se quedan | 30% |
| Valor de retener a un cliente | 12 meses de su cargo mensual |

![Utilidad de la campaña](figuras/utilidad_campana.png)

## Recomendaciones para el negocio

1. **Contactar cada mes al 40% de clientes con mayor riesgo** según el modelo, no a toda la base.
2. **Llevar a los clientes de contrato mes a mes hacia contratos anuales**, por ejemplo con un descuento por permanencia. Es la palanca más fuerte.
3. **Dar un acompañamiento especial durante los primeros 6 meses**, que es cuando se va la mayor parte de los clientes.
4. **Medir el resultado con un grupo de control**: dejar sin contactar una parte de los clientes de alto riesgo para confirmar que la campaña realmente retiene.

## Limitaciones

- La utilidad depende de los supuestos de la tabla. Con datos reales de la campaña se recalibra en minutos (los parámetros están al inicio de `modelo.py`).
- El modelo predice el riesgo, pero no demuestra que la oferta cause la retención. Eso lo responde el grupo de control.
- Son datos de un solo momento. En producción habría que volver a entrenar el modelo de forma periódica y vigilar que su desempeño no se degrade.

## Cómo reproducirlo

```bash
pip install -r requirements.txt
python 03-fuga-clientes-telco/modelo.py
```

El script regenera las figuras y `resumen.json` con todas las métricas.
