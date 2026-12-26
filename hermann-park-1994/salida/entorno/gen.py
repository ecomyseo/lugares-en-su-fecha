"""Lo construido alrededor de Hermann Park a finales de 1994: puentes del Brays Bayou, golf, torres y barrios.

    python -X utf8 salida/entorno/gen.py

Huellas: OpenStreetMap de hoy (solo para situar) confirmadas con el lidar de 2001 y la ortofoto de enero de 1995; lo que el lidar ve y OSM no,
se calca del lidar. Alturas: superficie_2001 menos terreno. Deja además `edificios.json` (huellas usadas) para comprobarlas en planta.
"""
import json
import math
import os
import struct
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

R = Path("D:/dev/hermann-park-1994")
sys.path.insert(0, str(R / "blender"))
sys.path.insert(0, str(R / "tools"))
from kit import Marco, Pieza, geo, triangular  # noqa: E402
from cota import cota  # noqa: E402

SAL = Path(os.environ.get("ENTORNO_SAL") or R / "salida/entorno")
TEX = SAL / "tex"
TEX.mkdir(parents=True, exist_ok=True)
for viejo in SAL.glob("*.glb"):
    viejo.unlink()
rng = np.random.default_rng(1994)
pz = Pieza("entorno")
pz.dir = SAL


def leer(f):
    return json.loads((R / f).read_text(encoding="utf-8"))


INV = {e["id"]: e for e in leer("datos/inventario.json")["elementos"]}


