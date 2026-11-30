# Dashboard comercial en Power BI: e-commerce de regalos

**Tipo de trabajo:** dashboard de gestión comercial para gerencia
**Herramientas:** Power BI (Power Query, modelo estrella, DAX), formato de proyecto `.pbip` versionado en Git
**Pregunta de negocio:** una tienda online quiere saber cuánto vende, a quién, qué productos mueven el negocio, cuánto pierde en devoluciones y si sus clientes vuelven a comprar.

## Qué muestra

El informe tiene **3 páginas**, todas filtrables por país:

1. **Resumen:** ventas netas, pedidos, ticket promedio, clientes y % de devoluciones. Incluye la evolución mensual con promedio móvil de 3 meses, los 10 países y los 10 productos principales.
2. **Clientes:** clientes nuevos y recurrentes por mes, ventas por cliente, países con más clientes y una tabla de clientes ordenada por ventas.
3. **Productos y devoluciones:** % de devoluciones por mes, los productos más devueltos y las ventas por hora y por día de la semana.

## Hallazgos principales

1. **Ventas netas de £9,75 millones** en 13 meses, con 19.960 pedidos y un ticket promedio de £533. Es un negocio principalmente **mayorista**: el ticket es alto y se venden 5,6 millones de unidades.
2. **Reino Unido concentra el 84% de las ventas.** Le siguen Países Bajos (2,9%), Irlanda (2,7%) y Alemania (2,3%). La diversificación internacional es una oportunidad clara.
3. **Estacionalidad fuerte:** noviembre de 2011 vendió £1,46 millones, casi el triple que febrero. Septiembre a noviembre concentran la temporada de regalos, así que el inventario y las campañas deben prepararse desde agosto.
4. **El 20% de los clientes genera el 75% de las ventas identificadas.** Además, el 66% de los clientes hizo 2 o más pedidos. Conviene tener un programa de cuentas clave para ese 20%.
5. **Las devoluciones suman £0,89 millones (8,4% de las ventas brutas)**, pero están distorsionadas por **dos pedidos masivos cancelados el mismo día**: 80.995 unidades de *Paper Craft Little Birdie* en diciembre de 2011 y 74.215 de *Medium Ceramic Top Storage Jar* en enero de 2011. Por eso esos meses marcan 32% y 19% de devoluciones. En los otros 11 meses, la tasa se mueve entre 3% y 9%. Recomendación: poner un control de aprobación para pedidos fuera de rango.
6. **Las ventas se concentran entre las 10:00 y las 15:00, de lunes a viernes.** No hay ventas los sábados y los domingos se vende menos de la mitad que un día hábil, lo que confirma un perfil de cliente empresa.

## Datos y limpieza (Power Query)

- **Fuente:** [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), del UCI Machine Learning Repository (Chen, Sain y Guo, 2012; licencia CC BY 4.0). Son 541.909 líneas de facturas de una tienda online de Reino Unido entre el 1 de diciembre de 2010 y el 9 de diciembre de 2011. El archivo original está en `datos/online_retail.xlsx`, sin modificar.
- Se eliminan **5.268 líneas duplicadas exactas**.
- Se excluyen las líneas con **precio 0 o negativo** (ajustes contables y de inventario) y las líneas cuya cantidad no calza con su tipo de documento.
- Las facturas que empiezan con "C" se tratan como **devoluciones** (importe negativo). Las **ventas netas** son las ventas menos las devoluciones.
- Los códigos que no son productos (envío `POST`/`DOT`, ajustes manuales `M`, comisiones, etc.) quedan como **"Cargo/ajuste"**. Cuentan en las ventas totales, pero no en los rankings de productos.
- El **25% de las líneas no tiene ID de cliente.** Cuentan para las ventas, pero no para las métricas de clientes (16,5% de las ventas brutas).
- El modelo final tiene 534.129 filas.

## Modelo de datos

Es un **modelo estrella**: la tabla de hechos `Ventas` se relaciona con las dimensiones `Calendario`, `Productos` y `Clientes`. Algunas decisiones:

- **Calendario propio**, marcado como tabla de fechas, sin la fecha automática de Power BI.
- **16 medidas DAX** en carpetas. Entre ellas, *Clientes nuevos* (usa `TREATAS` sobre la fecha de primera compra, así responde a cualquier filtro de período y país) y un *promedio móvil de 3 meses* que divide por los meses realmente disponibles.
- La descripción de cada producto es **la más frecuente** de su código, porque el original tiene variaciones de texto para un mismo producto.

## Limitaciones

- Diciembre de 2011 es **parcial** (9 días) y está marcado así en los gráficos.
- En diciembre de 2010 todos los clientes aparecen como "nuevos", porque es el primer mes de datos y no hay historial previo.
- Los importes están en libras esterlinas y no se ajustan por inflación.

## Cómo abrirlo

1. Instala [Power BI Desktop](https://powerbi.microsoft.com/desktop/), que es gratuito.
2. Abre `VentasEcommerce.pbip`.
3. Ve a **Inicio → Transformar datos → Editar parámetros** y cambia `CarpetaDatos` por la ruta de la carpeta `datos` en tu equipo, terminada en `\`.
4. Pulsa **Actualizar**. La primera carga lee 541 mil filas y tarda alrededor de un minuto.

> El formato `.pbip` guarda el modelo (TMDL) y el informe (PBIR) como texto. Así se pueden revisar los cambios en Git, como cualquier código. La estructura se verifica automáticamente con `verificar_powerbi.py` en cada cambio del repositorio.
