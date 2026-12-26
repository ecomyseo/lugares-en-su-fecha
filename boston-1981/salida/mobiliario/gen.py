"""Mobiliario de calle del North End en 1981. python -X utf8 salida/mobiliario/gen.py

Modelos propios, copiados de fotos de 1975-1980 (ver NOTAS.md). Los sitios son por regla o de OpenStreetMap de hoy (solo sitúa).
No toca árboles ni coches.
"""
import json
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Point

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "calle_1981"))
from calle import CALLES, ZONA, Reparto, a_lo_largo, bordillo, cota, cruces, en_casa, en_via, fila, hasta_calzada, nodos, rumbo  # noqa: E402
from kit import Marco, Pieza  # noqa: E402
from suelo_real import PEATON, RODADA, suelo  # noqa: E402

azar = np.random.default_rng(1981)
GRIS, NEGRO, VERDE, ROJO = "#8d918e", "#1b1d1c", "#24302a", "#a5231c"
CR = cruces()
rep = Reparto()
# lo que ya ponen otras piezas (faroles y caja de bomberos de salida/historicos en North Square) y los puntos que el juego pide libres
for x, y, r in ((99, -530, 17), (106, -531, 3), (-48, -74, 6), (88, -531, 2), (89, -528, 2), (84, -536, 2)):
    rep.ocupa(x, y, r)


def en_calle(c, x, y):
    """Punto del eje más cercano a (x, y), dirección y lado."""
    s = c["L"].project(Point(x, y))
    p = np.array(c["L"].interpolate(s).coords[0])
    q = np.array(c["L"].interpolate(min(s + .6, c["L"].length)).coords[0]) - np.array(c["L"].interpolate(max(s - .6, 0)).coords[0])
    u = q / (np.linalg.norm(q) + 1e-9)
    return p, u, 1 if np.dot((x - p[0], y - p[1]), (-u[1], u[0])) > 0 else -1


def junta(c, paso, fase, lado_de, dentro, radio, lista):
    for k, (p, u) in enumerate(a_lo_largo(c["L"], paso, fase)):
        s = bordillo(c, p, u, lado_de(k), dentro)
        if s and rep.libre(s[0], s[1], radio):
            rep.ocupa(s[0], s[1], radio)
            lista.append(fila(s[0], s[1], s[2]))


# ------------------------------------------------------------ sitios
inst = {n: [] for n in ("farola_brazo", "farola_bellota", "farol_gas", "farol_leonard", "hidrante_bos", "alarma", "papelera_hormigon",
                        "cubo", "buzon_usps", "cabina_bell", "semaforo")}
# faroles de gas: North Street junto a Richmond (foto de 1975)
for x, y in ((75.5, -520.0), (71.0, -505.0), (96.0, -566.0), (108.0, -449.0)):
    c = min(CALLES, key=lambda c: c["L"].distance(Point(x, y)))
    p, u, lado = en_calle(c, x, y)
    for la in (lado, -lado):
        b = bordillo(c, p, u, la, .4)
        if b and rep.libre(b[0], b[1], 2):
            rep.ocupa(b[0], b[1], 2)
            inst["farol_gas"].append(fila(*b))
            break
# caja de alarma de bomberos (sitios de hoy; el modelo, el de Cross Street en 1975)
for x, y in nodos("emergency", "fire_alarm_box"):
    if not ZONA.contains(Point(x, y)):
        continue
    c = min(CALLES, key=lambda c: c["L"].distance(Point(x, y)))
    p, u, lado = en_calle(c, x, y)
    b = bordillo(c, p, u, lado, .4)
    if b and rep.libre(b[0], b[1], .7):
        rep.ocupa(b[0], b[1], .7)
        inst["alarma"].append(fila(*b))
for i, c in enumerate(CALLES):
    ancha = c["nombre"] in ("Commercial Street", "North Washington Street", "Atlantic Avenue", "Washington Street North")
    junta(c, 27 if ancha else 31, float(azar.uniform(1, 9)), lambda k: 1 if (k + i) % 2 else -1, .35, 8.0, inst["farola_bellota" if ancha else "farola_brazo"])
for i, c in enumerate(CALLES):
    junta(c, 80, 9 + float(azar.uniform(0, 20)), lambda k: -1 if i % 2 else 1, .4, .8, inst["hidrante_bos"])
