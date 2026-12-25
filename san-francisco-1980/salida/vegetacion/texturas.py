"""python -X utf8 texturas.py : atlas de ramillos, cortezas y follaje de fondo -> tex/.

Hojas fotografiadas CC0 (ambientCG) recortadas una a una, llevadas al verde de principios de septiembre (algo de polvo y
alguna hoja seca en el plátano) y montadas en ramillos. Normales en OpenGL (las de origen son DirectX: verde invertido).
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
C = 512                  # lado de cada celda del atlas de ramillos (4 x 4 = 2048)
rng = random.Random(1980)


def foto(i, mapa, lado=None):
    f = PBR / i / f"{mapa}.jpg"
    im = Image.open(f).convert("L" if mapa in ("opacidad", "rugosidad") else "RGB")
    if lado:
        im = im.resize((lado, lado * im.height // im.width), Image.LANCZOS)
    return np.array(im).astype(np.float32)


def normal_gl(i, lado=None):
    n = foto(i, "normal", lado)
    n[..., 1] = 255 - n[..., 1]
    return n


def hojas(i, giro, minimo=1500):
    """Cada hoja como (rgba, normal), con el pecíolo abajo y la punta arriba."""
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
        out.append((a, nn))
    assert out, i
    return out


def tono(hoja, color, v=1.0, nervio=.8):
    a, n = hoja
    op = a[..., 3] > 100
    lum = a[..., :3].astype(np.float32) @ np.array((.3, .59, .11), np.float32)
    media = lum[op].mean()
    nuevo = np.array(color, np.float32) * np.clip(1 + (lum / media - 1) * nervio, .45, 1.6)[..., None]
    out = a.copy()
    out[..., :3] = np.clip(nuevo * v, 0, 255)
    return out, n


PALMA = hojas("LeafSet027", 0)          # arce: palmeada, hace de hoja de plátano
ELIPSE = hojas("LeafSet022", 0)         # elíptica: copas recortadas, seto
ANCHA = hojas("LeafSet024", 0)
CORAZON = hojas("LeafSet023", 1)
HIEDRA = hojas("LeafSet029", 1)

VERDE_PLATANO = [(96, 116, 48), (108, 126, 54), (86, 106, 44), (118, 128, 58)]
POLVO = [(122, 128, 76), (132, 134, 84)]
SECA = [(150, 118, 60), (128, 96, 52)]
VERDE_COPA = [(64, 92, 40), (74, 104, 44), (56, 82, 38), (86, 112, 50)]
VERDE_ANCHA = [(72, 98, 42), (84, 108, 48), (62, 88, 40), (98, 112, 54)]
VERDE_SETO = [(58, 86, 40), (70, 98, 44), (50, 76, 36), (90, 114, 52)]
VERDE_HIEDRA = [(48, 76, 36), (60, 90, 40), (42, 66, 34)]
VERDE_CLARO = [(116, 140, 66), (128, 148, 72), (104, 126, 58)]


class Lienzo:
    def __init__(self):
        self.c = Image.new("RGBA", (C, C), (0, 0, 0, 0))
        self.n = Image.new("RGB", (C, C), (128, 128, 255))
        self.d = ImageDraw.Draw(self.c)

    def palo(self, pts, ancho, col=(78, 66, 48)):
        self.d.line(pts, fill=col + (255,), width=max(1, int(ancho)), joint="curve")

    def hoja(self, h, x, y, ang, largo, estrecho=1.0, centrada=False):
        """Pecíolo en (x, y); ang en grados, antihorario desde arriba."""
        a, n = h
        tam = (max(2, int(a.shape[1] * largo / a.shape[0] * estrecho)), max(2, int(largo)))
        ia = Image.fromarray(a).resize(tam, Image.LANCZOS).rotate(ang, Image.BICUBIC, expand=True)
        nn = np.array(Image.fromarray(n).resize(tam, Image.LANCZOS)).astype(np.float32) / 127.5 - 1
        th = math.radians(ang)
        r = nn.copy()
        r[..., 0] = nn[..., 0] * math.cos(th) - nn[..., 1] * math.sin(th)
        r[..., 1] = nn[..., 0] * math.sin(th) + nn[..., 1] * math.cos(th)
        inn = Image.fromarray(((r + 1) * 127.5).clip(0, 255).astype(np.uint8)).rotate(ang, Image.BICUBIC, expand=True, fillcolor=(128, 128, 255))
        d = 0 if centrada else largo / 2
        cx, cy = x - math.sin(th) * d, y - math.cos(th) * d
        px, py = int(cx - ia.width / 2), int(cy - ia.height / 2)
        self.c.alpha_composite(ia, dest=(max(0, px), max(0, py)), source=(max(0, -px), max(0, -py)))
        self.n.paste(inn, (px, py), ia.split()[3])
        self.d = ImageDraw.Draw(self.c)


def ramillo(juego, verdes, largo, n, estrecho=1.0, secas=0.0, polvo=0.0, ramas=5):
    """Ramillo que llena la celda: eje central, ramitas alternas y hojas a lo largo y en las puntas."""
    l = Lienzo()
    ejes = [[(256, 508), (250 + rng.randint(-14, 14), 330), (256 + rng.randint(-30, 30), 120)]]
    l.palo(ejes[0], 7)
    for i in range(ramas):
        f = (i + .5) / ramas
        y = 440 - 300 * f
        lado = 1 if i % 2 else -1
        fin = (256 + lado * rng.uniform(110, 200) * (1 - .35 * f), y - rng.uniform(40, 120))
        eje = [(254, y), ((254 + fin[0]) / 2, (y + fin[1]) / 2 - 10), fin]
        l.palo(eje, 4)
        ejes.append(eje)
    for k in range(n):
        eje = ejes[k % len(ejes)]
        s = rng.random() ** .7
        a, b = (eje[0], eje[1]) if s < .5 else (eje[1], eje[2])
        u = (s % .5) * 2
        x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        x += rng.uniform(-34, 34)
        y += rng.uniform(-34, 34)
        r = rng.random()
        col = rng.choice(SECA) if r < secas else rng.choice(POLVO) if r < secas + polvo else rng.choice(verdes)
        ang = rng.uniform(-180, 180)
        L = largo * rng.uniform(.78, 1.15)
        h = tono(rng.choice(juego), col, .72 + .34 * k / n)          # las de encima, más claras
        # que la hoja no se salga de la celda
        x = min(max(x, L * .62), C - L * .62)
        y = min(max(y, L * .62), C - L * .62)
        l.hoja(h, x, y, ang, L, estrecho, centrada=True)
    return l


def hiedra(n):
    """Paño de hiedra: hojas solapadas que cuelgan, con huecos en el borde."""
    l = Lienzo()
    for k in range(9):
        x = rng.uniform(80, 430)
        l.palo([(256, 505), ((256 + x) / 2 + rng.uniform(-40, 40), 300), (x, rng.uniform(50, 200))], 3, (66, 52, 36))
    for k in range(n):
        while True:
            x, y = rng.uniform(-1, 1), rng.uniform(-1, 1)
            if x * x + y * y <= 1:
                break
        h = tono(rng.choice(HIEDRA), rng.choice(VERDE_HIEDRA), .7 + .45 * k / n)
        l.hoja(h, 256 + x * 214, 256 + y * 214, rng.uniform(120, 240), rng.uniform(52, 76), centrada=True)
    return l


def extender(rgba, pasos=24):
    """Lleva el color de las hojas a lo transparente para que los niveles de mip no saquen halos."""
    a = np.array(rgba)
    op = a[..., 3] > 40
    idx = ndimage.distance_transform_edt(~op, return_distances=False, return_indices=True)
    a[..., :3] = a[idx[0], idx[1], :3]
    return Image.fromarray(a)


def atlas():
    celdas = [
        # 0-3 plátano (la 3 es del joven, más suelto)
        ramillo(PALMA, VERDE_PLATANO, 118, 62, secas=.015, polvo=.08),
        ramillo(PALMA, VERDE_PLATANO, 112, 66, secas=.035, polvo=.14),
        ramillo(PALMA, VERDE_PLATANO, 124, 54, secas=.09, polvo=.2),
        ramillo(PALMA, VERDE_PLATANO, 128, 40, secas=.03, polvo=.1, ramas=4),
        # 4-6 copa redonda recortada (hoja pequeña y densa); 7-9 frondoso de plaza
        ramillo(ELIPSE, VERDE_COPA, 66, 170, ramas=7),
        ramillo(ELIPSE, VERDE_COPA, 62, 185, ramas=7),
        ramillo(ELIPSE, VERDE_COPA, 70, 150, ramas=7),
        ramillo(ANCHA, VERDE_ANCHA, 86, 100, ramas=6),
        ramillo(CORAZON, VERDE_ANCHA, 90, 92, ramas=6),
        ramillo(ANCHA, VERDE_ANCHA, 82, 108, secas=.02, polvo=.08, ramas=6),
        # 10-12 seto
        ramillo(ELIPSE, VERDE_SETO, 50, 290, ramas=9),
        ramillo(ELIPSE, VERDE_SETO, 46, 320, ramas=9),
        ramillo(ELIPSE, VERDE_SETO, 54, 250, polvo=.05, ramas=9),
        # 13-14 hiedra, 15 arbolillo claro
        hiedra(230),
        hiedra(160),
        ramillo(ANCHA, VERDE_CLARO, 74, 100, ramas=5),
    ]
    color = Image.new("RGBA", (4 * C, 4 * C))
    normal = Image.new("RGB", (4 * C, 4 * C), (128, 128, 255))
    for i, l in enumerate(celdas):
        color.paste(extender(l.c), ((i % 4) * C, (i // 4) * C))
        normal.paste(l.n, ((i % 4) * C, (i // 4) * C))
    color.save(TEX / "ramillos.png")
    normal.resize((1024, 1024), Image.LANCZOS).save(TEX / "ramillos_n.png")


def corteza():
    """Cuatro tiras de 256 x 1024 = 0,8 m de contorno x 3,2 m de alto: plátano, parda, rugosa, tutor de madera."""
    color = Image.new("RGB", (1024, 1024))
    normal = Image.new("RGB", (1024, 1024), (128, 128, 255))
    for k, (i, tinte) in enumerate((("bark_platanus", None), ("Bark012", (104, 90, 72)), ("Bark001", (82, 72, 58)), ("Bark007", (134, 110, 82)))):
        c = foto(i, "color", 512)
        n = normal_gl(i, 512)
        c = np.tile(c, (1024 // c.shape[0] + 1, 1, 1))[:1024, :256]
        n = np.tile(n, (1024 // n.shape[0] + 1, 1, 1))[:1024, :256]
        if tinte:
            lum = c @ np.array((.3, .59, .11), np.float32)
            c = np.array(tinte, np.float32) * np.clip(lum / lum.mean(), .35, 1.8)[..., None]
        color.paste(Image.fromarray(c.clip(0, 255).astype(np.uint8)), (k * 256, 0))
        normal.paste(Image.fromarray(n.clip(0, 255).astype(np.uint8)), (k * 256, 0))
    # el plátano es el de corteza a placas claras ya preparado para Central Park (tira 0 de su atlas, normales OpenGL)
    cp = Path("D:/dev/central-park-1981/salida/arboles/tex")
    color.paste(Image.open(cp / "corteza.png").convert("RGB").crop((0, 0, 256, 1024)), (0, 0))
    normal.paste(Image.open(cp / "corteza_n.png").convert("RGB").crop((0, 0, 256, 1024)), (0, 0))
    color.save(TEX / "corteza.png")
    normal.resize((512, 512), Image.LANCZOS).save(TEX / "corteza_n.png")


def fondo():
    """Follaje cerrado y en sombra para el alma de los setos (sin recorte), 1 x 1 m."""
    base = Image.new("RGBA", (512, 512), (24, 34, 18, 255))
    for k in range(1500):
        h = tono(rng.choice(ELIPSE), rng.choice(VERDE_SETO), rng.uniform(.4, .95))
        a = Image.fromarray(h[0])
        L = int(rng.uniform(22, 34))
        a = a.resize((max(2, a.width * L // a.height), L), Image.LANCZOS).rotate(rng.uniform(0, 360), Image.BICUBIC, expand=True)
        x, y = rng.randrange(512), rng.randrange(512)
        for dx in (0, -512):
            for dy in (0, -512):
                px, py = x + dx, y + dy
                if px + a.width > 0 and py + a.height > 0:
                    base.alpha_composite(a, dest=(max(0, px), max(0, py)), source=(max(0, -px), max(0, -py)))
    base.convert("RGB").save(TEX / "fondo.png")


if __name__ == "__main__":
    atlas()
    corteza()
    fondo()
    print("texturas hechas")
