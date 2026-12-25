"""Cielo de la zona: dispersión física (Rayleigh, aerosoles y ozono) con calima baja y nubes ligeras, sin disco solar.

    python cielo.py [zona.json]      -> web/datos/luz/cielo.hdr, _trabajo/<zona>/cielo.json, cielo.jpg y luz.json
    python cielo.py --provisional    -> además, sondas calculadas a mano hasta que exista el horneado
"""
import json
import math
import sys

import cv2
import numpy as np

from comun import escribir_luz, guardar_rejilla, hacia_sol, zona

RT, RA = 6360e3, 6460e3
BR = np.array([5.8e-6, 13.5e-6, 33.1e-6])          # Rayleigh a 680, 550 y 440 nm
BM = np.array([7.5e-6, 8.8e-6, 10.5e-6])          # aerosoles: tarde clara con algo de calima
BO = np.array([0.65e-6, 1.88e-6, 0.085e-6])        # ozono
HR, HM, G = 8000.0, 1200.0, 0.76
BLANCOS = np.array([0.93, 1.0, 1.09])              # balance de blancos de la cámara
SOL_LUM = 6.0                                      # luminancia de sol.color: fija la escala de toda la luz
LUM = np.array([0.2126, 0.7152, 0.0722])


def densidades(h):
    return np.exp(-h / HR), np.exp(-h / HM), np.clip(1 - np.abs(h - 25e3) / 15e3, 0, None)


def salida_atm(r, mu, radio):
    """Distancia desde un punto a altura r, con coseno cenital mu, hasta la esfera de radio dado."""
    return -r * mu + np.sqrt(np.maximum(r * r * (mu * mu - 1) + radio * radio, 0))


def tabla_sol():
    """Transmitancia hacia el sol según altura y coseno cenital."""
    h = np.linspace(0, 100e3, 256)[:, None]
    mu = np.linspace(-0.2, 1, 256)[None, :]
    r = RT + h
    largo = salida_atm(r, mu, RA)
    n = 64
    t = ((np.arange(n) + 0.5) / n) ** 2                     # más pasos cerca, donde el aire es denso
    dt = np.diff((np.arange(n + 1) / n) ** 2)
    od = np.zeros((256, 256, 3))
    for ti, di in zip(t, dt):
        s = largo * ti
        h2 = np.sqrt(r * r + s * s + 2 * r * s * mu) - RT
        a, b, c = densidades(h2)
        od += (a[..., None] * BR + b[..., None] * BM * 1.11 + c[..., None] * BO) * (largo * di)[..., None]
    T = np.exp(-od)
    T[(mu < 0) & (r * r * (mu * mu - 1) + RT * RT > 0)] = 0
    return T


def atmosfera(dirs, sol, T):
    """Radiancia por unidad de irradiancia solar fuera de la atmósfera. dirs: (n, 3) con z arriba."""
    r0 = RT + 30
    mu = np.clip(dirs[:, 2], 0.0, 1)
    largo = salida_atm(r0, mu, RA)
    ct = dirs @ sol
    pr = 3 / (16 * math.pi) * (1 + ct * ct)
    pm = 3 / (8 * math.pi) * (1 - G * G) * (1 + ct * ct) / ((2 + G * G) * (1 + G * G - 2 * G * ct) ** 1.5)
    n = 48
    bordes = (np.arange(n + 1) / n) ** 2
    od = np.zeros((len(dirs), 3))
    L = np.zeros((len(dirs), 3))
    for i in range(n):
        s = largo * (bordes[i] + bordes[i + 1]) / 2
        ds = largo * (bordes[i + 1] - bordes[i])
        px = r0 * np.array([0, 0, 1]) + dirs * s[:, None]
        r = np.linalg.norm(px, axis=1)
        a, b, c = densidades(r - RT)
        ext = a[:, None] * BR + b[:, None] * BM * 1.11 + c[:, None] * BO
        ver = np.exp(-(od + ext * ds[:, None] / 2))
        od += ext * ds[:, None]
        musol = (px @ sol) / r
        fh = np.clip((r - RT) / 100e3 * 255, 0, 255).astype(int)
        fm = np.clip((musol + 0.2) / 1.2 * 255, 0, 255).astype(int)
        luz = T[fh, fm]
        dis = a[:, None] * BR * pr[:, None] + b[:, None] * BM * pm[:, None]
        multiple = (a[:, None] * BR + b[:, None] * BM) * (0.30 / (4 * math.pi))      # rebotes múltiples, isótropos
        L += ver * luz * (dis + multiple) * ds[:, None]
    return L


