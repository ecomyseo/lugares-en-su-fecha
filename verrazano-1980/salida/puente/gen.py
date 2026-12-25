"""Puente Verrazano-Narrows (1980): accesos de Brooklyn y Staten Island, pórticos y tráfico. Python del sistema -> _trabajo/geo_lod*.pkl.
El eje y las rasantes están en eje.py; el puente colgante (torres, cables, celosía, anclajes), en obra80.py.
Después: blender -b -P exportar_glb.py  (glb + instancias.json + materiales.json) y  blender -b -P render.py."""
import json
import math
import pickle

import numpy as np

import obra80
from eje import ANG, AQUI, D, T1, T2, TERR, TERR_L, TRA, U_AN, U_FIN, UM, Obra, P, geo, suelo, zl, zu

# ---------------------------------------------------------------- tablero suspendido
COL3 = (0.0, 0.5)
COL2 = (0.5, 0.8125)
COL1 = (0.8125, 1.0)


def farola(O, grupo, base, hacia, lod):
    """La del tablero de 1964, con el fuste a 8,4 m sobre la calzada: es lo que asoma del pretil de la rampa en la foto de Hayes."""
    h = np.array([hacia[0], hacia[1], 0.0])
    h /= np.linalg.norm(h)
    base = np.asarray(base, float)
    obra80.baculo(O, grupo, base, base + [0, 0, 7.45], h, np.array([-h[1], h[0], 0.0]), lod)


# ---------------------------------------------------------------- pórticos y rótulos
def portico(O, p, rumbo, ancho_t, z, carteles, lod):
    """p: centro (x, y); rumbo: sentido de la marcha; ancho_t: semiancho; carteles: [(desfase lateral, índice del atlas)]."""
    h = np.array([rumbo[0], rumbo[1], 0.0])
    h /= np.linalg.norm(h)
    lat = np.array([h[1], -h[0], 0.0])               # a la derecha del conductor
    c = np.array([p[0], p[1], z])
    for s in (-1, 1):
        O.viga(O_G, "acero", c + lat * s * ancho_t, c + lat * s * ancho_t + [0, 0, 7.6], 0.35, 0.35)
    for dz in (6.3, 7.5):
        O.viga(O_G, "acero", c - lat * ancho_t + [0, 0, dz], c + lat * ancho_t + [0, 0, dz], 0.18, 0.18)
    if lod == 0:
        n = int(ancho_t * 2 / 1.2)
        for i in range(n):
            a = c - lat * ancho_t + lat * (i * 2 * ancho_t / n)
            b = a + lat * (2 * ancho_t / n)
            O.viga(O_G, "acero", a + [0, 0, 6.3 if i % 2 else 7.5], b + [0, 0, 7.5 if i % 2 else 6.3], 0.09, 0.09)
    for off, idx in carteles:
        m = c + lat * off - h * 0.25 + [0, 0, 6.9]
        v0, v1 = 1 - (idx + 1) * 0.25, 1 - idx * 0.25
        q = [m - lat * 3.6 - [0, 0, 1.5], m + lat * 3.6 - [0, 0, 1.5], m + lat * 3.6 + [0, 0, 1.5], m - lat * 3.6 + [0, 0, 1.5]]
        O.cara("rot", "rotulo", q, uvs=[(0, v0), (1, v0), (1, v1), (0, v1)])
        O.cara("rot", "acero", [a + h * 0.08 for a in q][::-1])


O_G = "tab"


def porticos(O, lod):
    for u, sentido, cart in ((-68.0, -1, (0, 1)), (58.0, 1, (2, 3)), (446.0, 1, (2, 3)), (452.0, -1, (0, 1))):
        t = -sentido * 5.9
        c = P(u, t, 0)[:2]
        portico(O, c, sentido * D, 6.0, float(zu(u)), [(0.0, cart[0])], lod)


