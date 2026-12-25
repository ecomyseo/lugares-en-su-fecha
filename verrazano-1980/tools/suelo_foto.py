"""Texturas fotográficas del suelo a partir de los materiales CC0 de D:/dev/verrazano-1980_dl/pbr -> salida/suelo/tex.

    python tools/suelo_foto.py [nombre ...]

Cada capa sale con su color ajustado al del sitio (albedo medido a ojo en las fotos de 1980 y tablas de materiales), normal OpenGL y
rugosidad. El material M_Suelo del importador mezcla dos capas, grietas, hojas y manchas; aquí no se compone nada.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

PBR = Path("D:/dev/verrazano-1980_dl/pbr")
TEX = Path("D:/dev/verrazano-1980/salida/suelo/tex")
TEX.mkdir(parents=True, exist_ok=True)
N = 2048

# capa: (foto, color medio sRGB buscado, saturación que se conserva, contraste)
CAPAS = {
    "asf_a": ("Asphalt031", (113, 110, 105), 1.0, 0.80),        # firme gastado con el árido a la vista
    "asf_b": ("asphalt_02", (86, 84, 81), 0.7, 0.95),           # firme más oscuro y abierto
    "hor_a": ("asphalt_04", (162, 157, 147), 0.8, 0.75),        # losa de acera fratasada
    "hor_b": ("concrete_layers_02", (139, 133, 122), 0.8, 0.9),  # hormigón manchado
    "ces_a": ("Grass004", (97, 101, 60), 0.72, 0.95),           # césped de finales de octubre
    "ces_b": ("ScatteredLeaves009", (124, 101, 66), 0.85, 0.95),  # césped cubierto de hojas
    "tie_a": ("asphalt_04", (143, 120, 93), 1.0, 0.8),          # tierra apisonada
    "tie_b": ("withered_grass", (138, 121, 92), 0.9, 0.9),      # hierba seca
    "roc_a": ("Rocks011", (128, 123, 113), 0.8, 1.0),           # granito de la escollera
    "roc_b": ("coast_land_rocks_01", (101, 95, 80), 0.55, 1.0),  # roca con tierra y verdín
}


def abrir(ident, mapa, gris=False):
    im = cv2.imread(str(PBR / ident / f"{mapa}.jpg"), cv2.IMREAD_GRAYSCALE if gris else cv2.IMREAD_COLOR)
    if im is None:
        raise SystemExit(f"falta {ident}/{mapa}")
    if im.shape[0] != N or im.shape[1] != N:
        im = cv2.resize(im, (N, N), interpolation=cv2.INTER_AREA)
    return im if gris else im[..., ::-1]


def a_lineal(c):
    c = np.asarray(c, np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def a_srgb(c):
    c = np.clip(c, 0, 1)
    return (np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)


def capa(nombre):
    ident, medio, sat, contraste = CAPAS[nombre]
    x = a_lineal(abrir(ident, "color"))
    y = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    x = y + (x - y) * sat
    # fuera las sombras grandes de la foto: solo queda el grano y las manchas pequeñas
    grande = cv2.GaussianBlur(np.tile(y[..., 0], (1, 1)), (0, 0), N / 14, borderType=cv2.BORDER_WRAP if False else cv2.BORDER_REFLECT)
    x = x / np.maximum((grande / grande.mean())[..., None], 0.2) ** 0.6
    m = x.reshape(-1, 3).mean(0)
    x = np.maximum(m * (np.maximum(x, 1e-5) / m) ** contraste, 0)
    x *= a_lineal(medio) / x.reshape(-1, 3).mean(0)
    cv2.imwrite(str(TEX / f"{nombre}.png"), a_srgb(x)[..., ::-1])
    n = abrir(ident, "normal").copy()
    n[..., 1] = 255 - n[..., 1]                                  # DirectX -> OpenGL
    cv2.imwrite(str(TEX / f"{nombre}_n.png"), n[..., ::-1])
    r = abrir(ident, "rugosidad", gris=True).astype(np.float32) / 255
    r = np.clip(0.86 + (r - r.mean()) * 0.8, 0.45, 1.0)
    cv2.imwrite(str(TEX / f"{nombre}_r.png"), (r * 255).astype(np.uint8))
    return nombre


def ruido(beta, n, semilla):
    """Ruido periódico de espectro 1/f^beta, desviación 1."""
    rng = np.random.default_rng(semilla)
    f = np.hypot(np.fft.fftfreq(n)[None, :], np.fft.fftfreq(n)[:, None])
    f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * f ** -beta).real
    a -= a.mean()
    return (a / a.std()).astype(np.float32)


def red(celdas, semilla, deriva):
    """Distancia en píxeles al borde de unas celdas de Voronoi periódicas con los bordes deformados."""
    rng = np.random.default_rng(semilla)
    g = N / celdas
    jj, ii = np.meshgrid(np.arange(celdas), np.arange(celdas))
    p = np.stack([(ii + rng.uniform(0.05, 0.95, ii.shape)) * g, (jj + rng.uniform(0.05, 0.95, ii.shape)) * g], -1).reshape(-1, 2)
    todos = np.vstack([p + [dy * N, dx * N] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    todos = todos[(todos > -2.5 * g).all(1) & (todos < N + 2.5 * g).all(1)]
    Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
    q = np.stack([Y + ruido(1.7, N, semilla + 1) * deriva, X + ruido(1.7, N, semilla + 2) * deriva], -1).reshape(-1, 2)
    d, i = cKDTree(todos).query(q, 2, workers=4)
    a, b = todos[i[:, 0]], todos[i[:, 1]]
    # distancia exacta a la mediatriz
    m = ((a + b) / 2 - q) * (b - a)
    return (m.sum(1) / np.maximum(np.linalg.norm(b - a, axis=1), 1e-6)).reshape(N, N).astype(np.float32)


def grietas():
    """RGBA lineal para una losa de 12 m: R distancia a la grieta, G remiendos y betún, B ruido medio, A ruido suave."""
    grandes = red(5, 11, 26.0)
    piel = red(60, 21, 5.0)                                      # piel de cocodrilo: celdas de 20 cm
    donde = ruido(1.5, N, 31)
    ancho = 1.0 + np.clip(ruido(1.2, N, 32), -0.7, 2.0) * 0.7
    d1 = grandes / np.maximum(ancho, 0.3) + np.clip(0.2 - donde, 0, 9) * 14
    zona = ruido(2.0, N, 33)
    d2 = piel / 0.8 + np.clip(1.15 - zona, 0, 9) * 30
    d = np.minimum(d1, d2)
    r = np.clip(d / 9.0, 0, 1)
    # juntas selladas con betún: cintas onduladas sobre otra red grande
    cinta = red(3, 41, 34.0)
    betun = np.clip(1 - (cinta - 7 - ruido(1.2, N, 42) * 2.5) / 3.0, 0, 1) * np.clip(ruido(1.6, N, 43) * 3 - 0.6, 0, 1)
    b = np.clip(ruido(1.25, N, 51) * 0.17 + 0.5, 0, 1)
    a = np.clip(ruido(2.1, N, 52) * 0.2 + 0.5, 0, 1)
    out = (np.dstack([r, betun, b, a]) * 255).astype(np.uint8)
    cv2.imwrite(str(TEX / "grietas.png"), out[..., [2, 1, 0, 3]])
    return "grietas"


def hojas():
    """Hojas sueltas: el alfa lleva un número por hoja (0 = nada), para poder repartirlas enteras según la densidad."""
    col, op = abrir("ScatteredLeaves001", "color"), abrir("ScatteredLeaves001", "opacidad", gris=True)
    dentro = op > 127
    etiqueta, n = ndimage.label(ndimage.binary_erosion(dentro, iterations=5))
    # se unen las etiquetas partidas por el borde (la textura se repite)
    for a, b in ((etiqueta[0], etiqueta[-1]), (etiqueta[:, 0], etiqueta[:, -1])):
        for i, j in {(int(i), int(j)) for i, j in zip(a, b) if i and j and i != j}:
            etiqueta[etiqueta == j] = i
    _, (fi, co) = ndimage.distance_transform_edt(etiqueta == 0, return_indices=True)
    llena = etiqueta[fi, co]
    azar = np.random.default_rng(7).uniform(0.16, 1.0, n + 1).astype(np.float32)
    alfa = np.where(dentro, azar[llena], 0)
    # color de la hoja más cercana por debajo de lo transparente: sin halo
    _, (fi, co) = ndimage.distance_transform_edt(~ndimage.binary_erosion(dentro, iterations=2), return_indices=True)
    x = a_lineal(col[fi, co])
    rng = np.random.default_rng(8)
    tono = np.stack([rng.uniform(0.75, 1.25, n + 1), rng.uniform(0.75, 1.15, n + 1), rng.uniform(0.6, 1.0, n + 1)], 1).astype(np.float32)
    x = np.clip(x * tono[llena] * 1.0, 0, 1)
    out = np.dstack([a_srgb(x)[..., ::-1], (alfa * 255).astype(np.uint8)])
    cv2.imwrite(str(TEX / "hojas.png"), out)
    nm = abrir("ScatteredLeaves001", "normal").copy()
    nm[..., 1] = 255 - nm[..., 1]
    nm[~dentro] = (128, 128, 255)
    cv2.imwrite(str(TEX / "hojas_n.png"), nm[..., ::-1])
    return f"hojas ({n} hojas)"


def tapa():
    """Tapa redonda de registro de fundición (dibujo propio con óxido y roce de foto)."""
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    dx, dy = (x - n / 2) / (n / 2), (y - n / 2) / (n / 2)
    rr = np.hypot(dx, dy)
    h = np.zeros((n, n), np.float32)
    h[(rr < 0.97) & (rr > 0.90)] = 1
    dentro = rr < 0.86
    ang = np.arctan2(dy, dx)
    u, v = dx * 11, dy * 11
    taco = (np.abs(u - np.round(u)) < 0.30) & (np.abs(v - np.round(v)) < 0.30) & (rr < 0.60)
    h[taco] = 1
    h[(rr > 0.62) & (rr < 0.655)] = 1
    radios = (np.abs(ang * 12 / np.pi - np.round(ang * 12 / np.pi)) < 0.16) & (rr > 0.68) & (rr < 0.84)
    h[radios] = 0.8
    h = cv2.GaussianBlur(h, (0, 0), 1.3)
    hierro = a_lineal(cv2.resize(abrir("rusty_painted_metal", "color"), (n, n), interpolation=cv2.INTER_AREA))
    lu = hierro @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    grano = (lu / cv2.GaussianBlur(lu, (0, 0), 20))[..., None]
    col = np.array([0.060, 0.050, 0.043], np.float32) * grano
    col = col * (1 - h[..., None] * 0.55) + np.array([0.13, 0.118, 0.108], np.float32) * grano * h[..., None] * 0.55
    fuera = rr > 0.975
    col[fuera] = a_lineal((92, 89, 85))
    cv2.imwrite(str(TEX / "tapa.png"), np.dstack([a_srgb(col)[..., ::-1], np.where(rr < 0.985, 255, 0).astype(np.uint8)]))
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * 0.6, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * 0.6
    v3 = np.dstack([-gx, gy, np.ones_like(h)])
    v3 /= np.linalg.norm(v3, axis=2)[..., None]
    cv2.imwrite(str(TEX / "tapa_n.png"), ((v3 * 0.5 + 0.5) * 255).astype(np.uint8)[..., ::-1])
    return "tapa"


if __name__ == "__main__":
    pedidos = sys.argv[1:] or [*CAPAS, "grietas", "hojas", "tapa"]
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(lambda k: {"grietas": grietas, "hojas": hojas, "tapa": tapa}[k]() if k in ("grietas", "hojas", "tapa") else capa(k),
                        pedidos):
            print(r, flush=True)
