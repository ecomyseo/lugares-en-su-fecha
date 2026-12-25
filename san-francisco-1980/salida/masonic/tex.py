"""Texturas propias de la pieza masonic (mármol en placas, mosaico, vidriera y hiedra). Repetibles: todo con semilla fija."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

DIR = Path(__file__).parent / "tex"


def _lin(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def ruido(n, sigma, sem):
    r = gaussian_filter(np.random.default_rng(sem).standard_normal((n, n)), sigma, mode="wrap")
    return r / (r.std() + 1e-9)


def normal(h, fuerza):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * fuerza
    v = np.stack([-dx, -dy, np.ones_like(h)], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    return ((v * .5 + .5) * 255).astype(np.uint8)


def guarda(nombre, a):
    DIR.mkdir(exist_ok=True)
    t = DIR / (nombre + ".tmp.png")
    Image.fromarray(a).save(t)
    t.replace(DIR / (nombre + ".png"))


def media(a):
    return [round(float(v), 4) for v in _lin(a[..., :3].astype(float) / 255).reshape(-1, 3).mean(0)]


def marmol():
    """Mármol blanco de Vermont en placas de 1,5 x 1,0 m (6 x 6 m por repetición), con veta gris y junta."""
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype(float)
    base = np.full((n, n), 229.0)
    r = np.random.default_rng(5)
    nf, nc = 6, 4
    alto, ancho = n / nf, n / nc
    wx, wy = ruido(n, 18, 1) * 14, ruido(n, 18, 2) * 14
    vetas = np.zeros((n, n))
    for i in range(nf):
        for j in range(nc):
            zona = (y >= round(i * alto)) & (y < round((i + 1) * alto)) & (x >= round(j * ancho)) & (x < round((j + 1) * ancho))
            ang = r.uniform(.2, .75)
            fase = ((x + wx) * np.sin(ang) + (y + wy) * np.cos(ang)) / r.uniform(34, 70) + r.uniform(0, 9)
            v = np.clip(1 - np.abs(np.sin(fase * np.pi)) * 2.6, 0, 1) ** 1.6
            m = np.clip(ruido(n, 30, 10 + i * 7 + j) * .6 + .35, 0, 1)
            vetas[zona] = (v * m)[zona]
            base[zona] += r.uniform(-3, 3)
    base += ruido(n, 40, 3) * 4 + ruido(n, 3, 4) * 3 + ruido(n, .6, 6) * 2 - vetas * 22
    h = ruido(n, 2, 8) * .12
    junta = np.zeros((n, n), bool)
    for i in range(nf):
        k = round(i * alto)
        junta[k:k + 3] = True
    for j in range(nc):
        k = round(j * ancho)
        junta[:, k:k + 3] = True
    base[junta] -= 24
    h[junta] -= 1.1
    base[np.roll(junta, 3, 0) & ~junta] += 8
    a = np.clip(np.stack([base, base + 1, base - 1], -1), 0, 255).astype(np.uint8)
    guarda("marmol", a)
    guarda("marmol_n", normal(gaussian_filter(h, .8, mode="wrap"), .8))
    return media(a)


def mosaico():
    """Teselas de 10 cm (1,6 m por repetición), en gris claro para teñir."""
    n = 512
    r = np.random.default_rng(11)
    a = np.full((n, n), 120.0)
    h = np.zeros((n, n))
    p = n // 16
    for i in range(16):
        for j in range(16):
            v = r.uniform(165, 245)
            a[i * p + 2:(i + 1) * p - 1, j * p + 2:(j + 1) * p - 1] = v
            h[i * p + 2:(i + 1) * p - 1, j * p + 2:(j + 1) * p - 1] = 2 + r.uniform(-.3, .3)
    a += ruido(n, 1, 12) * 7
    c = np.clip(np.repeat(a[..., None], 3, 2), 0, 255).astype(np.uint8)
    guarda("mosaico", c)
    guarda("mosaico_n", normal(gaussian_filter(h, 1, mode="wrap"), .9))
    return media(c)


def vidriera():
    """Endomosaico visto de día desde fuera: vidrio triturado oscuro entre láminas, en paños separados por perfiles.
    El dibujo de 1958 no está en ninguna foto: se deja en manchas de color apagado, sin figuras inventadas."""
    n = 1024
    r = np.random.default_rng(21)
    im = Image.new("RGB", (n, n), (28, 33, 36))
    d = ImageDraw.Draw(im)
    tonos = [(52, 62, 66), (70, 48, 34), (38, 58, 74), (84, 70, 36), (30, 50, 40), (66, 34, 32), (90, 88, 76), (40, 40, 52)]
    grande = ruido(256, 14, 22)
    grande2 = ruido(256, 9, 23)
    for _ in range(26000):
        x, y = r.integers(0, n), r.integers(0, n)
        k = int((grande[y // 4, x // 4] * 1.9 + grande2[y // 4, x // 4] + 40) % len(tonos))
        c = np.array(tonos[k]) * r.uniform(.6, 1.45)
        q = r.uniform(4, 13)
        ang = np.sort(r.uniform(0, 6.283, int(r.integers(3, 6))))
        d.polygon([(x + q * np.cos(t), y + q * np.sin(t)) for t in ang], fill=tuple(int(v) for v in np.clip(c, 0, 255)))
    a = np.asarray(im).copy()
    guarda("vidriera", a)
    return media(a)


def hiedra():
    """Hojas de hiedra superpuestas, repetible cada 1,4 m."""
    n = 512
    r = np.random.default_rng(31)
    im = Image.new("RGB", (n, n), (16, 26, 12))
    alt = Image.new("L", (n, n), 0)
    d, da = ImageDraw.Draw(im), ImageDraw.Draw(alt)
    forma = np.array([(0, -1), (.35, -.45), (.95, -.5), (.6, .1), (.75, .65), (.2, .5), (0, 1), (-.2, .5), (-.75, .65), (-.6, .1), (-.95, -.5), (-.35, -.45)])
    total = 2600
    for i in range(total):
        x, y = r.uniform(0, n), r.uniform(0, n)
        g = r.uniform(10, 21)
        t = r.uniform(-.7, .7) + np.pi
        rot = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        q = forma @ rot.T * g
        k = .45 + .75 * i / total
        col = tuple(int(min(255, v * k * r.uniform(.8, 1.2))) for v in (52, 82, 34))
        for dx in (-n, 0, n):
            for dy in (-n, 0, n):
                p = [(x + dx + a, y + dy + b) for a, b in q]
                d.polygon(p, fill=col, outline=tuple(int(v * .55) for v in col))
                d.line([(x + dx, y + dy), p[6]], fill=tuple(int(min(255, v * 1.35)) for v in col))
                da.polygon(p, fill=int(60 + 190 * i / total))
    a = np.asarray(im).copy()
    guarda("hiedra", a)
    guarda("hiedra_n", normal(gaussian_filter(np.asarray(alt).astype(float) / 40, 1, mode="wrap"), .7))
    return media(a)


def materiales(pz):
    pz.material("masonic_marmol", tipo="opaco", color="tex/marmol.png", normal="tex/marmol_n.png", rugosidad=.38, color_vertice=True, lado_m=6.0, media=marmol())
    pz.material("masonic_mosaico", tipo="opaco", color="tex/mosaico.png", normal="tex/mosaico_n.png", rugosidad=.45, color_vertice=True, lado_m=1.6, media=mosaico())
    pz.material("masonic_vidriera", tipo="opaco", color="tex/vidriera.png", rugosidad=.08, color_vertice=True, lado_m=1.0, media=vidriera())
    pz.material("masonic_hiedra", tipo="opaco", color="tex/hiedra.png", normal="tex/hiedra_n.png", rugosidad=.7, color_vertice=True, lado_m=1.4, media=hiedra())
