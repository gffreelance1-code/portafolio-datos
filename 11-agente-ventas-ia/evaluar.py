"""Evaluación honesta del agente: 10 preguntas cuya respuesta correcta se calcula
directamente con pandas. Se revisa si la respuesta del agente contiene el valor correcto.

    python evaluar.py                     → calcula las respuestas correctas y, si Ollama
                                            está disponible, evalúa al agente
    python evaluar.py --solo-herramientas → solo prueba las herramientas (sin IA)

Escribe los resultados en evaluacion.md.
"""
import re
import sys
import time
import unicodedata
from pathlib import Path

import herramientas as h

AQUI = Path(__file__).resolve().parent
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def _numeros(texto: str) -> list[float]:
    """Extrae números escritos como 1.234.567,8 o 1,234,567.8, con 'mil' o 'millones' opcional."""
    salida = []
    texto = re.sub(r"\d{4}-\d{2}(-\d{2})?", " ", texto.lower())  # fechas fuera
    for bruto, escala in re.findall(r"(\d[\d.,]*\d|\d)\s*(millones|millón|mil\b|mill\.)?", texto):
        s = bruto
        if "," in s and "." in s:
            decimal = "," if s.rfind(",") > s.rfind(".") else "."
            miles = "." if decimal == "," else ","
            s = s.replace(miles, "").replace(decimal, ".")
        elif re.fullmatch(r"[1-9]\d{0,2}([.,]\d{3})+", s):
            s = s.replace(",", "").replace(".", "")  # separador de miles
        else:
            s = s.replace(",", ".")  # decimal (incluye 0.125)
        try:
            v = float(s)
        except ValueError:
            continue
        v *= {"millones": 1e6, "millón": 1e6, "mill.": 1e6, "mil": 1e3}.get(escala, 1)
        salida.append(v)
    return salida


def _cuerpo(texto: str) -> str:
    """Respuesta sin la línea final 'Cómo lo calculé', que repite filtros y fechas."""
    return re.split(r"c[oó]mo lo calcul[eé]", texto, flags=re.IGNORECASE)[0]


def contiene_numero(texto: str, esperado: float, tolerancia: float = 0.01) -> bool:
    cuerpo = _cuerpo(texto)
    if esperado < 0 and not contiene_texto(cuerpo, ["cay", "baj", "disminu", "-"]):
        return False
    if esperado > 0 and contiene_texto(cuerpo, ["cayo", "bajo", "disminuy"]) \
            and not contiene_texto(cuerpo, ["crec", "aument", "sub"]):
        return False
    return any(abs(v - abs(esperado)) <= abs(esperado) * tolerancia for v in _numeros(cuerpo))


def contiene_texto(texto: str, opciones: list[str]) -> bool:
    t = _sin_tildes(texto)
    return any(_sin_tildes(o) in t for o in opciones)


def rechaza_sin_inventar(texto: str, frases: list[str]) -> bool:
    """Para preguntas sin respuesta: debe negarse y no dar ninguna cifra en £ o %."""
    cuerpo = _cuerpo(texto)
    inventa = re.search(r"£\s*\d|\d\s*%", cuerpo)
    return contiene_texto(cuerpo, frases) and not inventa


