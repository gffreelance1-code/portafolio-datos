"""
Ejecuta las consultas SQL de `consultas/` sobre la base Chinook (SQLite),
guarda cada resultado en `resultados/` y genera las figuras del informe.

Ejecutar desde la raíz del repositorio:
    python 05-sql-tienda-musica/ejecutar.py
"""
from pathlib import Path
import sqlite3
import sys

import matplotlib.pyplot as plt
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import estilo  # noqa: E402

estilo.aplicar()
FIG, RES = AQUI / "figuras", AQUI / "resultados"
FIG.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)

con = sqlite3.connect(f"file:{AQUI / 'datos' / 'chinook.sqlite'}?mode=ro", uri=True)   # solo lectura
res = {}
for archivo in sorted((AQUI / "consultas").glob("*.sql")):
    df = pd.read_sql_query(archivo.read_text(encoding="utf-8"), con)
    df.to_csv(RES / f"{archivo.stem}.csv", index=False)
    res[archivo.stem] = df
    print(f"{archivo.name}: {len(df)} filas")
con.close()

# Informe en Markdown con las tablas (sin el detalle por cliente del RFM)
with open(RES / "informe.md", "w", encoding="utf-8") as f:
    f.write("# Resultados de las consultas\n\nGenerado por `ejecutar.py`.\n\n")
    for nombre, df in res.items():
        if nombre == "05_segmentacion_rfm":
            seg = df.groupby("segmento").agg(clientes=("CustomerId", "count"), ventas=("monto", "sum"),
                                             recencia_mediana=("recencia_dias", "median")).reset_index()
            seg["ventas_pct"] = (100 * seg["ventas"] / seg["ventas"].sum()).round(1)
            f.write(f"## {nombre} (resumen por segmento)\n\n{seg.to_markdown(index=False)}\n\n")
        else:
            f.write(f"## {nombre}\n\n{df.to_markdown(index=False)}\n\n")

# Figura 1: Pareto de géneros
g = res["03_generos_pareto"].head(10).iloc[::-1]
fig, ax = plt.subplots(figsize=(7, 4))
ax.barh(g["genero"], g["ventas"], color=estilo.AZUL, height=0.6)
for y, (v, p) in enumerate(zip(g["ventas"], g["participacion_pct"])):
    ax.text(v + 8, y, f"{p:.0f}%", va="center", fontsize=9)
top3 = res["03_generos_pareto"]["acumulado_pct"].iloc[2]
ax.set(xlabel="Ventas (USD)", title=f"3 géneros concentran el {top3:.0f}% de las ventas")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "generos_pareto.png")
plt.close(fig)

# Figura 2: segmentos RFM
rfm = res["05_segmentacion_rfm"]
orden = ["Campeones", "En riesgo (valiosos que se enfrían)", "Prometedores", "Dormidos"]
seg = rfm.groupby("segmento").agg(clientes=("CustomerId", "count"), ventas=("monto", "sum")).reindex(orden)
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, col, titulo in [(axes[0], "clientes", "Clientes"), (axes[1], "ventas", "Ventas (USD)")]:
    ax.barh(seg.index[::-1], seg[col][::-1], color=estilo.AZUL, height=0.6)
    ax.set_title(titulo)
    ax.grid(axis="y", visible=False)
    for y, v in enumerate(seg[col][::-1]):
        ax.text(v, y, f" {v:,.0f}".replace(",", "."), va="center", fontsize=9)
fig.suptitle("La mitad de las ventas viene de clientes que no compran hace ~10 meses", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
fig.savefig(FIG / "segmentos_rfm.png")
plt.close(fig)

print(seg.assign(ventas_pct=(100 * seg["ventas"] / seg["ventas"].sum()).round(1)))
