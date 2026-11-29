# ¿Por qué los clientes no recomiendan un producto? Análisis de texto de 22 mil reseñas

**Tipo de trabajo:** procesamiento de lenguaje natural (NLP) / voz del cliente
**Herramientas:** Python (scikit-learn: TF-IDF y regresión logística; expresiones regulares; Matplotlib)
**Pregunta de negocio:** una tienda de ropa en línea recibe miles de reseñas que nadie alcanza a leer. Quiere detectar automáticamente a los clientes insatisfechos y entender de qué se quejan para corregirlo.

## Resultado en una línea

El clasificador detecta al **85% de los clientes que no recomiendan** el producto (AUC 0,96). Si el equipo lee solo el **20% de reseñas que el modelo marca primero**, encuentra al **83% de las insatisfechas**. El tema que más distingue a una reseña negativa es el **corte poco favorecedor**, que aparece 3,2 veces más que en las positivas, seguido de los **problemas de durabilidad** (2,3 veces más).

## Datos

- 23.486 reseñas de una tienda de ropa femenina en línea, con texto, nota de 1 a 5 estrellas, si el cliente recomienda o no el producto y el departamento. Es un dataset público (*Women's E-Commerce Clothing Reviews*), con nombres de tienda y clientes anonimizados.
- Se usan las 22.641 reseñas que tienen texto. El 18,1% no recomienda el producto.

## Método

**1. Clasificador de insatisfacción**
- Texto (título + reseña) convertido a TF-IDF con palabras y pares de palabras (*bigramas*), y regresión logística con clases balanceadas.
- Evaluado en un 25% de reseñas que el modelo no vio.

| Métrica (datos de prueba) | Valor |
|---|---|
| AUC | 0,959 |
| Precisión media (AP) | 0,822 |
| Recall de "no recomienda" | 85% |
| Precisión de "no recomienda" | 72% |

El modelo es interpretable. Las expresiones que más empujan hacia "no recomienda" son *disappointed*, *cheap*, *unflattering*, *poor*, *huge*, *returned* y *not flattering*. Hacia "recomienda" empujan *love*, *perfect*, *comfortable*, *soft* y *beautiful*.

**2. Temas de queja**

Se definió un diccionario de 7 temas, validado leyendo ejemplos, y se comparó cuántas reseñas negativas (1 y 2 estrellas) y positivas (4 y 5) mencionan cada uno. La clave no es solo qué tan frecuente es un tema, sino **cuánto más aparece en las negativas**.

![Temas de queja](figuras/temas_de_queja.png)

| Tema | En negativas | En positivas | Veces más en negativas |
|---|---|---|---|
| Talla y calce | 58,6% | 66,5% | 0,9 |
| Calidad de la tela | 54,9% | 37,0% | 1,5 |
| No se parece a la foto | 29,3% | 18,6% | 1,6 |
| **Corte poco favorecedor** | 20,9% | 6,6% | **3,2** |
| Color | 20,8% | 28,6% | 0,7 |
| **Lavado y durabilidad** | 12,0% | 5,1% | **2,3** |
| Precio | 11,4% | 7,4% | 1,6 |

**Lectura:** la talla se menciona en casi todas las reseñas, buenas y malas, porque es la forma natural de describir la ropa. Lo que realmente separa a un cliente insatisfecho es que **la prenda le quede poco favorecedora**, **se dañe al lavarla** o **no se parezca a la foto**.

![Temas por departamento](figuras/temas_por_departamento.png)

Las **chaquetas** concentran la queja de "no se parece a la foto" (40% de sus reseñas negativas) y los **pantalones** la de talla (66%).

## Recomendaciones

1. **Revisar cada día solo el 20% de reseñas que el modelo marca primero** y contactar al cliente o gestionar la devolución. Así se cubre el 83% de los insatisfechos con una quinta parte del esfuerzo.
2. **Mejorar las fotos de producto de chaquetas y vestidos**: mostrarlos en más tipos de cuerpo y con la tela de cerca.
3. **Agregar a la ficha de pantalones una guía de tallas con medidas reales**.
4. **Llevar las reseñas de durabilidad a control de calidad del proveedor**: son pocas, pero muy distintivas.

## Siguiente nivel (vanguardia)

El mismo flujo puede usar **modelos de lenguaje (LLM)** para clasificar los temas con mayor matiz, entender reseñas en varios idiomas y generar resúmenes semanales automáticos. Este proyecto usa métodos clásicos a propósito: corren sin costo, son 100% reproducibles y no envían los datos del cliente a servicios externos. Para datos reales de un cliente, el uso de LLM se acuerda primero con él, por privacidad.

## Limitaciones

- El diccionario de temas está en inglés porque las reseñas lo están. Para un cliente en Chile se adapta al español y a los modismos locales.
- Una reseña puede mencionar un tema sin quejarse de él ("la talla es perfecta"). Por eso se compara contra las positivas en vez de mirar solo los conteos.

## Cómo reproducirlo

```bash
python 06-texto-resenas-clientes/analisis_texto.py
```
