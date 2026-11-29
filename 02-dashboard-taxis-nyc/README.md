# Dashboard interactivo: taxis de Nueva York (marzo 2019)

**Tipo de trabajo:** dashboard / reportería para gerencia
**Herramientas:** Python (pandas) para preparar los datos; HTML, CSS y JavaScript sin librerías externas para el tablero
**Pregunta de negocio:** una flota de taxis quiere ver de un vistazo cuántos viajes hace, cuánto factura, dónde y a qué hora, y poder filtrar por distrito, tipo de taxi y medio de pago.

![Captura del dashboard](captura.png)

**Ver en vivo:** abre `dashboard.html` en cualquier navegador. Si activas GitHub Pages en el repositorio, queda publicado como página web.

## Qué muestra

- **4 indicadores:** viajes, ingreso total, tarifa promedio y propina promedio con tarjeta.
- **Viajes por día**, con detalle al pasar el cursor.
- **Ingreso por distrito de origen.**
- **Viajes por hora del día**, con la hora punta destacada.
- **Top 8 zonas de origen**, con su tarifa promedio.
- **3 filtros** (distrito, tipo de taxi y medio de pago) que recalculan todo el tablero al instante.
- Modo claro y oscuro automático, y colores aptos para personas con daltonismo.

## Hallazgos principales

1. **Manhattan concentra el 74% del ingreso** y Queens el 17%. Brooklyn y el Bronx suman menos del 8%.
2. **La demanda alcanza su punto máximo entre las 18:00 y las 19:00**, y es mínima entre las 3:00 y las 6:00. Esto sirve para planificar turnos.
3. **La propina con tarjeta promedia un 20,3% de la tarifa.** En efectivo no queda registrada, así que el ingreso real por propinas está subestimado.
4. **El 85% de los viajes son de taxis amarillos.**

## Datos

- Muestra pública de 6.433 viajes de marzo de 2019 de la NYC Taxi & Limousine Commission, distribuida con la librería seaborn.
- Se excluyó 1 viaje del 28 de febrero porque está fuera del período.
- Los 26 viajes sin zona de origen se agrupan como "Sin dato" para no perder ingreso en los totales.

## Decisiones de diseño

- **Archivo único y autocontenido:** los datos van incrustados en el HTML. Funciona sin internet, se puede enviar por correo y no depende de licencias de Power BI o Tableau.
- Los datos se codifican por diccionario para que el archivo pese solo unos 240 KB.
- Los filtros recalculan desde las filas originales, así que los totales siempre cuadran.

## Cómo reproducirlo

```bash
python 02-dashboard-taxis-nyc/construir_dashboard.py
```

El script lee `datos/taxis.csv`, inserta los datos en `plantilla.html` y genera `dashboard.html`.

> El mismo tablero se puede construir en Power BI o Tableau si el cliente usa esas herramientas. Este formato es útil cuando el cliente no tiene licencias o necesita compartirlo fuera de su organización.
