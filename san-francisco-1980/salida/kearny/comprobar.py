"""Comprobaciones rápidas de la pieza: objetos puestos, ranuras, zócalos frente a la acera, alturas frente al láser y triángulos."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

D = Path(__file__).parent
sys.path.insert(0, str(D))
from comunk import geo, cota  # noqa: E402
from kit import comunes  # noqa: E402

inst = json.loads((D / "instancias.json").read_text(encoding="utf-8"))
OBJ = {"PZ-127": "international", "PZ-128": "international_bajo", "PZ-132": "hartford", "PZ-133": "pacific_mutual", "PZ-134": "bank_of_america_555",
       "KE-1": "fireman_fund_ke1", "KE-2": "casa_ke2", "KE-3": "casa_ke3", "KE-4": "casa_ke4", "KE-5": "casa_ke5"}
d = json.loads(Path("D:/dev/san-francisco-1980/datos/objetos.json").read_text(encoding="utf-8"))
d = d if isinstance(d, list) else d["objetos"]
mios = [o["id"] for o in d if o.get("pieza") == "kearny" and o.get("en_1980") == "si"]
print("objetos en_1980=si:", len(mios), "sin poner:", [i for i in mios if OBJ.get(i) not in inst["mallas"]])


def lee(f):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    ini = 20 + n + 8
    V, tri, ran = [], 0, []
    for p in j["meshes"][0]["primitives"]:
        a = j["accessors"][p["attributes"]["POSITION"]]
        bv = j["bufferViews"][a["bufferView"]]
        P = np.frombuffer(b, np.float32, a["count"] * 3, ini + bv.get("byteOffset", 0)).reshape(-1, 3)
        V.append(np.column_stack([P[:, 0], -P[:, 2], P[:, 1]]))
        tri += j["accessors"][p["indices"]]["count"] // 3
        ran.append(j["materials"][p["material"]]["name"])
    return np.concatenate(V), tri, ran


PROPIAS = json.loads((D / "materiales.json").read_text(encoding="utf-8"))
total = [0, 0, 0]
malas = set()
print("malla                   base-acera (m, negativo: enterrado)   alto máx   láser p95")
z23 = np.load("D:/dev/san-francisco-1980/datos/base/tejados.npz")["z23"]
for m in inst["mallas"]:
    for n in range(3):
        V, t, ran = lee(D / f"{m}{'' if not n else f'_lod{n}'}.glb")
        total[n] += t
        malas |= {r for r in ran if r not in comunes() and r not in PROPIAS}
        if n:
            continue
        s, tt = geo.a_calle(V[:, 0], V[:, 1])
        # punto más bajo de cada celda de 2 m junto a la acera: tiene que quedar por debajo del suelo
        k = {}
        for x, y, z, a, b_ in zip(V[:, 0], V[:, 1], V[:, 2], s, tt):
            c = (int(a // 2), int(b_ // 2))
            if c not in k or z < k[c][2]:
                k[c] = (x, y, z)
        q = np.array(list(k.values()))
        dif = q[:, 2] - cota.cota(q[:, 0], q[:, 1])
        sel = dif < 3
        ss, st = s[V[:, 2] > 20], tt[V[:, 2] > 20]
        r = z23[max(0, int((108 - st.max()) * 10)):int((108 - st.min()) * 10), int((ss.min() + 85) * 10):int((ss.max() + 85) * 10)]
        las = float(np.percentile(r, 95)) if r.size else float("nan")
        print(f"{m:22s} {float(dif[sel].min()) if sel.any() else 0:7.2f} {float(np.median(dif[sel])) if sel.any() else 0:7.2f}   {V[:, 2].max():8.1f}  {las:8.1f}")
print("triángulos por nivel:", total, "(200000 / 50000 / 10000)")
print("ranuras que no existen:", sorted(malas))
