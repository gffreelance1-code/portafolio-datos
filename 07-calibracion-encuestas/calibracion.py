"""
Corregir el sesgo de una encuesta con calibración por raking.

Se usa el censo de adultos de EE.UU. (32.561 personas) como "población conocida".
Se simula una encuesta en línea con sesgo de respuesta (responden más las personas
jóvenes y con más educación) y se compara:
  - la estimación sin ponderar,
  - la estimación calibrada con raking a márgenes conocidos (sexo, edad, educación),
  - el valor real de la población.
Una simulación de Monte Carlo (500 encuestas) mide el sesgo y el error de cada enfoque,
y el bootstrap entrega intervalos de confianza para una encuesta en particular.

Ejecutar desde la raíz del repositorio:
    python 07-calibracion-encuestas/calibracion.py
"""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import estilo  # noqa: E402

estilo.aplicar()
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
rng = np.random.default_rng(42)
N_MUESTRA, N_SIM, N_BOOT = 1500, 500, 300

# 1. Población ------------------------------------------------------------------
pob = pd.read_csv(AQUI / "datos" / "censo_adultos.csv", skipinitialspace=True)
pob["sexo"] = pob["sex"].map({"Male": "Hombre", "Female": "Mujer"})
pob["edad"] = pd.cut(pob["age"], [16, 29, 44, 59, 120], labels=["17–29", "30–44", "45–59", "60+"]).astype(str)
pob["educ"] = pd.cut(pob["education_num"], [0, 8, 9, 12, 16],
                     labels=["Básica incompleta", "Secundaria", "Técnica / incompleta", "Universitaria+"]).astype(str)
pob["ingreso_alto"] = (pob["class"].str.strip() == ">50K").astype(float)
pob["casado"] = pob["marital_status"].str.startswith("Married").astype(float)
pob["horas"] = pob["hours_per_week"].astype(float)
VARIABLES = {"ingreso_alto": "% con ingreso > USD 50 mil", "casado": "% casados",
             "horas": "Horas trabajadas por semana"}
reales = {v: float(pob[v].mean()) for v in VARIABLES}
DIMS = ["sexo", "edad", "educ"]
margenes = {d: pob[d].value_counts(normalize=True) for d in DIMS}     # lo que publica el censo / INE

# 2. Mecanismo de respuesta sesgado (encuesta en línea) -------------------------
p_resp = (np.where(pob["educ"] == "Universitaria+", 3.0, np.where(pob["educ"] == "Básica incompleta", 0.5, 1.0))
          * np.where(pob["edad"] == "60+", 0.5, np.where(pob["edad"] == "17–29", 1.4, 1.0)))
p_resp = p_resp / p_resp.sum()


def raking(m, dims, margenes, iteraciones=50, recorte=5.0):
    """Ajuste proporcional iterativo; recorta pesos a [1/recorte, recorte] veces la media."""
    w = np.ones(len(m))
    codigos = {d: m[d].to_numpy() for d in dims}
    for _ in range(iteraciones):
        for d in dims:
            total = w.sum()
            for cat, prop in margenes[d].items():
                sel = codigos[d] == cat
                if sel.any():
                    w[sel] *= prop * total / w[sel].sum()
        w = np.clip(w, w.mean() / recorte, w.mean() * recorte)
    return w / w.mean()


def estimar(m, w):
    return {v: float(np.average(m[v], weights=w)) for v in VARIABLES}


# 3. Una encuesta concreta: estimaciones con IC bootstrap -----------------------
idx = rng.choice(len(pob), size=N_MUESTRA, replace=False, p=p_resp)
muestra = pob.iloc[idx].reset_index(drop=True)
w = raking(muestra, DIMS, margenes)
deff = 1 + (w.std() / w.mean()) ** 2                 # efecto de diseño de Kish por ponderación
n_efectivo = N_MUESTRA / deff
boot_sin, boot_con = {v: [] for v in VARIABLES}, {v: [] for v in VARIABLES}
for _ in range(N_BOOT):
    b = muestra.iloc[rng.integers(0, N_MUESTRA, N_MUESTRA)].reset_index(drop=True)
    wb = raking(b, DIMS, margenes)                   # se recalibra en cada réplica
    for v in VARIABLES:
        boot_sin[v].append(b[v].mean())
        boot_con[v].append(np.average(b[v], weights=wb))
