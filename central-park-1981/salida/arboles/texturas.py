"""python texturas.py : atlas de hojas, cortezas, hojarasca y hierba a partir de las fotos CC0 de pbr/ -> tex/.

Hojas: se recortan una a una de los LeafSet (ambientCG), se llevan al tono de finales de octubre y se montan en ramilletes.
Cortezas: 8 tiras de 256x1024 = 0,8 m de contorno x 3,2 m de alto. Las normales salen en convención OpenGL.
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

TEX = Path(__file__).parent / "tex"
TEX.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
C, K = 1024, 2           # lado de cada celda del atlas de hojas y escala de los trazos (pensados para 512)
CH = 512                 # celda de la hierba
rng = random.Random(1980)
npr = np.random.default_rng(1027)


def foto(i, mapa, lado=None):
    im = Image.open(PBR / i / f"{mapa}.jpg").convert("L" if mapa in ("opacidad", "rugosidad") else "RGB")
    if lado:
        im = im.resize((lado, lado * im.height // im.width), Image.LANCZOS)
    return np.array(im).astype(np.float32)


def normal_gl(i, lado=None):
    n = foto(i, "normal", lado)
    n[..., 1] = 255 - n[..., 1]
    return n


# ------------------------------------------------------------------ hojas sueltas
def hojas(i, giro, minimo=1500):
    """Cada hoja del LeafSet como (rgba, normal), con el pecíolo abajo y la punta arriba."""
    c, o, n = foto(i, "color", 1024), foto(i, "opacidad", 1024), normal_gl(i, 1024)
    eti, num = ndimage.label(o > 100)
    out = []
    for k, sl in enumerate(ndimage.find_objects(eti), 1):
        mio = eti[sl] == k
        if mio.sum() < minimo:
            continue
        a = np.dstack([c[sl], np.where(mio, o[sl], 0)]).astype(np.uint8)
        nn = n[sl].astype(np.uint8)
        a, nn = np.rot90(a, giro).copy(), np.rot90(nn, giro).copy()
        if giro % 4:                                   # al girar la imagen giran también las componentes x, y
            th = math.radians(90 * giro)
            x, y = nn[..., 0] / 127.5 - 1, nn[..., 1] / 127.5 - 1
            nn[..., 0] = np.clip((x * math.cos(th) - y * math.sin(th) + 1) * 127.5, 0, 255)
            nn[..., 1] = np.clip((x * math.sin(th) + y * math.cos(th) + 1) * 127.5, 0, 255)
        out.append((a, nn))
    assert out, i
    return out


def tono(hoja, color, propio=0.25, v=1.0):
    """Lleva la hoja al color pedido conservando nervios, manchas y bordes de la foto."""
    a, n = hoja
    op = a[..., 3] > 100
    rgb = a[..., :3].astype(np.float32)
    lum = rgb @ np.array((.3, .59, .11), np.float32)
    media = lum[op].mean()
    nuevo = np.array(color, np.float32) * np.clip(1 + (lum / media - 1) * .9, .35, 1.7)[..., None]
    resto = rgb * (np.dot(color, (.3, .59, .11)) / media)
    out = a.copy()
    out[..., :3] = np.clip((nuevo * (1 - propio) + resto * propio) * v, 0, 255)
    return out, n


ARCE = hojas("LeafSet027", 0)
ARCE_SIN_ROJO = [h for h in ARCE if (lambda p: (p[:, 0] > p[:, 1] * 1.25).mean() < .3)(h[0][h[0][..., 3] > 100][:, :3].astype(float))] or ARCE
ARCE_ROJO = [h for h in ARCE if h not in ARCE_SIN_ROJO] if False else ARCE
HIEDRA = hojas("LeafSet029", 1)      # trilobulada: hace de hoja de plátano
TILO = hojas("LeafSet023", 1)
OLMO = hojas("LeafSet024", 0)
PERAL = hojas("LeafSet022", 0)
ROBLE = hojas("LeafSet030", -1, 700)


def abanico():
    """Ginkgo: silueta en abanico sobre la textura de una hoja fotografiada."""
    base = TILO[0]
    im = Image.fromarray(base[0]).resize((256, 256))
    nn = np.array(Image.fromarray(base[1]).resize((256, 256)))
    m = Image.new("L", (256, 256), 0)
    d = ImageDraw.Draw(m)
    d.pieslice([8, -10, 248, 390], 222, 318, fill=255)
    d.polygon([(128, 40), (119, 6), (138, 6)], fill=0)
    d.line([(128, 180), (128, 254)], fill=255, width=6)
    a = np.array(im)
    a[..., :3] = np.array(Image.fromarray(a[60:200, 60:200, :3]).resize((256, 256)))
    a[..., 3] = np.array(m)
    return [(a, nn)]


GINKGO = abanico()


# ------------------------------------------------------------------ lienzo con color y normal
class Lienzo:
    def __init__(self, an=C, al=C):
        self.c = Image.new("RGBA", (an, al), (0, 0, 0, 0))
        self.n = Image.new("RGB", (an, al), (128, 128, 255))
        self.d = ImageDraw.Draw(self.c)

    def palo(self, pts, ancho, col=(74, 60, 46)):
        self.d.line(pts, fill=col + (255,), width=max(1, int(ancho * K)), joint="curve")

    def hoja(self, h, x, y, ang, largo, estrecho=1.0, centrada=False):
        """Pecíolo en (x, y); ang en grados, antihorario desde arriba."""
        a, n = h
        esc = largo / a.shape[0]
        tam = (max(2, int(a.shape[1] * esc * estrecho)), max(2, int(largo)))
        ia = Image.fromarray(a).resize(tam, Image.LANCZOS).rotate(ang, Image.BICUBIC, expand=True)
        nn = Image.fromarray(n).resize(tam, Image.LANCZOS).rotate(ang, Image.BICUBIC, expand=True, fillcolor=(128, 128, 255))
        v = np.array(nn).astype(np.float32) / 127.5 - 1
        th = math.radians(ang)
        vx, vy = v[..., 0].copy(), v[..., 1].copy()
        v[..., 0] = vx * math.cos(th) - vy * math.sin(th)
        v[..., 1] = vx * math.sin(th) + vy * math.cos(th)
        nn = Image.fromarray(np.clip((v + 1) * 127.5, 0, 255).astype(np.uint8))
        k = 0 if centrada else largo / 2
        cx, cy = x - math.sin(th) * k, y - math.cos(th) * k
        pos = (int(cx - ia.width / 2), int(cy - ia.height / 2))
        mas = ia.getchannel("A")
        self.n.paste(nn, pos, mas)
        capa = Image.new("RGBA", self.c.size, (0, 0, 0, 0))
        capa.paste(ia, pos)
        self.c.alpha_composite(capa)
        self.d = ImageDraw.Draw(self.c)


def pesado(paleta):
    return rng.choices([p[0] for p in paleta], [p[1] for p in paleta])[0]


def racimo(formas, paleta, largo, n, compuesta=False, propio=.22):
    """Ramillo que nace abajo en el centro, con huecos entre las hojas."""
    L = Lienzo()
    W = C
    largo = largo * K
    eje = [(W * .5, W), (W * (.5 + rng.uniform(-.05, .05)), W * .70), (W * (.5 + rng.uniform(-.09, .09)), W * .45),
           (W * (.5 + rng.uniform(-.12, .12)), W * .17)]
    ramas = [eje]
    L.palo(eje, 7)
    for k in range(6):
        b = eje[1 + k % 2]
        s = -1 if k % 2 else 1
        m = (b[0] + s * W * rng.uniform(.10, .19), b[1] - W * rng.uniform(0, .14) - (k // 2) * W * .06)
        f = (b[0] + s * W * rng.uniform(.25, .38), m[1] - W * rng.uniform(.02, .17))
        L.palo([b, m, f], 3.5)
        ramas.append([b, m, f])
    anclas = [(r[i][0] + (r[i + 1][0] - r[i][0]) * j / 8, r[i][1] + (r[i + 1][1] - r[i][1]) * j / 8)
              for r in ramas for i in range(len(r) - 1) for j in range(1, 9)]
    anclas = [a for a in anclas if a[1] < W * .84]
    puntas = [r[-1] for r in ramas]
    for i in range(n):
        ax, ay = puntas[i] if i < len(puntas) else rng.choice(anclas)
        col = pesado(paleta)
        fondo = 1 - .3 * max(0, 1 - i / n * 1.8)                  # las de debajo, más oscuras
        ll = largo * rng.uniform(.72, 1.18)
        ang = math.degrees(math.atan2(-(ax - W / 2), -(ay - W * .72))) + rng.uniform(-75, 75)
        px, py = ax + rng.gauss(0, W * .03), ay + rng.gauss(0, W * .03)
        th = math.radians(ang)
        m = 8 * K
        px = min(max(px, m + max(0, math.sin(th)) * ll + ll * .3), W - m - max(0, -math.sin(th)) * ll - ll * .3)
        py = min(max(py, m + max(0, math.cos(th)) * ll + ll * .15), W - m - max(0, -math.cos(th)) * ll - ll * .15)
        L.palo([(ax, ay), (px, py)], 2)
        if compuesta:
            lr = ll * 3
            ex = min(max(px - math.sin(th) * lr, 30 * K), W - 30 * K)
            ey = min(max(py - math.cos(th) * lr, 30 * K), W - 30 * K)
            L.palo([(px, py), (ex, ey)], 2, (120, 110, 52))
            dire = math.degrees(math.atan2(-(ex - px), -(ey - py)))
            for j in range(1, 8):
                q = (px + (ex - px) * j / 8, py + (ey - py) * j / 8)
                for s in (-1, 1):
                    if rng.random() < .82:
                        L.hoja(tono(rng.choice(formas), col, propio, fondo), q[0], q[1], dire + s * rng.uniform(55, 80), ll * .5)
        else:
            L.hoja(tono(rng.choice(formas), col, propio, fondo), px, py, ang, ll, rng.uniform(.5, 1.0))
    return L


def pinocha():
    """Ramillo de pino negro: penachos de agujas, con el verde muestreado de la conífera fotografiada."""
    c, o = foto("LeafSet019", "color", 1024), foto("LeafSet019", "opacidad", 1024)
    verdes = c[o > 200]
    S = 2
    L = Lienzo(C * S, C * S)
    W = C * S
    eje = [(W * .5, W), (W * .48, W * .66), (W * .52, W * .36), (W * .5, W * .2)]
    L.palo(eje, 14)
    centros = [(W * .5, W * .24)]
    for k in range(9):
        b = eje[1 + k % 2]
        s = -1 if k % 2 else 1
        f = (b[0] + s * W * rng.uniform(.14, .31), b[1] - W * rng.uniform(-.04, .24))
        L.palo([b, f], 8)
        centros += [f, ((b[0] + f[0]) / 2, (b[1] + f[1]) / 2)]
    for cx, cy in centros:
        for _ in range(75):
            a = rng.gauss(0, 1.5)                             # hacia arriba, en abanico
            ll = W * rng.uniform(.07, .15)
            col = verdes[rng.randrange(len(verdes))] * np.array((.98, .96, .92)) * rng.uniform(.6, 1.35)
            if rng.random() < .07:
                col = np.array((150, 122, 66)) * rng.uniform(.7, 1.1)
            x, y = cx + rng.gauss(0, 7) * K, cy + rng.gauss(0, 7) * K
            q = (min(max(x + math.sin(a) * ll, 10 * K), W - 10 * K), min(max(y - math.cos(a) * ll, 10 * K), W - 10 * K))
            L.d.line([(x, y), q], fill=tuple(int(v) for v in np.clip(col, 0, 255)) + (255,), width=3 * K)
    L.c = L.c.resize((C, C), Image.LANCZOS)
    L.n = L.n.resize((C, C))
    return L


def sangrar(a, n=None):
    """Extiende el color por debajo de lo transparente (sin halos en los mipmaps)."""
    op = a[..., 3] > 110
    if op.any():
        _, (i, j) = ndimage.distance_transform_edt(~op, return_indices=True)
        a[..., :3] = a[i, j, :3]
    return a


VERDE, OLIVA, VERDE_AM = (86, 102, 46), (118, 118, 48), (142, 138, 50)
AMARILLO, ORO, OCRE = (188, 160, 50), (198, 152, 42), (158, 118, 46)
PARDO, ROJO, TAN = (118, 84, 46), (140, 56, 34), (150, 112, 66)


def sauce():
    """Varas colgantes de sauce llorón: hojas estrechas y largas a lo largo de tallos casi verticales."""
    L = Lienzo()
    W = C
    for k in range(17):
        x = W * (.06 + .88 * (k + rng.random() * .6) / 17)
        y0, y1 = W * rng.uniform(.02, .22), W * rng.uniform(.68, .98)
        pts = [(x + math.sin(t * 2.2 + k) * W * .018, y0 + (y1 - y0) * t) for t in np.linspace(0, 1, 9)]
        L.palo(pts, 1.6, (128, 112, 52))
        n = int((y1 - y0) / (W * .022))
        for i in range(n):
            t = (i + rng.random()) / n
            px, py = x + math.sin(t * 2.2 + k) * W * .018, y0 + (y1 - y0) * t
            col = pesado([((130, 134, 56), 4), ((156, 148, 58), 3), ((108, 122, 52), 2), ((184, 162, 62), 1)])
            s = 1 if i % 2 else -1
            L.hoja(tono(rng.choice(PERAL), col, .2, rng.uniform(.8, 1.15)), px, py, 180 + s * rng.uniform(8, 34), W * rng.uniform(.085, .125), .24)
    return L


def cipres():
    """Ciprés calvo: ramillos planos de acículas finas, ya cobrizos a finales de octubre."""
    L = Lienzo()
    W = C
    eje = [(W * .5, W), (W * .48, W * .66), (W * .52, W * .36), (W * .5, W * .14)]
    L.palo(eje, 7, (96, 62, 42))
    ramas = []
    for k in range(18):
        t = .08 + .86 * k / 18
        b = (W * (.5 + .02 * math.sin(k)), W * (1 - .86 * t))
        s = -1 if k % 2 else 1
        f = (b[0] + s * W * rng.uniform(.16, .38), b[1] - W * rng.uniform(.0, .16))
        L.palo([b, f], 2.4, (108, 76, 46))
        ramas.append((b, f))
    ramas.append(((W * .5, W * .3), (W * .5, W * .04)))
    for b, f in ramas:
        col = np.array(pesado([((148, 96, 44), 4), ((168, 112, 46), 3), ((122, 108, 46), 2), ((112, 72, 40), 1)]))
        d = np.array((f[0] - b[0], f[1] - b[1]))
        d /= np.linalg.norm(d)
        per = np.array((-d[1], d[0]))
        for j in range(46):
            t = j / 46
            q = np.array(b) + (np.array(f) - np.array(b)) * t
            for s in (-1, 1):
                e = q + (per * s * .8 + d * .6) * W * .036 * (1 - .5 * t) * rng.uniform(.7, 1.2)
                L.d.line([tuple(q), tuple(e)], fill=tuple(int(v) for v in np.clip(col * rng.uniform(.75, 1.25), 0, 255)) + (255,), width=3 * K)
    return L


# largo = longitud de la hoja en px de una celda de 512; con ramillos de unos 0,75 m en el modelo, 70 px = 10 cm
celdas = [
    racimo(OLMO, [(AMARILLO, 5), ((204, 176, 58), 3), (VERDE_AM, 2), (OCRE, 1)], 70, 105, propio=.18),          # 0 olmo amarillo
    racimo(OLMO, [(OLIVA, 4), (VERDE_AM, 3), (VERDE, 2), (AMARILLO, 2), (TAN, 1)], 70, 120, propio=.22),         # 1 olmo verde
    racimo(ROBLE, [((96, 82, 36), 3), ((128, 66, 34), 3), (PARDO, 2), (VERDE, 2), (ROJO, 1)], 112, 72),          # 2 roble rojo
    racimo(ROBLE, [(VERDE, 5), ((98, 92, 40), 3), (OLIVA, 2), (PARDO, 1)], 100, 80),                             # 3 roble verde pardo
    racimo(ARCE, [((158, 46, 30), 5), ((188, 82, 34), 3), ((134, 40, 34), 2), (ORO, 1)], 92, 70, propio=.3),     # 4 arce rojo
    racimo(ARCE, [(AMARILLO, 4), (ORO, 3), ((196, 112, 36), 2), (VERDE_AM, 2)], 100, 66, propio=.35),            # 5 arce amarillo y naranja
    racimo(HIEDRA, [(VERDE_AM, 3), (OCRE, 3), (TAN, 2), (OLIVA, 3), (PARDO, 1)], 104, 58),                       # 6 plátano
    racimo(TILO, [(VERDE_AM, 3), (AMARILLO, 3), (OLIVA, 2), (TAN, 1)], 72, 100),                                 # 7 tilo y tulípero
    racimo(PERAL, [((104, 110, 44), 4), (VERDE_AM, 3), (AMARILLO, 2), ((166, 92, 40), 1)], 80, 92),              # 8 cerezo negro
    racimo(PERAL, [((150, 150, 58), 4), (AMARILLO, 3), (VERDE_AM, 2)], 50, 30, compuesta=True),                  # 9 robinia
    sauce(),                                                                                                     # 10 sauce llorón
    cipres(),                                                                                                    # 11 ciprés calvo
    racimo(TILO, [((174, 112, 40), 4), ((190, 140, 48), 3), ((140, 90, 38), 2), (VERDE_AM, 1)], 66, 110),        # 12 haya cobriza
    racimo(PERAL, [((136, 46, 38), 4), ((112, 40, 40), 3), ((160, 70, 38), 2), (OLIVA, 1)], 66, 85),             # 13 cornejo y cerezo japonés rojizo
    pinocha(),                                                                                                   # 14 pino
    racimo(OLMO, [((82, 98, 42), 5), ((100, 106, 44), 3), (OLIVA, 2), (PARDO, 1)], 58, 150),                     # 15 arbusto
]
atlas = np.zeros((2048, 2048, 4), np.uint8)
natlas = np.zeros((2048, 2048, 3), np.uint8)
for k, L in enumerate(celdas):
    a = np.array(L.c.resize((512, 512), Image.LANCZOS))
    a = sangrar(a)
    a[:3, :, 3] = a[-2:, :, 3] = a[:, :2, 3] = a[:, -2:, 3] = 0
    s = (slice((k // 4) * 512, (k // 4 + 1) * 512), slice((k % 4) * 512, (k % 4 + 1) * 512))
    atlas[s] = a
    natlas[s] = np.array(L.n.resize((512, 512)))
Image.fromarray(atlas, "RGBA").save(TEX / "hojas.png")
Image.fromarray(natlas).save(TEX / "hojas_n.png")
print("hojas")


def estrella():
    """Liquidambar: hoja en estrella de cinco puntas sobre la textura de una hoja de arce fotografiada."""
    a, nn = ARCE[0]
    col = np.array(Image.fromarray(a[..., :3]).resize((256, 256)))
    m = Image.new("L", (256, 256), 0)
    d = ImageDraw.Draw(m)
    pts = []
    for k in range(10):
        ang = math.radians(k * 36)
        r = (122 if k % 2 == 0 else 46) * (.8 if k in (4, 6) else 1)
        pts.append((128 + math.sin(ang) * r, 128 - math.cos(ang) * r))
    d.polygon(pts, fill=255)
    d.line([(128, 140), (128, 254)], fill=255, width=6)
    centro = np.array(Image.fromarray(col[70:190, 70:190]).resize((256, 256)))
    return [(np.dstack([centro, np.array(m)]).astype(np.uint8), np.array(Image.fromarray(nn).resize((256, 256))))]


ESTRELLA = estrella()
AILANTO = PERAL
celdas2 = [
    racimo(ARCE_SIN_ROJO, [((92, 100, 46), 4), ((112, 106, 48), 3), ((126, 92, 48), 2)], 100, 66),            # 0 falso platano
    racimo(PERAL, [((112, 58, 62), 3), ((128, 92, 48), 3), ((150, 120, 52), 2)], 92, 22, compuesta=True),     # 1 fresno: morado y bronce
    racimo(PERAL, [((132, 142, 56), 4), ((160, 150, 58), 3), ((150, 118, 56), 1)], 104, 22, compuesta=True),  # 2 ailanto
    racimo(ROBLE, [((78, 98, 40), 5), ((100, 108, 44), 3), ((128, 100, 44), 1)], 70, 120),                    # 3 roble turco
    racimo(TILO, [((134, 142, 52), 4), ((170, 158, 56), 3), ((100, 116, 44), 2)], 80, 84),                    # 4 morera
    racimo(TILO, [((188, 176, 92), 4), ((166, 164, 78), 3), ((150, 128, 66), 1)], 58, 120),                   # 5 almez
    racimo(HIEDRA, [((206, 102, 34), 4), ((180, 58, 30), 3), ((216, 148, 40), 2), (VERDE_AM, 1)], 80, 76),    # 6 sasafras
    racimo(OLMO, [((182, 92, 36), 4), ((156, 62, 32), 3), ((188, 130, 44), 2)], 62, 120),                     # 7 carpe
    racimo(ESTRELLA, [((110, 38, 56), 3), ((156, 48, 34), 3), ((190, 130, 40), 2), ((94, 100, 40), 2)], 92, 78, propio=.1),  # 8 liquidambar
    racimo(TILO, [(AMARILLO, 4), ((176, 168, 92), 3), (VERDE_AM, 2)], 68, 110),                               # 9 tilo plateado
    racimo(OLMO, [((82, 102, 40), 5), ((100, 112, 42), 3), (VERDE_AM, 1)], 52, 160),                          # 10 olmo ingles
    racimo(ARCE_SIN_ROJO, [((88, 108, 42), 5), ((112, 120, 44), 3), (AMARILLO, 1)], 102, 68),                 # 11 arce noruego verde
    racimo(ROBLE, [((66, 84, 34), 5), ((86, 84, 36), 2), ((128, 62, 32), 1), ((138, 92, 40), 1)], 80, 110),   # 12 roble de los pantanos
    racimo(PERAL, [((200, 176, 54), 4), ((170, 162, 56), 3), (VERDE_AM, 2)], 46, 34, compuesta=True),         # 13 acacia de tres espinas
    racimo(PERAL, [((110, 118, 46), 4), ((146, 132, 48), 3), ((176, 138, 44), 2), ((170, 84, 36), 1)], 84, 56),  # 14 cerezo negro ralo
    racimo(PERAL, [((200, 100, 36), 3), ((160, 104, 44), 3), ((184, 132, 46), 2), ((120, 96, 44), 1)], 68, 90),  # 15 cerezo ornamental
]
atlas = np.zeros((2048, 2048, 4), np.uint8)
natlas = np.zeros((2048, 2048, 3), np.uint8)
for k, L in enumerate(celdas2):
    a = sangrar(np.array(L.c.resize((512, 512), Image.LANCZOS)))
    a[:3, :, 3] = a[-2:, :, 3] = a[:, :2, 3] = a[:, -2:, 3] = 0
    s = (slice((k // 4) * 512, (k // 4 + 1) * 512), slice((k % 4) * 512, (k % 4 + 1) * 512))
    atlas[s] = a
    natlas[s] = np.array(L.n.resize((512, 512)))
Image.fromarray(atlas, "RGBA").save(TEX / "hojas2.png")
Image.fromarray(natlas).save(TEX / "hojas2_n.png")
print("hojas2")

# ------------------------------------------------------------------ hojarasca: izquierda un corro, derecha (arriba) un reguero
sueltas = [(h, c) for grupo, cols in ((ROBLE, (TAN, PARDO, (134, 92, 50), OCRE)), (ARCE, (OCRE, AMARILLO, TAN, PARDO)),
                                      (HIEDRA, (TAN, OCRE, (170, 142, 70))), (OLMO, (OCRE, (178, 150, 60), PARDO)))
           for h in grupo[:6] for c in cols]
L = Lienzo(2048, 1024)


def migas(x0, y0, an, al, mascara):
    for mapa in ("ScatteredLeaves001",):
        c, o = foto(mapa, "color", 1536)[:al, :an], foto(mapa, "opacidad", 1536)[:al, :an]
        n = normal_gl(mapa, 1536)[:al, :an]
        lu = (c @ np.array((.3, .59, .11)))[..., None]
        rgba = np.dstack([lu * np.array((1.25, .98, .66)) * .75 + c * .25, np.where(mascara > .72, o, 0)])
        im = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA")
        L.c.alpha_composite(im, (x0, y0))
        L.n.paste(Image.fromarray(n.astype(np.uint8)), (x0, y0), im.getchannel("A"))
        L.d = ImageDraw.Draw(L.c)


def mancha(an, al, sem):
    r = ndimage.zoom(np.random.default_rng(sem).random((9, 9)), (al / 9, an / 9), order=3)
    y, x = np.mgrid[0:al, 0:an]
    d = np.hypot((x - an / 2) / (an / 2), (y - al / 2) / (al / 2))
    return np.clip((1 - d) * 1.5 + (r - .5) * 1.1, 0, 1)


migas(0, 0, 1024, 1024, mancha(1024, 1024, 3))
migas(1024, 0, 1024, 256, mancha(1024, 256, 4))
for _ in range(520):
    r, a = abs(rng.gauss(0, .24)) * 1024, rng.uniform(0, 6.283)
    if r > 440:
        continue
    h, c = rng.choice(sueltas)
    L.hoja(tono(h, c, .35, rng.uniform(.75, 1.1)), 512 + r * math.cos(a), 512 + r * math.sin(a), rng.uniform(0, 360),
           rng.uniform(46, 80), rng.uniform(.6, 1), True)
for _ in range(230):
    h, c = rng.choice(sueltas)
    x = rng.uniform(1080, 1990)
    y = 128 + rng.gauss(0, 38) * math.sin(math.pi * (x - 1040) / 990)
    L.hoja(tono(h, c, .35, rng.uniform(.75, 1.1)), x, min(max(y, 45), 210), rng.uniform(0, 360), rng.uniform(46, 76),
           rng.uniform(.6, 1), True)
Image.fromarray(sangrar(np.array(L.c)), "RGBA").save(TEX / "hojarasca.png")
L.n.save(TEX / "hojarasca_n.png")
print("hojarasca")

# ------------------------------------------------------------------ hierba: 4 matas de 512x512 (verde, verde, seca alta, maleza)
g = foto("Grass004", "color", 512).reshape(-1, 3)
cesped = Path(__file__).parent.parent / "suelo/tex/ces_a.png"
if not cesped.exists():
    cesped = cesped.with_name("cesped.png")
if cesped.exists():
    base = np.array(Image.open(cesped).convert("RGB")).reshape(-1, 3).mean(0)
    g = g * (base / g.mean(0))
S = 2
atlas = np.zeros((1024, 1024, 4), np.uint8)
for k, (n, alto, ancho, seca) in enumerate(((190, .62, 8, .2), (240, .85, 8, .25), (230, .98, 9, .55), (260, .95, 9, .35))):
    W = CH * S
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(n):
        x = W / 2 + max(-.45, min(.45, rng.gauss(0, .22))) * W
        h = W * alto * rng.uniform(.35, 1.0) * (1 - abs(x / W - .5) * .7)
        lado = rng.gauss((x / W - .5) * .7, .22) * h
        col = g[rng.randrange(len(g))] * rng.uniform(1.35, 1.9)
        if rng.random() < seca:
            col = np.array((158, 136, 82)) * rng.uniform(.7, 1.15)
        col = col * (.82 + .3 * i / n)
        a = ancho * S * rng.uniform(.6, 1.2) / 2
        pts = [(x + lado * t * t, W - h * t * (1 - .12 * t * t), a * (1 - t) + .6) for t in np.linspace(0, 1, 7)]
        d.polygon([(px - w, py) for px, py, w in pts] + [(px + w, py) for px, py, w in pts[::-1]],
                  fill=tuple(int(v) for v in np.clip(col, 0, 255)) + (255,))
        if k >= 2 and rng.random() < .1:                  # espigas y hojas anchas de la maleza
            px, py = pts[-1][:2]
            for _ in range(14):
                qx, qy = px + rng.gauss(0, 8), py + rng.gauss(14, 18)
                r = rng.uniform(3, 7)
                d.ellipse([qx - r * .6, qy - r, qx + r * .6, qy + r], fill=(146, 122, 78, 255))
    a = sangrar(np.array(im.resize((CH, CH), Image.LANCZOS)))
    a[:4, :, 3] = a[:, :3, 3] = a[:, -3:, 3] = 0
    atlas[(k // 2) * CH:(k // 2 + 1) * CH, (k % 2) * CH:(k % 2 + 1) * CH] = a
Image.fromarray(atlas, "RGBA").save(TEX / "hierba.png")
print("hierba")

# ------------------------------------------------------------------ cortezas
AN, AL = 256, 1024
# (foto, metros de foto que cubre, tinte)
CORTEZAS = [("japanese_sycamore", 1.0, (.80, .78, .72)),      # 0 platano: manchas
            ("Bark012", .7, (.80, .74, .80)),                 # 1 arce
            ("bark_platanus", .7, (.66, .64, .66)),           # 2 cerezo, cornejo
            ("Bark001", .9, (.72, .69, .65)),                 # 3 roble
            ("bark_brown_02", .9, (.92, .97, 1.08)),           # 4 olmo: surcos hondos
            ("trident_maple_bark", 1.2, (.82, .80, .86)),     # 5 haya: lisa y gris
            ("Bark007", .8, (.82, .78, .74)),                 # 6 robinia, sauce, tulipero
            ("pine_bark", .9, (.80, .78, .78))]               # 7 pino y cipres
mapas = {k: np.zeros((AL, AN * 8, 3), np.float32) for k in ("color", "normal", "rugosidad")}
for k, (i, metros, tinte) in enumerate(CORTEZAS):
    lado = int(round(metros * AN / .8))
    alto = AL // max(1, round(AL / lado))
    for nombre in mapas:
        a = normal_gl(i) if nombre == "normal" else foto(i, nombre)
        if a.ndim == 2:
            a = np.dstack([a] * 3)
        a = np.array(Image.fromarray(a.astype(np.uint8)).resize((lado, alto), Image.LANCZOS)).astype(np.float32)
        if lado < AN + 24:
            a = np.tile(a, (1, 2, 1))
        # tira de AN columnas sin costura: los últimos 24 px se funden con los que preceden al primero
        tira = a[:, 24:AN + 24].copy()
        t = np.linspace(0, 1, 24)[None, :, None]
        tira[:, -24:] = tira[:, -24:] * (1 - t) + a[:, :24] * t
        if nombre == "color":
            tira *= np.array(tinte, np.float32)
        mapas[nombre][:, k * AN:(k + 1) * AN] = np.tile(tira, (AL // alto + 1, 1, 1))[:AL]
Image.fromarray(np.clip(mapas["color"], 0, 255).astype(np.uint8)).save(TEX / "corteza.png")
Image.fromarray(np.clip(mapas["normal"], 0, 255).astype(np.uint8)).save(TEX / "corteza_n.png")
Image.fromarray(np.clip(mapas["rugosidad"][..., 0], 0, 255).astype(np.uint8)).save(TEX / "corteza_r.png")
print("cortezas")