comerciales = ("Hanover Street", "Salem Street", "North Street", "Prince Street", "Richmond Street", "Cross Street")
for c in CALLES:
    if c["nombre"] in comerciales:
        junta(c, 62, 14, lambda k: 1 if k % 2 else -1, .45, .7, inst["papelera_hormigon"])
        junta(c, 210, 60, lambda k: -1, .5, .8, inst["buzon_usps"])
        junta(c, 260, 95, lambda k: 1, .6, 1.0, inst["cabina_bell"])
    elif c["tipo"] == "residential":                    # cubos de basura arrimados a la fachada (foto de Tileston Street)
        for p, u in a_lo_largo(c["L"], 13, float(azar.uniform(0, 8))):
            n = np.array([-u[1], u[0]]) * (1 if azar.random() < .5 else -1)
            if azar.random() > .45:
                continue
            for d in np.arange(c["ancho"] / 2 + .5, c["ancho"] / 2 + 3.6, .2):
                x, y = p + n * d
                if en_casa(x, y, .36):
                    if suelo(x, y)[0] not in (None, *RODADA) and hasta_calzada(x, y) >= .4 and not en_casa(x, y, .28) and rep.libre(x, y, .4):
                        rep.ocupa(x, y, .4)
                        for k in range(int(azar.integers(1, 3))):
                            cx, cy = x + u[0] * .62 * k, y + u[1] * .62 * k
                            if suelo(cx, cy)[0] not in (None, *RODADA) and hasta_calzada(cx, cy) >= .4 and not en_casa(cx, cy, .28):
                                inst["cubo"].append(fila(cx, cy, float(azar.uniform(0, 360))))
                    break
# semáforos: solo en las calles grandes del borde (foto de Commercial Street, 1975); sitios de los de hoy
GRANDES = ("Commercial Street", "North Washington Street", "Cross Street")
for x, y in nodos("highway", "traffic_signals"):
    grande = [c for c in CALLES if c["nombre"] in GRANDES and c["L"].distance(Point(x, y)) < 6]
    if not grande or not ZONA.contains(Point(x, y)):
        continue
    p, u, _ = en_calle(grande[0], x, y)
    b = bordillo(grande[0], p, u, -1, .5)
    if b and rep.libre(b[0], b[1], .5) and all(math.dist(b[:2], (o[0], o[1])) > 24 for o in inst["semaforo"]):
        rep.ocupa(b[0], b[1], .5)
        inst["semaforo"].append(fila(b[0], b[1], rumbo(-u)))
# farol de San Leonardo (foto ca. 1980, Hanover con Prince)
c = min((c for c in CALLES if c["nombre"] == "Hanover Street"), key=lambda c: c["L"].distance(Point(22, -365)))
p, u, lado = en_calle(c, 22, -365)
for la in (lado, -lado):
    b = bordillo(c, p, u, la, .35)
    if b:
        inst["farol_leonard"].append(fila(*b))
        break

# ------------------------------------------------------------ señales: texturas
(AQUI / "tex").mkdir(exist_ok=True)
fu = lambda s: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", s)


def texto(d, caja, lineas, tinta):
    x0, y0, x1, y1 = caja
    alto = (y1 - y0) / len(lineas)
    for k, (t, s) in enumerate(lineas):
        while d.textlength(t, font=fu(s)) > x1 - x0 - 16:
            s -= 2
        d.text(((x0 + x1) / 2, y0 + alto * (k + .5)), t, font=fu(s), fill=tinta, anchor="mm")


im = Image.new("RGB", (1024, 512), (236, 234, 226))
d = ImageDraw.Draw(im)
ROJOT, TINTA = (168, 30, 28), (24, 24, 22)
UVS = {}


def panel(clave, x0, y0, x1, y1):
    UVS[clave] = (x0 / 1024, y0 / 512, x1 / 1024, y1 / 512)
    return (x0, y0, x1, y1)


for clave, x, lineas in (("np", 0, (("NO", 74), ("PARKING", 56), ("ANY TIME", 44))), ("lados", 170, (("NO", 62), ("PARKING", 46), ("EITHER SIDE", 30), ("ANY TIME", 36))),
                         ("limpieza", 340, (("NO PARKING", 30), ("TUE & THU", 34), ("12 TO 4 PM", 26), ("STREET CLEANING", 22))),
                         ("grua", 510, (("TOW ZONE", 34), ("NO", 56), ("STOPPING", 36)))):
    b = panel(clave, x, 0, x + 170, 256)
    d.rectangle((x + 6, 6, x + 164, 250), outline=ROJOT, width=5)
    texto(d, (x, 14, x + 170, 242), lineas, ROJOT)
