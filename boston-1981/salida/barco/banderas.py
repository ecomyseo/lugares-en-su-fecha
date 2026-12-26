"""Atlas de banderas: Código Internacional de Señales (26 letras, 10 gallardetes numerales, 3 repetidores y el de inteligencia), la enseña de 50 estrellas y la roda (jack).

Cada casilla mide 128 x 128; la bandera la llena entera (el paño se recorta a triángulo o cola de golondrina en la geometría, no en la imagen).
"""
from pathlib import Path

from PIL import Image, ImageDraw

R, B, Y, W, K = "#c8102e", "#0a3a8c", "#ffd100", "#f4f2ea", "#141414"
N = 128
COLS = 8


def franjas(d, cols, vertical=False):
    p = N / len(cols)
    for i, c in enumerate(cols):
        d.rectangle([i * p, 0, (i + 1) * p, N] if vertical else [0, i * p, N, (i + 1) * p], fill=c)


def cruz(d, fondo, c, g=26):
    d.rectangle([0, 0, N, N], fill=fondo)
    d.rectangle([N / 2 - g / 2, 0, N / 2 + g / 2, N], fill=c)
    d.rectangle([0, N / 2 - g / 2, N, N / 2 + g / 2], fill=c)


def aspa(d, fondo, c, g=22):
    d.rectangle([0, 0, N, N], fill=fondo)
    d.line([0, 0, N, N], fill=c, width=g)
    d.line([0, N, N, 0], fill=c, width=g)


def cuarteles(d, a, b, c, e):
    h = N / 2
    d.rectangle([0, 0, h, h], fill=a)
    d.rectangle([h, 0, N, h], fill=b)
    d.rectangle([0, h, h, N], fill=c)
    d.rectangle([h, h, N, N], fill=e)


def marcos(d, *cols):
    p = N / (2 * len(cols) - 1) if len(cols) > 1 else 0
    for i, c in enumerate(cols):
        d.rectangle([i * p, i * p, N - i * p, N - i * p], fill=c)


def disco(d, fondo, c, r=30):
    d.rectangle([0, 0, N, N], fill=fondo)
    d.ellipse([N / 2 - r, N / 2 - r, N / 2 + r, N / 2 + r], fill=c)


def rombo(d, fondo, c):
    d.rectangle([0, 0, N, N], fill=fondo)
    d.polygon([(N / 2, 6), (N - 6, N / 2), (N / 2, N - 6), (6, N / 2)], fill=c)


def _o(d):
    d.rectangle([0, 0, N, N], fill=R)
    d.polygon([(0, 0), (0, N), (N, N)], fill=Y)


def _t(d):
    franjas(d, [R, W, B], True)


def _y(d):
    d.rectangle([0, 0, N, N], fill=Y)
    for i in range(-4, 5, 2):
        o = i * N / 5
        d.line([o, N, o + N, 0], fill=R, width=22)


def _z(d):
    d.polygon([(0, 0), (N, 0), (N / 2, N / 2)], fill=Y)
    d.polygon([(N, 0), (N, N), (N / 2, N / 2)], fill=B)
    d.polygon([(N, N), (0, N), (N / 2, N / 2)], fill=R)
    d.polygon([(0, N), (0, 0), (N / 2, N / 2)], fill=K)


def _n(d):
    for i in range(4):
        for j in range(4):
            d.rectangle([i * 32, j * 32, i * 32 + 31, j * 32 + 31], fill=B if (i + j) % 2 == 0 else W)


def _w(d):
    marcos(d, B, W, R)


LETRAS = dict(
    A=lambda d: franjas(d, [W, B], True), B=lambda d: d.rectangle([0, 0, N, N], fill=R), C=lambda d: franjas(d, [B, W, R, W, B]),
    D=lambda d: franjas(d, [Y, B, B, B, Y]), E=lambda d: franjas(d, [B, R]), F=lambda d: rombo(d, W, R), G=lambda d: franjas(d, [Y, B, Y, B, Y, B], True),
    H=lambda d: franjas(d, [W, R], True), I=lambda d: disco(d, Y, K), J=lambda d: franjas(d, [B, W, B]), K=lambda d: franjas(d, [Y, B], True),
    L=lambda d: cuarteles(d, Y, K, K, Y), M=lambda d: aspa(d, B, W), N=_n, O=_o, P=lambda d: marcos(d, B, W) if False else (d.rectangle([0, 0, N, N], fill=B), d.rectangle([42, 42, 86, 86], fill=W)),
    Q=lambda d: d.rectangle([0, 0, N, N], fill=Y), R=lambda d: cruz(d, R, Y), S=lambda d: (d.rectangle([0, 0, N, N], fill=W), d.rectangle([42, 42, 86, 86], fill=B)),
    T=_t, U=lambda d: cuarteles(d, R, W, W, R), V=lambda d: aspa(d, W, R), W=_w, X=lambda d: cruz(d, W, B), Y=_y, Z=_z)

