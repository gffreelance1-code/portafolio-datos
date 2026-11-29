"""
Pronóstico de ventas de autos nuevos en Noruega y seguimiento de la transición
a vehículos eléctricos e híbridos.

Compara 3 métodos con validación de origen móvil (backtesting) y pronostica
12 meses con intervalos de predicción empíricos.

Ejecutar desde la raíz del repositorio:
    python 04-pronostico-autos-noruega/pronostico.py
"""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import minimize

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import estilo  # noqa: E402

estilo.aplicar()
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
H = 12                     # horizonte de pronóstico (meses)
N_ORIGENES = 24            # orígenes del backtesting
S = 12                     # estacionalidad mensual

df = pd.read_csv(AQUI / "datos" / "norway_new_car_sales_by_month.csv")
df["fecha"] = pd.to_datetime(dict(year=df["Year"], month=df["Month"], day=1))
df = df.set_index("fecha").asfreq("MS")
y = df["Quantity"].astype(float)
print(f"Serie: {y.index.min():%Y-%m} a {y.index.max():%Y-%m} ({len(y)} meses), sin vacíos: {y.notna().all()}")


# --- Métodos ------------------------------------------------------------------
def naive_estacional(hist, h):
    """Repite el mismo mes del año anterior."""
    return np.array([hist[-S + (i % S)] for i in range(h)])


def regresion_estacional(hist, h):
    """log(ventas) = tendencia lineal + efecto de cada mes (últimos 5 años)."""
    v = np.log(hist[-60:])
    t = np.arange(len(v))
    mes = (np.arange(len(hist))[-60:]) % S
    X = np.column_stack([np.ones_like(t), t] + [(mes == m).astype(float) for m in range(1, S)])
    b, *_ = np.linalg.lstsq(X, v, rcond=None)
    tf = np.arange(len(v), len(v) + h)
    mf = (np.arange(len(hist), len(hist) + h)) % S
    Xf = np.column_stack([np.ones_like(tf), tf] + [(mf == m).astype(float) for m in range(1, S)])
    return np.exp(Xf @ b)


def holt_winters(hist, h):
    """Holt-Winters aditivo sobre log(ventas), parámetros por mínimos cuadrados de 1 paso."""
    v = np.log(hist)

    def correr(p, guardar=False):
        a, b, g = 1 / (1 + np.exp(-np.asarray(p)))          # restringe a (0, 1)
        nivel, tend = v[:S].mean(), (v[S:2 * S].mean() - v[:S].mean()) / S
        est = list(v[:S] - v[:S].mean())
        sse = 0.0
        for i in range(S, len(v)):
            pred = nivel + tend + est[i - S]
            sse += (v[i] - pred) ** 2
            nuevo = a * (v[i] - est[i - S]) + (1 - a) * (nivel + tend)
            tend = b * (nuevo - nivel) + (1 - b) * tend
            est.append(g * (v[i] - nuevo) + (1 - g) * est[i - S])
            nivel = nuevo
        return (nivel, tend, est) if guardar else sse

    p = minimize(correr, x0=[0.0, -2.0, -1.0], method="Nelder-Mead").x
    nivel, tend, est = correr(p, guardar=True)
    n = len(v)
    return np.exp([nivel + (i + 1) * tend + est[n - S + (i % S)] for i in range(h)])


def combinacion(hist, h):
    """Promedio de los tres métodos: combinar pronósticos suele reducir el error."""
    return np.mean([naive_estacional(hist, h), regresion_estacional(hist, h), holt_winters(hist, h)], axis=0)


metodos = {"Naive estacional": naive_estacional, "Regresión estacional": regresion_estacional,
           "Holt-Winters": holt_winters, "Combinación (promedio)": combinacion}

# --- Backtesting de origen móvil --------------------------------------------
valores = y.to_numpy()
errores = {m: [] for m in metodos}
for o in range(len(valores) - N_ORIGENES - H + 1, len(valores) - H + 1):
    real = valores[o:o + H]
    for m, f in metodos.items():
        pred = f(valores[:o], H)
        errores[m].append((real - pred) / real)          # error relativo por horizonte
mape = {m: float(np.mean(np.abs(e))) for m, e in errores.items()}
for m, v in mape.items():
    print(f"MAPE backtesting {m}: {v:.1%}")
mejor = min(mape, key=mape.get)
print(f"Mejor método: {mejor}")

