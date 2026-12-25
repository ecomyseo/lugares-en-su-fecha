"""Vistas al azar a la altura de los ojos, por aceras, sendas y calles: para encontrar lo que las cámaras elegidas no enseñan.

Con el juego abierto (tools/vivo.py abrir):   python tools/muestreo.py [cuántas=12] [semilla=1]   -> renders/muestreo/hoja_<semilla>.jpg
"""
import math
import subprocess
import sys

import cv2
import numpy as np

import juego
from suelo_altura import altura, nombre_tipo, tipo

n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
semilla = int(sys.argv[2]) if len(sys.argv) > 2 else 1
rng = np.random.default_rng(semilla)
ordenes, sitios = [], []
while len(ordenes) < n:
    x, y = rng.uniform(-690, 690, 2)
    t = nombre_tipo(tipo(x, y))
    if t not in ("acera", "senda", "paseo", "calzada", "cesped"):
        continue
    if t in ("calzada", "cesped") and rng.random() < 0.7:        # sobre todo, por donde se anda
        continue
    # hacia donde haya más campo libre (sin edificio en los primeros 25 m)
    mejor = max(rng.uniform(0, 2 * math.pi, 6), key=lambda a: sum(
        nombre_tipo(tipo(x + math.cos(a) * d, y + math.sin(a) * d)) != "edificio" for d in range(2, 40, 2)))
    mx, my = x + math.cos(mejor) * 40, y + math.sin(mejor) * 40
    z = float(altura(x, y))
    ordenes.append(f"{x:.1f},{y:.1f},1.65:{mx:.1f},{my:.1f},{z + 2.5:.1f}:75:m{semilla}_{len(ordenes):02d}")
    sitios.append((round(x), round(y), t))
r = subprocess.run([sys.executable, str(juego.RAIZ / "tools/vivo.py"), "ver", *[a for a in sys.argv if a == "--foto"], *ordenes],
                   capture_output=True, text=True, stdin=subprocess.DEVNULL)
print(r.stdout[-300:])
sal = juego.RAIZ / "renders" / "muestreo"
sal.mkdir(exist_ok=True)
ims = []
for k, o in enumerate(ordenes):
    f = juego.RAIZ / "renders" / "vivo" / f"m{semilla}_{k:02d}.png"
    im = cv2.imread(str(f))
    if im is None:
        im = np.zeros((900, 1600, 3), np.uint8)
    im = cv2.resize(im, (800, 450), interpolation=cv2.INTER_AREA)
    cv2.putText(im, f"{k} {sitios[k]}", (8, 22), 0, 0.6, (0, 0, 255), 2)
    ims.append(im)
while len(ims) % 3:
    ims.append(np.zeros_like(ims[0]))
cv2.imwrite(str(sal / f"hoja_{semilla}.jpg"), np.vstack([np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)]), [1, 88])
print(sal / f"hoja_{semilla}.jpg")
