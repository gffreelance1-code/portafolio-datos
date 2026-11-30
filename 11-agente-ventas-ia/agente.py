"""Agente analista de ventas: responde preguntas en español sobre los datos de ventas
usando un modelo de IA local (Ollama) que llama a herramientas de pandas.

Uso:
    python agente.py "¿Qué 5 países vendieron más fuera del Reino Unido?"
    python agente.py            (modo conversación)

Requiere Ollama corriendo y un modelo con soporte de herramientas:
    ollama pull qwen2.5:7b
El modelo se puede cambiar con la variable de entorno MODELO_IA.
"""
import os
import sys

import ollama

import herramientas

MODELO = os.environ.get("MODELO_IA", "qwen2.5:7b")
MAX_PASOS = 8

SISTEMA = """Eres un analista de ventas de una tienda online mayorista del Reino Unido.
Respondes en español, en tono claro y breve, para un gerente sin formación técnica.

Datos disponibles: ventas desde el 2010-12-01 hasta el 2011-12-09.

Reglas:
1. Todo número que menciones debe venir de una herramienta. Nunca inventes ni estimes cifras.
2. Fechas: si la pregunta no menciona un período, NO pases desde ni hasta (se usa todo el período).
   Un año se filtra completo (ej. 2011: desde 2011-01-01 hasta 2011-12-31) y un trimestre por sus meses
   (ej. segundo trimestre de 2011: 2011-04-01 a 2011-06-30). Nunca uses fechas fuera de los datos.
3. Los países se escriben en inglés, como en los datos (ej. "Germany", "France"). Si dudas, llama a info_datos.
4. Para variaciones porcentuales, usa el campo variacion_pct que devuelve la herramienta, sin recalcularlo.
5. La moneda es la libra esterlina (£). Usa separador de miles.
6. Si la pregunta no se puede responder con las herramientas, dilo, explica por qué y no des otras cifras.
7. Termina con una línea "Cómo lo calculé:" que nombre las herramientas y filtros usados."""


def verificar_modelo() -> None:
    """Comprueba que Ollama responda y que el modelo esté descargado."""
    try:
        ollama.show(MODELO)
    except ollama.ResponseError as e:
        raise RuntimeError(f"El modelo {MODELO} no está descargado. Ejecuta: ollama pull {MODELO}") from e
    except Exception as e:  # noqa: BLE001 - fallo de conexión
        raise RuntimeError("No encuentro Ollama. Instálalo desde ollama.com y ábrelo.") from e


def preguntar(pregunta: str, historial: list | None = None, verbose: bool = False) -> tuple[str, list]:
    """Hace una pregunta al agente. Devuelve la respuesta y el historial actualizado."""
    # Se trabaja sobre una copia: si falla la conexión a mitad de turno, el historial no queda a medias.
    mensajes = list(historial or [{"role": "system", "content": SISTEMA}])
    mensajes.append({"role": "user", "content": pregunta})
    for _ in range(MAX_PASOS):
        respuesta = ollama.chat(model=MODELO, messages=mensajes, tools=herramientas.ESQUEMAS,
                                options={"temperature": 0, "num_ctx": 8192})
        mensaje = respuesta.message
        mensajes.append(mensaje)
        if not mensaje.tool_calls:
            return mensaje.content or "", mensajes
        for llamada in mensaje.tool_calls:
            nombre, args = llamada.function.name, dict(llamada.function.arguments or {})
            resultado = herramientas.ejecutar(nombre, args)
            if verbose:
                print(f"  -> {nombre}({args})\n    {resultado[:300]}", file=sys.stderr)
            mensajes.append({"role": "tool", "content": resultado, "tool_name": nombre})
    return "No pude terminar el análisis en el número máximo de pasos.", mensajes


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        verificar_modelo()
    except RuntimeError as e:
        sys.exit(str(e))
    if len(sys.argv) > 1:
        print(preguntar(" ".join(sys.argv[1:]), verbose=True)[0])
        return
    historial = None
    print(f"Agente analista de ventas ({MODELO}). Escribe 'salir' para terminar.")
    while (pregunta := input("\nPregunta: ").strip()).lower() not in ("salir", "exit", ""):
        texto, historial = preguntar(pregunta, historial, verbose=True)
        print("\n" + texto)


if __name__ == "__main__":
    main()
