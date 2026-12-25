"""python -X utf8 salida/carteles/verificar.py : cobertura, mallas, materiales, UV y apoyos."""
import json

import numpy as np

import gen
from gen import AQUI, _ED, geo, suelo

marcas = []
_puesto = gen.puesto


def puesto(i, zona, antes=False):
    m = _puesto(i, zona, antes)
    marcas.append((i, m, len(m.t)))
    return m


gen.puesto = puesto
for f in gen.TODOS:
    f()

d = json.loads((gen.RAIZ / "datos" / "objetos.json").read_text(encoding="utf-8"))
L = [o for o in (d if isinstance(d, list) else d["objetos"]) if o.get("pieza") == "carteles"]
pu = json.loads((AQUI / "puestos.json").read_text(encoding="utf-8"))
inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
faltan = [o["id"] for o in L if o["id"] not in pu["delegados"] and pu["puestos"].get(o["id"]) not in inst["instancias"]]
print("objetos", len(L), "| sin poner ni delegar:", faltan)
print("en_1980 'si' delegados:", [o["id"] for o in L if o.get("en_1980") == "si" and o["id"] in pu["delegados"]])

deg = reves = uvmal = 0
for m in gen.MALLAS.values():
    for mat, p, n, uv, c, det in m.t:
        cr = np.cross(p[1] - p[0], p[2] - p[0])
        deg += np.linalg.norm(cr) < 2e-7
        reves += float(np.dot(cr, n.mean(0))) <= 0
        if isinstance(mat, tuple):
            uvmal += bool((uv < -.001).any() or (uv > 1.001).any())
        else:
            uvmal += bool(np.abs(uv).max() > 2000 or not np.isfinite(uv).all())
print("triángulos degenerados", deg, "| normales del revés", reves, "| UV fuera", uvmal)

import struct

usadas, falta_glb = set(), []
for nombre in inst["mallas"]:
    for suf in ("", "_lod1", "_lod2"):
        f = AQUI / f"{nombre}{suf}.glb"
        if not f.exists():
            falta_glb.append(f.name)
            continue
        b = f.read_bytes()
        j = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])
        usadas |= {x["name"] for x in j["materials"]}
print("glb que faltan", falta_glb, "| materiales usados sin definir", usadas - set(mats), "| texturas que faltan",
      [v["color"] for v in mats.values() if not (AQUI / v["color"]).exists()])
print("triángulos por nivel", [sum(v[i] for v in pu["triangulos"].values()) for i in range(3)])


def dist_huella(P):
    """distancia en planta del punto más cercano a una línea de fachada."""
    s, t = geo.a_calle(P[:, 0], P[:, 1])
    q = np.column_stack([s, t])
    mejor = 1e9
    for poli in _ED:
        a, b = poli, np.roll(poli, -1, 0)
        ab = b - a
        L2 = (ab ** 2).sum(1) + 1e-12
        for k in range(0, len(q), 3):
            u = np.clip(((q[k] - a) * ab).sum(1) / L2, 0, 1)
            mejor = min(mejor, float(np.linalg.norm(a + u[:, None] * ab - q[k], axis=1).min()))
    return mejor


por_id = {}
for k, (i, m, ini) in enumerate(marcas):
    fin = next((x[2] for x in marcas[k + 1:] if x[1] is m), len(m.t))
    if i not in gen.DELEGADOS:
        por_id.setdefault(i, []).extend(t[1] for t in m.t[ini:fin])
suelta, hundida, apoyo_suelo, apoyo_muro = [], [], 0, 0
for i, tris in por_id.items():
    P = np.concatenate(tris)
    s, t = geo.a_calle(P[:, 0], P[:, 1])
    alt = np.array([p[2] for p in P]) - np.array([suelo(a, b) for a, b in zip(s, t)])
    if alt.min() < -.06:
        hundida.append((i, round(float(alt.min()), 2)))
    if alt.min() < .05:
        apoyo_suelo += 1
        continue
    d_ = dist_huella(P)
    if d_ <= .12:
        apoyo_muro += 1
    else:
        suelta.append((i, round(d_, 2), round(float(alt.min()), 2)))
print("apoyados en el suelo", apoyo_suelo, "| en muro de huella", apoyo_muro)
print("hundidos más de 6 cm", hundida)
print("ni en el suelo ni a 12 cm de una huella (id, m al muro, m sobre el suelo):", suelta)