def ruido(x, y, semilla):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    t = np.random.default_rng(semilla).random((512, 512), np.float32)
    a, b = t[yi % 512, xi % 512], t[yi % 512, (xi + 1) % 512]
    c, d = t[(yi + 1) % 512, xi % 512], t[(yi + 1) % 512, (xi + 1) % 512]
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def fbm(x, y, semilla, octavas=6, g=0.55):
    s, p, a = 0, 0, 1.0
    for o in range(octavas):
        s = s + a * ruido(x * 2 ** o + 17.3 * o, y * 2 ** o + 5.1 * o, semilla + o)
        p += a
        a *= g
    return s / p


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def direcciones(ancho, alto):
    az = ((np.arange(ancho) + 0.5) / ancho - 0.5) * 2 * math.pi
    el = (0.5 - (np.arange(alto) + 0.5) / alto) * math.pi
    az, el = np.meshgrid(az, el)
    return np.stack([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)], -1)


def irradiancia_h(a):
    """Irradiancia sobre el suelo de un panorama equirrectangular."""
    alto, ancho = a.shape[:2]
    el = (0.5 - (np.arange(alto // 2) + 0.5) / alto) * math.pi
    peso = np.sin(el) * np.cos(el) * (math.pi / alto) * (2 * math.pi / ancho)
    return (a[: alto // 2] * peso[:, None, None]).sum((0, 1))


def ver(a, expo):
    x = np.clip(a * expo, 0, None)
    x = x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14)
    return (np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def cielo(z):
    sol = hacia_sol(z)
    T = tabla_sol()
    T_sol = T[0, int((sol[2] + 0.2) / 1.2 * 255 + 0.5)]
    d = direcciones(1024, 512)[:256]
    plano = d.reshape(-1, 3)
    L = np.concatenate([atmosfera(plano[i: i + 65536], sol, T) for i in range(0, len(plano), 65536)]).reshape(256, 1024, 3)
    L = np.concatenate([cv2.resize(L.astype(np.float32), (2048, 512), interpolation=cv2.INTER_CUBIC), np.zeros((512, 2048, 3), np.float32)])
    L = np.maximum(L, 0)
    # escala: la relación sol de cara / cielo sobre el suelo sale del modelo, dentro de lo que se mide en una tarde clara
    E = irradiancia_h(L)
    relacion = float(np.clip((T_sol @ LUM) / (E @ LUM), 4.5, 6.5))
    sol_color = T_sol * BLANCOS
    sol_color *= SOL_LUM / (sol_color @ LUM)
    L *= (SOL_LUM / relacion) / ((E * BLANCOS) @ LUM)
    L *= BLANCOS.astype(np.float32)

    d = direcciones(2048, 1024)[:512].astype(np.float32)
    arriba = d[..., 2]
    ct = d @ sol.astype(np.float32)
    px, py = d[..., 0] / (arriba + 0.09), d[..., 1] / (arriba + 0.09)
    horiz = L[500].mean(0)
    cenit = L[:60].mean((0, 1))
    # cirros: estirados del oeste-noroeste al este-sureste
    c, s = math.cos(math.radians(-18)), math.sin(math.radians(-18))
    u, v = c * px - s * py, s * px + c * py
    ondula = fbm(u * 0.7, v * 0.7, 40) - 0.5
    cirro = suave(0.50, 0.80, fbm(u * 0.55 + ondula, v * 3.2 + ondula * 4, 3, 7, 0.62)) * suave(0.40, 0.70, fbm(u * 0.35 + 9, v * 0.6, 11))
    # cúmulos pequeños y deshilachados, pocos
    cuerpo = fbm(px * 1.5 + ondula * 2, py * 1.5 - ondula * 2, 21, 7, 0.58)
    cumulo = suave(0.605, 0.73, cuerpo) * suave(0.42, 0.60, fbm(px * 0.45, py * 0.45, 31))
    haciasol = fbm((px + sol[0] * 0.12) * 1.5 + ondula * 2, (py + sol[1] * 0.12) * 1.5 - ondula * 2, 21, 7, 0.58)
    sombra = suave(-0.05, 0.08, haciasol - cuerpo)                # el borde del lado del sol, más claro
    frente = 0.55 + 1.6 * np.maximum(ct, 0) ** 6
    luz_nube = sol_color / math.pi * 0.42
    col_cirro = luz_nube * frente[..., None] + cenit * 0.8
    col_cum = (luz_nube * (1.05 - 0.55 * sombra)[..., None] * (0.75 + 0.9 * np.maximum(ct, 0) ** 4)[..., None]) + cenit * 0.9
    lejos = suave(0.015, 0.16, arriba)                             # junto al horizonte se las come la calima
    for op, col in (((cirro * 0.8 * lejos)[..., None], col_cirro), ((cumulo * 0.85 * lejos)[..., None], col_cum)):
        L[:512] = L[:512] * (1 - op) + col * op
    # calima baja: blanquecina, algo cálida hacia el sol
    calima = horiz * 0.55 + (sol_color / SOL_LUM) * (horiz @ LUM) * 0.45
    w = (np.exp(-np.maximum(arriba, 0) / 0.05) * 0.38)[..., None]
    L[:512] = L[:512] * (1 - w) + (calima * (1 + 0.35 * np.maximum(ct, 0) ** 3)[..., None]) * w
    # el halo del sol, sin pasar de lo que deja la luz direccional
    tope = float((L[:512][ct < math.cos(math.radians(6))] @ LUM).max())
    y = L[:512] @ LUM
    L[:512] *= np.minimum(1, tope * 1.25 / np.maximum(y, 1e-6))[..., None]

    E_cielo = irradiancia_h(L)
    # por debajo del horizonte: la bruma del horizonte que se apaga hacia el color del suelo
    suelo = np.array([0.13, 0.115, 0.08]) * (E_cielo + sol_color * sol[2]) / math.pi
    el = (0.5 - (np.arange(512, 1024) + 0.5) / 1024) * math.pi
    borde = cv2.GaussianBlur(np.tile(L[508:512].mean(0, keepdims=True), (3, 1, 1)), (0, 0), 12)[1]
    w = suave(0.0, 0.22, -el).astype(np.float32)[:, None, None]
    L[512:] = borde[None] * (1 - w) + suelo.astype(np.float32) * w

    f = z["datos"] / "luz" / "cielo.hdr"
    cv2.imwrite(str(f), L[..., ::-1].astype(np.float32))
    cv2.imwrite(str(z["trabajo"] / "cielo.jpg"), cv2.resize(ver(L, z["exposicion"] * 0.9), (1600, 800), interpolation=cv2.INTER_AREA)[..., ::-1])
    niebla = L[488:508].mean((0, 1))
    info = {"sol": [round(float(v), 4) for v in sol_color], "cielo_horizontal": [round(float(v), 4) for v in E_cielo],
            "niebla": [round(float(v), 4) for v in niebla], "sol_entre_cielo": round(float((sol_color @ LUM) / (E_cielo @ LUM)), 3),
            "sol_horizontal_entre_cielo": round(float((sol_color @ LUM) * sol[2] / (E_cielo @ LUM)), 3),
            "maximo": round(float(L.max()), 3), "cenit": [round(float(v), 4) for v in L[:60].mean((0, 1))]}
    (z["trabajo"] / "cielo.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(json.dumps(info))


def provisional(z):
    """Sondas a mano: cielo desde arriba y rebote del suelo desde abajo."""
    c = json.loads((z["trabajo"] / "cielo.json").read_text(encoding="utf-8"))
    cielo_h, sol = np.array(c["cielo_horizontal"]), np.array(c["sol"])
    abajo = np.array([0.16, 0.14, 0.09]) * (cielo_h + sol * hacia_sol(z)[2])
    r = {"nombre": "zona", "origen": [-260.0, -370.0, 14.0], "paso": [87.0, 91.0, 20.0], "n": [8, 8, 3], "f": "luz/zona.bin"}
    ab = np.zeros((3, 8, 8, 3, 4), np.float32)
    ab[..., 0] = (cielo_h + abajo) / 2
    ab[..., 3] = (cielo_h - abajo) / 2
    guardar_rejilla(z, r, ab)
    escribir_luz(z, [r])


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--provisional"]
    z = zona(args[0] if args else None)
    cielo(z)
    if "--provisional" in sys.argv:
        provisional(z)
    else:
        escribir_luz(z)
