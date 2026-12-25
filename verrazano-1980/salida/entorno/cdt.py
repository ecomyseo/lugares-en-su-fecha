"""Blender: triangulación con restricciones de cada nivel de detalle del suelo (lo llama gen.py).
    blender -b -t 3 -P cdt.py -- entrada.npz salida.npz"""
import sys

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

ent, sal = sys.argv[sys.argv.index("--") + 1:]
D = np.load(ent)
out = {}
for n in range(3):
    V, A = D[f"v{n}"], D[f"a{n}"]
    r = delaunay_2d_cdt([Vector((float(x), float(y))) for x, y in V], A.tolist(), [], 0, 0.01)
    out[f"v{n}"] = np.array([(v.x, v.y) for v in r[0]])
    out[f"f{n}"] = np.array([f for f in r[2] if len(f) == 3], np.int32)
np.savez(sal, **out)
