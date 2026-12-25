"""Cotas y muros de huella para ver_carteles.py (el Python de Blender no trae pyproj)."""
import json
import numpy as np
from gen import AQUI, _ED, suelo

S = [float(v) for v in np.arange(-70, 681, 2.0)]
T = [-45, -30, -16, -13, -11.5, -10, -9, -8, -4, 0, 4, 8, 9, 10, 11.5, 13, 16, 30, 90]
muros = []
for p in _ED:
    for a, b in zip(p, np.roll(p, -1, 0)):
        if max(abs(a[1]), abs(b[1])) > 45 and min(abs(a[1]), abs(b[1])) > 45:
            continue
        muros.append([a.tolist(), b.tolist(), suelo(*a), suelo(*b), 12.0])
(AQUI / "suelo_ref.json").write_text(json.dumps({"s": S, "t": T, "z": [[suelo(s, t) for t in T] for s in S], "muros": muros}))