# ---------------------------------------------------------------- accesos (vías de OSM)
# Rasante de cada vía: puntos (x, y, z) sacados de cotas.geojson junto a su traza. La calzada reversible de hoy (vías 6228411xx de OSM)
# no está: se abrió en 2017 y en foto1996 no hay nada en su sitio.
RAMPAS = {
    "38180795": [(-32, -122, 50.3), (-16, -119, 50.1), (-6, -114, 49.6), (39, -95, 47.9), (50, -90, 47.3), (96, -71, 45.2), (106, -67, 44.5), (152, -49, 42.5), (188, -33, 41)],
    "10670862": [(102, -47, 44.4), (59, -71, 46.9), (46, -78, 47.0), (3, -97, 48.8), (-10, -102, 49.5), (-20, -104, 50.0)],
    "46858872": [(-32, -123, 50.3), (-20, -104, 50.0)],
    "38095097": [(188, -33, 41), (206, -25, 40.2), (218, -19, 39.7), (224, -13, 39.2), (255, 8, 37.4), (276, 22, 36.3), (300, 40, 35.1), (321, 59, 33.5), (345, 84, 32.1), (362, 105, 31.4), (373, 119, 31)],
    "122625673": [(188, -33, 41), (206, -25, 40.2), (220, -19, 39.7), (234, -13, 39)],
    "959724578": [(234, -13, 39), (244, -5, 38.5), (296, 28, 35.9), (334, 58, 33.8)],
    "959742906": [(334, 58, 33.8), (341, 65, 33.5), (383, 109, 31.2), (417, 161, 28.4)],
    "38100096": [(417, 161, 28.4), (429, 185, 27.5), (453, 221, 25.9), (461, 233, 25.3), (487, 272, 23.4), (496, 283, 22.8), (524, 320, 20.8), (532, 332, 20.1), (551, 358, 18.7)],
    "222788077": [(417, 161, 28.4), (429, 185, 27.5), (446, 227, 26.3), (454, 253, 25.3), (465, 285, 24.2), (476, 310, 23.4), (482, 320, 23.0), (487, 327, 22.5)],
    "46858883": [(373, 119, 31), (382, 132, 30.9), (396, 155, 30.8), (410, 183, 31.6), (416, 186, 31.9), (432, 222, 33.0), (430, 270, 34.0), (389, 312, 33.4), (330, 311, 30.9), (289, 267, 28.1), (258, 214, 25.4), (250, 202, 24.8)],
    "122625735": [(267, 215, 25.7), (272, 221, 26.1), (303, 274, 28.6), (349, 313, 31.2), (406, 298, 33.3), (431, 244, 33.0), (420, 208, 31.9), (405, 197, 31.6), (377, 165, 30.8), (363, 149, 30.7), (351, 137, 30.8)],
    "46858882": [(351, 137, 30.8), (335, 123, 31.0), (314, 100, 31.9), (293, 80, 33.0), (253, 40, 36.3), (223, 13, 38.9), (191, -7, 40.8), (183, -12, 41.2), (156, -24, 42.0), (129, -39, 43.2), (114, -46, 43.9), (102, -47, 44.4)],
    "46858889": [(366, 231.5, 28.6), (359, 223, 29.3), (345, 210, 30.1), (310, 163, 32.4), (278, 109, 34.3), (263, 80, 36.0), (246, 57, 37.3), (205, 13, 39.7), (156, -22, 41.9), (129, -39, 43.2), (114, -46, 43.9), (102, -47, 44.4)],
    "38099934": [(267, 215, 25.7), (272, 221, 26.1), (303, 274, 28.6), (351, 309, 31.0), (407, 291, 33.2), (425, 235, 32.7), (411, 203, 31.7), (405, 197, 31.5), (354, 169, 29.0), (305, 131, 26.9), (274, 92, 27.4), (240, 45, 28.5), (223, 28, 28.7), (181, -6, 28.4)],
    "38099962": [(245, 6, 28.3), (256, 15, 28.3), (299, 55, 27.7), (314, 70, 27.4), (338, 96, 27.3), (353, 114, 27.9), (380, 147, 30.0), (392, 159, 30.8), (415, 196, 32.0), (432, 222, 33.0), (431, 244, 33.2), (430, 270, 34.0), (406, 298, 33.5), (389, 312, 33.2), (349, 313, 31.3), (330, 311, 30.8), (300, 280, 28.7), (289, 267, 28.0), (270, 227, 26.2), (258, 214, 25.4), (250, 202, 24.8)],
    "46858880": [(356, 240, 22.2), (341, 220, 23.2), (333, 207, 23.6), (317, 178, 23.8), (289, 124, 25.6), (258, 72, 27.6), (223, 28, 28.7), (181, -6, 28.4)],
    "122625693": [(181, -6, 28.4), (177, -11, 28.5), (123, -41, 31.2), (68, -66, 35.1), (13, -91, 39.0), (-28, -104, 41.5)],
    "46858871": [(-28.9, -104, 41.7), (-50.9, -113.4, 42.3)],
    "46858888": [(-25, -125, 41.7), (-7, -115, 40.8), (49, -91, 37.3), (105, -69, 33.3), (161, -43, 29.9)],
    "122625701": [(161, -40, 29.9), (217, -19, 28.7), (229, -6, 28.3), (271, 12, 26.7), (321, 47, 24.4), (361, 93, 22), (396, 141, 20.2), (426, 194, 19)],
    "1034276514": [(161, -40, 29.9), (218, -19, 28.7), (229, -6, 28.5), (245, 6, 28.3)],
    "122625729": [(250, 202, 24.8), (240, 174, 23.8), (228, 161, 22.7), (197, 109, 20.5), (166, 56, 18.8), (159, 45, 18.5), (135, 4, 17.3), (119, -21, 16.8)],
    "46858893": [(131, -26, 16.6), (141, -10, 16.9), (152, 9, 17.7), (169, 39, 18.5), (182, 62, 19.5), (192, 89, 20.5), (213, 116, 21.3), (242, 168, 23.8), (267, 215, 25.7)],
    "46858894": [(498, 436, 20.3), (483, 408, 21.3), (474, 386, 21.6), (460, 351, 21.9), (450, 333, 22.5)],
    "46868315": [(-17, -195, 10.7), (-26, -213, 11.0), (-35, -248, 10.7), (-38, -263, 10.2), (-35, -305, 9.1), (-31, -321, 8.3), (-25, -335, 7.4), (-15, -350, 6.4), (-11, -356, 5.9)],
    "46868317": [(-127, -9, 10.1), (-137, -23, 9.6), (-154, -48, 8.8), (-166, -62, 7.9)],
    "46868313": [(-162, -72, 7.9), (-145, -51, 9.0), (-132, -32, 9.5), (-122, -18, 9.8)],
    "46868312": [(29, -293, 8.1), (29, -271, 9.4), (28, -249, 9.9)],
}
# metros que cada tablero sigue por delante y por detrás de lo que OSM marca como puente: el modelo oficial del terreno baja en rampa
# junto a los estribos, y sin esto la calzada caía varios metros antes de empezar el tablero
PROLONGA = {"46868315": (19, 7), "46868312": (15, 18), "46868313": (15, 16), "46868317": (16, 13), "46858893": (13, 0), "122625729": (0, 11),
            "46858894": (0, 6), "222788077": (0, 5), "46858880": (43, 0), "46858889": (10.5, 0)}
