"""Análisis de canasta de mercado: qué productos se compran juntos.

Lee el Excel original con la misma limpieza que aplica Power Query en el
dashboard y genera datos/pares_productos.csv, que Power BI carga como tabla.
Solo usa la biblioteca estándar de Python.

Métricas por par de productos (A, B):
  - pedidos_juntos: facturas de venta que contienen ambos productos
  - soporte: pedidos_juntos / total de facturas de venta
  - confianza_a_b: de los pedidos con A, qué fracción también lleva B
  - lift: cuántas veces más frecuente es el par que si fueran independientes
"""
import csv
import re
import zipfile
from collections import Counter
from itertools import combinations
from pathlib import Path
from xml.etree.ElementTree import iterparse

CARPETA = Path(__file__).resolve().parent
ENTRADA = CARPETA / "datos" / "online_retail.xlsx"
SALIDA = CARPETA / "datos" / "pares_productos.csv"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
MIN_PEDIDOS_PRODUCTO = 200   # productos presentes en al menos ~1% de las facturas
MIN_PEDIDOS_PAR = 150        # pares con evidencia suficiente
TOP_PARES = 40
MAX_APARICIONES = 2          # cada producto en máximo 2 pares, para mostrar variedad


def filas_excel(ruta: Path):
    """Itera las filas de la primera hoja como tuplas de 8 valores (texto)."""
    z = zipfile.ZipFile(ruta)
    compartidos = []
    with z.open("xl/sharedStrings.xml") as f:
        for _, el in iterparse(f):
            if el.tag == NS + "si":
                compartidos.append("".join(t.text or "" for t in el.iter(NS + "t")))
                el.clear()
    with z.open("xl/worksheets/sheet1.xml") as f:
        for _, el in iterparse(f):
            if el.tag == NS + "row":
                fila = {}
                for c in el.iter(NS + "c"):
                    col = re.match(r"[A-Z]+", c.get("r")).group()
                    v = c.find(NS + "v")
                    val = None if v is None else v.text
                    if c.get("t") == "s" and val is not None:
                        val = compartidos[int(val)]
                    elif c.get("t") == "inlineStr":
                        val = "".join(t.text or "" for t in c.iter(NS + "t"))
                    fila[col] = val
                yield tuple(fila.get(k) for k in "ABCDEFGH")
                el.clear()


def entero_a_texto(valor) -> str:
    """'85123.0' -> '85123': un mismo código puede venir como número o como texto."""
    s = str(valor).strip()
    return s.split(".")[0] if re.fullmatch(r"\d+\.0+", s) else s


def main() -> None:
    filas = filas_excel(ENTRADA)
    next(filas)  # encabezado
    vistas = set()
    canastas: dict[str, set] = {}
    descripciones = Counter()
    for fila in filas:
        if fila in vistas:  # duplicados exactos
            continue
        vistas.add(fila)
        factura, codigo, desc, cantidad, _, precio, _, _ = fila
        factura, codigo = entero_a_texto(factura), entero_a_texto(codigo).upper()
        if precio is None or cantidad is None:
            continue
        if float(precio) <= 0 or factura.startswith("C") or float(cantidad) <= 0:
            continue
        if not (len(codigo) >= 5 and codigo[:5].isdigit()):  # solo productos, no cargos
            continue
        canastas.setdefault(factura, set()).add(codigo)
        if desc and desc.strip():
            descripciones[(codigo, desc.strip())] += 1

    nombre = {}
    for (codigo, desc), _ in sorted(descripciones.items(), key=lambda x: (x[0][0], -x[1])):
        nombre.setdefault(codigo, desc.title())

    n = len(canastas)
    por_producto = Counter(c for cesta in canastas.values() for c in cesta)
    frecuentes = {c for c, k in por_producto.items() if k >= MIN_PEDIDOS_PRODUCTO}
    pares = Counter()
    for cesta in canastas.values():
        pares.update(combinations(sorted(cesta & frecuentes), 2))

    resultado = []
    for (a, b), k in pares.items():
        if k < MIN_PEDIDOS_PAR:
            continue
        lift = (k / n) / ((por_producto[a] / n) * (por_producto[b] / n))
        # A = el producto con más pedidos, para leer la confianza "A → B"
        if por_producto[b] > por_producto[a]:
            a, b = b, a
        resultado.append((nombre.get(a, a), nombre.get(b, b), k, k / n,
                          k / por_producto[a], k / por_producto[b], lift))
    resultado.sort(key=lambda r: (-r[6], -r[2]))
    # Variedad: cada producto aparece como máximo en MAX_APARICIONES pares
    apariciones = Counter()
    seleccion = []
    for r in resultado:
        if apariciones[r[0]] < MAX_APARICIONES and apariciones[r[1]] < MAX_APARICIONES:
            seleccion.append(r)
            apariciones.update((r[0], r[1]))
        if len(seleccion) == TOP_PARES:
            break
    resultado = seleccion

    with open(SALIDA, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["producto_a", "producto_b", "pedidos_juntos", "soporte",
                    "confianza_a_b", "confianza_b_a", "lift"])
        for r in resultado:
            w.writerow([r[0], r[1], r[2], f"{r[3]:.5f}", f"{r[4]:.4f}", f"{r[5]:.4f}", f"{r[6]:.2f}"])

    print(f"Facturas de venta: {n:,} | productos frecuentes: {len(frecuentes)} | "
          f"pares con >= {MIN_PEDIDOS_PAR} pedidos: {sum(1 for k in pares.values() if k >= MIN_PEDIDOS_PAR)}")
    for r in resultado[:5]:
        print(f"  lift {r[6]:5.1f} | {r[2]:4} pedidos | {r[0]}  +  {r[1]}  (confianza {r[5]:.0%})")
    print(f"Guardado: {SALIDA.relative_to(CARPETA)}")


if __name__ == "__main__":
    main()
