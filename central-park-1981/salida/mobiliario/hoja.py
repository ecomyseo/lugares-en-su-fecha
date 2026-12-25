"""python hoja.py nombre ancho_celda pieza[:giro]... -> render de las piezas en fila (rejilla) en D:/dev/central-park-1981/renders."""
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).parent
BL = "D:/dev/blender/blender-4.2.3-windows-x64/blender.exe"
nombre, paso = sys.argv[1], float(sys.argv[2])
piezas = sys.argv[3:]
col = int(sys.argv[0] and __import__("math").ceil(len(piezas) ** 0.5))
inst = []
for i, p in enumerate(piezas):
    n, _, g = p.partition(":")
    inst.append([n, -(i // col) * paso, (i % col) * paso, 0, float(g or 0), 1])
cy = (col - 1) * paso / 2
filas = (len(piezas) + col - 1) // col
cx = -(filas - 1) * paso / 2
d = max(col, filas) * paso
E = {"inst": inst, "cam": [cx + d * 1.05, cy - d * 0.35, d * 0.55 + 1], "mira": [cx, cy, 0.5], "lente": 45, "suelo": 0,
     "res": [1600, 1000], "muestras": 20}
(AQUI / "_escena.json").write_text(json.dumps(E))
sal = f"D:/dev/central-park-1981/renders/mobiliario_{nombre}.jpg"
r = subprocess.run([BL, "-b", "-t", "2", "-P", str(AQUI / "render.py"), "--", str(AQUI / "_escena.json"), sal.replace(".jpg", ".png")],
                   capture_output=True, text=True, stdin=subprocess.DEVNULL)
from PIL import Image
try:
    Image.open(sal.replace(".jpg", ".png")).convert("RGB").save(sal, quality=88)
    Path(sal.replace(".jpg", ".png")).unlink()
    print(sal)
except Exception:
    print(r.stdout[-3000:], r.stderr[-3000:])