# --- Pronóstico final con intervalos empíricos al 80% ------------------------
pron = metodos[mejor](valores, H)
err = np.array(errores[mejor])                        # (orígenes, horizonte)
q_bajo, q_alto = np.quantile(err, 0.10, axis=0), np.quantile(err, 0.90, axis=0)
fechas_f = pd.date_range(y.index[-1] + pd.offsets.MonthBegin(), periods=H, freq="MS")
# error = (real - pred)/real  =>  real = pred / (1 - error)
lim_bajo, lim_alto = pron / (1 - q_bajo), pron / (1 - q_alto)
tabla = pd.DataFrame({"pronostico": pron.round(), "lim_inferior_80": lim_bajo.round(),
                      "lim_superior_80": lim_alto.round()}, index=fechas_f.strftime("%Y-%m"))
tabla.to_csv(AQUI / "pronostico_12_meses.csv")

fig, ax = plt.subplots(figsize=(8, 4))
hist = y["2012":]
ax.plot(hist.index, hist / 1000, color=estilo.AZUL, lw=2, label="Ventas reales")
ax.fill_between(fechas_f, lim_bajo / 1000, lim_alto / 1000, color=estilo.NARANJA, alpha=0.18, lw=0,
                label="Intervalo de predicción 80%")
ax.plot(fechas_f, pron / 1000, color=estilo.NARANJA, lw=2, label="Pronóstico")
ax.set(ylabel="Autos nuevos vendidos (miles)", title="Se esperan ~%s mil autos nuevos en los próximos 12 meses" %
       f"{pron.sum() / 1000:,.0f}".replace(",", "."))
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3)
fig.savefig(FIG / "pronostico.png")
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.5, 3.6))
for i, m in enumerate(metodos):
    ax.barh(i, mape[m] * 100, color=estilo.AZUL if m == mejor else "#b6d5f8", height=0.55)
    ax.text(mape[m] * 100 + 0.2, i, f"{mape[m]:.1%}".replace(".", ","), va="center", fontsize=9)
ax.set_yticks(range(len(metodos)), list(metodos))
ax.set(xlabel="Error porcentual absoluto medio (24 orígenes × 12 meses)",
       title="Comparación honesta: error al pronosticar meses que el modelo no vio")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "comparacion_metodos.png")
plt.close(fig)

# --- Transición energética ---------------------------------------------------
anual = df.groupby(df.index.year).agg(total=("Quantity", "sum"), electricos=("Quantity_Electric", "sum"),
                                       hibridos=("Quantity_Hybrid", "sum"), diesel=("Quantity_Diesel", "sum"),
                                       co2=("Avg_CO2", "mean"))
anual = anual.loc[2011:2016]                           # años completos con datos de eléctricos
cuota = anual[["electricos", "hibridos", "diesel"]].div(anual["total"], axis=0) * 100
fig, ax = plt.subplots(figsize=(7, 3.8))
for col, color, nombre in [("diesel", estilo.NARANJA, "Diésel"), ("hibridos", estilo.AQUA, "Híbridos"),
                           ("electricos", estilo.AZUL, "Eléctricos")]:
    ax.plot(cuota.index, cuota[col], color=color, lw=2, marker="o", ms=5)
    ax.text(cuota.index[-1] + 0.12, cuota[col].iloc[-1], f"{nombre} {cuota[col].iloc[-1]:.0f}%",
            va="center", fontsize=9, color=estilo.TEXTO)
ax.set(ylabel="% de autos nuevos vendidos", xlim=(2010.7, 2017.4), xticks=range(2011, 2017),
       title="El diésel cae a la mitad y eléctricos más híbridos ya son el 40%")
fig.savefig(FIG / "transicion_energetica.png")
plt.close(fig)

resumen = {"meses": int(len(y)), "mape": {k: round(v, 4) for k, v in mape.items()}, "mejor": mejor,
           "pronostico_12m_total": int(pron.sum()), "ventas_ultimos_12m": int(valores[-12:].sum()),
           "cuota_2011": cuota.iloc[0].round(1).to_dict(), "cuota_2016": cuota.iloc[-1].round(1).to_dict(),
           "co2_2011": round(float(anual["co2"].iloc[0]), 1), "co2_2016": round(float(anual["co2"].iloc[-1]), 1)}
(AQUI / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(resumen, indent=2, ensure_ascii=False))
