"""python -X utf8 tools/plano.py [--rapido] : vista aérea de California Street en 1981, a plomo -> salida/plano/base.png (la rotula tools/plano_pdf.py)

Imagen propia, calculada: cubiertas medidas con láser (tools/tejados.py), edificios, bordillos y relieve municipales, inventario con fuentes (datos/inventario/*.json)
y árboles, colores y edificios desaparecidos leídos en la foto aérea de 1981 (datos/observado1981.json). La luz se calcula sobre esas alturas: sol, sombra y cielo.
La calle va en horizontal: s = metros desde Taylor, t = metros desde el eje (arriba, la acera norte).
"""
import json
import math
import random
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from numba import njit, prange
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, str(Path(__file__).parent))
import geo

RAIZ = geo.RAIZ
SAL = RAIZ / "salida" / "plano"
SAL.mkdir(parents=True, exist_ok=True)
PX = 5 if "--rapido" in sys.argv else 10
S0, S1, T0, T1 = -85, 765, -104, 108
W, H = int((S1 - S0) * PX), int((T1 - T0) * PX)
rng = random.Random(1981)
nrng = np.random.default_rng(1981)
SOL = (243.0, 42.0)                                                                       # azimut y altura, medidos en las sombras de la foto de 1981 (tarde, sol de poniente)
GIRO = math.radians(9.39)                                                                 # la calle va 9,39 grados al norte del este

POSTERIORES = {"2018": "600 California", "1751": "580 California", "9061": "720 Stockton", "3525": "875 California", "1471": "401 Kearny"}   # hechos después de 1981: no se dibujan
NO_EDIFICIO = {"0290"}                                                                    # el garaje bajo la plaza: se dibuja la plaza
DE_1980 = ("PZ-133", "PS-007", "PQ-043", "PZ-128", "IG-CH011")                                        # lo que había entonces y no está en el plano municipal de hoy
CON_2010 = ("PS-007", "PZ-128")                                                           # seguían en pie en el vuelo láser de 2010
PALETA = [(172, 158, 148), (166, 152, 143), (180, 167, 157), (160, 145, 136), (170, 156, 144), (176, 163, 154)]


def leer(nombre):
    return json.loads((RAIZ / "datos" / nombre).read_text(encoding="utf-8"))


def st(p):
    p = np.asarray(p, float)
    s, t = geo.a_calle(p[:, 0], p[:, 1])
    return np.column_stack([s, t])


def pix(p):
    """Metros locales (N,2) -> píxeles del lienzo."""
    q = st(p)
    return np.column_stack([(q[:, 0] - S0) * PX, (T1 - q[:, 1]) * PX])


def de_st(p):
    p = np.asarray(p, float)
    return np.column_stack(geo.de_calle(p[:, 0], p[:, 1]))


class Lienzo:
    """Color propio de cada cosa y altura sobre el suelo. Todo se pinta por ventanas: solo se toca el trozo que ocupa cada cosa."""

    def __init__(self):
        self.im = np.empty((H, W, 3), np.float32)
        self.alt = np.zeros((H, W), np.float32)
        self.g1, self.g2, self.fino = ruido(9), ruido(1.6, 2), nrng.random((H, W)).astype(np.float32)
        e = 2                                                                             # suelo de verdad, a 2 puntos por metro y ampliado: es suave
        ss, tt = np.meshgrid(S0 + (np.arange((S1 - S0) * e) + .5) / e, T1 - (np.arange((T1 - T0) * e) + .5) / e)
        x, y = geo.de_calle(ss.ravel(), tt.ravel())
        z = cv2.GaussianBlur(geo.terreno()(x, y).reshape(ss.shape).astype(np.float32), (0, 0), 1.2)
        self.suelo = cv2.resize(z, (W, H), interpolation=cv2.INTER_CUBIC)
        d = np.load(geo.BASE / "tejados.npz")
        self.z = {k: d[k] if PX == 10 else cv2.resize(d[k], (W, H), interpolation=cv2.INTER_AREA) for k in ("z23", "z10")}

    def ventana(self, q, margen=3):
        x0, y0 = np.floor(q.min(0) - margen).astype(int)
        x1, y1 = np.ceil(q.max(0) + margen).astype(int)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None

    def _pinta(self, v, m, color, var=0.0, tex=None, alto=None):
        x0, y0, x1, y1 = v
        a = (m.astype(np.float32) / 255)[..., None]
        c = np.array(color, np.float32)[None, None]
        if tex is not None and var:
            c = c * (1 + var * (tex[y0:y1, x0:x1, None] - .5) * 2)
        z = self.im[y0:y1, x0:x1]
        z[:] = z * (1 - a) + c * a
        if alto is not None:
            h = self.alt[y0:y1, x0:x1]
            np.maximum(h, (m > 127) * np.float32(alto), out=h)

    def mascara(self, anillos):
        q = [pix(a) for a in anillos]
        v = self.ventana(np.vstack(q))
        if v is None:
            return None, None
        m = np.zeros((v[3] - v[1], v[2] - v[0]), np.uint8)
        cv2.fillPoly(m, [np.round((a - v[:2]) * 16).astype(np.int32).reshape(-1, 1, 2) for a in q], 255, cv2.LINE_AA, 4)
        return v, m

    def poligono(self, anillos, color, var=0.0, tex=None, alto=None):
        v, m = self.mascara(anillos)
        if v is not None:
            self._pinta(v, m, color, var, tex, alto)
        return v, m

    def linea(self, p, color, ancho, var=0.0, tex=None, alto=None):
        q = pix(p)
        v = self.ventana(q, 3 + ancho * PX)
        if v is None:
            return
        m = np.zeros((v[3] - v[1], v[2] - v[0]), np.uint8)
        g = ancho * PX
        cv2.polylines(m, [np.round((q - v[:2]) * 16).astype(np.int32).reshape(-1, 1, 2)], False, 255 if g >= 1 else int(255 * g), max(1, round(g)), cv2.LINE_AA, 4)
        self._pinta(v, m, color, var, tex, alto)

    def disco(self, x, y, r, color, var=0.0, tex=None, alto=None):
        q = pix([(x, y)])
        v = self.ventana(q, 3 + r * PX)
        if v is None:
            return
        m = np.zeros((v[3] - v[1], v[2] - v[0]), np.uint8)
        c = np.round((q[0] - v[:2]) * 16).astype(int)
        cv2.circle(m, (int(c[0]), int(c[1])), int(r * PX * 16), 255, -1, cv2.LINE_AA, 4)
        self._pinta(v, m, color, var, tex, alto)

    def todo(self, m, color, var=0.0, tex=None):
        self._pinta((0, 0, W, H), m, color, var, tex)


