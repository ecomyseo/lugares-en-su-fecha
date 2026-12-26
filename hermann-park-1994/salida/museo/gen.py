"""Houston Museum of Natural Science en octubre de 1981: cuerpo de 1969, planetario de 1964, depósito de agua y bombeo. Uso: python gen.py
Sin abanico, cine, galería de entrada, plaza, reloj de sol ni mariposario (todos posteriores a 1983). Prueba: ortofoto NHAP de 17/02/1983 y aéreas
de Paul Hester y Harper Leiper en Cite, primavera de 1983."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "D:/dev/hermann-park-1994/salida/monumentos")
from comun import *  # noqa: E402,F403

pz = Pieza("museo")
if __import__("os").environ.get("MUSEO_SAL"):
    pz.dir = type(pz.dir)(__import__("os").environ["MUSEO_SAL"])
Z = 12.7                                  # suelo alrededor del museo (lidar 2001)
MURO, CUB, CLARA = "#d8d3c6", "#8f9294", "#d9dde0"


def orto(px, py):
    """Píxel del recorte de trabajo de la ortofoto (7 px/m, esquina 50,120) a metros."""
    return (50 + px / 7, 120 - py / 7)


def azotea(m, p, z, slot, color):
    """Cubierta plana con un anillo junto al peto: así la oclusión de las esquinas no oscurece toda la losa."""
    d = np.roll(p, -1, 0) - p
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    n = np.c_[-d[:, 1], d[:, 0]]
    n0 = np.roll(n, 1, 0)
    v = (n + n0) / np.maximum(1 + (n * n0).sum(1), .3)[:, None]
    lado = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    mete = min(2.4, .3 * float(max(lado.min(), 1.0)), .4 * geo.area(p) / lado.sum())
    q = p + v * mete
    A, B = np.column_stack([p, np.full(len(p), z)]), np.column_stack([q, np.full(len(q), z)])
    for i in range(len(p)):
        j = (i + 1) % len(p)
        m.cuad([[A[i], A[j], B[j], B[i]]], slot, color)
    m.tri(B[kit.triangular(q)], slot, color)


def volumen(m, pol, alto, color=MURO, tapa_color=CLARA, peto=.6, juntas=True, z=Z):
    """Edificio ciego de sillería prefabricada: paredes, azotea, peto y juntas verticales."""
    p = np.asarray(pol, float)
    if geo.area(p) < 0:
        p = p[::-1]
    m.prisma(p, z - .3, z + alto, "c_prefabricado", color, tapa=False)
    azotea(m, p, z + alto - peto, "c_cubierta_clara", tapa_color)
    for f, L in marcos_de(p, z):
        q0, q1 = f.p(0, 0, 0), f.p(L, 0, 0)
        n = -f.n * .3
        h = alto - peto
        placa(m, [q0 + n + (0, 0, h), q1 + n + (0, 0, h), q1 + n + (0, 0, alto), q0 + n + (0, 0, alto)], "c_prefabricado", color, arriba=-f.n)
        m.caja(f, -.02, L + .02, alto, alto + .12, -.34, .06, "c_piedra", "#c9c3b4", sin="")
        with m.en(0):
            for a in np.arange(3.0, L - 1, 3.0):
                m.plano(f, a, a + .03, 0, alto, .004, "c_prefabricado", "#aaa598")
            if juntas:
                for b in np.arange(2.4, alto - 1, 2.4):
                    m.plano(f, 0, L, b, b + .025, .005, "c_prefabricado", "#b4afa2")


# ---------------------------------------------------------------- cuerpo principal de 1969
cuerpo = pz.malla("cuerpo_1969")
C1 = [(105.0, 37.8), (131.4, 67.3), (194.4, 17.7), (176.0, -10.7)]
volumen(cuerpo, C1, 13.0, tapa_color="#7f8385")
# casetones y lucernarios de la azotea según la aérea de 1995 (recorte de la ortofoto)
techo = pz.malla("casetones")


def caseton(pts_px, h, z_base, color="#9a9d9e", tapa="#c4c8ca"):
    losa(techo, [orto(*q) for q in pts_px], Z + z_base, Z + z_base + h, "c_prefabricado", color, "c_cubierta_clara", tapa)


caseton([(610, 520), (720, 590), (660, 670), (550, 600)], 2.4, 12.4, "#8d9092", "#7f8486")
caseton([(560, 590), (590, 520), (615, 535), (575, 620)], 1.0, 12.4, "#5a5d60", "#3d4346")
caseton([(690, 640), (800, 715), (745, 790), (640, 715)], 1.4, 12.4, "#8d9092", "#8a8f92")
caseton([(760, 750), (790, 772), (855, 670), (828, 650)], .8, 12.4, "#4a4e50", "#3a3f42")
caseton([(860, 660), (990, 745), (900, 880), (775, 800)], .7, 12.4, "#a5a8a8", "#868c8e")
caseton([(735, 660), (765, 660), (765, 690), (735, 690)], 3.0, 12.4, "#d8d8d2", "#eeeee8")
for q in ((600, 350), (640, 385)):                        # equipos en el borde norte
    caseton([(q[0] - 15, q[1]), (q[0], q[1] - 18), (q[0] + 40, q[1] + 12), (q[0] + 25, q[1] + 30)], 1.3, 12.4)

# ---------------------------------------------------------------- anexo de servicio tapiado al norte del cuerpo (aéreas de 1983)
anx = pz.malla("anexo_servicio")
u_ = np.array([63.0, -49.7]) / np.linalg.norm([63.0, -49.7])
n_ = np.array([-u_[1], u_[0]])                                  # hacia el noreste, fuera del cuerpo
if n_[1] < 0:
    n_ = -n_
A0 = np.array([131.4, 67.3]) + u_ * 6.0
esq = [A0, A0 + u_ * 22, A0 + u_ * 22 + n_ * 11, A0 + n_ * 11]
for i in (1, 2, 3):                                             # tres muros altos: el patio queda abierto por arriba
    a_, b_ = esq[i], esq[(i + 1) % 4]
    f = Marco.entre(tuple(a_), tuple(b_), Z)
    anx.caja(f, 0, float(np.linalg.norm(b_ - a_)), -.3, 8.5, -.2, .2, "c_prefabricado", MURO, sin="")
volumen(anx, [tuple(A0 + u_ * a + n_ * c) for a, c in ((3, 1), (9, 1), (9, 6), (3, 6))], 6.0, juntas=False)
volumen(anx, [tuple(A0 + u_ * a + n_ * c) for a, c in ((12, 2), (19, 2), (19, 8), (12, 8))], 5.0, juntas=False)

# ---------------------------------------------------------------- tambor norte y cúpula del planetario
# Es el depósito de agua que cita Turner (Cite, 1983), con su estación de bombeo y la subestación al lado: muro con nervios, sin huecos.
tam = pz.malla("tambor_norte")
tam.torno((147.2, 94.3, Z), [(19.3, -.3), (19.3, 7.9), (19.75, 7.9), (19.75, 8.55), (19.2, 8.55)], "c_hormigon", "#b9b4a7", n=72)
tam.torno((147.2, 94.3, Z), [(19.55, -.3), (19.55, .5), (19.3, .5)], "c_hormigon", "#a19d92", n=72)
tam.torno((147.2, 94.3, Z), [(19.2, 8.55), (10, 9.05), (.7, 9.35), (.7, 9.8), (.01, 9.85)], "c_cubierta_clara", "#8f9486", n=72)
for i in range(36):                                            # pilastras del muro
    t = 2 * math.pi * i / 36
    f = Marco((147.2 + 19.25 * math.cos(t), 94.3 + 19.25 * math.sin(t), Z), (-math.sin(t), math.cos(t)))
    s_ = 1 if float(f.n[:2] @ arr(math.cos(t), math.sin(t))) > 0 else -1
    tam.caja(f, -.32, .32, -.3, 7.9, *sorted((0, s_ * .42)), "c_hormigon", "#c4bfb2", sin="")
with tam.en(0):
    for i in range(24):                                        # juntas radiales de la cubierta
        d_ = arr(math.cos(math.tau * i / 24), math.sin(math.tau * i / 24), 0)
        c_ = arr(147.2, 94.3, Z)
        tam.barras([c_ + d_ * .8 + (0, 0, 9.36), c_ + d_ * 10 + (0, 0, 9.08)], [c_ + d_ * 10 + (0, 0, 9.08), c_ + d_ * 19.1 + (0, 0, 8.59)], .07, "c_hormigon", "#aaa59c")

# estación de bombeo (ladrillo, ventanas en fila), depósito pequeño con cúpula (el disco blanco de la aérea), pórticos de la subestación y tapia
bom = pz.malla("estacion_bombeo")
EJE = arr(.54, .84)
CB = arr(220.4, 95.0)
TRV = arr(EJE[1], -EJE[0])
zb = cota(*CB)
pol = np.array([CB + EJE * a + TRV * b for a, b in ((-10, -4.5), (10, -4.5), (10, 4.5), (-10, 4.5))])
if geo.area(pol) < 0:
    pol = pol[::-1]
for g, L in marcos_de(pol, zb):
    n_ = int(L // 3.0)
    huecos = [Hueco(L * (i + .5) / n_, 1.4, 1.3, 2.9, prof=.18) for i in range(n_)]
    bom.muro(g, 0, L, -.3, 7.0, huecos, "c_estuco", "#94604a")
    for h in huecos:
        bom.ventana(g, h, "fija", color="#d9d5c8", paneles=(2, 4))
    bom.caja(g, -.15, L + .15, 6.35, 6.6, -.05, .2, "c_piedra", "#c9c3b4", sin="")
    bom.caja(g, -.1, L + .1, 7.0, 7.2, -.3, .12, "c_piedra", "#c9c3b4", sin="")
T_ = kit.triangular(pol)
bom.tri(np.column_stack([pol, np.full(len(pol), zb + 6.8)])[T_], "c_cubierta", "#77797a")
zc = cota(208.0, 99.0)
bom.torno((208.0, 99.0, zc), [(5.0, -.3), (5.0, 3.2), (5.2, 3.2), (5.2, 3.45), (4.9, 3.45), (3.6, 4.4), (1.8, 4.95), (.01, 5.1)], "c_hormigon", "#dcd8cc", n=40)
sub = pz.malla("subestacion")
for a, b in ((0, 0), (6.5, 0)):
    base_ = arr(196.0, 108.0) + EJE * 0 + TRV * a
    zs_ = cota(*base_)
    for k in (-2.5, 2.5):
        p = base_ + EJE * k
        for dx, dy in ((-.45, -.45), (.45, -.45), (.45, .45), (-.45, .45)):
            sub.barras(arr(p[0] + dx, p[1] + dy, zs_ - .1), arr(p[0] + dx * .5, p[1] + dy * .5, zs_ + 8.0), .09, "c_acero", "#8d9396")
        for h in np.arange(1.0, 8.0, 1.4):
            r_ = .45 - .225 * h / 8
            q = [arr(p[0] + i * r_, p[1] + j * r_, zs_ + h) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            sub.barras(q, q[1:] + q[:1], .05, "c_acero", "#8d9396")
    p0, p1 = base_ - EJE * 2.5, base_ + EJE * 2.5
    for h in (7.2, 8.0):
        sub.barras(arr(p0[0], p0[1], zs_ + h), arr(p1[0], p1[1], zs_ + h), .12, "c_acero", "#8d9396")
    for k in (-1.6, 0, 1.6):
        p = base_ + EJE * k
        sub.barras(arr(p[0], p[1], zs_ + 6.4), arr(p[0], p[1], zs_ + 7.2), .2, "c_hormigon", "#6a4a3a")
    t_ = base_ + EJE * 1.2 - TRV * 1.8
    ft = Marco((t_[0], t_[1], cota(*t_)), tuple(EJE))
    sub.caja(ft, -1.1, 1.1, -.1, 2.0, -.8, .8, "c_acero", "#6f7a72", sin="", bisel=.06)
tap = pz.malla("tapia_bombeo")
esq = [(178.2, 115.2), (192.5, 130.0), (231.5, 102.5), (219.0, 80.2), (178.2, 115.2)]
for a, b in zip(esq[:-1], esq[1:]):
    a, b = np.array(a), np.array(b)
    n_ = int(np.linalg.norm(b - a) // 3) + 1
    for i in range(n_):
        p, q = a + (b - a) * i / n_, a + (b - a) * (i + 1) / n_
        f = Marco((p[0], p[1], cota(*p)), tuple(q - p))
        L = float(np.linalg.norm(q - p))
        tap.caja(f, 0, L, -.4, 1.8, -.15, .15, "c_piedra", "#8f6655", sin="")
        tap.caja(f, -.02, L + .02, 1.8, 1.92, -.2, .2, "c_piedra", "#bdb6a6", sin="")
cup = pz.malla("planetario")
O = (120.6, -10.3, Z)
cup.torno(O, [(13.0, -.3), (13.0, 4.6), (13.25, 4.6), (13.25, 5.1), (12.6, 5.1)], "c_prefabricado", "#57524b", n=64)
R, hc = 12.6, 6.9
rs = (R * R + hc * hc) / (2 * hc)
perfil = [(math.sqrt(max(rs * rs - (rs - hc + t) ** 2, 1e-4)), 5.1 + t) for t in np.linspace(0, hc, 14)]
cup.torno(O, perfil, "c_acero", "#5d6670", n=64)
cup.torno(O, [(16.0, 4.75), (16.6, 4.75), (16.6, 5.25), (16.0, 5.25), (16.0, 4.75)], "c_prefabricado", "#e2ded3", n=64)   # viga anular exenta (fotos de 1983)
for i in range(20):                                            # tirantes radiales de la viga a la cúpula
    t = math.tau * i / 20
    a_ = (O[0] + 12.4 * math.cos(t), O[1] + 12.4 * math.sin(t), Z + 5.0)
    b_ = (O[0] + 16.2 * math.cos(t), O[1] + 16.2 * math.sin(t), Z + 5.0)
    cup.barras(arr(*a_), arr(*b_), .22, "c_prefabricado", "#e2ded3")
with cup.en(0, 1):
    for i in range(32):                                        # retícula de la cúpula
        t = 2 * math.pi * i / 32
        pts = [arr(O[0] + r * math.cos(t), O[1] + r * math.sin(t), Z + h) for r, h in perfil]
        cup.barras(pts[:-1], pts[1:], .09, "c_acero", "#b4bec8")
    for r, h in perfil[2:-1:3]:
        c_ = circulo(O[0], O[1], r + .02, 64)
        pts = np.column_stack([c_, np.full(64, Z + h)])
        cup.barras(pts, np.roll(pts, -1, 0), .08, "c_acero", "#b4bec8")

# ---------------------------------------------------------------- paso de entrada entre el planetario y el cuerpo (aéreas de 1983)
pz.material("museo_vidrio_oscuro", tipo="opaco", color=[.028, .045, .058], rugosidad=.08, metal=.55, color_vertice=True, lado_m=1.0, media=[1, 1, 1])
paso_ = pz.malla("entrada")
a_ = np.array([126.0, 1.0])
b_ = np.array([135.5, 17.0])                                    # sobre la fachada suroeste del cuerpo
d_ = (b_ - a_) / np.linalg.norm(b_ - a_)
l_ = np.array([-d_[1], d_[0]]) * 3.6
volumen(paso_, [tuple(a_ + l_), tuple(a_ - l_), tuple(b_ - l_), tuple(b_ + l_)], 4.6, juntas=False)
for s_ in (1, -1):
    p0, p1 = a_ + l_ * s_, b_ + l_ * s_
    f = Marco.entre(tuple(p0), tuple(p1), Z)
    if np.dot(f.n[:2], l_ * s_) < 0:
        f = Marco.entre(tuple(p1), tuple(p0), Z)
    largo = float(np.linalg.norm(p1 - p0))
    for a in np.arange(3.0, largo - 3.0, 1.5):
        paso_.plano(f, a, a + 1.35, .15, 3.2, .02, "museo_vidrio_oscuro")
        paso_.cajas(f, [(a, a + .06, .15, 3.2, 0, .08), (a + 1.29, a + 1.35, .15, 3.2, 0, .08), (a, a + 1.35, 2.6, 2.66, 0, .08)], "c_pintura", "#8f9496")

# ---------------------------------------------------------------- rótulo, rendijas y huecos bajo el peto en la fachada sureste
fac = pz.malla("fachada_sureste")
f = Marco.entre((176.0, -10.7), (194.4, 17.7), Z)
if f.n[0] < 0:
    f = Marco.entre((194.4, 17.7), (176.0, -10.7), Z)
LF = float(np.linalg.norm(arr(18.4, 28.4)))
for i in range(4):
    a = 2.2 + i * 2.3
    fac.caja(f, a, a + .42, 1.4, 7.6, -.02, .012, "c_negro", "#22262a")
    fac.cajas(f, [(a - .12, a, 1.3, 7.7, 0, .14), (a + .42, a + .54, 1.3, 7.7, 0, .14)], "c_prefabricado", "#c8c3b6")
for i in range(14):
    a = 1.6 + i * (LF - 3.2) / 13
    fac.caja(f, a, a + .5, 11.3, 11.85, -.02, .012, "c_negro", "#2a2e32")
for a in (LF - 4.0, LF - 1.5):                                  # focos sobre el peto
    fac.barras(f.p(a, 13, -.3), f.p(a, 14.2, -.3), .08, "c_hierro", "#333333")
    fac.caja(f, a - .3, a + .3, 14.1, 14.45, -.5, -.1, "c_hierro", "#2c2c2c", sin="")

# rendijas de la fachada noreste y puerta pequeña (foto aérea de Cite, 1983)
f2 = Marco.entre((194.4, 17.7), (131.4, 67.3), Z)
if f2.n[1] < 0:
    f2 = Marco.entre((131.4, 67.3), (194.4, 17.7), Z)
for i in range(5):
    fac.caja(f2, 40 + i * 1.6, 40.4 + i * 1.6, 6.0, 10.5, -.02, .012, "c_negro", "#22262a")
fac.caja(f2, 58, 60.4, .0, 3.0, -.02, .02, "c_negro", "#1c1f22")

pz.guardar()
