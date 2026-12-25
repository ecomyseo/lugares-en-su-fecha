"""Suelo, paso 1: plano de 1981. Rasteriza capas oficiales, OSM y los calcos de foto1951/foto1996, calcula las cotas y deja
salida/suelo/altura.npz (lo usa tools/suelo.py) y salida/suelo/_trabajo/trabajo.npz + planas.json (lo usa blender/suelo_malla.py).

    python -X utf8 tools/suelo_plano.py          (repetir cuando cambie datos/arcos.json)
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
import geo
import suelo as S_
from suelo import (A0, A1, ALTO, ANCHO, B0, B1, R)

SAL = geo.RAIZ / "salida/suelo"
(SAL / "_trabajo").mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(1981)
M_A, M_B = ALTO // 2, ANCHO // 2                    # rejilla de alturas (0,5 m)


def cv_(p, r=R):
    return np.round(S_.pix(np.asarray(p, float), r) * 8).astype(np.int32)


def mascara(polis):
    m = np.zeros((ALTO, ANCHO), np.uint8)
    for poli in polis:
        cv2.fillPoly(m, [cv_(a) for a in poli], 1, cv2.LINE_8, 3)
    return m > 0


def lineas_m(ls, ancho, m=None):
    m = np.zeros((ALTO, ANCHO), np.uint8) if m is None else m
    for l in ls:
        cv2.polylines(m, [cv_(l)], False, 1, max(1, int(round(ancho / R))), cv2.LINE_8, 3)
    return m


def dilata(m, metros):
    """Ensanchado circular por transformada de distancia."""
    return cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 3) <= metros / R


def ruido(celda, semilla):
    """Ruido de valor suave (0..1) sobre el ráster de tipos, con manchas de `celda` metros."""
    g = np.random.default_rng(semilla)
    h, w = int(ALTO * R / celda) + 3, int(ANCHO * R / celda) + 3
    return cv2.resize(g.random((h, w), np.float32), (ANCHO, ALTO), interpolation=cv2.INTER_CUBIC)


def capa_polis(n, filtro=None):
    return [q for p, g in geo.capa(n) if filtro is None or filtro(p) for q in geo.anillos(g)]


osm = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))


def xy(v):
    q = np.array([osm["nodos"][k] for k in v["nodos"] if k in osm["nodos"]])
    return np.column_stack(geo.a_local(q[:, 0], q[:, 1]))


VIAS = [(v["id"], v["tags"], xy(v)) for v in osm["vias"] if sum(k in osm["nodos"] for k in v["nodos"]) > 1]


def calco(pts, x0, y1, k):
    """Puntos en píxeles de un recorte de ortofoto (esquina NO en x0, y1; k píxeles por metro) -> metros."""
    q = np.array(pts, float)
    return np.column_stack([x0 + q[:, 0] / k, y1 - q[:, 1] / k])


def suave(q, n=4, cerrada=True):
    """Catmull-Rom: redondea un calco."""
    q = np.asarray(q, float)
    if cerrada:
        q = np.vstack([q[-1], q, q[:2]])
    else:
        q = np.vstack([q[0], q, q[-1]])
    out = []
    for p0, p1, p2, p3 in zip(q, q[1:], q[2:], q[3:]):
        for t in np.arange(n) / n:
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not cerrada:
        out.append(q[-2])
    return np.array(out)


# ------------------------------------------------------------------ calcos de 1981
# Great Lawn: óvalo y sus sendas, foto1951 (recorte x 100..700, y 450..1050 a 1100 px)
L51 = lambda p: calco(p, 100, 1050, 1100 / 600)
GL_OVALO = suave(L51([(560, 281), (620, 288), (680, 312), (720, 345), (752, 385), (768, 430), (770, 490), (755, 560), (730, 630), (695, 700),
                      (655, 765), (610, 810), (560, 845), (510, 865), (470, 873), (420, 870), (380, 858), (340, 830), (310, 780), (296, 730),
                      (295, 670), (305, 610), (325, 545), (355, 470), (395, 410), (440, 350), (490, 305), (530, 285)]))
GL_SENDAS = [suave(L51(p), 6, False) for p in (
    [(302, 740), (270, 715), (215, 710), (165, 690), (110, 678)], [(295, 650), (260, 690), (215, 715)], [(440, 345), (432, 290), (418, 255), (385, 232), (355, 170), (345, 100)],
    [(525, 284), (470, 268), (420, 258)], [(470, 873), (560, 888), (640, 930), (680, 978)], [(610, 810), (598, 865), (615, 905), (645, 935)],
    [(766, 400), (800, 440), (835, 470), (910, 490), (1000, 495), (1070, 500)], [(752, 380), (790, 390), (815, 420), (835, 468)],
    [(835, 470), (800, 520), (735, 590), (700, 690), (665, 800), (655, 940)])]
GL_CAMPOS = L51([(525, 362), (712, 436), (440, 520), (625, 630), (362, 715), (532, 755)])
# Belvedere Lake, foto1951 (recorte x 100..450, y 420..700 a 1100 px)
LG = lambda p: calco(p, 100, 700, 1100 / 350)
BELVEDERE = suave(LG([(283, 352), (300, 330), (345, 292), (368, 266), (395, 265), (430, 285), (470, 308), (515, 325), (555, 345), (590, 372),
                      (612, 400), (640, 425), (690, 445), (740, 458), (780, 468), (815, 485), (838, 510), (850, 540), (856, 570), (845, 590),
                      (820, 600), (800, 620), (785, 650), (775, 682), (740, 675), (690, 655), (640, 632), (612, 612), (590, 585), (555, 565),
                      (500, 540), (440, 528), (405, 520), (390, 495), (370, 500), (345, 505), (325, 490), (322, 440), (305, 410), (290, 385)]), 3)
LAGO_SENDAS = [suave(LG(p), 6, False) for p in (
    [(330, 585), (400, 615), (460, 640), (560, 650), (620, 668), (720, 710), (800, 745), (900, 800), (930, 845)],
    [(255, 250), (300, 285), (380, 260), (440, 290), (520, 320), (580, 355), (630, 405), (700, 440), (800, 462), (860, 505), (895, 560), (890, 620), (860, 660), (800, 745)])]
# Sheep Meadow y campos de Heckscher, foto1996 (recorte x -750..750, y -1150..0 a 1300 px)
F96 = lambda p: calco(p, -750, 0, 1300 / 1500)
SHEEP = suave(F96([(282, 195), (330, 172), (385, 168), (420, 190), (465, 185), (490, 215), (502, 250), (470, 280), (465, 330), (475, 350),
                   (465, 385), (430, 375), (405, 380), (360, 345), (300, 310), (290, 290), (298, 260), (275, 235)]), 3)
HECKSCHER = F96([(216, 388), (268, 410), (193, 450), (300, 458), (251, 488), (150, 464)])


def circulo(c, r, n=40, ini=0.0, fin=2 * math.pi):
    t = np.linspace(ini, fin, n)
    return np.column_stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)])


# ------------------------------------------------------------------ parque y ciudad
parques = [(p, q) for p, g in geo.capa("parques") for q in geo.anillos(g) if p.get("park_name") == "Central Park"]
PARQUE_P = max(parques, key=lambda pq: abs(cv2.contourArea(pq[1][0].astype(np.float32))))[1]
parque = mascara([PARQUE_P])
tipo = np.where(parque, S_.CESPED, S_.HORMIGON).astype(np.uint8)


def poner(m, valor):
    tipo[m] = valor


# bosque: suelo de hojarasca bajo los árboles
poner(mascara([[q] for _, t, q in VIAS if t.get("natural") == "wood" and len(q) > 2]) & parque, S_.BOSQUE)
poner(mascara([[q] for _, t, q in VIAS if t.get("natural") == "scrub" and len(q) > 2]) & parque, S_.BOSQUE)

# calvas de tierra: manchas irregulares, más en el Mall y en las praderas pisadas
n1 = ruido(14.0, 1)
n1 += 0.55 * ruido(3.5, 2)
n1 += 0.28 * ruido(0.9, 3)
poner((tipo == S_.CESPED) & (n1 > 1.33), S_.TIERRA)
mall = np.array([geo.a_local(-73.97262, 40.76985), geo.a_local(-73.97105, 40.77265)], float)
m_mall = lineas_m([mall], 58.0) > 0
poner(m_mall & parque & (n1 > 0.78), S_.TIERRA)

# Great Lawn pelado y polvoriento tras los conciertos: dentro del óvalo manda la tierra
gl = mascara([[GL_OVALO]])
n2 = ruido(22.0, 4)
n2 += 0.6 * ruido(6.0, 5)
n2 += 0.3 * ruido(1.3, 6)
poner(gl, S_.CESPED)
poner(gl & (n2 > 0.93), S_.TIERRA)
for c in GL_CAMPOS:
    poner(mascara([[circulo(c, 15.0)]]), S_.TIERRA)
for c in HECKSCHER:
    poner(mascara([[circulo(c, 22.0)]]), S_.TIERRA)
    poner(dilata(mascara([[circulo(c, 22.0)]]), 7.0) & (tipo == S_.CESPED) & (n1 > 1.0), S_.TIERRA)
m_sheep = mascara([[SHEEP]])
poner(m_sheep, S_.PRADERA)
del n2, gl

# ------------------------------------------------------------------ sendas
zona_gl = dilata(mascara([[GL_OVALO]]) | mascara([[BELVEDERE]]), 14.0)
ramble = mascara([[np.column_stack(geo.a_local(np.array([-73.9724, -73.9690, -73.9668, -73.9682, -73.9712]), np.array([40.7762, 40.7752, 40.7778, 40.7793, 40.7789])))]])

sendas = np.zeros((ALTO, ANCHO), np.uint8)
s_tierra, plazas, losas, herradura, escaleras = (np.zeros((ALTO, ANCHO), np.uint8) for _ in range(5))
lista_escaleras, cruces, puntos_senda = [], [], []
bx, by = (float(v) for v in geo.a_local(-73.97095, 40.77405))              # terraza de Bethesda
for ident, t, q in VIAS:
    h = t.get("highway")
    if not h or t.get("bridge") or t.get("tunnel") or t.get("indoor") == "yes":
        continue
    if t.get("footway") == "crossing":
        cruces.append(q.round(2).tolist())
        continue
    if t.get("footway") == "sidewalk":
        continue
    cerrada = len(q) > 3 and np.hypot(*(q[0] - q[-1])) < 0.1
    if h == "pedestrian" and cerrada:
        dest = losas if np.hypot(*(q.mean(0) - (bx, by))) < 75 else plazas
        cv2.fillPoly(dest, [cv_(q)], 1, cv2.LINE_8, 3)
        continue
    try:
        ancho = float(t.get("width", "").split()[0])
    except (ValueError, IndexError):
        ancho = {"footway": 2.8, "path": 1.9, "pedestrian": 6.0, "steps": 3.0, "bridleway": 4.2, "cycleway": 3.0}.get(h, 0)
    if h == "steps":
        lineas_m([q], min(ancho, 8.0), escaleras)
        lista_escaleras.append({"p": q.round(2).tolist(), "ancho": min(ancho, 8.0)})
    elif h == "bridleway":
        lineas_m([q], ancho, herradura)
    elif h in ("footway", "path", "pedestrian"):
        tierra = t.get("surface") in ("dirt", "ground", "unpaved", "woodchips", "gravel", "fine_gravel", "compacted", "earth", "mud")
        c = q.mean(0)
        i, j = np.clip(np.floor(S_.pix(c[None])[0][::-1] + 0.5).astype(int), 0, [ALTO - 1, ANCHO - 1])
        if zona_gl[i, j]:
            continue                                     # las sendas del Great Lawn y del lago se rehicieron en 1997: van las de 1951
        dest = s_tierra if tierra or ramble[i, j] else sendas
        lineas_m([q], ancho, dest)
        puntos_senda.append(q)
lineas_m([np.vstack([GL_OVALO, GL_OVALO[:1]])], 4.6, sendas)
lineas_m(GL_SENDAS + LAGO_SENDAS, 3.0, sendas)
del zona_gl

# atajos pisados: rectas de tierra entre dos puntos de senda cercanos, donde la senda da un rodeo
todos = []
for q in puntos_senda:
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    if d[-1] > 3:
        s = np.arange(0, d[-1], 6.0)
        todos.append(np.column_stack([np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])]))
todos = np.vstack(todos)
from scipy.spatial import cKDTree  # noqa: E402

arbol = cKDTree(todos)
atajos = []
for i in rng.permutation(len(todos)):
    if len(atajos) >= 260:
        break
    cerca = arbol.query_ball_point(todos[i], 26.0)
    lejos = [k for k in cerca if 11 < np.hypot(*(todos[k] - todos[i])) and abs(k - i) > 14]
    if not lejos or any(np.hypot(*(a[0] - todos[i])) < 35 for a in atajos):
        continue
    a, b = todos[i], todos[rng.choice(lejos)]
    t = np.linspace(0, 1, 12)[:, None]
    n = np.array([-(b - a)[1], (b - a)[0]]) / max(np.hypot(*(b - a)), 1e-3)
    q = a + (b - a) * t + n * (np.sin(t * math.pi) * rng.uniform(-2, 2))
    atajos.append(q)
m_atajo = lineas_m(atajos, 0.9) > 0
m_atajo |= dilata(m_atajo, 0.6) & (ruido(1.1, 7) > 0.55)
poner(m_atajo & parque & np.isin(tipo, (S_.CESPED, S_.BOSQUE)), S_.TIERRA)
del m_atajo

# orillas gastadas junto a las sendas
todas_s = (sendas | plazas) > 0
poner(dilata(todas_s, 0.9) & parque & (tipo == S_.CESPED) & (ruido(2.2, 8) > 0.52), S_.TIERRA)
del todas_s

poner((s_tierra > 0) & parque, S_.TIERRA)
poner((herradura > 0) & parque, S_.HERRADURA)
poner((sendas > 0) & parque, S_.SENDA)
poner(plazas > 0, S_.ACERA_HEX)
poner(m_mall & (plazas > 0), S_.ACERA_HEX)
poner(losas > 0, S_.LOSA)
del sendas, s_tierra, herradura, plazas, losas

# juegos, arena y la pista Wollman rota
poner(mascara([[q] for _, t, q in VIAS if t.get("leisure") == "playground" and len(q) > 2]) & parque, S_.HORMIGON)
poner(mascara([[q] for _, t, q in VIAS if t.get("natural") == "sand" and len(q) > 2]) & parque, S_.ARENA)
poner(mascara([[q] for _, t, q in VIAS if t.get("leisure") == "ice_rink" and len(q) > 2]), S_.HORMIGON)

# ------------------------------------------------------------------ aceras y calzadas
acera = mascara(capa_polis("aceras"))
junto = dilata(parque, 9.0) & dilata(~parque, 11.0)
dentro_p = acera & parque & ~junto & ~ramble & ~dilata(mascara([[GL_OVALO]]) | mascara([[BELVEDERE]]), 14.0)
poner(acera & ~parque & ~junto, S_.HORMIGON)
poner(dentro_p & np.isin(tipo, (S_.CESPED, S_.TIERRA, S_.BOSQUE)), S_.SENDA)      # paseos del plano oficial dentro del parque
poner(acera & junto, S_.ACERA_HEX)                 # baldosa hexagonal del lado del parque
poner((escaleras > 0), S_.ESCALERA)
calz = mascara(capa_polis("calzada"))
# las calzadas solo donde no hay puente del arco (eso lo pone después arcos.json)
poner(calz, S_.CALZADA)
poner(mascara(capa_polis("medianas")) & ~parque, S_.HORMIGON)
del escaleras, acera, dentro_p

# rocas
rocas = [q for _, t, q in VIAS if t.get("natural") == "bare_rock" and len(q) > 2]
m_roca = mascara([[q] for q in rocas])
m_roca &= ~(calz)
borde_irregular = dilata(m_roca, 1.4) & (ruido(2.6, 9) > 0.62)
m_roca = (m_roca & (ruido(1.7, 10) > 0.16)) | (borde_irregular & ~calz)
poner(m_roca, S_.ROCA)
del borde_irregular, junto

# edificios que ya existían en 1981
def antes(p):
    try:
        return int(float(p.get("construction_year") or 1900)) <= 1981
    except ValueError:
        return True


poner(mascara(capa_polis("edificios", antes)), S_.EDIFICIO)

# ------------------------------------------------------------------ cuneta de adoquín y bordillo
m_c = tipo == S_.CALZADA
perim = m_c & ~parque & dilata(parque, 20.0)
poner(perim & dilata(tipo == S_.ACERA_HEX, 0.55), S_.ADOQUIN)
bajo = (tipo == S_.CALZADA) | (tipo == S_.ADOQUIN)
poner(dilata(bajo, 0.26) & ~bajo, S_.BORDILLO)
del m_c, perim, bajo

# ------------------------------------------------------------------ agua
cotas = json.loads((geo.RAIZ / "datos/cotas.json").read_text(encoding="utf-8"))
oficiales = [q for q in capa_polis("agua")]


def lamina_oficial(nombre):
    c = np.array(cotas["agua"][nombre]["centro"])
    return min(oficiales, key=lambda q: np.hypot(*(q[0].mean(0) - c)))


AGUAS = {"the_pond": lamina_oficial("the_pond"), "the_lake": lamina_oficial("the_lake"),
         "conservatory_water": lamina_oficial("conservatory_water"), "belvedere_lake": [BELVEDERE],
         "reservoir": lamina_oficial("reservoir")}
cotas["agua"]["belvedere_lake"]["centro"] = [round(float(v), 1) for v in BELVEDERE.mean(0)]
moderno = mascara([lamina_oficial("belvedere_lake")])
(geo.RAIZ / "datos/cotas.json").write_text(json.dumps(cotas, ensure_ascii=False, indent=1), encoding="utf-8")
agua_m = {k: mascara([v]) for k, v in AGUAS.items()}
todo_agua = np.logical_or.reduce(list(agua_m.values()))
poner(moderno & ~todo_agua & (tipo == S_.AGUA), S_.CESPED)
for k, m in agua_m.items():
    anillo = dilata(m, 4.0) & ~m
    if k == "conservatory_water":
        poner(dilata(m, 7.0) & ~m & np.isin(tipo, (S_.CESPED, S_.TIERRA, S_.BOSQUE, S_.SENDA)), S_.ACERA_HEX)
        poner(dilata(m, 0.6) & ~m, S_.BORDILLO)
    elif k == "belvedere_lake":
        poner(anillo & np.isin(tipo, (S_.CESPED, S_.BOSQUE)) & (ruido(3.0, 11) > 0.3), S_.TIERRA)
        poner(dilata(m, 0.9) & ~m & (tipo != S_.ROCA), S_.LOSA)          # orilla dura y regular
    elif k == "reservoir":
        poner(dilata(m, 1.0) & ~m, S_.LOSA)
    else:
        erosion = dilata(m, 1.2) | (dilata(m, 3.5) & (ruido(4.0, 12) > 0.55))
        poner(erosion & ~m & np.isin(tipo, (S_.CESPED, S_.BOSQUE, S_.PRADERA)), S_.TIERRA)
        poner(dilata(m, 1.5) & ~m & (ruido(3.2, 13) > 0.72) & np.isin(tipo, (S_.TIERRA,)), S_.ROCA)
    poner(m & ~np.isin(tipo, (S_.CALZADA, S_.ADOQUIN)), S_.AGUA)

# orillas irregulares entre hierba y tierra (nada de rectas de delineante)
dx = (ruido(1.4, 20) - 0.5) * 1.5 / R + (ruido(4.0, 21) - 0.5) * 2.2 / R
dy = (ruido(1.4, 22) - 0.5) * 1.5 / R + (ruido(4.0, 23) - 0.5) * 2.2 / R
dx += np.arange(ANCHO, dtype=np.float32)[None, :]
dy += np.arange(ALTO, dtype=np.float32)[:, None]
torcido = cv2.remap(tipo, dx.astype(np.float32), dy.astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
del dx, dy
blando = (S_.CESPED, S_.TIERRA, S_.BOSQUE, S_.PRADERA)
tipo = np.where(np.isin(tipo, blando) & np.isin(torcido, blando), torcido, tipo)
del torcido
liso = cv2.medianBlur(tipo, 7)                                    # sin motas sueltas, que no hay quien las triangule
tipo = np.where(np.isin(tipo, blando) & np.isin(liso, blando), liso, tipo)
del liso

# ------------------------------------------------------------------ cotas
x, y = S_.centros(2 * R)
Z = geo.Terreno()(x.ravel(), y.ravel()).reshape(M_A, M_B).astype(np.float32)
del x, y
medio = lambda m: m[::2, ::2]


def alisa(donde, sigma, tope):
    """Media gaussiana solo entre celdas de `donde` (metros)."""
    global Z
    w = ndimage.gaussian_filter(donde.astype(np.float32), sigma / (2 * R))
    a = ndimage.gaussian_filter(np.where(donde, Z, 0).astype(np.float32), sigma / (2 * R)) / np.maximum(w, 1e-4)
    d = a - Z
    Z = np.where(donde, Z + d * np.exp(-(d / tope) ** 2), Z).astype(np.float32)


t2 = medio(tipo)
via = np.isin(t2, (S_.CALZADA, S_.ADOQUIN, S_.BORDILLO))
for _ in range(2):
    alisa(via, 3.0, 0.8)
alisa(np.isin(t2, (S_.SENDA, S_.ACERA_HEX, S_.LOSA, S_.HERRADURA)), 1.2, 0.5)
alisa(~via & (t2 != S_.ROCA) & (t2 != S_.EDIFICIO), 0.9, 0.35)
alisa(medio(mascara([[GL_OVALO]]) | m_sheep), 5.0, 1.0)

# rocas: el afloramiento sobresale con hombros redondeados
et, ne = ndimage.label(medio(tipo == S_.ROCA), structure=np.ones((3, 3)))
if ne:
    d = cv2.distanceTransform((et > 0).astype(np.uint8), cv2.DIST_L2, 5) * 2 * R
    area = np.bincount(et.ravel(), minlength=ne + 1) * (2 * R) ** 2
    alto = np.clip(np.sqrt(area) * 0.04, 0.25, 1.7).astype(np.float32)[et]
    g = medio(ruido(5.0, 14))
    Z = (Z + np.where(et > 0, alto * (1 - np.exp(-d / (0.7 + alto))) * (0.35 + 1.3 * g), 0)).astype(np.float32)
    del d, alto, g
del et

# agua: fondo bajo la lámina y orilla que baja hasta ella
for k, m in agua_m.items():
    z = cotas["agua"][k]["z"]
    m2 = medio(m)
    dentro = cv2.distanceTransform(m2.astype(np.uint8), cv2.DIST_L2, 5) * 2 * R
    fuera = cv2.distanceTransform((~m2).astype(np.uint8), cv2.DIST_L2, 5) * 2 * R
    ancho = 2.0 if k in ("conservatory_water", "belvedere_lake", "reservoir") else 6.0
    f = np.clip(fuera / ancho, 0, 1)
    orilla = (z - 0.06) + 0.22 * np.minimum(fuera / 0.8, 1) + 0.12 * fuera
    seco = (~m2) & (fuera < ancho) & ~np.isin(medio(tipo), (S_.CALZADA, S_.ADOQUIN))
    Z = np.where(seco, orilla * (1 - f) + np.maximum(Z, z + 0.1) * f - 0.15, Z)
    Z = np.where(m2, z - 0.15 - np.minimum(dentro * 0.45, 1.8), Z).astype(np.float32)
    del dentro, fuera, f, orilla, seco
# lo que hoy es el Turtle Pond y en 1981 era tierra
m2 = medio(moderno & ~todo_agua)
Z = np.where(m2, np.maximum(Z, cotas["agua"]["belvedere_lake"]["z"] + 0.35), Z).astype(np.float32)

# arcos y puentes (dueño: pieza «arcos»)
ARCOS = []
f_arcos = geo.RAIZ / "datos/arcos.json"
if f_arcos.exists():
    ARCOS = json.loads(f_arcos.read_text(encoding="utf-8"))["arcos"]
usados = 0
for a in ARCOS:
    if not a.get("hueco") or a.get("cota_abajo") is None:
        continue
    usados += 1
    hueco = mascara([[np.array(a["hueco"], float)]])
    tablero = mascara([[np.array(a["tablero"], float)]]) if a.get("tablero") else hueco
    zb, za = float(a["cota_abajo"]), a.get("cota_arriba")
    debajo = str(a.get("debajo", "")).lower()
    h2 = medio(hueco)
    if za is not None:
        Z = np.where(medio(tablero) & ~h2, np.minimum(Z, float(za) - 0.15), Z).astype(np.float32)
    if any(s in debajo for s in ("agua", "lago", "lake", "estanque", "pond", "brazo")):
        Z = np.where(h2, np.minimum(Z, zb - 0.9), Z).astype(np.float32)
        poner(hueco & (tipo != S_.AGUA), S_.AGUA)
        continue
    if any(s in debajo for s in ("transvers", "calzada", "drive", "tráfico")):
        v = S_.CALZADA
    elif any(s in debajo for s in ("herradura", "ecuestre", "bridle", "caball")):
        v = S_.HERRADURA
    else:
        v = S_.SENDA
    poner(hueco, v)
    off = 0.0 if v == S_.CALZADA else 0.15
    d = cv2.distanceTransform((~h2).astype(np.uint8), cv2.DIST_L2, 5) * 2 * R
    rampa = (~h2) & (d < 12) & np.isin(medio(tipo), (v,))
    f = np.clip(d / 12, 0, 1)
    Z = np.where(rampa, (zb - off) * (1 - f) + Z * f, Z).astype(np.float32)
    Z = np.where(h2, zb - off, Z).astype(np.float32)
    del d, f, rampa
del t2, via

np.savez_compressed(SAL / "altura.npz", S=Z, tipo=tipo)
S_._DATOS = (Z, tipo)

# ------------------------------------------------------------------ láminas de agua
planas = {"agua": [], "lineas": [], "escaleras": [], "muros": [], "pilares": []}
for k, m in agua_m.items():
    q = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    cs, jer = cv2.findContours(q, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    anillos = []
    for c in cs:
        c = cv2.approxPolyDP(c, 2.0, True)[:, 0].astype(float)
        if len(c) > 2 and cv2.contourArea(c.astype(np.float32)) > 100:
            a, b = A1 - (c[:, 1] + 0.5) * R, B0 + (c[:, 0] + 0.5) * R
            anillos.append(np.column_stack(S_.xy(a, b)).round(2).tolist())
    planas["agua"].append({"nombre": k, "z": cotas["agua"][k]["z"], "anillos": anillos})


# ------------------------------------------------------------------ marcas viales
def parte(q, paso):
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    s = np.arange(0, d[-1], paso)
    return np.column_stack([np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])])


def normales(q):
    t = np.gradient(q, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    return np.column_stack([-t[:, 1], t[:, 0]])


def en_calzada(p, r=1.2):
    ok = S_.es(p[:, 0], p[:, 1], "calzada")
    for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
        ok &= S_.es(p[:, 0] + dx, p[:, 1] + dy, "calzada")
    return ok


def raya(q, ancho, color, trazo=0.0, hueco=0.0):
    ok = en_calzada(q, 0.7)
    for i in range(len(q) - 1):
        if ok[i] and ok[i + 1] and (not trazo or (i * 1.0) % (trazo + hueco) < trazo):
            planas["lineas"].append([*q[i].round(3).tolist(), *q[i + 1].round(3).tolist(), ancho, color])


def centrar(q):
    """Lleva el eje al centro de su calzada."""
    n = normales(q)
    t = np.arange(-11, 11.1, 0.25)
    p = q[:, None] + n[:, None] * t[None, :, None]
    v = S_.es(p[..., 0], p[..., 1], "calzada", "adoquin")
    c = len(t) // 2
    desp, ancho = np.zeros(len(q)), np.zeros(len(q))
    for i in range(len(q)):
        if not v[i, c]:
            continue
        izq = c - np.argmin(v[i, c::-1]) + 1
        der = c + np.argmin(v[i, c:]) - 1
        if not v[i, :c].all() and not v[i, c:].all():
            desp[i], ancho[i] = (t[izq] + t[der]) / 2, t[der] - t[izq]
    desp = ndimage.median_filter(desp, 15, mode="nearest")
    desp = ndimage.gaussian_filter1d(desp, 4)
    return q + n * desp[:, None], ancho


ejes = {}
for p, g in geo.capa("ejes"):
    if p.get("rw_type") not in ("1", "3"):                  # 3 = tramo sobre puente
        continue
    nombre = p.get("full_street_name") or ""
    for l in geo.lineas(g):
        ejes.setdefault(nombre, []).append(l)
for nombre, ls in ejes.items():
    for l in ls:
        if len(l) < 2 or np.linalg.norm(np.diff(l, axis=0), axis=1).sum() < 25:
            continue
        a, b = S_.ab(l[:, 0], l[:, 1])
        if a.max() < -1150 or a.min() > 1180 or b.max() < -520 or b.min() > 520:
            continue
        q, ancho = centrar(parte(l, 1.0))
        q = q[3:-3]
        ancho = ancho[3:-3]
        if len(q) < 6:
            continue
        n = normales(q)
        w = float(np.median(ancho[ancho > 0])) if (ancho > 0).any() else 9.0
        if nombre.endswith("DR"):                     # calzadas del parque: una línea blanca discontinua, sin carriles bici
            raya(q, 0.11, "blanca", 3.0, 6.0)
        elif "TRANSVERSE" in nombre or nombre in ("CENTRAL PARK S", "CENTRAL PARK W"):
            raya(q + n * 0.12, 0.1, "amarilla")
            raya(q - n * 0.12, 0.1, "amarilla")
            if w > 14:
                for d in (w / 4, -w / 4):
                    raya(q + n * d, 0.11, "blanca", 3.0, 6.0)
        elif nombre == "5 AVE":
            for d in ((w / 6, -w / 6) if w < 16 else (w / 4, 0, -w / 4)):
                raya(q + n * d, 0.11, "blanca", 3.0, 6.0)
for l in cruces:
    q = np.array(l)
    if len(q) < 2 or np.linalg.norm(np.diff(q, axis=0), axis=1).sum() < 4:
        continue
    q = parte(q, 1.0)
    n = normales(q)
    for d in (1.5, -1.5):
        raya(q + n * d, 0.3, "blanca")
planas["escaleras"] = lista_escaleras

# ------------------------------------------------------------------ muro perimetral, con sus puertas
ext = PARQUE_P[0]
if np.sum(ext[:-1, 0] * ext[1:, 1] - ext[1:, 0] * ext[:-1, 1]) < 0:
    ext = ext[::-1]                                  # antihorario: el interior queda a la izquierda
q = parte(np.vstack([ext, ext[:1]]), 0.25)
n = ndimage.gaussian_filter1d(normales(q), 6, axis=0)
a, b = S_.ab(q[:, 0], q[:, 1])
dentro_zona = (a > -1125) & (a < 1125) & (np.abs(b) < 500)
abierto = np.zeros(len(q), bool)
for d in (0.3, 1.2, 2.4):
    p = q + n * d
    abierto |= S_.es(p[:, 0], p[:, 1], "senda", "calzada", "adoquin", "escalera", "losa", "herradura", "edificio", "agua")
    abierto |= S_.es(p[:, 0], p[:, 1], "acera_hex") & (d > 2.0)
abierto = ndimage.binary_opening(abierto, np.ones(3))
abierto = ndimage.binary_dilation(abierto, np.ones(3))
valido = dentro_zona & ~abierto
q_m = q + n * 0.28                                   # el muro, dentro del linde
corr = np.split(np.arange(len(q)), np.flatnonzero(np.diff(valido.astype(int))) + 1)
MODULO = 3.0
for c in corr:
    if not valido[c[0]] or len(c) < 8:
        continue
    l = q_m[c]
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
    k = max(1, int(round(d[-1] / MODULO)))
    s = np.linspace(0, d[-1], k + 1)
    pts = np.column_stack([np.interp(s, d, l[:, 0]), np.interp(s, d, l[:, 1])])
    for p0, p1 in zip(pts, pts[1:]):
        m = (p0 + p1) / 2
        v = p1 - p0
        largo = float(np.hypot(*v))
        if largo < 0.3:
            continue
        zs = S_.altura(np.array([p0[0], m[0], p1[0]]), np.array([p0[1], m[1], p1[1]]))
        planas["muros"].append(["perimetro", float(m[0]), float(m[1]), float(zs.min() - 0.02), math.degrees(math.atan2(v[1], v[0])), largo / MODULO])
    if len(c) > 16:
        for p, k2 in ((pts[0], 0), (pts[-1], -1)):
            v = pts[1] - pts[0] if k2 == 0 else pts[-1] - pts[-2]
            planas["pilares"].append([float(p[0]), float(p[1]), float(S_.altura(p[0], p[1]) - 0.02), math.degrees(math.atan2(v[1], v[0])), 1.0])

# ------------------------------------------------------------------ muros de las transversales y muros de OSM


def modulos(l, tipo_muro, z_pie, z_alto):
    """Coloca módulos de 3 m a lo largo de l (paso 1 m), apilando hiladas de 1 m hasta z_alto y con albardilla."""
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
    if d[-1] < 2:
        return
    k = max(1, int(round(d[-1] / MODULO)))
    s = np.linspace(0, d[-1], k + 1)
    pts = np.column_stack([np.interp(s, d, l[:, 0]), np.interp(s, d, l[:, 1])])
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        m = (p0 + p1) / 2
        v = p1 - p0
        largo = float(np.hypot(*v))
        base = float(np.interp((s[i] + s[i + 1]) / 2, d, z_pie))
        tope = float(np.interp((s[i] + s[i + 1]) / 2, d, z_alto))
        g = math.degrees(math.atan2(v[1], v[0]))
        hiladas = max(1, int(math.ceil((tope - base) / 1.0 - 0.15)))
        paso = (tope - base) / hiladas
        for h in range(hiladas):
            planas["muros"].append(["cuerpo", float(m[0]), float(m[1]), base + h * paso - 0.03, g, largo / MODULO, paso + 0.05])
        planas["muros"].append([tipo_muro, float(m[0]), float(m[1]), tope, g, largo / MODULO])


for nombre, ls in ejes.items():
    if "TRANSVERSE" not in nombre:
        continue
    for l in ls:
        if np.linalg.norm(np.diff(l, axis=0), axis=1).sum() < 20:
            continue
        q, _ = centrar(parte(l, 1.0))
        a, b = S_.ab(q[:, 0], q[:, 1])
        q = q[np.abs(b) < 425]
        if len(q) < 8:
            continue
        n = normales(q)
        for lado in (1, -1):
            t = np.arange(0, 12, 0.25)
            p = q[:, None] + n[:, None] * lado * t[None, :, None]
            v = S_.es(p[..., 0], p[..., 1], "calzada", "bordillo", "adoquin")
            k = np.where(v.all(1), len(t) - 1, np.argmin(v, axis=1))
            e = ndimage.gaussian_filter1d(t[k], 3) + 0.55
            borde = q + n * lado * e[:, None]
            zv = S_.altura(q[:, 0], q[:, 1])
            arriba = q + n * lado * (e + 3.0)[:, None]
            za = S_.altura(arriba[:, 0], arriba[:, 1])
            za = ndimage.gaussian_filter1d(ndimage.median_filter(za, 9), 2)
            hondo = (za - zv > 1.0) & (e < 11)
            for c in np.split(np.arange(len(q)), np.flatnonzero(np.diff(hondo.astype(int))) + 1):
                if hondo[c[0]] and len(c) > 6:
                    l2 = borde[c] if lado > 0 else borde[c][::-1]
                    i2 = c if lado > 0 else c[::-1]
                    modulos(l2, "albardilla", zv[i2] - 0.05, za[i2])
for _, t, w in VIAS:
    if t.get("barrier") not in ("wall", "retaining_wall", "city_wall") or len(w) < 2:
        continue
    a, b = S_.ab(w[:, 0], w[:, 1])
    if a.max() < -1100 or a.min() > 1100 or np.abs(b).min() > 425:
        continue
    l = parte(w, 1.0)
    if len(l) < 3:
        continue
    n = normales(l)
    z1 = S_.altura(l[:, 0] + n[:, 0] * 1.2, l[:, 1] + n[:, 1] * 1.2)
    z2 = S_.altura(l[:, 0] - n[:, 0] * 1.2, l[:, 1] - n[:, 1] * 1.2)
    pie = np.minimum(z1, z2) - 0.03
    tope = np.maximum(np.maximum(z1, z2) + 0.45, pie + 0.7)
    modulos(l, "albardilla", pie, np.minimum(tope, pie + 4.0))

# bloques sueltos de esquisto: en las orillas (a racimos) y al pie de los afloramientos
planas["bloques"] = []


def siembra(c, prob, e0, e1, hunde):
    for k in rng.permutation(len(c))[:int(len(c) * prob)]:
        px_, py_ = c[k] + rng.uniform(-0.7, 0.7, 2)
        e = float(e0 + (e1 - e0) * rng.random() ** 2.2)
        a_, b_ = S_.ab(px_, py_)
        if not (-1125 < a_ < 1125 and -430 < b_ < 430):
            continue
        r = np.array([px_, px_ + e, px_ - e, px_, px_]), np.array([py_, py_, py_, py_ + e, py_ - e])
        if S_.es(*r, "senda", "calzada", "acera_hex", "escalera", "losa", "bordillo", "herradura", "edificio").any():
            continue
        planas["bloques"].append([int(rng.integers(4)), float(px_), float(py_), float(S_.altura(px_, py_)) - hunde * e, float(rng.uniform(0, 360)), e])


for lam in planas["agua"]:
    if lam["nombre"] not in ("the_lake", "the_pond"):
        continue
    for an in lam["anillos"]:
        c = parte(np.array(an + an[:1], float), 0.9)
        racimo = np.convolve(rng.random(len(c)), np.ones(25) / 25, "same")
        siembra(c[racimo > 0.55], 0.85, 0.3, 1.5, 0.25)
        siembra(c[racimo <= 0.55], 0.05, 0.25, 0.8, 0.25)
for q in rocas:
    c = parte(np.vstack([q, q[:1]]), 1.8)
    siembra(c, 0.35, 0.25, 1.2, 0.3)
print("bloques", len(planas["bloques"]))

(SAL / "_trabajo/planas.json").write_text(json.dumps(planas), encoding="utf-8")
np.savez_compressed(SAL / "_trabajo/calcos.npz", ovalo=GL_OVALO, belvedere=BELVEDERE, sheep=SHEEP, campos=GL_CAMPOS, heckscher=HECKSCHER,
                    parque=ext, sendas_gl=np.vstack(GL_SENDAS + LAGO_SENDAS))
print("tipos", {S_.NOMBRES[i]: round(float(c) * R * R / 1e4, 2) for i, c in enumerate(np.bincount(tipo.ravel(), minlength=len(S_.NOMBRES)))}, "ha")
print("arcos usados", usados, "muros", len(planas["muros"]), "pilares", len(planas["pilares"]), "rayas", len(planas["lineas"]),
      "escaleras", len(planas["escaleras"]))
