"""python -X utf8 comprobar.py : inventario, mallas, materiales, triángulos, memoria y apoyo en el suelo."""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "tools"))
sys.path.insert(0, str(AQUI))
import cota  # noqa: E402
import geo  # noqa: E402
import suelos  # noqa: E402

fallos = []
inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
puestos = json.loads((AQUI / "_trabajo" / "puestos.json").read_text(encoding="utf-8"))
mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
objs = json.loads((RAIZ / "datos" / "objetos.json").read_text(encoding="utf-8"))
if isinstance(objs, dict):
    objs = objs.get("objetos", objs)
    objs = list(objs.values()) if isinstance(objs, dict) else objs

mios = [o for o in objs if o.get("pieza") == "vegetacion" and o.get("en_1980") == "si"]
falta = [o["id"] for o in mios if o["id"] not in puestos["puestos"]]
print("objetos en_1980=si:", len(mios), " sin poner:", falta)
fallos += [f"sin poner {i}" for i in falta]

# el ancho puesto frente al medido en la foto aérea
meta = json.loads((AQUI / "_trabajo" / "meta.json").read_text())
por_id = {o["id"]: o for o in objs}
desv = []
for i, (m, esc, _) in puestos["ficha"].items():
    a = por_id[i].get("ancho_m")
    if a and por_id[i]["tipo"] == "arbol":
        desv.append((abs(2 * meta[m]["radio"] * esc / a - 1), i, m, esc))
print("desvío de copa: medio %.0f %%, peor %s" % (100 * np.mean([d[0] for d in desv]), max(desv)))


def glb(f):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    d = b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        assert v.get("byteStride", t.itemsize * k) == t.itemsize * k
        return np.frombuffer(d, t, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], k)

    assert "images" not in j, f"{f.name} lleva imágenes dentro"
    for p in j["meshes"][0]["primitives"]:
        at = p["attributes"]
        yield (j["materials"][p["material"]]["name"], acc(at["POSITION"]), acc(at["NORMAL"]), acc(at["TEXCOORD_0"]),
               "COLOR_0" in at, acc(p["indices"]).ravel().astype(int))


print("\nmalla                 triángulos por nivel      z mínima  instancias")
total0 = 0
for m, info in sorted(inst["mallas"].items()):
    tris, zmin = [], 0
    for k in range(info["lods"]):
        f = AQUI / (m + ("" if k == 0 else f"_lod{k}") + ".glb")
        n = 0
        for mat, pos, nor, uv, color, ix in glb(f):
            if mat not in mats:
                fallos.append(f"{f.name}: material {mat} no existe")
            if not color:
                fallos.append(f"{f.name}: sin COLOR_0")
            t = pos[ix].reshape(-1, 3, 3).astype(float)
            cara = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            area = np.linalg.norm(cara, axis=1) / 2
            if (area < 1e-8).any():
                fallos.append(f"{f.name} {mat}: {(area < 1e-8).sum()} triángulos degenerados")
            if not (np.isfinite(pos).all() and np.isfinite(nor).all() and np.isfinite(uv).all()):
                fallos.append(f"{f.name}: valores no finitos")
            if np.abs(np.linalg.norm(nor, axis=1) - 1).max() > .02:
                fallos.append(f"{f.name}: normales sin unidad")
            if np.abs(uv[:, 0]).max() > 8 or np.abs(uv[:, 1]).max() > 8:
                fallos.append(f"{f.name}: UV disparatadas {np.abs(uv).max():.1f}")
            if mat in ("veg_corteza", "veg_fondo"):          # cerrados: la cara ha de mirar como su normal
                mal = ((cara * nor[ix].reshape(-1, 3, 3).mean(1)).sum(1) < 0).mean()
                if mal > .02:
                    fallos.append(f"{f.name} {mat}: {100 * mal:.0f} % de caras del revés")
            n += len(t)
            zmin = min(zmin, float(pos[:, 1].min()))
        tris.append(n)
    print(f"{m:20s} {str(tris):25s} {zmin:7.2f}  {len(inst['instancias'][m])}")
    total0 += tris[0] * len(inst["instancias"][m])
    if m in meta and tris[0] > 14000:
        fallos.append(f"{m}: {tris[0]} triángulos")
    if zmin > .03:
        fallos.append(f"{m}: la base queda a {zmin:.2f} m del suelo")
print("triángulos si todo se pintara a nivel 0:", total0)

# apoyo: cada instancia a la cota de su suelo
peor = (0, None)
for m, lista in inst["instancias"].items():
    if m in ("hiedra", "bola_copa", "laurel_maceta", "seto_c", "mata_m", "mata_g", "mata_p"):     # estas van en macetas, jardineras o fachadas
        continue
    for x, y, z, _, _ in lista:
        h = suelos.cota_de_pieza(x, y, z)
        ref = h[0] if h else float(cota.cota(x, y))
        if abs(z - ref) > peor[0]:
            peor = (abs(z - ref), (m, round(float(geo.a_calle(x, y)[0]), 1), round(float(geo.a_calle(x, y)[1]), 1)))
print("mayor separación base-suelo: %.3f m %s" % peor)
if peor[0] > .03:
    fallos.append(f"flota o se hunde {peor}")

mb = sum(Image.open(AQUI / mats[m][c]).size[0] * Image.open(AQUI / mats[m][c]).size[1] * 4 / 3 for m in mats for c in ("color", "normal")
         if isinstance(mats[m].get(c), str)) / 2 ** 20
print("texturas en la gráfica, comprimidas BC7/BC5: %.1f MB (sin comprimir %.0f MB)" % (mb, mb * 4))
print("\nFALLOS:", len(fallos))
for f in fallos:
    print(" ", f)
