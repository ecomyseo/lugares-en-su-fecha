"""Comprobación de la entrega.  python -X utf8 verificar.py"""
import collections
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "tools"))
import cota  # noqa: E402
import suelo_real  # noqa: E402
import suelo_fijo  # noqa: E402,F401
import geo  # noqa: E402

fallos = []
inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))


def leer(f):
    b = f.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    base = 28 + n

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        t = np.uint32 if a["componentType"] == 5125 else np.float32
        return np.frombuffer(b, t, a["count"] * k, base + v["byteOffset"]).reshape(-1, k)

    for p in j["meshes"][0]["primitives"]:
        yield j["materials"][p["material"]]["name"], {k: acc(v) for k, v in p["attributes"].items()}, acc(p["indices"]).reshape(-1, 3)


L = json.loads((RAIZ / "datos/objetos.json").read_text(encoding="utf-8"))
L = L if isinstance(L, list) else L.get("objetos", list(L.values()))
mios = [o for o in L if o.get("pieza") == "vehiculos"]
for o in mios:
    m = inst["objetos"].get(o["id"])
    if o["en_1980"] == "si" and not (m and m in inst["instancias"]):
        fallos.append(f"objeto {o['id']} no está en instancias.json")
puestos = [o["id"] for o in mios if o["id"] in inst["objetos"]]
tri = collections.Counter()
usadas = set()
for n in inst["mallas"]:
    for k, suf in enumerate(("", "_lod1", "_lod2")):
        for r, a, idx in leer(AQUI / f"{n}{suf}.glb"):
            usadas.add(r)
            p, nn, uv = a["POSITION"].astype(float), a["NORMAL"].astype(float), a["TEXCOORD_0"]
            t = p[idx]
            fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            area = np.linalg.norm(fn, axis=1) / 2
            tri[k] += len(idx)
            tri["deg", k] += int((area < 1e-9).sum())
            d = np.einsum("ij,ij->i", fn, nn[idx].sum(1))
            tri["rev", k] += int((d < 0).sum())
            tri["rev_area", k] += float(area[d < 0].sum())
            tri["area", k] += float(area.sum())
            if not np.isfinite(uv).all() or np.abs(uv).max() > 80:
                tri["uv", k] += 1
for r in usadas - set(mats):
    fallos.append(f"ranura sin material {r}")
mb = 0.0
for r, d in mats.items():
    for c in ("color", "normal", "rugosidad"):
        if isinstance(d.get(c), str):
            f = AQUI / d[c]
            if not f.exists():
                fallos.append(f"falta {d[c]}")
                continue
            w, h = Image.open(f).size
            if w & (w - 1) or h & (h - 1) or max(w, h) > 2048:
                fallos.append(f"tamaño {d[c]} {w}x{h}")
            mb += w * h * 4 / 3 / 1048576                   # BC7 / BC5: un byte por píxel, con sus niveles

# apoyo: el punto más bajo de cada rueda frente al suelo, en la malla escrita
fichas = json.loads((AQUI / "_trabajo/puestos.json").read_text(encoding="utf-8"))
import gen  # noqa: E402

modelos = {m: gen.Coche(m) for m in gen.MEZCLA}
verts = {}
for n in {f["malla"] for f in fichas}:
    q = np.concatenate([a["POSITION"] for _, a, _ in leer(AQUI / f"{n}.glb")]).astype(float)
    verts[n] = np.column_stack([q[:, 0], -q[:, 2], q[:, 1]])
