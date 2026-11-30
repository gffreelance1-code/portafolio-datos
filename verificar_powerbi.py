"""Verificación estructural de los proyectos Power BI (.pbip) del portafolio.

Power BI Desktop no corre en GitHub Actions, así que este script revisa, sin
dependencias externas, que cada proyecto esté bien armado:
  - todos los JSON se pueden leer y las rutas entre archivos existen;
  - cada campo usado en gráficos y filtros existe en el modelo (columna o medida);
  - las relaciones, sortByColumn y las referencias DAX apuntan a objetos reales;
  - los archivos de datos que lee Power Query están en la carpeta datos/.
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parent
errores: list[str] = []
NOMBRE = r"'(?:[^']|'')+'|[^\s'=.]+"  # nombre TMDL: 'entre comillas' o sin espacios


def nombre(s: str) -> str:
    s = s.strip()
    return s[1:-1].replace("''", "'") if s.startswith("'") and s.endswith("'") else s


def leer_json(ruta: Path):
    return json.loads(ruta.read_text(encoding="utf-8"))


def leer_modelo(carpeta: Path):
    """Devuelve columnas y medidas por tabla, sortByColumn, el DAX de las medidas y el texto TMDL."""
    columnas: dict[str, set] = {}
    medidas: dict[str, set] = {}
    orden: list[tuple[str, str]] = []
    dax: list[str] = []
    texto = ""
    for f in sorted((carpeta / "definition").rglob("*.tmdl")):
        t = f.read_text(encoding="utf-8")
        texto += t + "\n"
        tabla, en_medida = None, False
        for linea in t.splitlines():
            if m := re.match(rf"^table ({NOMBRE})\s*$", linea):
                tabla, en_medida = nombre(m.group(1)), False
                columnas.setdefault(tabla, set())
                medidas.setdefault(tabla, set())
                continue
            if not linea.strip():
                continue
            if not linea.startswith("\t"):
                tabla, en_medida = None, False
                continue
            if tabla is None:
                continue
            if m := re.match(rf"^\tmeasure ({NOMBRE})\s*=(.*)$", linea):
                medidas[tabla].add(nombre(m.group(1)))
                dax.append(m.group(2))
                en_medida = True
            elif m := re.match(rf"^\tcolumn ({NOMBRE})", linea):
                columnas[tabla].add(nombre(m.group(1)))
                en_medida = False
            elif linea.startswith("\t\t\t") and en_medida:
                dax.append(linea)  # continuación de una fórmula de varias líneas
            elif re.match(r"^\t[^\t]", linea):
                en_medida = False
            elif m := re.match(r"^\t\tsortByColumn: (.+)$", linea):
                orden.append((tabla, nombre(m.group(1))))
    return columnas, medidas, orden, "\n".join(dax), texto


def limpiar_dax(dax: str) -> str:
    """Quita textos entre comillas y comentarios para no confundirlos con referencias."""
    dax = re.sub(r'"(?:[^"]|"")*"', '""', dax)
    dax = re.sub(r"//[^\n]*|--[^\n]*", "", dax)
    return re.sub(r"/\*.*?\*/", "", dax, flags=re.S)


def campos(obj):
    """Recorre un JSON y entrega cada referencia Column/Measure con Entity."""
    if isinstance(obj, dict):
        for k in ("Column", "Measure"):
            if k in obj and isinstance(obj[k], dict):
                ref = obj[k].get("Expression", {}).get("SourceRef", {})
                if "Entity" in ref:
                    yield k, ref["Entity"], obj[k]["Property"]
        for v in obj.values():
            yield from campos(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from campos(v)


def verificar(pbip: Path) -> None:
    base = pbip.parent
    rep = base / leer_json(pbip)["artifacts"][0]["report"]["path"]
    pbir = leer_json(rep / "definition.pbir")
    sm = (rep / pbir["datasetReference"]["byPath"]["path"]).resolve()
    if not (sm / "definition.pbism").exists():
        errores.append(f"{pbip.name}: no existe el modelo {sm}")
        return
    cols, meds, orden, dax, tmdl = leer_modelo(sm)
    todas_medidas = set().union(*meds.values()) if meds else set()

    # Relaciones y sortByColumn
    for m in re.finditer(rf"^\t(?:from|to)Column: ({NOMBRE})\.(.+)$", tmdl, re.M):
        t, c = nombre(m.group(1)), nombre(m.group(2))
        if c not in cols.get(t, set()):
            errores.append(f"{pbip.name}: relación usa {t}.{c}, que no existe")
    for t, c in orden:
        if c not in cols[t]:
            errores.append(f"{pbip.name}: sortByColumn {t}.{c} no existe")

    # Referencias DAX: Tabla[Columna] y [Medida]
    dax = limpiar_dax(dax)
    ref_tabla = r"('(?:[^']|'')+'|\b[^\W\d]\w*)[ \t]*\[([^\]]+)\]"
    for m in re.finditer(ref_tabla, dax):
        t, c = nombre(m.group(1)), m.group(2)
        if t not in cols:
            errores.append(f"{pbip.name}: DAX usa la tabla {t}, que no existe")
        elif c not in cols[t] and c not in meds[t]:
            errores.append(f"{pbip.name}: DAX usa {t}[{c}], que no existe")
    for m in re.finditer(r"\[([^\]]+)\]", re.sub(ref_tabla, "", dax)):
        if m.group(1).startswith("@") or m.group(1) == "Value":
            continue  # columnas de tablas virtuales (ADDCOLUMNS "@x", GENERATESERIES [Value])
        if m.group(1) not in todas_medidas:
            errores.append(f"{pbip.name}: DAX usa la medida [{m.group(1)}], que no existe")

    # Archivos de datos que lee Power Query
    archivos = set(re.findall(r'CarpetaDatos\s*&\s*"([^"]+)"', tmdl))
    if not archivos:
        errores.append(f"{pbip.name}: ninguna consulta usa el parámetro CarpetaDatos")
    for archivo in archivos:
        if not (base / "datos" / archivo).exists():
            errores.append(f"{pbip.name}: falta datos/{archivo}")

    # Informe: JSON válidos y campos existentes
    visuales = 0
    for f in sorted((rep / "definition").rglob("*.json")):
        try:
            j = leer_json(f)
        except json.JSONDecodeError as e:
            errores.append(f"{f.relative_to(RAIZ)}: JSON inválido ({e})")
            continue
        visuales += f.name == "visual.json"
        for tipo, t, p in campos(j):
            existe = p in (meds.get(t, set()) if tipo == "Measure" else cols.get(t, set()))
            if not existe:
                errores.append(f"{f.relative_to(RAIZ)}: {tipo.lower()} {t}[{p}] no existe en el modelo")
    paginas = leer_json(rep / "definition/pages/pages.json")["pageOrder"]
    for p in paginas:
        if not (rep / "definition/pages" / p / "page.json").exists():
            errores.append(f"{pbip.name}: falta la página {p}")
    print(f"  {pbip.relative_to(RAIZ)}: {len(cols)} tablas, {len(todas_medidas)} medidas, "
          f"{len(paginas)} páginas, {visuales} visuales")


proyectos = sorted(RAIZ.glob("*/*.pbip"))
print(f"Proyectos Power BI encontrados: {len(proyectos)}")
for p in proyectos:
    try:
        verificar(p)
    except (OSError, KeyError, IndexError, json.JSONDecodeError) as e:
        errores.append(f"{p.relative_to(RAIZ)}: no se pudo leer el proyecto ({type(e).__name__}: {e})")
if errores:
    print("\nERRORES:")
    print("\n".join(f"  - {e}" for e in errores))
    sys.exit(1)
print("Todo OK")