# ====================================================================== texturas propias
def ruido(n, escala, amp):
    g = rng.random((escala, escala)).astype(np.float32)
    return (cv2.resize(np.tile(g, (3, 3)), (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n] - .5) * amp


def guarda(nombre, color, alto, rug, mw, mh, fuerza=2.0):
    """color (n,n,3) 0..255, alto en 0..1 (para la normal), rug 0..1. Un módulo de mw x mh metros."""
    n = color.shape[0]
    gx = (np.roll(alto, -1, 1) - np.roll(alto, 1, 1)) * fuerza
    gy = (np.roll(alto, 1, 0) - np.roll(alto, -1, 0)) * fuerza          # normal OpenGL: +Y hacia arriba
    N = np.dstack([-gx, -gy, np.ones_like(gx)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    Image.fromarray(np.clip(color, 0, 255).astype(np.uint8)).save(TEX / f"{nombre}.png")
    Image.fromarray(((N * .5 + .5) * 255).astype(np.uint8)).save(TEX / f"{nombre}_n.png")
    Image.fromarray((np.clip(rug, 0, 1) * 255).astype(np.uint8), "L").save(TEX / f"{nombre}_r.png")
    pz.material(f"entorno_{nombre}", tipo="opaco", color=f"tex/{nombre}.png", normal=f"tex/{nombre}_n.png", rugosidad=f"tex/{nombre}_r.png",
                color_vertice=True, lado_m=float(mw), media=[1, 1, 1])
    MODULO[nombre] = (mw, mh)


MODULO = {}


def fachada(nombre, muro, huecos, mw, mh, vidrio=(58, 68, 76), marco=(222, 220, 212), lineas=(), n=512, grano=14, partes=2):
    """huecos: [(x0, x1, y0, y1)] en fracciones del módulo (y desde el suelo del piso). lineas: [(y0, y1, color, relieve)] bandas corridas."""
    col = np.ones((n, n, 3), np.float32) * muro
    col += (ruido(n, 64, grano) + ruido(n, 8, grano * .6))[..., None]
    alto = .5 + ruido(n, 96, .04)
    rug = np.full((n, n), .85, np.float32)
    for y0, y1, c, rel in lineas:
        a, b = int((1 - y1) * n), int((1 - y0) * n)
        col[a:b] = np.array(c, np.float32) + ruido(n, 64, grano)[a:b, :, None]
        alto[a:b] = .5 + rel
    for x0, x1, y0, y1 in huecos:
        i0, i1, j0, j1 = int(x0 * n), int(x1 * n), int((1 - y1) * n), int((1 - y0) * n)
        m = max(2, n // 128)
        col[j0 - m:j1 + m, i0 - m:i1 + m] = marco
        alto[j0 - m:j1 + m, i0 - m:i1 + m] = .56
        g = np.linspace(1.25, .75, j1 - j0)[:, None, None]                # cielo reflejado arriba
        col[j0:j1, i0:i1] = np.array(vidrio, np.float32) * g
        alto[j0:j1, i0:i1] = .30
        rug[j0:j1, i0:i1] = .12
        for k in range(1, partes):
            x = i0 + (i1 - i0) * k // partes
            col[j0:j1, x - 1:x + 1] = marco
            alto[j0:j1, x - 1:x + 1] = .45
    guarda(nombre, col, cv2.GaussianBlur(alto.astype(np.float32), (0, 0), 1), rug, mw, mh, 6.0)


def cubierta(nombre, base, lado, hiladas=0, n=512, grano=40):
    col = np.ones((n, n, 3), np.float32) * base + (ruido(n, 256, grano) + ruido(n, 12, grano * .5))[..., None]
    alto = .5 + ruido(n, 160, .12)
    if hiladas:
        v = (np.arange(n) * hiladas / n) % 1
        col *= (1 - .28 * (v > .86))[:, None, None]
        alto += (v * .12)[:, None]
    guarda(nombre, col, alto.astype(np.float32), np.full((n, n), .9), lado, lado, 3.0)


fachada("casa", (214, 208, 196), [(.10, .36, .30, .76), (.62, .88, .30, .76)], 4.0, 3.0, lineas=[(0, .09, (150, 140, 128), .06)])
fachada("bloque", (208, 198, 180), [(.18, .82, .30, .78)], 3.4, 3.4, lineas=[(.93, 1.0, (222, 214, 198), .08)], partes=3)
fachada("oficina", (196, 190, 178), [(.02, .98, .36, .86)], 6.0, 3.8, vidrio=(56, 68, 80), marco=(120, 120, 118), partes=5)
# Warwick Towers: hormigón blanco, huecos verticales por parejas (foto Commons TMC1.JPG)
fachada("warwick", (226, 221, 209), [(.10, .40, .22, .84), (.56, .86, .22, .84)], 4.2, 3.3, vidrio=(62, 70, 78), marco=(190, 188, 180), lineas=[(0, .06, (206, 201, 190), -.04)])
# Hotel Warwick: ladrillo rojo con ventanas de recercado claro (foto Commons «Hotel ZaZa Houston Museum District 01»)
fachada("hotel", (168, 92, 72), [(.28, .72, .26, .76)], 3.0, 3.4, marco=(228, 217, 196), grano=26)
# The Parklane: sin foto; bandas de balcón claras (supuesto)
fachada("parklane", (206, 194, 172), [(.04, .96, .30, .88)], 3.6, 3.1, vidrio=(62, 66, 70), marco=(120, 112, 100), lineas=[(0, .14, (222, 212, 192), .12)], partes=4)
# Scurlock y Smith: prefabricado claro con huecos apaisados cortos (fotos Commons TMC2.JPG, MethodistHospitalHoustonTX.JPG)
fachada("metodista", (220, 213, 197), [(.14, .86, .40, .76)], 3.0, 3.8, vidrio=(46, 52, 60), marco=(170, 164, 150), partes=1)
# O'Quinn (St. Luke's): muro cortina de vidrio espejo con retícula (foto Commons «The O'Quinn Medical Tower»)
fachada("vidrio", (150, 168, 186), [(.03, .97, .04, .72), (.03, .97, .76, .97)], 3.0, 3.9, vidrio=(112, 140, 172), marco=(196, 202, 208), grano=4, partes=2)
f = pz.propios["entorno_vidrio"]
Image.fromarray(np.full((64, 64), 26, np.uint8), "L").save(TEX / "vidrio_r.png")
fachada("club", (222, 208, 176), [(.30, .70, .18, .66)], 3.2, 4.0, vidrio=(50, 52, 50), marco=(112, 78, 52), lineas=[(0, .07, (170, 150, 122), .06)], partes=3)
cubierta("teja", (176, 170, 164), 3.0, hiladas=14)
cubierta("azotea", (172, 170, 164), 6.0)
cubierta("asfalto", (92, 92, 90), 4.0, grano=34)
cubierta("hormigon", (184, 180, 170), 3.0, grano=16)


# ====================================================================== geometría común
def ccw(p):
    p = np.asarray(p, float)
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    return p if geo.area(p) > 0 else p[::-1]


def muros(m, p, z0, z1, mat, color=None, enteros=True):
    """Muros de un polígono (antihorario) con la textura cuadrada a módulos enteros."""
    mw, mh = MODULO.get(mat.replace("entorno_", ""), (3.0, 3.0))
    pisos = max(1, round((z1 - z0) / mh)) if enteros else (z1 - z0) / mh
    P, U = [], []
    for a, b in zip(p, np.roll(p, -1, 0)):
        L = float(np.hypot(*(b - a)))
        if L < .012:
            continue
        k = max(1, round(L / mw)) if (enteros and L > mw * .6) else L / mw
        q = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
        uv = [(0, 0), (k, 0), (k, -pisos), (0, -pisos)]
        for t in ((0, 1, 2), (0, 2, 3)):
            P.append([q[i] for i in t])
            U.append([uv[i] for i in t])
    m.tri(P, mat, color, UV=U)


def losa(m, p, z, mat, color=None, abajo=False):
    tri = triangular(p)
    P = np.array([[(*p[i], z) for i in t] for t in tri])
    if abajo:
        P = P[:, ::-1]
    m.tri(P, mat, color)


def extruye(m, p, z0, z1, mat, color=None, techo="entorno_azotea", color_techo=None, peto=0.0):
    muros(m, p, z0, z1, mat, color)
    if peto:
        with m.en(0):
            muros(m, p, z1, z1 + peto, "entorno_hormigon", color)
            d = np.roll(p, -1, 0) - p
            n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(*d.T), 1e-6)[:, None]         # hacia dentro (polígono antihorario)
            v = n + np.roll(n, 1, 0)
            q = p + v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), .5) * .25
            muros(m, q[::-1], z1, z1 + peto, "entorno_hormigon", color)
    losa(m, p, z1, techo, color_techo)


def cuatro_aguas(m, c, ex, ey, a, b, z, alto, color):
    """Cubierta a cuatro aguas sobre un rectángulo de semiejes a >= b orientado por ex, ey; vuelo de 0,4 m."""
    a, b = a + .4, b + .4
    P = lambda s, t, h: (*(c + ex * s + ey * t), z + h)
    e = [P(-a, -b, 0), P(a, -b, 0), P(a, b, 0), P(-a, b, 0)]
    r0, r1 = P(-(a - b), 0, alto), P(a - b, 0, alto)
    tris = [[e[0], e[1], r1], [e[0], r1, r0], [e[2], e[3], r0], [e[2], r0, r1], [e[1], e[2], r1], [e[3], e[0], r0]]
    m.tri(tris, "entorno_teja", color)


def rect_minimo(p):
    (cx, cy), (w, h), ang = cv2.minAreaRect(p.astype(np.float32))
    g = math.radians(ang)
    ex, ey = np.array([math.cos(g), math.sin(g)]), np.array([-math.sin(g), math.cos(g)])
    a, b = w / 2, h / 2
    if b > a:
        a, b, ex, ey = b, a, ey, -ex
    return np.array([cx, cy]), ex, ey, a, b


def caja_o(c, ex, ey, a, b):
    return np.array([c - ex * a - ey * b, c + ex * a - ey * b, c + ex * a + ey * b, c - ex * a + ey * b])


def caja(m, p, z0, z1, mat, color=None, tapa_abajo=False):
    p = ccw(p)
    muros(m, p, z0, z1, mat, color, enteros=False)
    losa(m, p, z1, mat, color)
    if tapa_abajo:
        losa(m, p, z0, mat, color, abajo=True)


# ====================================================================== datos de alturas
terr = cv2.imread(str(R / "datos/base/terreno.tif"), cv2.IMREAD_UNCHANGED)
H = np.clip(cv2.imread(str(R / "datos/base/superficie_2001.tif"), cv2.IMREAD_UNCHANGED) - terr, 0, 130)
H = cv2.morphologyEx(H, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))           # el ráster de superficie viene a puntos alternos: sin esto media huella lee suelo
orto = cv2.imread(str(R / "datos/base/orto_1995.png")).astype(np.int16)
ROJO = (orto[..., 2] - orto[..., 1]) > 18                                    # vegetación en el infrarrojo
HH, WW = H.shape


def a_px(p):
    return np.c_[p[:, 0] + 1068, 600 - p[:, 1]] - .5