LENTAS = {"38099934", "38099962", "46858883", "122625735", "46868315", "46868317", "46868313", "46868312", "46858894"}


def prolongar(d, v, alfinal, metros):
    """Puntos de la calzada que sigue al extremo del puente, hasta `metros`: por las vías de OSM que comparten el nudo, la que menos gira."""
    nod = d["nodos"]
    P2 = lambda n: np.array(geo.a_local(*nod[n]), float)
    ns = v["nodos"] if alfinal else v["nodos"][::-1]
    p, u = P2(ns[-1]), P2(ns[-1]) - P2(ns[-2])
    u /= np.linalg.norm(u)
    nudo, usadas, queda, out = ns[-1], {v["id"]}, metros, []
    while queda > 0.5:
        mejor = None
        for w in d["vias"]:
            if w["id"] in usadas or nudo not in (w["nodos"][0], w["nodos"][-1]) or not str(w["tags"].get("highway", "")).startswith(("motorway", "trunk", "primary", "secondary", "tertiary", "residential")):
                continue
            q = w["nodos"] if w["nodos"][0] == nudo else w["nodos"][::-1]
            e = P2(q[1]) - P2(q[0])
            c = float(e @ u / max(np.linalg.norm(e), 1e-9))
            if c > 0.8 and (mejor is None or c > mejor[0]):
                mejor = (c, w, q)
        if mejor is None:                                    # sin continuación en el mapa: recto
            out.append(p + u * queda)
            break
        usadas.add(mejor[1]["id"])
        for n in mejor[2][1:]:
            e = P2(n) - p
            l = float(np.linalg.norm(e))
            if l >= queda:
                out.append(p + e / l * queda)
                queda = 0
                break
            p, u, queda, nudo = P2(n), e / max(l, 1e-9), queda - l, n
            out.append(p)
    return out


def rasante(q, hs, hz):
    """Perfil suave que pasa por las cotas: se alisa la poligonal y se devuelve a las cotas lo que el alisado se comió."""
    o = np.argsort(hs)
    hs, hz = np.array(hs, float)[o], np.array(hz, float)[o]
    junta = np.r_[True, np.diff(hs) > 2.0]
    g = np.cumsum(junta) - 1
    hs, hz = np.bincount(g, hs) / np.bincount(g), np.bincount(g, hz) / np.bincount(g)

    def suave(z, n):
        z = z.copy()
        for _ in range(n):
            z[1:-1] = (z[:-2] + 2 * z[1:-1] + z[2:]) / 4
        return z

    z = suave(np.interp(q, hs, hz), 60)
    for _ in range(6):
        z += suave(np.interp(q, hs, hz - np.interp(hs, q, z)), 25)
    return z


def vias():
    d = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
    nod = d["nodos"]
    out = []
    for v in d["vias"]:
        i = str(v["id"])
        if i not in RAMPAS:
            continue
        p = np.array([geo.a_local(*nod[n]) for n in v["nodos"]], float)
        if i in ("46858871", "46858872", "46858888"):        # solo lo que queda tierra adentro del anclaje
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            q = np.arange(0, s[-1], 2.0)
            q = np.r_[q, s[-1]]
            p = np.column_stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])])
            p = p[(p - T1) @ D >= U_FIN - 0.5]
            if len(p) < 2:
                continue
        if i in PROLONGA:
            a, b = PROLONGA[i]
            p = np.vstack([np.array(prolongar(d, v, False, a)[::-1]).reshape(-1, 2), p, np.array(prolongar(d, v, True, b)).reshape(-1, 2)])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        n = max(2, int(math.ceil(s[-1] / 3.0)) + 1)
        q = np.linspace(0, s[-1], n)
        xy = np.column_stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])])
        # rasante: proyección de los puntos de cota sobre la traza
        hs, hz = [], []
        for x, y, z in RAMPAS[i]:
            k = int(np.argmin(np.hypot(xy[:, 0] - x, xy[:, 1] - y)))
            hs.append(q[k])
            hz.append(z)
        z = rasante(q, hs, hz)
        carriles = int(v["tags"].get("lanes", 1))
        ancho = {1: 7.0, 2: 9.6, 3: 12.2}[min(3, max(1, carriles))]
        tg = np.gradient(xy, axis=0)
        tg /= np.linalg.norm(tg, axis=1)[:, None]
        out.append({"id": i, "xy": xy, "z": z + 0.004 * len(out), "s": q, "tg": tg,
                    "lat": np.column_stack([tg[:, 1], -tg[:, 0]]), "w": ancho / 2, "an": np.full(n, ancho / 2), "carriles": min(3, carriles)})
    empalmar(out)
    enrasar(out)
    return out


