"""Comprobaciones rápidas de la pieza: objetos puestos, pie de los muros contra la acera, alturas contra el láser, triángulos y ranuras.

    python -X utf8 salida/mark_stanford/comprobar.py
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "tools"))
sys.path.insert(0, str(RAIZ / "blender"))
import cota  # noqa: E402
import geo  # noqa: E402
from kit import comunes  # noqa: E402


def leer(f):
    """(posiciones en ejes del juego, triángulos, ranuras) de un GLB del kit."""
    b = f.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    dat = b[20 + n + 8:]
    P, T, R, base = [], [], [], 0
    for pr in j["meshes"][0]["primitives"]:
        a = j["accessors"][pr["attributes"]["POSITION"]]
        v = j["bufferViews"][a["bufferView"]]
        p = np.frombuffer(dat, np.float32, a["count"] * 3, v["byteOffset"]).reshape(-1, 3)
        i = j["accessors"][pr["indices"]]
        v = j["bufferViews"][i["bufferView"]]
        t = np.frombuffer(dat, np.uint32, i["count"], v["byteOffset"]).reshape(-1, 3)
        P.append(np.column_stack([p[:, 0], -p[:, 2], p[:, 1]]))
        T.append(t + base)
        R.append(j["materials"][pr["material"]]["name"])
        base += len(p)
    return np.concatenate(P), np.concatenate(T), R


fallos = []
mallas = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))["mallas"]
propios = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
totales = [0, 0, 0]
V = {}
for m in mallas:
    for n in range(3):
        P, T, R = leer(AQUI / f"{m}{'' if not n else f'_lod{n}'}.glb")
        totales[n] += len(T)
        for r in R:
            if r not in propios and r not in comunes():
                fallos.append(f"ranura que no existe: {r} en {m}")
        if n == 0:
            V[m] = P
print("triángulos por nivel:", totales, "(tope 280000 / 70000 / 14000: el de antes más el margen de la revisión de fachadas)")
for n, tope in enumerate((280000, 70000, 14000)):
    if totales[n] > tope:
        fallos.append(f"nivel {n}: {totales[n]} > {tope}")

# pie de los muros: en cada punto de control de las fachadas tiene que haber malla por debajo de la acera
todo = np.concatenate(list(V.values()))
s, t = geo.a_calle(todo[:, 0], todo[:, 1])
control = [("Mark, ala de California", "mark_hopkins", (182.0, 211.0), -15.5), ("Stanford, California", "stanford_court", (225.0, 279.0), -12.95),
           ("muro del Mark a California", "mark_muros", (172.0, 181.0), -12.95), ("muro de Pine", "mark_muros", (224.0, 281.0), -96.3)]
for nombre, malla, (s0, s1), tf in control:
    sm, tm = geo.a_calle(V[malla][:, 0], V[malla][:, 1])
    peor = -99.0
    for x in np.linspace(s0 + 1, s1 - 1, 7):
        cerca = (np.abs(sm - x) < 4.0) & (np.abs(tm - tf) < 1.6)
        acera = float(cota.cota(*geo.de_calle(x, tf + (.3 if tf > -50 else -1.0))))
        dif = V[malla][cerca, 2].min() - acera if cerca.any() else 99.0
        peor = max(peor, dif)
    print(f"pie de {nombre}: el punto más alto queda {peor:+.2f} m respecto a la acera (negativo: enterrado)")
    if peor > .02:
        fallos.append(f"flota: {nombre}")

# alturas contra el láser
Z = np.load(RAIZ / "datos" / "base" / "tejados.npz")["z23"]


def laser(x, y):
    return float(Z[int((108 - y) * 10), int((x + 85) * 10)])


for nombre, pts, nuestro in (("antepecho del ala de California", (196, -17.0), 139.25), ("antepecho del ala de Mason", (162.0, -55), 139.25),
                             ("antepecho de la torre", (168.5, -38.5), 155.65), ("cornisa del Stanford", (250, -15), 106.0)):
    v = laser(*pts)
    print(f"{nombre}: puesto {nuestro:.2f}, láser {v:.2f}")
    if abs(v - nuestro) > 1.0:
        fallos.append(f"altura de {nombre}: {nuestro} frente a {v:.2f}")

# objetos del inventario con prueba de 1980
d = json.loads((RAIZ / "datos" / "objetos.json").read_text(encoding="utf-8"))
d = d if isinstance(d, list) else d.get("objetos", d)
donde = {"SA-006": "mark_hopkins", "SA-007": "stanford_court", "SA-047": "mark_hopkins (mástil)", "SA-068": "stanford_court (puerta cochera)", "SA-037": "mark_muros",
         "SA-036": "mark_muros", "SA-090": "mark_muros", "SA-091": "mark_muros", "SA-092": "mark_muros", "SA-093": "mark_muros"}
si = [x["id"] for x in d if x.get("pieza") == "mark_stanford" and x.get("en_1980") == "si"]
faltan = [i for i in si if i not in donde]
print("objetos con en_1980 «si»:", len(si), "· sin poner:", faltan)
fallos += [f"sin poner: {i}" for i in faltan]
print("FALLOS:", fallos or "ninguno")