peor, malos, sin_rueda = 0.0, [], 0
for f in fichas:
    co, v = modelos[f["modelo"]], verts[f["malla"]]
    ru = co.niv[0][4]
    if f["malla"].startswith("aparcados_cubierta"):
        continue
    if len(ru) != 4:
        sin_rueda += 1
    a = math.radians(f["giro"])
    centros = [c for _, c in ru.values()] if len(ru) == 4 else [np.array([i * co.batalla, j * co.via, 0]) for i in (-1, 1) for j in (-1, 1)]
    errs = []
    for c in centros:
        x = f["x"] + c[0] * math.cos(a) - c[1] * math.sin(a)
        y = f["y"] + c[0] * math.sin(a) + c[1] * math.cos(a)
        s = np.hypot(v[:, 0] - x, v[:, 1] - y) < 0.2
        s &= np.abs(v[:, 2] - f["z"]) < 1.2
        if not s.any():
            continue
        q = v[s]
        lote = f["malla"][len("aparcados_"):].rsplit("_", 1)[0]
        z = (lambda px, py: np.array([suelo_real.altura(lote, a_, b_) for a_, b_ in zip(px, py)])) if lote.startswith("solar") else cota.cota_calzada
        errs.append(float((q[:, 2] - np.atleast_1d(z(q[:, 0], q[:, 1]))).min()))
    if errs:
        e = max(errs, key=abs)
        peor = max(peor, abs(e))
        if abs(e) > 0.03:
            malos.append((f["malla"], f["modelo"], f["s"], round(e, 3)))
# tranvía parado
q = np.concatenate([a["POSITION"] for r, a, _ in leer(AQUI / "tranvia_49_parado.glb") if r == "vehiculos_hierro"]).astype(float)
q = np.column_stack([q[:, 0], -q[:, 2], q[:, 1]])
s, t = geo.a_calle(q[:, 0], q[:, 1])
tranvia = []
for c in (305 - 3.17, 305 - 1.93, 305 + 1.93, 305 + 3.17):
    m = np.abs(s - c) < 0.15
    d = q[m, 2] - cota.cota_calzada(q[m, 0], q[m, 1])
    tranvia.append(round(float(d.min()), 3))

# solapes entre aparcados
def caja(f):
    co = modelos[f["modelo"]]
    a = math.radians(f["giro"])
    u, w = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    c = np.array([f["x"], f["y"]])
    return np.array([c + u * i * co.largo / 2 * 0.98 + w * j * co.ancho / 2 * 0.9 for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]), (u, w)


cajas = [caja(f) for f in fichas]
solapes = 0
for i in range(len(fichas)):
    for j in range(i + 1, len(fichas)):
        if math.hypot(fichas[i]["x"] - fichas[j]["x"], fichas[i]["y"] - fichas[j]["y"]) < 7 and abs(fichas[i]["z"] - fichas[j]["z"]) < 2:
            if not any((cajas[i][0] @ e).max() < (cajas[j][0] @ e).min() or (cajas[j][0] @ e).max() < (cajas[i][0] @ e).min() for e in (*cajas[i][1], *cajas[j][1])):
                solapes += 1
# coches dentro de la huella de un edificio
huellas = [an[0] for _, g in geo.capa("edificios") for an in geo.anillos(g)]
dentro = []
for f, (c, _) in zip(fichas, cajas):
    if not f["malla"].startswith("aparcados_cubierta") and any(np.ptp(h[:, 0]) < 300 and np.abs(h.mean(0) - c.mean(0)).max() < 80 and any(geo.dentro(h, *p) for p in c) for h in huellas):
        dentro.append((f["malla"], f["s"], f["t"]))

print("objetos de la pieza:", len(mios), "| puestos:", len(puestos), "| sin poner:", [(o["id"], o["en_1980"]) for o in mios if o["id"] not in puestos])
print("coches aparcados:", len(fichas), dict(collections.Counter(f["malla"].rsplit("_", 1)[0][10:] for f in fichas)))
print("dentro de un edificio por lote:", dict(collections.Counter(m.rsplit("_", 1)[0][10:] for m, _, _ in dentro)))
print("triángulos por nivel:", [tri[k] for k in range(3)], "| degenerados:", [tri["deg", k] for k in range(3)])
print("normales contra el giro:", [(tri["rev", k], f"{100 * tri['rev_area', k] / tri['area', k]:.2f}% del área") for k in range(3)], "| UV malas:", [tri["uv", k] for k in range(3)])
print(f"texturas en la gráfica: {mb:.1f} MB | ranuras: {len(mats)}")
print(f"apoyo de ruedas: peor {peor * 100:.1f} cm, fuera de 3 cm: {len(malos)} {malos[:12]} | coches sin ruedas separables: {sin_rueda}")
print("tranvía 49, pestaña de rueda bajo el raíl (m):", tranvia)
print("solapes entre coches:", solapes, "| dentro de un edificio:", len(dentro), dentro[:10])
print("FALLOS:", fallos)
