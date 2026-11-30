---
title: Demo fuga de clientes
emoji: 📉
colorFrom: blue
colorTo: indigo
sdk: streamlit
app_file: app.py
pinned: false
license: mit
short_description: ¿Conviene llamar a este cliente? Modelo de churn con datos reales
---

# Demo: ¿conviene llamar a este cliente?

App interactiva del [caso de fuga de clientes](https://github.com/gffreelance1-code/portafolio-datos/tree/main/03-fuga-clientes-telco) de GF Analytics.

- **Datos:** *Telco Customer Churn* (IBM), 7.043 clientes reales y públicos.
- **Modelo:** regresión logística con 8 variables clave (contrato, antigüedad, cargo mensual, internet, soporte técnico, seguridad en línea, medio de pago y factura electrónica).
- **Decisión:** se recomienda contactar si el valor esperado de retener al cliente supera el costo de la llamada más el descuento. Es la misma regla de la curva de utilidad del informe.

Esta demo usa 8 variables para que el formulario sea simple. El modelo completo del caso usa las 19 variables y alcanza un AUC de 0,85.
