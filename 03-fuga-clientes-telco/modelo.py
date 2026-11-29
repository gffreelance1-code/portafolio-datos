"""
¿Qué clientes se van a ir y a cuáles conviene llamar?
Modelo de fuga de clientes (churn) para una empresa de telecomunicaciones.

Ejecutar desde la raíz del repositorio:
    python 03-fuga-clientes-telco/modelo.py
"""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import estilo  # noqa: E402

estilo.aplicar()
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
SEMILLA = 42

# Supuestos de negocio (ajustables con el cliente) ---------------------------
COSTO_CONTACTO = 10.0        # USD por llamada + gestión
DESCUENTO_MESES = 1.0        # la oferta regala 1 mes de servicio
EXITO_OFERTA = 0.30          # 30% de los clientes contactados que iban a irse se quedan
MESES_VALOR = 12             # valor de retener = 12 meses de cargo mensual

# 1. Datos ------------------------------------------------------------------
df = pd.read_csv(AQUI / "datos" / "telco_churn.csv")
df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
sin_total = df["TotalCharges"].isna().sum()
df["TotalCharges"] = df["TotalCharges"].fillna(0.0)        # clientes nuevos (antigüedad 0)
y = (df["Churn"] == "Yes").astype(int)
X = df.drop(columns=["customerID", "Churn"])
num = ["tenure", "MonthlyCharges", "TotalCharges"]
cat = [c for c in X.columns if c not in num]
print(f"Clientes: {len(df):,} | tasa de fuga: {y.mean():.1%} | TotalCharges vacío: {sin_total}")

# 2. Exploración: fuga por tipo de contrato y antigüedad ---------------------
df["_tramo"] = pd.cut(df["tenure"], [-1, 6, 12, 24, 48, 72],
                      labels=["0–6", "7–12", "13–24", "25–48", "49–72"])
tabla = df.assign(fuga=y).groupby(["Contract", "_tramo"], observed=True)["fuga"].mean().unstack()
contratos = ["Month-to-month", "One year", "Two year"]
nombres = {"Month-to-month": "Mes a mes", "One year": "1 año", "Two year": "2 años"}
fig, ax = plt.subplots(figsize=(7.5, 4))
ancho = 0.26
xs = np.arange(len(tabla.columns))
for j, (c, color) in enumerate(zip(contratos, [estilo.AZUL, estilo.NARANJA, estilo.AQUA])):
    ax.bar(xs + (j - 1) * ancho, tabla.loc[c] * 100, width=ancho - 0.02, color=color, label=nombres[c])
ax.set_xticks(xs, tabla.columns)
ax.set(xlabel="Antigüedad (meses)", ylabel="% de clientes que se fue",
       title="Los contratos mes a mes y los clientes nuevos concentran la fuga")
ax.legend(title="Contrato")
fig.savefig(FIG / "fuga_por_contrato_y_antiguedad.png")
plt.close(fig)

# 3. Modelos ------------------------------------------------------------------
X_ent, X_tst, y_ent, y_tst = train_test_split(X, y, test_size=0.25, stratify=y, random_state=SEMILLA)
prep = ColumnTransformer([("num", StandardScaler(), num),
                          ("cat", OneHotEncoder(handle_unknown="ignore", drop="if_binary"), cat)])
modelos = {
    "Regresión logística": Pipeline([("prep", prep), ("m", LogisticRegression(max_iter=2000, C=0.5))]),
    "Gradient boosting": Pipeline([("prep", prep), ("m", HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=300, max_leaf_nodes=15, l2_regularization=1.0, random_state=SEMILLA))]),
}
cv = StratifiedKFold(5, shuffle=True, random_state=SEMILLA)
resultados = {}
for nombre, m in modelos.items():
    auc_cv = cross_val_score(m, X_ent, y_ent, cv=cv, scoring="roc_auc")
    m.fit(X_ent, y_ent)
    p = m.predict_proba(X_tst)[:, 1]
    resultados[nombre] = {"auc_cv": auc_cv.mean(), "auc_cv_sd": auc_cv.std(),
                          "auc_prueba": roc_auc_score(y_tst, p), "ap_prueba": average_precision_score(y_tst, p), "p": p}
    print(f"{nombre}: AUC CV {auc_cv.mean():.3f} ± {auc_cv.std():.3f} | AUC prueba {resultados[nombre]['auc_prueba']:.3f}"
          f" | AP prueba {resultados[nombre]['ap_prueba']:.3f}")

# Elegimos el más simple si la diferencia de AUC en CV es menor a 0,01
log, gb = resultados["Regresión logística"], resultados["Gradient boosting"]
elegido = "Regresión logística" if log["auc_cv"] >= gb["auc_cv"] - 0.01 else "Gradient boosting"
p = resultados[elegido]["p"]
print(f"Modelo elegido: {elegido}")

# 4. Curva de ganancia acumulada ----------------------------------------------
orden = np.argsort(-p)
y_ord = y_tst.to_numpy()[orden]
frac = np.arange(1, len(y_ord) + 1) / len(y_ord)
captura = np.cumsum(y_ord) / y_ord.sum()
k20 = int(round(0.2 * len(y_ord)))
captura20 = captura[k20 - 1]
fig, ax = plt.subplots(figsize=(6.5, 4))
ax.plot(frac * 100, captura * 100, color=estilo.AZUL, lw=2, label=f"Modelo ({elegido.lower()})")
ax.plot([0, 100], [0, 100], color=estilo.TEXTO_2, lw=1, ls="--", label="Llamar al azar")
ax.scatter([20], [captura20 * 100], color=estilo.AZUL, s=40, zorder=3, edgecolor="white", linewidth=1.5)
ax.annotate(f"Llamando al 20% con mayor riesgo\nse encuentra al {captura20:.0%} de los que se van",
            (20, captura20 * 100), xytext=(2, 86), fontsize=9,
            arrowprops=dict(arrowstyle="-", color=estilo.TEXTO_2, lw=0.8))
