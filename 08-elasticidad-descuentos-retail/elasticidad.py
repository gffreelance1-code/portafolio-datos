"""
Elasticidad precio de la demanda y precio óptimo para un producto de retail.

Datos: ventas semanales (monto y unidades) de un producto en 174 tiendas, 2017-2019.
El precio efectivo (monto / unidades) varía por promociones y descuentos.

Modelo: log(unidades) = b·log(precio) + efecto tienda + efecto semana
  - los efectos fijos de tienda controlan el tamaño de cada local;
  - los efectos fijos de semana controlan estacionalidad y shocks comunes;
  - b es la elasticidad: % de cambio en unidades por 1 % de cambio en precio.
Errores estándar agrupados por tienda + intervalo bootstrap por tienda.

Luego evalúa si los descuentos se pagan (alza de unidades necesaria vs. estimada)
y cómo cambia el margen dentro del rango de precios observado.

Ejecutar desde la raíz del repositorio:
    python 08-elasticidad-descuentos-retail/elasticidad.py
"""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mt

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import estilo  # noqa: E402

estilo.aplicar()
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
RNG = np.random.default_rng(42)
COSTO_RELATIVO = 0.60   # supuesto: costo unitario = 60 % del precio de lista (editable)
N_BOOT = 400

# --- Datos ----------------------------------------------------------------------
d = pd.read_csv(AQUI / "datos" / "price_elasticity.csv")
d.columns = ["semana", "tienda", "monto", "unidades"]
d = d[(d.unidades > 0) & (d.monto > 0)].copy()
d["precio"] = d.monto / d.unidades
# Precios fuera de rango plausible (errores de registro): se excluyen y se informan
lo, hi = d.precio.quantile([0.005, 0.995])
n0 = len(d)
d = d[d.precio.between(lo, hi)]
# Tiendas con una sola observación no aportan variación dentro de la tienda
d = d[d.groupby("tienda").semana.transform("size") >= 3].reset_index(drop=True)
print(f"Observaciones: {len(d)} (excluidas {n0 - len(d)}), tiendas {d.tienda.nunique()}, semanas {d.semana.nunique()}")
precio_lista = float(d.precio.quantile(0.90))  # precio "regular" ≈ percentil 90
costo = COSTO_RELATIVO * precio_lista
print(f"Precio de lista ≈ {precio_lista:.2f}; costo supuesto {costo:.2f}")


def diseno(df):
    T = pd.get_dummies(df.tienda, prefix="t", drop_first=True, dtype=float)
    S = pd.get_dummies(df.semana, prefix="s", drop_first=True, dtype=float)
    X = np.column_stack([np.ones(len(df)), np.log(df.precio.values), T.values, S.values])
    return X, np.log(df.unidades.values)


def ajustar(df):
    X, y = diseno(df)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return beta, X, y


beta, X, y = ajustar(d)
elas = beta[1]
resid = y - X @ beta

# Errores agrupados por tienda (CR1)
XtX_inv = np.linalg.pinv(X.T @ X)
meat = np.zeros((X.shape[1], X.shape[1]))
for _, idx in d.groupby("tienda").indices.items():
    s = X[idx].T @ resid[idx]
    meat += np.outer(s, s)
G, n, k = d.tienda.nunique(), len(d), np.linalg.matrix_rank(X)
V = G / (G - 1) * (n - 1) / (n - k) * XtX_inv @ meat @ XtX_inv
se = float(np.sqrt(V[1, 1]))
r2 = 1 - resid.var() / y.var()

# Modelo ingenuo sin efectos fijos (para mostrar por qué importan los controles)
Xn = np.column_stack([np.ones(n), np.log(d.precio)])
elas_ingenua = float(np.linalg.lstsq(Xn, y, rcond=None)[0][1])

# Bootstrap por tienda
tiendas = d.tienda.unique()
grupos = d.groupby("tienda").indices
boot = []
for _ in range(N_BOOT):
    elegidas = RNG.choice(tiendas, size=len(tiendas), replace=True)
    partes = []
    for j, t in enumerate(elegidas):
        p = d.iloc[grupos[t]].copy()
        p["tienda"] = j            # cada repetición cuenta como tienda distinta
        partes.append(p)
    boot.append(ajustar(pd.concat(partes, ignore_index=True))[0][1])