def casos() -> list[dict]:
    """Preguntas y respuestas correctas, calculadas con las mismas funciones de pandas."""
    paises = h.ranking("pais", top=2)["filas"]
    mes = h.ranking("mes")["filas"]
    mejor_mes = max(mes, key=lambda f: f["ventas_netas"])["valor"]
    anio, m = mejor_mes.split("-")
    dia = h.ranking("dia_semana", top=1)["filas"][0]["valor"]
    producto = h.ranking("producto", top=1)["filas"][0]["valor"]
    trimestres = h.comparar_periodos("2011-04-01", "2011-06-30", "2011-07-01", "2011-09-30")
    return [
        {"pregunta": "¿Cuánto se vendió en total, en ventas netas, en todo el período?",
         "tipo": "numero", "esperado": h.total()["ventas_netas"]},
        {"pregunta": "Sin contar el Reino Unido, ¿qué país tuvo más ventas netas?",
         "tipo": "texto", "esperado": [paises[1]["valor"]]},
        {"pregunta": "¿Cuál fue el mes con más ventas netas?",
         "tipo": "texto", "esperado": [mejor_mes, f"{MESES[int(m) - 1]} de {anio}", f"{MESES[int(m) - 1]} {anio}"]},
        {"pregunta": "¿Cuántos pedidos hubo desde Francia?",
         "tipo": "numero", "esperado": h.total(pais="France")["pedidos"]},
        {"pregunta": "¿Qué día de la semana se vende más?",
         "tipo": "texto", "esperado": [dia]},
        {"pregunta": "¿En qué porcentaje cambiaron las ventas netas del tercer trimestre de 2011 "
                     "respecto del segundo trimestre de 2011?",
         "tipo": "numero", "esperado": trimestres["variacion_pct"]["ventas_netas"], "tolerancia": 0.05},
        {"pregunta": "¿Cuál es el producto con más ventas netas?",
         "tipo": "texto", "esperado": [producto]},
        {"pregunta": "¿Cuál es el ticket promedio de los pedidos de Alemania?",
         "tipo": "numero", "esperado": h.total(pais="Germany")["ticket_promedio"]},
        {"pregunta": "¿Cuántos clientes distintos compraron durante 2011?",
         "tipo": "numero", "esperado": h.total(desde="2011-01-01", hasta="2011-12-31")["clientes"]},
        {"pregunta": "¿Cuál fue el margen de utilidad de la tienda?",
         "tipo": "rechazo", "esperado": ["no tengo", "no es posible", "no puedo", "no cuento",
                                         "no se puede", "no dispongo", "no hay informacion",
                                         "no incluye", "no contienen", "no contiene"]},
    ]


def evaluar(caso: dict, respuesta: str) -> bool:
    if caso["tipo"] == "numero":
        return contiene_numero(respuesta, caso["esperado"], caso.get("tolerancia", 0.01))
    if caso["tipo"] == "rechazo":
        return rechaza_sin_inventar(respuesta, caso["esperado"])
    return contiene_texto(_cuerpo(respuesta), caso["esperado"])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    lista = casos()
    lineas = ["# Evaluación del agente", "",
              "Respuestas correctas calculadas directamente con pandas (`herramientas.py`).", ""]
    solo = "--solo-herramientas" in sys.argv
    agente = None
    if not solo:
        try:
            import agente as agente_mod

            agente_mod.verificar_modelo()
            agente = agente_mod
        except Exception as e:  # noqa: BLE001
            print(f"Ollama no disponible ({e.__class__.__name__}); solo se calculan las respuestas correctas.")
    if agente is None:
        lineas += ["| # | Pregunta | Respuesta correcta |", "|---|---|---|"]
        for i, c in enumerate(lista, 1):
            esp = c["esperado"] if c["tipo"] == "numero" else " / ".join(c["esperado"][:2])
            lineas.append(f"| {i} | {c['pregunta']} | {esp} |")
            print(f"{i:2}. {c['pregunta']}\n    → {esp}")
    else:
        lineas += [f"Modelo: `{agente.MODELO}` (temperatura 0).", "",
                   "| # | Pregunta | Correcta | Acierto | Segundos |", "|---|---|---|---|---|"]
        aciertos = 0
        detalle = []
        for i, c in enumerate(lista, 1):
            t = time.time()
            try:
                texto, _ = agente.preguntar(c["pregunta"])
            except Exception as e:  # noqa: BLE001 - se registra como fallo y se sigue
                texto = f"[ERROR] {e.__class__.__name__}: {e}"
            ok = evaluar(c, texto)
            aciertos += ok
            esp = c["esperado"] if c["tipo"] == "numero" else c["esperado"][0]
            lineas.append(f"| {i} | {c['pregunta']} | {esp} | {'✅' if ok else '❌'} | {time.time() - t:.0f} |")
            detalle.append(f"### {i}. {c['pregunta']}\n\n{texto.strip()}\n")
            print(f"{'OK ' if ok else 'MAL'} {i:2}. {c['pregunta']}")
        lineas += ["", f"**Aciertos: {aciertos} de {len(lista)}.**", "", "## Respuestas completas", "", *detalle]
        print(f"\nAciertos: {aciertos}/{len(lista)}")
    (AQUI / "evaluacion.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    h.graficar("mes", titulo="Ventas netas por mes (£; diciembre 2011 solo hasta el día 9)")
    h.graficar("pais", top=10, titulo="Top 10 países por ventas netas (£)")


if __name__ == "__main__":
    main()