ax.set(xlabel="% de clientes contactados (de mayor a menor riesgo)", ylabel="% de fugas detectadas",
       title="El modelo encuentra a los que se van mucho antes que el azar", xlim=(0, 100), ylim=(0, 102))
ax.legend(loc="lower right")
fig.savefig(FIG / "curva_ganancia.png")
plt.close(fig)

# 5. Campaña de retención: ¿a cuántos llamar? -------------------------------
cargo = X_tst["MonthlyCharges"].to_numpy()[orden]
valor_retenido = y_ord * EXITO_OFERTA * cargo * MESES_VALOR
costo = COSTO_CONTACTO + DESCUENTO_MESES * cargo          # el descuento lo recibe todo contactado
utilidad = np.cumsum(valor_retenido - costo)
k_opt = int(np.argmax(utilidad)) + 1
escala = len(df) / len(y_tst)                                # llevar de la muestra de prueba a la cartera total
fig, ax = plt.subplots(figsize=(6.5, 4))
ax.plot(frac * 100, utilidad * escala / 1000, color=estilo.AZUL, lw=2)
ax.axhline(0, color=estilo.TEXTO_2, lw=1)
ax.scatter([frac[k_opt - 1] * 100], [utilidad[k_opt - 1] * escala / 1000], color=estilo.NARANJA, s=45, zorder=3,
           edgecolor="white", linewidth=1.5)
ax.annotate(f"Óptimo: llamar al {frac[k_opt-1]:.0%} con mayor riesgo\nutilidad ≈ USD {utilidad[k_opt-1]*escala/1000:,.0f} mil",
            (frac[k_opt - 1] * 100, utilidad[k_opt - 1] * escala / 1000), xytext=(52, utilidad[k_opt - 1] * escala / 1000 * 0.9),
            fontsize=9, arrowprops=dict(arrowstyle="-", color=estilo.TEXTO_2, lw=0.8))
ax.set(xlabel="% de clientes contactados (de mayor a menor riesgo)", ylabel="Utilidad estimada (miles USD)",
       title="Llamar a todos destruye valor; llamar a los correctos lo crea")
fig.savefig(FIG / "utilidad_campana.png")
plt.close(fig)

# 6. ¿Qué explica la fuga? (importancia por permutación en datos de prueba) --
imp = permutation_importance(modelos[elegido], X_tst, y_tst, scoring="roc_auc", n_repeats=10,
                             random_state=SEMILLA)
importancia = pd.Series(imp.importances_mean, index=X_tst.columns).sort_values(ascending=True).tail(8)
etiquetas = {"Contract": "Tipo de contrato", "tenure": "Antigüedad", "InternetService": "Servicio de internet",
             "MonthlyCharges": "Cargo mensual", "TotalCharges": "Total facturado", "PaymentMethod": "Medio de pago",
             "OnlineSecurity": "Seguridad en línea", "TechSupport": "Soporte técnico", "PaperlessBilling": "Boleta digital",
             "StreamingMovies": "Streaming películas", "StreamingTV": "Streaming TV", "MultipleLines": "Líneas múltiples",
             "OnlineBackup": "Respaldo en línea", "DeviceProtection": "Protección de equipo", "SeniorCitizen": "Adulto mayor",
             "Dependents": "Tiene dependientes", "Partner": "Tiene pareja", "PhoneService": "Telefonía", "gender": "Género"}
fig, ax = plt.subplots(figsize=(6.5, 3.8))
ax.barh([etiquetas.get(i, i) for i in importancia.index], importancia.values, color=estilo.AZUL, height=0.6)
ax.set(xlabel="Caída del AUC al desordenar la variable", title="La antigüedad y el contrato son lo que más predice la fuga")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "importancia_variables.png")
plt.close(fig)

resumen = {
    "clientes": int(len(df)), "tasa_fuga": round(float(y.mean()), 3),
    "modelo_elegido": elegido,
    "auc_cv": {k: round(float(v["auc_cv"]), 3) for k, v in resultados.items()},
    "auc_prueba": {k: round(float(v["auc_prueba"]), 3) for k, v in resultados.items()},
    "captura_top20": round(float(captura20), 3),
    "pct_optimo_contactar": round(float(frac[k_opt - 1]), 3),
    "utilidad_optima_cartera_usd": round(float(utilidad[k_opt - 1] * escala)),
    "utilidad_si_se_llama_a_todos_usd": round(float(utilidad[-1] * escala)),
    "fuga_mes_a_mes": round(float(y[df["Contract"] == "Month-to-month"].mean()), 3),
    "fuga_dos_anos": round(float(y[df["Contract"] == "Two year"].mean()), 3),
    "importancia_top": {etiquetas.get(k, k): round(float(v), 4) for k, v in importancia.sort_values(ascending=False).items()},
}
(AQUI / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(resumen, indent=2, ensure_ascii=False))
