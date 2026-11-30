"""Herramientas que el agente puede usar. Son funciones de pandas acotadas:
el modelo de IA elige cuál llamar y con qué parámetros, pero nunca ejecuta código libre.
Así los números siempre salen de los datos y no de la "memoria" del modelo.
"""
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
import pandas as pd  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import datos  # noqa: E402
import estilo  # noqa: E402  (estilo común del portafolio)

FIGURAS = AQUI / "figuras"
DIMENSIONES = ["pais", "mes", "producto", "dia_semana", "hora"]
METRICAS = ["ventas_netas", "pedidos", "clientes", "unidades", "ticket_promedio"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

_VENTAS: pd.DataFrame | None = None


def _ventas() -> pd.DataFrame:
    global _VENTAS
    if _VENTAS is None:
        _VENTAS = datos.cargar()
    return _VENTAS


def _fecha(valor, nombre: str) -> pd.Timestamp:
    texto = str(valor).strip()[:10]
    try:
        return pd.to_datetime(texto, format="%Y-%m-%d")
    except ValueError as e:
        raise ValueError(f"{nombre} debe tener formato AAAA-MM-DD (recibí {valor!r})") from e


def _pais(valor) -> str:
    paises = {p.lower(): p for p in _ventas()["pais"].unique()}
    canonico = paises.get(str(valor).strip().lower())
    if canonico is None:
        raise ValueError(f"país desconocido: {valor!r}. Revisa la lista de países en info_datos")
    return canonico


def _top(valor) -> int:
    return max(1, min(int(valor), 100))


def _orden(valor) -> bool:
    if valor not in ("asc", "desc"):
        raise ValueError("orden debe ser 'asc' o 'desc'")
    return valor == "asc"


def _filtrar(desde=None, hasta=None, pais=None) -> pd.DataFrame:
    df = _ventas()
    if desde and hasta and _fecha(desde, "desde") > _fecha(hasta, "hasta"):
        raise ValueError("desde no puede ser posterior a hasta")
    if desde:
        df = df[df["fecha"] >= _fecha(desde, "desde")]
    if hasta:
        df = df[df["fecha"] < _fecha(hasta, "hasta") + pd.Timedelta(days=1)]
    if pais:
        df = df[df["pais"] == _pais(pais)]
    if df.empty:
        raise ValueError("no hay ventas con esos filtros; revisa el rango de fechas en info_datos")
    return df


def _clave(df: pd.DataFrame, dimension: str) -> pd.Series:
    if dimension == "mes":
        return df["fecha"].dt.strftime("%Y-%m")
    if dimension == "dia_semana":
        return df["fecha"].dt.dayofweek.map(dict(enumerate(DIAS)))
    if dimension == "hora":
        return df["fecha"].dt.hour
    return df[dimension]


def _metricas(df: pd.DataFrame) -> dict:
    ventas_validas = df[~df["devolucion"]]
    pedidos = ventas_validas["factura"].nunique()
    neto = float(df["monto"].sum())
    return {
        "ventas_netas": round(neto, 2),
        "pedidos": int(pedidos),
        "clientes": int(ventas_validas["cliente"].nunique()),
        "unidades": int(df["cantidad"].sum()),
        "ticket_promedio": round(neto / pedidos, 2) if pedidos else 0.0,
    }


def _tabla(df: pd.DataFrame, dimension: str, metrica: str) -> pd.Series:
    """Métrica por grupo, vectorizada."""
    if dimension not in DIMENSIONES:
        raise ValueError(f"dimension debe ser una de {DIMENSIONES}")
    if metrica not in METRICAS:
        raise ValueError(f"metrica debe ser una de {METRICAS}")
    clave = _clave(df, dimension)
    validas = ~df["devolucion"]
    neto = df.groupby(clave)["monto"].sum()
    pedidos = df[validas].groupby(clave[validas])["factura"].nunique().reindex(neto.index, fill_value=0)
    if metrica == "ventas_netas":
        return neto.astype(float)
    if metrica == "pedidos":
        return pedidos.astype(float)
    if metrica == "clientes":
        clientes = df[validas].groupby(clave[validas])["cliente"].nunique()
        return clientes.reindex(neto.index, fill_value=0).astype(float)
    if metrica == "unidades":
        return df.groupby(clave)["cantidad"].sum().astype(float)
    return (neto / pedidos.where(pedidos > 0)).fillna(0.0)


# ---------------------------------------------------------------- herramientas
def info_datos() -> dict:
    """Describe el conjunto de datos: rango de fechas, países y definiciones."""
    df = _ventas()
    return {
        "fuente": "Online Retail (UCI), tienda online mayorista de regalos del Reino Unido",
        "moneda": "libras esterlinas (£)",
        "desde": f"{df['fecha'].min():%Y-%m-%d}",
        "hasta": f"{df['fecha'].max():%Y-%m-%d}",
        "paises": sorted(df["pais"].unique().tolist()),
        "dimensiones": DIMENSIONES,
        "metricas": {
            "ventas_netas": "ventas menos devoluciones, en £",
            "pedidos": "facturas de venta distintas",
            "clientes": "clientes con ID que compraron",
            "unidades": "unidades netas vendidas",
            "ticket_promedio": "ventas netas / pedidos",
        },
        "totales": _metricas(df),
    }


def total(desde: str | None = None, hasta: str | None = None, pais: str | None = None) -> dict:
    """Totales de todas las métricas para un período y, opcionalmente, un país."""
    return {"desde": desde, "hasta": hasta, "pais": pais, **_metricas(_filtrar(desde, hasta, pais))}


def ranking(dimension: str, metrica: str = "ventas_netas", desde: str | None = None,
            hasta: str | None = None, pais: str | None = None, top: int | None = None,
            orden: str | None = None) -> dict:
    """Ranking de una métrica por dimensión (país, mes, producto, día de la semana u hora).
    Para mes u hora, sin top ni orden, devuelve la serie completa en orden cronológico."""
    serie = _tabla(_filtrar(desde, hasta, pais), dimension, metrica)
    if dimension in ("mes", "hora") and top is None and orden is None:
        serie = serie.sort_index()
    else:
        serie = serie.sort_values(ascending=_orden(orden or "desc")).head(_top(top or 10))
    return {"dimension": dimension, "metrica": metrica,
            "filas": [{"valor": str(k), metrica: round(float(v), 2)} for k, v in serie.items()]}


def comparar_periodos(desde_a: str, hasta_a: str, desde_b: str, hasta_b: str,
                      dimension: str | None = None, metrica: str = "ventas_netas",
                      pais: str | None = None, top: int = 10, orden: str = "desc") -> dict:
    """Compara el período B contra el período A (variación absoluta y %), en total o por dimensión.
    Con orden='desc' muestra las mayores subidas; con orden='asc', las mayores caídas."""
    a, b = _filtrar(desde_a, hasta_a, pais), _filtrar(desde_b, hasta_b, pais)
    if not dimension:
        ma, mb = _metricas(a), _metricas(b)
        return {"periodo_a": ma, "periodo_b": mb,
                "variacion_pct": {k: (round((mb[k] / ma[k] - 1) * 100, 1) if ma[k] else None) for k in ma}}
    sa, sb = _tabla(a, dimension, metrica), _tabla(b, dimension, metrica)
    t = pd.DataFrame({"a": sa, "b": sb}).fillna(0)
    t["variacion"] = t["b"] - t["a"]
    t["variacion_pct"] = (t["b"] / t["a"].where(t["a"] != 0) - 1) * 100
    t = t.sort_values("variacion", ascending=_orden(orden)).head(_top(top))
    return {"dimension": dimension, "metrica": metrica, "orden": orden,
            "filas": [{"valor": str(k), "a": round(r.a, 2), "b": round(r.b, 2),
                       "variacion": round(r.variacion, 2),
                       "variacion_pct": None if pd.isna(r.variacion_pct) else round(r.variacion_pct, 1)}
                      for k, r in t.iterrows()]}


def graficar(dimension: str, metrica: str = "ventas_netas", desde: str | None = None,
             hasta: str | None = None, pais: str | None = None, top: int | None = None,
             titulo: str | None = None) -> dict:
    """Guarda un gráfico (línea para mes u hora, barras para el resto) y devuelve la ruta."""
    estilo.aplicar()
    if dimension not in ("mes", "hora") and top is None:
        top = 10
    filas = ranking(dimension, metrica, desde, hasta, pais, top)["filas"]
    if dimension in ("mes", "hora"):
        filas = sorted(filas, key=lambda f: f["valor"] if dimension == "mes" else int(f["valor"]))
    etiquetas = [f["valor"] for f in filas]
    valores = [f[metrica] for f in filas]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    formato = FuncFormatter(lambda v, _: f"{v / 1e6:.1f} M" if abs(v) >= 1e6 else f"{v:,.0f}")
    if dimension in ("mes", "hora"):
        ax.plot(etiquetas, valores, color=estilo.AZUL, marker="o", linewidth=2)
        ax.tick_params(axis="x", rotation=45)
        ax.yaxis.set_major_formatter(formato)
    else:
        ax.barh(etiquetas[::-1], valores[::-1], color=estilo.AZUL)
        ax.xaxis.set_major_formatter(formato)
    ax.set_title(titulo or f"{metrica.replace('_', ' ')} por {dimension.replace('_', ' ')}")
    FIGURAS.mkdir(exist_ok=True)
    sufijo = "_" + re.sub(r"\W+", "_", _pais(pais)) if pais else ""
    ruta = FIGURAS / f"{metrica}_por_{dimension}{sufijo}.png"
    fig.savefig(ruta)
    plt.close(fig)
    return {"grafico": str(ruta.relative_to(FIGURAS.parent)), "puntos": len(filas)}


FUNCIONES = {f.__name__: f for f in (info_datos, total, ranking, comparar_periodos, graficar)}

_FECHA = {"type": "string", "description": "Fecha AAAA-MM-DD (inclusive)"}
_DIM = {"type": "string", "enum": DIMENSIONES}
_MET = {"type": "string", "enum": METRICAS}
_PAIS = {"type": "string", "description": "País en inglés, tal como aparece en info_datos (ej. 'France')"}
_TOP = {"type": "integer", "description": "Cantidad de filas a devolver"}


def _esquema(nombre: str, descripcion: str, props: dict, requeridos: list[str]) -> dict:
    return {"type": "function", "function": {
        "name": nombre, "description": descripcion,
        "parameters": {"type": "object", "properties": props, "required": requeridos}}}


ESQUEMAS = [
    _esquema("info_datos", info_datos.__doc__, {}, []),
    _esquema("total", total.__doc__, {"desde": _FECHA, "hasta": _FECHA, "pais": _PAIS}, []),
    _esquema("ranking", ranking.__doc__,
             {"dimension": _DIM, "metrica": _MET, "desde": _FECHA, "hasta": _FECHA, "pais": _PAIS,
              "top": _TOP, "orden": {"type": "string", "enum": ["desc", "asc"]}}, ["dimension"]),
    _esquema("comparar_periodos", comparar_periodos.__doc__,
             {"desde_a": _FECHA, "hasta_a": _FECHA, "desde_b": _FECHA, "hasta_b": _FECHA,
              "dimension": _DIM, "metrica": _MET, "pais": _PAIS, "top": _TOP,
              "orden": {"type": "string", "enum": ["desc", "asc"]}},
             ["desde_a", "hasta_a", "desde_b", "hasta_b"]),
    _esquema("graficar", graficar.__doc__,
             {"dimension": _DIM, "metrica": _MET, "desde": _FECHA, "hasta": _FECHA, "pais": _PAIS,
              "top": _TOP, "titulo": {"type": "string"}}, ["dimension"]),
]


def ejecutar(nombre: str, argumentos: dict | None) -> str:
    """Ejecuta una herramienta y devuelve JSON. Los errores vuelven al modelo como texto."""
    if nombre not in FUNCIONES:
        return json.dumps({"error": f"herramienta desconocida: {nombre}"})
    try:
        limpios = {k: v for k, v in (argumentos or {}).items() if v not in (None, "")}
        return json.dumps(FUNCIONES[nombre](**limpios), ensure_ascii=False, default=str)
    except Exception as e:  # noqa: BLE001 - el error vuelve al modelo para que corrija
        return json.dumps({"error": f"{e.__class__.__name__}: {e}"}, ensure_ascii=False)
