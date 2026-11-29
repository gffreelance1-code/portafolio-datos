"""
¿Cuánto vale cada atributo de un diamante?
Regresión hedónica de precios con inferencia (errores estándar robustos HC1).

Ejecutar desde la raíz del repositorio:
    python 01-precios-diamantes-estadistica/analisis.py
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import estilo  # noqa: E402

estilo.aplicar()
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
SEMILLA = 42

# 1. Datos ------------------------------------------------------------------
df = pd.read_csv(AQUI / "datos" / "diamonds.csv")
n_inicial = len(df)
# Dimensiones físicas en cero son errores de registro
df = df[(df[["x", "y", "z"]] > 0).all(axis=1)].copy()
df = df.drop_duplicates()
print(f"Filas: {n_inicial:,} -> {len(df):,} tras limpiar dimensiones en cero y duplicados")

orden = {
    "cut": ["Fair", "Good", "Very Good", "Premium", "Ideal"],
    "color": ["J", "I", "H", "G", "F", "E", "D"],          # J = peor, D = mejor
    "clarity": ["I1", "SI2", "SI1", "VS2", "VS1", "VVS2", "VVS1", "IF"],
}

# 2. Modelo: log(precio) = b0 + b1 log(quilates) + atributos -----------------
def matriz(d):
    X = pd.DataFrame({"const": 1.0, "log_quilates": np.log(d["carat"])}, index=d.index)
    for var, niveles in orden.items():
        for nivel in niveles[1:]:                         # primer nivel = base
            X[f"{var}={nivel}"] = (d[var] == nivel).astype(float)
    return X

rng = np.random.default_rng(SEMILLA)
prueba = rng.random(len(df)) < 0.2
ent, tst = df[~prueba], df[prueba]
X, y = matriz(ent), np.log(ent["price"].to_numpy())
Xn = X.to_numpy()
XtX_inv = np.linalg.inv(Xn.T @ Xn)
beta = XtX_inv @ Xn.T @ y
resid = y - Xn @ beta
n, k = Xn.shape
# Errores estándar robustos a heterocedasticidad (HC1)
meat = (Xn * resid[:, None] ** 2).T @ Xn
cov = XtX_inv @ meat @ XtX_inv * n / (n - k)
se = np.sqrt(np.diag(cov))
t = stats.t.ppf(0.975, n - k)
r2 = 1 - resid.var() / y.var()

Xt = matriz(tst).to_numpy()
pred_tst = np.exp(Xt @ beta) * np.exp(resid.var() / 2)   # corrección por log
mape = np.mean(np.abs(pred_tst - tst["price"]) / tst["price"])
r2_tst = 1 - np.sum((np.log(tst["price"].to_numpy()) - Xt @ beta) ** 2) / np.sum(
    (np.log(tst["price"]) - np.log(tst["price"]).mean()) ** 2)

res = pd.DataFrame({"coef": beta, "ee_robusto": se,
                    "ic_bajo": beta - t * se, "ic_alto": beta + t * se}, index=X.columns)
res["efecto_pct"] = (np.exp(res["coef"]) - 1) * 100
res["efecto_pct_bajo"] = (np.exp(res["ic_bajo"]) - 1) * 100
res["efecto_pct_alto"] = (np.exp(res["ic_alto"]) - 1) * 100
res.round(4).to_csv(AQUI / "resultados_modelo.csv")

print(f"R² entrenamiento: {r2:.3f} | R² prueba (log): {r2_tst:.3f} | MAPE prueba: {mape:.1%}")
print(f"Elasticidad precio-quilates: {beta[1]:.3f} (IC95% {res.loc['log_quilates','ic_bajo']:.3f}–{res.loc['log_quilates','ic_alto']:.3f})")

# 3. Figuras ------------------------------------------------------------------
# 3a. Precio vs quilates (escala log-log)
fig, ax = plt.subplots(figsize=(7, 4.2))
hb = ax.hexbin(df["carat"], df["price"], gridsize=55, xscale="log", yscale="log",
               mincnt=1, cmap="Blues", linewidths=0)
xs = np.linspace(df["carat"].min(), 2.5, 200)
base = beta[0] + beta[1] * np.log(xs)
ax.plot(xs, np.exp(base + np.median(Xn[:, 2:] @ beta[2:])), color=estilo.NARANJA, lw=2,
        label="Ajuste del modelo (diamante típico)")
ax.set(xlabel="Quilates (escala log)", ylabel="Precio USD (escala log)",
       title=f"El precio crece {beta[1]:.2f}% por cada 1% más de quilates")
ax.legend(loc="lower right")
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
for eje, marcas, fmt in [(ax.xaxis, [0.25, 0.5, 1, 2, 4], lambda v, _: f"{v:g}"),
                         (ax.yaxis, [500, 1000, 2000, 5000, 10000, 20000], lambda v, _: f"{v:,.0f}")]:
    eje.set_major_locator(FixedLocator(marcas)); eje.set_minor_locator(NullLocator())
    eje.set_major_formatter(FuncFormatter(fmt))
ax.text(0.02, 0.97, "Los precios del dataset llegan hasta USD 18.823", transform=ax.transAxes,
        va="top", fontsize=8.5, color=estilo.TEXTO_2)
fig.colorbar(hb, ax=ax, label="N° de diamantes")
fig.savefig(FIG / "precio_vs_quilates.png")
plt.close(fig)

# 3b. Prima de precio por atributo, manteniendo todo lo demás constante
fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharey=False)
titulos = {"cut": "Corte (base: Fair)", "color": "Color (base: J)", "clarity": "Pureza (base: I1)"}
for ax, (var, niveles) in zip(axes, orden.items()):
    filas = [f"{var}={n}" for n in niveles[1:]]
    sub = res.loc[filas]
    ypos = np.arange(len(filas))
    ax.errorbar(sub["efecto_pct"], ypos,
                xerr=[sub["efecto_pct"] - sub["efecto_pct_bajo"], sub["efecto_pct_alto"] - sub["efecto_pct"]],
                fmt="o", color=estilo.AZUL, ms=6, capsize=0, lw=2)
    ax.set_yticks(ypos, niveles[1:])
    ax.axvline(0, color=estilo.TEXTO_2, lw=1)
    ax.set_title(titulos[var])
    ax.set_xlabel("Prima de precio (%)")
fig.suptitle("Cuánto más vale cada atributo, a igual tamaño (IC 95%)", x=0.01, ha="left",
             fontweight="bold")
fig.tight_layout()
fig.savefig(FIG / "primas_por_atributo.png")
plt.close(fig)

# 3c. Diagnóstico de residuos
fig, ax = plt.subplots(figsize=(6, 3.6))
ax.hist(resid, bins=80, color=estilo.AZUL)
ax.set(title="Residuos del modelo (log precio): centrados y simétricos",
       xlabel="Residuo", ylabel="Frecuencia")
fig.savefig(FIG / "residuos.png")
plt.close(fig)

resumen = {
    "n_modelo": int(n), "n_prueba": int(len(tst)), "r2_entrenamiento": round(float(r2), 3),
    "r2_prueba_log": round(float(r2_tst), 3), "mape_prueba": round(float(mape), 3),
    "elasticidad": round(float(beta[1]), 3),
    "prima_IF_vs_I1_pct": round(float(res.loc["clarity=IF", "efecto_pct"]), 1),
    "prima_D_vs_J_pct": round(float(res.loc["color=D", "efecto_pct"]), 1),
    "prima_Ideal_vs_Fair_pct": round(float(res.loc["cut=Ideal", "efecto_pct"]), 1),
}
pd.Series(resumen).to_json(AQUI / "resumen.json", indent=2)
print(resumen)
