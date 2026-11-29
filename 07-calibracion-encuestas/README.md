# Corregir el sesgo de una encuesta: calibración por raking

**Tipo de trabajo:** estadística de encuestas / metodología muestral
**Herramientas:** Python (pandas, NumPy). El raking, el bootstrap y la simulación de Monte Carlo están programados desde cero.
**Pregunta de negocio:** una empresa hizo una encuesta en línea y respondieron sobre todo personas jóvenes y con estudios universitarios. ¿Se pueden confiar en sus resultados? ¿Cómo se corrigen?

## Resultado en una línea

La encuesta sin ponderar **sobreestima en 6,5 puntos** el porcentaje de personas con ingresos altos (29,4% contra un 24,1% real). Al calibrar los pesos a los totales conocidos de **sexo, edad y educación**, el sesgo prácticamente desaparece y **el error total baja un 82%**. Se comprobó con 500 encuestas simuladas.

## Por qué este proyecto importa

Casi todas las encuestas reales tienen sesgo de respuesta: en línea responde más gente joven y con más estudios, y por teléfono responde más gente mayor. Instituciones como el INE y las encuestadoras corrigen esto con **factores de expansión calibrados**. Este proyecto muestra el método completo de punta a punta, con una ventaja que en la vida real no existe: **conocer el valor verdadero** para medir si la corrección funciona.

## Diseño del experimento

1. **Población conocida:** censo de adultos de EE.UU. (32.561 personas, dataset público *Adult* del UCI Machine Learning Repository). Hace el papel de los totales que publicaría un instituto de estadísticas.
2. **Encuesta sesgada:** se sacan muestras de 1.500 personas donde los universitarios tienen 3 veces más probabilidad de responder, quienes no terminaron la educación básica la mitad, los menores de 30 un 40% más y los mayores de 60 la mitad.
3. **Calibración por raking** (ajuste proporcional iterativo): se ajustan los pesos hasta que la muestra reproduce las distribuciones conocidas de sexo, edad y educación. Los pesos se recortan para evitar valores extremos.
4. **Incertidumbre:** intervalos de confianza por **bootstrap**, recalibrando en cada una de las 300 réplicas.
5. **Validación:** **Monte Carlo** con 500 encuestas independientes.

## Resultados

![Sesgo de la muestra en educación](figuras/sesgo_educacion.png)

### Una encuesta (n = 1.500)

| Indicador | Valor real | Sin ponderar (IC 95%) | Calibrada (IC 95%) |
|---|---|---|---|
| % con ingreso > USD 50 mil | 24,1% | 29,4% (27,1 – 31,9) ❌ | 23,1% (21,0 – 25,3) ✅ |
| Horas trabajadas por semana | 40,4 | 41,6 (40,9 – 42,2) ❌ | 40,9 (40,2 – 41,8) ✅ |
| % casados | 47,4% | 46,9% (44,3 – 49,4) ✅ | 46,8% (44,2 – 49,2) ✅ |

Sin ponderar, los intervalos de confianza **ni siquiera incluyen el valor real** del ingreso ni de las horas trabajadas. Ese error no se ve en la encuesta y es el más peligroso.

### 500 encuestas simuladas

![Monte Carlo](figuras/montecarlo.png)

| Indicador | Sesgo sin ponderar | Sesgo calibrada | Reducción del error (RMSE) |
|---|---|---|---|
| % con ingreso > USD 50 mil | +6,5 pts | 0,0 pts | **−82%** |
| Horas trabajadas por semana | +1,05 h | −0,03 h | **−67%** |
| % casados | 0,0 pts | +0,1 pts | sin cambio |

**Lección metodológica:** la calibración corrige las variables que están **relacionadas con el sesgo** (el ingreso y las horas dependen de la educación). Cuando una variable no está relacionada, como estar casado, ponderar no la mejora y solo le suma un poco de varianza. Por eso es clave elegir bien las variables de calibración.

### El costo de ponderar

El efecto de diseño por ponderación (Kish) es **1,55**: las 1.500 encuestas valen estadísticamente como **~970 respuestas**. Este número se debe informar siempre, porque los márgenes de error que no lo consideran son demasiado optimistas.

## Recomendaciones para quien encarga encuestas

1. **Exigir siempre los factores de expansión** y conocer con qué variables se calibraron.
2. **Calibrar con variables que expliquen la respuesta y los resultados.** En Chile, por ejemplo, región, sexo, edad y nivel educacional con proyecciones del INE o la CASEN.
3. **Informar el n efectivo y los márgenes de error corregidos**, no el n nominal.
4. **Recortar los pesos extremos**: un puñado de casos con peso altísimo puede mover todo el resultado.

## Limitaciones

- El raking solo corrige el sesgo que se explica con las variables de calibración. Si las personas que no responden son distintas incluso dentro de cada grupo, queda un sesgo residual.
- La simulación usa un mecanismo de respuesta conocido. En la práctica se desconoce y se modela con información auxiliar.

## Cómo reproducirlo

```bash
python 07-calibracion-encuestas/calibracion.py
```

Tarda unos 15 segundos (500 simulaciones y 300 réplicas bootstrap con recalibración).