def empalmar(vs, tramo=45.0):
    """Los bordes siguen sin escalón de una vía a la siguiente. En una bifurcación (o una unión) cada ramal arranca pegado al borde de fuera
    de la vía ancha y vuelve a su eje en 45 m; donde solo cambia el número de carriles, la estrecha se abre hasta el ancho de la otra."""
    mueve, abre = {}, {}
    for i, v in enumerate(vs):
        for e in (0, -1):
            fuera = v["tg"][e] * (1 if e else -1)
            ram = [(j, f) for j, o in enumerate(vs) if j != i for f in (0, -1)
                   if np.linalg.norm(o["xy"][f] - v["xy"][e]) < 1.0 and (o["tg"][f] * (-1 if f else 1)) @ fuera > 0.8 and o["w"] <= v["w"]]
            der = np.array([fuera[1], -fuera[0]])
            if len(ram) == 2:
                lejos = []
                for j, f in ram:
                    s = vs[j]["s"]
                    k = int(np.argmin(abs((s if f == 0 else s[-1] - s) - 40.0)))
                    lejos.append((vs[j]["xy"][k] - v["xy"][e]) @ der)
                for (j, f), lado in zip(ram, (1, -1) if lejos[0] > lejos[1] else (-1, 1)):
                    mueve[j, f] = lado * (v["w"] - vs[j]["w"]) * (1 if vs[j]["lat"][f] @ der > 0 else -1)
            elif len(ram) == 1 and vs[ram[0][0]]["w"] < v["w"]:
                abre[ram[0]] = v["w"]

    def peso(v, f, largo=None):
        s = v["s"] if f == 0 else v["s"][-1] - v["s"]
        x = np.clip(1 - s / (largo or min(tramo, v["s"][-1] * 0.6)), 0, 1)
        return x * x * (3 - 2 * x)

    for (j, f), m in mueve.items():
        v, otra = vs[j], (j, 0 if f else -1)
        p = peso(v, f, v["s"][-1] if otra in abre else None)
        v["xy"] = v["xy"] + v["lat"] * (m * p)[:, None]
        if otra in abre:                                 # se abre a la vez que vuelve a su eje: el borde de fuera sale recto
            v["an"] = v["w"] + (abre.pop(otra) - v["w"]) * (1 - p)
    for (j, f), w in abre.items():
        vs[j]["an"] = np.maximum(vs[j]["an"], vs[j]["w"] + (w - vs[j]["w"]) * peso(vs[j], f))
    print("empalmes: ramales", len(mueve), "ensanches", sum(float(np.ptp(v["an"])) > 0.01 for v in vs))


def enrasar(vs):
    """Donde dos ramales se solapan en planta casi al mismo nivel (incorporaciones) comparten rasante, sin escalón."""
    pares = []
    for i, v in enumerate(vs):
        for j, o in enumerate(vs):
            if i == j:
                continue
            d = np.hypot(v["xy"][:, None, 0] - o["xy"][None, :, 0], v["xy"][:, None, 1] - o["xy"][None, :, 1])
            k = d.argmin(1)
            m = (d[np.arange(len(k)), k] < v["w"] + o["w"] - 0.5) & (abs(v["z"] - o["z"][k]) < 1.8)
            pares.append((i, j, np.where(m)[0], k[m]))
    base = [v["z"].copy() for v in vs]
    for paso in range(160):
        for i, j, a, b in pares:
            vs[i]["z"][a] += (vs[j]["z"][b] - vs[i]["z"][a]) * 0.25
        if paso < 150:
            for v, b0 in zip(vs, base):                      # se alisa la corrección, no la rasante
                c = v["z"] - b0
                c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
                v["z"] = b0 + c


def dentro_de_otra(vs, i, p, z, margen=0.6, dz=3.0):
    for j, o in enumerate(vs):
        if j == i:
            continue
        d = np.hypot(o["xy"][:, 0] - p[0], o["xy"][:, 1] - p[1])
        k = int(np.argmin(d))
        if d[k] < o["an"][k] - margen and abs(o["z"][k] - z) < dz:
            return True
    return False


_calz = None