def ruido(escala, octavas=3):
    """Ruido suave de 0 a 1 con manchas de `escala` metros."""
    a = np.zeros((H, W), np.float32)
    for k in range(octavas):
        n = max(2, int((S1 - S0) / (escala / 2 ** k)))
        b = nrng.random((max(2, int(n * H / W)), n)).astype(np.float32)
        a += cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC) / 2 ** k
    return (a - a.min()) / (a.max() - a.min())


@njit(parallel=True, cache=True)
def sombras(h, dx, dy, sube, pasos):
    """1 donde algo más alto tapa el sol."""
    f, c = h.shape
    tope = h.max()
    out = np.zeros((f, c), np.float32)
    for i in prange(f):
        for j in range(c):
            z = h[i, j] + .06
            for k in range(1, pasos):
                a, b = int(i + dy * k + .5), int(j + dx * k + .5)
                if a < 0 or b < 0 or a >= f or b >= c:
                    break
                z += sube
                if z > tope:
                    break
                if h[a, b] > z:
                    out[i, j] = 1.0
                    break
    return out


@njit(parallel=True, cache=True)
def cielo(h, e):
    """Parte del cielo que se ve desde cada punto (0 a 1); `e` puntos por metro."""
    f, c = h.shape
    out = np.zeros((f, c), np.float32)
    D = np.array([.25, .5, .85, 1.3, 1.9, 2.7, 3.8, 5.3, 7.4, 10.3, 14.3, 20., 28., 39.])
    for i in prange(f):
        for j in range(c):
            z, s = h[i, j], 0.0
            for q in range(16):
                a = q * math.pi / 8 + .2
                ca, sa, m = math.cos(a), math.sin(a), 0.0
                for d in D:
                    y, x = int(i + sa * d * e + .5), int(j + ca * d * e + .5)
                    if y < 0 or x < 0 or y >= f or x >= c:
                        break
                    v = (h[y, x] - z) / d
                    if v > m:
                        m = v
                s += 1 / (1 + m * m)
            out[i, j] = s / 16
    return out


def inventario():
    o = []
    for f in sorted((RAIZ / "datos" / "inventario").glob("*.json")):
        try:
            for x in json.loads(f.read_text(encoding="utf-8")):
                x["_area"] = f.stem
                o.append(x)
        except ValueError as e:
            print("ILEGIBLE", f.name, e)
    return o


def forma(o):
    """Geometría en metros locales: ('punto', (x, y)) | ('linea', (N,2)) | ('poligono', (N,2)) | (None, None)"""
    if o.get("poligono"):
        return "poligono", np.asarray(o["poligono"], float)[:, :2]
    if o.get("linea"):
        return "linea", np.asarray(o["linea"], float)[:, :2]
    if o.get("x") is not None:
        return "punto", (float(o["x"]), float(o["y"]))
    return None, None


def cerca(p):
    q = st(p)
    return q[:, 0].max() > S0 and q[:, 0].min() < S1 and q[:, 1].max() > T0 and q[:, 1].min() < T1


