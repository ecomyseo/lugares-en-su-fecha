"""Comprobaciones de la pieza «catedral»:  python -X utf8 salida/catedral/comprobar.py"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
import cota  # noqa: E402
import geo  # noqa: E402

D = Path(__file__).parent
R = D.parents[1]


def glb(f):
    """(vértices en ejes del juego, triángulos, ranuras)."""
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    bin_ = b[28 + n:]
    V, tri, ran = [], 0, set()
    for malla in j["meshes"]:
        for p in malla["primitives"]:
            a = j["accessors"][p["attributes"]["POSITION"]]
            v = j["bufferViews"][a["bufferView"]]
            ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
            x = np.frombuffer(bin_, "<f4", a["count"] * 3, ini).reshape(-1, 3)
            V.append(np.column_stack([x[:, 0], -x[:, 2], x[:, 1]]))
            tri += (j["accessors"][p["indices"]]["count"] if "indices" in p else a["count"]) // 3
            ran.add(j["materials"][p["material"]]["name"])
    return np.concatenate(V), tri, ran


inst = json.loads((D / "instancias.json").read_text(encoding="utf-8"))
mats = set(json.loads((D / "materiales.json").read_text(encoding="utf-8"))) | set(json.loads((R / "salida/comun/materiales.json").read_text(encoding="utf-8")))
TOT = [0, 0, 0]
V0, ranuras = [], set()
for m in inst["mallas"]:
    for n in range(3):
        f = D / f"{m}{'' if not n else f'_lod{n}'}.glb"
        if f.exists():
            V, t, r = glb(f)
            TOT[n] += t
            ranuras |= r
            if not n:
                V0.append(V)
V = np.concatenate(V0)
s, t = geo.a_calle(V[:, 0], V[:, 1])
print("triángulos por nivel", TOT, "presupuesto [290000, 66000, 17000]")
print("ranuras que no existen:", sorted(ranuras - mats) or "ninguna")
d = json.loads((R / "datos/objetos.json").read_text(encoding="utf-8"))
L = d if isinstance(d, list) else d["objetos"]
faltan = []
for o in L:
    if o.get("pieza") != "catedral" or o["en_1980"] != "si":
        continue
    g = np.atleast_2d(o.get("poligono") or o.get("linea") or [o["x"], o["y"]])
    gs, gt = geo.a_calle(g[:, 0], g[:, 1])
    k = (s > gs.min() - 2) & (s < gs.max() + 2) & (t > gt.min() - 2) & (t < gt.max() + 2)
    if k.sum() < 8:
        faltan.append(o["id"])
    print(f"  {o['id']:10s} {int(k.sum()):7d} vértices  z {V[k, 2].min() if k.any() else 0:7.2f} a {V[k, 2].max() if k.any() else 0:7.2f}  {o['nombre']}")
print("objetos «si» sin geometría:", faltan or "ninguno")
# pies: en la línea de fachada el punto más bajo tiene que quedar bajo el suelo
for nombre, s0, ts in (("zócalo de la verja de Taylor", -11.3, (36, 45, 55, 68, 75, 90, 95)), ("muro de California", None, (-35, -28, -22))):
    for x in ts:
        sx, tx = (s0, x) if s0 is not None else (x, 16.85)
        k = (np.abs(s - sx) < .8) & (np.abs(t - tx) < 1.0)
        zs = float(cota.cota(*geo.de_calle(sx, tx)))
        print(f"  {nombre} en ({sx}, {tx}): suelo {zs:.2f}, pie {V[k, 2].min() if k.any() else float('nan'):.2f}")
k = (s > -48) & (s < -38) & (t > 22) & (t < 32)
print("torre sur, punta:", round(float(V[k, 2].max()), 2), "(láser 141,5)")
k = (s > -90) & (s < -55) & (t > 36) & (t < 41)
print("cumbrera de la nave:", round(float(V[k, 2].max()), 2), "(láser 132,3)")
