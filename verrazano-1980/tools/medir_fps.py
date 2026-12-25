"""Fotogramas por segundo a 1600x900 en cada cámara, solo después de la carga.

Uso: python tools/medir_fps.py [--empaquetado] [trozo_de_nombre ...]     -> renders/fps.json
"""
import json
import re
import sys

import juego

args = [a for a in sys.argv[1:] if not a.startswith("--")]
pasos = juego.pasos_de_camaras(args, segundos=10.0, fotos=False)
lineas = juego.jugar(pasos, juego.RAIZ / "renders" / "fps", juego.RAIZ / "renders" / "fps.log", tope=1200,
                     empaquetado="--empaquetado" in sys.argv)
medidas = {}
for x in lineas:
    m = re.match(r"GUION paso (\d+) camara .*fps ([\d.]+) llamadas (\d+) triangulos (\d+)", x)
    if m and int(m[1]) < len(pasos):
        medidas[pasos[int(m[1])]["nombre"]] = {"fps": float(m[2]), "llamadas": int(m[3]), "triangulos": int(m[4])}
for n, d in medidas.items():
    print(f"{n:28s} {d['fps']:6.1f} fps | {d['llamadas']:5d} llamadas | {d['triangulos'] / 1e6:5.2f} M triángulos")
if not medidas:
    raise SystemExit("SIN MEDIDA")
v = sorted(d["fps"] for d in medidas.values())
print(f"mínimo {v[0]:.1f} | mediana {v[len(v) // 2]:.1f} | objetivo 30")
(juego.RAIZ / "renders" / "fps.json").write_text(json.dumps(medidas, indent=1), encoding="utf-8")