una = []
for v, nombre in VARIABLES.items():
    una.append({"indicador": nombre, "real": reales[v],
                "sin_ponderar": muestra[v].mean(), "ic_sin": np.percentile(boot_sin[v], [2.5, 97.5]),
                "calibrada": np.average(muestra[v], weights=w), "ic_con": np.percentile(boot_con[v], [2.5, 97.5])})

# 4. Monte Carlo: ¿funciona siempre o fue suerte? -------------------------------
sim = {"sin": {v: [] for v in VARIABLES}, "con": {v: [] for v in VARIABLES}}
for _ in range(N_SIM):
    m = pob.iloc[rng.choice(len(pob), size=N_MUESTRA, replace=False, p=p_resp)].reset_index(drop=True)
    ws = raking(m, DIMS, margenes)
    for v in VARIABLES:
        sim["sin"][v].append(m[v].mean())
        sim["con"][v].append(np.average(m[v], weights=ws))
mc = []
for v, nombre in VARIABLES.items():
    fila = {"indicador": nombre, "real": round(reales[v], 4)}
    for k, etiqueta in [("sin", "sin_ponderar"), ("con", "calibrada")]:
        x = np.array(sim[k][v])
        fila[f"sesgo_{etiqueta}"] = round(float(x.mean() - reales[v]), 4)
        fila[f"rmse_{etiqueta}"] = round(float(np.sqrt(((x - reales[v]) ** 2).mean())), 4)
    fila["reduccion_error_pct"] = round(100 * (1 - fila["rmse_calibrada"] / fila["rmse_sin_ponderar"]), 1)
    mc.append(fila)
mc = pd.DataFrame(mc)
mc.to_csv(AQUI / "resultados_montecarlo.csv", index=False)
print(mc.to_string(index=False))

# 5. Figuras -----------------------------------------------------------------------
pobl, sinp = margenes["educ"], muestra["educ"].value_counts(normalize=True)
cal = pd.Series(w, index=muestra.index).groupby(muestra["educ"]).sum() / w.sum()
orden = ["Básica incompleta", "Secundaria", "Técnica / incompleta", "Universitaria+"]
fig, ax = plt.subplots(figsize=(7.2, 3.6))
x = np.arange(len(orden))
for j, (serie, color, nombre) in enumerate([(pobl, estilo.TEXTO_2, "Población (censo)"),
                                             (sinp, estilo.NARANJA, "Encuesta sin ponderar"),
                                             (cal, estilo.AZUL, "Encuesta calibrada")]):
    ax.bar(x + (j - 1) * 0.27, serie.reindex(orden) * 100, width=0.25, color=color, label=nombre)
ax.set_xticks(x, orden)
ax.set(ylabel="% de personas", title="La encuesta en línea sobrerrepresenta a los universitarios")
ax.legend()
fig.savefig(FIG / "sesgo_educacion.png")
plt.close(fig)

fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
for ax, v in zip(axes, VARIABLES):
    for k, color, nombre in [("sin", estilo.NARANJA, "Sin ponderar"), ("con", estilo.AZUL, "Calibrada")]:
        ax.hist(np.array(sim[k][v]) * (100 if v != "horas" else 1), bins=30, color=color, alpha=0.65, label=nombre)
    ax.axvline(reales[v] * (100 if v != "horas" else 1), color=estilo.TEXTO, lw=1.5, ls="--", label="Valor real")
    ax.set_title(VARIABLES[v], fontsize=10.5)
    ax.set_yticks([])
axes[0].legend(fontsize=8.5)
fig.suptitle("500 encuestas simuladas: la calibración centra las estimaciones en el valor real",
             x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
fig.savefig(FIG / "montecarlo.png")
plt.close(fig)

resumen = {"poblacion": int(len(pob)), "n_muestra": N_MUESTRA, "simulaciones": N_SIM, "replicas_bootstrap": N_BOOT,
           "deff_kish": round(float(deff), 2), "n_efectivo": int(n_efectivo),
           "una_encuesta": [{"indicador": r["indicador"], "real": round(r["real"], 4),
                             "sin_ponderar": round(float(r["sin_ponderar"]), 4),
                             "ic95_sin": [round(float(a), 4) for a in r["ic_sin"]],
                             "calibrada": round(float(r["calibrada"]), 4),
                             "ic95_calibrada": [round(float(a), 4) for a in r["ic_con"]]} for r in una],
           "montecarlo": mc.to_dict(orient="records")}
(AQUI / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: resumen[k] for k in ["deff_kish", "n_efectivo", "una_encuesta"]}, indent=2, ensure_ascii=False))
