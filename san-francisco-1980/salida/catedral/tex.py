"""Texturas propias de la catedral: atlas de las Puertas del Paraíso (de la foto CC BY-SA 3.0 de sailko, sin la verja de delante) y la vidriera emplomada."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
TEX = AQUI / "tex"

# recorte de la foto y, dentro de él (760 x 1260), la puerta y los diez paneles
RECORTE, TAM = (620, 1030, 1380, 2290), (760, 1260)
PUERTA = (22, 18, 742, 1250)
PANELES = [(x0, y0, x1, y1) for x0, x1, filas in ((122, 312, ((92, 265), (297, 482), (510, 705), (730, 935), (965, 1180))), (452, 658, ((100, 274), (306, 490), (520, 715), (742, 945), (975, 1180))))
           for y0, y1 in filas]


def _srgb_lin(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def puertas():
    im = Image.open(RAIZ / "referencia" / "iglesias" / "Grace_Cathedral_doors_03.JPG").crop(RECORTE).resize(TAM, Image.LANCZOS)
    a = np.array(im.convert("RGB"))
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    m = np.zeros(g.shape, np.uint8)
    v = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (13, 1)))
    v = cv2.morphologyEx((v > 28).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 21)))
    m[780:] = v[780:]
    for y0, y1 in ((812, 858), (1010, 1052), (1168, 1205)):
        h = cv2.morphologyEx(g[y0 - 10:y1 + 10], cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 17)))
        h = cv2.morphologyEx((h > 25).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1)))
        m[y0:y1] |= h[10:-10]
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    a = cv2.inpaint(a, m, 4, cv2.INPAINT_TELEA)
    Image.fromarray(a).resize((1024, 2048), Image.LANCZOS).save(TEX / "puertas.png")
    lin = _srgb_lin(a[PUERTA[1]:PUERTA[3], PUERTA[0]:PUERTA[2]] / 255.0).reshape(-1, 3).mean(0)
    return a, [round(float(x), 4) for x in lin]


def vidriera(n=512):
    """Vidrio emplomado visto de día desde fuera: muy oscuro, con rombos de plomo y algún color apagado."""
    r = np.random.default_rng(1964)
    yy, xx = np.mgrid[0:n, 0:n].astype(float) / n
    pts = (np.stack(np.meshgrid(np.arange(9), np.arange(9)), -1).reshape(-1, 2) + r.uniform(.1, .9, (81, 2))) / 9
    d = np.full((n, n), 9.0)
    d2 = np.full((n, n), 9.0)
    cel = np.zeros((n, n), int)
    for k, (px, py) in enumerate(pts):
        e = np.hypot((xx - px + .5) % 1 - .5, (yy - py + .5) % 1 - .5)
        cerca = e < d
        d2 = np.where(cerca, d, np.minimum(d2, e))
        cel[cerca] = k
        d = np.where(cerca, e, d)
    pal = np.array([(34, 56, 112), (88, 32, 34), (30, 84, 92), (110, 84, 32), (40, 44, 52), (28, 40, 80), (34, 56, 112)], float)
    col = pal[r.integers(0, len(pal), 81)] * r.uniform(.75, 1.3, (81, 1))
    img = col[cel]
    ondas = cv2.resize(r.random((32, 32)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)
    img *= (1.15 + .5 * ondas)[..., None]
    plomo = (d2 - d < .009) | (np.abs(yy * 3 - np.round(yy * 3)) < .01)
    img[plomo] = (22, 23, 24)
    img = np.clip(img, 0, 255).astype(np.uint8)
    Image.fromarray(img).save(TEX / "vidriera.png")
    return [round(float(x), 4) for x in _srgb_lin(img / 255.0).reshape(-1, 3).mean(0)]


def dalle(n=256):
    """Vidrio facetado: gris claro moteado y con vetas; el color lo pone cada pieza."""
    r = np.random.default_rng(1964)
    v = np.zeros((n, n))
    for k, peso in ((8, .5), (32, .3), (128, .2)):
        v += peso * cv2.resize(r.random((k, k)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)
    v = np.clip(.78 + (v - .5) * .7, 0, 1)
    Image.fromarray((np.stack([v] * 3, -1) * 255).astype(np.uint8)).save(TEX / "dalle.png")


def hacer():
    dalle()
    TEX.mkdir(exist_ok=True)
    foto, media_p = puertas()
    return foto, media_p, vidriera()