boot = np.array(boot)
ic = np.percentile(boot, [2.5, 97.5])
print(f"Elasticidad: {elas:.2f} (EE agrupado {se:.2f}; IC bootstrap {ic[0]:.2f} a {ic[1]:.2f}); "
      f"sin controles {elas_ingenua:.2f}; R² {r2:.3f}")

# --- Simulación de descuentos y precio ---------------------------------------------
margen_unit = 1 - COSTO_RELATIVO          # margen sobre precio de lista (40 %)
descuentos = np.array([0.05, 0.10, 0.15, 0.20, 0.25])
# Alza de unidades necesaria para que el descuento no reduzca el margen total:
#   (1 + u) · (m − d) = m   →   u = m / (m − d) − 1
alza_necesaria = margen_unit / (margen_unit - descuentos) - 1
# Alza de unidades que predice el modelo: (1 − d)^elasticidad − 1
alza_modelo = (1 - descuentos) ** elas - 1
alza_boot = (1 - descuentos[None, :]) ** boot[:, None] - 1
alza_ic = np.percentile(alza_boot, [2.5, 97.5], axis=0)
alza_ingenua = (1 - descuentos) ** elas_ingenua - 1
prob_paga = (alza_boot >= alza_necesaria[None, :]).mean(axis=0)
# Elasticidad mínima para que un descuento de 10 % se pague
elas_quiebre_10 = float(np.log(1 + alza_necesaria[1]) / np.log(0.90))

# Margen dentro del rango de precios observado (no se extrapola fuera de él)
q0 = float(np.exp(np.log(d.unidades).mean()))
p_min, p_max = d.precio.quantile([0.05, 0.99])
grilla = np.linspace(max(p_min, costo * 1.02), p_max, 100)  # bajo el costo no hay margen
margen = lambda e: q0 * (grilla / precio_lista) ** e * (grilla - costo)
m_central = margen(elas)
m_boot = np.array([margen(e) for e in boot])
m_banda = np.percentile(m_boot / m_boot.max(axis=1, keepdims=True), [10, 90], axis=0)
m_rel = m_central / m_central.max()
# Con elasticidad constante el óptimo es p* = c · e / (1 + e) (si e < −1)
p_formula = costo * elas / (1 + elas) if elas < -1 else float("inf")

escenarios = pd.DataFrame({
    "descuento": [f"{x:.0%}" for x in descuentos],
    "alza_unidades_necesaria": [f"{x:+.1%}" for x in alza_necesaria],
    "alza_unidades_modelo": [f"{x:+.1%}" for x in alza_modelo],
    "ic95_modelo": [f"{lo:+.1%} a {hi:+.1%}" for lo, hi in alza_ic.T],
    "alza_segun_modelo_sin_controles": [f"{x:+.1%}" for x in alza_ingenua],
    "cambio_margen_total": [f"{(1+u)*(margen_unit-dd)/margen_unit-1:+.1%}" for u, dd in zip(alza_modelo, descuentos)],
    "prob_que_se_pague": [f"{x:.0%}" for x in prob_paga],
})
escenarios.to_csv(AQUI / "escenarios_descuento.csv", index=False)
print(escenarios.to_string(index=False))

# --- Figuras ---------------------------------------------------------------------
# 1) Relación precio-demanda dentro de tienda y semana (residuos parciales, binned)
# Residualizar log precio y log unidades contra efectos fijos (Frisch-Waugh)
FE = np.delete(X, 1, axis=1)
P = FE @ np.linalg.lstsq(FE, np.column_stack([np.log(d.precio), y]), rcond=None)[0]
lp_r = np.log(d.precio).values - P[:, 0]
y_r = y - P[:, 1]
bins = pd.qcut(lp_r, 20, duplicates="drop")
bx = pd.Series(lp_r).groupby(bins, observed=True).mean()
by = pd.Series(y_r).groupby(bins, observed=True).mean()

fig, ax = plt.subplots(figsize=(7.5, 4.6))
ax.scatter(lp_r * 100, y_r * 100, s=8, color=estilo.AZUL, alpha=0.15, lw=0, label="Tienda-semana")
ax.scatter(bx * 100, by * 100, s=46, color=estilo.AZUL, edgecolor="white", lw=1.5, zorder=3,
           label="Promedio por veintil")
