"""Comprobaciones de la pieza «plaza»:  python -X utf8 salida/plaza/comprobar.py"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
from base import *  # noqa: E402,F401,F403
from kit import comunes  # noqa: E402


def leer(f):
    b = f.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    B = b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]
        sz = np.dtype(dt).itemsize * k
        st_ = v.get("byteStride", sz)
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        raw = np.frombuffer(B, np.uint8, st_ * (a["count"] - 1) + sz, ini)
        return np.frombuffer(raw[(np.arange(a["count"])[:, None] * st_ + np.arange(sz)).ravel()].tobytes(), dt).reshape(a["count"], k)
    out = []
    for me in j["meshes"]:
        for p in me["primitives"]:
            V = acc(p["attributes"]["POSITION"]).astype(float)
            V = np.column_stack([V[:, 0], -V[:, 2], V[:, 1]])
            if "indices" in p:
                V = V[acc(p["indices"]).ravel()]
            out.append((j["materials"][p["material"]]["name"], V))
    return out


inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
propios = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
tot, mallas = [0, 0, 0], {}
for nombre, L in inst["instancias"].items():
    for n in range(3):
        f = AQUI / f"{nombre}{'' if not n else f'_lod{n}'}.glb"
        d = leer(f)
        for ranura, V in d:
            assert ranura in propios or ranura in comunes(), ("ranura que no existe", ranura)
            assert np.isfinite(V).all()
        V = np.concatenate([v for _, v in d])
        tot[n] += len(V) // 3 * len(L)
        if n == 0:
            mallas[nombre] = V + np.array(L[0][:3])
print("triángulos", tot, "(presupuesto 200000 / 50000 / 10000)")

# objetos de la pieza: en qué malla está cada uno
o = objetos()
donde = {"estatua": "sunyatsen", "placa": "memorial", "banco": "banco", "farola": "farola_plaza"}
faltan = []
for k, ob in o.items():
    if ob["en_1980"] != "si":
        continue
    if "x" in ob:
        x, y = ob["x"], ob["y"]
    else:
        q = np.array(ob.get("linea") or ob.get("poligono"), float)
        x, y = q.mean(0)
    cerca = min(float(np.min(np.hypot(V[:, 0] - x, V[:, 1] - y))) for V in mallas.values())
    if ob["tipo"] == "otro" and k == "PZ-113":
        continue
    print(f"  {k} {ob['nombre'][:60]:60s} geometría a {cerca:.2f} m de su punto")
    if cerca > 6:
        faltan.append(k)
print("objetos «sí» sin geometría:", faltan or "ninguno")

# encaje con la acera
for nombre, pts in (("grant562", [(588, -10.6), (594, -10.6)]), ("california675", [(597, -10.5), (603, -10.5)]),
                    ("muro_california", [(620, -10.6), (645, -10.6)]), ("muro_pine", [(625, -95.3), (650, -95.3)]), ("escalera_california", [(608.7, -10.4)])):
    V = mallas[nombre]
    s, t = geo.a_calle(V[:, 0], V[:, 1])
    for ps, pt in pts:
        k = (abs(s - ps) < 2.0) & (abs(t - pt) < 1.2)
        if k.any():
            print(f"  {nombre} en s {ps}: punto más bajo {V[k, 2].min():.2f}, acera {acera(ps, pt):.2f}")
# cornisas frente al láser
z = np.load(geo.BASE / "tejados.npz")["z23"]
for nombre, s0, s1, t0, t1 in (("grant562", 588.6, 594, -27, -12), ("california675", 599, 602.5, -27, -12), ("grant_sur", 589, 602, -33.5, -29.5)):
    a = z[int((108 - t1) * 10):int((108 - t0) * 10), int((s0 + 85) * 10):int((s1 + 85) * 10)]
    V = mallas[nombre]
    print(f"  {nombre}: láser (mediana) {np.median(a):.2f}, lo más alto construido {np.percentile(V[:, 2], 99.5):.2f}")