def suelo(L):
    """Solares, aceras con sus juntas, calzadas gastadas y vías."""
    L.im[:] = (170, 158, 148)
    L.im *= 1 + .20 * (L.g1[..., None] - .5) + .10 * (L.fino[..., None] - .5)
    calle, barrera, ejes = (np.zeros((H, W), np.uint8) for _ in range(3))
    e = lambda p: np.round(pix(p) * 16).astype(np.int32).reshape(-1, 1, 2)
    for _, g in geo.capa("via_publica"):
        for p in geo.anillos(g):
            if cerca(p[0]):
                cv2.fillPoly(calle, [e(a) for a in p], 255, cv2.LINE_8, 4)
    puntas = []
    for _, g in geo.capa("bordillos"):
        for l in geo.lineas(g):
            cv2.polylines(barrera, [e(l)], False, 255, 2, cv2.LINE_8, 4)
            puntas += [l[0], l[-1]]
    puntas = np.array(puntas)
    for i, p in enumerate(puntas):                                                        # los bordillos vienen a trozos: se cierran los huecos cortos
        d = np.hypot(*(puntas - p).T)
        for j in np.argsort(d)[1:4]:
            if .05 < d[j] < 9 and j > i:
                cv2.polylines(barrera, [e(np.array([p, puntas[j]]))], False, 255, 2, cv2.LINE_8, 4)
    for _, g in geo.capa("ejes"):
        for l in geo.lineas(g):
            cv2.polylines(ejes, [e(l)], False, 255, 1, cv2.LINE_8, 4)
    _, comp = cv2.connectedComponents(((calle > 127) & (barrera == 0)).astype(np.uint8), connectivity=4)
    con_eje = np.unique(comp[(ejes > 0) & (comp > 0)])
    asfalto = cv2.dilate((np.isin(comp, con_eje) & (comp > 0)).astype(np.uint8) * 255, np.ones((3, 3), np.uint8)) & calle
    y0, y1 = int((T1 - 8.3) * PX), int((T1 + 8.3) * PX)                                   # la calzada de California, de bordillo a bordillo, también en los cruces
    asfalto[y0:y1] = np.maximum(asfalto[y0:y1], calle[y0:y1])
    L.todo(calle, (190, 178, 168), .10, .6 * L.g1 + .4 * L.fino)                          # acera de hormigón
    losas = nrng.random((int((T1 - T0) / 1.5) + 1, int((S1 - S0) / 1.5) + 1)).astype(np.float32)
    k = calle > 0
    L.im[k] *= (.95 + .10 * cv2.resize(losas, (W, H), interpolation=cv2.INTER_NEAREST))[k][:, None]
    juntas = np.zeros((H, W), np.uint8)
    juntas[::int(1.5 * PX)] = 70
    juntas[:, ::int(1.5 * PX)] = 70
    L.todo(cv2.bitwise_and(juntas, calle), (130, 120, 112))
    L.todo(asfalto, (140, 129, 123), .16, .5 * L.g1 + .25 * L.g2 + .25 * L.fino)
    k = asfalto > 0
    for _ in range(420):                                                                  # parches y zanjas tapadas
        s, t = rng.uniform(S0, S1), rng.uniform(-9, 9) if rng.random() < .55 else rng.uniform(T0, T1)
        a, b = rng.choice([(rng.uniform(1, 7), rng.uniform(.6, 2.2)), (rng.uniform(.5, 1), rng.uniform(2, 9))])
        x0, x1, y0, y1 = int((s - a / 2 - S0) * PX), int((s + a / 2 - S0) * PX), int((T1 - t - b / 2) * PX), int((T1 - t + b / 2) * PX)
        if x0 > 0 and y0 > 0 and x1 < W and y1 < H:
            z = L.im[y0:y1, x0:x1]
            z[k[y0:y1, x0:x1]] *= rng.choice((.80, .86, .90, 1.07, 1.12))
    for t in (-6.9, -4.6, 4.6, 6.9):                                                      # rodadas y goteo de aceite
        y = int((T1 - t) * PX)
        a = int(.55 * PX)
        z = L.im[y - a:y + a]
        z *= (1 - .11 * np.hanning(2 * a)[:, None] * (.4 + L.g2[y - a:y + a]))[..., None]
    for s in np.arange(S0 + 3, S1, 4.6):                                                  # juntas de la losa de debajo, reflejadas en el asfalto
        x = int((s + rng.uniform(-.15, .15) - S0) * PX)
        for a, b in ((-8.6, -2.6), (2.6, 8.6)):
            z = L.im[int((T1 - b) * PX):int((T1 - a) * PX), x:x + max(1, PX // 10)]
            z *= .84
    L.todo(cv2.morphologyEx(asfalto, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)), (206, 196, 186))
    hier, ran, hor = (196, 190, 186), (58, 53, 50), (158, 147, 139)
    for t in (-1.55, 1.55):                                                               # tranvía de cable: dos vías con sus carriles y la ranura del cable
        for q in (np.column_stack(geo.de_calle([S0, S1], [t, t])), np.column_stack(geo.de_calle([293.3 + t] * 2, [T0, T1]))):
            L.linea(q, hor, 1.9, .10, L.g2)
        for d, c, g in ((-.533, hier, .12), (.533, hier, .12), (0, ran, .10)):
            L.linea(np.column_stack(geo.de_calle([S0, S1], [t + d, t + d])), c, g)
            L.linea(np.column_stack(geo.de_calle([293.3 + t + d] * 2, [T0, T1])), c, g)
    return asfalto


def pintura(L, inv):
    """Líneas de carril y pasos de peatones de 1981 (dos rayas, sin cebra)."""
    for x in inv:
        k, g = forma(x)
        if k != "linea" or x["_area"] != "calle":
            continue
        n, q = x["nombre"], st(g)
        if x["id"].startswith("CA-PIN"):
            c = (196, 160, 66) if "doble" in n else (214, 208, 200)
            if "discontinua" in n:
                for s in np.arange(q[0, 0], q[-1, 0] - 2, 6.0):
                    t = np.interp(s, q[:, 0], q[:, 1]) if q[-1, 0] > q[0, 0] else q[0, 1]
                    L.linea(de_st([(s, t), (s + 2, t)]), c, .13)
            else:
                L.linea(g, c, .13)
        elif x["id"].startswith("CA-PAS"):
            v = q[-1] - q[0]
            v = np.array([-v[1], v[0]]) / np.hypot(*v) * 1.5
            for lado in (-1, 1):
                L.linea(de_st(q + v * lado), (206, 199, 190), .3, .25, L.g2)


SUELOS = {"pavimento": (190, 172, 160), "rampa": (182, 168, 158), "cesped": (98, 109, 74), "juego_infantil": (196, 170, 140), "parterre": (82, 92, 62), "camino": (196, 180, 167)}


def jardines(L, inv, obs):
    hojas = .5 * L.g2 + .5 * L.fino
    vale = [(x, *forma(x)) for x in inv if x.get("en_1980") != "no" and x["id"] not in obs["excluir"]]
    vale = [v for v in vale if v[1]]
    for tipo, color in SUELOS.items():
        verde = tipo in ("cesped", "parterre")
        for x, k, g in vale:
            nom = str(x.get("nombre"))
            if x["tipo"] != tipo or x["_area"] in ("calle", "powell_stockton", "stockton_grant", "sur_alto") and tipo != "cesped" or x["id"] == "PZ-113" or any(w in nom for w in ("Losetado", "Acera", "Calzada", "Quincy")):
                continue
            a = dict(var=.26 if verde else .08, tex=hojas if verde else .6 * L.g1 + .4 * L.fino)
            c = (134, 124, 118) if "parcamiento" in nom else color
            if k == "poligono":
                L.poligono([g], c, **a)
            elif k == "linea":
                L.linea(g, c, float(x.get("ancho_m") or 2), **a)
            else:
                L.disco(*g, float(x.get("ancho_m") or 2) / 2, c, **a)
    for x, k, g in vale:
        if x["id"] in ("PS-008", "PZ-135", "SG-003"):                                     # solares de aparcamiento de entonces
            v, m = L.poligono([g], (132, 122, 116), .12, .5 * L.g2 + .5 * L.fino)
            if x["id"] == "PZ-135":                                                       # estaba llano, a la cota de Kearny; el relieve de hoy es otro
                q = pix(de_st([(707.5, T1 - (v[1] + .5) / PX), (707.5, T1 - (v[3] - .5) / PX)]))
                f = L.suelo[np.clip(np.linspace(q[0, 1], q[1, 1], v[3] - v[1]).astype(int), 0, H - 1), int(q[0, 0])][:, None]
                z = L.suelo[v[1]:v[3], v[0]:v[2]]
                z[:] = np.where(m > 127, f, z)
    for _, que, _, p, _ in obs["suelos"]:
        L.poligono([np.array(p)], {"arena": (200, 174, 150), "asfalto": (136, 126, 120)}[que], .12, .5 * L.g1 + .5 * L.fino)
    for _, _, x, y, r, _ in obs["parterres"]:
        L.disco(x, y, r, (150, 92, 78), .2, hojas)
    for x, k, g in vale:
        a = float(x.get("ancho_m") or 0)
        a = 0 if a > 2.5 and x["tipo"] in ("seto", "muro", "verja") else a                 # en algunas fichas el ancho es el largo del tramo
        h = float(x.get("alto_m") or 0)
        if x["tipo"] == "seto" and k == "linea":
            L.linea(g, (56, 74, 42), a or .9, .3, hojas, h or 1.2)
        elif x["tipo"] == "muro" and k == "linea" and x["id"] != "FM-160":
            L.linea(g, (182, 170, 158), max(.35, a or .4), alto=min(3.0, h or .8))
        elif x["tipo"] == "verja" and k == "linea":
            L.linea(g, (92, 80, 70), .2, alto=min(2.0, h or 1.5))
        elif x["tipo"] == "escalera" and k != "punto":
            q = g if k == "linea" else None
            if k == "poligono":                                                           # peldaños a lo largo del lado corto del rectángulo
                L.poligono([g], (204, 192, 180), .06, L.g1)
                r = cv2.minAreaRect(np.asarray(g, np.float32))
                b = cv2.boxPoints(r)
                e1, e2 = b[1] - b[0], b[2] - b[1]
                corto, largo = (e1, e2) if np.hypot(*e1) < np.hypot(*e2) else (e2, e1)
                c = b.mean(0)
                q, a = np.array([c - corto / 2, c + corto / 2]), float(np.hypot(*largo))
            a = a or 3
            if k == "linea":
                L.linea(g, (204, 192, 180), a)
            v = q[-1] - q[0]
            n = np.array([-v[1], v[0]]) / max(.1, float(np.hypot(*v))) * a / 2
            for z in np.arange(.2, float(np.hypot(*v)), .36):
                c = q[0] + v * z / float(np.hypot(*v))
                L.linea(np.array([c - n, c + n]), (140, 130, 120), .09)
        elif x["tipo"] == "fuente" and k == "punto":
            r = (a or 3) / 2
            L.disco(*g, r, (212, 202, 190), alto=.5)
            if r > 1.5:
                L.disco(*g, r - .35, (92, 116, 122), .2, L.g2)
                L.disco(*g, .9, (206, 196, 184), alto=2.2)
        elif x["tipo"] == "banco":
            if k == "punto":
                v = math.radians(float(x.get("giro") or 0))
                d = np.array([-math.sin(v), math.cos(v)])
                g = np.array([np.array(g) - d, np.array(g) + d])
            L.linea(g, (104, 80, 58), .5, alto=.7)


def sueltos(h):
    """Bultos del tamaño de un coche en un mapa de alturas: [(x, y, giro, largo)] en píxeles y radianes."""
    b = cv2.morphologyEx(((h > .65) & (h < 2.5)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((max(3, PX // 2),) * 2, np.uint8))
    n, ids, est, _ = cv2.connectedComponentsWithStats(b, connectivity=4)
    out = []
    for i in range(1, n):
        x, y, w, al, ar = est[i]
        if not 4 < ar / PX ** 2 < 15:
            continue
        p = np.column_stack(np.nonzero(ids[y:y + al, x:x + w] == i))[:, ::-1].astype(np.float32)
        (cx, cy), (d1, d2), g = cv2.minAreaRect(p)
        if d1 < d2:
            d1, d2, g = d2, d1, g + 90
        if 3.2 < d1 / PX < 6.6 and 1.3 < d2 / PX < 2.9:
            out.append((x + cx, y + cy, math.radians(-g), d1 / PX))
    return out


def edificios(L, inv, obs):
    """Cada huella con su cubierta medida. En el borde se prolonga la altura de dentro para que el canto salga limpio."""
    ed = []
    for p, g in geo.capa("edificios"):
        i = str(p.get("sf16_bldgid"))
        polis = geo.anillos(g)
        if i[-4:] in NO_EDIFICIO or i[-4:] in POSTERIORES or not cerca(polis[0][0]):
            continue
        ed.append((i, polis, None, "z23"))
    for x in inv:
        if x["id"] in DE_1980:
            g = forma(x)[1]
            if x["id"] == "PZ-133":                                                       # por el norte llegaba hasta el edificio de Sacramento que sigue en pie
                q = st(g)
                q[:, 1] = np.minimum(q[:, 1], 60)
                g = de_st(q)
            ed.append((x["id"], [[g]], None if x["id"] in CON_2010 else float(x.get("alto_m") or 8), "z10"))
    for i, _, c, h, q in obs["desaparecidos"]:
        ed.append((i, [[np.array(q)]], float(h), None))
    roca = .45 * L.g1 + .25 * L.g2 + .30 * L.fino
    propio = {"PS-007": (92, 80, 74), "PZ-133": (176, 160, 149), "PQ-043": (176, 84, 66), "PZ-128": (222, 216, 209), "IG-CH011": (150, 128, 116)} | {o[0]: tuple(o[2]) for o in obs["desaparecidos"]}
    r = max(1, round(.35 * PX))
    disco = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    altas = []
    for i, polis, plano, vuelo in ed:
        cola = "".join(c for c in i[-4:] if c.isdigit())
        c = propio.get(i) or tuple(obs["cubiertas"].get(i[-4:], PALETA[int(cola or 0) % 6]))
        for poli in polis:
            v, m = L.mascara(poli)
            if v is None or (m > 127).sum() < PX * PX * 4:
                continue
            x0, y0, x1, y1 = v
            dentro = cv2.erode((m > 127).astype(np.uint8), disco) > 0
            if plano is None and dentro.any():
                a = L.z[vuelo][y0:y1, x0:x1] - L.suelo[y0:y1, x0:x1]
                a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(.5 * PX) | 1,) * 2))    # une los petos, que el láser da a puntos
                a = cv2.medianBlur(a, 5)
                k = distance_transform_edt(~dentro, return_distances=False, return_indices=True)
                a = np.clip(a[k[0], k[1]], 0, 230)
            else:                                                                         # sin medida: azotea plana con peto y casetón
                a = np.full(m.shape, float(plano or 8), np.float32)
                a[~(cv2.erode((m > 127).astype(np.uint8), np.ones((2 * r + 1,) * 2, np.uint8)) > 0)] += .9
                if (m > 127).sum() > 250 * PX * PX:
                    cy, cx = (int(q.mean()) for q in np.nonzero(m > 127))
                    a[cy - int(3 * PX):cy + int(3 * PX), cx - int(4 * PX):cx + int(5 * PX)] += 3.4
            altas.append((v, m, a.astype(np.float32)))
            med = float(np.median(a[m > 127]))
            tono = np.array(c, np.float32) * (1 + .22 * (roca[y0:y1, x0:x1, None] - .5))
            dm = (m > 127).astype(np.float32)
            k = (int(5 * PX) | 1,) * 2
            cerca_ = cv2.blur(a * dm, k) / np.maximum(cv2.blur(dm, k), .05)
            alto = np.clip((a - cerca_ - .45) / .5, 0, 1)[..., None] * (a < med + 9)[..., None]    # casetones, conductos y claraboyas: chapa clara
            tono = tono * (1 - .4 * alto) + np.array((182, 174, 167), np.float32) * .4 * alto
            tono *= np.where(a < 1.2, .84, 1)[..., None]                                  # patios a ras de suelo
            gy, gx = np.gradient(a, 1 / PX)
            n, zona, est, _ = cv2.connectedComponentsWithStats(((np.hypot(gx, gy) < .7) & (m > 127)).astype(np.uint8), connectivity=4)
            if n > 2:                                                                     # cada paño de cubierta, con su propia capa: la mayor conserva el color leído en la foto
                f = np.array([1.0] + [rng.choice((.80, .88, .93, .97, 1.0, 1.04, 1.09, 1.15)) if e[4] > 2 * PX * PX else 1.0 for e in est[1:]], np.float32)
                f[1 + int(est[1:, 4].argmax())] = 1
                tono *= cv2.blur(f[zona], (3, 3))[..., None]
            q = np.arange(m.shape[1])[None] if rng.random() < .5 else np.arange(m.shape[0])[:, None]
            tono *= np.where((q / PX + rng.random()) % .95 < .09, .955, 1)[..., None]      # juntas de la tela asfáltica
            q = (m.astype(np.float32) / 255)[..., None]
            L.im[y0:y1, x0:x1] = L.im[y0:y1, x0:x1] * (1 - q) + tono * q
    for (x0, y0, x1, y1), m, a in altas:
        z = L.alt[y0:y1, x0:x1]
        z[:] = np.where(m > 127, np.maximum(z, a), z)
    L.sobre = []                                                                          # coches de la cubierta aparcamiento: se quitan los de hoy y se guarda su sitio
    for _, g in obs["cubiertas_aparcamiento"]:
        (x0, y0, x1, y1), m = L.mascara([de_st(g)])
        z = L.alt[y0:y1, x0:x1]
        liso = cv2.morphologyEx(z, cv2.MORPH_OPEN, np.ones((int(3.4 * PX) | 1,) * 2, np.uint8))
        bulto = (z - liso) * (m > 127)
        for s, t, g_, largo in sueltos(bulto):
            L.sobre.append((S0 + (x0 + s) / PX, T1 - (y0 + t) / PX, g_, float(liso[min(int(t), liso.shape[0] - 1), min(int(s), liso.shape[1] - 1)])))
        z[:] = np.where((bulto > .25) & (bulto < 2.6), liso, z)
    for _, c, g in obs["manchas"]:
        a = dict(var=.16, tex=roca)
        if isinstance(g[0], list):
            L.poligono([de_st(g)], c, **a)
        else:
            L.disco(*(float(v) for v in geo.de_calle(g[0], g[1])), g[2], c, **a)
    for c, p in obs["tejados"]:
        L.poligono([np.array(p)], c, .12, roca)
    return ed


def arboles(L, obs, inv):
    """Los leídos en la foto aérea, más los de acera que salen en fotos a pie de la época. Las masas tupidas se llenan de copas pequeñas."""
    arb = [dict(id=a[0], x=a[1], y=a[2], r=a[3]) for a in obs["arboles"]]
    for x in inv:
        k, g = forma(x)
        if x["tipo"] == "arbol" and k == "punto" and x.get("en_1980") == "si" and x["_area"] not in ("parque", "plaza") and x["id"] not in obs["excluir"]:
            if min(math.hypot(g[0] - a["x"], g[1] - a["y"]) for a in arb) > 3:
                arb.append(dict(id=x["id"], x=g[0], y=g[1], r=max(1.2, float(x.get("ancho_m") or 3) / 2)))
    for i, _, p, _ in obs["masas"]:
        p = np.array(p)
        c0, c1 = p.min(0), p.max(0)
        puestos = []
        for _ in range(1500):
            q = c0 + nrng.random(2) * (c1 - c0)
            r = 1.0 if i == "AP-M2" else float(nrng.uniform(1.7, 2.4))
            if geo.dentro(p, *q) and all(math.hypot(q[0] - z[0], q[1] - z[1]) > (r + z[2]) * .62 for z in puestos):
                puestos.append((*q, r))
        arb += [dict(id=None, x=x, y=y, r=r) for x, y, r in puestos]
    for a in sorted(arb, key=lambda a: a["r"]):
        copa(L, a["x"], a["y"], a["r"], rng.choice([(72, 90, 50), (64, 84, 46), (82, 96, 54), (60, 82, 52), (76, 88, 48)]))
    return arb


def copa(L, x, y, r, base):
    """Copa hecha de muchas matas redondas, con su altura: la luz le saca el volumen."""
    q = pix([(x, y)])[0]
    R = int(r * PX) + 4
    x0, y0 = int(q[0]) - R, int(q[1]) - R
    if x0 < 0 or y0 < 0 or x0 + 2 * R >= W or y0 + 2 * R >= H:
        return
    yy, xx = np.mgrid[0:2 * R, 0:2 * R]
    h = np.zeros((2 * R, 2 * R), np.float32)
    col = np.zeros((2 * R, 2 * R), np.float32)
    alto = 2.6 + 1.5 * r
    for _ in range(int(34 + 26 * r * r)):
        a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
        d *= .93 + .10 * math.sin(3 * a + x) + .06 * math.sin(7 * a + y)                  # contorno irregular
        rb = rng.uniform(.30, .62) * (.7 + .12 * r) * PX
        cx, cy = q[0] - x0 + d * a_x(a) * (r * PX - rb * .7), q[1] - y0 + d * math.sin(a) * (r * PX - rb * .7)
        i0, i1, j0, j1 = max(0, int(cy - rb - 1)), min(2 * R, int(cy + rb + 2)), max(0, int(cx - rb - 1)), min(2 * R, int(cx + rb + 2))
        dd = (yy[i0:i1, j0:j1] - cy) ** 2 + (xx[i0:i1, j0:j1] - cx) ** 2
        k = np.sqrt(np.clip(rb * rb - dd, 0, None)) / PX
        z = np.where(dd < rb * rb, 1.2 + alto * math.sqrt(max(0, 1 - d * d * .82)) + k * 1.25 + rng.uniform(-.25, .25), 0)
        g = z > h[i0:i1, j0:j1]
        h[i0:i1, j0:j1][g] = z[g]
        col[i0:i1, j0:j1][g] = rng.uniform(.78, 1.18)
    a = cv2.GaussianBlur((h > 0).astype(np.float32), (0, 0), .06 * PX + .3)[..., None] * (col > 0)[..., None]
    v = L.im[y0:y0 + 2 * R, x0:x0 + 2 * R]
    f = (.86 + .28 * L.fino[y0:y0 + 2 * R, x0:x0 + 2 * R])[..., None]
    v[:] = v * (1 - a) + np.array(base, np.float32) * col[..., None] * f * a
    np.maximum(L.alt[y0:y0 + 2 * R, x0:x0 + 2 * R], h, out=L.alt[y0:y0 + 2 * R, x0:x0 + 2 * R])


a_x = math.cos

PINTURAS = [(226, 222, 214)] * 5 + [(206, 196, 172)] * 3 + [(150, 122, 88)] * 2 + [(112, 42, 40)] * 3 + [(168, 52, 44)] * 2 + [(52, 72, 58)] * 2 + [(94, 100, 66)] * 2 + [(48, 60, 88)] * 3 + \
    [(132, 158, 178)] * 3 + [(168, 168, 166)] * 3 + [(44, 42, 42)] * 3 + [(196, 164, 78)] * 2 + [(186, 110, 58)] + [(104, 84, 70)] * 2


def coche(L, s, t, ang, largo, ancho, color, techo=None, tranvia=False, base=0.0):
    """Coche americano de los setenta visto a plomo (ang en radianes, 0 = a lo largo de California)."""
    e = 40
    w, h = int((largo + .3) * e), int((ancho + .3) * e)
    c = np.zeros((h, w, 3), np.float32)
    c[:] = color
    m, a = np.zeros((h, w), np.uint8), np.zeros((h, w), np.float32)
    o = int(.15 * e)
    k = int((.14 if tranvia else .30) * e)
    cv2.rectangle(m, (o + k, o), (w - o - k, h - o), 255, -1)
    cv2.rectangle(m, (o, o + k), (w - o, h - o - k), 255, -1)
    for px, py in ((o + k, o + k), (w - o - k, o + k), (o + k, h - o - k), (w - o - k, h - o - k)):
        cv2.circle(m, (px, py), k, 255, -1)
    a[m > 0] = 2.9 if tranvia else .85
    X = lambda v: int(o + v * largo * e)
    Y = lambda v: int(o + v * ancho * e)
    if tranvia:
        c[:] = (150, 142, 134)
        cv2.rectangle(c, (X(.10), Y(.24)), (X(.90), Y(.76)), (176, 166, 156), -1)
        a[Y(.24):Y(.76), X(.10):X(.90)] = 3.3
        for v in (.10, .90):
            cv2.line(c, (X(v), Y(.05)), (X(v), Y(.95)), (120, 112, 104), 3)
    else:
        for v in (.0, 1.0):
            cv2.line(c, (X(v), Y(.08)), (X(v), Y(.92)), (196, 194, 190), int(.16 * e))
        cv2.fillPoly(c, [np.array([(X(.29), Y(.10)), (X(.29), Y(.90)), (X(.79), Y(.92)), (X(.79), Y(.08))])], (44, 48, 54))
        a[Y(.10):Y(.90), X(.31):X(.77)] = 1.12
        cv2.rectangle(c, (X(.39), Y(.14)), (X(.69), Y(.86)), tuple(float(v) for v in (techo or color)), -1)
        a[Y(.14):Y(.86), X(.39):X(.69)] = 1.38
        cv2.line(c, (X(.05), Y(.5)), (X(.27), Y(.5)), tuple(float(v) * .86 for v in color), 2)
    ca, sa = math.cos(ang), math.sin(ang)
    f = PX / e
    q = np.array([(s - S0) * PX, (T1 - t) * PX])
    R = int(math.hypot(largo, ancho) / 2 * PX) + 4
    x0, y0 = int(q[0]) - R, int(q[1]) - R
    if x0 < 0 or y0 < 0 or x0 + 2 * R >= W or y0 + 2 * R >= H:
        return
    M = np.array([[ca * f, sa * f, q[0] - x0 - (ca * w / 2 + sa * h / 2) * f], [-sa * f, ca * f, q[1] - y0 - (-sa * w / 2 + ca * h / 2) * f]], np.float32)
    g = lambda z: cv2.warpAffine(cv2.GaussianBlur(z, (0, 0), .45 / f), M, (2 * R, 2 * R), flags=cv2.INTER_LINEAR)
    al = g((m / 255).astype(np.float32))[..., None]
    v = L.im[y0:y0 + 2 * R, x0:x0 + 2 * R]
    v[:] = v * (1 - al) + g(c) * al
    hh = cv2.warpAffine(a, M, (2 * R, 2 * R), flags=cv2.INTER_NEAREST)
    hh = np.where(hh > 0, hh + base, 0).astype(np.float32)
    np.maximum(L.alt[y0:y0 + 2 * R, x0:x0 + 2 * R], hh, out=L.alt[y0:y0 + 2 * R, x0:x0 + 2 * R])


def coches(L, asfalto, inv, obs):
    """Relleno de época: ocupan los sitios de aparcar que el vuelo láser encontró ocupados; en 1981 se ven filas en los mismos bordillos, sin distinguirse cada coche."""
    zona = cv2.erode(asfalto, np.ones((3, 3), np.uint8)) > 0
    for x in inv:
        if x["id"] in ("PS-008", "MF-066", "IG-AP047", "FM-157"):
            v, m = L.mascara([forma(x)[1]])
            if v is not None:
                zona[v[1]:v[3], v[0]:v[2]] |= m > 127
    libre = L.alt < .3
    pinta = lambda: (rng.uniform(4.6, 5.6), rng.uniform(1.8, 2.0), rng.choice(PINTURAS), rng.choice([None, None, None, (226, 222, 214), (46, 42, 40), (120, 96, 70)]))
    sitios = [(S0 + x / PX, T1 - y / PX, g, 0.0) for x, y, g, _ in sueltos((L.z["z23"] - L.suelo) * (zona & libre))] + L.sobre
    for s, t, g, base in sitios:
        coche(L, s, t, g + (math.pi if rng.random() < .5 else 0), *pinta(), base=base)
    n = len(sitios)
    for _, s, a, b, paso, lleno in obs["filas_coches"]:                                   # aparcamientos al aire libre: la cubierta del garaje, llena en la foto de 1981
        for t in np.arange(a, b, -abs(paso) if b < a else abs(paso)):
            if rng.random() < lleno:
                coche(L, s + rng.uniform(-.25, .25), t + rng.uniform(-.1, .1), rng.choice((0, math.pi)) + rng.uniform(-.03, .03), rng.uniform(4.5, 5.4), 1.86, rng.choice(PINTURAS))
                n += 1
    for s, t, g in ((34, -1.55, 0), (252, 1.55, 0), (512, -1.55, 0)):
        coche(L, s, t, g, 8.4, 2.4, (0, 0, 0), tranvia=True)
    return n


def postes(L, inv):
    """Farolas, mástiles y sirena que constan: finos, pero su sombra se ve."""
    for x in inv:
        k, g = forma(x)
        if k != "punto" or x.get("en_1980") == "no" or x["id"] in ("CA-SIR-001", "FM-162"):
            continue
        if (x["tipo"] == "farola" and x.get("en_1980") == "si") or x["tipo"] == "sirena" or (x["tipo"] == "mastil" and x.get("en_1980") == "si"):
            q = pix([g])[0].astype(int)
            z = float(L.alt[min(H - 1, max(0, q[1])), min(W - 1, max(0, q[0]))])
            L.disco(*g, .13, (70, 66, 62), alto=z + float(x.get("alto_m") or 8))
            if x["tipo"] == "farola" and x["_area"] == "calle":
                s, t = (float(v) for v in geo.a_calle(*g))
                if abs(t) < 13:
                    L.linea(de_st([(s, t), (s, t - math.copysign(2.2, t))]), (96, 90, 86), .13)     # el brazo no lleva altura: haría sombra de muro
                    L.linea(de_st([(s, t - math.copysign(1.7, t)), (s, t - math.copysign(2.4, t))]), (182, 176, 170), .32)


def iluminar(L):
    """Sol, sombra arrojada y cielo sobre las alturas de verdad."""
    alt = cv2.bilateralFilter(L.alt, 5 if PX == 5 else 7, .22, .18 * PX)
    z = L.suelo + alt
    a = math.radians(90 - SOL[0]) - GIRO
    dx, dy, h = math.cos(a), -math.sin(a), math.radians(SOL[1])
    sol = 1 - sombras(z, dx, dy, math.tan(h) / PX, int(190 * PX))
    sol = cv2.GaussianBlur(sol, (0, 0), .07 * PX)
    m = cv2.resize(z, (W * 5 // PX, H * 5 // PX), interpolation=cv2.INTER_AREA) if PX != 5 else z
    ab = cv2.resize(cielo(m, 5.0), (W, H), interpolation=cv2.INTER_LINEAR)
    zs = cv2.GaussianBlur(z, (0, 0), .07 * PX) + (L.fino - .5) * .012
    gy, gx = np.gradient(zs, 1 / PX)
    gx, gy = np.clip(gx, -2.2, 2.2), np.clip(gy, -2.2, 2.2)
    n = 1 / np.sqrt(1 + gx * gx + gy * gy)
    ndl = np.clip((-gx * dx * math.cos(h) - gy * dy * math.cos(h) + math.sin(h)) * n, 0, None)
    luz_sol, luz_cielo = np.array((1.0, .95, .87), np.float32) * 3.0, np.array((.56, .62, .74), np.float32) * .92
    llano = luz_sol * math.sin(h) + luz_cielo
    lin = (np.clip(L.im, 0, 255) / 255) ** 2.2
    for k in range(3):
        lin[..., k] *= (luz_sol[k] * ndl * sol + luz_cielo[k] * ab * (.55 + .45 * n) + .05 * ab) / llano[k]
    return lin


def revelar(lin):
    """Película en color de 1981: contraste, sombras frías, luces cálidas y un grano fino."""
    c = np.clip(lin, 0, 1.6) ** (1 / 2.2)
    l = c.mean(2, keepdims=True)
    l2 = l - .045 * np.sin(2 * math.pi * np.clip(l, 0, 1))                                 # contraste solo en la luz: los colores no se disparan
    c = l2 + (c - l) * .94
    c = c * np.array((1.015, 1.0, .985), np.float32) + (1 - np.clip(l, 0, 1)) ** 3 * np.array((.004, .010, .026), np.float32)
    g = cv2.GaussianBlur(nrng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .6)
    c = cv2.GaussianBlur(c, (0, 0), .45) + g[..., None] * .013
    return np.clip(c * 255, 0, 255).astype(np.uint8)


def grua(im, obs):
    """La grúa torre de la obra de Sacramento con Joice, donde se ve en 1981: celosía de dos cordones, contrapluma con su contrapeso,
    mástil y sombra, para que a plomo se lea como una grúa y no como una raya suelta. Se pinta al final, por encima de todo."""
    o = obs["obra"]
    a, b = pix(np.array(o["pluma"]))
    q = pix([o["torre"]])[0]
    if np.linalg.norm(a - q) > np.linalg.norm(b - q):
        a, b = b, a                                                                       # «b» es la punta larga
    u = (b - q) / np.linalg.norm(b - q)
    n = np.array([-u[1], u[0]])
    cola = q - u * 14 * PX
    ancho = .8 * PX

    def linea(p0, p1, color, g, lienzo=None):
        cv2.line(im if lienzo is None else lienzo, tuple(int(v) for v in np.round(p0 * 16)), tuple(int(v) for v in np.round(p1 * 16)), color, max(1, round(g * PX)), cv2.LINE_AA, 4)

    def celosia(p0, p1, color, lienzo=None, off=0):
        for lado in (-1, 1):
            linea(p0 + n * ancho * lado + off, p1 + n * ancho * lado + off, color, .28, lienzo)
        k = max(1, int(np.linalg.norm(p1 - p0) / (2 * ancho)))
        for i in range(k):
            m0, m1 = p0 + (p1 - p0) * i / k, p0 + (p1 - p0) * (i + .5) / k
            m2 = p0 + (p1 - p0) * (i + 1) / k
            linea(m0 - n * ancho + off, m1 + n * ancho + off, color, .14, lienzo)
            linea(m1 + n * ancho + off, m2 - n * ancho + off, color, .14, lienzo)

    sombra = np.zeros(im.shape[:2], np.uint8)                                             # sol de poniente y algo al sur
    off = np.array([14.0, -7.0]) * PX
    celosia(cola, b, 255, sombra, off)
    linea(q, q + off, 255, 1.6, sombra)
    im[sombra > 0] = (im[sombra > 0] * .68).astype(np.uint8)
    celosia(cola, b, (206, 128, 58))
    for d in (12.0, 9.8):                                                                 # contrapeso de hormigón
        c = q - u * d * PX
        linea(c - n * 1.5 * PX, c + n * 1.5 * PX, (150, 148, 142), 1.8)
    r = 1.7 * PX
    caja = np.round(np.array([q + u * r + n * r, q - u * r + n * r, q - u * r - n * r, q + u * r - n * r])).astype(np.int32)
    cv2.fillPoly(im, [caja], (214, 140, 66), cv2.LINE_AA)
    cv2.polylines(im, [caja], True, (96, 60, 34), max(1, PX // 4), cv2.LINE_AA)
    for i, j in ((0, 2), (1, 3)):
        linea(caja[i].astype(float), caja[j].astype(float), (96, 60, 34), .2)
    cab = q + u * 1.4 * PX + n * 2.4 * PX                                                 # cabina del gruista
    linea(cab - u * .7 * PX, cab + u * .7 * PX, (226, 222, 210), 1.3)


def hacer():
    t = [time.time()]

    def paso(n):
        t.append(time.time())
        print(f"  {n}: {t[-1] - t[-2]:.1f} s", flush=True)

    inv, obs = inventario(), leer("observado1981.json")
    L = Lienzo()
    paso("lienzo")
    asfalto = suelo(L)
    pintura(L, inv)
    paso("suelo")
    jardines(L, inv, obs)
    paso("jardines")
    ed = edificios(L, inv, obs)
    paso("edificios")
    arb = arboles(L, obs, inv)
    paso("árboles")
    n = coches(L, asfalto, inv, obs)
    postes(L, inv)
    paso(f"{n} coches y postes")
    im = revelar(iluminar(L))
    grua(im, obs)
    paso("luz")
    cv2.imwrite(str(SAL / "base.png"), im[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 2])
    (SAL / "arboles.json").write_text(json.dumps([a for a in arb if a["id"]], ensure_ascii=False), encoding="utf-8")
    paso("guardar")
    print((H, W), "px;", len(inv), "objetos del inventario;", len(obs["arboles"]), "árboles leídos;", len([a for a in arb if a["id"]]), "con número;", len(ed), "edificios")


if __name__ == "__main__":
    hacer()
