"""
Genera dashboard.html: un tablero interactivo y autocontenido (sin dependencias
externas) de viajes de taxi en Nueva York, marzo de 2019.

Ejecutar desde la raíz del repositorio:
    python 02-dashboard-taxis-nyc/construir_dashboard.py
"""
from pathlib import Path
import json

import pandas as pd

AQUI = Path(__file__).resolve().parent

df = pd.read_csv(AQUI / "datos" / "taxis.csv", parse_dates=["pickup", "dropoff"])
n0 = len(df)
df = df[df["pickup"] >= "2019-03-01"].copy()          # 1 viaje del 28-feb fuera del período
df["pickup_borough"] = df["pickup_borough"].fillna("Sin dato")
df["pickup_zone"] = df["pickup_zone"].fillna("Sin dato")
df["payment"] = df["payment"].map({"credit card": "Tarjeta", "cash": "Efectivo"}).fillna("Sin dato")
df["color"] = df["color"].map({"yellow": "Amarillo", "green": "Verde"})
print(f"Viajes: {n0:,} -> {len(df):,}")


def codificar(serie):
    """Codificación por diccionario para que el HTML pese poco."""
    cats = sorted(serie.unique().tolist())
    idx = {c: i for i, c in enumerate(cats)}
    return cats, [idx[v] for v in serie]


datos = {}
for col in ["pickup_borough", "pickup_zone", "payment", "color"]:
    datos[col + "_cats"], datos[col] = codificar(df[col])
datos["dia"] = df["pickup"].dt.day.tolist()
datos["hora"] = df["pickup"].dt.hour.tolist()
datos["dsem"] = df["pickup"].dt.dayofweek.tolist()
for col in ["distance", "fare", "tip", "total"]:
    datos[col] = df[col].round(2).tolist()

plantilla = (AQUI / "plantilla.html").read_text(encoding="utf-8")
html = plantilla.replace("/*__DATOS__*/null", json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
(AQUI / "dashboard.html").write_text(html, encoding="utf-8")
print(f"dashboard.html generado ({len(html) / 1024:.0f} KB)")
