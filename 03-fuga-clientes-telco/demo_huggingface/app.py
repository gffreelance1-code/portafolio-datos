"""Demo interactiva del modelo de fuga de clientes (Streamlit, para Hugging Face Spaces).

Usa los datos públicos reales del caso (Telco Customer Churn, IBM) y la misma lógica de
negocio del informe: contactar a un cliente conviene si el valor esperado de retenerlo
supera el costo de la llamada más el descuento.
"""
from pathlib import Path

import pandas as pd
import streamlit as st
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEMILLA = 42
COSTO_CONTACTO = 10.0   # USD por llamada y gestión
DESCUENTO_MESES = 1.0   # la oferta regala 1 mes de servicio
EXITO_OFERTA = 0.30     # 30% de los clientes en riesgo contactados se queda
MESES_VALOR = 12        # valor de retener = 12 meses de cargo mensual

NUM = ["tenure", "MonthlyCharges"]
CAT = ["Contract", "InternetService", "TechSupport", "OnlineSecurity", "PaymentMethod", "PaperlessBilling"]

ES = {
    "Month-to-month": "Mes a mes", "One year": "1 año", "Two year": "2 años",
    "DSL": "DSL", "Fiber optic": "Fibra óptica", "No": "No", "Yes": "Sí",
    "No internet service": "Sin internet",
    "Electronic check": "Cheque electrónico", "Mailed check": "Cheque por correo",
    "Bank transfer (automatic)": "Transferencia automática", "Credit card (automatic)": "Tarjeta (automático)",
}


@st.cache_resource
def entrenar():
    df = pd.read_csv(Path(__file__).with_name("telco_churn.csv"))
    y = (df["Churn"] == "Yes").astype(int)
    X = df[NUM + CAT]
    x_tr, x_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=SEMILLA)
    modelo = Pipeline([
        ("prep", ColumnTransformer([("num", StandardScaler(), NUM),
                                    ("cat", OneHotEncoder(handle_unknown="ignore"), CAT)])),
        ("clf", LogisticRegression(max_iter=1000)),
    ]).fit(x_tr, y_tr)
    auc = roc_auc_score(y_te, modelo.predict_proba(x_te)[:, 1])
    return modelo, auc, df, y.mean()


st.set_page_config(page_title="Demo: fuga de clientes", page_icon="📉")
modelo, auc, df, tasa = entrenar()

st.title("¿Conviene llamar a este cliente?")
st.markdown(
    "Demo del modelo de **fuga de clientes (churn)** de GF Analytics. Ingresa los datos de un cliente "
    "y el modelo estima su probabilidad de irse y si conviene incluirlo en la campaña de retención."
)

col1, col2 = st.columns(2)
with col1:
    contrato = st.selectbox("Tipo de contrato", ["Month-to-month", "One year", "Two year"], format_func=ES.get)
    antiguedad = st.slider("Antigüedad (meses)", 0, 72, 6)
    cargo = st.slider("Cargo mensual (USD)", 18, 120, 75)
with col2:
    internet = st.selectbox("Servicio de internet", ["Fiber optic", "DSL", "No"],
                            format_func=lambda v: "Sin internet" if v == "No" else ES[v])
    sin_internet = internet == "No"
    opciones = ["No internet service"] if sin_internet else ["No", "Yes"]
    soporte = st.selectbox("Soporte técnico", opciones, format_func=ES.get)
    seguridad = st.selectbox("Seguridad en línea", opciones, format_func=ES.get)
    pago = st.selectbox("Medio de pago", ["Electronic check", "Mailed check", "Bank transfer (automatic)",
                                          "Credit card (automatic)"], format_func=ES.get)
    factura = st.selectbox("Factura electrónica", ["Yes", "No"], format_func=ES.get)

cliente = pd.DataFrame([{
    "tenure": antiguedad, "MonthlyCharges": cargo, "Contract": contrato, "InternetService": internet,
    "TechSupport": soporte, "OnlineSecurity": seguridad, "PaymentMethod": pago, "PaperlessBilling": factura,
}])
prob = float(modelo.predict_proba(cliente)[0, 1])
valor = prob * EXITO_OFERTA * cargo * MESES_VALOR - (COSTO_CONTACTO + DESCUENTO_MESES * cargo)

st.divider()
c1, c2 = st.columns(2)
c1.metric("Probabilidad de irse", f"{prob:.0%}", f"{(prob - tasa) * 100:+.0f} puntos vs. promedio ({tasa:.0%})", delta_color="inverse")
c2.metric("Valor esperado de llamarlo", f"USD {valor:,.0f}")
if valor > 0:
    st.success("✅ **Conviene contactarlo.** Lo que se espera recuperar supera el costo de la llamada y el descuento.")
else:
    st.info("➖ **No conviene contactarlo.** El costo de la campaña supera lo que se espera recuperar con este cliente.")

with st.expander("Cómo se calcula"):
    st.markdown(
        f"- **Modelo:** regresión logística entrenada con {len(df):,} clientes reales de una empresa de "
        f"telecomunicaciones (datos públicos de IBM). AUC en datos no vistos: **{auc:.2f}**.\n"
        f"- **Valor esperado** = probabilidad de irse × {EXITO_OFERTA:.0%} de éxito de la oferta × "
        f"{MESES_VALOR} meses de cargo − (USD {COSTO_CONTACTO:.0f} por llamada + {DESCUENTO_MESES:.0f} mes de descuento).\n"
        "- Estos supuestos se ajustan con los datos reales de cada empresa."
    )
st.caption("Caso demostrativo con datos públicos. GF Analytics · github.com/gffreelance1-code/portafolio-datos")
