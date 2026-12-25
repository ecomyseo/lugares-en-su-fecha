"""Tren en miniatura de Hermann Park (octubre de 1981) y locomotora Southern Pacific 982.

    python -X utf8 salida/tren/gen.py [malla ...]        sin nombres, todo (recorrido.json se rehace siempre)

Cotas: tools/cota.py (rehacer si cambia datos/suelo/altura.npz).
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
from kit import *  # noqa: E402,F403
from cota import cota  # noqa: E402

AQUI = R / "salida" / "tren"
(AQUI / "tex").mkdir(parents=True, exist_ok=True)
NIVEL_LAGO = json.loads((R / "datos/suelo/aguas.json").read_text(encoding="utf-8"))["lago"]["nivel"]
DAT = json.loads((R / "datos/tren_1994.json").read_text(encoding="utf-8"))
V = np.array([0, 0, 1.0])
MEDIA_VIA = .305
SOBRE_SUELO = .20                                       # carril sobre el terreno
LAGO = json.loads((R / "datos/lago_1981.json").read_text(encoding="utf-8"))["elementos"]["lago_mcgovern"]["puntos"]
LAGO = np.array([geo.a_local(*p) for p in LAGO])
azar = np.random.default_rng(7)


# ------------------------------------------------------------------ recorrido
def trazado():
    q = []
    for t in DAT["tramos"]:
        for p in t["xy"]:
            if not q or np.hypot(*(np.subtract(p, q[-1]))) > .5:
                q.append(p)
    q = np.array(q, float)
    if np.hypot(*(q[0] - q[-1])) < .5:
        q = q[:-1]

    def remuestrea(p, paso):
        c = np.vstack([p, p[:1]])
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        n = int(round(s[-1] / paso))
        t = np.arange(n) * s[-1] / n
        return np.column_stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]), s[-1] / n

    p, paso = remuestrea(q, .5)
    p = gaussian_filter1d(p, 5.0 / paso, axis=0, mode="wrap")
    p, paso = remuestrea(p, 1.0)
    # s = 0 en la estación y en el orden de la lista
    i = int(np.argmin(np.hypot(*(p - DAT["estacion"]["centro"]).T)))
    p = np.roll(p, -i, 0)
    n = len(p)
    g = cota(p[:, 0], p[:, 1])
    z = gaussian_filter1d(g, 6, mode="wrap") + SOBRE_SUELO
    # puente: donde el trazado cruza el agua
    mojado = np.array([cv2.pointPolygonTest(LAGO.astype(np.float32), (float(x), float(y)), True) > -.6 for x, y in p])
    idx = np.nonzero(mojado)[0]
    centro_puente = np.array([-82, -395.0])
    idx = idx[np.hypot(*(p[idx] - centro_puente).T) < 25]
    i0, i1 = int(idx.min()) - 2, int(idx.max()) + 2
    z0, z1 = max(z[i0], NIVEL_LAGO + .85), max(z[i1], NIVEL_LAGO + .85)
    z[i0:i1 + 1] = np.linspace(z0, z1, i1 - i0 + 1)
    for k in range(1, 15):                                      # rampas de acceso
        w = 1 - k / 15
        z[(i0 - k) % n] = z[(i0 - k) % n] * (1 - w) + z0 * w
        z[(i1 + k) % n] = z[(i1 + k) % n] * (1 - w) + z1 * w
    otros = np.nonzero(mojado)[0]
    otros = otros[(otros < i0) | (otros > i1)]
    return np.column_stack([p, z]), paso, (i0, i1), otros


P, PASO, PUENTE, MOJADOS = trazado()
N = len(P)
LARGO = N * PASO
T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
T /= np.linalg.norm(T, axis=1, keepdims=True)
LAT = np.cross(T, V)                                    # derecha del sentido de la marcha
LAT /= np.linalg.norm(LAT, axis=1, keepdims=True)


def cerca(x, y):
    return int(np.argmin(np.hypot(P[:, 0] - x, P[:, 1] - y)))


def marco(i, dz=0.0):
    """a = hacia la derecha de la vía, b = altura sobre el carril, c = hacia atrás (contra la marcha)."""
    i %= N
    o = P[i] + [0, 0, dz]
    return Marco(o, LAT[i][:2])


TUNEL = (cerca(158, -515), cerca(176, -491))
EN_PUENTE = lambda i: PUENTE[0] <= i % N <= PUENTE[1]


# ------------------------------------------------------------------ materiales
def _png(nombre, rgb):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(AQUI / "tex" / nombre)


def _media(rgb):
    c = rgb[..., :3].reshape(-1, 3) / 255
    return [round(float(v), 4) for v in np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).mean(0)]


ROTULOS = {}


def texturas():
    r = np.random.default_rng(3)
    n = 512                                             # balasto: piedra machacada con tierra, 1,2 m
    im = Image.new("RGB", (n, n), (96, 86, 72))
    d = ImageDraw.Draw(im)
    for _ in range(5200):
        x, y, rad = r.uniform(0, n), r.uniform(0, n), r.uniform(3, 11)
        g = r.uniform(85, 170)
        col = (int(g), int(g * .96), int(g * .89))
        ang = np.sort(r.uniform(0, 6.28, 6))
        q = [(x + rad * math.cos(a), y + rad * math.sin(a)) for a in ang]
        for dx in (-n, 0, n):
            for dy in (-n, 0, n):
                d.polygon([(a + dx + 1.5, b + dy + 2) for a, b in q], fill=(52, 46, 40))
                d.polygon([(a + dx, b + dy) for a, b in q], fill=col)
    bal = np.array(im, float)
    _png("balasto.png", bal)
    x = np.arange(n)                                    # chapa acanalada: ondas de 76 mm en 1,2 m
    onda = np.sin(x / n * 1.2 / .076 * 2 * math.pi)
    sucio = cv2.GaussianBlur(r.random((n, n)).astype(np.float32), (0, 0), 3, sigmaY=60)
    sucio = (sucio - sucio.mean()) / sucio.std()
    ch = 222 + onda[None] * 14 - np.clip(sucio, 0, 3) * 12 - np.linspace(0, 18, n)[:, None]
    ch = np.dstack([ch, ch * .995, ch * .975])
    _png("chapa.png", ch)
    nx = -np.cos(x / n * 1.2 / .076 * 2 * math.pi) * .55
    nor = np.dstack([np.tile(nx, (n, 1)), np.zeros((n, n)), np.ones((n, n))])
    nor /= np.linalg.norm(nor, axis=2, keepdims=True)
    _png("chapa_n.png", (nor * .5 + .5) * 255)
    m = Image.new("RGBA", (256, 256), (150, 152, 150, 0))   # malla de simple torsión, rombos de 6 cm en 0,48 m
    d = ImageDraw.Draw(m)
    for k in range(-256, 512, 32):
        d.line([(k, 0), (k + 256, 256)], fill=(165, 168, 165, 255), width=3)
        d.line([(k, 0), (k - 256, 256)], fill=(140, 142, 140, 255), width=3)
    m.save(AQUI / "tex" / "malla.png")
    # atlas de rótulos
    at = Image.new("RGB", (1024, 2048), (230, 228, 220))
    d = ImageDraw.Draw(at)

    def letra(t):
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", t)
    y = 0
    for nombre, lineas, ancho, alto, fondo, tinta in (
            ("cruz1", ["RAILROAD"], 640, 110, (236, 234, 226), (20, 20, 20)),
            ("cruz2", ["CROSSING"], 640, 110, (236, 234, 226), (20, 20, 20)),
            ("stop", ["STOP", "ON RED", "SIGNAL"], 300, 300, (236, 234, 226), (22, 22, 22)),
            ("nopasar", ["DO NOT ENTER"], 640, 110, (236, 234, 226), (160, 30, 30)),
            ("nofumar", ["NO SMOKING"], 560, 100, (236, 234, 226), (20, 20, 20)),
            ("exit", ["EXIT"], 280, 120, (196, 40, 34), (245, 245, 240)),
            ("n982", ["982"], 320, 130, (14, 14, 15), (228, 228, 220)),
            ("sp", ["SOUTHERN PACIFIC"], 1024, 100, (14, 14, 15), (222, 222, 214))):
        d.rectangle([0, y, ancho - 1, y + alto - 1], fill=fondo)
        h = alto / len(lineas)
        tam = int(h * .82)
        while max(d.textlength(t, font=letra(tam)) for t in lineas) > ancho * .94:
            tam -= 2
        for k, t in enumerate(lineas):
            d.text((ancho / 2, y + h * (k + .5)), t, font=letra(tam), fill=tinta, anchor="mm")
        ROTULOS[nombre] = (0, y / 2048, ancho / 1024, (y + alto) / 2048)
        y += alto + 4
    at.save(AQUI / "tex" / "rotulos.png")
    return bal, ch


BAL, CH = texturas()
pz = Pieza("tren")
import os
pz.dir = Path(os.environ.get("TREN_SAL") or pz.dir)
pz.material("tren_balasto", tipo="opaco", color="tex/balasto.png", color_vertice=True, lado_m=1.2, media=_media(BAL), rugosidad=.95, variacion=.3)
pz.material("tren_chapa", tipo="opaco", color="tex/chapa.png", normal="tex/chapa_n.png", color_vertice=True, lado_m=1.2, media=_media(CH), rugosidad=.45, metal=.25, variacion=.15)
pz.material("tren_rotulos", tipo="opaco", color="tex/rotulos.png", color_vertice=False, lado_m=1.0, media=[1, 1, 1], rugosidad=.5)
pz.material("tren_malla", tipo="recortado", color="tex/malla.png", color_vertice=True, lado_m=.48, media=[.35, .36, .35], rugosidad=.5, metal=.5)
pz.material("tren_torsion", tipo="recortado", color="tex/torsion.png", normal="tex/torsion_n.png", color_vertice=True, lado_m=.5657, media=[.34, .37, .36], rugosidad=.45, metal=.6)
pz.material("tren_luz", tipo="emisivo", color=[1, .93, .8], color_vertice=True, lado_m=1.0, media=[1, 1, 1], intensidad=2.0)


# ------------------------------------------------------------------ utilidades
def cil(m, p0, p1, d, slot, color, n=14):
    m.barras([p0], [p1], d, slot, color, n)


def aro_(m, f, a, b, c, radio, grueso, slot, color, n=20):
    """Llanta en el plano a-b del marco."""
    t = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    Q = f.p(a + radio * np.cos(t), b + radio * np.sin(t), c)
    g = grueso / 2
    m.barrido(Q, f.n, [(-g, -g), (g, -g), (g, g), (-g, g), (-g, -g)], slot, color, cerrado=True)


def rueda(m, f, a, b, c, radio, radios=12, centro="#b0231c", llanta="#d9b23a", grueso=.035):
    """Rueda de radios en el plano a-b, a la distancia c del eje de la vía."""
    s = 1 if c >= 0 else -1
    with m.en(0):
        aro_(m, f, a, b, c, radio - .012, .024, "c_pintura", llanta)
        aro_(m, f, a, b, c - s * .012, radio - .032, .02, "c_pintura", centro)
        for k in range(radios):
            g = 2 * math.pi * k / radios
            cil(m, f.p(a, b, c - s * .008), f.p(a + (radio - .03) * math.cos(g), b + (radio - .03) * math.sin(g), c - s * .008), .016, "c_pintura", centro, 5)
    with m.en(1, 2):
        cil(m, f.p(a, b, c - .008), f.p(a, b, c + .008), 2 * radio, "c_pintura", centro, 12)
    cil(m, f.p(a, b, c - grueso), f.p(a, b, c + grueso * .7), radio * .35, "c_pintura", centro, 10)


def rotulo(m, f, a0, a1, b0, b1, c, nombre):
    u0, v0, u1, v1 = ROTULOS[nombre]
    m.cuad([f.p([a0, a1, a1, a0], [b0, b0, b1, b1], c)], "tren_rotulos", UV=[[(u0, v1), (u1, v1), (u1, v0), (u0, v0)]])


def desplaza(i0, i1, lat, dz, cada=1):
    """Camino paralelo a la vía entre dos puntos del recorrido."""
    k = np.arange(i0, i1 + 1, cada)
    if k[-1] != i1:
        k = np.r_[k, i1]
    k %= N
    return P[k] + LAT[k] * lat + V * dz


# ------------------------------------------------------------------ vía
CARRIL = [(.02, -.065), (.006, -.045), (.006, -.02), (.018, 0), (-.018, 0), (-.006, -.02), (-.006, -.045), (-.02, -.065), (.02, -.065)]
CRUCES = [cerca(*c["xy"]) for c in DAT["cruces_con_caminos"]]


def via(nombre, i0, i1):
    m = pz.malla(nombre)
    for s in (-1, 1):
        x = s * (MEDIA_VIA + .018)
        with m.en(0):
            m.barrido(desplaza(i0, i1, x, 0), V, CARRIL, "c_acero", "#7d726a", tapas=False)
            m.barrido(desplaza(i0, i1, x, .0015), V, [(.016, 0), (-.016, 0)], "c_acero", "#c9c6c0", tapas=False)   # cabeza pulida
        with m.en(1):
            m.barrido(desplaza(i0, i1, x, 0, 2), V, [(.02, -.065), (.016, 0), (-.016, 0), (-.02, -.065)], "c_acero", "#8a8078", tapas=False)
        with m.en(2):
            m.barrido(desplaza(i0, i1, x, -.03, 4), V, [(.03, 0), (-.03, 0)], "c_acero", "#8a8078", tapas=False)
    # balasto, cortado en el puente
    tramos, a = [], None
    for i in range(i0, i1 + 1):
        if not EN_PUENTE(i):
            a = i if a is None else a
        elif a is not None:
            tramos.append((a, i))
            a = None
    if a is not None:
        tramos.append((a, i1))
    perfil = [(.92, -.27), (.74, -.135), (.45, -.112), (-.45, -.112), (-.74, -.135), (-.92, -.27)]
    for a, b in tramos:
        if b - a < 1:
            continue
        with m.en(0, 1):
            m.barrido(desplaza(a, b, 0, 0), V, perfil, "tren_balasto", "#8d8272", tapas=False, suave=50)
        with m.en(2):
            m.barrido(desplaza(a, b, 0, 0, 4), V, [(.85, -.19), (-.85, -.19)], "tren_balasto", "#857b6c", tapas=False)
    paso = .55
    k = np.arange(math.ceil(i0 * PASO / paso), math.ceil(i1 * PASO / paso))
    for n_, s in enumerate(k * paso):
        j = int(s / PASO)
        t = s / PASO - j
        o = P[j % N] * (1 - t) + P[(j + 1) % N] * t
        f = Marco(o, LAT[j % N][:2] + azar.normal(0, .012, 2))
        col = varia("#5a4534", .22, azar)
        media = .53 + azar.uniform(-.02, .03)
        with m.en(0):
            m.cajas(f, [(-media, media, -.135, -.065, -.075, .075)], "c_madera", col, sin=("abajo",), bisel=.008)
            for x in (-MEDIA_VIA - .018, MEDIA_VIA + .018):
                m.cajas(f, [(x - .034, x + .034, -.066, -.056, -.022, .022)], "c_hierro", "#3a2e28", sin=("abajo",))
        with m.en(1):
            if n_ % 2 == 0:
                m.cuad([f.p([-.55, .55, .55, -.55], -.08, [.11, .11, -.11, -.11])], "c_madera", col)
    return m


def via_apartada():
    """Segunda vía bajo la marquesina (dos trenes a la vez): a la derecha, con topes."""
    m = pz.malla("via_estacion")
    i0, i1 = -13, 15                                    # más allá de s = -13 la vía ya viene en curva
    for s in (-1, 1):
        with m.en(0, 1):
            m.barrido(desplaza(i0, i1, 2.3 + s * (MEDIA_VIA + .018), -.01), V, CARRIL, "c_acero", "#7d726a")
    with m.en(0, 1):
        m.barrido(desplaza(i0, i1, 2.3, 0), V, [(.8, -.28), (.7, -.15), (-.7, -.15), (-.8, -.28)], "tren_balasto", "#8d8272", suave=50)
    for i in np.arange(i0, i1, .55):
        j = int(math.floor(i))
        o = P[j % N] + (P[(j + 1) % N] - P[j % N]) * (i - j)
        with m.en(0):
            m.cajas(Marco(o + LAT[j % N] * 2.3, LAT[j % N][:2]), [(-.55, .55, -.145, -.075, -.075, .075)], "c_madera", varia("#544031", .2, azar), sin=("abajo",))
    for i in (i0, i1):
        f = marco(i)
        m.caja(f, 1.85, 2.75, -.06, .28, -.09, .09, "c_madera", "#4c3a2c", sin=("abajo",), bisel=.02)
        m.caja(f, 1.95, 2.65, .12, .2, -.11, .11, "c_pintura", "#a8332a", sin=())
    return m


def pasos():
    """Tablones de los pasos de peatones, a ras del carril."""
    m = pz.malla("pasos")
    for i in CRUCES:
        for k in np.arange(-1.6, 1.61, .8):
            j = i + int(round(k / PASO))
            f = marco(j)
            for a0, a1 in ((-.78, -.56), (-.55, -.355), (-.255, -.01), (.01, .255), (.355, .55), (.56, .78)):
                m.caja(f, a0, a1, -.075, -.008, -.39, .39, "c_madera_tabla", varia("#6e5a44", .18, azar), sin=("abajo",), bisel=.006)
    return m


# ------------------------------------------------------------------ puente de madera
def puente():
    m = pz.malla("puente_tren")
    i0, i1 = PUENTE
    fondo = NIVEL_LAGO - 1.3
    for i in np.arange(i0, i1, .24):                     # tablero
        j = int(i)
        o = P[j] + (P[(j + 1) % N] - P[j]) * (i - j)
        f = Marco(o, LAT[j][:2] + azar.normal(0, .006, 2))
        m.caja(f, -.95 - azar.uniform(0, .05), .95 + azar.uniform(0, .05), -.125, -.066, -.105, .105, "c_madera_tabla", varia("#5f4a39", .22, azar), sin=(), bisel=.007)
    for x in (-.72, -.25, .25, .72):                     # largueros
        m.barrido(desplaza(i0, i1, x, -.125), V, [(.07, -.2), (.07, 0), (-.07, 0), (-.07, -.2), (.07, -.2)], "c_madera", "#43342a")
    for i in range(i0 + 1, i1, 2):                       # caballetes de pilotes
        f = marco(i)
        z = f.o[2]
        m.caja(f, -1.0, 1.0, -.47, -.32, -.09, .09, "c_madera", "#3f3128", sin=(), bisel=.015)
        for x in (-.82, .82, 0):
            cil(m, f.p(x, fondo - z, 0), f.p(x, -.45, 0), .2, "c_madera", varia("#3b2e25", .15, azar), 10)
        with m.en(0):
            cil(m, f.p(-.82, -.48, .1), f.p(.82, NIVEL_LAGO - z + .05, .1), .07, "c_madera", "#3a2d24", 6)
    k = np.arange(i0, i1 + .1, 1.5 / PASO)
    for x in (-.98, .98):                                # postes de 1,5 en 1,5 con tornapunta y dos pasamanos
        for i in k:
            j = int(round(i))
            f = marco(j)
            col = varia("#7a4330", .14, azar)
            m.caja(f, x - .055, x + .055, -.36, .92, -.04, .04, "c_madera", col, sin=(), bisel=.01)
            with m.en(0, 1):
                m.caja(f, min(x, x * 1.34), max(x, x * 1.34), -.21, -.13, -.05, .05, "c_madera", "#4a382c", sin=())
                cil(m, f.p(x * 1.30, -.15, 0), f.p(x * 1.02, .62, 0), .06, "c_madera", col, 6)
        for h, g in ((.88, .08), (.42, .06)):
            m.barrido(desplaza(i0, i1, x * .94, h), V, [(.02, -g), (.02, 0), (-.02, 0), (-.02, -g), (.02, -g)], "c_madera", "#8a4d36")
    m.manchas(((-95, -405, NIVEL_LAGO - 1.5), (-70, -385, NIVEL_LAGO + .25)), .55, "#1f2418", False)
    return m


# ------------------------------------------------------------------ túnel
def roca(m, centro, radios, color):
    nu, nv = 22, 14
    u = np.linspace(0, 2 * math.pi, nu + 1)[:-1]
    v = np.linspace(-math.pi / 2, math.pi / 2, nv)
    U, W = np.meshgrid(u, v)
    D = np.stack([np.cos(W) * np.cos(U), np.cos(W) * np.sin(U), np.sin(W)], -1)
    bulto = gaussian_filter1d(gaussian_filter1d(azar.standard_normal((nv, nu)), 1.6, 0), 1.6, 1, mode="wrap")     # abolladuras anchas y grano fino
    k = 1 + .14 * bulto / (bulto.std() + 1e-9) + .035 * azar.standard_normal((nv, nu))
    k[0], k[-1] = k[0].mean(), k[-1].mean()
    X = centro + D * np.asarray(radios) * np.clip(k, .7, 1.35)[..., None]
    F = []
    for i in range(nv - 1):
        for j in range(nu):
            a, b, c, d = i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j
            F += [(a, b, c), (a, c, d)]
    with m.en(0):
        m.malla_suelta(X.reshape(-1, 3), F, "c_piedra", color, suave=32)
    S = X[::2, ::2]
    nv2, nu2 = S.shape[:2]
    F2 = []
    for i in range(nv2 - 1):
        for j in range(nu2):
            a, b, c, d = i * nu2 + j, i * nu2 + (j + 1) % nu2, (i + 1) * nu2 + (j + 1) % nu2, (i + 1) * nu2 + j
            F2 += [(a, b, c), (a, c, d)]
    with m.en(1, 2):
        m.malla_suelta(S.reshape(-1, 3), F2, "c_piedra", color, suave=40)


def tunel():
    m = pz.malla("tunel")
    i0, i1 = TUNEL
    A, H, C = 2.5, 2.65, 3.25                              # medio ancho, alto de pared, cumbrera (desde el carril)
    for s in (-1, 1):                                    # paredes de chapa por fuera y negras por dentro
        fuera = [(s * A, -.3), (s * A, H)]
        dentro = [(s * (A - .09), H), (s * (A - .09), -.3)]
        m.barrido(desplaza(i0, i1, 0, 0), V, fuera if s > 0 else fuera[::-1], "tren_chapa", "#dcdbd4", tapas=False, suave=1)
        m.barrido(desplaza(i0, i1, 0, 0), V, dentro if s > 0 else dentro[::-1], "c_madera_tabla", "#1b1815", tapas=False, suave=1)
    m.barrido(desplaza(i0, i1, 0, 0), V, [(A + .15, H - .04), (0, C), (-A - .15, H - .04)], "tren_chapa", "#b9b8b0", tapas=False, suave=1)
    m.barrido(desplaza(i0, i1, 0, 0), V, [(-A, H - .08), (0, C - .08), (A, H - .08)], "c_madera_tabla", "#171513", tapas=False, suave=1)
    for i, s in ((i0, -1), (i1, 1)):                     # hastiales con hueco de 2,1 x 2,35
        f = marco(i)
        for cara, slot, col in ((1, "tren_chapa", "#d6d5cd"), (-1, "c_madera_tabla", "#181614")):
            # cara = 1: hacia fuera del túnel
            sale = s * cara                              # +1 mira según la marcha
            g = Marco(f.o + T[i] * (s * (0 if cara > 0 else -.08)), LAT[i][:2] * -sale)
            for a0, a1 in ((-A, -1.05), (1.05, A)):
                m.cuad([g.p([a0, a1, a1, a0], [-.3, -.3, H, H], 0)], slot, col, marco=g)
            m.cuad([g.p([-1.05, 1.05, 1.05, -1.05], [2.35, 2.35, H, H], 0)], slot, col, marco=g)
            m.tri(g.p([-A, A, 0], [H, H, C], 0), slot, col, marco=g)
    with m.en(0, 1):
        for i in range(i0 + 2, i1 - 1, 3):               # pórticos inclinados
            f = marco(i)
            for s in (-1, 1):
                cil(m, f.p(s * (A - .2), -.2, 0), f.p(s * (A - .55), H - .25, 0), .12, "c_madera", "#2b231d", 6)
                cil(m, f.p(s * (A - .55), H - .25, 0), f.p(0, C - .2, 0), .12, "c_madera", "#2b231d", 6)
    for i, s, col in ((i0 + 8, -1, "#7fa6c9"), (i0 + 17, 1, "#c99a6a"), (i0 + 24, -1, "#9fbf8a")):    # escenas iluminadas (supuestas)
        f = marco(i)
        a = s * (A - .13)
        q = f.p([a] * 4, [.75, .75, 1.75, 1.75], [-.7, .7, .7, -.7] if s < 0 else [.7, -.7, -.7, .7])
        m.cuad([q[::-1]], "tren_luz", col)
    for i in range(i0 + 5, i1 - 2, 7):
        f = marco(i)
        cil(m, f.p(A - .2, 2.2, 0), f.p(A - .42, 2.05, 0), .12, "c_hierro", "#222222", 8)
        cil(m, f.p(A - .42, 2.05, 0), f.p(A - .46, 2.02, 0), .1, "tren_luz", "#fff2cf", 8)
    # boca suroeste: roca artificial gris clara en bloques redondeados
    f = marco(i0)
    atras = -T[i0]
    for a, b, ra, rb in [(-1.62, .1, .62, .5), (-1.75, .85, .7, .46), (-1.55, 1.6, .55, .48), (-1.6, 2.3, .66, .45), (-.9, 2.85, .65, .46), (0, 3.02, .75, .44), (.95, 2.83, .64, .5),
                        (1.6, 2.25, .6, .48), (1.66, 1.5, .62, .46), (1.72, .75, .56, .52), (1.62, .05, .66, .46), (-2.45, .35, .55, .7), (-2.4, 1.45, .5, .6), (2.45, .4, .55, .75),
                        (2.35, 1.5, .5, .55), (-2.0, 2.85, .6, .5), (2.0, 2.9, .58, .48), (-.5, 3.45, .7, .42), (.75, 3.4, .6, .4)]:
        roca(m, f.p(a, b, 0) + atras * (.12 + azar.uniform(-.08, .14)), (ra, ra, rb), varia("#b9b6ae", .09, azar))
    m.manchas(((150, -525, P[i0, 2] - .5), (185, -480, P[i0, 2] + .7)), .35, "#4a3c28", False)
    return m


def senales():
    """Paso con señal luminosa a la entrada del túnel, valla y «DO NOT ENTER» a la salida."""
    m = pz.malla("senales")
    i = TUNEL[0] - 2
    f = marco(i, -.2)
    x = 1.55
    cil(m, f.p(x, 0, 0), f.p(x, 2.3, 0), .09, "c_pintura", "#d9d8d2")
    m.caja(f, x - .14, x + .14, 0, .12, -.14, .14, "c_hormigon", "#aaa69c", sin=("abajo",), bisel=.02)
    for g in (35, -35):                                  # aspa
        ca, sa = math.cos(math.radians(g)), math.sin(math.radians(g))
        h = Marco(f.p(x, 2.12, .06 + (.004 if g > 0 else 0)), f.u[:2])
        q = [(-.47 * ca + .075 * sa, -.47 * sa - .075 * ca), (.47 * ca + .075 * sa, .47 * sa - .075 * ca), (.47 * ca - .075 * sa, .47 * sa + .075 * ca), (-.47 * ca - .075 * sa, -.47 * sa + .075 * ca)]
        u0, v0, u1, v1 = ROTULOS["cruz1" if g > 0 else "cruz2"]
        m.cuad([[h.p(a, b, 0) for a, b in q]], "tren_rotulos", UV=[[(u0, v1), (u1, v1), (u1, v0), (u0, v0)]])
        m.cuad([[h.p(a, b, -.008) for a, b in q[::-1]]], "c_pintura", "#c9c8c2")
    cil(m, f.p(x - .36, 1.62, 0), f.p(x + .36, 1.62, 0), .05, "c_hierro", "#1c1c1c", 8)
    for s, encendida in ((-1, True), (1, False)):
        cil(m, f.p(x + s * .34, 1.62, -.04), f.p(x + s * .34, 1.62, .07), .25, "c_hierro", "#141414", 16)
        cil(m, f.p(x + s * .34, 1.62, .068), f.p(x + s * .34, 1.62, .078), .16, "tren_luz" if encendida else "c_pintura", "#e0301c" if encendida else "#4a1512", 16)
        cil(m, f.p(x + s * .34, 1.73, .06), f.p(x + s * .34, 1.73, .17), .06, "c_hierro", "#141414", 8)
    m.caja(f, x - .25, x + .25, .9, 1.4, .045, .06, "c_pintura", "#e6e4dc", sin=())
    rotulo(m, f, x - .235, x + .235, .915, 1.385, .062, "stop")
    j = TUNEL[1] + 4                                     # valla de malla y rótulo a la salida
    for lado in (-1, 1):
        for k in range(0, 8, 2):
            f = marco(j + k, -.2)
            cil(m, f.p(lado * 1.25, 0, 0), f.p(lado * 1.25, 1.2, 0), .05, "c_acero", "#b4b6b2", 8)
        Q = desplaza(j, j + 6, lado * 1.25, -.2)
        perfil = [(0, .05), (0, 1.15)]
        m.barrido(Q, V, perfil if lado > 0 else perfil[::-1], "tren_malla", "#c8cac6", tapas=False, suave=1)
        m.barrido(Q, V, perfil[::-1] if lado > 0 else perfil, "tren_malla", "#c8cac6", tapas=False, suave=1)
        m.barras(Q[:-1] + V * 1.18, Q[1:] + V * 1.18, .04, "c_acero", "#b4b6b2", 6)
    f = marco(j + 1, -.2)
    g = Marco(f.o, -f.u[:2])                             # mira hacia quien viene de cara
    m.caja(g, -1.62, -.9, .72, .92, .03, .045, "c_pintura", "#e6e4dc", sin=())
    rotulo(m, g, -1.61, -.91, .73, .91, .047, "nopasar")
    return m


# ------------------------------------------------------------------ estación
def estacion():
    """Marquesina plana de chapa blanca de 30 x 12, andén de hormigón a la izquierda, valla, taquilla y rótulos."""
    m = pz.malla("estacion")
    f = marco(0)                                         # a: derecha; b: altura sobre el carril; c: hacia atrás
    u, atras = f.u, f.n
    q = lambda a, b, s: f.o + u * a + V * b - atras * s  # s: metros según la marcha
    g = f                                                # cajas en (a, b, c = -s)
    for s0 in np.arange(-12, 15, 3.0):                   # andén en losas con junta (antes de -12 la vía viene en curva)
        m.caja(g, -4.4, -.85, -.3, -.02, -(s0 + 2.988), -s0, "c_hormigon", varia("#b3aea3", .05, azar), sin=("abajo",), bisel=.008)
    m.caja(g, -.93, -.85, -.02, -.012, -15, 12, "c_pintura", "#c7a640", sin=("abajo",))
    TE = 2.75
    m.caja(g, -5.6, 6.4, TE, TE + .05, -15, 15, "tren_chapa", "#e9e8e2", sin=("arriba",))
    m.caja(g, -5.62, 6.42, TE + .05, TE + .11, -15.02, 15.02, "tren_chapa", "#d5d4cd", sin=("abajo",))
    for a in (-5.6, 6.4):
        m.caja(g, a - .03, a + .03, TE - .1, TE + .1, -15, 15, "c_pintura", "#e4e2da", sin=())
    with m.en(0, 1):
        for s in np.arange(-14.4, 14.5, 1.2):            # correas vistas
            m.caja(g, -5.55, 6.35, TE - .09, TE, -s - .03, -s + .03, "c_pintura", "#dddbd3", sin=("arriba",))
    for i, s in enumerate(np.arange(-14, 14.1, 4.0)):
        for a, col in ((-3.3, "#e8e6de"), (1.15, "#8a9c8c"), (5.6, "#e8e6de")):
            cil(m, q(a, -.25, s), q(a, TE, s), .11, "c_pintura", col, 12)
            with m.en(0):
                cil(m, q(a, -.05, s), q(a, .03, s), .2, "c_hormigon", "#aaa59b", 10)
        for a in (-2.2, 3.5):                            # fluorescentes
            m.caja(g, a - .09, a + .09, TE - .17, TE - .1, -(s + 1.3), -(s + .1), "c_pintura", "#e8e8e4", sin=("arriba",))
            m.caja(g, a - .05, a + .05, TE - .2, TE - .17, -(s + 1.27), -(s + .13), "tren_luz", "#f4f7ff", sin=("arriba",))
    cil(m, q(4.3, -.35, 6), q(4.3, 6.5, 6), .62, "c_madera", "#4d3b2c", 14)               # el tronco que atraviesa la cubierta
    cil(m, q(4.3, 5.2, 6), q(5.6, 8.2, 6.6), .3, "c_madera", "#4d3b2c", 10)
    cil(m, q(4.3, 6.2, 6), q(2.8, 8.6, 5.2), .26, "c_madera", "#4d3b2c", 10)
    m.caja(g, -.0 - 3.46, -3.36, 2.15, 2.45, -9.4, -9.0, "c_pintura", "#8d8f8c", sin=(), bisel=.05)      # altavoz
    h = Marco(q(-2.5, 0, 14.6), u[:2])                   # EXIT al extremo, mirando hacia atrás
    m.caja(h, -.32, .32, 2.3, 2.6, -.04, 0, "c_pintura", "#b9332a", sin=())
    rotulo(m, h, -.29, .29, 2.33, 2.57, .002, "exit")
    for s0 in np.arange(-15, 14.9, 2.5):                 # valla galvanizada de 1,1 m, con paso en el centro
        if -3 < s0 < 1:
            continue
        for s in (s0, min(s0 + 2.5, 15)):
            cil(m, q(-4.45, -.25, s), q(-4.45, 1.12, s), .055, "c_acero", "#b9bbb7", 8)
        cil(m, q(-4.45, 1.1, s0), q(-4.45, 1.1, s0 + 2.5), .04, "c_acero", "#b9bbb7", 8)
        X = np.array([q(-4.45, -.02, s0), q(-4.45, -.02, s0 + 2.5), q(-4.45, 1.08, s0 + 2.5), q(-4.45, 1.08, s0)])
        m.cuad([X], "tren_malla", "#c8cac6")
        m.cuad([X[::-1]], "tren_malla", "#c8cac6")
    # taquilla bajo alero, a un lado
    m.caja(g, -7.4, -5.5, -.3, 2.3, -(-7.0), -(-9.4), "c_pintura", "#dad5c6", sin=("abajo",), bisel=.02)
    m.caja(g, -7.6, -4.9, 2.3, 2.42, 6.8, 9.6, "c_cubierta", "#8b3a2e", sin=(), bisel=.02)
    m.caja(g, -5.5, -5.47, .95, 1.75, 7.6, 8.8, "c_negro", "#14181a", sin=())
    m.caja(g, -5.5, -5.32, .88, .95, 7.5, 8.9, "c_madera", "#7a6248", sin=())
    for s in (-8.6, -8.2, -7.8):
        cil(m, q(-5.45, .95, s + .0), q(-5.45, 1.75, s), .018, "c_hierro", "#222222", 6)
    h = Marco(q(-5.45, 0, -7.35), -atras[:2])            # NO SMOKING junto a la taquilla, mirando a las vías
    rotulo(m, h, -.3, .3, 1.95, 2.07, .012, "nofumar")
    for s in (8.0, -12.0):                               # bancos de tablas
        for k in range(3):
            m.caja(g, -3.9 + k * .14, -3.79 + k * .14, .40, .44, -(s + .9), -(s - .9), "c_madera", "#8b6a47", sin=(), bisel=.008)
        for k in range(3):
            m.caja(g, -3.97, -3.93, .55 + k * .13, .65 + k * .13, -(s + .9), -(s - .9), "c_madera", "#8b6a47", sin=(), bisel=.008)
        for e in (-.75, .75):
            m.caja(g, -3.96, -3.5, -.02, .40, -(s + e + .03), -(s + e - .03), "c_hierro", "#222624", sin=("abajo",))
            m.caja(g, -3.99, -3.93, .40, .95, -(s + e + .03), -(s + e - .03), "c_hierro", "#222624", sin=())
    return m


# ------------------------------------------------------------------ material rodante
def locomotora():
    """Roja y azul (vídeo de 1989, 2:34-2:45) con su ténder. Origen: centro del conjunto, al nivel del carril; morro +x."""
    m = pz.malla("tren_locomotora", instancias=())
    f = Marco((0, 0, 0), (1, 0))
    ROJO, AZUL, VIOL, CEL, AMA, PLATA = "#b3181a", "#1f2f8f", "#2b2496", "#6fb2dc", "#e3b62c", "#b9bcc0"
    caja = lambda a0, a1, b0, b1, w, col, bis=.012, slot="c_pintura": m.caja(f, a0, a1, b0, b1, -w, w, slot, col, sin=(), bisel=bis)
    x = lambda a, b, c=0.0: f.p(a, b, c)
    caja(-.6, 1.85, .40, .50, .33, AZUL)                          # bastidor y franja
    for s in (-1, 1):
        m.caja(f, -.6, 1.85, .435, .462, *sorted((s * .33, s * .336)), "c_pintura", AMA, sin=())
    # caldera, aros, caja de humos, domo, campana
    cil(m, x(.15, .73), x(1.42, .73), .43, "c_pintura", VIOL, 24)
    cil(m, x(1.42, .73), x(1.74, .73), .41, "c_pintura", CEL, 24)
    cil(m, x(1.74, .73), x(1.77, .73), .32, "c_pintura", "#4f88b0", 24)
    for a in (.18, .62, 1.05, 1.42):
        cil(m, x(a - .012, .73), x(a + .012, .73), .448, "c_pintura", AZUL, 24)
    cil(m, x(1.77, .76), x(1.785, .76), .09, "c_acero", "#cfd2d4", 12)
    for a, r0, b0, b1 in ((.72, .16, .9, 1.17),):
        m.torno(x(a, 0), [(r0 * .9, b0), (r0, b0 + .03), (r0 * .9, b0 + .06), (r0 * .9, b1), (r0, b1 + .02)], "c_pintura", "#3552b8", 18)
        m.torno(x(a, 0), [(r0, b1 + .02), (r0 * .85, b1 + .08), (r0 * .5, b1 + .13), (.001, b1 + .15)], "c_dorado", None, 18)
    with m.en(0, 1):
        cil(m, x(1.08, .9), x(1.08, 1.08), .03, "c_hierro", "#222222", 6)
        for s in (-1, 1):
            cil(m, x(1.08, 1.06), x(1.08, 1.2, s * .09), .025, "c_hierro", "#222222", 6)
        m.torno(x(1.08, 0), [(.075, 1.07), (.065, 1.12), (.04, 1.17), (.001, 1.18)], "c_dorado", None, 12)
    # chimenea de diamante
    m.torno(x(1.52, 0), [(.085, .9), (.085, 1.33), (.075, 1.36), (.215, 1.55), (.23, 1.585), (.1, 1.66), (.092, 1.8), (.11, 1.82), (.085, 1.83)], "c_pintura", ROJO, 20)
    for r_, b in ((.228, 1.568), (.112, 1.805), (.092, 1.34)):
        m.torno(x(1.52, 0), [(r_, b), (r_ + .008, b + .012), (r_, b + .025)], "c_pintura", AMA, 20)
    # cabina con ventanas de arco
    for s in (-1, 1):
        g = Marco(x(-.22, 0, s * .40), f.u[:2] * s)
        h = [Hueco(-.17, .86, .27, .33, flecha=.09, prof=.03), Hueco(.17, .86, .27, .33, flecha=.09, prof=.03)]
        m.muro(g, -.36, .36, .50, 1.29, h, "c_pintura", ROJO)
        for hh in h:
            m.recercado(g, hh, ancho=.025, vuelo=.014, slot="c_pintura", color=AMA, cerrado=True)
            with m.en(0):
                m.caja(g, hh.a - .008, hh.a + .008, hh.b, hh.b + hh.h, -.02, -.008, "c_pintura", AMA, sin=())
        m.caja(g, -.36, .36, .52, .545, 0, .006, "c_pintura", AMA, sin=())
    caja(-.585, -.56, .5, 1.29, .40, ROJO, .004)
    caja(.12, .145, .95, 1.29, .40, ROJO, .004)
    m.barrido(f.p([-.66, .22], 1.29, 0), f.k, [(.47, 0), (.47, .02), (.3, .075), (0, .095), (-.3, .075), (-.47, .02), (-.47, 0), (.47, 0)], "c_pintura", "#8e1416", suave=50)
    caja(-.55, .1, .50, .62, .38, ROJO)
    # cilindros, depósitos plateados, bielas, ruedas
    for s in (-1, 1):
        cil(m, x(1.34, .38, s * .34), x(1.66, .38, s * .34), .19, "c_pintura", AZUL, 16)
        cil(m, x(1.32, .38, s * .34), x(1.34, .38, s * .34), .15, "c_pintura", AMA, 16)
        cil(m, x(1.30, .545, s * .37), x(1.66, .545, s * .37), .13, "c_acero", PLATA, 16)
        for a in (1.36, 1.60):
            cil(m, x(a, .545, s * .37), x(a + .015, .545, s * .37), .14, "c_acero", "#8f9296", 16)
        for a in (.42, .98):
            rueda(m, f, a, .245, s * .335, .245, 14, ROJO, AMA)
            cil(m, x(a, .175, s * .375), x(a, .175, s * .395), .05, "c_acero", "#d0d0d0", 8)
        m.caja(f, .40, 1.0, .155, .195, *sorted((s * .395, s * .41)), "c_pintura", ROJO, sin=())
        cil(m, x(.98, .175, s * .40), x(1.36, .37, s * .37), .028, "c_pintura", ROJO, 8)
        for a in (1.40, 1.70):
            rueda(m, f, a, .12, s * .33, .12, 8, "#d5d7da", "#9a9ea2")
        for a in (-.45, -.15):
            rueda(m, f, a, .12, s * .33, .12, 8, "#d5d7da", "#9a9ea2")
        for a0, a1 in ((1.38, 1.72), (-.47, -.13)):
            m.caja(f, a0, a1, .12, .22, *sorted((s * .36, s * .39)), "c_pintura", "#d3d6da", sin=(), bisel=.02)
        cil(m, x(1.3, .5, s * .30), x(2.02, .26, s * .02), .014, "c_acero", "#c9c9c9", 6)
    # quitapiedras de barras
    for c in np.linspace(-.34, .34, 9):
        cil(m, x(1.86, .42, c * .75), x(2.2 - abs(c) * .55, .04, c), .03, "c_pintura", ROJO, 6)
    for a, b, w in ((1.86, .42, .27), (2.14, .07, .34)):
        cil(m, x(a, b, -w), x(a - .0, b, w), .04, "c_pintura", ROJO, 8)
    cil(m, x(1.72, 1.0, 0), x(1.80, 1.0, 0), .13, "c_pintura", "#1b1b1b", 14)        # faro
    cil(m, x(1.80, 1.0, 0), x(1.806, 1.0, 0), .1, "tren_luz", "#fff0c0", 14)
    # ténder rojo con franjas azules y el asiento del maquinista
    for a0, a1 in ((-2.2, -.72),):
        caja(a0, a1, .36, .46, .36, AZUL)
        caja(a0 + .02, a1 - .02, .46, .86, .44, ROJO, .02)
        for b in (.50, .80):
            for s in (-1, 1):
                m.caja(f, a0 + .02, a1 - .02, b, b + .035, *sorted((s * .44, s * .447)), "c_pintura", AZUL, sin=())
                m.caja(f, a0 + .02, a1 - .02, b + .036, b + .048, *sorted((s * .44, s * .446)), "c_pintura", AMA, sin=())
        caja(a0 - .01, a1 + .01, .86, .89, .46, ROJO, .006)
        caja(a0 + .45, a0 + .95, .89, .96, .2, "#3b302a", .03, "c_lona")
        caja(a0 + .40, a0 + .46, .89, 1.2, .2, "#3b302a", .02, "c_lona")
        for s in (-1, 1):
            for c in (a0 + .2, a0 + .48, a1 - .48, a1 - .2):
                rueda(m, f, c, .13, s * .33, .13, 8, "#d5d7da", "#9a9ea2")
            for c in (a0 + .34, a1 - .34):
                m.caja(f, c - .24, c + .24, .13, .24, *sorted((s * .36, s * .39)), "c_pintura", "#d3d6da", sin=(), bisel=.03)
    cil(m, x(-.72, .42), x(-.58, .42), .07, "c_hierro", "#222222", 8)
    return m


ASIENTOS = []


def coche(nombre, toldo, lateral, franja, poste, asiento):
    """Coche abierto de 5 filas. Origen: centro, al nivel del carril."""
    m = pz.malla(nombre, instancias=())
    f = Marco((0, 0, 0), (1, 0))
    x = lambda a, b, c=0.0: f.p(a, b, c)
    L, W = 2.5, .575
    m.caja(f, -L, L, .26, .33, -W, W, "c_pintura", "#2b2b2e", sin=(), bisel=.01)
    for k in range(20):                                             # suelo de tablas
        m.caja(f, -L + k * .25 + .006, -L + (k + 1) * .25 - .006, .33, .345, -W + .03, W - .03, "c_madera_tabla", varia("#6b5a48", .15, azar), sin=("abajo",))
    for s in (-1, 1):
        c0, c1 = sorted((s * W, s * (W - .025)))
        m.caja(f, -L, L, .33, .74, c0, c1, "c_pintura", lateral, sin=(), bisel=.006)
        g0, g1 = sorted((s * W, s * (W + .006)))
        for b0, b1 in ((.40, .47), (.69, .725)):
            m.caja(f, -L + .02, L - .02, b0, b1, g0, g1, "c_pintura", franja, sin=())
        with m.en(0):
            for k in range(11):                                     # ventanitas pintadas
                a = -L + .3 + k * .44
                m.caja(f, a - .09, a + .09, .51, .64, g0, g1, "c_pintura", franja, sin=())
        cil(m, x(-L, .755, s * (W - .012)), x(L, .755, s * (W - .012)), .035, "c_pintura", franja, 10)
        for a in np.linspace(-L + .04, L - .04, 6):                 # postes finos del toldo
            cil(m, x(a, .33, s * (W - .04)), x(a, 1.86, s * (W - .04)), .032, "c_pintura", poste, 8)
        for a in (-1.75, -1.35, 1.35, 1.75):
            rueda(m, f, a, .13, s * .33, .13, 8, "#3a3a3c", "#8d8f92")
        for a0 in (-1.92, 1.18):
            m.caja(f, a0, a0 + .74, .13, .23, *sorted((s * .36, s * .39)), "c_pintura", "#c9ccd0", sin=(), bisel=.02)
    for e in (-L, L - .025):
        m.caja(f, e, e + .025, .33, .74, -W, W, "c_pintura", lateral, sin=(), bisel=.006)
    lugares = []
    for k in range(5):                                              # bancos mirando hacia delante
        a = -L + .42 + k * .98
        m.caja(f, a - .16, a + .17, .60, .66, -W + .05, W - .05, "c_pintura", asiento, sin=(), bisel=.02)
        m.caja(f, a - .21, a - .15, .66, 1.06, -W + .05, W - .05, "c_pintura", asiento, sin=(), bisel=.025)
        m.caja(f, a - .12, a + .08, .345, .60, -W + .07, W - .07, "c_hierro", "#26262a", sin=("abajo",))
        for s in (-1, 1):                                           # brazo en voluta
            with m.en(0):
                t = np.linspace(0, 1.6 * math.pi, 14)
                q = f.p(a + .06 + .10 * np.cos(t) * (1 - t / 8), .76 + .10 * np.sin(t) * (1 - t / 8), s * (W - .06))
                m.barras(q[:-1], q[1:], .02, "c_pintura", "#c5531f", 6)
        cil(m, x(a + .46, .80, -W + .04), x(a + .46, .80, W - .04), .035, "c_pintura", "#b01e1c", 10)
        for c in (-W + .05, W - .05):
            cil(m, x(a + .46, .345, c), x(a + .46, .80, c), .025, "c_pintura", "#b01e1c", 8)
        for y in (-.25, .25):
            lugares.append([round(float(a), 3), y, .66])
    ASIENTOS[:] = lugares
    perfil = [(.64, 0), (.64, .03), (.45, .09), (0, .12), (-.45, .09), (-.64, .03), (-.64, 0), (.64, 0)]
    m.barrido(f.p([-L - .08, L + .08], 1.86, 0), f.k, perfil, "c_pintura", toldo, suave=50)
    with m.en(0, 1):
        for s in (-1, 1):                                           # faldón ondulado
            for k in range(24):
                a0 = -L - .08 + k * (2 * L + .16) / 24
                a1 = a0 + (2 * L + .16) / 24
                t = np.linspace(0, 1, 6)
                sube = 1.86 - .045 - .05 * np.sin(np.pi * t)
                q = np.stack([f.p(a0 + (a1 - a0) * t[:-1], sube[:-1], s * .642), f.p(a0 + (a1 - a0) * t[1:], sube[1:], s * .642),
                              f.p(a0 + (a1 - a0) * t[1:], 1.862, s * .642), f.p(a0 + (a1 - a0) * t[:-1], 1.862, s * .642)], 1)
                m.cuad(q, "c_pintura", toldo)
                m.cuad(q[:, ::-1], "c_pintura", toldo)
    cil(m, x(L, .30), x(L + .2, .30), .06, "c_hierro", "#222222", 8)
    return m


# ------------------------------------------------------------------ Southern Pacific 982
# en 1981, al sureste del lago, junto a la entrada del zoo, mirando al oeste (aérea de 1981 y PBworks); en 1982 pasó a la orilla este
L982 = np.array([[54.6, -561.6], [81.2, -567.0]])                       # morro y cola
C982 = L982.mean(0)
D982 = (L982[0] - L982[1]) / np.linalg.norm(L982[0] - L982[1])          # el morro mira al oeste
Z982 = float(cota(*C982)) + .42                                          # carril sobre solera y traviesas


def loco982():
    """2-10-2 de Baldwin (1919), clase F-1, con ténder. Proporciones medidas en la foto de P. Hester (Cite, 1983) con la rueda motriz de 63,5 pulgadas como escala."""
    m = pz.malla("locomotora_982")
    f = Marco((*C982, Z982), D982)                       # a: hacia el morro; c: hacia el lago
    x = lambda u, h, c=0.0: f.p(13.25 - u, h, c)         # u: metros desde la punta del quitapiedras
    NE, NE2, PL, BL = "#141416", "#1d1d20", "#a9abab", "#d8d8d2"

    def caja(u0, u1, h0, h1, w, col=NE, bis=.02, slot="c_pintura"):
        m.caja(f, 13.25 - u1, 13.25 - u0, h0, h1, -w, w, slot, col, sin=(), bisel=bis)

    def lado(u0, u1, h0, h1, c0, c1, col=NE, slot="c_pintura"):
        for s in (-1, 1):
            m.caja(f, 13.25 - u1, 13.25 - u0, h0, h1, *sorted((s * c0, s * c1)), slot, col, sin=(), bisel=.012)

    def remaches(u0, u1, h, c, paso=.14):
        with m.en(0):
            for s in (-1, 1):
                for u in np.arange(u0, u1, paso):
                    cil(m, x(u, h, s * c), x(u, h, s * (c + .012)), .028, "c_pintura", NE2, 6)

    # caldera y caja de humos
    cil(m, x(3.7, 3.18), x(9.2, 3.18), 1.96, "c_pintura", NE, 40)
    cil(m, x(9.2, 3.2), x(13.3, 3.2), 2.14, "c_pintura", NE, 40)
    for u in (3.75, 5.6, 7.4, 9.2, 11.2, 13.1):
        cil(m, x(u, 3.18 if u < 9.2 else 3.2), x(u + .07, 3.18 if u < 9.2 else 3.2), 1.99 if u < 9.2 else 2.17, "c_pintura", NE2, 40)
    cil(m, x(1.75, 3.18), x(3.7, 3.18), 1.9, "c_pintura", PL, 40)
    cil(m, x(1.62, 3.18), x(1.75, 3.18), 1.62, "c_pintura", PL, 40)
    cil(m, x(1.52, 3.18), x(1.62, 3.18), .95, "c_pintura", PL, 32)
    with m.en(0):
        for k in range(24):
            g = 2 * math.pi * k / 24
            cil(m, x(1.6, 3.18 + .7 * math.sin(g), .7 * math.cos(g)), x(1.57, 3.18 + .7 * math.sin(g), .7 * math.cos(g)), .05, "c_pintura", PL, 8)
    cil(m, x(1.52, 4.0), x(1.3, 4.0), .42, "c_pintura", NE, 20)                  # faro
    cil(m, x(1.3, 4.0), x(1.285, 4.0), .34, "c_acero", "#e8e4d4", 20)
    rot = Marco(x(1.29, 3.0, 0), -f.n[:2])
    rot = Marco(x(1.5, 0), np.array([-D982[1], D982[0]]))
    rotulo(m, rot, -.33, .33, 2.62, 2.89, .002, "n982")
    # chimenea, arenero, domo, campana y silbato
    m.torno(x(2.6, 0), [(.36, 4.05), (.3, 4.2), (.29, 4.55), (.35, 4.58), (.35, 4.66), (.27, 4.67)], "c_pintura", PL, 24)
    m.torno(x(2.6, 0), [(.001, 4.62), (.27, 4.63)], "c_negro", "#050505", 24)
    for u, r_, alto in ((5.4, .55, .42), (8.6, .6, .46), (11.0, .42, .3)):
        m.torno(x(u, 0), [(r_, 3.95), (r_, 4.1 + alto * .4), (r_ * .85, 4.1 + alto * .8), (r_ * .45, 4.1 + alto), (.001, 4.12 + alto)], "c_pintura", NE, 24)
    m.torno(x(4.3, 0), [(.19, 4.28), (.17, 4.34), (.12, 4.46), (.001, 4.5)], "c_bronce", None, 14)
    for s in (-1, 1):
        cil(m, x(4.3, 4.1, s * .22), x(4.3, 4.46, s * .2), .05, "c_hierro", "#161616", 6)
    cil(m, x(9.6, 4.2), x(9.6, 4.55), .09, "c_bronce", None, 10)
    # pasarelas con canto blanco, barandilla de la caldera, bombas y depósitos
    lado(1.9, 8.9, 2.34, 2.40, .9, 1.55)
    lado(8.9, 13.3, 2.60, 2.66, .95, 1.58)
    lado(1.9, 8.9, 2.335, 2.375, 1.55, 1.57, BL)
    lado(8.9, 13.3, 2.595, 2.635, 1.58, 1.60, BL)
    for s in (-1, 1):
        cil(m, x(2.0, 3.75, s * 1.18), x(13.3, 3.75, s * 1.18), .045, "c_acero", "#77797a", 8)
        for u in np.arange(2.2, 13.3, 1.85):
            cil(m, x(u, 3.62, s * .93), x(u, 3.75, s * 1.18), .035, "c_hierro", "#161616", 6)
        cil(m, x(4.6, 2.72, s * 1.2), x(8.4, 2.72, s * 1.2), .5, "c_pintura", NE2, 20)
        for u in (4.9, 6.5, 8.1):
            cil(m, x(u, 2.72, s * 1.2), x(u + .09, 2.72, s * 1.2), .53, "c_pintura", NE, 20)
        for u, h in ((3.1, 2.45), (3.55, 2.45)):
            cil(m, x(u, h, s * 1.25), x(u, h + .75, s * 1.25), .34, "c_pintura", NE2, 14)
            for k in np.arange(h + .1, h + .7, .09):
                cil(m, x(u, k, s * 1.25), x(u, k + .03, s * 1.25), .38, "c_pintura", NE, 14)
        cil(m, x(2.1, 3.05, s * 1.05), x(9.0, 2.95, s * 1.12), .1, "c_pintura", NE2, 8)
        cil(m, x(3.0, 3.9, s * .7), x(11.5, 3.85, s * .85), .07, "c_pintura", NE2, 8)
    # bastidor, cilindros, mecanismo y ruedas
    caja(.9, 13.3, 1.45, 1.95, .55)
    caja(.75, .98, 1.0, 1.5, 1.55)                                          # traviesa delantera
    lado(.74, .76, 1.05, 1.45, 1.35, 1.48, "#8c1f1a")
    for k, c in enumerate(np.linspace(-1.5, 1.5, 15)):                        # quitapiedras
        cil(m, x(.8, 1.0, c * .92), x(.04 + abs(c) * .42, .12, c), .055, "c_pintura", NE, 6)
    for u, h, w in ((.1, .14, 1.45), (.8, 1.0, 1.4)):
        cil(m, x(u, h, -w), x(u, h, w), .09, "c_pintura", NE, 8)
    for s in (-1, 1):
        cil(m, x(1.75, 1.15, s * 1.33), x(3.05, 1.15, s * 1.33), .98, "c_pintura", NE, 24)
        for u in (1.73, 3.05):
            cil(m, x(u, 1.15, s * 1.33), x(u + .06, 1.15, s * 1.33), 1.04, "c_pintura", NE2, 24)
        caja_v = lambda: None
        lado(1.9, 2.9, 1.55, 2.05, .9, 1.55)
        for u in (4.1, 5.75, 7.4, 9.05, 10.7):
            rueda(m, f, 13.25 - u, .81, s * .755, .81, 16, NE, BL, .07)
            with m.en(0, 1):
                t = np.linspace(math.radians(200), math.radians(340), 12)
                q = f.p(13.25 - u + .48 * np.cos(t), .81 + .48 * np.sin(t), s * .755)
                m.barras(q[:-1], q[1:], .34, "c_pintura", NE2, 4)          # contrapeso
                for g_ in range(16):
                    g_ = 2 * math.pi * g_ / 16
                    cil(m, f.p(13.25 - u, .81, s * .735), f.p(13.25 - u + .76 * math.cos(g_), .81 + .76 * math.sin(g_), s * .735), .065, "c_pintura", "#242427", 6)
            cil(m, x(u, .62, s * .84), x(u, .62, s * .99), .17, "c_acero", "#9b9d9e", 14)
        m.caja(f, 13.25 - 10.75, 13.25 - 4.05, .57, .69, *sorted((s * .93, s * .99)), "c_acero", "#a5a7a6", sin=(), bisel=.015)
        cil(m, x(7.4, .66, s * 1.06), x(3.3, 1.12, s * 1.3), .11, "c_acero", "#a5a7a6", 10)
        cil(m, x(3.3, 1.15, s * 1.33), x(3.05, 1.15, s * 1.33), .14, "c_acero", "#b4b6b5", 10)
        caja_u = (3.2, 4.6)
        cil(m, x(caja_u[0], 1.45, s * 1.3), x(caja_u[1], 1.45, s * 1.3), .07, "c_acero", "#8e9090", 8)
        cil(m, x(6.6, 1.95, s * 1.15), x(7.4, .66, s * 1.1), .09, "c_acero", "#8e9090", 8)
        cil(m, x(4.4, 1.7, s * 1.15), x(9.0, 1.9, s * 1.15), .07, "c_acero", "#8e9090", 8)
        rueda(m, f, 13.25 - 1.55, .42, s * .755, .42, 10, NE, NE2, .06)
        rueda(m, f, 13.25 - 13.6, .55, s * .755, .55, 12, NE, BL, .06)
    for u in (4.9, 6.6, 8.2, 9.9, 13.6, 1.55):
        cil(m, x(u, .81 if 4 < u < 11 else .5, -.75), x(u, .81 if 4 < u < 11 else .5, .75), .14, "c_hierro", "#161616", 8)
    remaches(3.8, 13.2, 1.88, .55)
    lado(3.3, 11.6, .55, 1.5, .36, .44, "#0e0e10")                          # largueros del bastidor tras las ruedas
    for u in (4.9, 6.6, 8.2, 9.9):
        caja(u - .2, u + .2, .5, 1.45, .36, "#0e0e10")
    caja(11.6, 15.6, .95, 1.8, 1.05, NE, .15)                               # caja de fuegos y cenicero
    caja(1.9, 3.4, 1.9, 2.3, .7, NE, .1)                                    # asiento de la caja de humos
    # cabina
    for s in (-1, 1):
        g = Marco(x(14.5, 0, s * 1.6), f.u[:2] * s)
        h = [Hueco(-.58, 3.05, .62, .82, prof=.08), Hueco(.2, 3.05, .62, .82, prof=.08)]
        m.muro(g, -1.3, 1.3, 1.85, 4.2, h, "c_pintura", NE)
        for hh in h:
            m.recercado(g, hh, ancho=.06, vuelo=.035, slot="c_pintura", color=NE2, cerrado=True)
        rotulo(m, g, -.52, .42, 2.42, 2.82, .006, "n982")
    caja(13.2, 13.28, 1.85, 4.2, 1.6)
    caja(13.3, 15.8, 1.75, 1.9, 1.5)
    m.barrido(f.p([13.25 - 16.3, 13.25 - 13.1], 4.18, 0), f.k, [(1.7, 0), (1.7, .07), (1.15, .27), (0, .36), (-1.15, .27), (-1.7, .07), (-1.7, 0), (1.7, 0)], "c_pintura", NE, suave=45)
    caja(13.3, 13.34, 2.0, 3.9, 1.0, "#050505")
    # ténder
    caja(16.55, 26.3, 1.25, 1.55, 1.45)
    caja(16.65, 26.2, 1.55, 3.35, 1.52, NE, .12)
    caja(19.4, 26.2, 3.35, 3.62, 1.3, NE, .1)
    caja(16.7, 19.3, 3.35, 3.75, 1.45, NE2, .1)
    caja(17.0, 19.0, 3.72, 3.95, 1.1, "#0b0b0b", .08)
    lado(16.66, 26.2, 2.92, 2.97, 1.52, 1.545, NE2)
    remaches(16.75, 26.1, 1.68, 1.52, .12)
    remaches(16.75, 26.1, 3.22, 1.52, .12)
    for s in (-1, 1):
        g = Marco(x(21.4, 0, s * 1.522), f.u[:2] * s)
        rotulo(m, g, -3.1, 3.1, 1.95, 2.55, .004, "sp")
        for centro in (18.45, 24.3):                                    # carretones de tres ejes
            for u in (centro - 1.05, centro, centro + 1.05):
                rueda(m, f, 13.25 - u, .46, s * .755, .46, 10, NE, BL, .06)
            lado_ = None
            m.caja(f, 13.25 - centro - 1.45, 13.25 - centro + 1.45, .48, .78, *sorted((s * .86, s * .98)), "c_pintura", NE, sin=(), bisel=.05)
            for u in (centro - .52, centro + .52):
                cil(m, x(u, .35, s * .9), x(u, .9, s * .9), .24, "c_hierro", "#161616", 10)
    for u in (17.4, 18.45, 19.5, 23.25, 24.3, 25.35):
        cil(m, x(u, .46, -.75), x(u, .46, .75), .12, "c_hierro", "#161616", 8)
    for c in (-.9, .9):                                                  # escala trasera y topes
        cil(m, x(26.25, 1.4, c - .18), x(26.25, 3.4, c - .18), .04, "c_hierro", "#1a1a1a", 6)
        cil(m, x(26.25, 1.4, c + .18), x(26.25, 3.4, c + .18), .04, "c_hierro", "#1a1a1a", 6)
        for h in np.arange(1.6, 3.4, .28):
            cil(m, x(26.26, h, c - .18), x(26.26, h, c + .18), .03, "c_hierro", "#1a1a1a", 6)
    cil(m, x(26.3, 1.1), x(26.7, 1.1), .18, "c_hierro", "#181818", 10)
    # escalera a la cabina por el lado del lago, con pasamanos
    suelo = -.42
    n = 9
    for k in range(n):
        h = suelo + (1.9 - suelo) * (k + 1) / n
        c = 3.45 - (3.45 - 1.62) * (k + 1) / n
        m.caja(f, 13.25 - 16.3, 13.25 - 15.45, h - .035, h, c, c + .25, "c_hierro", "#222224", sin=())
    for u in (15.45, 16.3):
        cil(m, x(u, suelo, 3.6), x(u, 1.85, 1.72), .07, "c_pintura", NE, 8)
        cil(m, x(u, suelo + 1.0, 3.6), x(u, 2.85, 1.72), .04, "c_pintura", "#55575a", 8)
        for t in (0, .5, 1):
            cil(m, x(u, suelo + (1.85 - suelo) * t, 3.6 - 1.88 * t), x(u, suelo + 1.0 + (1.85 - suelo) * t, 3.6 - 1.88 * t), .035, "c_pintura", "#55575a", 6)
    return m


def valla982():
    """Solera, vía de ancho normal y alambrada de malla (la verja de hierro negra es de 1982-1985)."""
    m = pz.malla("valla_982")
    f = Marco((*C982, Z982), D982)
    z = -.42                                             # suelo, respecto al carril
    for k in range(10):
        m.caja(f, -15.0 + k * 3.0 + .008, -15.0 + (k + 1) * 3.0 - .008, z - .25, z + .05, -3.9, 3.9, "c_hormigon", varia("#aaa59a", .06, azar), sin=("abajo",), bisel=.01)
    for a in np.arange(-13.8, 13.81, .62):
        m.caja(f, a - .12, a + .12, z + .05, -.19, -1.3, 1.3, "c_madera", varia("#3f322a", .2, azar), sin=("abajo",), bisel=.015)
    for s in (-1, 1):
        for d in (.755,):
            m.barrido(f.p([-13.9, 13.9], 0, s * d), f.k, [(.065, -.19), (.065, -.15), (.015, -.13), (.015, -.05), (.036, -.035), (.036, 0), (-.036, 0), (-.036, -.035), (-.015, -.05), (-.015, -.13), (-.065, -.15), (-.065, -.19), (.065, -.19)], "c_acero", "#5b4a40")
    lados = [((-14.6, -3.5), (14.6, -3.5)), ((14.6, -3.5), (14.6, 3.5)), ((14.6, 3.5), (-14.6, 3.5)), ((-14.6, 3.5), (-14.6, -3.5))]
    for (a0, c0), (a1, c1) in lados:
        L = math.hypot(a1 - a0, c1 - c0)
        g = Marco.entre(f.p(a0, 0, c0), f.p(a1, 0, c1), Z982)
        m.verja(g, 0, L, z + .05, 1.8, paso=L, barra=.02, slot="c_acero", color="#8d918f", puntas=False, postes=2.6, travesanos=(.99,))
        T = .5657                                        # baldosa de la malla del zoo: rombos de 5 cm, alambre de 3,5 mm
        m.cuad([g.p([0, L, L, 0], [z + .08, z + .08, z + 1.83, z + 1.83])], "tren_torsion", "#ffffff",
               UV=[[[0, 0], [L / T, 0], [L / T, 1.75 / T], [0, 1.75 / T]]])
    return m


# ------------------------------------------------------------------ todo
def main():
    CADA = 100
    cortes = list(range(0, N, int(CADA / PASO)))
    if N - cortes[-1] < 30:
        cortes.pop()
    cortes.append(N)
    for k, (a, b) in enumerate(zip(cortes[:-1], cortes[1:])):
        via(f"via_{k:02d}", a, b)
    via_apartada()
    pasos()
    puente()
    tunel()
    senales()
    estacion()
    locomotora()
    coche("tren_coche", "#2a9aa6", "#e8e6de", "#22479a", "#e8e6de", "#44484e")
    asientos = list(ASIENTOS)
    coche("tren_coche_amarillo", "#b32a20", "#e3b220", "#b32a20", "#c8402a", "#8a8c8e")
    coche("tren_coche_rojo", "#a81d1a", "#24357f", "#d8d4c8", "#e8e6de", "#8a8c8e")
    loco982()
    valla982()

    estacion_s = 0.0
    dudosos = []
    for t in DAT["tramos"]:
        if not t["seguro"]:
            dudosos.append({"id": t["id"], "s0": round(cerca(*t["xy"][0]) * PASO, 1), "s1": round(cerca(*t["xy"][-1]) * PASO, 1)})
    rec = {"cerrado": True, "puntos": [[round(float(v), 3) for v in p] for p in P], "longitud_m": round(float(LARGO), 1), "paso_m": round(float(PASO), 4),
           "paradas": [{"nombre": "Estación", "s": estacion_s}], "coches": 6, "separacion_m": 5.35, "separacion_locomotora_m": 4.95, "velocidad_ms": 3.0,
           "malla_locomotora": "tren_locomotora", "mallas_coches": ["tren_coche", "tren_coche_amarillo", "tren_coche_rojo"],
           "asientos": asientos, "asiento_maquinista": [-1.5, 0, .96],
           "puente": {"s0": round(PUENTE[0] * PASO, 1), "s1": round(PUENTE[1] * PASO, 1)}, "tunel": {"s0": round(TUNEL[0] * PASO, 1), "s1": round(TUNEL[1] * PASO, 1)},
           "tramos_dudosos": dudosos}
    (AQUI / "recorrido.json").write_text(json.dumps(rec, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # comprobaciones del trazado
    d = np.roll(P[:, :2], -1, 0) - P[:, :2]
    giro = np.abs(np.angle(np.exp(1j * np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))))))
    pend = np.abs(np.diff(P[:, 2])) / PASO
    print(f"recorrido {LARGO:.1f} m, {N} puntos; radio mínimo {PASO / giro.max():.1f} m; pendiente máxima {pend.max() * 100:.1f} %")
    print("puente s", PUENTE, "puntos en el agua fuera del puente:", [(round(float(P[i, 0])), round(float(P[i, 1]))) for i in MOJADOS])
    A = np.array(json.loads((R / "datos/arboles_1995.json").read_text(encoding="utf-8"))["arboles"])
    malos = []
    for a in A:
        dd = np.hypot(P[:, 0] - a[0], P[:, 1] - a[1])
        if dd.min() < .9:
            malos.append([float(a[0]), float(a[1]), round(float(dd.min()), 2), round(float(dd.argmin() * PASO))])
    en982 = []
    g = Marco((*C982, 0), D982)
    for a in A:
        q = g.local([a[0], a[1], 0])
        if abs(q[0]) < 14.6 and abs(q[2]) < 3.5:
            en982.append([float(a[0]), float(a[1])])
    (AQUI / "arboles_que_estorban.json").write_text(json.dumps({"columnas": ["x", "y", "distancia_al_eje", "s"], "via": malos, "locomotora_982": en982}), encoding="utf-8")
    print(f"árboles a menos de 0,9 m del eje: {len(malos)}; dentro de la verja de la 982: {len(en982)}")

    moviles = [m.nombre for m in pz.mallas if m.nombre.startswith("tren_")]
    pedidas = sys.argv[1:] or [m.nombre for m in pz.mallas]
    fijas = [n for n in pedidas if n not in moviles]
    if fijas:
        pz.guardar(solo=fijas, suelo=False, rayos=20, dist=1.5)
    # las móviles, sin oclusión: sus paños grandes tienen las esquinas metidas en otras piezas y saldrían negros
    if [n for n in pedidas if n in moviles]:
        pz.guardar(solo=[n for n in pedidas if n in moviles], oclusion=False)


main()