def en_calzada_suelo(p, r=1.6):
    """¿Cae (x, y) en una calle o autopista a ras de suelo? (OSM sin puentes ni túneles; la capa de calzadas
    del catastro incluye también las elevadas y no sirve para esto)."""
    global _calz
    if _calz is None:
        d = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
        tipos = {"motorway", "motorway_link", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "service"}
        a, b, w = [], [], []
        for v in d["vias"]:
            t = v["tags"]
            if t.get("highway") not in tipos or t.get("bridge") or t.get("tunnel"):
                continue
            q = np.array([geo.a_local(*d["nodos"][n]) for n in v["nodos"]], float)
            if q[:, 0].max() < -300 or q[:, 0].min() > 650 or q[:, 1].max() < -450 or q[:, 1].min() > 560:
                continue
            ancho = 2.5 if t["highway"] == "service" else max(1, int(str(t.get("lanes", 2)).split(";")[0])) * 1.75 + 0.5
            a += list(q[:-1])
            b += list(q[1:])
            w += [ancho] * (len(q) - 1)
        _calz = (np.array(a), np.array(b), np.array(w))
    a, b, w = _calz
    ab = b - a
    f = np.clip(((p - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-9), 0, 1)
    return bool((np.linalg.norm(a + ab * f[:, None] - p, axis=1) < w + r - 0.6).any())


# Pilares y vigas de los accesos, de la foto de Luther Z. Hayes desde Fort Hamilton (principios de 1964): pilares lisos de hormigón claro, de
# 3,0 m a lo largo y 1,5 m a través, uno bajo cada borde del tablero; encima, una traviesa de acero cuyo testero se ve entre las vigas de
# borde, que son lisas, de 2,5 m de canto y enrasadas con el pretil blanco. Las posiciones (metros a lo largo de cada vía) salen de cortar las
# aristas de los pilares de la foto con el borde de la rampa.
PILAS_FOTO = {"38180795": (78.9, 132.2, 168.9, 210.4), "122625673": (28.0,), "46858888": (201.0, 161.6), "122625701": (33.4,)}
LEVES = {"46868317", "46868313", "46868315", "46868312"}                     # pasos sobre la Belt Parkway: vigas bajas
CANTO, TRAVIESA = 2.5, 3.1
_pilas = None


def pisa_tablero(vs, i, p, z):
    """¿Atravesaría algún tablero más bajo un pilar que sube en p hasta z?"""
    for j, o in enumerate(vs):
        if j == i:
            continue
        d = np.hypot(o["xy"][:, 0] - p[0], o["xy"][:, 1] - p[1])
        k = int(np.argmin(d))
        if d[k] < o["an"][k] + 1.0 and o["z"][k] < z - 3.4:
            return True
    return False


def pilas_calc(vs):
    """Caballetes de dos pilares: los de la foto donde se ven y, en lo demás, cada 40 m, corridos hasta no pisar calzadas ni tableros
    inferiores. Si un pilar no cabe bajo su borde se abre hacia fuera y la traviesa llega hasta él."""
    global _pilas
    if _pilas is not None:
        return _pilas
    _pilas, puestas = [], []
    for i in sorted(range(len(vs)), key=lambda i: vs[i]["id"] not in PILAS_FOTO):
        v = vs[i]
        s, L, fijas = v["s"], v["s"][-1], PILAS_FOTO.get(v["id"], ())
        metas = [(m, True) for m in fijas]
        if fijas:
            metas += [(m, False) for m in (*np.arange(min(fijas) - 40, 5, -40), *np.arange(max(fijas) + 40, L - 4, 40))]
        else:
            metas = [(m, False) for m in np.arange(10.0, L - 4, 40.0)]
        for meta, fija in metas:
            mejor = None
            for corr in (0, 3, -3) if fija else (0, 3, -3, 6, -6, 9, -9, 12, -12):
                k = int(np.argmin(abs(s - meta - corr)))
                c, lat, z = v["xy"][k], v["lat"][k], float(v["z"][k])
                if any(np.linalg.norm(c - q) < 8 and abs(z - qz) < 3 for q, qz in puestas):
                    continue
                pil, coste = [], abs(corr) * 0.25
                for lado in (-1, 1):
                    for extra in np.arange(0, 9.1, 0.75):
                        o = lado * (v["an"][k] - 0.40 + extra)
                        p = c + lat * o
                        g = float(suelo(*p))
                        if z - g < 4.0:
                            break
                        if en_calzada_suelo(p) or pisa_tablero(vs, i, p, z):
                            continue
                        pil.append((o, p, g))
                        coste += extra
                        break
                    else:
                        coste += 14
                if pil and (mejor is None or coste < mejor[0]):
                    mejor = (coste, i, k, c, lat, z, pil)
            if mejor:
                _pilas.append(mejor[1:])
                puestas.append((mejor[3], mejor[5]))
    return _pilas


def mira(O, G, mat, q, n, **k):
    """Cara vuelta hacia n, con el mapeado del mundo."""
    q = [np.asarray(p, float) for p in q]
    O.cara(G, mat, q if np.cross(q[1] - q[0], q[2] - q[0]) @ n >= 0 else q[::-1], **k)


# Pretil: (hacia fuera desde el borde, sobre la calzada); con el labio de abajo que se ve en la foto
PRETIL = {0: [(0.02, -0.24), (0.20, -0.24), (0.20, -0.08), (0.13, -0.04), (0.10, 0.98), (-0.14, 0.98), (-0.20, 0.30), (-0.24, 0.0)],
          1: [(0.05, -0.24), (0.18, -0.24), (0.11, 0.98), (-0.14, 0.98), (-0.23, 0.0)],
          2: [(0.16, -0.24), (0.11, 0.98), (-0.14, 0.98), (-0.23, 0.0)]}


def accesos(O, vs, lod):
    paso = {0: 1, 1: 3, 2: 8}[lod]
    nudos = {(i, k) for i, k, *_ in pilas_calc(vs)}
    Z = np.array([0.0, 0.0, 1.0])
    for i, v in enumerate(vs):
        n = len(v["s"])
        idx = list(range(0, n - 1, paso)) + [n - 1]
        col = {1: COL1, 2: COL2, 3: COL3}[v["carriles"]]
        an, leve, antes = v["an"], v["id"] in LEVES, None
        alto = np.array([v["z"][k] - suelo(*v["xy"][k]) for k in range(n)])
        canto = np.full(n, 1.1) if leve else np.clip(alto - 2.0, 1.1, CANTO)
        E = lambda k, t, dz: np.array([v["xy"][k][0] + v["lat"][k][0] * t, v["xy"][k][1] + v["lat"][k][1] * t, float(v["z"][k]) + dz])
        B = lambda k, s, sale, dz: E(k, s * (an[k] + sale), dz)              # sobre el borde s, tantos metros hacia fuera
        for a, b in zip(idx[:-1], idx[1:]):
            ca, cb = v["xy"][a], v["xy"][b]
            m, lm, zm = (ca + cb) / 2, (v["lat"][a] + v["lat"][b]) / 2, float(v["z"][a] + v["z"][b]) / 2
            L3 = np.array([lm[0], lm[1], 0.0])
            O.cara("tab", "firme", [B(a, 1, 0, 0), B(a, -1, 0, 0), B(b, -1, 0, 0), B(b, 1, 0, 0)][::-1],
                   uvs=[(col[1], v["s"][a] / 15), (col[0], v["s"][a] / 15), (col[0], v["s"][b] / 15), (col[1], v["s"][b] / 15)][::-1])
            mira(O, "tab", "hormigon", [B(a, -1, 0, -0.4), B(b, -1, 0, -0.4), B(b, 1, 0, -0.4), B(a, 1, 0, -0.4)], -Z)
            bajo = zm - suelo(*m) < 4.0
            if antes is not None and antes != bajo and not en_calzada_suelo(ca, 0.5):       # frente del estribo
                f = [np.array([*B(a, s, 0, 0)[:2], h]) for s, h in ((-1, suelo(*ca) - 1), (1, suelo(*ca) - 1), (1, v["z"][a] - 0.3), (-1, v["z"][a] - 0.3))]
                O.cara("tab", "hormigon", f)
                O.cara("tab", "hormigon", f[::-1])
            antes = bajo
            ra, rb = ((0.36 if (i, k) in nudos and lod == 0 else 0.0) / max(1e-6, float(v["s"][b] - v["s"][a])) for k in (a, b))       # la viga se corta en la traviesa
            for s in (-1, 1):
                if dentro_de_otra(vs, i, m + lm * s * (an[a] + an[b]) / 2, zm):
                    continue
                for (o0, d0), (o1, d1) in zip(PRETIL[lod][:-1], PRETIL[lod][1:]):
                    mira(O, "tab", "pilar", [B(a, s, o0, d0), B(a, s, o1, d1), B(b, s, o1, d1), B(b, s, o0, d0)],
                         L3 * s * (d1 - d0) - Z * (o1 - o0), esc=6.0)
                if bajo:                             # estribo macizo donde el tablero llega al suelo
                    if not en_calzada_suelo(m, 0.5):
                        g = suelo(*m) - 1
                        mira(O, "tab", "hormigon", [np.array([*B(a, s, 0.05, 0)[:2], g]), np.array([*B(b, s, 0.05, 0)[:2], g]), B(b, s, 0.05, -0.2), B(a, s, 0.05, -0.2)], L3 * s)
                    continue
                F = lambda f, sale, dz, abajo=0.0: B(a, s, sale, dz - abajo * canto[a]) * (1 - f) + B(b, s, sale, dz - abajo * canto[b]) * f
                fa, fb = ra, 1 - rb
                fuera, dentro, ala, alma = 0.05, -0.03, 0.09, -0.42
                mira(O, "tab", "acero", [F(fa, fuera, -0.2), F(fb, fuera, -0.2), F(fb, fuera, -0.2, 1), F(fa, fuera, -0.2, 1)], L3 * s)
                mira(O, "tab", "acero", [F(fa, ala, -0.2, 1), F(fb, ala, -0.2, 1), F(fb, alma, -0.2, 1), F(fa, alma, -0.2, 1)], -Z)
                if lod == 2:
                    continue
                mira(O, "tab", "acero", [F(fa, dentro, -0.4), F(fb, dentro, -0.4), F(fb, dentro, -0.2, 1), F(fa, dentro, -0.2, 1)], -L3 * s)
                mira(O, "tab", "acero", [F(fa, ala, -0.2, 1), F(fb, ala, -0.2, 1), F(fb, ala, -0.14, 1), F(fa, ala, -0.14, 1)], L3 * s)
                mira(O, "tab", "acero", [F(fa, dentro, -0.14, 1), F(fb, dentro, -0.14, 1), F(fb, alma, -0.14, 1), F(fa, alma, -0.14, 1)], Z)
                for f, r, u in ((fa, ra, a), (fb, rb, b)):                    # canto cortado de la viga
                    if r:
                        mira(O, "tab", "acero", [F(f, fuera, -0.2), F(f, dentro, -0.2), F(f, dentro, -0.2, 1), F(f, fuera, -0.2, 1)],
                             np.array([*(v["tg"][u] * (-1 if u == a else 1)), 0.0]))
            if lod < 2 and not bajo:                 # largueros y vigas de piso, siempre en sombra
                h = 0.45 if leve else 0.62
                for t in (-0.52, 0.0, 0.52):
                    p, q = E(a, t * an[a], -0.4 - h / 2), E(b, t * an[b], -0.4 - h / 2)
                    ds = (q - p) / 2
                    lat = np.cross(Z, ds / np.linalg.norm(ds))
                    O.caja("tab", "acero", (p + q) / 2, ds, lat * 0.13, Z * h / 2, sin=(0, 1, 4))
                if lod == 0 and a % 2 == 0 and (i, a) not in nudos:
                    h = 0.6 if leve else 0.95
                    O.caja("tab", "acero", E(a, 0, -0.4 - h / 2), np.array([*v["lat"][a], 0.0]) * (an[a] - 0.04), np.array([*v["tg"][a], 0.0]) * 0.14, Z * h / 2, sin=(0, 1, 4))
        if v["s"][-1] > 90 and not leve:             # farolas cada 38 m; en la rampa sur, donde caen las de la foto
            for sk in np.arange(33.4 if v["id"] == "38180795" else 14.0, v["s"][-1] - 3, 38.0):
                k = int(np.argmin(abs(v["s"] - sk)))
                p = v["xy"][k] + v["lat"][k] * (an[k] - 0.02)
                if not dentro_de_otra(vs, i, p, v["z"][k], margen=-0.5, dz=10):
                    farola(O, "tab", (*p, v["z"][k] + 0.95), -v["lat"][k], lod)
    for i, k, c, lat, z, pil in pilas_calc(vs):      # caballetes
        v, w, leve = vs[i], float(vs[i]["an"][k]), vs[i]["id"] in LEVES
        T3, S3 = np.array([*v["tg"][k], 0.0]), np.array([*lat, 0.0])
        h = 1.2 if leve else float(np.clip(z - min(g for _, _, g in pil) - 2.9, 1.2, TRAVIESA))
        lo, hi = min([-(w + 0.07)] + [o - 0.35 for o, _, _ in pil]), max([w + 0.07] + [o + 0.35 for o, _, _ in pil])
        C = np.array([c[0], c[1], z - 0.42])
        medio, semi = C + S3 * (lo + hi) / 2, S3 * (hi - lo) / 2
        if lod == 0:
            O.caja("tab", "acero", medio - Z * h / 2, semi, T3 * 0.05, Z * h / 2, sin=(0, 1, 4, 5))
            for dz in (0.03, h - 0.03):
                O.caja("tab", "acero", medio - Z * dz, semi, T3 * 0.33, Z * 0.03, sin=(0, 1))
            for t, s in ((lo, -1), (hi, 1)):         # testero, con su rigidizador
                O.caja("tab", "acero", C + S3 * (t - s * 0.03) - Z * (h / 2 - 0.10), S3 * 0.03, T3 * 0.33, Z * (h / 2 + 0.10))
            for t in np.arange(lo + 1.6, hi - 1, 1.6):
                O.caja("tab", "acero", C + S3 * t - Z * h / 2, S3 * 0.012, T3 * 0.30, Z * (h / 2 - 0.06), sin=(4, 5))
        else:
            O.caja("tab", "acero", medio - Z * h / 2, semi, T3 * 0.33, Z * h / 2, sin=(4,))
        for o, p, g in pil:
            top = z - 0.42 - h
            a, b = (0.45, 0.6) if leve else (0.75, 1.5)      # medio a través y medio a lo largo
            if lod == 2:
                O.caja("pil", "pilar", (*p, (g - 1 + top) / 2), T3 * b, S3 * a, Z * (top - g + 1) / 2, sin=(4, 5), esc=6.0)
                continue
            top -= 0.24
            O.caja("pil", "acero", (*p, top + 0.12), T3 * 0.42, S3 * 0.34, Z * 0.12, sin=(4, 5))
            x = 0.045 if lod == 0 else 0.0           # arista achaflanada
            planta = [(b, -a + x), (b, a - x), (b - x, a), (-b + x, a), (-b, a - x), (-b, -a + x), (-b + x, -a), (b - x, -a)]
            if not x:
                planta = [(b, a), (-b, a), (-b, -a), (b, -a)]
            q = [np.array([*p, 0.0]) + T3 * e + S3 * f for e, f in planta]
            for (e0, f0), (e1, f1), p0, p1 in zip(planta, planta[1:] + planta[:1], q, q[1:] + q[:1]):
                mira(O, "pil", "pilar", [p0 + Z * (g - 1), p1 + Z * (g - 1), p1 + Z * top, p0 + Z * top], T3 * (e0 + e1) * a + S3 * (f0 + f1) * b, esc=6.0)
            mira(O, "pil", "pilar", [r + Z * top for r in q], Z, esc=6.0)


def acceso_staten(O, lod):
    """Viaducto de acceso de Staten Island: dos niveles sobre pilas desde el anclaje hasta donde toca tierra (contorno OSM)."""
    a, b = 2 * UM - U_FIN, 2 * UM - 640.0
    n = int((a - b) / 15)
    us = np.linspace(a, b, n + 1)
    for i in range(n):
        u0, u1 = us[i], us[i + 1]
        for z_de in (zu, zl):
            z0, z1 = float(z_de(u0)), float(z_de(u1))
            O.cara("tab", "firme", [P(u0, -11.8, z0), P(u0, 11.8, z0), P(u1, 11.8, z1), P(u1, -11.8, z1)],
                   uvs=[(0.5, 1), (0.0, 1), (0.0, 0), (0.5, 0)])
            O.cara("tab", "hormigon", [P(u0, -12, z0 - 0.4), P(u0, 12, z0 - 0.4), P(u1, 12, z1 - 0.4), P(u1, -12, z1 - 0.4)][::-1])
            for s in (-1, 1):
                O.viga("tab", "hormigon", P(u0, s * 11.9, z0 + 0.35), P(u1, s * 11.9, z1 + 0.35), 0.45, 1.3)
                O.viga("tab", "acero", P(u0, s * 8, z0 - 1.3), P(u1, s * 8, z1 - 1.3), 0.5, 1.8)
        if i % 3 == 1:
            for s in (-1, 1):
                p = P(u0, s * 9, 0)[:2]
                g = suelo(*p)
                top = float(zu(u0)) - 2.2
                if top - g > 2:
                    O.viga("pil", "hormigon", (*p, g - 1), (*p, top), 2.0, 2.0)
            for z_de in (zu, zl):
                z = float(z_de(u0)) - 2.8
                if z > suelo(*P(u0, 0, 0)[:2]):
                    O.viga("pil", "hormigon", P(u0, -10.5, z), P(u0, 10.5, z), 1.8, 1.2, tapas=True)


def construir(lod, vs):
    O = Obra()
    obra80.torre(O, lod)
    obra80.cables(O, lod)
    obra80.tablero(O, lod, farola)
    porticos(O, lod)
    obra80.anclaje(O, False, lod)
    obra80.anclaje(O, True, lod)
    accesos(O, vs, lod)
    acceso_staten(O, lod)
    return O.g


def trafico(vs):
    carriles = []
    for nivel, z_de, nom in (("sup", zu, "superior"), ("inf", zl, "inferior")):
        us = np.r_[np.arange(2 * UM - 640, U_AN, 30.0), U_AN]
        for sentido, nombre in ((1, "Brooklyn"), (-1, "Staten Island")):
            for c, t in enumerate((2.2, 5.9, 9.6)):
                pts = [[round(float(a), 2) for a in P(u, -sentido * t, float(z_de(u)))] for u in us]
                carriles.append({"id": f"puente_{nom}_{nombre}_{c + 1}", "nivel": nom, "sentido": f"hacia {nombre}",
                                 "velocidad_kmh": 72, "puntos": pts if sentido > 0 else pts[::-1]})
    for v in vs:
        if v["id"].startswith("622841"):             # calzada reversible: en 1980 no llevaba tráfico marcado
            continue
        n = v["carriles"]
        for c in range(n):
            off = (c - (n - 1) / 2) * 3.5
            idx = list(range(0, len(v["s"]), 3))
            if idx[-1] != len(v["s"]) - 1:
                idx.append(len(v["s"]) - 1)
            pts = [[round(float(a), 2) for a in (*(v["xy"][k] + v["lat"][k] * off), v["z"][k])] for k in idx]
            carriles.append({"id": f"via_{v['id']}_{c + 1}", "nivel": "acceso", "sentido": "orden de los puntos",
                             "velocidad_kmh": 40 if v["id"] in LENTAS else 64, "puntos": pts})
    (AQUI / "trafico.json").write_text(json.dumps({"unidades": "metros locales (geo.py), z de rodadura", "carriles": carriles}), encoding="utf-8")


if __name__ == "__main__":
    import texturas
    if not (TRA / "tex_dibujada").exists():          # las de tex/ ya son las fotográficas de tools/puente_foto.py: no se pisan
        texturas.todas(AQUI / "tex")
    vs = vias()
    trafico(vs)
    (AQUI / "pilares.json").write_text(json.dumps([[round(float(q), 3) for q in (*p, math.atan2(*vs[i]["tg"][k][::-1]), 3.8, 2.3)]
                                                   for i, k, *_, pil in pilas_calc(vs) for _, p, _ in pil]), encoding="utf-8")      # x, y, giro, largo y ancho con margen
    meta = {"torre": {"T1": T1.tolist(), "T2": T2.tolist(), "ang": ANG}}
    for lod in range(3):
        g = construir(lod, vs)
        tris = {k: sum(len(f) - 2 for f in m["f"]) for k, m in g.items()}
        total = sum(t * (2 if k == "torre" else 1) for k, t in tris.items())
        por = {}
        for k, t in tris.items():
            por[k.split("_")[0]] = por.get(k.split("_")[0], 0) + t
        print("lod", lod, "mallas", len(g), "triángulos", total, por)
        with open(TRA / f"geo_lod{lod}.pkl", "wb") as f:
            pickle.dump({k: {"o": m["o"].tolist(), "v": [p.tolist() for p in m["v"]], "f": m["f"], "uv": m["uv"], "m": m["m"], "s": m["s"]} for k, m in g.items()}, f, protocol=4)
    (TRA / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    print("caballetes", len(_pilas), "| de un solo pilar", sum(len(p[-1]) < 2 for p in _pilas), "| abiertos hacia fuera",
          sum(any(abs(o) > vs[p[0]]["an"][p[1]] for o, _, _ in p[-1]) for p in _pilas))
    # terreno y foto para los renders de comprobación (no se exportan)
    xs = np.arange(-990, 991, 6.0)
    X, Y = np.meshgrid(xs, xs)
    Z = TERR(X.ravel(), Y.ravel()).reshape(X.shape)
    xl = np.arange(-5900, 5901, 40.0)
    XL, YL = np.meshgrid(xl, xl)
    ZL = TERR_L(XL.ravel(), YL.ravel()).reshape(XL.shape)
    from scipy.ndimage import grey_opening
    ZL = grey_opening(np.where((ZL > 0) & (ZL < 135), ZL, 0), size=7)      # quita los picos falsos sobre el agua
    np.savez(TRA / "terreno.npz", xs=xs, Z=Z, xl=xl, ZL=ZL)
    geo.Foto().recorte(-990, -990, 990, 990, 2048).convert("RGB").save(TRA / "foto.jpg", quality=92)
