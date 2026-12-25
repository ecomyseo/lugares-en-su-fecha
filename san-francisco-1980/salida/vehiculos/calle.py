"""Vistas de comprobación en la calle, con el suelo de verdad (tools/cota.py).  python -X utf8 calle.py"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "tools"))
import cota  # noqa: E402
import suelo_fijo  # noqa: E402,F401
import geo  # noqa: E402

inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
mallas = [[str(AQUI / f"{n}.glb"), l[0][:3], l[0][3]] for n, l in {**inst["instancias"], **inst["moviles"]}.items()]
ss, tt = np.arange(-20, 730, 1.0), np.arange(-100, 70, 1.0)
S, T = np.meshgrid(ss, tt)
X, Y = geo.de_calle(S, T)
Z = cota.cota(X.ravel(), Y.ravel()) - 0.01
v = np.column_stack([X.ravel(), Y.ravel(), Z]).tolist()
n = len(ss)
c = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(tt) - 1) for i in range(n - 1)]


def p(s, t, h=1.65):
    x, y = (float(a) for a in geo.de_calle(s, t))
    return [x, y, float(cota.cota(x, y)) + h]


REN = RAIZ / "renders"
vistas = [[str(REN / "veh_calle_haer.png"), p(178, 4.0, 2.6), p(330, 2.0, 0.5), 50], [str(REN / "veh_calle_acera.png"), p(215, 11.3), p(240, 5.5, 0.6), 62],
          [str(REN / "veh_calle_49.png"), p(318, 8.8), p(303, 1.5, 1.2), 58], [str(REN / "veh_calle_cuesta.png"), p(500, -11.0), p(470, -4, 1.0), 62]]
if len(sys.argv) > 1:
    vistas = [v_ for v_ in vistas if any(a in v_[0] for a in sys.argv[1:])]
(AQUI / "_trabajo" / "calle.json").write_text(json.dumps({"mallas": mallas, "vistas": vistas, "terreno": [v, c], "muestras": 24}), encoding="utf-8")
r = subprocess.run(["D:/dev/blender/blender-4.2.3-windows-x64/blender.exe", "-b", "-t", "3", "-P", str(AQUI / "render.py"), "--", str(AQUI / "_trabajo" / "calle.json")],
                   capture_output=True, text=True, stdin=subprocess.DEVNULL, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if any(k in l for k in ("RENDER", "Error", "Trace", "line "))))