b = panel("ow", 680, 0, 1024, 118)
d.rectangle(b, fill=TINTA)
d.polygon([(694, 40), (940, 40), (940, 14), (1010, 59), (940, 104), (940, 78), (694, 78)], fill=(240, 240, 236))
d.text((820, 59), "ONE WAY", font=fu(34), fill=TINTA, anchor="mm")
panel("despacio", 0, 256, 256, 512)
d.rectangle((0, 256, 256, 512), fill=(214, 164, 24))
texto(d, (40, 306, 216, 462), (("DRIVE", 30), ("SLOW", 66), ("CHILDREN", 30)), TINTA)
# nombres de calle: atlas aparte
nombres = sorted({n for _, _, cs in CR for n in cs})
an = Image.new("RGB", (1024, 64 * ((len(nombres) + 1) // 2)), (22, 46, 34))
da = ImageDraw.Draw(an)
UVN = {}
for k, n in enumerate(nombres):
    x, y = (k % 2) * 512, (k // 2) * 64
    t = n.upper().replace("STREET", "ST").replace("AVENUE", "AVE").replace("COURT", "CT").replace("PLACE", "PL").replace("SQUARE", "SQ")
    s = 44
    while da.textlength(t, font=fu(s)) > 488:
        s -= 2
    da.rectangle((x + 4, y + 4, x + 507, y + 59), outline=(226, 226, 214), width=3)
    da.text((x + 256, y + 32), t, font=fu(s), fill=(236, 236, 224), anchor="mm")
    UVN[n] = (x / 1024, y / an.height, (x + 512) / 1024, (y + 64) / an.height)
im.save(AQUI / "tex/senales.png")
an.save(AQUI / "tex/calles.png")

pz = Pieza("mobiliario")
TMP = AQUI / "_trabajo"
pz.dir = TMP
for slot, tex in (("mobiliario_senales", "tex/senales.png"), ("mobiliario_calles", "tex/calles.png")):
    pz.material(slot, tipo="opaco", color=tex, color_vertice=True, lado_m=1.0, media=[1, 1, 1], rugosidad=.55)


def uv(c):
    u0, v0, u1, v1 = c
    return [[[u0, v1], [u1, v1], [u1, v0], [u0, v0]]]


# señales con poste: el giro de la instancia pone +x hacia la calzada; la placa (plano y-z... x-z) se ve a lo largo de la acera
def placa(m, z, w, h, clave, c=.045):
    for s in (1, -1):
        m.plano(Marco((-w / 2 * s, -c * s, 0), (s, 0, 0)), 0, w, z, z + h, 0, "mobiliario_senales", UV=uv(UVS[clave]))


senales = {k: [] for k in ("np", "lados", "limpieza", "grua", "despacio")}
for i, c in enumerate(CALLES):
    for k, (p, u) in enumerate(a_lo_largo(c["L"], 34, float(azar.uniform(3, 20)))):
        s = bordillo(c, p, u, 1 if (k + i) % 2 else -1, .25)
        if not s or not rep.libre(s[0], s[1], .5):
            continue
        r = azar.random()
        clave = ("grua" if c["nombre"] == "Commercial Street" and r < .5 else "limpieza" if r < .2
                 else "despacio" if r < .3 and c["tipo"] == "residential" else "lados" if c["ancho"] < 6 else "np")
        rep.ocupa(s[0], s[1], .5)
        senales[clave].append(fila(*s))
for clave, lista in senales.items():
    if not lista:
        continue
    m = pz.malla("senal_" + clave, lista, colision="ninguna")
    m.barras((0, 0, 0), (0, 0, 2.75), .065, "c_acero", "#7f8385", lados=6)
    if clave == "despacio":
        u0, v0, u1, v1 = UVS[clave]
        um, vm = (u0 + u1) / 2, (v0 + v1) / 2
        for s in (1, -1):
            V = np.array([(0, -.05 * s, 1.98), (.42 * s, -.05 * s, 2.4), (0, -.05 * s, 2.82), (-.42 * s, -.05 * s, 2.4)])
            UV = np.array([[um, v1], [u1, vm], [um, v0], [u0, vm]])            # una por vértice
            m.malla_suelta(V, [(0, 1, 2), (0, 2, 3)], "mobiliario_senales", suave=0, UV=UV)
    else:
        placa(m, 2.2, .32, .46, clave)
# postes de cruce con los nombres, y ONE WAY en las calles de sentido único
oneway, esquinas = [], []
for x, y, cs in CR:
    a = list(cs.values())
    _, u0, _ = en_calle(a[0], x, y)
    sitio = None
    for r in (4.6, 6.0, 7.5, 9.0):
        for ang in (45, 135, 225, 315):
            t = math.radians(rumbo(u0) + ang)
            px, py = x + r * math.cos(t), y + r * math.sin(t)
            if suelo(px, py)[0] in PEATON and hasta_calzada(px, py) >= .4 and not en_casa(px, py, .3) and rep.libre(px, py, .3) and ZONA.contains(Point(px, py)):
                sitio = (px, py)
                break
        if sitio:
            break
    if not sitio:
        continue
    px, py = sitio
    rep.ocupa(px, py, .3)
    esquinas.append((px, py, cs, x, y))
    for c in a:
        if c["sentido_unico"]:
            oneway.append(fila(px, py, rumbo(en_calle(c, x, y)[1])))
            break
m = pz.malla("poste_cruce", [fila(px, py, 0) for px, py, *_ in esquinas], colision="ninguna")
m.torno((0, 0, 0), [(.1, 0), (.07, .25), (.045, .4), (.04, 3.05), (.07, 3.1), (0, 3.22)], "c_hierro", NEGRO, n=8)
if oneway:
    placa(pz.malla("senal_ow", oneway, colision="ninguna"), 2.45, .86, .29, "ow", c=.07)
m = pz.malla("rotulos_calle", colision="ninguna", sombra=False)
for px, py, cs, x, y in esquinas:
    z = suelo(px, py)[1]
    for k, (n, c) in enumerate(list(cs.items())[:2]):
        u = en_calle(c, x, y)[1]
        nn = np.array([-u[1], u[0]])
        for sg in (1, -1):
            o = np.array([px, py]) - u * .42 * sg - nn * .012 * sg
            m.plano(Marco((o[0], o[1], z), u * sg), 0, .84, 3.14 + .17 * k, 3.29 + .17 * k, 0, "mobiliario_calles", UV=uv(UVN[n]))

# ------------------------------------------------------------ modelos
if inst["farola_brazo"]:                                 # poste gris, brazo curvo largo y cabeza de cobra (Fleet, Endicott, Cross, 1975)
    m = pz.malla("farola_brazo", inst["farola_brazo"])
    m.torno((0, 0, 0), [(.17, 0), (.15, .45), (.115, .5), (.075, 7.2), (.06, 7.35)], "c_acero", GRIS, n=10)
    brazo = [(0, 0, 7.1), (.3, 0, 7.75), (.8, 0, 8.15), (1.5, 0, 8.36), (2.25, 0, 8.4)]
    m.barras(brazo[:-1], brazo[1:], .075, "c_acero", GRIS, lados=6)
    m.caja(Marco((2.2, 0, 0), (0, 1, 0)), -.14, .14, 8.29, 8.47, 0, .62, "c_acero", "#9a9e9b", sin="", bisel=.05)
    m.torno((2.6, 0, 8.18), [(0, 0), (.1, .03), (.12, .11)], "c_pintura", "#d9d6c4", n=10)
if inst["farola_bellota"]:                               # fuste oscuro y globo de bellota (Commercial Street en Union Wharf, 1975)
    m = pz.malla("farola_bellota", inst["farola_bellota"])
    m.torno((0, 0, 0), [(.24, 0), (.2, .5), (.13, .75), (.1, 1.0), (.07, 3.9), (.12, 4.0), (.09, 4.12)], "c_hierro", VERDE, n=12)
    m.torno((0, 0, 4.12), [(.12, 0), (.25, .14), (.27, .36), (.19, .56), (.07, .72), (0, .76)], "c_pintura", "#e9e4d0", n=14)
    m.torno((0, 0, 4.86), [(.08, 0), (.03, .08), (0, .2)], "c_hierro", VERDE, n=8)


def farol(m, alto):
    """Farol de gas de Boston: poste negro, linterna de cuatro caras con sombrerete."""
    m.torno((0, 0, 0), [(.15, 0), (.12, .35), (.075, .55), (.05, alto - .2), (.09, alto - .12), (.05, alto)], "c_hierro", NEGRO, n=10)

    def p(grados, r, z):
        a = math.radians(grados)
        return (r * math.cos(a), r * math.sin(a), z)

    for t in range(4):
        a, b = 90 * t + 45, 90 * t + 135
        m.barras(p(a, .14, alto), p(a, .27, alto + .52), .025, "c_hierro", NEGRO)
        m.barras(p(a, .27, alto + .52), p(b, .27, alto + .52), .028, "c_hierro", NEGRO)
        m.barras(p(a, .14, alto), p(b, .14, alto), .028, "c_hierro", NEGRO)
    m.torno((0, 0, alto + .53), [(.29, 0), (.13, .17), (.12, .26), (.15, .28), (.05, .38), (0, .46)], "c_hierro", NEGRO, n=4, suave=0)
    m.torno((0, 0, alto + .08), [(.02, 0), (.05, .12), (.04, .28), (0, .34)], "c_pintura", "#f3e3a8", n=6)


if inst["farol_gas"]:
    farol(pz.malla("farol_gas", inst["farol_gas"]), 2.75)
if inst["farol_leonard"]:
    farol(pz.malla("farol_leonard", inst["farol_leonard"]), 3.6)
m = pz.malla("hidrante_bos", inst["hidrante_bos"])        # cuerpo negro con capota amarilla (Washington Street North, 1975)
m.torno((0, 0, 0), [(.19, 0), (.19, .07), (.14, .09), (.13, .52), (.17, .54), (.17, .6)], "c_pintura", NEGRO, n=12)
m.torno((0, 0, .6), [(.155, 0), (.13, .1), (.07, .17), (.04, .18), (.04, .24), (0, .25)], "c_pintura", "#d7a418", n=12)
with m.en(0, 1):
    m.barras((-.2, 0, .4), (.2, 0, .4), .13, "c_pintura", NEGRO, lados=10)
    m.barras((0, 0, .34), (0, .22, .34), .19, "c_pintura", NEGRO, lados=10)
    m.barras((0, .22, .34), (0, .25, .34), .12, "c_pintura", "#d7a418", lados=8)
if inst["alarma"]:                                       # pedestal, caja roja FIRE y globo rojo encima (Cross Street, 1975)
    m = pz.malla("alarma", inst["alarma"])
    m.torno((0, 0, 0), [(.17, 0), (.14, .22), (.075, .4), (.07, 1.05), (.1, 1.12)], "c_hierro", "#26282a", n=10)
    f = Marco((0, -.2, 0), (0, 1, 0))                    # el frente mira a la calzada (+x)
    m.caja(f, 0, .4, 1.12, 1.78, -.14, .14, "c_pintura", ROJO, sin="")
    m.caja(f, -.04, .44, 1.78, 1.84, -.17, .17, "c_pintura", ROJO, sin="")
    m.torno((0, 0, 1.84), [(.2, 0), (.06, .14), (.045, .2)], "c_pintura", ROJO, n=4, suave=0)
    m.caja(f, .13, .27, 1.45, 1.62, .14, .16, "c_acero", "#c9c9c0", sin="")
    m.torno((0, 0, 2.0), [(.045, 0), (.04, .85)], "c_pintura", "#c8c4b6", n=8)
    m.torno((0, 0, 2.85), [(.05, 0), (.15, .06), (.19, .19), (.14, .33), (0, .38)], "c_pintura", "#c01f18", n=14)
m = pz.malla("papelera_hormigon", inst["papelera_hormigon"])   # hexagonal de hormigón con franja oscura (San Leonardo, ca. 1980)
m.torno((0, 0, 0), [(.33, 0), (.33, .08), (.36, .1), (.4, .86), (.43, .88), (.43, .96), (.3, .96), (.28, .8)], "c_hormigon", "#bdb8aa", n=6, suave=0)
m = pz.malla("cubo", inst["cubo"])                        # cubo metálico con tapa (Tileston Street)
m.torno((0, 0, 0), [(.23, 0), (.27, .68), (.29, .7), (.29, .73), (.2, .77), (.05, .79), (.05, .83), (0, .83)], "c_acero", "#6f7473", n=12)
AZUL = "#1d3f75"
m = pz.malla("buzon_usps", inst["buzon_usps"])            # buzón azul de tapa redonda (supuesto: sin foto en el barrio)
f = Marco((0, -.27, 0), (0, 1, 0))
for a, c_ in ((0, -.22), (.48, -.22), (0, .16), (.48, .16)):
    m.caja(f, a, a + .06, 0, .3, c_, c_ + .06, "c_pintura", AZUL, sin="abajo")
m.caja(f, 0, .54, .3, 1.0, -.24, .24, "c_pintura", AZUL, sin="")
for k in range(5):                                        # tapa abombada, a escalones
    h = .24 * math.sin(math.radians(18 * (k + 1)))
    r = .24 * math.cos(math.radians(18 * k))
    m.caja(f, 0, .54, 1.0 + .24 * math.sin(math.radians(18 * k)), 1.0 + h, -r, r, "c_pintura", AZUL, sin="abajo")
m = pz.malla("cabina_bell", inst["cabina_bell"])          # teléfono en poste (supuesto)
m.barras((0, 0, 0), (0, 0, 1.2), .09, "c_acero", "#9a9ea0", lados=8)
f = Marco((-.05, -.32, 0), (0, 1, 0))
for a0, a1 in ((0, .05), (.59, .64)):
    m.caja(f, a0, a1, 1.05, 1.95, -.05, .36, "c_acero", "#a9adaf", sin="")
m.caja(f, 0, .64, 1.95, 2.05, -.05, .36, "c_acero", "#a9adaf", sin="")
m.caja(f, 0, .64, 1.05, 1.95, -.08, -.05, "c_acero", "#8c9092", sin="")
m.caja(f, .17, .47, 1.3, 1.78, -.05, .08, "c_negro", "#161718", sin="")
m.caja(f, .1, .54, 2.05, 2.2, .1, .13, "c_pintura", "#24456e", sin="")
if inst["semaforo"]:                                      # poste y cabezas amarillas (Commercial Street, 1975)
    m = pz.malla("semaforo", inst["semaforo"])
    m.torno((0, 0, 0), [(.16, 0), (.11, .4), (.065, .45), (.06, 3.1)], "c_pintura", "#c29a1a", n=10)
    m.caja(Marco((0, -.17, 0), (0, 1, 0)), .01, .33, 3.0, 4.02, -.14, .14, "c_pintura", "#c29a1a", sin="")
    for k, col in enumerate(("#1f4a2c", "#5a4410", "#6e1612")):
        m.barras((.14, 0, 3.18 + .33 * k), (.17, 0, 3.18 + .33 * k), .22, "c_pintura", col, lados=10)

# ------------------------------------------------------------ comprobación: nada de la acera sobre la calzada, todo apoyado
malas = []
for nombre, lista in pz.inst.items():
    if nombre == "rotulos_calle":
        continue
    for i in lista:
        capa, z = suelo(i[0], i[1])
        if capa is None or capa in RODADA or abs(z - i[2]) > .02:
            malas.append((nombre, i[:3], capa, z))
        elif nombre == "hidrante_bos" and not .4 <= hasta_calzada(i[0], i[1]) <= .6:
            malas.append((nombre, i[:3], "a", hasta_calzada(i[0], i[1])))
assert not malas, f"{len(malas)} piezas mal puestas: {malas[:5]}"
pz.guardar(suelo=False)
usadas = set(json.loads((TMP / "instancias.json").read_text(encoding="utf-8"))["mallas"])
(TMP / "tex").mkdir(exist_ok=True)
for f in sorted(TMP.iterdir(), key=lambda f: f.suffix == ".json"):
    if f.is_file():
        os.replace(f, AQUI / f.name)
for f in AQUI.glob("*.glb"):
    if f.stem.split("_lod")[0] not in usadas:
        f.unlink()
shutil.rmtree(TMP)
(AQUI / "ESTADO.txt").write_text("v3\n", encoding="utf-8")
print({k: len(v) for k, v in inst.items()}, {k: len(v) for k, v in senales.items()}, "cruces", len(esquinas), "ow", len(oneway))
