"""python colocar.py : coloca las mallas del parque -> instancias.json.

Monumentos: nodos de osm.json (cañón, peñasco, mástil = monumento 824 de Parques, que además es el cuadro con un punto
oscuro que se ve en foto1996) y contorno del obelisco. Verja: perímetro del parque de parques.geojson con hueco en las
sendas. Bancos y papeleras: junto a las sendas. Porterías: las que se ven en foto1996 sobre el campo del fuerte.
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent.parent / "tools"))
import geo
from suelo_altura import altura, nombre_tipo, tipo

rng = random.Random(1980)
inst = {}


def poner(n, x, y, giro=0.0, escala=1.0, z=None):
    z = float(altura(x, y)) if z is None else z
    inst.setdefault(n, []).append([round(float(x), 2), round(float(y), 2), round(z, 3), round(giro % 360, 1), round(escala, 3)])


def t(x, y):
    return nombre_tipo(tipo(x, y))


def llano(x, y, r, cual=np.median):
    a = np.linspace(-r, r, 9)
    X, Y = np.meshgrid(x + a, y + a)
    return float(cual(altura(X, Y)))


# ------------------------------------------------------------------ monumentos
OB = (-16.55, 52.05)
zp = llano(*OB, 6.5, lambda a: np.percentile(a, 90)) + .04
poner("plaza_obelisco", *OB, -30, z=zp)
poner("obelisco_dover", *OB, -30, z=zp)
CANON, G = (-42.7, 69.7), 225.0               # boca al suroeste (en las fotos se ve el obelisco detrás, con la boca a la derecha)
u = np.array((math.cos(math.radians(G)), math.sin(math.radians(G))))
v = np.array((-u[1], u[0]))
poner("canon_rodman", *CANON, G, z=llano(*CANON, 2.0))
p = np.array(CANON) + u * 5.0
poner("balas_fila", *p, G, z=llano(*p, 1.5))
for d, lado in ((-4.3, 1.1), (-4.6, -1.0)):
    p = np.array(CANON) + u * d + v * lado
    poner("balas_monton", *p, G + rng.uniform(-8, 8), z=llano(*p, .6))
MASTIL = (2.6, 39.5)
poner("mastil_1980", *MASTIL, 45, z=llano(*MASTIL, 1.0))          # banderas hacia el nordeste (viento del suroeste)
poner("roca_1776", -5.6, 71.4, 250, z=llano(-5.6, 71.4, .8, np.min))

# ------------------------------------------------------------------ verja del perímetro
parque = None
for prop, g in geo.capa("parques"):
    for an in geo.anillos(g):
        e = an[0]
        if len(e) > 100 and abs(e[:, 0].min() + 92) < 4 and abs(e[:, 1].max() - 105) < 4:
            parque = e
assert parque is not None, "no está el contorno del parque John Paul Jones en parques.geojson"


def dentro(x, y, pol=parque):
    c = False
    for (x1, y1), (x2, y2) in zip(pol, np.roll(pol, -1, 0)):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


area = .5 * np.sum(parque[:, 0] * np.roll(parque[:, 1], -1) - np.roll(parque[:, 0], -1) * parque[:, 1])
cerr = np.vstack([parque, parque[:1]])
largo = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(cerr, axis=0), axis=1))])
s = np.arange(0, largo[-1], 2.0)
P = np.column_stack([np.interp(s, largo, cerr[:, 0]), np.interp(s, largo, cerr[:, 1])])
for a, b in zip(P, np.roll(P, -1, 0)):
    d = b - a
    L = np.linalg.norm(d)
    if L < 1.2:
        continue
    d = d / L
    nrm = np.array((-d[1], d[0])) * (1 if area > 0 else -1)        # hacia dentro
    m = (a + b) / 2 + nrm * .45
    alrededor = [t(*(m + d * i + nrm * j)) for i in (-1, 0, 1) for j in (-.9, 0, .9)]
    if any(k in ("senda",) for k in alrededor) or t(*m) in ("calzada", "bordillo", "edificio", "agua", "aparcamiento"):
        continue
    poner("verja_2m", *m, math.degrees(math.atan2(d[1], d[0])), round(float(L) / 2, 3))
# verja de la plaza del obelisco, con un paso en cada lado
for giro in (-30, 60, 150, 240):
    R = np.array(((math.cos(math.radians(giro)), -math.sin(math.radians(giro))), (math.sin(math.radians(giro)), math.cos(math.radians(giro)))))
    for k in (-5.5, -3.5, 3.5, 5.5):
        p = np.array(OB) + R @ np.array((6.45, k))
        poner("verja_2m", *p, giro + 90, 1.0, z=zp)

# ------------------------------------------------------------------ bancos y papeleras junto a las sendas
HITOS = [(*OB, 8.0), (*CANON, 7.0), (*MASTIL, 4.0), (-5.6, 71.4, 3.0)]
puestos = []
TRONCOS = []
ai = AQUI.parent / "arboles/instancias.json"
if ai.exists():
    for n, lst in json.loads(ai.read_text())["instancias"].items():
        if not n.startswith(("hojarasca", "hierba", "arbusto")):
            TRONCOS += [(p[0], p[1]) for p in lst]
TRONCOS = np.array(TRONCOS or [(9e9, 9e9)])


def libre(x, y, r):
    return np.hypot(TRONCOS[:, 0] - x, TRONCOS[:, 1] - y).min() > 1.6 and all(math.hypot(x - a, y - b) > c for a, b, c in HITOS) and all(math.hypot(x - a, y - b) > r for a, b in puestos)


orden = 0
osm = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
sendas = []
for via in osm["vias"]:
    if via.get("tags", via.get("etiquetas", {})).get("highway") in ("footway", "path", "pedestrian"):
        q = np.array([osm["nodos"][k] for k in via["nodos"] if k in osm["nodos"]])
        sendas.append(np.column_stack(geo.a_local(q[:, 0], q[:, 1])))
for l in sendas:
    if True:
        if len(l) < 2:
            continue
        lar = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
        for q in np.arange(3.0, lar[-1], 9.0):
            p = np.array((np.interp(q, lar, l[:, 0]), np.interp(q, lar, l[:, 1])))
            p2 = np.array((np.interp(q + 1, lar, l[:, 0]), np.interp(q + 1, lar, l[:, 1])))
            if not dentro(*p) or np.linalg.norm(p2 - p) < .1:
                continue
            d = (p2 - p) / np.linalg.norm(p2 - p)
            n = np.array((-d[1], d[0])) * (1 if orden % 2 else -1)
            orden += 1
            for k in np.arange(.8, 5.0, .25):
                c = p + n * k
                esq = [c + d * a + n * b for a in (-1.2, 0, 1.2) for b in (-.4, 0, .35)]
                if all(t(*e) not in ("senda", "calzada", "bordillo", "edificio", "agua") for e in esq):
                    if k <= 3.6 and libre(*c, 5.0) and dentro(*c):
                        # el banco mira hacia +y local: hacia la senda (-n)
                        poner("banco", *c, math.degrees(math.atan2(-n[1], -n[0])) - 90, z=llano(*c, .5))
                        puestos.append(tuple(c))
                        if len(puestos) % 3 == 1:
                            b = c + d * (1.9 if len(puestos) % 2 else -1.9)
                            if t(*b) not in ("senda", "calzada"):
                                poner("papelera", *b, rng.uniform(0, 360))
                    break
for c in ((-30.0, 40.0), (40.0, 45.0)):                             # bebederos: emplazamiento sin fuente
    for r in np.arange(0, 8, .5):
        sitio = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 6.28, 16)]
        ok = [p for p in sitio if t(*p) == "cesped" and dentro(*p) and libre(*p, 2.0)]
        if ok:
            poner("fuente_beber", *ok[0], rng.uniform(0, 360))
            break

# ------------------------------------------------------------------ bancos del paseo marítimo, de espaldas a la autopista y mirando al agua
PA = np.load(AQUI.parent / "suelo/_trabajo/paseo.npz")
C_, V_, arco = PA["C"], PA["v"], PA["arco"]
for s in np.arange(7.0, arco[-1], 30.0):                            # foto1996: bancos largos sueltos sobre la franja clara
    if not any(a + 2 < s < b - 2 for a, b in PA["bancos"]):
        continue
    k = int(s * 2)
    d = C_[k + 1] - C_[k - 1]
    d = d / np.linalg.norm(d)
    n = V_[k]                                                       # tierra adentro
    for lado in (-1.05, 1.05):                                      # dos bancos seguidos
        c = C_[k] + n * 6.95 + d * lado
        if np.hypot(TRONCOS[:, 0] - c[0], TRONCOS[:, 1] - c[1]).min() > 0.9 and np.abs(c).max() < 705:
            poner("banco", *c, math.degrees(math.atan2(-n[1], -n[0])) - 90 + rng.uniform(-.8, .8), z=llano(*c, .3))
    if int(s // 30) % 4 == 1:
        c = C_[k] + n * 6.9 + d * 3.0
        poner("papelera", *c, rng.uniform(0, 360), z=llano(*c, .3))

# ------------------------------------------------------------------ campo deportivo del fuerte (porterías visibles en foto1996)
F = geo.Foto()
for x, y in ((477.0, -448.0), (567.0, -469.0)):
    otro = (567.0, -469.0) if x == 477.0 else (477.0, -448.0)
    poner("porteria", x, y, math.degrees(math.atan2(otro[1] - y, otro[0] - x)))
poner("palos_futbol", 545.0, -430.0, math.degrees(math.atan2(-469 + 448, 567 - 477)))

mallas = {}
for n in inst:
    mallas[n] = {"lods": 2 if (AQUI / f"{n}_lod1.glb").exists() else 1, "colision": "compleja", "sombra": True, "distancia_max": 0}
for n in ("banco", "papelera", "fuente_beber", "verja_2m"):
    if n in mallas:
        mallas[n]["colision"] = "caja"
mallas.get("papelera", {})["distancia_max"] = 150
(AQUI / "instancias.json").write_text(json.dumps({"mallas": mallas, "instancias": inst}, separators=(",", ":")))
print({n: len(v) for n, v in inst.items()})
