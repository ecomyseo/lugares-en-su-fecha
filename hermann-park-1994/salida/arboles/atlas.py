"""python -X utf8 atlas.py [celda ...] : atlas único de la vegetación -> tex/arboles.png y tex/arboles_n.png (2048 x 4096).

Con números, dibuja solo esas celdas en _trabajo/ (se pueden lanzar varios a la vez); `atlas.py montar` junta lo que haya.
Rejilla de 4 x 8 celdas de 512 px. Filas 0 a 6, ramillos recortados; fila 7, ocho cortezas de 256 x 512 (0,8 x 1,6 m).
Las hojas son fotografías CC0 (ambientCG) recortadas una a una y llevadas al verde de septiembre; las agujas, las palmas y las
flores se dibujan. Cada hoja lleva su propia inclinación en el mapa de normales: es lo que hace que la copa chispee al sol.
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

AQUI = Path(__file__).parent
TEX, TRA = AQUI / "tex", AQUI / "_trabajo"
TEX.mkdir(exist_ok=True)
TRA.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
C, COLS, FILAS = 512, 4, 8
LUM = np.array((.3, .59, .11), np.float32)


# ------------------------------------------------------------------ hojas fotografiadas
def foto(i, mapa, lado=None):
    im = Image.open(PBR / i / f"{mapa}.jpg").convert("L" if mapa in ("opacidad", "rugosidad") else "RGB")
    if lado:
        im = im.resize((lado, lado * im.height // im.width), Image.LANCZOS)
    return np.array(im).astype(np.float32)


def normal_gl(i, lado=None):
    n = foto(i, "normal", lado)
    n[..., 1] = 255 - n[..., 1]
    return n


def hojas(i, giro, alto=128, minimo=1500):
    """Cada hoja como (rgba, normal xy), con el pecíolo abajo y la punta arriba, ya reducida a `alto` px."""
    c, o, n = foto(i, "color", 1024), foto(i, "opacidad", 1024), normal_gl(i, 1024)
    eti, _ = ndimage.label(o > 100)
    out = []
    for k, sl in enumerate(ndimage.find_objects(eti), 1):
        mio = eti[sl] == k
        if mio.sum() < minimo:
            continue
        a = np.dstack([c[sl], np.where(mio, o[sl], 0)]).astype(np.uint8)
        nn = n[sl].astype(np.uint8)
        a, nn = np.rot90(a, giro).copy(), np.rot90(nn, giro).copy()
        if giro % 4:
            th = math.radians(90 * giro)
            x, y = nn[..., 0] / 127.5 - 1, nn[..., 1] / 127.5 - 1
            nn[..., 0] = np.clip((x * math.cos(th) - y * math.sin(th) + 1) * 127.5, 0, 255)
            nn[..., 1] = np.clip((x * math.sin(th) + y * math.cos(th) + 1) * 127.5, 0, 255)
        tam = (max(2, a.shape[1] * alto // a.shape[0]), alto)
        out.append((np.array(Image.fromarray(a).resize(tam, Image.LANCZOS)), np.array(Image.fromarray(nn).resize(tam, Image.LANCZOS))))
    assert out, i
    return out


class Hojas:
    """Se leen solo si alguna celda las pide."""
    ficha = {"palma": ("LeafSet027", 0), "elipse": ("LeafSet022", 0), "ancha": ("LeafSet024", 0), "corazon": ("LeafSet023", 1),
             "hiedra": ("LeafSet029", 1)}
    leidas = {}

    def __class_getitem__(cls, k):
        if k not in cls.leidas:
            cls.leidas[k] = hojas(*cls.ficha[k])
        return cls.leidas[k]


def tono(hoja, color, v=1.0, nervio=.75):
    a, n = hoja
    op = a[..., 3] > 100
    lum = a[..., :3].astype(np.float32) @ LUM
    nuevo = np.array(color, np.float32) * np.clip(1 + (lum / lum[op].mean() - 1) * nervio, .5, 1.5)[..., None]
    out = a.copy()
    out[..., :3] = np.clip(nuevo * v, 0, 255)
    return out, n


PLATANO = [(82, 108, 46), (92, 118, 50), (72, 98, 42), (100, 124, 54), (78, 106, 48)]
POLVO = [(118, 126, 74), (126, 132, 82)]
SECA = [(148, 116, 60), (126, 94, 52)]
HUNT = [(58, 84, 40), (66, 94, 44), (50, 74, 36), (60, 90, 46)]
ACACIA = [(74, 92, 54), (84, 102, 62), (62, 82, 46), (94, 110, 70), (70, 90, 56)]
ALAMO = [(84, 116, 52), (96, 128, 58), (74, 104, 46), (104, 134, 64)]
CLARO = [(112, 146, 62), (124, 158, 70), (100, 132, 56), (132, 162, 82)]
PLAZA = [(68, 96, 42), (78, 106, 46), (58, 84, 38), (86, 112, 52)]
SETO = [(58, 86, 40), (68, 96, 44), (50, 76, 36), (82, 108, 50)]
HIEDRA = [(46, 74, 36), (58, 88, 40), (40, 64, 34), (70, 98, 48)]
PINO = [(46, 74, 44), (54, 84, 48), (40, 66, 40), (60, 90, 50)]
CIPRES = [(52, 72, 38), (60, 80, 42), (44, 62, 34), (68, 88, 46)]
# ciprés calvo a mediados de octubre: verde amarillento que empieza a ponerse óxido
CALVO_V = [(96, 118, 48), (84, 108, 44), (112, 126, 54), (124, 126, 52), (78, 100, 42)]
CALVO_O = [(178, 104, 44), (158, 84, 36), (190, 126, 54), (146, 74, 34), (170, 112, 50)]
AMBAR = [(76, 104, 44), (88, 114, 48), (68, 94, 40), (112, 110, 46), (132, 92, 44)]
CEDRO = [(62, 86, 62), (72, 96, 70), (54, 76, 54), (80, 104, 74)]
PALMERA = [(86, 104, 58), (96, 114, 64), (74, 92, 52)]


# ------------------------------------------------------------------ lienzo
class Lienzo:
    def __init__(self, semilla):
        self.r = random.Random(f"sf1980-{semilla}")
        self.c = np.zeros((C, C, 4), np.float32)
        self.n = np.zeros((C, C, 3), np.float32)
        self.n[..., 2] = 1
        self.ao = np.ones((C, C), np.float32)

    def _poner(self, rgba, nor, px, py, sombra=.42):
        h, w = rgba.shape[:2]
        x0, y0, x1, y1 = max(0, px), max(0, py), min(C, px + w), min(C, py + h)
        if x1 <= x0 or y1 <= y0:
            return
        rgba, nor = rgba[y0 - py:y1 - py, x0 - px:x1 - px], nor[y0 - py:y1 - py, x0 - px:x1 - px]
        a = rgba[..., 3:4] / 255
        # lo de debajo queda en sombra: la misma silueta, algo mayor y corrida hacia abajo
        g = 5
        X0, Y0, X1, Y1 = max(0, x0 - g), max(0, y0 - g), min(C, x1 + g), min(C, y1 + g + 3)
        m = np.zeros((Y1 - Y0, X1 - X0), np.float32)
        yy, xx = y0 - Y0 + 3, x0 - X0 + 1
        hh, ww = min(a.shape[0], m.shape[0] - yy), min(a.shape[1], m.shape[1] - xx)
        m[yy:yy + hh, xx:xx + ww] = a[:hh, :ww, 0]
        self.ao[Y0:Y1, X0:X1] *= 1 - sombra * ndimage.uniform_filter(m, 7)
        s = slice(y0, y1), slice(x0, x1)
        fuera = self.c[s][..., 3:4] / 255
        alfa = a + fuera * (1 - a)
        self.c[s][..., :3] = (rgba[..., :3] * a + self.c[s][..., :3] * fuera * (1 - a)) / np.maximum(alfa, 1e-4)
        self.c[s][..., 3:4] = alfa * 255
        self.n[s] = nor * a + self.n[s] * (1 - a)
        self.ao[s] = a[..., 0] + self.ao[s] * (1 - a[..., 0])

    def hoja(self, h, x, y, ang, largo, estrecho=1.0, inclina=.36, enves=False):
        """Hoja centrada en (x, y); ang en grados, antihorario desde arriba."""
        a, n = h
        tam = (max(2, int(a.shape[1] * largo / a.shape[0] * estrecho)), max(2, int(largo)))
        ia = Image.fromarray(a).resize(tam, Image.BOX if largo < 64 else Image.BILINEAR).rotate(ang, Image.BILINEAR, expand=True)
        inn = np.array(Image.fromarray(n).resize(tam, Image.BILINEAR).rotate(ang, Image.BILINEAR, expand=True, fillcolor=(128, 128, 255)))
        inn = inn.astype(np.float32) / 127.5 - 1
        th = math.radians(ang)
        r = inn.copy()
        r[..., 0] = .8 * (inn[..., 0] * math.cos(th) - inn[..., 1] * math.sin(th)) + self.r.gauss(0, inclina)
        r[..., 1] = .8 * (inn[..., 0] * math.sin(th) + inn[..., 1] * math.cos(th)) + self.r.gauss(-.06, inclina)
        rgba = np.array(ia).astype(np.float32)
        if enves:                                         # el envés es más pálido y mate
            rgba[..., :3] = rgba[..., :3] * .55 + np.array((150, 158, 128), np.float32) * .45
        self._poner(rgba, r, int(x - ia.width / 2), int(y - ia.height / 2))

    def trazo(self, pts, ancho, col, v=1.0, inclina=.25, sombra=.25):
        """Ramita o aguja: línea con su normal al azar."""
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        m = int(ancho) + 3
        x0, y0, x1, y1 = int(min(xs)) - m, int(min(ys)) - m, int(max(xs)) + m, int(max(ys)) + m
        im = Image.new("L", ((x1 - x0) * 2, (y1 - y0) * 2), 0)
        ImageDraw.Draw(im).line([((x - x0) * 2, (y - y0) * 2) for x, y in pts], fill=255, width=max(1, round(ancho * 2)), joint="curve")
        a = np.array(im.resize((x1 - x0, y1 - y0), Image.BOX)).astype(np.float32)
        rgba = np.empty(a.shape + (4,), np.float32)
        rgba[..., :3] = np.array(col, np.float32) * v
        rgba[..., 3] = a
        nor = np.empty(a.shape + (3,), np.float32)
        nor[:] = (self.r.gauss(0, inclina), self.r.gauss(0, inclina), 1)
        self._poner(rgba, nor, x0, y0, sombra)

    def gota(self, x, y, radio, col, v=1.0):
        """Pétalo o baya redonda."""
        k = int(radio) + 3
        yy, xx = np.mgrid[0:2 * k, 0:2 * k].astype(np.float32)
        d = np.hypot(xx - k, (yy - k) * 1.15)
        rgba = np.empty((2 * k, 2 * k, 4), np.float32)
        rgba[..., :3] = np.array(col, np.float32) * v
        rgba[..., 3] = np.clip(radio - d + .5, 0, 1) * 255
        nor = np.empty((2 * k, 2 * k, 3), np.float32)
        nor[:] = (self.r.gauss(0, .4), self.r.gauss(0, .4), 1)
        self._poner(rgba, nor, int(x) - k, int(y) - k, .2)

    def fin(self, hondo=.30):
        """(rgba, normal) con la sombra propia puesta y el color llevado a lo transparente, para que los mips no saquen halos."""
        c = self.c.copy()
        c[..., :3] *= (hondo + (1 - hondo) * self.ao)[..., None]
        op = c[..., 3] > 60
        idx = ndimage.distance_transform_edt(~op, return_distances=False, return_indices=True)
        c[..., :3] = c[idx[0], idx[1], :3]
        n = self.n[idx[0], idx[1]]
        n = n / np.linalg.norm(n, axis=-1, keepdims=True)
        n[..., 2] = np.maximum(n[..., 2], .25)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return c.clip(0, 255).astype(np.uint8), ((n + 1) * 127.5).clip(0, 255).astype(np.uint8)


# ------------------------------------------------------------------ ramillos de hoja ancha
def ramillo(sem, juego, verdes, largo, n, estrecho=1.0, secas=0.0, polvo=0.0, ramas=6, apertura=.86, enves=.10, inclina=.36, punta=0.0):
    """Ramita con ramas alternas; las hojas salen a los lados de cada rama y las de encima quedan más claras."""
    l = Lienzo(sem)
    r = l.r
    ejes = [[(256, 506), (250 + r.randint(-16, 16), 330), (256 + r.randint(-34, 34), 78)]]
    for i in range(ramas):
        f = (i + .6) / ramas
        y = 484 - 372 * f
        lado = 1 if i % 2 else -1
        ancho = 214 * apertura * math.sin(math.pi * min(1, .30 + .60 * f)) ** .5
        fin = (256 + lado * ancho * r.uniform(.72, 1.02), y - r.uniform(26, 118))
        ejes.append([(254, y), ((254 + fin[0]) / 2, (y + fin[1]) / 2 + r.uniform(-14, 10)), fin])
    for i, e in enumerate(ejes):
        l.trazo(e, 6.5 if i == 0 else 3.4, (84, 72, 52), r.uniform(.8, 1.05))
    puntos = []
    for k in range(n):
        e = ejes[0] if r.random() < .22 else r.choice(ejes[1:])
        s = min(1.0, .12 + .9 * r.random() ** .75)
        a, b = (e[0], e[1]) if s < .5 else (e[1], e[2])
        u = (s % .5) * 2 if s < 1 else 1
        x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        rumbo = math.degrees(math.atan2(-(b[0] - a[0]), -(b[1] - a[1])))      # antihorario desde arriba
        ang = rumbo + r.choice((-1, 1)) * r.uniform(12, 96) if r.random() > punta else r.uniform(-28, 28)
        L = largo * r.uniform(.68, 1.14)
        d = L * r.uniform(.35, .85)
        th = math.radians(ang)
        x, y = x - math.sin(th) * d, y - math.cos(th) * d
        m = L * .60
        puntos.append((min(max(x, m), C - m), min(max(y, m), C - m), ang, L))
    # primero las de los bordes, luego las del centro: la ramita queda abombada
    puntos.sort(key=lambda p: -((p[0] - 256) ** 2 + (p[1] - 250) ** 2) * r.uniform(.45, 1))
    for k, (x, y, ang, L) in enumerate(puntos):
        q = r.random()
        col = r.choice(SECA) if q < secas else r.choice(POLVO) if q < secas + polvo else r.choice(verdes)
        l.hoja(tono(r.choice(juego), col, r.uniform(.80, 1.10) * (.86 + .18 * k / n)), x, y, ang, L, estrecho * r.uniform(.78, 1.06),
               inclina, enves=r.random() < enves)
    return l.fin()


def pano_hiedra(sem, n):
    """Paño de hiedra: hojas solapadas que cuelgan, con huecos en el borde."""
    l = Lienzo(sem)
    r = l.r
    for k in range(10):
        x = r.uniform(70, 440)
        l.trazo([(256, 505), ((256 + x) / 2 + r.uniform(-40, 40), 300), (x, r.uniform(40, 200))], 3, (72, 58, 40))
    for k in range(n):
        while True:
            x, y = r.uniform(-1, 1), r.uniform(-1, 1)
            if abs(x) ** 2.6 + abs(y) ** 2.6 <= 1:
                break
        l.hoja(tono(r.choice(Hojas["hiedra"]), r.choice(HIEDRA), r.uniform(.78, 1.1)), 256 + x * 216, 256 + y * 216, r.uniform(130, 230),
               r.uniform(44, 74), inclina=.3, enves=r.random() < .04)
    return l.fin()


# ------------------------------------------------------------------ coníferas
def pino(sem, velas=False):
    """Punta de rama de pino: brotes con pinceles de agujas; con `velas`, brotes nuevos tiesos y claros hacia arriba."""
    l = Lienzo(sem)
    r = l.r
    brotes = [((256, 504), (256 + r.uniform(-20, 20), 150))]
    for i in range(7):
        y = 440 - 40 * i + r.uniform(-14, 14)
        lado = 1 if i % 2 else -1
        brotes.append(((256, y), (256 + lado * r.uniform(110, 176) * (1 - .05 * i), y - r.uniform(70, 150))))
    for a, b in brotes:
        l.trazo([a, b], 5, (92, 74, 54))
    agujas = []
    for a, b in brotes:
        largo = math.hypot(b[0] - a[0], b[1] - a[1])
        rumbo = math.atan2(b[0] - a[0], -(b[1] - a[1]))
        for _ in range(int(largo * 1.05)):
            u = r.random() ** .6
            x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
            th = rumbo + r.choice((-1, 1)) * abs(r.gauss(.75, .32)) * (1.1 - .55 * u)
            L = r.uniform(46, 88)
            agujas.append((r.random(), x, y, x + math.sin(th) * L, y - math.cos(th) * L))
    agujas.sort()
    for k, x, y, x2, y2 in agujas:
        x2, y2 = min(max(x2, 4), C - 4), min(max(y2, 4), C - 4)
        l.trazo([(x, y), ((x + x2) / 2, (y + y2) / 2 + 2), (x2, y2)], 2.3, r.choice(PINO), r.uniform(.7, 1.25), .4, .16)
    if velas:
        for a, b in brotes:
            y2 = max(8, b[1] - r.uniform(60, 104))
            l.trazo([b, (b[0] + r.uniform(-5, 5), y2)], 8, (146, 138, 88), r.uniform(.9, 1.1), .3, .1)
            for _ in range(34):
                y = b[1] + (y2 - b[1]) * r.random()
                th = r.gauss(0, .42)
                L = r.uniform(14, 34)
                l.trazo([(b[0], y), (b[0] + math.sin(th) * L, max(3, y - math.cos(th) * L))], 1.8, (116, 142, 84), r.uniform(.85, 1.15), .4, .06)
    return l.fin(.34)


def escamas(sem, verdes, cuelga=0.0, n=120, grueso=4.6, claro=1.0):
    """Ramillo de ciprés o cedro: plumas que se bifurcan, de fuera hacia dentro."""
    l = Lienzo(sem)
    r = l.r
    l.trazo([(256, 506), (252, 330), (256, 150)], 6, (86, 70, 52))
    plumas = []
    for k in range(n):
        u = r.random() ** .8
        abre = r.uniform(.35, 1.25) * (1.1 - .5 * u)
        plumas.append((r.random() + (1 - abs(abre)) * .3, 256 + r.uniform(-8, 8), 490 - 380 * u, r.choice((-1, 1)) * abre, r.uniform(80, 210) * (1.0 - .35 * u)))
    plumas.sort()
    for _, x, y, abre, largo in plumas:
        v, col, pts = r.uniform(.72, 1.2) * claro, r.choice(verdes), [(x, y)]
        th = abre
        for i in range(6):
            th += r.uniform(-.10, .10) + cuelga * (.22 if th > 0 else -.22)
            px, py = pts[-1]
            pts.append((min(max(px + math.sin(th) * largo / 6, 6), C - 6), min(max(py - math.cos(th) * largo / 6, 6), C - 6)))
        for i in range(1, len(pts)):
            for s in (-1, 1):
                if r.random() < .86:
                    a2 = th + s * r.uniform(.5, .95)
                    L = largo * r.uniform(.10, .20) * (1.15 - i / 7)
                    q = pts[i]
                    l.trazo([q, (min(max(q[0] + math.sin(a2) * L, 4), C - 4), min(max(q[1] - math.cos(a2) * L, 4), C - 4))],
                            grueso * r.uniform(.6, .95), col, v * r.uniform(.85, 1.15), .42, .14)
        l.trazo(pts, grueso, col, v, .4, .2)
    return l.fin(.34)


def taxodio(sem, oxido, n=165):
    """Ramillo de ciprés calvo (Taxodium distichum): ramas finas y ramillas colgantes, cada una con dos filas de hojitas planas de 1 a 1,7 cm."""
    l = Lienzo(sem)
    r = l.r
    madera = (112, 84, 62)
    tallo = [(256, 508), (250, 400), (258, 280), (252, 160), (256, 70)]
    l.trazo(tallo, 6, madera)
    ramas = []
    for k in range(11):
        u = .06 + .90 * k / 10
        y = 500 - 420 * u
        lado = 1 if k % 2 else -1
        L = 215 * (1 - .52 * u) * r.uniform(.85, 1.1)
        p = [(254, y)]
        for i in range(1, 7):                                  # sale casi horizontal y cae por la punta
            f = i / 6
            p.append((254 + lado * L * f, y - L * .30 * f + L * .42 * f * f))
        l.trazo(p, 3.4, madera, r.uniform(.85, 1.1))
        ramas += [(q, lado * (.35 + .5 * i / 6)) for i, q in enumerate(p[1:], 1)] * 2
    ramas += [((254 + r.uniform(-4, 4), r.uniform(70, 330)), r.uniform(-.9, .9)) for _ in range(12)]
    r.shuffle(ramas)
    for k in range(n):
        (x, y), abre = ramas[k % len(ramas)]
        x, y = x + r.uniform(-12, 12), y + r.uniform(-9, 9)
        seco = r.random() < oxido
        col = r.choice(CALVO_O if seco else CALVO_V)
        punta = r.choice(CALVO_O) if r.random() < .08 + oxido * .6 else col            # la punta cambia antes que la base
        v = r.uniform(.74, 1.2)
        th, largo = math.pi - abre * r.uniform(.5, 1.3) + r.uniform(-.35, .35), r.uniform(40, 76)       # cuelga
        eje = [(x, y)]
        for i in range(12):
            th += r.uniform(-.05, .05) + (math.pi - th) * .05
            eje.append((eje[-1][0] + math.sin(th) * largo / 12, eje[-1][1] - math.cos(th) * largo / 12))
        l.trazo(eje, 1.9, (138, 116, 62) if not seco else (142, 86, 46), v, .3, .10)
        for i in range(1, 13):
            f = i / 12
            c_ = [a + (b - a) * f for a, b in zip(col, punta)]
            q = eje[i]
            hl = 9.0 * math.sin(math.pi * min(1, .16 + .84 * f) ** .8) ** .5 * r.uniform(.85, 1.1) + 1.8
            for s in (-1, 1):
                for m in (0, .5):
                    b0 = (q[0] - (eje[i][0] - eje[i - 1][0]) * m, q[1] - (eje[i][1] - eje[i - 1][1]) * m)
                    a = th + s * r.uniform(.95, 1.25)
                    l.trazo([b0, (min(max(b0[0] + math.sin(a) * hl, 3), C - 3), min(max(b0[1] - math.cos(a) * hl, 3), C - 3))], 1.9, tuple(c_), v * r.uniform(.88, 1.14), .38, .05)
    return l.fin(.34)


def palma(sem):
    """Palma pinnada entera: el nervio en el centro y los folíolos a los dos lados (la celda mide 0,9 x 3 m)."""
    l = Lienzo(sem)
    r = l.r
    for k in range(150):
        f = (k // 2 + r.random() * .5) / 75
        y = 500 - 448 * f
        lado = 1 if k % 2 else -1
        L = 236 * math.sin(math.pi * min(1, .10 + .88 * f) ** .9) ** .55 * r.uniform(.86, 1.04)
        sube = 30 + 34 * f
        l.trazo([(256, y), (256 + lado * L * .55, y - sube * .62 + 2), (256 + lado * L, max(4, y - sube + r.uniform(-5, 10)))], 4.0,
                r.choice(PALMERA), r.uniform(.72, 1.18), .4, .2)
    l.trazo([(256, 510), (256, 40)], 6, (136, 136, 84), 1.0, .1, .1)
    return l.fin(.34)


# ------------------------------------------------------------------ flor y fondo
def flores(sem):
    """Mata baja con cabezuelas rojas: el arriate de la mansión."""
    l = Lienzo(sem)
    r = l.r
    for k in range(120):
        l.hoja(tono(r.choice(Hojas["corazon"]), r.choice(PLAZA), r.uniform(.75, 1.05)), r.uniform(50, 462), r.uniform(190, 470), r.uniform(-180, 180), r.uniform(48, 70))
    for k in range(30):
        x, y = r.uniform(44, 468), r.uniform(40, 330)
        l.trazo([(x + r.uniform(-14, 14), min(500, y + 130)), (x, y)], 2.4, (92, 118, 58))
        col = r.choice(((186, 26, 30), (204, 38, 36), (168, 20, 28), (212, 58, 44)))
        for q in range(26):
            a, d = r.uniform(0, 6.28), 25 * math.sqrt(r.random())
            px, py = x + math.cos(a) * d, y + math.sin(a) * d * .8
            l.gota(px, py, r.uniform(4.2, 6.4), col, r.uniform(.7, 1.15))
    return l.fin(.36)


def fondo(sem):
    """Follaje cerrado y en sombra para el alma de setos y matas (sin huecos)."""
    l = Lienzo(sem)
    r = l.r
    l.c[...] = (22, 32, 17, 255)
    for k in range(1100):
        l.hoja(tono(r.choice(Hojas["elipse"]), r.choice(SETO), r.uniform(.45, .95)), r.uniform(0, C), r.uniform(0, C), r.uniform(0, 360), r.uniform(28, 42))
    c, n = l.fin(.25)
    c[..., 3] = 255
    return c, n


# ------------------------------------------------------------------ cortezas
def corteza():
    """Ocho tiras de 256 x 512 px = 0,8 m de contorno x 1,6 m de alto (la malla las usa de ida y vuelta, sin costura)."""
    color, normal = np.zeros((C, 4 * C, 4), np.uint8), np.zeros((C, 4 * C, 3), np.uint8)
    color[..., 3] = 255
    cp = Path("D:/dev/central-park-1981/salida/arboles/tex")

    def tira(i, tinte, contraste=1.0):
        c, n = foto(i, "color", 512), normal_gl(i, 512)
        c = np.tile(c, (C // c.shape[0] + 1, 1, 1))[:C, :256]
        n = np.tile(n, (C // n.shape[0] + 1, 1, 1))[:C, :256]
        lum = c @ LUM
        return np.array(tinte, np.float32) * np.clip(1 + (lum / lum.mean() - 1) * contraste, .3, 1.8)[..., None], n

    pl = np.array(Image.open(cp / "corteza.png").convert("RGB").crop((0, 0, 256, 512))).astype(np.float32)
    pn = np.array(Image.open(cp / "corteza_n.png").convert("RGB").crop((0, 0, 256, 512))).astype(np.float32)
    lum = (pl @ LUM)[..., None]
    rng = np.random.default_rng(80)
    # palmera: cicatrices de las palmas en rombos
    y, x = np.mgrid[0:C, 0:256] / 64.0
    a, b = (x + y * .9) % 1, (x - y * .9) % 1
    rombo = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)) * 2
    ruido = ndimage.gaussian_filter(rng.random((C, 256)), (6, 1.2), mode="wrap")
    ruido = (ruido - ruido.mean()) / ruido.std()
    alto = np.clip(rombo * 1.7, 0, 1) + ruido * .10
    pal = np.array((122, 104, 82), np.float32) * np.clip(.42 + .62 * alto, .25, 1.25)[..., None]
    gy, gx = np.gradient(ndimage.gaussian_filter(alto, 1.2))
    pal_n = np.dstack([-gx * 5, gy * 5, np.ones_like(gx)])
    pal_n = (pal_n / np.linalg.norm(pal_n, axis=-1, keepdims=True) + 1) * 127.5
    tiras = [
        (pl, pn),                                       # 0 plátano, a placas claras
        tira("Bark012", (104, 90, 72)),                 # 1 parda lisa
        tira("Bark001", (80, 71, 58)),                  # 2 rugosa oscura
        tira("Bark007", (134, 110, 82)),                # 3 madera del tutor
        (pal, pal_n),                                   # 4 palmera
        tira("Bark012", (150, 140, 120), .7),           # 5 clara y lisa
        tira("Bark001", (104, 82, 64), 1.15),           # 6 pino, a placas
        (lum * .30 + np.array((58, 54, 42), np.float32) * (lum / lum.mean()) * .62, pn),      # 7 plátano viejo, oscuro y nudoso
    ]
    for k, (c, n) in enumerate(tiras):
        color[:, k * 256:(k + 1) * 256, :3] = c.clip(0, 255)
        normal[:, k * 256:(k + 1) * 256] = n.clip(0, 255)
    return color, normal


CELDAS = {
    # 0-3 plátano de paseo (hoja de 12 cm en un ramillo de 0,58 m); la 3, más suelta
    0: lambda: ramillo(0, Hojas["palma"], PLATANO, 106, 108, secas=.010, polvo=.03, ramas=6, inclina=.52),
    1: lambda: ramillo(1, Hojas["palma"], PLATANO, 100, 122, secas=.015, polvo=.05, ramas=7, inclina=.52),
    2: lambda: ramillo(2, Hojas["palma"], PLATANO, 110, 98, secas=.022, polvo=.06, ramas=6, inclina=.52),
    3: lambda: ramillo(3, Hojas["palma"], PLATANO, 106, 68, secas=.012, polvo=.04, ramas=5, inclina=.52),
    # 4-5 acacia de madera negra (Huntington Park): filodio en hoz de 9 a 11 cm por 2, oliva mate; 6, hoja elíptica menuda y oscura
    4: lambda: ramillo(4, Hojas["elipse"], ACACIA, 92, 250, .44, ramas=9, enves=.10, inclina=.40, punta=.35),
    5: lambda: ramillo(5, Hojas["elipse"], ACACIA, 84, 290, .46, ramas=9, enves=.10, inclina=.40, punta=.35),
    6: lambda: ramillo(6, Hojas["elipse"], HUNT, 60, 320, ramas=8, enves=.05),
    # 7-8 árbol alto y derecho de la iglesia: hoja pequeña, clara y brillante
    7: lambda: ramillo(7, Hojas["corazon"], ALAMO, 58, 250, ramas=9, enves=.16, inclina=.5, punta=.3),
    8: lambda: ramillo(8, Hojas["corazon"], ALAMO, 54, 285, ramas=9, enves=.16, inclina=.5, punta=.3),
    # 9-10 árbol claro
    9: lambda: ramillo(9, Hojas["elipse"], CLARO, 82, 210, .62, ramas=8, enves=.10, inclina=.42),
    10: lambda: ramillo(10, Hojas["elipse"], CLARO, 76, 240, .62, ramas=8, enves=.10, inclina=.42),
    # 11 y 15 frondosos de la plaza
    11: lambda: ramillo(11, Hojas["ancha"], PLAZA, 68, 220, ramas=8, polvo=.02),
    15: lambda: ramillo(15, Hojas["corazon"], PLAZA, 70, 230, ramas=8, polvo=.02),
    # 12-14 seto recortado: hoja de 3 cm
    12: lambda: ramillo(12, Hojas["elipse"], SETO, 42, 620, ramas=11, enves=.03, apertura=1.0),
    13: lambda: ramillo(13, Hojas["elipse"], SETO, 38, 700, ramas=11, enves=.03, apertura=1.0),
    14: lambda: ramillo(14, Hojas["elipse"], SETO, 46, 540, ramas=10, enves=.04, polvo=.03, apertura=1.0),
    16: lambda: pano_hiedra(16, 260),
    17: lambda: pano_hiedra(17, 175),
    18: lambda: pino(18),
    19: lambda: pino(19, True),
    # 20-21 ciprés calvo: el verde que vira y el ya cobrizo (en San Francisco son el ciprés de copa negra)
    20: lambda: taxodio(20, .07),
    21: lambda: taxodio(21, .62),
    22: lambda: palma(22),
    23: lambda: flores(23),
    24: lambda: fondo(24),
    # 25 tapizante bajo; 26 liquidámbar (en San Francisco, el cedro); 27 plátano ralo de la punta
    25: lambda: ramillo(25, Hojas["hiedra"], HIEDRA, 40, 520, ramas=9, enves=.05, apertura=1.0),
    26: lambda: ramillo(26, Hojas["palma"], AMBAR, 78, 150, secas=.03, ramas=7, inclina=.5),
    27: lambda: ramillo(27, Hojas["palma"], PLATANO, 100, 52, secas=.012, polvo=.04, ramas=5, enves=.2, inclina=.52),
    28: corteza,
}


def montar():
    color = np.zeros((FILAS * C, COLS * C, 4), np.uint8)
    normal = np.full((FILAS * C, COLS * C, 3), 128, np.uint8)
    normal[..., 2] = 255
    faltan = []
    for i in CELDAS:
        f = TRA / f"celda_{i:02d}.npz"
        if not f.exists():
            faltan.append(i)
            continue
        d = np.load(f)
        y, x = (i // COLS * C, i % COLS * C) if i < 28 else (7 * C, 0)
        color[y:y + d["c"].shape[0], x:x + d["c"].shape[1]] = d["c"]
        normal[y:y + d["n"].shape[0], x:x + d["n"].shape[1]] = d["n"]
    Image.fromarray(color).save(TEX / "arboles.png")
    Image.fromarray(normal).resize((COLS * C // 2, FILAS * C // 2), Image.BOX).save(TEX / "arboles_n.png")
    print("atlas montado; faltan", faltan)


def meter(celdas):
    """Cambia solo esas celdas en el atlas que ya hay (el resto viene de San Francisco)."""
    color, normal = np.array(Image.open(TEX / "arboles.png")), np.array(Image.open(TEX / "arboles_n.png"))
    for i in celdas:
        d = np.load(TRA / f"celda_{i:02d}.npz")
        y, x = i // COLS * C, i % COLS * C
        color[y:y + C, x:x + C] = d["c"]
        normal[y // 2:(y + C) // 2, x // 2:(x + C) // 2] = np.array(Image.fromarray(d["n"]).resize((C // 2, C // 2), Image.BOX))
    Image.fromarray(color).save(TEX / "arboles.png")
    Image.fromarray(normal).save(TEX / "arboles_n.png")
    print("cambiadas", celdas)


if __name__ == "__main__":
    if sys.argv[1:] == ["montar"]:
        montar()
    elif sys.argv[1:2] == ["meter"]:
        meter([int(a) for a in sys.argv[2:]])
    else:
        for i in [int(a) for a in sys.argv[1:]] or list(CELDAS):
            c, n = CELDAS[i]()
            np.savez(TRA / f"celda_{i:02d}.npz", c=c, n=n)
            print("celda", i, "cubierta %.0f %%" % (100 * (c[..., 3] > 110).mean()), flush=True)
        if len(sys.argv) == 1:
            montar()
