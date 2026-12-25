"""python -X utf8 vista.py nombre lat lon rumbo_grados [alto] [lente] [foto] : render a pie de calle (suelo por tipos +
el mobiliario de instancias.json) en renders/mobiliario_<nombre>.jpg; con foto (prefijo de referencia/), las pone juntas.
rumbo: 0 = norte, 90 = este."""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import geo      # noqa: E402
import suelo    # noqa: E402

BL = "D:/dev/blender/blender-4.2.3-windows-x64/blender.exe"
COLOR = {"agua": (0.03, 0.05, 0.05), "calzada": (0.05, 0.05, 0.055), "acera_hex": (0.2, 0.19, 0.18), "bordillo": (0.3, 0.29, 0.27),
         "cesped": (0.07, 0.11, 0.025), "tierra": (0.19, 0.13, 0.08), "senda": (0.11, 0.1, 0.095), "adoquin": (0.14, 0.13, 0.12),
         "roca": (0.12, 0.11, 0.1), "losa": (0.22, 0.2, 0.18), "bosque": (0.08, 0.06, 0.025), "pradera": (0.12, 0.13, 0.04)}

nombre, lat, lon, rumbo = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), math.radians(float(sys.argv[4]))
alto = float(sys.argv[5]) if len(sys.argv) > 5 else 1.65
lente = float(sys.argv[6]) if len(sys.argv) > 6 else 30
foto = sys.argv[7] if len(sys.argv) > 7 else None
cx, cy = (float(v) for v in geo.a_local(lon, lat))
d = np.array((math.sin(rumbo), math.cos(rumbo)))
cz = float(suelo.altura(cx, cy))

D = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
inst = []
for m, lista in D["instancias"].items():
    for i in lista:
        v = np.array((i[0] - cx, i[1] - cy))
        r = float(np.hypot(*v))
        if r < 90 and (np.dot(v, d) > 0.3 * r or r < 8):
            inst.append([m + ("_lod1" if r > 45 and D["mallas"][m]["lods"] > 1 else ""), i[0] - cx, i[1] - cy, i[2] - cz, i[3], i[4]])

# suelo: dos rejillas de caras coloreadas por tipo (fina cerca, basta lejos)
suelos = {}
for paso, r0, r1 in ((0.25, 0, 25), (1.0, 25, 110)):
    g = np.arange(-r1, r1 + paso, paso)
    X, Y = np.meshgrid(g, g)
    Z = suelo.altura(X + cx, Y + cy) - cz
    mx, my = X[:-1, :-1] + paso / 2, Y[:-1, :-1] + paso / 2
    t = suelo.tipo(mx + cx, my + cy).reshape(mx.shape)
    dentro = (np.maximum(np.abs(mx), np.abs(my)) > r0) & (mx * d[0] + my * d[1] > -8)
    for i, j in zip(*np.nonzero(dentro)):
        c = COLOR.get(suelo.NOMBRES[t[i, j]] if t[i, j] < len(suelo.NOMBRES) else "losa", (0.15, 0.14, 0.13))
        v, f = suelos.setdefault(c, ([], []))
        n = len(v)
        for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)):
            v.append((round(float(X[a, b]), 2), round(float(Y[a, b]), 2), round(float(Z[a, b]), 3)))
        f.append((n, n + 1, n + 2, n + 3))

E = {"inst": inst, "cam": [0, 0, alto], "mira": [float(d[0]) * 10, float(d[1]) * 10, alto - 0.9 + float(suelo.altura(cx + d[0] * 10, cy + d[1] * 10)) - cz],
     "lente": lente, "suelo": None, "caras": [[c, v, f] for c, (v, f) in suelos.items()], "res": [1280, 800], "muestras": 20}
(AQUI / "_escena.json").write_text(json.dumps(E))
sal = RAIZ / "renders" / f"mobiliario_{nombre}.png"
r = subprocess.run([BL, "-b", "-t", "2", "-P", str(AQUI / "render.py"), "--", str(AQUI / "_escena.json"), str(sal)],
                   capture_output=True, text=True, stdin=subprocess.DEVNULL)
if not sal.exists():
    sys.exit(r.stdout[-3000:] + r.stderr[-3000:])
im = Image.open(sal).convert("RGB")
if foto:
    f = Image.open(next((RAIZ / "referencia").glob(foto + "_*"))).convert("RGB")
    f = f.resize((int(f.width * im.height / f.height), im.height))
    w = Image.new("RGB", (im.width + f.width, im.height))
    w.paste(f, (0, 0))
    w.paste(im, (f.width, 0))
    im = w
im.save(sal.with_suffix(".jpg"), quality=88)
sal.unlink()
print(sal.with_suffix(".jpg"), len(inst))
