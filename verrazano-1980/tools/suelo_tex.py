"""Texturas propias del suelo (ruido y dibujo por código), sin fuentes externas -> salida/suelo/tex."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

TEX = "D:/dev/verrazano-1980/salida/suelo/tex"
import os
os.makedirs(TEX, exist_ok=True)
rng = np.random.default_rng(27101980)
N = 1024


def ruido(beta, n=N):
    """Ruido periódico (repetible) con espectro 1/f^beta, normalizado a desviación 1."""
    fx = np.fft.fftfreq(n)[None, :]
    fy = np.fft.fftfreq(n)[:, None]
    f = np.hypot(fx, fy)
    f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * f ** -beta).real
    return ((a - a.mean()) / a.std()).astype(np.float32)


def voronoi(celdas, n=N):
    """Celdas periódicas: (distancia al borde en píxeles, identificador)."""
    g = n // celdas
    jj, ii = np.meshgrid(np.arange(celdas), np.arange(celdas))
    p = np.stack([(ii + rng.uniform(0.1, 0.9, ii.shape)) * g, (jj + rng.uniform(0.1, 0.9, ii.shape)) * g], -1).reshape(-1, 2)
    ids = np.arange(len(p))
    todos = np.vstack([p + [dy * n, dx * n] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    from scipy.spatial import cKDTree
    Y, X = np.mgrid[0:n, 0:n]
    q = np.stack([Y + ruido(2.0, n) * 5, X + ruido(2.0, n) * 5], -1).reshape(-1, 2)
    d, i = cKDTree(todos).query(q, 2)
    return (d[:, 1] - d[:, 0]).reshape(n, n), np.tile(ids, 9)[i[:, 0]].reshape(n, n)


def guardar(nombre, rgb, alfa=None):
    a = np.clip(rgb, 0, 255).astype(np.uint8)
    if alfa is not None:
        a = np.dstack([a, np.clip(alfa, 0, 255).astype(np.uint8)])
    Image.fromarray(a).save(f"{TEX}/{nombre}.png")


def normal(nombre, h, fuerza):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    v = np.dstack([-dx, dy, np.ones_like(h)])
    v /= np.linalg.norm(v, axis=2)[..., None]
    guardar(nombre + "_n", (v * 0.5 + 0.5) * 255)


def color(base, *capas):
    out = np.ones((N, N, 3), np.float32) * np.array(base, np.float32)
    for c in capas:
        out += c[..., None] if c.ndim == 2 else c
    return out


def manchas(img, mascara, col, alfa=1.0):
    m = mascara[..., None] * alfa
    return img * (1 - m) + np.array(col, np.float32) * m


def grietas(celdas, ancho):
    d, _ = voronoi(celdas)
    return np.clip(1 - d / ancho, 0, 1) * np.clip(ruido(1.6) - 0.1, 0, 1)


# asfalto gastado (4 m): árido, desgaste, grietas selladas y manchas de aceite
g1, g2, g3 = ruido(0.3), ruido(1.0), ruido(1.9)
img = color((99, 96, 93), g1 * 9, g2 * 5, g3 * 4)
img = manchas(img, np.clip(ruido(0.0) - 1.9, 0, 1), (170, 165, 155), 0.8)
img = manchas(img, np.clip(ruido(0.0) - 1.7, 0, 1), (45, 44, 44), 0.8)
gr = grietas(5, 3.5)
img = manchas(img, gr, (38, 37, 37), 0.9)
img = manchas(img, np.clip((ruido(2.3) - 1.4) * 0.8, 0, 1), (55, 52, 50), 0.55)
guardar("asfalto", img)
normal("asfalto", g1 * 0.6 + g2 * 0.25 - gr * 2.5, 0.35)

# losas de hormigón de 1,5 m con juntas (6 m = 4 losas)
Y, X = np.mgrid[0:N, 0:N]
losa = (X * 4 // N) + 4 * (Y * 4 // N)
tono = rng.normal(0, 6, 16)[losa]
junta = ((X % 256) < 3) | ((Y % 256) < 3)
g1, g2, g3 = ruido(0.2), ruido(1.3), ruido(2.1)
img = color((172, 167, 156), tono, g1 * 7, g2 * 5, g3 * 5)
img = manchas(img, np.clip(ruido(0.1) - 1.8, 0, 1), (110, 105, 96), 0.7)
chicle = np.zeros((N, N), np.float32)
for _ in range(90):
    x, y = rng.integers(8, N - 8, 2)
    rr = rng.integers(2, 6)
    chicle[y - rr:y + rr, x - rr:x + rr] = np.maximum(chicle[y - rr:y + rr, x - rr:x + rr],
                                                      (np.hypot(*np.mgrid[-rr:rr, -rr:rr]) < rr).astype(np.float32))
img = manchas(img, chicle, (78, 74, 70), 0.6)
gr = grietas(3, 2.0)
img = manchas(img, gr, (90, 85, 78), 0.8)
bj = ndimage.uniform_filter(junta.astype(np.float32), 7, mode="wrap")
img = img * (1 - bj[..., None] * 0.18)
img = manchas(img, junta.astype(np.float32), (88, 82, 72), 0.9)
guardar("hormigon", img)
normal("hormigon", g1 * 0.3 + g2 * 0.2 - ndimage.gaussian_filter(junta.astype(np.float32), 1.2, mode="wrap") * 5 - gr, 0.4)


# césped de otoño (4 m): briznas, calvas y hojas caídas
def trazos(img, h, n, largo, ancho, cols, alt):
    lienzo = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(lienzo)
    hl = Image.fromarray(np.zeros((N, N), np.uint8))
    dh = ImageDraw.Draw(hl)
    for _ in range(n):
        x, y = rng.uniform(0, N, 2)
        a = rng.uniform(0, 6.283)
        ln = rng.uniform(*largo)
        c = np.array(cols[rng.integers(len(cols))]) * rng.uniform(0.8, 1.2)
        c = tuple(int(v) for v in np.clip(c, 0, 255))
        dx, dy = np.cos(a) * ln, np.sin(a) * ln
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -20 < x + ox < N + 20 and -20 < y + oy < N + 20:
                    d.line([x + ox, y + oy, x + ox + dx, y + oy + dy], fill=c, width=ancho)
                    dh.line([x + ox, y + oy, x + ox + dx, y + oy + dy], fill=int(rng.integers(120, 255)), width=ancho)
    return np.array(lienzo, np.float32), np.maximum(h, np.array(hl, np.float32) / 255 * alt)


def hojas(img, h, n, tam, cols):
    lienzo = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(lienzo)
    hl = Image.new("L", (N, N))
    dh = ImageDraw.Draw(hl)
    densidad = np.clip(ruido(1.6) * 0.6 + 0.9, 0.2, 2.5)
    puestas = 0
    while puestas < n:
        x, y = rng.uniform(0, N, 2)
        if rng.uniform(0, 2.5) > densidad[int(y), int(x)]:
            continue
        puestas += 1
        r = rng.uniform(*tam)
        a = rng.uniform(0, 6.283)
        ang = a + np.linspace(0, 6.283, 9)[:-1]
        rad = r * np.array([1.25, 0.6, 0.95, 0.55, 0.8, 0.55, 0.95, 0.6])
        c = np.array(cols[rng.integers(len(cols))]) * rng.uniform(0.75, 1.15)
        c = tuple(int(v) for v in np.clip(c, 0, 255))
        nervio = tuple(int(v * 0.65) for v in c)
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -30 < x + ox < N + 30 and -30 < y + oy < N + 30:
                    pts = [(x + ox + np.cos(t) * q, y + oy + np.sin(t) * q) for t, q in zip(ang, rad)]
                    d.polygon([(p[0] + 3, p[1] + 3) for p in pts], fill=(48, 46, 25))
                    d.polygon(pts, fill=c)
                    d.line([(x + ox - np.cos(a) * r, y + oy - np.sin(a) * r), pts[0]], fill=nervio, width=1)
                    dh.polygon(pts, fill=255)
    return np.array(lienzo, np.float32), h + np.array(hl, np.float32) / 255 * 1.5


HOJA = [(168, 112, 36), (186, 140, 44), (140, 78, 32), (122, 90, 46), (158, 68, 28), (176, 154, 70)]
g3 = ruido(2.0)
img = color((86, 92, 48), g3 * 2.5, ruido(1.0) * 8)
img = manchas(img, np.clip(ruido(1.2) - 0.7, 0, 1), (122, 110, 64), 0.6)
h = np.zeros((N, N), np.float32)
img, h = trazos(img, h, 26000, (6, 16), 2, [(96, 108, 48), (112, 118, 56), (78, 90, 40), (140, 128, 70), (70, 80, 36)], 1.2)
img, h = hojas(img, h, 1100, (7, 13), HOJA)
guardar("cesped", img)
normal("cesped", ndimage.gaussian_filter(h, 0.8, mode="wrap"), 1.2)

# tierra con guijarros y alguna hoja (4 m)
g1, g2, g3 = ruido(0.4), ruido(1.2), ruido(1.6)
img = color((136, 113, 87), g1 * 9, g2 * 6, g3 * 2)
h = g2 * 0.5
img, h = trazos(img, h, 2600, (1, 4), 4, [(170, 150, 122), (108, 90, 70), (190, 172, 140), (90, 78, 62)], 2.0)
img, h = hojas(img, h, 160, (6, 11), HOJA)
guardar("tierra", img)
normal("tierra", ndimage.gaussian_filter(h, 1.0, mode="wrap"), 0.9)

# piedra de escollera (4 m): bloques angulosos, juntas hondas, verdín
d, ids = voronoi(5)
tono = rng.normal(0, 13, ids.max() + 1)[ids]
calido = rng.normal(0, 4, ids.max() + 1)[ids]
g1, g2 = ruido(0.6), ruido(1.7)
img = color((128, 121, 110), tono, g1 * 9, g2 * 11)
img[..., 0] += calido
img[..., 2] -= calido
j = np.clip(1 - d / 14, 0, 1)
img = manchas(img, j, (48, 44, 38), 0.95)
img = manchas(img, np.clip(ruido(1.9) - 1.0, 0, 1), (96, 100, 62), 0.45)
img = manchas(img, np.clip(ruido(0.0) - 1.9, 0, 1), (200, 196, 184), 0.6)
guardar("roca", img)
normal("roca", np.sqrt(np.clip(d / 45, 0, 1)) * 7 + g2 * 1.5 + g1 * 0.4, 0.9)

# atlas 4x4 de detalles (256 px por casilla)
atlas = np.zeros((N, N, 3), np.float32)
g1, g2 = ruido(0.3, 256), ruido(1.6, 256)


def casilla(k, a):
    atlas[(k // 4) * 256:(k // 4 + 1) * 256, (k % 4) * 256:(k % 4 + 1) * 256] = a


def plano(c, a=6, b=8):
    return np.array(c, np.float32) + (g1 * a + g2 * b)[..., None]


def gastada(c):
    a = plano(c, 7, 9)
    m = np.clip(ruido(1.1, 256) * 0.9 - 0.7, 0, 1)[..., None]
    return a * (1 - m * 0.8) + plano((100, 97, 93)) * m * 0.8


casilla(0, gastada((222, 219, 205)))                   # pintura blanca
casilla(1, gastada((214, 163, 44)))                    # pintura amarilla
casilla(2, plano((68, 66, 66), 9, 5))                  # parche de asfalto nuevo
im = Image.fromarray(np.clip(plano((92, 90, 87), 8, 6), 0, 255).astype(np.uint8))
dr = ImageDraw.Draw(im)
dr.ellipse([8, 8, 248, 248], fill=(62, 56, 52), outline=(28, 26, 25), width=7)
dr.ellipse([30, 30, 226, 226], outline=(105, 92, 80), width=6)
for x in range(46, 214, 24):
    for y in range(46, 214, 24):
        if (x - 128) ** 2 + (y - 128) ** 2 < 82 ** 2:
            dr.rectangle([x, y, x + 13, y + 13], fill=(112, 98, 84))
casilla(3, np.array(im, np.float32))                   # tapa de alcantarilla
casilla(4, plano((182, 177, 166), 8, 10))              # bordillo
casilla(5, plano((112, 116, 112), 6, 12))              # metal pintado
a = plano((110, 104, 94), 9, 10)
a[::64] *= 0.6
casilla(6, a)                                          # hormigón de muro y tablero
casilla(7, plano((60, 62, 60), 5, 8))                  # metal oscuro
guardar("detalle", atlas)

# tela metálica (1 m de lado): recortada
im = Image.new("L", (512, 512), 0)
dr = ImageDraw.Draw(im)
paso = 64
for k in range(-512, 1024, paso):
    dr.line([k, 0, k + 512, 512], fill=255, width=5)
    dr.line([k, 512, k + 512, 0], fill=255, width=5)
guardar("valla", np.ones((512, 512, 3)) * np.array([128, 132, 130]) + ruido(0.8, 512)[..., None] * 14, np.array(im))

# agua: ondas periódicas
h = ruido(1.7) * 3 + ruido(1.1)
normal("agua", h, 0.35)
print("texturas listas")