def mascara(p):
    q = a_px(np.asarray(p, float))
    x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0)
    x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 1, (WW, HH))
    if x1 <= x0 or y1 <= y0:
        return None
    k = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.fillPoly(k, [np.round((q - [x0, y0]) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
    return (slice(y0, y1), slice(x0, x1)), k > 0, (x0, y0)


SUELO = np.load(R / "datos/suelo/altura.npz")
CAJA = (float(SUELO["x0"]), float(SUELO["x0"]) + SUELO["z"].shape[1] * float(SUELO["res"]), float(SUELO["y1"]) - SUELO["z"].shape[0] * float(SUELO["res"]), float(SUELO["y1"]))


def suelo_z(q):
    """La cota del suelo hecho; fuera de su malla (cota() repite el borde), el terreno del lidar."""
    dentro = (q[:, 0] > CAJA[0]) & (q[:, 0] < CAJA[1]) & (q[:, 1] > CAJA[2]) & (q[:, 1] < CAJA[3])
    px = a_px(q)
    lejos = terr[np.clip(np.round(px[:, 1]).astype(int), 0, HH - 1), np.clip(np.round(px[:, 0]).astype(int), 0, WW - 1)]
    return np.where(dentro, cota(q[:, 0], q[:, 1]), lejos)


def suelo_de(p):
    q = np.vstack([p + (np.roll(p, -1, 0) - p) * t for t in np.linspace(0, 1, 8)[:-1]])
    z = suelo_z(q)
    return float(z.min()) - .4, float(np.median(z))


def contornos(mask, origen, eps=1.1, minimo=40):
    """Polígonos (metros) de una máscara de lidar, a escala x4 para no perder el borde."""
    g = cv2.resize(mask.astype(np.float32), None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
    cs, _ = cv2.findContours((g > .5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in cs:
        a = cv2.approxPolyDP(c, eps * 4, True)[:, 0].astype(float)
        if len(a) >= 3 and cv2.contourArea(a.astype(np.float32)) > minimo * 16:
            a = (a + .5) / 4 - .5
            yield ccw(np.c_[a[:, 0] + origen[0] + .5 - 1068, 600 - (a[:, 1] + origen[1] + .5)])


# ---- lo que ya modelan otras piezas, para no duplicarlo
def ocupado_por_otras():
    oc = np.zeros((HH, WW), np.uint8)
    for pieza in ("museo", "zoo", "teatro", "monumentos", "tren", "lago"):
        d = R / "salida" / pieza
        inst = json.loads((d / "instancias.json").read_text(encoding="utf-8")).get("instancias", {})
        for nom, L in inst.items():
            f = d / f"{nom}.glb"
            if not f.exists() or len(L) > 3:
                continue
            b = f.read_bytes()
            n = struct.unpack_from("<I", b, 12)[0]
            j = json.loads(b[20:20 + n])
            bin_ = b[28 + n:]
            V = []
            for malla in j["meshes"]:
                for pr in malla["primitives"]:
                    ac = j["accessors"][pr["attributes"]["POSITION"]]
                    bv = j["bufferViews"][ac["bufferView"]]
                    if ac["componentType"] != 5126:
                        continue
                    o = bv.get("byteOffset", 0) + ac.get("byteOffset", 0)
                    paso = bv.get("byteStride", 12) // 4
                    a = np.frombuffer(bin_, "<f4", (ac["count"] - 1) * paso + 3, o)
                    a = a[:(len(a) // paso) * paso + 3]
                    V.append(np.stack([a[0::paso][:ac["count"]], -a[2::paso][:ac["count"]], a[1::paso][:ac["count"]]], 1))
            for i in L:
                for v in V:
                    g = math.radians(i[3])
                    x = i[0] + i[4] * (v[:, 0] * math.cos(g) - v[:, 1] * math.sin(g))
                    y = i[1] + i[4] * (v[:, 0] * math.sin(g) + v[:, 1] * math.cos(g))
                    q = np.round(a_px(np.c_[x, y])).astype(int)
                    ok = (q[:, 0] >= 0) & (q[:, 0] < WW) & (q[:, 1] >= 0) & (q[:, 1] < HH)
                    oc[q[ok, 1], q[ok, 0]] = 1
    return cv2.dilate(oc, np.ones((7, 7), np.uint8)) > 0


OCUPADO = ocupado_por_otras()
PARQUE = np.array([(-430, 300), (60, 320), (700, 0), (900, -850), (500, -1450), (0, -1450), (0, -1150), (-260, -1150), (-300, -900), (-560, -700)], float)

# ====================================================================== 1. puentes del Brays Bayou
bay = leer("datos/suelo/bayou.json")
eje_b = np.asarray(bay["eje"], float)


def longitudes(q):
    return np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]


def puente(nombre, eje, ancho_calzada, acera, vanos):
    """Tablero de hormigón con vigas, aceras, pretil con barandal y pórticos de pilas paralelos al agua."""
    m = pz.malla(nombre)
    eje = np.asarray(eje, float)
    L = longitudes(eje)
    s = np.linspace(0, L[-1], int(L[-1] / 3) + 2)
    p = np.c_[np.interp(s, L, eje[:, 0]), np.interp(s, L, eje[:, 1])]
    for _ in range(12):
        p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    iz = np.c_[-t[:, 1], t[:, 0]]
    u = s / s[-1]
    za, zb = cota(*p[0]) - .12, cota(*p[-1]) - .12                              # la calzada del suelo va 12 cm bajo la cota
    z = za + (zb - za) * u + .25 * np.sin(np.pi * u) ** 2 + .015
    b = ancho_calzada / 2
    W = b + acera + .35

    def banda(o0, h0, o1, h1, mat, color=None, i0=0):
        """Franja entre (desvío o0, altura h0) y (o1, h1); se ve por el lado izquierdo del recorrido de (o0,h0) a (o1,h1) mirando hacia atrás."""
        A = np.c_[p + iz * o0, z + h0]
        B = np.c_[p + iz * o1, z + h1]
        for i in range(len(s) - 1):
            m.cuad([[A[i], A[i + 1], B[i + 1], B[i]]], mat, color)

    banda(-b, 0, b, 0, "entorno_asfalto")                                       # calzada
    for o, c in ((-.12, "#d8b640"), (.12, "#d8b640"), (-b + .3, "#d8d8d0"), (b - .3, "#d8d8d0")):
        with m.en(0, 1):
            banda(o - .06, .008, o + .06, .008, "c_pintura", c)
    for lado in (1, -1):
        def B(o0, h0, o1, h1, mat, color=None):
            if lado > 0:
                banda(o0, h0, o1, h1, mat, color)
            else:
                banda(-o1, h1, -o0, h0, mat, color)
        B(b, .18, b + acera, .18, "entorno_hormigon")                           # acera
        B(b, 0, b, .18, "entorno_hormigon")                                     # bordillo (cara a la calzada)
        B(b + acera, .18, b + acera, .95, "entorno_hormigon", "#e6e2d6")        # pretil, cara interior
        B(b + acera, .95, W, .95, "entorno_hormigon", "#e6e2d6")
        B(W, .95, W, -.35, "entorno_hormigon", "#e6e2d6")                       # cara exterior y canto
        B(W, -.35, W - .6, -.35, "entorno_hormigon", "#b9b5a8")
        with m.en(0):
            B(b + acera + .12, 1.25, b + acera + .24, 1.25, "c_pintura", "#8d9290")
            B(b + acera + .24, 1.25, b + acera + .24, 1.15, "c_pintura", "#8d9290")
            B(b + acera + .12, 1.15, b + acera + .12, 1.25, "c_pintura", "#8d9290")
            for k in np.arange(1.0, s[-1], 2.4):
                c = np.array([np.interp(k, s, p[:, 0]), np.interp(k, s, p[:, 1])])
                tt = np.array([np.interp(k, s, t[:, 0]), np.interp(k, s, t[:, 1])])
                nn = np.array([-tt[1], tt[0]])
                zz = float(np.interp(k, s, z))
                caja(m, caja_o(c + nn * lado * (b + acera + .18), tt, nn, .05, .05), zz + .95, zz + 1.16, "c_pintura", "#8d9290")
    banda(W - .6, -.35, -(W - .6), -.35, "entorno_hormigon", "#a8a497")         # fondo de la losa
    for o in np.linspace(-(W - 1.3), W - 1.3, 5):                               # cinco vigas
        banda(o + .25, -.35, o + .25, -1.45, "entorno_hormigon", "#c4c0b2")
        banda(o + .25, -1.45, o - .25, -1.45, "entorno_hormigon", "#c4c0b2")
        banda(o - .25, -1.45, o - .25, -.35, "entorno_hormigon", "#c4c0b2")
    # pilas: dónde las pone la distancia al eje del bayou
    for k in vanos:
        k *= s[-1]
        c = np.array([np.interp(k, s, p[:, 0]), np.interp(k, s, p[:, 1])])
        i = int(np.argmin(np.hypot(*(eje_b - c).T)))
        flu = eje_b[min(i + 3, len(eje_b) - 1)] - eje_b[max(i - 3, 0)]
        flu /= np.linalg.norm(flu)
        tt = np.array([np.interp(k, s, t[:, 0]), np.interp(k, s, t[:, 1])])
        if abs(flu @ np.array([-tt[1], tt[0]])) < .5:                           # esviaje de más de 60°: se corta
            flu = np.array([-tt[1], tt[0]])
        medio = (W - .8) / abs(flu @ np.array([-tt[1], tt[0]]))
        zz = float(np.interp(k, s, z)) - 1.45
        nf = np.array([-flu[1], flu[0]])
        caja(m, caja_o(c, flu, nf, medio, .65), zz - .9, zz, "entorno_hormigon", "#cbc7ba", tapa_abajo=True)
        for d in np.linspace(-medio + 1.0, medio - 1.0, 4):
            q = c + flu * d
            suelo = float(cota(*q))
            if suelo > zz - 1.2:
                continue
            g = np.linspace(0, 2 * np.pi, 11)[:-1]
            muros(m, q + .5 * np.c_[np.cos(g), np.sin(g)], suelo - 1.2, zz - .85, "entorno_hormigon", "#c4c0b2", enteros=False)
    # estribos
    for i, sg in ((0, -1), (len(s) - 1, 1)):
        c, tt, nn = p[i], t[i] * sg, np.array([-t[i][1], t[i][0]])
        base = min(float(cota(*(c + nn * o - tt * d))) for o in (-W, 0, W) for d in (0, 3)) - .6
        caja(m, caja_o(c - tt * .5, tt, nn, .5, W - .05), base, z[i] - .02, "entorno_hormigon", "#c4c0b2")
    return {"nombre": nombre, "extremos": [p[0].round(2).tolist(), p[-1].round(2).tolist()], "cotas": [round(float(z[0]), 2), round(float(z[-1]), 2)], "ancho": round(2 * W, 2)}


PUENTES = [
    # Almeda Road: en OSM son dos tramos seguidos (45822043 y 1123227132) de un solo tablero; se hace de una pieza y con los extremos sobre la calzada del suelo
    puente("puente_almeda", [(852.3, -969), (857.5, -954), (863.5, -940), (867.8, -926), (870.6, -912), (871.8, -904)], 16.6, 2.1, (.22, .50, .78)),
    puente("puente_macgregor", [(662, -1007.3), (675, -1001.8), (690, -996.2), (705, -992.6), (720, -990), (735, -988), (750, -987), (763, -986.8)], 9.0, 2.0, (.18, .39, .61, .82)),
]

# ====================================================================== 2. golf
club = ccw(INV["golf_casa_club"]["poligono_local"])
HECHAS = [("golf_casa_club", club)]


def altura(p, pct=70):
    k = mascara(p)
    return float(np.percentile(H[k[0]][k[1]], pct)) if k else 0.0


def casa_club():
    """Casa de 1933 de aire español: estuco claro, arcos, cubierta oscura (ortofoto de 1995). Alzados supuestos."""
    m = pz.malla("golf_casa_club")
    z0, zs = suelo_de(club)
    h = float(np.clip(altura(club, 50), 4.2, 7.5))
    c, ex, ey, a, b = rect_minimo(club)
    z1 = zs + h
    muros(m, club, z0, zs, "entorno_hormigon", "#b9ad96", enteros=False)
    muros(m, club, zs, z1, "entorno_club")
    losa(m, club, z1, "entorno_hormigon", "#8d8578")
    cuatro_aguas(m, c, ex, ey, a * .86, b * .82, z1, 3.0, "#5a514c")
    with m.en(0, 1):
        for p0, p1 in zip(club, np.roll(club, -1, 0)):
            d = p1 - p0
            L = np.linalg.norm(d)
            if L < 5:
                continue
            t, n = d / L, np.array([d[1], -d[0]]) / L
            # alero de teja
            q = [(*p0, z1 + .1), (*p1, z1 + .1), (*(p1 + n * .6), z1 - .25), (*(p0 + n * .6), z1 - .25)]
            m.cuad([q[::-1]], "entorno_teja", "#6a4f44")
            m.cuad([q], "c_madera", "#5a3c28")
            k = max(1, round(float(L) / 3.2))                       # los mismos huecos que pone la textura
            piso = h / max(1, round(h / 4.0))
            for i in range(k):
                o = p0 + d * ((i + .5) / k)
                ang = np.linspace(0, math.pi, 9)
                for a0, a1 in zip(ang[:-1], ang[1:]):
                    P = lambda r, g: (*(o + t * r * math.cos(g) + n * .08), zs + .66 * piso + r * math.sin(g))
                    m.cuad([[P(.66, a0), P(.92, a0), P(.92, a1), P(.66, a1)]], "entorno_hormigon", "#efe6cc")
    with m.en(0):
        caja(m, caja_o(c + ex * a * .45, ex, ey, .6, .6), z1, z1 + 4.0, "entorno_club", "#e8dcc0")


casa_club()

for ident, alto_min in (("golf_nave_alargada", 3.2), ("golf_nave_principal", 3.6)):
    p = ccw(INV[ident]["poligono_local"])
    m = pz.malla(ident)
    z0, zs = suelo_de(p)
    h = float(np.clip(altura(p), alto_min, 7))
    muros(m, p, z0, zs + h, "entorno_hormigon", "#b5b6ae")
    c, ex, ey, a, b = rect_minimo(p)
    cuatro_aguas(m, c, ex, ey, a, b, zs + h, 1.3, "#d4d6d4" if ident == "golf_nave_alargada" else "#6f7a72")   # oscura en la aérea de 1983
    with m.en(0):
        for i in range(int(2 * a // 6)):
            for lado in (-1, 1):
                o = c + ex * (-a + 3 + 6 * i) + ey * lado * (b + .03)
                caja(m, caja_o(o, ex, ey, 1.7, .03), zs, zs + min(h - .5, 3.0), "c_pintura", "#6f766f")
    HECHAS.append((ident, p))

# el recinto vallado de MacGregor es posterior: en 1983 solo hay una caseta (datos/edificios_1983.json)

# banderas de los greens conocidos
greens = [e for e in INV.values() if e["tipo"] == "green"]
inst = []
for i, e in enumerate(greens):
    c = np.mean(e["poligono_local"], axis=0)
    inst.append((c[0], c[1], float(cota(*c)), float(rng.uniform(0, 360)) if i else 20, 1.0))
m = pz.malla("golf_bandera", instancias=inst, colision="ninguna")
g = np.linspace(0, 2 * np.pi, 6)[:-1]
muros(m, .014 * np.c_[np.cos(g), np.sin(g)], 0, 2.15, "c_pintura", "#e8e6da", enteros=False)
tela = [(.01, 0, 2.14), (.52, .02, 1.99), (.01, 0, 1.84)]
m.tri([tela, tela[::-1]], "c_pintura", "#c9301f")

# ====================================================================== 3. torres y edificios nombrados
osm = leer("datos/base/osm_hoy.json")["elements"]
OSM = []
for e in osm:
    if "building" in e.get("tags", {}) and e.get("geometry"):
        q = np.array([geo.a_local(v["lat"], v["lon"]) for v in e["geometry"]], float)
        if len(q) > 3:
            OSM.append((e["id"], ccw(q), e["tags"]))
POR_ID = {i: p for i, p, _ in OSM}
NOMBRADOS = {1474466680: "warwick", 45776254: "hotel", 45822023: "parklane", 419880475: "scurlock", 419880476: "smith", 45591836: "oquinn"}


def cuerpos(p, cortes):
    """Parte la huella por alturas del lidar: [(polígono, altura)] de abajo arriba."""
    k = mascara(p)
    v = H[k[0]]
    out = []
    previo = 0
    for lo, hi in cortes:
        q = (k[1] & (v > lo) & (v <= hi)) if hi else (k[1] & (v > lo))
        alta = k[1] & (v > lo)
        if alta.sum() < 40:
            continue
        hcuerpo = float(np.percentile(v[q], 80 if not hi else 60)) if q.sum() > 20 else float(np.percentile(v[alta], 60))
        alta = cv2.morphologyEx(np.pad(alta.astype(np.uint8), 4), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        alta = cv2.morphologyEx(alta, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))[4:-4, 4:-4]
        for c in contornos(alta, k[2], 1.3, 60):
            out.append((c, max(hcuerpo, previo + 1.5), previo))
        previo = max(hcuerpo, previo + 1.5) if (alta > 0).any() else previo
    return out


def torre(nombre, ident, mat, cortes, color=None, techo="#9a988f", corona=3.0):
    p = POR_ID[ident]
    m = pz.malla("torre_" + nombre, distancia_max=0)
    z0, zs = suelo_de(p)
    cs = cuerpos(p, cortes)
    tope = max(q[1] for q in cs)
    for c, h, desde in cs:
        extruye(m, c, zs + desde if desde else z0, zs + h, mat, color, color_techo=techo, peto=.9)
        if h > tope * .75 and corona:                                           # cuarto de máquinas retranqueado
            cen, ex, ey, a, b = rect_minimo(c)
            extruye(m, ccw(caja_o(cen, ex, ey, a * .45, b * .45)), zs + h, zs + h + corona, "entorno_hormigon", color, color_techo=techo)
    HECHAS.append((nombre, p))
    return m, cs, zs


torre("warwick", 1474466680, "entorno_warwick", [(2.5, 30), (30, 90), (90, 0)], techo="#d6d5cd", corona=4.0)
# The Parklane (terminada en 1983): no se pone; NOMBRADOS impide que vuelva como «resto»
torre("scurlock", 419880475, "entorno_metodista", [(2.5, 45), (45, 0)], color="#f0efe8", corona=4.0)
# Smith Tower (1989) y St. Luke's / O'Quinn (1990) no existían en 1981: no se ponen (NOMBRADOS impide que vuelvan como «resto»).

# Hotel Warwick: cuerpo de 1925 con cornisas y ala de balcones curvos
m, cs, zs = torre("hotel_warwick", 45776254, "entorno_hotel", [(2.5, 16), (16, 38), (38, 0)], techo="#d8d6cc", corona=3.0)
# piscina de la aérea de 1983, en la terraza del patio: a la altura del cuerpo que tenga debajo
pc = np.array([75.0, 276.5])
zp = max([zs + h for c, h, _ in cs if cv2.pointPolygonTest(c.astype(np.float32), (75.0, 276.5), False) >= 0] or [float(cota(*pc))])
g_ = np.linspace(0, 2 * np.pi, 29)[:-1]
vaso = pc + np.c_[6.0 * np.cos(g_), 4.5 * np.sin(g_)]
losa(m, ccw(pc + (vaso - pc) * 1.35), zp + .06, "entorno_hormigon", "#e2ded2")
losa(m, ccw(vaso), zp + .09, "c_pintura", "#4f9ac4")
for c, h, _ in cs:
    if h < 25:
        continue
    fuera = []
    for p0, p1 in zip(c, np.roll(c, -1, 0)):
        d = p1 - p0
        L = np.linalg.norm(d)
        if L < 1:
            continue
        t, n = d / L, np.array([d[1], -d[0]]) / L
        for zc, g_, v_ in ((zs + h - 3.6, .35, .45), (zs + h, .5, .7), (zs + 7.0, .4, .4)):
            caja(m, caja_o((p0 + p1) / 2 + n * v_ / 2, t, n, L / 2 + .1, v_ / 2), zc - g_, zc, "entorno_hormigon", "#efe4cc", tapa_abajo=True)
        fuera.append((L, p0, t, n))
    if fuera:                                                                  # balcones en la fachada larga que mira al sur (a la glorieta)
        sur = [f_ for f_ in fuera if f_[3][1] < -.3] or fuera
        L, p0, t, n = max(sur, key=lambda f_: f_[0])
        k = int(L // 3.6)
        pisos = int((h - 8) // 3.4)
        with m.en(0, 1):
            for j in range(pisos):
                zc = zs + 7.0 + 3.4 * j
                for i in range(k):
                    o = p0 + t * (i + .5) * (L / k)
                    ang = np.linspace(0, math.pi, 7)
                    arco = np.array([o + t * 1.6 * math.cos(q) + n * 1.0 * math.sin(q) for q in ang])
                    losa(m, ccw(arco), zc, "entorno_hormigon", "#efe4cc")
                    losa(m, ccw(arco), zc - .18, "entorno_hormigon", "#cfc4ac", abajo=True)
                    for q0, q1 in zip(arco[:-1], arco[1:]):
                        for z_a, z_b, col in ((-.18, 0, "#efe4cc"), (.95, 1.02, "#3c4040")):
                            cara = [(*q0, zc + z_a), (*q1, zc + z_a), (*q1, zc + z_b), (*q0, zc + z_b)]
                            m.cuad([cara], "c_pintura", col)
                            m.cuad([cara[::-1]], "c_pintura", col)

# ====================================================================== 4. el resto de edificios
hechos = np.zeros((HH, WW), np.uint8)
for _, p in HECHAS:
    cv2.fillPoly(hechos, [np.round(a_px(p)).astype(np.int32)], 1)
inv_polys = [ccw(e["poligono_local"]) for e in INV.values() if e.get("poligono_local") and e["tipo"] in ("edificio", "museo", "recinto_animal")]
for p in inv_polys:
    cv2.fillPoly(hechos, [np.round(a_px(p)).astype(np.int32)], 1)

resto, usado = [], np.zeros((HH, WW), np.uint8)
descartes = {"sin_altura": 0, "vegetacion": 0, "otra_pieza": 0, "en_el_parque": 0, "lidar_arbol": 0}
for ident, p, tags in OSM:
    if ident in NOMBRADOS:
        cv2.fillPoly(usado, [np.round(a_px(p)).astype(np.int32)], 1)
        continue
    k = mascara(p)
    if not k or k[1].sum() < 30:
        continue
    if cv2.pointPolygonTest(PARQUE.astype(np.float32), tuple(float(v) for v in p.mean(0)), False) >= 0:
        descartes["en_el_parque"] += 1                                          # dentro del parque mandan las demás piezas
        continue
    cv2.fillPoly(usado, [np.round(a_px(p)).astype(np.int32)], 1)
    if (OCUPADO[k[0]][k[1]]).mean() > .15 or (hechos[k[0]][k[1]]).mean() > .3:
        descartes["otra_pieza"] += 1
        continue
    v = H[k[0]][k[1]]
    if np.percentile(v, 70) < 2.8 or (v > 2.5).mean() < .5:
        descartes["sin_altura"] += 1
        continue
    if ROJO[k[0]][k[1]].mean() > .4:
        descartes["vegetacion"] += 1
        continue
    s = cv2.approxPolyDP(p.astype(np.float32), .9, True)[:, 0].astype(float)
    if len(s) >= 3:
        resto.append((ccw(s), float(np.percentile(v, 65)), "osm", ident))

# lo que ve el lidar y no está en OSM (fuera del parque): tejados lisos, compactos y sin vegetación en 1995
liso = (np.abs(H - cv2.medianBlur(H.astype(np.float32), 5)) < .7).astype(np.uint8)
cand = ((H > 3.0) & ~ROJO & (cv2.dilate(usado, np.ones((7, 7), np.uint8)) == 0) & ~OCUPADO).astype(np.uint8)
cand &= cv2.dilate(cv2.erode(liso, np.ones((3, 3), np.uint8)), np.ones((5, 5), np.uint8))
cv2.fillPoly(cand, [np.round(a_px(PARQUE)).astype(np.int32)], 0)
cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
gy_, gx_ = np.gradient(cv2.medianBlur(H.astype(np.float32), 3))
llano = np.hypot(gx_, gy_) < .45                                               # una cubierta es casi plana a trozos; una copa, no
AUTOVIA = np.array([(1393, 446), (1239, -169), (1163, -938), (1193, -1246), (1332, -1631)], np.float32).reshape(-1, 1, 2)   # calco de la ortofoto


def en_viaducto(c):
    if abs(cv2.pointPolygonTest(AUTOVIA, (float(c[0]), float(c[1])), True)) < 110:
        return True
    return np.hypot(*(eje_b - c).T).min() < 45


n_, eti, est, _ = cv2.connectedComponentsWithStats(cand, connectivity=4)
for i in range(1, n_):
    x, y, w, h, area = est[i]
    if area < 140:
        continue
    k = (eti[y:y + h, x:x + w] == i)
    v = H[y:y + h, x:x + w][k]
    if llano[y:y + h, x:x + w][k].mean() < .62:
        descartes["lidar_arbol"] += 1
        continue
    for c in contornos(np.pad(k, 2), (x - 2, y - 2), 1.6, 90):
        if en_viaducto(c.mean(0)):
            continue
        _, _, _, a, b = rect_minimo(c)
        if geo.area(c) / max(4 * a * b, 1) > .72 and b > 4:
            resto.append((c, float(np.percentile(v, 65)), "lidar", 0))

# ---------------------------------------------------------------- octubre de 1981: fuera lo que en la ortofoto de 17/02/1983 era vegetación
o83 = cv2.imread(str(R / "datos/base/orto_1983.png")).astype(np.int16)
ROJO83 = (o83[..., 2] - o83[..., 1]) > 22
# vistos uno a uno (recorte 1983 junto a 1995): aparcamiento, solar, césped, arboleda u obra en febrero de 1983
NO_1983 = {260532246, 51816102, 221392216, 51812676, 45776276, 51818053, 51818052, 43666732, 231771803, 43035587, 229203753, 220549878,
           426609126, 45776278, 45776249, 45186487, 896617343, 207525185, 229203447, 255487612, 229203750}
antes, posteriores = len(resto), []
quedan = []
for c, h, fuente, ident in resto:
    k = mascara(c)
    if ident in NO_1983 or (k and ROJO83[k[0]][k[1]].mean() > .5):
        posteriores.append({"fuente": fuente, "osm": ident, "h": round(h, 1), "centro": np.round(c.mean(0), 1).tolist(), "p": np.round(c, 1).tolist()})
    else:
        quedan.append((c, h, fuente, ident))
resto = quedan
(SAL / "quitados_1981.json").write_text(json.dumps(posteriores), encoding="utf-8")
print("quitados por ser vegetación en 1983:", len(posteriores), "de", antes)

# ---------------------------------------------------------------- calco de la aérea de 1983 (datos/edificios_1983.json)
A83 = leer("datos/edificios_1983.json")
fuera83 = {int(k) for k in A83["quitar_osm"]}


def al_suroeste(p):
    """Recorta al suroeste de la línea (344,200)-(401,159): al otro lado, en 1983, había un aparcamiento."""
    lado = lambda v: (v[0] - 344) * 41 + (v[1] - 200) * 57
    sale = []
    for a_, b_ in zip(p, np.roll(p, -1, 0)):
        la, lb = lado(a_), lado(b_)
        if la <= 0:
            sale.append(a_)
        if (la <= 0) != (lb <= 0):
            sale.append(a_ + (b_ - a_) * la / (la - lb))
    return np.array(sale, float)


# Z2a-09 y Z2b-14: la losa única de hoy se cambia por un zócalo bajo (supuesto), el tambor, sus tres lóbulos y el cuerpo del nordeste
zocalo = [al_suroeste(np.asarray(q[0], float)) for q in resto if q[3] == 229202680]
redondo = lambda x_, y_, r_: np.c_[x_ + r_ * np.cos(g83), y_ + r_ * np.sin(g83)]
g83 = np.linspace(0, 2 * np.pi, 29)[:-1]
cuerpos83 = [(p_, 5.0) for p_ in zocalo] + [(redondo(345, 137, 13), 22.8), (redondo(338, 151, 14), 18.0), (redondo(360, 135, 15), 20.0),
            (redondo(334, 123, 13), 16.0), (al_suroeste(np.array([(350, 150), (390, 150), (390, 180), (350, 180)], float)), 12.0)]
resto = [q for q in resto if q[3] not in fuera83 and not (q[2] == "lidar" and any(
    cv2.pointPolygonTest(q[0].astype(np.float32), tuple(map(float, v)), False) >= 0 for v in A83["quitar_lidar_puntos"]))]
EXTRA = {d["id"]: d for d in A83["edificios"]}
for k_, xm in A83["recortar_x_min"].items():                                  # huellas de hoy que entonces empezaban más al este
    resto = [((ccw(np.c_[np.maximum(q[0][:, 0], xm), q[0][:, 1]]), *q[1:]) if str(q[3]) == k_ else q) for q in resto]
resto += [(ccw(d["p"]), float(d["h"]), "calco1983", d["id"]) for d in A83["edificios"]]
for i_, (p_, h_) in enumerate(cuerpos83):
    EXTRA[f"Z2b-14_{i_}"] = {"tipo": "bloque", "techo": ("#8e918d", "#b4b6b0", "#a2a5a0", "#989b97", "#c0c2bc", "#aaada8")[i_ % 6]}
    resto.append((ccw(p_), h_, "calco1983", f"Z2b-14_{i_}"))

BARRIO = 400
mallas = {}
PAREDES = {"casa": ["#f2ece0", "#d9c6a8", "#c9d0d2", "#e6d6b0", "#c79a84", "#ffffff", "#b8c0ae"], "bloque": ["#ffffff", "#e8d8c0", "#c89878", "#d8d8d4", "#b88a70"],
           "oficina": ["#ffffff", "#d8d0c4", "#c4ccd0", "#c8a890"]}
TEJAS = ["#6e6660", "#8a7a6c", "#5c5a58", "#a08a78", "#787470", "#935c48"]
cuenta = {"casa": 0, "bloque": 0, "oficina": 0}
lista = []
for p, h, fuente, ident in resto:
    z0, zs = suelo_de(p)
    area = abs(geo.area(p))
    cen, ex, ey, a, b = rect_minimo(p)
    tipo = "casa" if area < 420 and h < 11 else ("oficina" if h > 15 else "bloque")
    tipo = EXTRA[ident]["tipo"] if ident in EXTRA else tipo
    cuenta[tipo] += 1
    clave = (int(cen[0] // BARRIO), int(cen[1] // BARRIO), area < 140)
    if clave not in mallas:
        mallas[clave] = pz.malla(f"barrio_{clave[0] + 3}_{clave[1] + 5}{'_menudo' if clave[2] else ''}", distancia_max=900 if clave[2] else 0, sombra=not clave[2])
    m = mallas[clave]
    color = PAREDES[tipo][rng.integers(len(PAREDES[tipo]))]
    k = mascara(p)
    claro = float(np.median(orto[k[0]][k[1]][:, 1])) if k and k[1].any() else 120
    gris = int(np.clip(claro * 1.25, 80, 240))
    techo = f"#{gris:02x}{gris:02x}{max(gris - 6, 0):02x}"
    mano = EXTRA.get(ident, {})
    forzado = mano.get("techo") or A83["techos"].get(str(ident)) or next((c_ for x0_, x1_, y0_, y1_, c_ in A83["techos_caja"]
                                                                          if x0_ <= cen[0] <= x1_ and y0_ <= cen[1] <= y1_), None)
    techo = forzado or techo
    color = mano.get("pared", color)
    with m.en(*((0, 1) if clave[2] else (0, 1, 2))):
        if tipo == "casa":
            alero = zs + float(np.clip(h * .78, 2.8, 7.5))
            rectangular = area / max(4 * a * b, 1) > .72
            q = ccw(caja_o(cen, ex, ey, a * .97, b * .97)) if rectangular else p
            muros(m, q, z0, alero, "entorno_casa", color)
            if rectangular:
                teja = TEJAS[rng.integers(len(TEJAS))]
                cuatro_aguas(m, cen, ex, ey, a * .97, b * .97, alero, float(np.clip(b * .42, .9, 2.6)), forzado or teja)
            else:
                teja = TEJAS[rng.integers(len(TEJAS))]
                losa(m, q, alero, "entorno_teja", forzado or teja)
        else:
            cuerpo = [(p, h, 0)]
            if area > 900 and fuente != "calco1983":
                v = H[k[0]][k[1]]
                lo, hi = np.percentile(v, [35, 92])
                if hi - lo > 7:
                    cs = cuerpos(p, [(2.5, (lo + hi) / 2), ((lo + hi) / 2, 0)])
                    cuerpo = cs or cuerpo
            for c, hh, desde in cuerpo:
                extruye(m, c, zs + desde if desde else z0, zs + max(hh, 3.0), f"entorno_{tipo}", color, color_techo=techo, peto=.6 if area > 250 else 0)
            if area > 500:
                top = max(q[1] for q in cuerpo)
                c = max(cuerpo, key=lambda q: q[1])[0]
                cc, ex2, ey2, a2, b2 = rect_minimo(c)
                with m.en(0):
                    for _i in range(int(min(5, area // 500))):
                        o = cc + ex2 * rng.uniform(-.5, .5) * a2 + ey2 * rng.uniform(-.5, .5) * b2
                        caja(m, caja_o(o, ex2, ey2, rng.uniform(.8, 2.2), rng.uniform(.7, 1.6)), zs + top, zs + top + rng.uniform(.9, 1.8), "entorno_hormigon", "#b4b4ae")
    lista.append({"fuente": fuente, "osm": ident, "tipo": tipo, "h": round(h, 1), "p": np.round(p, 2).tolist()})

fuera = sum(1 for e in lista if not (CAJA[0] < e["p"][0][0] < CAJA[1] and CAJA[2] < e["p"][0][1] < CAJA[3]))
print("fuera de la malla del suelo:", fuera, "de", len(lista), "- suelo cubre", CAJA)
(SAL / "edificios.json").write_text(json.dumps({"nombrados": [{"id": n, "p": np.round(p, 2).tolist()} for n, p in HECHAS], "resto": lista, "puentes": PUENTES}, ensure_ascii=False), encoding="utf-8")
print("edificios", cuenta, "de lidar", sum(1 for e in lista if e["fuente"] == "lidar"), "descartes", descartes, flush=True)
print("puentes", PUENTES, flush=True)
# ====================================================================== 5. lo menudo de la aérea de 1983
def sobre_suelo(m, p, alza, mat, color, paso=3.0):
    """Losa que sigue el terreno."""
    pend = [np.array([p[i] for i in t], float) for t in triangular(ccw(p))]
    while pend:
        t = pend.pop()
        lados = np.linalg.norm(t - np.roll(t, -1, 0), axis=1)
        i = int(np.argmax(lados))
        if lados[i] > paso:
            a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            med = (a + b) / 2
            pend += [np.array([a, med, c]), np.array([med, b, c])]
            continue
        m.tri(np.array([[(*q, float(cota(*q)) + alza) for q in t]]), mat, color)


m = pz.malla("plaza_1983")
# Z2a-01: recinto de bordillo claro de esquinas redondeadas, abierto en el centro de cada lado, y pila redonda
esq = [np.array(v, float) for v in ((151, 401), (167, 389), (151, 368), (135, 380))]
for i in range(4):
    a, v, b = esq[i - 1], esq[i], esq[(i + 1) % 4]
    u0, u1 = (a - v) / np.linalg.norm(a - v), (b - v) / np.linalg.norm(b - v)
    p0, p1 = v + u0 * 4.0, v + u1 * 4.0
    esquina = [(1 - t) ** 2 * p0 + 2 * t * (1 - t) * v + t * t * p1 for t in np.linspace(0, 1, 7)]
    for tramo in ([v + u0 * (np.linalg.norm(a - v) / 2 - 1.5), p0], esquina, [p1, v + u1 * (np.linalg.norm(b - v) / 2 - 1.5)]):
        for q0, q1 in zip(tramo[:-1], tramo[1:]):
            d = (q1 - q0) / max(np.linalg.norm(q1 - q0), 1e-6)
            n_ = np.array([-d[1], d[0]]) * .6
            sobre_suelo(m, np.array([q0 - n_, q1 - n_, q1 + n_, q0 + n_]), .12, "entorno_hormigon", "#e4e0d4")
g_ = np.linspace(0, 2 * np.pi, 25)[:-1]
cen = np.array([151.5, 385.0])
aro = cen + 3.5 * np.c_[np.cos(g_), np.sin(g_)]
zc = float(cota(*cen))
for q0, q1 in zip(aro, np.roll(aro, -1, 0)):
    caja(m, np.array([q0, q1, cen + (q1 - cen) * .86, cen + (q0 - cen) * .86]), zc - .3, zc + .45, "entorno_hormigon", "#cfcabc")
losa(m, ccw(cen + (aro - cen) * .87), zc + .08, "entorno_hormigon", "#7d8280")
# Z1-14: seto o talud curvo (naturaleza sin probar): loma vegetal baja
eje_s = np.array([(-154, -89), (-144, -81), (-137, -71), (-129, -60), (-120, -50), (-115, -40), (-110, -33)], float)
ls = longitudes(eje_s)
sv = np.linspace(0, ls[-1], int(ls[-1] / 1.5) + 2)
ps = np.c_[np.interp(sv, ls, eje_s[:, 0]), np.interp(sv, ls, eje_s[:, 1])]
ts = np.gradient(ps, axis=0)
ts /= np.linalg.norm(ts, axis=1, keepdims=True)
perfil = ((-2.0, -.1), (-1.4, .8), (0, 1.25), (1.4, .8), (2.0, -.1))
alto_s = np.minimum(1, np.minimum(sv, sv[-1] - sv) / 4 + .25) * (1 + rng.uniform(-.18, .18, len(sv)))
filas = [[(*(q + np.array([-d[1], d[0]]) * o), float(cota(*(q + np.array([-d[1], d[0]]) * o))) + h * (k if h > 0 else 1)) for o, h in perfil]
         for q, d, k in zip(ps, ts, alto_s)]
for f0, f1 in zip(filas[:-1], filas[1:]):
    for j in range(len(perfil) - 1):
        m.cuad([[f0[j + 1], f0[j], f1[j], f1[j + 1]]], "c_pintura", ("#3b4a2c", "#465634")[j % 2])

# Z2b-02: piscina redondeada con andén claro
g_ = np.linspace(0, 2 * np.pi, 29)[:-1]
anden = np.c_[416 + 10 * np.cos(g_), 49 + 9 * np.sin(g_)]
sobre_suelo(m, anden, .1, "entorno_hormigon", "#e2ded2")
sobre_suelo(m, np.c_[416 + 5.5 * np.cos(g_), 49 + 4.5 * np.sin(g_)], .16, "c_pintura", "#4f9ac4")

# Z5-14: piscina con su andén claro y muros del recinto de las casas (1983)
sobre_suelo(m, np.array([(846, -594), (866, -594), (875, -622), (859, -630)], float), .1, "entorno_hormigon", "#e2ded2")
sobre_suelo(m, np.array([(851.4, -601.4), (860.7, -598.6), (870, -620.7), (860, -623.6)], float), .17, "c_pintura", "#2f5a86")

# Z5-17 seto de 3 m y Z5-18 muro bajo o seto de 1,5 m (naturaleza sin probar)
def franja(m, pts, ancho, alto, color):
    pts = np.array(pts, float)
    L = longitudes(pts)
    s_ = np.linspace(0, L[-1], int(L[-1] / 3) + 2)
    q = np.c_[np.interp(s_, L, pts[:, 0]), np.interp(s_, L, pts[:, 1])]
    for a, b in zip(q[:-1], q[1:]):
        d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
        n_ = np.array([-d[1], d[0]]) * ancho / 2
        z_ = float(cota(*((a + b) / 2)))
        caja(m, np.array([a - n_, b - n_, b + n_, a + n_]), z_ - .4, z_ + alto, "c_pintura", color)


franja(m, [(850, -492), (878, -476), (902, -463), (945, -458), (960, -492), (941, -503), (924, -518)], 3.0, 1.8, "#3f5030")
franja(m, [(892, -661.4), (929, -670), (925.7, -688.6), (889, -679), (892, -661.4)], .5, 1.8, "#cfcabc")
franja(m, [(890, -684), (912, -690), (916, -698)], .5, 1.8, "#8a877e")
franja(m, [(367, -207), (375, -202), (387, -195), (395, -188), (400, -181)], 1.5, 1.1, "#47543a")

# sin oclusión por vértice: en muros de 100 m con cuatro vértices dejaba franjas negras; la luz la hornea el motor
avisos = pz.guardar(oclusion=False)
(SAL / "ESTADO.txt").write_text("v1\n", encoding="utf-8")
