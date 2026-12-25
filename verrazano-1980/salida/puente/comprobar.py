"""blender -b -P comprobar.py : rayos sobre cada carril de trafico.json contra las mallas lod0 (huecos, barreras o pilas
en la calzada) y reparto de pilas sobre la foto."""
import json
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AQUI = Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(AQUI / "_trabajo" / "puente.blend"))
V, F = [], []
for ob in bpy.data.collections["lod0"].objects:
    if ob.name.startswith(("cab", "torre")):
        continue
    o = Vector(ob["origen"].to_list())
    n = len(V)
    V += [v.co + o for v in ob.data.vertices]
    F += [[n + i for i in p.vertices] for p in ob.data.polygons]
arbol = BVHTree.FromPolygons(V, F)
carriles = json.loads((AQUI / "trafico.json").read_text())["carriles"]
total, huecos, estorbos = 0, Counter(), Counter()
ejemplos = []
for c in carriles:
    p = np.array(c["puntos"])
    for a, b in zip(p[:-1], p[1:]):
        for f in np.arange(0, 1, max(0.05, 2.0 / max(2.0, np.linalg.norm(b - a)))):
            q = a + (b - a) * f
            total += 1
            h = arbol.ray_cast(Vector((q[0], q[1], q[2] + 2.5)), Vector((0, 0, -1)), 6.0)[0]
            if h is None or h.z < q[2] - 0.6:
                huecos[c["id"]] += 1
            elif h.z > q[2] + 0.45:
                estorbos[c["id"]] += 1
                if len(ejemplos) < 6:
                    ejemplos.append((c["id"], [round(float(x), 1) for x in q], round(h.z - float(q[2]), 2)))
print("PUNTOS", total, "huecos", sum(huecos.values()), "estorbos", sum(estorbos.values()))
print("huecos por carril", huecos.most_common(8))
print("estorbos por carril", estorbos.most_common(8))
print(ejemplos)