# gallardetes numerales (se recortan a gallardete en la malla)
NUMS = {
    "1": lambda d: (d.rectangle([0, 0, N, N], fill=W), d.ellipse([20, 40, 68, 88], fill=R)),
    "2": lambda d: (d.rectangle([0, 0, N, N], fill=B), d.ellipse([20, 40, 68, 88], fill=W)),
    "3": lambda d: franjas(d, [R, W, B], True),
    "4": lambda d: cruz(d, R, W, 22),
    "5": lambda d: franjas(d, [Y, B], True),
    "6": lambda d: franjas(d, [K, W]),
    "7": lambda d: franjas(d, [Y, R]),
    "8": lambda d: cruz(d, W, R, 22),
    "9": lambda d: cuarteles(d, W, K, R, Y),
    "0": lambda d: franjas(d, [Y, R, Y], True),
}

ESPECIALES = {
    "rep1": lambda d: (d.rectangle([0, 0, N, N], fill=B), d.polygon([(0, 24), (90, 64), (0, 104)], fill=Y)),
    "rep2": lambda d: franjas(d, [B, W, B, W], True),
    "rep3": lambda d: (d.rectangle([0, 0, N, N], fill=W), d.rectangle([0, 48, N, 80], fill=K)),
    "resp": lambda d: franjas(d, [R, W, R, W, R], True),
}


def ensena(d):
    franjas(d, [R, W] * 6 + [R])
    d.rectangle([0, 0, N * .4, N * 7 / 13], fill=B)
    for f in range(9):
        n = 6 if f % 2 == 0 else 5
        for i in range(n):
            x, y = 4 + i * 8.4 + (4.2 if n == 5 else 0), 4 + f * 7.4
            d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=W)


def jack(d):
    d.rectangle([0, 0, N, N], fill=B)
    for f in range(9):
        n = 6 if f % 2 == 0 else 5
        for i in range(n):
            x, y = 12 + i * 21 + (10.5 if n == 5 else 0), 10 + f * 13.5
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=W)


CASILLAS = {**LETRAS, **NUMS, **ESPECIALES, "ensena": ensena, "jack": jack}
ORDEN = list(CASILLAS)
FILAS = (len(ORDEN) + COLS - 1) // COLS


def uv(clave):
    """(u0, v0, u1, v1) de la casilla, con v = 0 arriba."""
    i = ORDEN.index(clave)
    c, f = i % COLS, i // COLS
    m = 1.5
    return (c * N + m) / (COLS * N), (f * N + m) / (FILAS * N), ((c + 1) * N - m) / (COLS * N), ((f + 1) * N - m) / (FILAS * N)


def pintar(destino):
    a = Image.new("RGB", (COLS * N, FILAS * N), W)
    for i, k in enumerate(ORDEN):
        t = Image.new("RGB", (N, N), W)
        CASILLAS[k](ImageDraw.Draw(t))
        a.paste(t, (i % COLS * N, i // COLS * N))
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    a.save(destino)
    lineal = lambda v: (v / 255 / 12.92) if v <= 10 else ((v / 255 + .055) / 1.055) ** 2.4
    px = list(a.getdata())
    return [round(sum(lineal(p[j]) for p in px) / len(px), 4) for j in range(3)]


# Orden del empavesado, de proa a popa (secuencia tradicional de la Royal Navy y del New York Yacht Club; la que usó el Constitution en 1981 no se ha encontrado: supuesto).
EMPAVESADO = ["E", "Q", "3", "G", "8", "Z", "4", "W", "6", "P", "1", "I", "resp", "T", "Y", "B", "X", "rep1", "H", "rep3", "D", "F", "rep2", "U", "A", "O", "M", "R", "2", "J", "0", "N", "9", "K",
              "7", "V", "5", "L", "C", "S"]
