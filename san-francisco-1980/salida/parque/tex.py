"""Texturas propias del parque: losetas de colores de 1974 (diapositiva sfm005-01290, solo mirada) y césped. Generadas."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

TEX = Path(__file__).parent / "tex"


def lineal(c):
    c = c / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def ruido(n, sigma, r):
    x = gaussian_filter(r.standard_normal((n, n)), sigma, mode="wrap")
    return x / x.std()


def normal(h, fuerza):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8))


def losetas():
    r = np.random.default_rng(1974)
    n, k = 1024, 12
    paso = n / k
    colores = np.array([(0xa8, 0x74, 0x6a), (0x8a, 0x8e, 0x96), (0xb5, 0xa0, 0x83), (0x87, 0x8c, 0x7a), (0xbd, 0xaa, 0x8e), (0x9c, 0x66, 0x5c)], float)
    im = np.zeros((n, n, 3))
    h = np.zeros((n, n))
    y, x = np.mgrid[0:n, 0:n]
    ix, iy = (x / paso).astype(int), (y / paso).astype(int)
    elige = r.choice(6, (k, k), p=[.24, .20, .26, .15, .08, .07])
    brillo = 1 + r.normal(0, .06, (k, k))
    colores = colores * .72 + colores.mean(1, keepdims=True) * .28      # apagadas, como en la diapositiva
    im[:] = colores[elige[iy, ix]] * brillo[iy, ix][..., None]
    dx, dy = np.minimum(x % paso, paso - x % paso), np.minimum(y % paso, paso - y % paso)
    d = np.minimum(dx, dy)
    borde = np.clip((d - 1.2) / 2.0, 0, 1)
    h = borde + ruido(n, .8, r) * .06 + ruido(n, 14, r) * .15
    im *= (1 + ruido(n, .6, r) * .055 + ruido(n, 9, r) * .035 + ruido(n, 45, r) * .05)[..., None]
    junta = np.array((0x6c, 0x66, 0x5c), float) * (1 + ruido(n, 1, r)[..., None] * .08)
    im = im * borde[..., None] + junta * (1 - borde[..., None])
    for _ in range(260):                                             # chicles y motas
        cx, cy, rr = r.integers(0, n), r.integers(0, n), r.uniform(1, 4.5)
        m = (x - cx) ** 2 + (y - cy) ** 2 < rr * rr
        im[m] *= r.uniform(.45, .8)
    im = np.clip(im, 0, 255)
    Image.fromarray(im.astype(np.uint8)).save(TEX / "parque_losetas.png")
    normal(gaussian_filter(h, 1, mode="wrap"), 1.6).save(TEX / "parque_losetas_n.png")
    return lineal(im).reshape(-1, 3).mean(0).tolist()


def cesped():
    r = np.random.default_rng(80)
    n = 1024                                                         # 1,6 m
    base = Image.new("RGB", (n, n), (56, 74, 34))
    alto = Image.new("L", (n, n), 40)
    d, dh = ImageDraw.Draw(base), ImageDraw.Draw(alto)
    tonos = [(95, 127, 58), (112, 143, 62), (78, 108, 46), (126, 150, 72), (148, 146, 88), (88, 120, 52), (70, 98, 40)]
    for i in range(26000):
        x, y = r.uniform(0, n), r.uniform(0, n)
        a, lg = r.uniform(0, 6.283), r.uniform(9, 30)
        c = tonos[r.integers(len(tonos))]
        niv = int(60 + 195 * i / 26000)
        ex, ey = x + np.cos(a) * lg, y + np.sin(a) * lg
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                if ox and not (min(x, ex) + ox < n and max(x, ex) + ox > 0):
                    continue
                if oy and not (min(y, ey) + oy < n and max(y, ey) + oy > 0):
                    continue
                d.line([(x + ox, y + oy), (ex + ox, ey + oy)], fill=c, width=3)
                dh.line([(x + ox, y + oy), (ex + ox, ey + oy)], fill=niv, width=3)
    im = np.asarray(base, float)
    im *= (1 + ruido(n, 40, r) * .07 + ruido(n, 6, r) * .05)[..., None]
    im = np.clip(im, 0, 255)
    Image.fromarray(im.astype(np.uint8)).save(TEX / "parque_cesped.png")
    normal(np.asarray(alto.filter(ImageFilter.GaussianBlur(1)), float) / 255, 2.2).save(TEX / "parque_cesped_n.png")
    return lineal(im).reshape(-1, 3).mean(0).tolist()


def firme():
    """Grano de pavimento viejo sin color: el pardo de la explanada y el claro del paseo van por vértice."""
    r = np.random.default_rng(1981)
    n = 1024                                                         # 2 m
    y, x = np.mgrid[0:n, 0:n]
    g = 205 * (1 + ruido(n, .7, r) * .075 + ruido(n, 3, r) * .03 + ruido(n, 22, r) * .035 + ruido(n, 90, r) * .03)
    h = ruido(n, 1.2, r) * .12 + ruido(n, 20, r) * .1
    im = np.repeat(g[..., None], 3, 2)
    for _ in range(5200):                                            # gravilla suelta y árido visto
        cx, cy, rr = r.integers(6, n - 6), r.integers(6, n - 6), r.uniform(1.2, 4.2)
        yy, xx = slice(cy - 5, cy + 6), slice(cx - 5, cx + 6)
        m = (x[yy, xx] - cx) ** 2 + (y[yy, xx] - cy) ** 2 < rr * rr
        im[yy, xx][m] *= r.uniform(.68, 1.22) * np.array((1, r.uniform(.96, 1.02), r.uniform(.92, 1.03)))
        h[yy, xx][m] += .25
    im = np.clip(im, 0, 255)
    Image.fromarray(im.astype(np.uint8)).save(TEX / "parque_firme.png")
    normal(gaussian_filter(h, .8, mode="wrap"), 1.4).save(TEX / "parque_firme_n.png")
    return lineal(im).reshape(-1, 3).mean(0).tolist()


def hacer():
    TEX.mkdir(exist_ok=True)
    return losetas(), cesped(), firme()


if __name__ == "__main__":
    print(hacer())
