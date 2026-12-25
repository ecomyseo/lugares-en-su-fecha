"""Capturas en el juego desde las cámaras de datos/camaras.json (una sola partida para todas).

Uso: python tools/capturar_unreal.py [--foto] [--empaquetado] [trozo_de_nombre ...]     -> renders/capturas/<nombre>.png
--foto: calidad de captura (más resolución, sombras y detalle); sin ella, tal como se juega.
"""
import sys

import juego

args = [a for a in sys.argv[1:] if not a.startswith("--")]
carpeta = juego.RAIZ / "renders" / "capturas"
pasos = juego.pasos_de_camaras(args, segundos=6.0)
for p in pasos:
    (carpeta / f"{p['foto']}.png").unlink(missing_ok=True)
for x in juego.jugar(pasos, carpeta, juego.RAIZ / "renders" / "capturar.log", tope=1500,
                     empaquetado="--empaquetado" in sys.argv, foto="--foto" in sys.argv):
    print(x)
faltan = [p["foto"] for p in pasos if not (carpeta / f"{p['foto']}.png").exists()]
print(f"capturas: {len(pasos) - len(faltan)} de {len(pasos)} en {carpeta}")
if faltan:
    raise SystemExit("FALTAN: " + ", ".join(faltan))