xs = np.linspace(lp_r.min(), lp_r.max(), 50)
ax.plot(xs * 100, elas * xs * 100, color=estilo.NARANJA, lw=2, label=f"Elasticidad {elas:.2f}")
ax.set_xlim(-30, 30); ax.set_ylim(-150, 150)
ax.set_xlabel("Precio vs. lo normal de esa tienda y semana (%)")
ax.set_ylabel("Unidades vs. lo normal (%)")
ax.set_title(f"Cuando el precio sube 10 %, las unidades caen ~{-elas*10:.0f} %")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3)
fig.savefig(FIG / "elasticidad.png"); plt.close(fig)

# 2) Alza necesaria vs. alza que entrega el descuento
fig, ax = plt.subplots(figsize=(7.5, 4.6))
x = np.arange(len(descuentos)); w = 0.27
ax.bar(x - w, alza_necesaria * 100, w, color=estilo.TEXTO_2, label="Alza necesaria para no perder margen")
ax.bar(x, alza_modelo * 100, w, color=estilo.AZUL, label="Alza estimada (con controles)",
       yerr=[(alza_modelo - alza_ic[0]) * 100, (alza_ic[1] - alza_modelo) * 100],
       error_kw=dict(ecolor=estilo.TEXTO, lw=1, capsize=3))
ax.bar(x + w, alza_ingenua * 100, w, color=estilo.NARANJA, label="Alza estimada (análisis ingenuo)")
ax.set_xticks(x, [f"−{v:.0%}" for v in descuentos])
ax.set_xlabel("Descuento sobre precio de lista")
ax.set_ylabel("Aumento de unidades (%)")
ax.set_title("Ningún descuento vende lo suficiente para compensar el margen perdido")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2)
fig.savefig(FIG / "descuentos.png"); plt.close(fig)

# 3) Margen relativo dentro del rango de precios observado
fig, ax = plt.subplots(figsize=(7.5, 4.4))
ax.fill_between(grilla, m_banda[0] * 100, m_banda[1] * 100, color=estilo.NARANJA, alpha=0.15, lw=0,
                label="Rango 80 % (bootstrap)")
ax.plot(grilla, m_rel * 100, color=estilo.NARANJA, lw=2, label="Margen bruto estimado")
for pv, txt in [(precio_lista, f"Precio de lista {precio_lista:.2f}"),
                (float(d.precio.median()), f"Precio mediano pagado {d.precio.median():.2f}")]:
    ax.axvline(pv, color=estilo.TEXTO_2, ls="--", lw=1)
    ax.annotate(txt, (pv, 12), xytext=(-5, 0), textcoords="offset points", rotation=90,
                ha="right", va="bottom", fontsize=9, color=estilo.TEXTO_2)
ax.set_ylim(0, 105)
ax.set_xlabel("Precio")
ax.set_ylabel("Margen (% del máximo en el rango)")
ax.set_title("El margen crece con el precio en todo el rango observado")
ax.legend(loc="upper left")
fig.savefig(FIG / "margen_por_precio.png"); plt.close(fig)

resumen = {
    "observaciones": int(n), "tiendas": int(G), "semanas": int(d.semana.nunique()),
    "elasticidad": round(float(elas), 3), "ee_agrupado": round(se, 3),
    "ic95_bootstrap": [round(float(x), 3) for x in ic],
    "prob_elastica": round(float((boot < -1).mean()), 3),
    "elasticidad_sin_controles": round(elas_ingenua, 3), "r2": round(float(r2), 3),
    "precio_lista": round(precio_lista, 2), "precio_mediano": round(float(d.precio.median()), 2),
    "costo_supuesto": round(costo, 2),
    "elasticidad_quiebre_descuento_10": round(elas_quiebre_10, 2),
    "descuento_10_alza_necesaria": round(float(alza_necesaria[1]), 3),
    "descuento_10_alza_modelo": round(float(alza_modelo[1]), 3),
    "descuento_10_prob_se_paga": round(float(prob_paga[1]), 3),
    "precio_optimo_formula": round(float(p_formula), 2),
}
(AQUI / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False))
print(json.dumps(resumen, indent=2, ensure_ascii=False))
