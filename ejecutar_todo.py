"""Regenera todos los resultados del portafolio (lo usa también la verificación automática)."""
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SCRIPTS = [
    "01-precios-diamantes-estadistica/analisis.py",
    "02-dashboard-taxis-nyc/construir_dashboard.py",
    "03-fuga-clientes-telco/modelo.py",
    "04-pronostico-autos-noruega/pronostico.py",
    "05-sql-tienda-musica/ejecutar.py",
    "06-texto-resenas-clientes/analisis_texto.py",
    "07-calibracion-encuestas/calibracion.py",
    "08-elasticidad-descuentos-retail/elasticidad.py",
    "09-dashboard-ventas-ecommerce-powerbi/analisis_canasta.py",
    "verificar_powerbi.py",
]

fallos = []
for s in SCRIPTS:
    t = time.time()
    r = subprocess.run([sys.executable, str(RAIZ / s)], cwd=RAIZ, capture_output=True, text=True,
                       env={"MPLBACKEND": "Agg", **__import__("os").environ})
    estado = "OK" if r.returncode == 0 else "FALLÓ"
    print(f"{estado:6} {time.time() - t:6.1f}s  {s}")
    if r.returncode:
        print(r.stderr[-2000:])
        fallos.append(s)
sys.exit(1 if fallos else 0)
