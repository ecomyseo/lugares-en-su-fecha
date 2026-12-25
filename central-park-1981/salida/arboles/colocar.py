"""python colocar.py : monta tex/lejos*.png y coloca árboles, matas, hojarasca y hierba -> instancias.json y arboles.json.

Posiciones: copas de la ortofoto de 1996 (inventario.py) y las cuatro filas del Mall. Especies: inventario de 1982
(datos/especies1981.md), repartidas por zonas y en rodales. Calles de fuera: censo de 1995. Ningún tronco en calzada,
senda, agua, edificio, roca ni bajo un arco (tools/suelo.py y datos/arcos.json). Se repite cuando cambie el suelo.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent.parent / "tools"))
import geo
import suelo

rng = np.random.default_rng(1981)
meta = json.loads((AQUI / "_trabajo/meta.json").read_text())

# ---------------------------------------------------------------- atlas del lod2 (dos de 8x8)
atlas = np.zeros((2, 2048, 2048, 4), np.uint8)
for nombre, m in meta.items():
    if not m["lejos"]:
        continue
    for i in range(3):
        a = np.array(Image.open(AQUI / "_trabajo" / f"{nombre}_{i}.png").convert("RGBA").resize((256, 256), Image.LANCZOS))
        op = a[..., 3] > 100
        _, (ii, jj) = ndimage.distance_transform_edt(~op, return_indices=True)
        a[..., :3] = np.clip(a[ii, jj, :3] * np.array((1.25, 1.22, 1.15)), 0, 255)   # las vistas traen sombra propia
        a[:2, :, 3] = a[:, :1, 3] = a[:, -1:, 3] = 0
        k = m["celda"] + i
        atlas[k // 64, (k % 64 // 8) * 256:(k % 64 // 8 + 1) * 256, (k % 8) * 256:(k % 8 + 1) * 256] = a
Image.fromarray(atlas[0], "RGBA").save(AQUI / "tex/lejos.png")
Image.fromarray(atlas[1], "RGBA").save(AQUI / "tex/lejos2.png")
del atlas

# ---------------------------------------------------------------- máscaras (rejilla de suelo.py, 0,25 m)
T = suelo._cargar()[1]
ALTO, ANCHO, R = suelo.ALTO, suelo.ANCHO, suelo.R
PROHIBIDO = [suelo.NOMBRES.index(n) for n in ("agua", "calzada", "bordillo", "edificio", "pista", "losa", "escalera", "adoquin", "senda",
                                              "herradura", "muro", "hormigon", "roca", "acera_hex")]
malo = np.isin(T, PROHIBIDO).astype(np.uint8)

# tableros y huecos de los arcos
arcos = json.loads((geo.RAIZ / "datos/arcos.json").read_text(encoding="utf-8"))["arcos"]
for q in arcos:
    if "u" not in q:
        continue
    u, v = np.array(q["u"], float), np.array(q["v"], float)
    c = np.array((q["x"], q["y"]), float)
    l, an = float(q.get("largo") or 10) / 2 + 1.0, float(q.get("ancho") or 10) / 2 + 2.0
    esq = np.array([c + u * l + v * an, c + u * l - v * an, c - u * l - v * an, c - u * l + v * an])
    cv2.fillPoly(malo, [np.round(suelo.pix(esq)).astype(np.int32)], 1)
# estatuas y fuentes
o = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
hitos = [p for p in o["puntos"] if p["tags"].get("tourism") == "artwork" or p["tags"].get("historic") in ("memorial", "monument")
         or p["tags"].get("amenity") == "fountain"]
for p in hitos:
    q = np.column_stack(geo.a_local(np.array([p["lon"]]), np.array([p["lat"]])))
    cv2.circle(malo, tuple(int(v) for v in np.round(suelo.pix(q))[0]), int(3.0 / R), 1, -1)
libre = cv2.distanceTransform((1 - malo).astype(np.uint8), cv2.DIST_L2, 5) * R
agua = T == suelo.AGUA
d_agua = cv2.distanceTransform((~agua).astype(np.uint8), cv2.DIST_L2, 5) * R


def celdas(x, y):
    a, b = suelo.ab(x, y)
    return (np.clip(((suelo.A1 - a) / R).astype(np.int64), 0, ALTO - 1), np.clip(((b - suelo.B0) / R).astype(np.int64), 0, ANCHO - 1))


def en(mapa, x, y):
    return mapa[celdas(np.asarray(x, float), np.asarray(y, float))]


def dentro_suelo(x, y):
    a, b = suelo.ab(x, y)
    return (a > suelo.A0) & (a < suelo.A1) & (b > suelo.B0) & (b < suelo.B1)


def ll(lat, lon):
    x, y = geo.a_local(np.array([lon]), np.array([lat]))
    return np.array((float(x[0]), float(y[0])))


# ---------------------------------------------------------------- contorno del parque
parque = None
for prop, g in geo.capa("parques"):
    for an in geo.anillos(g):
        e = an[0]
        if cv2.contourArea(e.astype(np.float32)) > 2.5e6:
            parque = e.astype(np.float32)
assert parque is not None, "falta el contorno de Central Park"
ab_p = np.column_stack(suelo.ab(parque[:, 0], parque[:, 1]))
centro_banda = ab_p[(ab_p[:, 0] > -900) & (ab_p[:, 0] < 900)]
B_OESTE, B_ESTE = float(np.percentile(centro_banda[centro_banda[:, 1] < 0][:, 1], 50)), float(np.percentile(centro_banda[centro_banda[:, 1] > 0][:, 1], 50))


def en_parque(x, y):
    return np.array([cv2.pointPolygonTest(parque, (float(i), float(j)), True) for i, j in zip(np.atleast_1d(x), np.atleast_1d(y))])


# ---------------------------------------------------------------- sitios
copas = np.array(json.loads((AQUI / "_trabajo/copas.json").read_text()), float)
x, y, rad, conif = copas.T
d_par = en_parque(x, y)                       # positivo dentro
keep = (d_par > -9) & dentro_suelo(x, y)      # los de la acera del parque sí; el resto de calles sale del censo
keep &= ~((rad < 2.6) & (rng.random(len(x)) < .8))       # motas sueltas y arbolado joven: en 1981 había poco
# The Mall
MA, MB = np.array((-87.5, -511.0)), np.array((-13.0, -250.0))
mu = (MB - MA) / np.linalg.norm(MB - MA)
mn = np.array((mu[1], -mu[0]))                # hacia el este
LMALL = float(np.linalg.norm(MB - MA))
s_m = (x - MA[0]) * mu[0] + (y - MA[1]) * mu[1]
o_m = (x - MA[0]) * mn[0] + (y - MA[1]) * mn[1]
keep &= ~((s_m > -4) & (s_m < LMALL + 4) & (np.abs(o_m) < 22))

sitios = []      # dict: x, y, r, zona, modelo/especie fijos
for i in np.nonzero(keep)[0]:
    sitios.append(dict(x=float(x[i]), y=float(y[i]), r=float(rad[i]), conif=bool(conif[i]), dpar=float(d_par[i]), seguro=True))

# las cuatro filas de olmos del Mall
for fila, off in enumerate((-16.8, -8.7, 8.7, 16.8)):
    s = 5.0 + (fila % 3) * 1.7
    while s < LMALL - 3:
        p = MA + mu * (s + rng.normal(0, .5)) + mn * (off + rng.normal(0, .45))
        caso = rng.random()
        hueco = caso < .07                    # bajas por la grafiosis
        joven = .07 <= caso < .12             # primeras replantaciones
        if not hueco:
            if joven:
                modelo, e, giro = "olmo_joven", rng.uniform(.8, 1.0), rng.uniform(0, 360)
            else:
                interior = abs(off) < 12
                modelo = str(rng.choice(["olmo_a", "olmo_b", "olmo_b", "olmo_a", "olmo_seco"], p=[.34, .22, .22, .17, .05]))
                e = rng.uniform(.92, 1.08) * (1.0 if interior else .94)
                # +x del modelo (su lado más largo) hacia el eje del paseo
                hacia = -mn * np.sign(off)
                giro = math.degrees(math.atan2(hacia[1], hacia[0])) + rng.uniform(-28, 28) if interior else rng.uniform(0, 360)
            sitios.append(dict(x=float(p[0]), y=float(p[1]), r=10.0, conif=False, dpar=99, seguro=False, especie="Ulmus americana",
                               modelo=modelo, esc=float(e), giro=float(giro), zona="mall"))
        s += rng.uniform(8.6, 10.2)

# ---------------------------------------------------------------- zonas
ramble = None
for v in o["vias"]:
    if v["id"] == "385883937":
        p = np.array([o["nodos"][n] for n in v["nodos"] if n in o["nodos"]])
        ramble = np.column_stack(geo.a_local(p[:, 0], p[:, 1])).astype(np.float32)
assert ramble is not None, "falta el contorno del Ramble"
CEREZOS = [(ll(40.77470, -73.97271), 45), (ll(40.77310, -73.96850), 55), (ll(40.77440, -73.96610), 50), (ll(40.78050, -73.96520), 75)]
PINETUM = [(ll(40.78360, -73.96790), 85)]
PRADERAS = [(ll(40.77153, -73.97508), 220), (ll(40.78133, -73.96657), 210), (ll(40.77009, -73.97701), 150)]


def zona_de(s):
    if "zona" in s:
        return s["zona"]
    p = np.array((s["x"], s["y"]))
    b = float(suelo.ab(s["x"], s["y"])[1])
    if s["dpar"] < 14 and (abs(b - B_OESTE) < 30 or abs(b - B_ESTE) < 30):
        return "muro"
    if any(np.linalg.norm(p - c) < r for c, r in PINETUM):
        return "pinetum"
    if any(np.linalg.norm(p - c) < r for c, r in CEREZOS):
        return "cerezos"
    if float(en(d_agua, *p)) < 11:
        return "orilla"
    if cv2.pointPolygonTest(ramble, (float(p[0]), float(p[1])), False) >= 0:
        return "ramble"
    if any(np.linalg.norm(p - c) < r for c, r in PRADERAS):
        return "pradera"
    return "bosque"


# especie: (porcentaje de 1982, modelos, {zona: multiplicador})
E = {
    "Prunus serotina": (18.7, ["cerezo_negro", "cerezo_negro_b"], dict(ramble=2.6, bosque=1.0, pradera=.25, orilla=.8)),
    "Robinia pseudoacacia": (7.2, ["robinia"], dict(ramble=1.8, bosque=1.0, pradera=.2)),
    "Quercus palustris": (6.7, ["roble"], dict(pradera=3.5, bosque=1.0, ramble=.3)),
    "Acer platanoides": (6.0, ["arce"], dict(pradera=1.8, ramble=.9)),
    "Ulmus americana": (5.9, ["olmo_c", "olmo_b", "olmo_c", "olmo_seco"], dict(ramble=.1, orilla=.3, bosque=.5, muro=30)),
    "Platanus acerifolia": (5.5, ["platano"], dict(pradera=2.5, ramble=.1, muro=12)),
    "Acer pseudoplatanus": (4.2, ["falso_platano"], dict(ramble=1.8)),
    "Fraxinus americana": (3.7, ["fresno"], dict(orilla=1.5)),
    "Quercus rubra": (3.3, ["roble_rojo"], dict(ramble=2.0)),
    "Ulmus procera": (2.3, ["olmo_ingles"], {}),
    "Ailanthus altissima": (2.2, ["ailanto"], dict(ramble=1.8, pradera=.2)),
    "Ginkgo biloba": (1.9, ["ginkgo"], dict(pradera=1.5, ramble=.2)),
    "Quercus cerris": (1.8, ["roble_turco"], dict(pradera=2.5, ramble=.3)),
    "Morus rubra": (1.7, ["morera"], dict(ramble=1.3)),
    "Celtis occidentalis": (1.7, ["almez"], dict(ramble=2.0)),
    "Prunus serrulata": (1.6, ["cerezo"], dict(cerezos=80, ramble=.02, bosque=.2)),
    "Sassafras albidum": (1.5, ["sasafras"], dict(ramble=2.6, pradera=.1)),
    "Carpinus caroliniana": (1.2, ["carpe"], dict(ramble=2.0, orilla=1.5, pradera=.1)),
    "Liquidambar styraciflua": (1.1, ["liquidambar"], dict(orilla=4)),
    "Tilia europaea": (1.1, ["tilo"], dict(pradera=3, ramble=.1)),
    "Pinus nigra": (1.4, ["pino"], dict(pinetum=300, ramble=.4)),
    "Tilia tomentosa": (1.0, ["tilo_plata"], dict(pradera=2.5)),
    "Fraxinus pennsylvanica": (0.8, ["fresno"], dict(orilla=2)),
    "Acer rubrum": (0.9, ["arce_rojo"], dict(orilla=3, ramble=1.5)),
    "Gleditsia triacanthos": (0.7, ["gleditsia"], {}),
    "Fagus sylvatica": (0.8, ["haya"], {}),
    "Liriodendron tulipifera": (0.6, ["tulipero"], dict(ramble=2)),
    "Salix babylonica": (0.5, ["sauce"], dict(orilla=45, bosque=.03, ramble=.03, pradera=.02, muro=0)),
    "Taxodium distichum": (0.15, ["cipres"], dict(orilla=40, bosque=.02, ramble=.05, muro=0)),
    "Cornus florida": (0.3, ["cornejo"], dict(ramble=4)),
}
ESPECIES = list(E)
CENSO_A_ESPECIE = {"Acer": "Acer platanoides", "Ulmus": "Ulmus americana", "Quercus": "Quercus palustris", "Tilia": "Tilia europaea",
                   "Platanus": "Platanus acerifolia", "Robinia": "Robinia pseudoacacia", "Gleditsia": "Gleditsia triacanthos",
                   "Ginkgo": "Ginkgo biloba", "Fraxinus": "Fraxinus pennsylvanica", "Ailanthus": "Ailanthus altissima",
                   "Prunus": "Prunus serrulata", "Morus": "Morus rubra", "Celtis": "Celtis occidentalis", "Sophora": "Robinia pseudoacacia"}

for s in sitios:
    s["zona"] = zona_de(s)
n = len(sitios)
zonas = [s["zona"] for s in sitios]
xy = np.array([(s["x"], s["y"]) for s in sitios])


def ruido(semilla, escala=28.0):
    g = np.random.default_rng(semilla).normal(0, 1, (128, 128))
    g = ndimage.gaussian_filter(g, 1.0, mode="wrap")
    g /= g.std()
    return ndimage.map_coordinates(g, [(xy[:, 1] / escala) % 128, (xy[:, 0] / escala) % 128], order=1, mode="wrap")


M = np.array([[E[sp][2].get(z, 1.0) for sp in ESPECIES] for z in zonas])
M *= np.exp(1.1 * np.column_stack([ruido(100 + k) for k in range(len(ESPECIES))]))    # rodales
objetivo = np.array([E[sp][0] for sp in ESPECIES], float)
objetivo /= objetivo.sum()
fijo = np.array(["especie" in s for s in sitios])
cuenta_fija = np.array([sum(1 for s in sitios if s.get("especie") == sp) for sp in ESPECIES], float)
quiero = np.maximum(objetivo * n - cuenta_fija, .2 * objetivo * n)
quiero *= (~fijo).sum() / quiero.sum()
peso = objetivo.copy()
for _ in range(60):
    P = M * peso
    P /= P.sum(1, keepdims=True)
    peso *= (quiero / np.maximum(P[~fijo].sum(0), 1e-9)) ** .6
P = M * peso
P /= P.sum(1, keepdims=True)
eleccion = (P.cumsum(1) < rng.random(n)[:, None]).sum(1).clip(0, len(ESPECIES) - 1)
for i, s in enumerate(sitios):
    if "especie" in s:
        continue
    sp = ESPECIES[eleccion[i]]
    if s["conif"]:
        sp = "Pinus nigra"
    s["especie"] = sp
    s["seguro"] = False
    mods = E[sp][1]
    s["modelo"] = mods[int(rng.integers(len(mods)))]
    if sp == "Ulmus americana" and s["zona"] == "muro":
        s["modelo"] = str(rng.choice(["olmo_c", "olmo_b", "olmo_seco"], p=[.55, .38, .07]))
    nom = meta[s["modelo"]]
    # el ancho detectado manda, amortiguado: en arboleda cerrada las copas se pisan
    e = .42 + .58 * (s["r"] * 1.2) / (nom["radio"] * .9)
    if s["modelo"].startswith("olmo") and s["r"] < 3.4:
        s["modelo"], e = "olmo_joven", .5 + s["r"] / 7
    s["esc"] = float(np.clip(e * rng.uniform(.9, 1.1), .5, 1.18))
    s["giro"] = float(rng.uniform(0, 360))

# ---------------------------------------------------------------- calles de fuera: censo de 1995
censo = json.loads((geo.DL / "arboles1995.json").read_text(encoding="utf-8"))
for a in censo:
    try:
        cx, cy = geo.de_pies(float(a["x"]), float(a["y"]))
        dbh = float(a.get("diameter") or 0)
    except (KeyError, ValueError):
        continue
    cx, cy = float(cx), float(cy)
    ca, cb = suelo.ab(cx, cy)
    if not (-1120 < ca < 1120 and -500 < cb < 500) or en_parque(cx, cy)[0] > -9 or str(a.get("condition", "")).lower() == "dead" or dbh < 5:
        continue
    genero = str(a.get("spc_latin", "")).split(" ")[0].title()
    sp = CENSO_A_ESPECIE.get(genero, "Platanus acerifolia")
    m = "olmo_joven" if sp == "Ulmus americana" and dbh < 14 else E[sp][1][0]
    alto = 3.5 + 1.9 * dbh ** .68
    sitios.append(dict(x=cx, y=cy, r=alto / 4, zona="calle", especie=sp, modelo=m, seguro=False, giro=float(rng.uniform(0, 360)),
                       esc=float(np.clip(alto / meta[m]["alto"], .35, 1.0)), dpar=-99, conif=False))


# ---------------------------------------------------------------- colocar sin pisar nada
def hueco_libre(px, py, margen, busca, permitido=None):
    i, j = celdas(px, py)
    mapa = libre if permitido is None else permitido
    if mapa[i, j] >= margen:
        return px, py
    r = int(busca / R)
    sub = mapa[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1]
    ii, jj = np.nonzero(sub >= margen + .05)
    if not len(ii):
        return None
    ii, jj = ii + max(0, i - r), jj + max(0, j - r)
    k = np.argmin((ii - i) ** 2 + (jj - j) ** 2)
    if math.hypot(ii[k] - i, jj[k] - j) * R > busca:
        return None
    a, b = suelo.A1 - (ii[k] + .5) * R, suelo.B0 + (jj[k] + .5) * R
    q = suelo.xy(a, b)
    return float(q[0]), float(q[1])


# aceras (junto al muro y en las calles sí llevan árboles en alcorque)
libre_acera = cv2.distanceTransform((1 - (malo & (T != suelo.ACERA_HEX) & (T != suelo.HORMIGON))).astype(np.uint8), cv2.DIST_L2, 5) * R
# en las calles de fuera, solo aceras de verdad junto a los edificios (4 m o más de ancho): la raya central pintada también es HORMIGON
acera_fuera = cv2.morphologyEx((T == suelo.HORMIGON).astype(np.uint8), cv2.MORPH_OPEN, np.ones((int(3.5 / R),) * 2, np.uint8))
libre_calle = cv2.distanceTransform(acera_fuera, cv2.DIST_L2, 5) * R
puestos, quitados, movidos = [], Counter(), []
rejilla = {}
for s in sorted(sitios, key=lambda s: (s["zona"] != "mall", -s["r"])):
    tr = meta[s["modelo"]]["tronco"] * s["esc"]
    margen = max(.45, tr * 1.3 + .2)
    perm = {"muro": libre_acera, "calle": libre_calle}.get(s["zona"])
    q = hueco_libre(s["x"], s["y"], margen, {"mall": 2.5, "calle": 16.0}.get(s["zona"], 3.5), perm)
    if q is None:
        quitados[s["zona"] + " sin sitio"] += 1
        continue
    k = (int(q[0] // 3), int(q[1] // 3))
    if any(math.hypot(q[0] - w, q[1] - z) < 2.6 for di in (-1, 0, 1) for dj in (-1, 0, 1) for w, z in rejilla.get((k[0] + di, k[1] + dj), ())):
        quitados["troncos juntos"] += 1
        continue
    rejilla.setdefault(k, []).append(q)
    d = math.hypot(q[0] - s["x"], q[1] - s["y"])
    if d > .05:
        movidos.append(d)
    s["x"], s["y"] = q
    puestos.append(s)

# auditoría del 25/12/2026: mirados uno a uno en las aéreas de 1996 y 2001, ahí no hay árbol (pradera, agua o tejado)
FUERA = cKDTree(np.array(json.loads((geo.RAIZ / "datos/arboles_fuera.json").read_text(encoding="utf-8"))["fuera"]))
antes = len(puestos)
puestos = [s for s in puestos if s["zona"] == "calle" or FUERA.query((s["x"], s["y"]))[0] > .05]
quitados["sin árbol en las aéreas"] = antes - len(puestos)

inst = {}


def mete(nombre, px, py, z, giro, e):
    inst.setdefault(nombre, []).append([round(float(px), 2), round(float(py), 2), round(float(z), 3), round(float(giro) % 360, 1), round(float(e), 2)])


zs = suelo.altura(np.array([s["x"] for s in puestos]), np.array([s["y"] for s in puestos]))
for s, z in zip(puestos, zs):
    mete(s["modelo"], s["x"], s["y"], z - .1, s["giro"], s["esc"])
tronco = np.array([(s["x"], s["y"]) for s in puestos])
kd = cKDTree(tronco)

# ---------------------------------------------------------------- sotobosque, matas de orilla
suave_t = [suelo.CESPED, suelo.TIERRA, suelo.ARENA]
blando = np.isin(T, suave_t) & (libre > .5)


def mata(nombre, px, py, e, hundir=.1):
    mete(nombre, px, py, float(suelo.altura(px, py)) - hundir, rng.uniform(0, 360), e)


nm = 0
for s in puestos:
    cuantas = {"ramble": 2.6, "orilla": .9, "cerezos": .1, "bosque": .35, "muro": .15}.get(s["zona"], 0)
    for _ in range(int(cuantas) + (rng.random() < cuantas % 1)):
        a, d = rng.uniform(0, 6.283), rng.uniform(1.4, 5.0)
        px, py = s["x"] + d * math.cos(a), s["y"] + d * math.sin(a)
        if en(blando, px, py) and en(libre, px, py) > 1.0:
            mata("arbusto" if rng.random() < .82 else "arbusto_rojo", px, py, rng.uniform(.4, 1.15))
            nm += 1


def puntos_en(mascara, cuantos):
    """Puntos al azar dentro de una máscara de la rejilla de suelo."""
    ii, jj = np.nonzero(mascara)
    if not len(ii) or cuantos <= 0:
        return np.zeros((0, 2))
    k = rng.integers(0, len(ii), int(cuantos))
    q = suelo.xy(suelo.A1 - (ii[k] + rng.random(len(k))) * R, suelo.B0 + (jj[k] + rng.random(len(k))) * R)
    return np.column_stack(q)


orilla = blando & (d_agua > .4) & (d_agua < 2.6)
for c in puntos_en(orilla, 1100):           # en 1981 las orillas tenían rodales de matorral y tramos pelados
    for _ in range(int(rng.integers(1, 6))):
        p = c + rng.normal(0, 1.3, 2)
        if en(orilla, *p):
            mata("arbusto" if rng.random() < .75 else "arbusto_rojo", p[0], p[1], rng.uniform(.35, 1.0))

# ---------------------------------------------------------------- hojarasca
AMARILLAS = ("olmo", "arce", "fresno", "ailanto", "robinia", "almez", "sasafras", "cerezo", "tilo", "platano", "morera")


def llano(nombre, p, giro, e, ax, ay):
    u = np.array((math.cos(giro), math.sin(giro)))
    v = np.array((-u[1], u[0]))
    q = np.array([p, p + u * ax * e * .8 + v * ay * e * .8, p + u * ax * e * .8 - v * ay * e * .8,
                  p - u * ax * e * .8 + v * ay * e * .8, p - u * ax * e * .8 - v * ay * e * .8])
    z = suelo.altura(q[:, 0], q[:, 1])
    if z.max() - z.min() > .09 or en(agua, q[:, 0], q[:, 1]).any() or en(T, *p) in (suelo.EDIFICIO, suelo.ESCALERA, suelo.MURO):
        return
    mete(nombre, p[0], p[1], (z.max() + z.mean()) / 2 + .004, math.degrees(giro), e)


for s in puestos:
    if s["zona"] == "calle" or not s["modelo"].startswith(AMARILLAS):
        veces = int(rng.integers(1, 3))
    else:
        veces = 3 if s["zona"] == "mall" else 4
    r = meta[s["modelo"]]["radio"] * s["esc"]
    for _ in range(veces):
        a, d = rng.uniform(0, 6.283), rng.uniform(0, r * .75)
        llano("hojarasca", np.array((s["x"] + d * math.cos(a), s["y"] + d * math.sin(a))), rng.uniform(0, 6.283), rng.uniform(.6, 1.35), 1, 1)

# hojas sueltas sobre el paseo del Mall, mas hacia los lados
for _ in range(1500):
    lado = rng.choice((-1, 1)) * (6.2 - abs(rng.normal(0, 1.6)))
    p = MA + mu * rng.uniform(0, LMALL) + mn * lado
    llano("hojarasca", p, rng.uniform(0, 6.283), rng.uniform(.35, .95), 1, 1)

# regueros contra el bordillo, y contra el borde de las sendas
calz = T == suelo.CALZADA
borde = calz & (cv2.dilate((T == suelo.BORDILLO).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
senda = np.isin(T, [suelo.SENDA])
borde_s = senda & (cv2.dilate(np.isin(T, suave_t).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
for mascara, otro, cuantos, radio_arbol in ((borde, T == suelo.BORDILLO, 9000, 9), (borde_s, np.isin(T, suave_t), 7000, 7)):
    pts = puntos_en(mascara, cuantos * 2)
    if not len(pts):
        continue
    cerca = kd.query(pts)[0] < radio_arbol
    pts = pts[cerca][:cuantos]
    gy, gx = np.gradient(ndimage.uniform_filter(otro.astype(np.float32), 7))
    ii, jj = celdas(pts[:, 0], pts[:, 1])
    for p, i, j in zip(pts, ii, jj):
        # gradiente de la rejilla (a, b) -> x, y
        ga, gb = -gy[i, j], gx[i, j]
        g = suelo.U * ga + suelo.W * gb
        L = math.hypot(*g)
        if L < 1e-5:
            continue
        giro = math.atan2(g[1], g[0]) + math.pi / 2 + rng.uniform(-.08, .08)
        llano("hojarasca_bordillo", p - g / L * rng.uniform(0, .16), giro, rng.uniform(.55, 1.1), 1.2, .28)

# ---------------------------------------------------------------- hierba sin segar: orillas, pie de rocas y muros, sotobosque
duro = np.isin(T, [suelo.ROCA, suelo.MURO])
d_duro = cv2.distanceTransform((~duro).astype(np.uint8), cv2.DIST_L2, 5) * R
cesp = (T == suelo.CESPED) & (libre > .25)
ram = np.zeros((ALTO, ANCHO), np.uint8)
cv2.fillPoly(ram, [np.round(suelo.pix(ramble)).astype(np.int32)], 1)
for mascara, cuantos, mezcla in ((cesp & (d_agua > .25) & (d_agua < 1.6), 7000, (.15, .35, .5)),
                                 (cesp & (d_duro < .5), 5000, (.4, .4, .2)),
                                 (cesp & (ram > 0), 5000, (.3, .4, .3))):
    centros = puntos_en(mascara, cuantos // 4)        # en rodales: una mata suelta delata el modelo
    pts = np.repeat(centros, 4, 0) + rng.normal(0, .3, (len(centros) * 4, 2))
    pts = pts[en(T, pts[:, 0], pts[:, 1]) == suelo.CESPED]
    cual = rng.choice(3, len(pts), p=mezcla)
    z = suelo.altura(pts[:, 0], pts[:, 1])
    for p, k, h in zip(pts, cual, z):
        mete(("hierba_a", "hierba_b", "hierba_c")[k], p[0], p[1], h - .02, rng.uniform(0, 360), rng.uniform(.5, 1.15))

# ---------------------------------------------------------------- salida
mallas = {}
for nombre in inst:
    if nombre.startswith("hojarasca"):
        mallas[nombre] = {"lods": 1, "colision": "ninguna", "sombra": False, "distancia_max": 70}
    elif nombre.startswith("hierba"):
        mallas[nombre] = {"lods": 1, "colision": "ninguna", "sombra": False, "distancia_max": 45}
    elif nombre.startswith("arbusto"):
        mallas[nombre] = {"lods": 2, "colision": "ninguna", "sombra": True, "distancia_max": 160, "pantallas": [1.0, 0.12]}
    else:
        mallas[nombre] = {"lods": 3, "colision": "ninguna", "sombra": True, "distancia_max": 0, "pantallas": [1.0, 0.6, 0.18]}
(AQUI / "instancias.json").write_text(json.dumps({"mallas": mallas, "instancias": inst}, separators=(",", ":")))
(AQUI / "arboles.json").write_text(json.dumps([{"x": round(s["x"], 2), "y": round(s["y"], 2), "especie": s["especie"], "modelo": s["modelo"],
                                                "alto_m": round(meta[s["modelo"]]["alto"] * s["esc"], 1),
                                                "copa_m": round(2 * meta[s["modelo"]]["radio"] * .85 * s["esc"], 1), "zona": s["zona"],
                                                "seguro": bool(s["seguro"])} for s in puestos], separators=(",", ":")), encoding="utf-8")
en_p = [s for s in puestos if s["zona"] != "calle"]
por_sp = Counter(s["especie"] for s in en_p)
fallos = sum(1 for s in puestos if en(T, s["x"], s["y"]) in PROHIBIDO and not (s["zona"] in ("muro", "calle") and en(T, s["x"], s["y"]) in (suelo.ACERA_HEX, suelo.HORMIGON)))
informe = {"arboles": len(puestos), "en_parque": len(en_p), "de_censo": len(puestos) - len(en_p),
           "movidos": len(movidos), "movido_medio_m": round(float(np.mean(movidos)), 2), "quitados": dict(quitados),
           "porcentaje_por_especie": {k: round(100 * v / len(en_p), 1) for k, v in por_sp.most_common()},
           "zonas": dict(Counter(s["zona"] for s in puestos)), "instancias": {k: len(v) for k, v in inst.items()},
           "troncos_en_suelo_prohibido": int(fallos), "suelo": "altura.npz" if (geo.RAIZ / "salida/suelo/altura.npz").exists() else "provisional"}
(AQUI / "_trabajo/colocacion.json").write_text(json.dumps(informe, indent=1))
print(json.dumps(informe))
