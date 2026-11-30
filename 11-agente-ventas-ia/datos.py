"""Carga y limpieza de los datos de ventas (Online Retail, UCI) para el agente.

Reglas de limpieza (similares a las del caso 09):
- Se eliminan las líneas duplicadas exactas.
- Se excluyen las líneas con precio 0 o negativo.
- Las facturas que empiezan con "C" son devoluciones y quedan con cantidad negativa,
  así que restan de las ventas netas.
- Los códigos que no son productos (envío, comisiones, ajustes, donaciones) se excluyen.

El resultado se guarda en una caché local (`.cache/`), ignorada por Git.
"""
from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).resolve().parent
ORIGEN = CARPETA.parent / "09-dashboard-ventas-ecommerce-powerbi" / "datos" / "online_retail.xlsx"
CACHE = CARPETA / ".cache" / "ventas_limpias.pkl"

CODIGOS_NO_PRODUCTO = {"POST", "DOT", "M", "C2", "D", "S", "BANK CHARGES", "AMAZONFEE",
                       "CRUK", "PADS", "B", "m"}


def _limpiar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates()
    df = df[df["UnitPrice"] > 0]
    df = df[~df["StockCode"].astype(str).isin(CODIGOS_NO_PRODUCTO)]
    factura = df["InvoiceNo"].astype(str)
    devolucion = factura.str.startswith("C")
    # Una devolución debe tener cantidad negativa y una venta, positiva.
    df = df[(devolucion & (df["Quantity"] < 0)) | (~devolucion & (df["Quantity"] > 0))]
    return pd.DataFrame({
        "factura": factura.loc[df.index],
        "devolucion": devolucion.loc[df.index],
        "producto": df["Description"].astype(str).str.strip(),
        "cantidad": df["Quantity"],
        "fecha": df["InvoiceDate"],
        "monto": df["Quantity"] * df["UnitPrice"],
        "cliente": df["CustomerID"],
        "pais": df["Country"].astype(str),
    }).reset_index(drop=True)


def cargar() -> pd.DataFrame:
    """Devuelve las ventas limpias, usando la caché si ya existe."""
    if CACHE.exists():
        return pd.read_pickle(CACHE)
    df = _limpiar(pd.read_excel(ORIGEN))
    CACHE.parent.mkdir(exist_ok=True)
    df.to_pickle(CACHE)
    return df


if __name__ == "__main__":
    ventas = cargar()
    print(f"{len(ventas):,} líneas | {ventas['fecha'].min():%Y-%m-%d} a {ventas['fecha'].max():%Y-%m-%d} "
          f"| ventas netas £{ventas['monto'].sum():,.0f}")
