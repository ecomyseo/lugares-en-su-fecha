"""Commercial Street, lado de tierra, frente al campo, el garaje de Hertz (n.º 600) y la central de Lincoln Wharf, como en 1981.

    python -X utf8 salida/commercial/gen.py

Fotos (D:/dev/fotos-epoca/boston-1981): aérea oblicua BPL 6h440x90z (c. 1976) para el frente del campo; diapositivas de 1975 para
Hertz y la central; 1986 para los hastiales de la central. Pruebas y supuestos en NOTAS.md.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
from kit import *          # noqa: E402,F401,F403
from cota import cota      # noqa: E402

R = Path("D:/dev/boston-1981")
AQUI = R / "salida/commercial"
(AQUI / "tex").mkdir(parents=True, exist_ok=True)
ED = json.loads((R / "datos/edificios.json").read_text(encoding="utf-8"))
ED = {e["id"]: e for e in (ED if isinstance(ED, list) else ED["edificios"])}
pz = Pieza("commercial")
az = np.random.default_rng(600)

LAD, PIEDRA, PINT, HIERRO, GRAN = "c_ladrillo_rojo", "c_piedra", "c_pintura", "c_hierro", "c_granito"


def z_de(p):
    return min(float(cota(x, y)) for x, y in p)


# ============================================================ rótulos

def rotulo_png(nombre, lineas, w, h, fondo, tinta):
    im = Image.new("RGB", (w, h), fondo)
    d = ImageDraw.Draw(im)
    alto = h // len(lineas)
    for i, t in enumerate(lineas):
        fu = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", int(alto * .72))
        while d.textlength(t, font=fu) > w * .92:
            fu = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", fu.size - 4)
        d.text(((w - d.textlength(t, font=fu)) / 2, i * alto + (alto - fu.size) / 2 - 4), t, font=fu, fill=tinta)
    im.save(AQUI / f"tex/{nombre}.png")
    return pz.material(f"commercial_{nombre}", tipo="opaco", color=f"tex/{nombre}.png", color_vertice=True, lado_m=1.0, media=[1, 1, 1])


HERTZ_ALTO = rotulo_png("hertz_alto", ["HERTZ", "TRUCK RENTAL"], 1024, 512, (222, 158, 44), (30, 28, 40))
HERTZ_BAJO = rotulo_png("hertz_bajo", ["HERTZ TRUCK RENTAL"], 1024, 96, (222, 172, 40), (25, 22, 20))


def cartel(m, f, a0, a1, b0, b1, ranura, c):
    m.plano(f, a0, a1, b0, b1, c, ranura, UV=[[[0, 1], [1, 1], [1, 0], [0, 0]]])


# ============================================================ ventanas repetidas

VENTANAS = {}


def ventana(f, a, b, w, h, tipo="g", c=-.12):
    k = (tipo, round(w, 2), round(h, 2), int(az.integers(0, 4)))
    VENTANAS.setdefault(k, []).append([*f.p(a, b, c), math.degrees(math.atan2(f.u[1], f.u[0])), 1])


def fabrica_ventanas():
    cortinas = [("visillo", .8), ("estor", .45), ("cortinas", .3), ("nada", 0)]
    for (tipo, w, h, var), inst in VENTANAS.items():
        m = pz.malla(f"ven_{tipo}_{int(w * 100)}x{int(h * 100)}_{var}", inst, colision="no", pantallas=(1.0, .1, .03))
        f, hu = Marco((0, 0, 0), (1, 0)), Hueco(0, 0, w, h, prof=0.0)
        if tipo == "g":                                              # guillotina de marco claro
            m.ventana(f, hu, "guillotina", "#d9d4c6", marco=.07, hoja=.045, cortina=cortinas[var])
        elif tipo == "o":                                            # marco oscuro
            m.ventana(f, hu, "guillotina", "#35322e", marco=.075, hoja=.045, cortina=cortinas[var])
        elif tipo == "i":                                            # industrial: retícula de acero
            m.ventana(f, hu, "fija", "#33403a", paneles=(max(2, int(w / .5)), max(2, int(h / .55))), marco=.06, cortina=("nada", 0))


def puerta_tienda(m, f, a0, a1, b0, alto, marco, col_muro):
    """Bajo comercial: puerta y escaparate en un frente pintado."""
    L = a1 - a0
    p = Hueco(a0 + .75, b0 + .05, 1.0, alto - .7, prof=.3)
    e = Hueco((a0 + 1.5 + a1 - .25) / 2, b0, max(.9, L - 1.75), alto - .65, prof=.18)
    m.muro(f, a0, a1, b0 - 1.0, b0 + alto, [p, e], PINT, col_muro)
    m.puerta(f, p, 1, marco, PINT, montante=.4)
    m.escaparate(f, e, marco, lunas=max(1, int(e.w / 1.6)), zocalo=.6, color_zocalo=marco)


# ============================================================ bajos, distintos en cada casa
# (peso de ancho, tipo, color, color del toldo). Lo legible en la aérea de c. 1976: marquesina corrida del 498, imposta blanca
# del 484, portal claro junto al 480. El reparto de puertas y escaparates, los colores y las persianas son SUPUESTOS.
BAJOS = {
    350: [(1, "puerta", "#4a2f22"), (3, "escaparate", "#d6cfbc", "#7a2e26")],
    346: [(2, "escaparate", "#dad6c8"), (1, "puerta", "#dad6c8"), (1.3, "ventana", "#3b4a40"), (1.3, "ventana", "#3b4a40"), (1.6, "persiana", "#8b8d88")],
    344: [(1, "puerta", "#2e3f52"), (1.2, "ventana", "#d8d2c2"), (2, "escaparate", "#d8d2c2")],
    341: [(2.4, "escaparate", "#27443a", "#2f5a44"), (1, "puerta", "#27443a")],
    338: [(1, "puerta", "#3b2418"), (2.4, "persiana", "#6e706c")],
    339: [(2, "escaparate", "#6a241f"), (1, "puerta", "#6a241f"), (.9, "ventana", "#6a241f")],
    336: [(2, "escaparate", "#1f2c24"), (1.4, "porton", "#5a3a22"), (2, "escaparate", "#1f2c24"), (1, "puerta", "#1f2c24"), (2, "persiana", "#3f4a44"), (2, "escaparate", "#2c3a30")],
    "536": [(1, "puerta", "#4a3222"), (1.2, "ventana", "#cfc8b6"), (2, "escaparate", "#1f2f45")],
    "540_baja": [(1, "puerta", "#33413a"), (1.6, "persiana", "#9a9890")],
    "544": [(2, "escaparate", "#cfc9b8", "#31435e"), (1, "puerta", "#5a1f1c"), (1.6, "ventana", "#b7b1a0")],
    "556": [(2, "persiana", "#55594f"), (1, "puerta", "#2b2b2b"), (2.6, "escaparate", "#3a3632"), (1, "puerta", "#6b4a2c"), (2, "ventana", "#b8b2a2")],
}


def bajo(m, f, L, alto, partes, muro):
    """Planta baja de una casa: cada hueco con lo suyo."""
    total = sum(p[0] for p in partes)
    x, hs = .15, []
    for peso, tipo, color, *toldo in partes:
        w = (L - .3) * peso / total
        a = x + w / 2
        if tipo == "puerta":
            h = Hueco(a, .1, min(1.15, w - .2), min(2.85, alto - .45), prof=.3)
        elif tipo == "ventana":
            h = Hueco(a, .9, min(1.5, w - .3), min(2.0, alto - 1.3), prof=.18)
        elif tipo == "porton":
            h = Hueco(a, .05, min(2.3, w - .2), alto - .5, flecha=.45, prof=.35)
        else:
            h = Hueco(a, .05, w - .3, alto - .65, prof=.22)
        hs.append((h, tipo, color, toldo, x, w))
        x += w
    for x_ in (.0, L - .0):                                          # zócalo de los extremos
        m.caja(f, max(0, x_ - .16), min(L, x_ + .16), -.3, .42, 0, .09, "c_granito", "#8f8a80", sin=("abajo",))
    with m.en(0, 1):
        m.bajante(f, L - .09, .1, alto + 8.0, "c_pintura", "#4d4f4b", c=.06, d=.09)
    m.muro(f, 0, L, -1.0, alto, [h[0] for h in hs], PINT if muro != LAD else LAD, "#4a4238" if muro != LAD else "#7a4033")
    for h, tipo, color, toldo, x0, w in hs:
        a0, a1 = h.a - h.w / 2, h.a + h.w / 2
        with m.en(0, 1):                                             # paño pintado del local, alrededor de su hueco
            for b0, b1, c0, c1 in ((0, alto - .3, x0 + .02, a0), (0, alto - .3, a1, x0 + w - .02), (h.b + h.h, alto - .3, a0, a1)):
                if c1 - c0 > .03 and b1 - b0 > .03:
                    m.caja(f, c0, c1, b0, b1, 0, .035, PINT, color)
        if tipo == "puerta":
            m.puerta(f, h, 1, color, PINT, montante=.45)
            m.escalones(f, a0 - .1, a1 + .1, -.05, .1, .3, "c_granito", "#a29e96")
        elif tipo == "porton":
            m.puerta(f, h, 2, color, "c_madera", paneles=((.08, .45, 0), (.52, .94, 0)))
        elif tipo == "ventana":
            m.ventana(f, h, "guillotina", "#d9d4c6", paneles=(2, 1), marco=.08)
            m.alfeizar(f, h, PIEDRA, "#bdb6a6")
        elif tipo == "escaparate":
            m.escaparate(f, h, color, lunas=max(1, int(h.w / 1.5)), zocalo=.62, color_zocalo=color, montante=.55)
        else:                                                        # persiana metálica bajada, de lamas
            m.plano(f, a0, a1, h.b, h.b + h.h, -h.prof, "c_acero", color)
            with m.en(0):
                for y in np.arange(h.b + .12, h.b + h.h - .35, .16):
                    m.caja(f, a0, a1, y, y + .05, -h.prof, -h.prof + .035, "c_acero", color)
            m.caja(f, a0 - .08, a1 + .08, h.b + h.h - .32, h.b + h.h, -h.prof, .06, "c_acero", "#77756e")
        if tipo in ("puerta", "porton"):                             # portal: jambas y dintel de granito, umbral y buzón
            m.recercado(f, h, .16, .09, slot="c_granito", color="#aaa59b", hasta_abajo=True)
            m.caja(f, a0 - .2, a1 + .2, -.3, .12, -.05, .34, "c_granito", "#9c978d", sin=("abajo",), bisel=.015)
            with m.en(0):
                m.caja(f, -.13 + h.a, .13 + h.a, h.b + 1.05, h.b + 1.12, -h.prof + .07, -h.prof + .09, "c_bronce", "#8a7440")
        # zócalo de granito entre hueco y hueco
        for c0, c1 in ((x0, a0 - (.16 if tipo in ("puerta", "porton") else 0)), (a1 + (.16 if tipo in ("puerta", "porton") else 0), x0 + w)):
            if c1 - c0 > .04:
                m.caja(f, c0, c1, -.3, .42, 0, .08, "c_granito", "#8f8a80", sin=("abajo",), bisel=.012)
        if toldo:
            m.toldo(f, a0 - .15, a1 + .15, h.b + h.h - .05, .95, .55, color=toldo[0])


# ============================================================ casas del frente del campo (aérea de c. 1976)

FRENTE = np.array([.43, .90])          # hacia dónde miran las fachadas de Commercial St frente al campo


def casa(ide, pol, alto, plantas, ejes, color, estilo="lisa", tienda="#2f2c28", alto_bajo=4.0, escape=False, marco="g", lado=None):
    """Una casa: fachada principal según foto; lados y espalda de ladrillo con pocas ventanas."""
    m = pz.malla(f"casa_{ide}")
    pol = np.asarray(pol, float)
    pr = pol @ FRENTE                                                # el pie de la casa es la acera de delante, no el punto más bajo
    b = float(np.mean([float(cota(*q)) for q in pol[pr > pr.max() - 2.5]]))
    paso = (alto - alto_bajo - .6) / (plantas - 1)
    slot = PINT if estilo == "pintada" else LAD
    for f, L in marcos_de(pol, b):
        n = np.array([f.n[0], f.n[1]]) if abs(f.n[2]) < .5 else np.array([f.n[0], f.n[2]])
        delante = n @ FRENTE > .75 or (lado is not None and n @ lado > .65)
        if L < .9:
            m.muro(f, 0, L, -1.2, alto, [], slot, color)
            continue
        if not delante:
            hs = []
            if L > 5:
                k = max(1, int(L / 4.5))
                for i in range(k):
                    for p in range(plantas - 1):
                        hs.append(Hueco(L * (i + .5) / k, alto_bajo + p * paso + .7, .85, min(1.5, paso - 1.1), prof=.12))
            m.muro(f, 0, L, -1.2, alto, hs, LAD, "#7c4536", orla=0)
            for h in hs:
                ventana(f, h.a, h.b, h.w, h.h, "o")
            m.caja(f, 0, L, alto, alto + .25, -.3, .06, PIEDRA, "#a8a296", sin=())
            continue
        k = max(1, int(round(ejes * L / max(L, 1)))) if lado is None or n @ FRENTE > .75 else max(1, int(L / 2.4))
        eje = L / k
        hs = []
        for p in range(plantas - 1):
            y = alto_bajo + p * paso
            for i in range(k):
                a = eje * (i + .5)
                if estilo == "arcos":
                    w = min(1.7, eje - .55)
                    hs.append(Hueco(a, y + .55, w, paso - .95, flecha=w / 2, prof=.22))
                elif estilo == "pares":
                    w = min(.78, eje / 2 - .2)
                    hs += [Hueco(a - w / 2 - .09, y + .75, w, paso - 1.3, prof=.14), Hueco(a + w / 2 + .09, y + .75, w, paso - 1.3, prof=.14)]
                else:
                    hs.append(Hueco(a, y + .75, min(1.05, eje - .65), min(1.85, paso - 1.15), prof=.14))
        m.muro(f, 0, L, alto_bajo, alto, hs, slot, color)
        for h in hs:
            if estilo == "arcos":
                m.ventana(f, h, "guillotina", "#242a26", paneles=(1, 2), marco=.08)
                m.recercado(f, h, .2, .07, slot=LAD, color="#6c3428", hasta_abajo=False)
                m.alfeizar(f, h, PIEDRA, "#a9a294")
            else:
                ventana(f, h.a, h.b, h.w, h.h, marco)
                m.dintel(f, h, .2, PIEDRA, "#cfc8b8", .04, .08)
                m.alfeizar(f, h, PIEDRA, "#c4bdae")
        bajo(m, f, L, alto_bajo, BAJOS[ide], LAD if estilo == "lisa" else PINT)
        if estilo == "arcos":                                        # impostas entre pisos, marquesina corrida y columnas de fundición verde
            for p in range(plantas - 1):
                m.cornisa(f, 0, L, alto_bajo + (p + 1) * paso - .16, IMPOSTA, .16, .22, PIEDRA, "#9d968a")
            m.caja(f, -.05, L + .05, alto_bajo - .28, alto_bajo - .12, 0, 1.05, PINT, "#c9c5b8", sin=())
            for i in range(k + 1):
                a = min(max(i * eje, .12), L - .12)
                m.columna(f, a, -.05, alto_bajo - .25, .09, slot=HIERRO, color="#1f2c24", c=.09)
        else:
            m.cornisa(f, 0, L, alto_bajo - .18, IMPOSTA, .22 if estilo != "pares" else .5, .3, PINT, "#d8d2c2")
        m.cornisa(f, 0, L, alto - .55, CORNISA, .45, .6, PINT if estilo != "arcos" else PIEDRA, "#5a4a40" if estilo != "pintada" else "#d9d4c6", dentellon=.12)
        if estilo == "galerias":                                     # galerías de hierro corridas en los dos tercios del este
            m.escalera_incendios(f, .15, L * .66, [alto_bajo + p * paso + .15 for p in range(plantas - 1)], .9)
        if escape:
            m.escalera_incendios(f, eje * .15, min(L - .1, eje * 1.9), [alto_bajo + p * paso + .55 for p in range(plantas - 1)], .85)
    z = b + alto
    m.tri(np.column_stack([pol, np.full(len(pol), z - .35)])[triangular(pol)], "c_cubierta", varia("#4a4744", .12, az))
    remates(m, pol, z - .35)


def remates(m, pol, z):
    """Casetón de escalera, chimeneas y antenas en la azotea (sitios supuestos)."""
    from matplotlib.path import Path as Camino
    cam, lo, hi = Camino(pol), pol.min(0), pol.max(0)
    Q = [q for q in lo + az.random((80, 2)) * (hi - lo) if all(cam.contains_point(q + d) for d in ((1.1, 1.1), (-1.1, -1.1), (1.1, -1.1), (-1.1, 1.1)))]
    puestos = []
    for q in Q:
        if all(np.hypot(*(q - o)) > 2.8 for o in puestos):
            puestos.append(q)
    for j, q in enumerate(puestos[:4]):
        f = Marco((q[0], q[1], z), (-.9, .43))
        if j == 0:
            m.caja(f, -.9, .9, 0, 2.1, -.8, .8, LAD, "#77422f", sin=("abajo",))
            m.caja(f, -.98, .98, 2.1, 2.2, -.88, .88, "c_cubierta", "#3b3835", sin=())
        else:
            m.caja(f, -.3, .3, 0, 1.3, -.22, .22, LAD, "#6e3527", sin=("abajo",))
            with m.en(0):
                m.barras(f.p([.0], [1.3], [0]), f.p([.0], [2.9], [0]), .025, HIERRO, "#777777")


def rect(p0, p1, fondo):
    """Huella de una casa a partir de su frente (p0 a la izquierda mirando desde la calle) y su fondo."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([u[1], -u[0]])                                      # hacia dentro
    if n[1] > 0:
        n = -n
    return np.array([p0, p1, p1 + n * fondo, p0 + n * fondo])


def antihorario(p):
    p = np.asarray(p, float)
    x, y = p[:, 0], p[:, 1]
    return p if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else p[::-1]


def cas(ide, pol, *a, **k):
    casa(ide, antihorario(pol), *a, **k)


# de este a oeste (de izquierda a derecha mirando desde el campo)
cas(350, rect((64.7, -118.7), (55.8, -114.4), 9), 13.2, 4, 4, "#7a3f31", tienda="#2b2a27", escape=True)
cas(346, rect((39.0, -106.3), (24.0, -99.0), 7.5), 19.2, 6, 7, "#b6ad9b", estilo="galerias", tienda="#4a453d", alto_bajo=3.6, marco="o")
cas(344, rect((24.0, -99.0), (16.6, -95.4), 13), 17.0, 5, 4, "#d3ccba", estilo="pintada", tienda="#3a3631", marco="o")
cas(341, rect((16.6, -95.4), (8.6, -92.6), 16), 14.2, 4, 3, "#6e382c", tienda="#27292a", escape=True)
cas(338, rect((8.6, -92.6), (1.8, -89.6), 16), 15.6, 4, 3, "#633127", tienda="#3b2a22")
cas(339, rect((1.8, -89.6), (-4.8, -87.8), 13), 15.4, 4, 3, "#74392c", tienda="#2a332c")
cas(336, [(-4.8, -87.8), (-20.9, -82.6), (-33.0, -102.3), (-24.1, -106.9), (-16.9, -109.7)], 17.0, 4, 6, "#8a4534",
    estilo="arcos", tienda="#1f2b23", alto_bajo=4.4, lado=np.array([-.86, .5]))

# grupo del 536-556 (esquina de Snow Hill), al oeste de Copp's Hill Terrace; sitios medidos en la aérea
cas("536", rect((-100.2, -55.9), (-109.4, -55.0), 7.5), 14.3, 5, 4, "#713a2c", tienda="#2a2724")
cas("540_baja", rect((-123.7, -47.6), (-129.4, -47.2), 11), 9.6, 3, 2, "#b9b2a2", estilo="pintada", alto_bajo=3.4)
cas("544", rect((-129.4, -47.2), (-139.8, -46.4), 12), 13.0, 5, 3, "#d8d5ca", estilo="pintada", escape=True, marco="o", alto_bajo=3.2)
cas("556", rect((-140.6, -46.4), (-155.6, -46.8), 10), 13.4, 4, 8, "#7d3d2f", tienda="#2d2b28", alto_bajo=3.8)

# el cuerpo alto y estrecho con el gran arco ciego, entre el 536 y las casas bajas
m = pz.malla("arco_540")
pol = antihorario(rect((-118.2, -52.0), (-123.7, -47.6), 9))
b = z_de(pol)
for f, L in marcos_de(pol, b):
    frente = np.array([f.n[0], f.n[1]]) @ np.array([.6, .8]) > .7
    hs = [Hueco(L / 2, 3.2, L - 2.2, 11.0, flecha=(L - 2.2) / 2, prof=.55)] if frente else []
    m.muro(f, 0, L, -1.2, 16.7, hs, LAD, "#5f342a")
    for h in hs:
        m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -.55, LAD, "#3b2620")
        m.recercado(f, h, .3, .08, slot=LAD, color="#70392b", hasta_abajo=False)
    m.caja(f, -.05, L + .05, 16.7, 17.0, -.3, .1, PIEDRA, "#a49d90", sin=())
m.tri(np.column_stack([pol, np.full(4, b + 16.6)])[triangular(pol)], "c_cubierta", "#3f3c39")

# valla publicitaria del solar (el anuncio no se lee en la foto: panel sin texto) y la del extremo oeste del n.º 498
for nombre, p0, p1, z0 in (("valla_solar", (-109.8, -50.5), (-117.6, -50.3), 2.0), ("valla_498", (-21.6, -82.0), (-25.2, -80.8), 3.4)):
    m = pz.malla(nombre)
    f = Marco.entre(p0, p1, float(cota(*p0)))
    L = float(np.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    m.caja(f, 0, L, z0, z0 + 3.4, -.12, 0, PINT, "#e4e1d6", sin=())
    m.caja(f, -.1, L + .1, z0 - .12, z0, -.14, .05, PINT, "#3f4a42", sin=())
    m.caja(f, -.1, L + .1, z0 + 3.4, z0 + 3.52, -.14, .05, PINT, "#3f4a42", sin=())
    for a in (.4, L / 2, L - .4):
        m.caja(f, a - .08, a + .08, -.5, z0, -.22, -.08, "c_madera", "#4b3b2c", sin=("abajo",))

# ============================================================ n.º 600: garaje de Hertz (diapositiva de 1975)

m = pz.malla("hertz_600")
e = ED[314]
pol = antihorario([(-233.1, -112.0), (-274.4, -158.6), (-231.6, -223.0), (-165.1, -177.5), (-227.4, -106.9)])
b = z_de(pol)
HORM = "#b8b2a4"
for f, L in marcos_de(pol, b):
    if L < 12:
        m.muro(f, 0, L, -1.2, 13.5, [], "c_hormigon", HORM)
        m.caja(f, 0, L, 13.5, 14.3, -.25, .05, "c_hormigon", HORM, sin=())
        continue
    k = max(2, int(round(L / 7.4)))
    paso = L / k
    hs, bajos = [], []
    for i in range(k):
        a = paso * (i + .5)
        for y in (5.3, 9.5):
            hs.append(Hueco(a, y, paso - .95, 2.75, prof=.2))
        if i % 3 == 1:
            bajos.append(Hueco(a, .05, min(4.2, paso - 1.2), 3.6, prof=.45))
        elif i % 3 == 2:
            bajos.append(Hueco(a, 1.4, 1.6, 1.5, prof=.18))
    m.muro(f, 0, L, 4.4, 13.5, hs, "c_hormigon", HORM)
    m.muro(f, 0, L, -1.2, 4.4, bajos, "c_estuco", "#dcd9ce")
    for h in hs:
        n = max(1, int(round(h.w / 1.6)))
        for j in range(n):
            ventana(f, h.a - h.w / 2 + h.w / n * (j + .5), h.b, h.w / n - .04, h.h, "i", -.18)
        m.caja(f, h.a - h.w / 2, h.a + h.w / 2, h.b - .1, h.b, -.2, .06, "c_hormigon", "#c4beb0")
        with m.en(0):
            for j in az.choice(n, size=min(n, int(az.integers(0, 3))), replace=False):        # hojas abatidas hacia fuera
                x = h.a - h.w / 2 + h.w / n * (j + .5)
                m.cuad([f.p([x - .55, x + .55, x + .55, x - .55], [h.b + 1.15, h.b + 1.15, h.b + 1.85, h.b + 1.85], [.3, .3, -.14, -.14])], PINT, "#2c3632")
    for h in bajos:
        if h.h > 2:
            m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -.45, "c_negro", "#15161a")
        else:
            m.ventana(f, h, "fija", "#33403a", paneles=(2, 2))
    for i in range(k + 1):                                           # machones de hormigón que mandan en la fachada
        a = min(max(i * paso, .38), L - .38)
        m.caja(f, a - .36, a + .36, 4.4, 13.55, 0, .16, "c_hormigon", "#c2bcae", bisel=.02)
    for y in (4.45, 8.25, 12.45):                                    # paños de ladrillo entre pisos
        for i in range(k):
            m.plano(f, paso * i + .42, paso * (i + 1) - .42, y - (.0 if y < 5 else .05), y + .8, .004, LAD, "#7a4a3c")
    m.cornisa(f, 0, L, 13.3, IMPOSTA, .22, .28, "c_hormigon", "#c6c0b2")
    m.caja(f, 0, L, 13.55, 14.35, -.25, .08, "c_hormigon", HORM, sin=("abajo",))
    m.caja(f, L / 2 - paso * .5, L / 2 + paso * .5, 14.35, 14.9, -.2, .1, "c_hormigon", HORM, sin=("abajo",))    # remate central
    nor = np.array([f.n[0], f.n[1]])
    if nor @ np.array([.65, .76]) > .8:                              # frente a Commercial St: los rótulos de la foto
        for y0, y1, a0, a1 in ((3.75, 4.65, L - 25, L - 3),):
            m.caja(f, a0, a1, y0, y1, 0, .2, PINT, "#deac28")
            cartel(m, f, a0, a1, y0, y1, HERTZ_BAJO, .205)
        cartel(m, f, L * .36, L * .36 + 1.8, 2.5, 2.95, HERTZ_BAJO, .02)
        for x in (L * .26 - 4.0, L * .26 + 4.0, L * .26):            # rótulo de azotea sobre celosía
            m.barras(f.p([x], [13.8], [-.9]), f.p([x], [16.2], [-.9]), .14, HIERRO, "#2a2a2a")
            m.barras(f.p([x], [13.8], [-2.4]), f.p([x], [16.2], [-.9]), .1, HIERRO, "#2a2a2a")
        m.caja(f, L * .26 - 4.6, L * .26 + 4.6, 16.0, 20.4, -.95, -.82, PINT, "#de9e2c", sin=())
        cartel(m, f, L * .26 - 4.6, L * .26 + 4.6, 16.0, 20.4, HERTZ_ALTO, -.815)
m.tri(np.column_stack([pol, np.full(len(pol), b + 13.6)])[triangular(pol)], "c_cubierta", "#3c3c3b")     # asfalto: aparcamiento en la cubierta
from matplotlib.path import Path as Camino          # noqa: E402
dentro = Camino(pol)
with m.en(0, 1):                                  # rayas de las plazas (reparto SUPUESTO), en filas paralelas al frente de Commercial
    u, v = np.array([.66, -.75]), np.array([.75, .66])
    for d_ in np.arange(-55, 56, 16.0):
        for s_ in np.arange(-55, 56, 2.7):
            a, z_ = np.array([-220.0, -163.0]) + u * s_ + v * d_, b + 13.62
            c_ = a + v * 5.0
            if all(dentro.contains_point(q, radius=-1.5) and dentro.contains_point(q + u * 1.5) and dentro.contains_point(q - u * 1.5) for q in (a, c_)):
                m.cuad([[[*(a - u * .06), z_], [*(a + u * .06), z_], [*(c_ + u * .06), z_], [*(c_ - u * .06), z_]]], "c_pintura", "#b9b7ae")
f = Marco((-215, -150, b + 13.6), (1, 0))
m.torno((-205.0, -168.0, b + 13.6), [(.45, 0), (.45, 4.2), (.55, 4.3), (.55, 4.6), (.4, 4.6)], HIERRO, "#232323", n=12)

# ============================================================ central de Lincoln Wharf (1975 y 1986)

m = pz.malla("central_lincoln")
pol = antihorario([(297.0, -307.0), (357.0, -308.0), (358.5, -262.0), (283.0, -260.0)])
b = max(z_de(pol), 2.0)
CUERPO, OSCURO, BLANCA, ACERO = "#8c4434", "#6f352a", "#d6cfbd", "#2e3430"
ALERO = 24.0


def arco(f, a, b0, w, alto, prof=.45):
    return Hueco(a, b0, w, alto, flecha=w / 2, prof=prof)


def ventanal(m, f, h, travesanos=4):
    """Gran ventana de arco: retícula de acero, paños macizos entre pisos, triple rosca de ladrillo y clave blanca."""
    m.ventana(f, h, "fija", ACERO, paneles=(max(3, int(h.w / .6)), max(6, int(h.h / .9))), marco=.14, cortina=("nada", 0))
    with m.en(0, 1):
        for j in range(1, travesanos):
            y = h.b + (h.h - h.flecha) * j / travesanos
            m.caja(f, h.a - h.w / 2, h.a + h.w / 2, y - .22, y + .22, -h.prof, -h.prof + .14, PINT, ACERO)
        for x in (-h.w / 6, h.w / 6):
            m.caja(f, h.a + x - .08, h.a + x + .08, h.b, h.b + h.h - h.flecha * .12, -h.prof, -h.prof + .16, PINT, ACERO)
    for k, (s, v) in enumerate(((.02, .05), (.32, .1), (.62, .15))):
        m.recercado(f, h, .28, v, slot=LAD, color=OSCURO if k != 1 else CUERPO, separa=s, hasta_abajo=False)
    m.caja(f, h.a - .25, h.a + .25, h.b + h.h - .05, h.b + h.h + 1.1, 0, .2, PIEDRA, BLANCA, bisel=.03)
    m.alfeizar(f, h, PIEDRA, BLANCA, .15, .25, .2)


def impostas(m, f, a, w, y):
    for s in (-1, 1):
        x = a + s * (w / 2 + .5)
        m.caja(f, x - .55, x + .55, y, y + .45, 0, .14, PIEDRA, BLANCA)


def zocalo_piedra(m, f, L, huecos):
    m.muro(f, 0, L, -1.5, 5.6, huecos, LAD, CUERPO)
    for h in huecos:
        m.ventana(f, h, "fija", ACERO, paneles=(3, 3), marco=.1, cortina=("nada", 0))
        m.recercado(f, h, .24, .07, slot=LAD, color=OSCURO, hasta_abajo=False)
    m.sillares(f, 0, L, -.5, 1.3, .6, 1.4, GRAN, "#8f897e", huecos=huecos)
    m.cornisa(f, 0, L, 5.35, IMPOSTA, .3, .55, PIEDRA, BLANCA)


def rombos(m, f, a0, a1, y0, y1, paso, c=.05):
    """Celosía de ladrillo en rombos, en relieve."""
    with m.en(0, 1):
        x = a0
        while x + paso <= a1 + .01:
            y = y0
            while y + paso <= y1 + .01:
                P = [f.p(x, y + paso / 2, c), f.p(x + paso / 2, y, c), f.p(x + paso, y + paso / 2, c), f.p(x + paso / 2, y + paso, c)]
                m.barras(P, P[1:] + P[:1], .11, LAD, "#a85a44")
                y += paso
            x += paso


for f, L in marcos_de(pol, b):
    n = np.array([f.n[0], f.n[1]])
    if n[0] < -.6:                                                   # oeste: fachada a Commercial St (1975, Union Wharf)
        ejes = [L * t for t in (.13, .37, .63, .87)]
        w = L * .15
        grandes = [arco(f, ejes[i], 6.4, w, 16.0) for i in (1, 3)]
        ciegos = [arco(f, ejes[i], 6.4, w, 16.0, .2) for i in (0, 2)]
        chicas = [Hueco(x, y, .9, 2.1, prof=.2) for x in (L * .02 + .8, L * .25, L * .5, L * .75, L * .98 - .8) for y in (8.0, 17.0)]
        m.muro(f, 0, L, 5.6, ALERO + 3.0, grandes + ciegos + chicas, LAD, CUERPO)
        zocalo_piedra(m, f, L, [arco(f, ejes[i], .9, 2.2, 3.0, .3) for i in (0, 2, 3)])
        for h in grandes:
            ventanal(m, f, h)
            impostas(m, f, h.a, h.w, 6.4 + h.h - h.flecha)
        for h in ciegos:
            m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -.2, LAD, "#934936")
            for k, v in ((.02, .05), (.34, .1)):
                m.recercado(f, h, .28, v, slot=LAD, color=OSCURO, separa=k, hasta_abajo=False)
            impostas(m, f, h.a, h.w, 6.4 + h.h - h.flecha)
            x0, x1 = h.a - h.w * .34, h.a + h.w * .34
            m.aro(f, x0, x1, 7.6, 16.4, .22, -.08, -.2, LAD, OSCURO)
            rombos(m, f, x0 + .25, x1 - .25, 7.9, 16.1, (x1 - x0 - .5) / 2, -.14)
            y = 7.0 + h.h - h.flecha + 1.6                            # medallón redondo
            t = np.linspace(0, 2 * math.pi, 25)
            P = f.p(h.a + 1.25 * np.cos(t), y + 1.25 * np.sin(t), -.13)
            m.barras(P[:-1], P[1:], .22, LAD, OSCURO)
        for h in chicas:
            ventana(f, h.a, h.b, h.w, h.h, "o", -.2)
            m.dintel(f, h, .35, PIEDRA, BLANCA, .06, .1)
        # portada con frontón bajo el primer paño ciego
        x = ejes[2]
        h = Hueco(x, .1, 2.0, 3.3, prof=.3)
        m.plano(f, x - 1.0, x + 1.0, .1, 3.4, .03, "c_madera", "#3a2a22")
        for s in (-1.35, 1.35):
            m.pilastra(f, x + s - .25, x + s + .25, -.1, 3.7, .2, PIEDRA, BLANCA)
        m.fronton(f, x - 1.9, x + 1.9, 3.7, 1.1, PIEDRA, BLANCA, .4)
        rombos(m, f, .6, L - .6, ALERO - .4, ALERO + 2.0, 1.2)
        m.cornisa(f, 0, L, ALERO - .9, IMPOSTA, .35, .45, PIEDRA, BLANCA)
        m.cornisa(f, 0, L, ALERO + 2.5, IMPOSTA, .4, .55, PIEDRA, BLANCA)
    elif n[0] > .6:                                                  # este: dos hastiales escalonados sobre el agua (1986)
        for k in range(2):
            x0, w = k * L / 2, L / 2
            c = x0 + w / 2
            hs = [arco(f, c + s * w * .24, 6.4, w * .16, 10.0, .3) for s in (-1, 0, 1)]
            hs += [Hueco(c + s * w * .1, y, 1.3, 1.9, prof=.2) for s in (-3, -1, 1, 3) for y in (18.2, 21.0)]
            m.muro(f, x0, x0 + w, 5.6, ALERO, hs, LAD, CUERPO)
            for h in hs:
                if h.flecha:
                    ventanal(m, f, h, 3)
                else:
                    ventana(f, h.a, h.b, h.w, h.h, "o", -.2)
                    m.dintel(f, h, .28, PIEDRA, BLANCA, .05, .08)
            q = np.array([[x0, ALERO], [x0 + w, ALERO], [x0 + w, ALERO + .9], [c + 3.0, ALERO + 6.0], [c + 3.0, ALERO + 7.5], [c - 3.0, ALERO + 7.5], [c - 3.0, ALERO + 6.0], [x0, ALERO + .9]])
            T = triangular(q)
            m.tri(f.p(q[:, 0], q[:, 1], 0)[T], LAD, CUERPO, marco=f)
            m.tri(f.p(q[:, 0], q[:, 1], -.4)[T][:, ::-1], LAD, OSCURO, marco=f)
            for i in range(2, 8):
                p0, p1 = q[i], q[(i + 1) % 8]
                m.barras([f.p(p0[0], p0[1], -.2)], [f.p(p1[0], p1[1], -.2)], .5, PIEDRA, "#a79a8a")
            h = arco(f, c, ALERO + 1.4, 2.2, 1.8, .05)
            m.cristal(f, 0, 0, 0, 0, .02, (c - 1.1, c + 1.1, h.b, h.b + h.h), contorno=np.vstack([[c - 1.1, h.b], [c + 1.1, h.b], h.arco(10)[::-1]]), cortina=("nada", 0))
            m.recercado(f, h, .22, .08, slot=LAD, color=OSCURO, hasta_abajo=False)
        zocalo_piedra(m, f, L, [Hueco(L * (i + .5) / 8, 1.8, 2.0, 2.2, prof=.3) for i in range(8)])
    else:                                                            # norte y sur: orden gigante de arcos (1975) y dos filas encima
        k = int(L / 6.2)
        p = L / k
        grandes = [arco(f, p * (i + .5), 6.4, p * .58, 11.6) for i in range(k)]
        chicas = [Hueco(p * (i + .5) + s * p * .18, 19.4, 1.25, 2.1, prof=.2) for i in range(k) for s in (-1, 1)]
        m.muro(f, 0, L, 5.6, ALERO, grandes + chicas, LAD, CUERPO)
        zocalo_piedra(m, f, L, [Hueco(p * (i + .5), 1.8, 2.1, 2.2, prof=.3) for i in range(k)])
        for h in grandes:
            ventanal(m, f, h, 3)
            impostas(m, f, h.a, h.w, 6.4 + h.h - h.flecha)
        for h in chicas:
            ventana(f, h.a, h.b, h.w, h.h, "o", -.2)
            m.dintel(f, h, .3, PIEDRA, BLANCA, .05, .08)
        m.cornisa(f, 0, L, 18.5, IMPOSTA, .25, .35, PIEDRA, BLANCA)
        m.cornisa(f, 0, L, ALERO - .6, CORNISA, .7, .9, LAD, OSCURO, dentellon=.3)

# cubiertas: dos faldones por hastial, cumbreras de este a oeste
for y0, y1 in ((-307.6, -284.6), (-284.6, -261.2)):
    ym = (y0 + y1) / 2
    for A, B in (((y0, ALERO), (ym, ALERO + 6.0)), ((ym, ALERO + 6.0), (y1, ALERO))):
        x0 = 297.3 if y0 < -290 else 290.0
        m.cuad([[[x0, A[0], b + A[1]], [357.6, A[0], b + A[1]], [357.6, B[0], b + B[1]], [x0, B[0], b + B[1]]]], "c_cubierta", "#44403c")
    with m.en(0, 1):
        for x in np.arange(x0 + 6, 352, 9.0):                        # lucernarios de la cumbrera
            g = Marco((x, ym, b + ALERO + 5.8), (1, 0))
            m.caja(g, 0, 3.0, 0, .9, -1.1, 1.1, "c_pizarra", "#565a58", sin=("abajo",))
    q = np.array([[y0, ALERO], [y1, ALERO], [ym, ALERO + 6.0]])      # testero oeste, detrás del peto
    m.tri([[[x0, q[i][0], b + q[i][1]] for i in (0, 2, 1)]], LAD, OSCURO)

# las dos chimeneas (1975, desde New Sudbury St y desde la Custom House); sitio y altura a ojo
for q in ((308.0, -277.0), (322.0, -279.0)):
    base = (q[0], q[1], b + ALERO)
    m.torno(base, [(2.9, 0), (2.9, 4), (2.6, 4.8), (2.0, 34), (2.25, 34.4), (2.25, 35.4), (1.7, 35.4), (1.7, 33)], LAD, "#8f4d3a", n=24)

# ============================================================ al sur de la central

def alinea(ids):
    return [(ide, antihorario(ED[ide]["p"])) for ide in ids]


# n.º 150-170, frente al parque Columbus (Halberstadt, 21-05-1973, cuando estaban tapiados para rehabilitar). En 1981, ya
# rehabilitados: SUPUESTO el estado, no la fábrica. De izquierda (sur) a derecha; el reparto foto-huella es supuesto.
FILA = [(1445, 4, 3, "#8c4a37", "atico"), (1426, 4, 3, "#8a4634", "buhardilla"), (1429, 5, 3, "#95503a", "torre"), (1430, 4, 3, "#874533", "pizarra"),
        (1431, 5, 3, "#80402f", "hierros"), (1432, 4, 3, "#8d4a38", "pizarra"), (1433, 4, 3, "#7a3e30", "")]
ESTE = np.array([.82, -.57])
for i, (ide, plantas, ejes, color, extra) in enumerate(FILA):
    e = ED[ide]
    pol = antihorario(e["p"])
    m = pz.malla(f"casa_{ide}")
    b = z_de(pol)
    alto = {4: 14.6, 5: 17.6}[plantas]
    for f, L in marcos_de(pol, b):
        n = np.array([f.n[0], f.n[1]])
        if L < 2.5 or abs(n @ ESTE) < .8:
            m.muro(f, 0, L, -1.2, alto, [], LAD, "#7c4536")
            continue
        paso = (alto - 3.9 - .3) / (plantas - 1)
        hs = [Hueco(L * (k + .5) / ejes, 3.9 + p * paso + .7, min(1.05, L / ejes - .7), min(1.95, paso - 1.2), prof=.14) for p in range(plantas - 1) for k in range(ejes)]
        m.muro(f, 0, L, 3.9, alto, hs, LAD, color)
        for h in hs:
            ventana(f, h.a, h.b, h.w, h.h, "o" if i % 2 else "g")
            m.dintel(f, h, .26, PIEDRA, "#cfc7b4", .04, .1)
            m.alfeizar(f, h, PIEDRA, "#bfb8a8")
        if n @ ESTE > 0:
            marco = ["#2c3a30", "#5a2a22", "#d5cfc0", "#2b2f3a", "#4a3626", "#31433c", "#6b5a44"][i]
            bajo(m, f, L, 3.9, [(2.2, "escaparate", marco), (1, "puerta", marco)] if i % 2 else [(1, "puerta", marco), (1.4, "ventana", marco), (1.6, "escaparate", marco)], PINT)
        else:
            m.muro(f, 0, L, -1.2, 3.9, [], LAD, color)
        m.cornisa(f, 0, L, 3.65, IMPOSTA, .16, .28, PINT, "#4a3b32")
        m.cornisa(f, 0, L, alto - .35, CORNISA, .32, .4, PINT, "#5f8a76", dentellon=.14 if extra == "torre" else 0.0)
        if extra == "hierros" and n @ ESTE > 0:
            m.escalera_incendios(f, .2, L - .2, [3.9 + p * paso + .55 for p in (1, 2)], .8, suelta=False)
    z = b + alto
    m.tri(np.column_stack([pol, np.full(len(pol), z - .1)])[triangular(pol)], "c_cubierta", "#3d3b39")
    f, L = max(marcos_de(pol, b), key=lambda x: np.array([x[0].n[0], x[0].n[1]]) @ ESTE * min(x[1], 8))
    D = float(max(-((np.array([q[0], q[1], b]) - f.o) @ f.n) for q in pol))          # fondo de la casa
    if extra in ("pizarra", "buhardilla"):                           # tejado de pizarra inclinado hacia la calle (1973)
        h, c1 = (3.3, -5.0) if extra == "pizarra" else (2.4, -3.8)
        for (ca, ha), (cb, hb) in (((.15, alto - .05), (c1, alto + h)), ((c1, alto + h), (max(-D, 2 * c1), alto + .2))):
            m.cuad([f.p([0, L, L, 0], [ha, ha, hb, hb], [ca, ca, cb, cb])], "c_pizarra", "#35363b", marco=f)
        for a, s_ in ((0, 1), (L, -1)):                              # medianeras que suben con el faldón
            q = f.p([a] * 3, [alto - .1, alto - .1, alto + h], [0, max(-D, 2 * c1), c1])
            m.tri([q], LAD, "#6c3527")
            m.tri([q[::-1]], LAD, "#6c3527")
            m.barras([f.p(a, alto + .1, .1)], [f.p(a, alto + h + .15, c1)], .32, LAD, "#7a3e2c")
        if extra == "buhardilla":
            m.caja(f, L * .35, L * .95, alto + .5, alto + 2.6, -3.4, -1.0, "c_madera_tabla", "#4b3a30", sin=("abajo",))
            m.cuad([f.p([L * .1, L * .7, L * .7, L * .1], [alto + 1.0, alto + 1.0, alto + 2.0, alto + 2.0], [-1.45, -1.45, -3.1, -3.1])], PINT, "#27354d", marco=f)
    else:
        remates(m, pol, z - .1)
    for a in (.45, L - .45):                                         # chimeneas de las medianeras
        m.caja(f, a - .4, a + .4, alto - .1, alto + (3.9 if extra in ("pizarra", "buhardilla") else 1.8), -5.4, -4.4, LAD, "#6e3527", sin=("abajo",))
    if extra == "torre":                                             # caseta alta de tablas con remate de cristal a cuatro aguas
        a0, a1 = L * .48, L * .98
        m.caja(f, a0, a1, alto - .1, alto + 4.0, -3.6, -1.0, "c_madera_tabla", "#3f2a22", sin=("abajo",))
        for x in np.arange(a0 + .3, a1 - .1, .45):
            m.caja(f, x, x + .07, alto, alto + 3.9, -1.0, -.95, "c_madera", "#2f201a")
        cim = f.p((a0 + a1) / 2, alto + 5.0, -2.3)
        q = f.p([a0 - .1, a1 + .1, a1 + .1, a0 - .1], [alto + 4.0] * 4, [-.9, -.9, -3.7, -3.7])
        for k in range(4):
            m.tri([[q[k], q[(k + 1) % 4], cim]], "c_cobre", "#4f7c74")
        m.torno(tuple(cim), [(.12, 0), (.1, .35), (.28, .45), (.28, .65), (0, .8)], HIERRO, "#2c2c2a", n=10)
    if extra == "hierros":                                           # el cuerpo ciego de ladrillo de la chimenea grande
        m.caja(f, L * .25, L * .95, alto - .1, alto + 4.4, -3.4, -1.2, LAD, "#66301f", sin=("abajo",))
        m.torno(tuple(f.p(L * .6, alto + 4.4, -2.3)), [(.25, 0), (.2, .5), (.35, .6), (0, .8)], HIERRO, "#2c2c2a", n=10)
    if extra == "atico":                                             # desván de tablas viejas con tres huecos
        hs = [Hueco(L * (k + .5) / 3, alto + .6, 1.1, 1.9, prof=.15) for k in range(3)]
        m.muro(f, 0, L, alto, alto + 3.3, hs, "c_madera_tabla", "#8d8676", c=-.05)
        for h in hs:
            ventana(f, h.a, h.b, h.w, h.h, "o", -.2)
        for x in (0.1, L / 3, 2 * L / 3, L - .1):
            m.caja(f, x - .09, x + .09, alto, alto + 3.3, -.05, .05, "c_madera", "#6d665a")
        m.caja(f, -.1, L + .1, alto + 3.3, alto + 3.55, -.6, .3, "c_madera", "#4a3b32", sin=())
        m.caja(f, 0, L, alto, alto + 3.3, -4.0, -.3, "c_madera_tabla", "#6a6357", sin=("abajo", "delante"))

# n.º 45-63 de Atlantic Av: la antigua fábrica de pasta Prince, ya viviendas, con dos plantas retranqueadas encima (1975)
e = ED[1401]
pol = antihorario(e["p"])
m = pz.malla("prince")
b = z_de(pol)
CEMENTO, ANTEPECHO, MARCO_P, CLARO, LADP = "#80624b", "#705541", "#d8ccb4", "#b59d7e", "#7a3e30"
ALTO_P, PISO = 23.6, 3.15
for f, L in marcos_de(pol, b):
    if L < 3:
        m.muro(f, 0, L, -1.2, ALTO_P, [], LAD, LADP)
        continue
    nor = np.array([f.n[0], f.n[1]])
    principal = nor @ np.array([-.94, .35]) > .9                     # frente a Commercial St: retícula de hormigón
    if principal:
        k = 4
        p = (L - .6) / k
        hs = [Hueco(.3 + p * (i + .5), 4.9 + j * PISO + 1.25, p - .55, 1.6, prof=.22) for j in range(6) for i in range(k)]
        m.muro(f, 0, L, 4.6, ALTO_P, hs, "c_hormigon", CEMENTO)
        for h in hs:
            m.ventana(f, h, "corredera", MARCO_P, cuerpos=(1, 1.6, 1), marco=.07)
            x0, x1 = h.a - h.w / 2, h.a + h.w / 2
            m.aro(f, x0 - .1, x1 + .1, h.b - 1.2, h.b + h.h + .1, .08, .1, 0, "c_pintura", MARCO_P)
            m.caja(f, x0, x1, h.b - 1.05, h.b - .12, 0, .07, "c_hormigon", ANTEPECHO)
            m.caja(f, x0, x1, h.b - 1.2, h.b - 1.05, 0, .02, "c_negro", "#2b2320")
    else:                                                            # los costados: ladrillo entre forjados, huecos sueltos
        k = max(1, int(L / 4.6))
        p = L / k
        hs = [Hueco(p * (i + .5), 4.9 + j * PISO + .9, min(1.7, p - 1.2), 1.7, prof=.2) for j in range(6) for i in range(k)]
        m.muro(f, 0, L, 4.6, ALTO_P, hs, LAD, LADP)
        for h in hs:
            ventana(f, h.a, h.b, h.w, h.h, "g", -.18)
            m.recercado(f, h, .09, .05, slot="c_pintura", color=MARCO_P)
        for j in range(1, 6):
            m.caja(f, 0, L, 4.6 + j * PISO, 4.6 + j * PISO + .28, 0, .05, "c_hormigon", CEMENTO)
    bs = [Hueco(.3 + (L - .6) / max(1, int(L / 4.6)) * (i + .5), .3, (L - .6) / max(1, int(L / 4.6)) - 1.0, 3.2, prof=.25) for i in range(max(1, int(L / 4.6)))]
    m.muro(f, 0, L, -1.2, 4.6, bs, LAD, LADP)
    for h in bs:
        m.ventana(f, h, "fija", "#3a3f3c", paneles=(3, 2))
    m.caja(f, -.1, L + .1, ALTO_P, ALTO_P + .7, -.25, .14, "c_hormigon", CEMENTO, sin=())
    if principal:                                                    # el balcón volado de la derecha
        x0, x1, y = L * .66, L * .66 + 4.3, 4.9 + 2 * PISO + .2
        m.caja(f, x0, x1, y, y + .3, 0, 2.1, "c_negro", "#2a2321", sin=())
        m.caja(f, x0, x0 + .12, y + .3, y + 1.45, 0, 2.1, "c_pintura", CLARO, sin=())
        m.caja(f, x0, x1, y + 1.3, y + 1.45, 1.98, 2.1, "c_pintura", CLARO, sin=())
        with m.en(0, 1):
            for x in np.arange(x0 + .2, x1 - .05, .18):
                m.caja(f, x, x + .04, y + .3, y + 1.3, 2.02, 2.06, "c_hierro", "#8d877a")

# las dos plantas de arriba: forro claro de tablillas, esquina en chaflán, galerías hundidas en la de abajo y chimenea
f, L = next((f, L) for f, L in marcos_de(pol, b) if L > 10 and np.array([f.n[0], f.n[1]]) @ np.array([-.94, .35]) > .9)
planta = [(1.6, -3.2), (L * .36, -3.2), (L * .44, -2.2), (L - .3, -2.2), (L - .3, -13.0), (1.6, -13.0)]       # (a, c)
alta = antihorario([f.p(a, 0, c)[:2] for a, c in planta])
base = ALTO_P + .1
for g, l in marcos_de(alta, b + base):
    delante = np.array([g.n[0], g.n[1]]) @ np.array([-.94, .35]) > .6
    n_ = max(1, int(l / 2.6))
    for piso in (0, 1):
        y = piso * 3.45
        hundida = piso == 0 and delante and l > 8
        hs = [Hueco(l * (i + .5) / n_, y + .95, l / n_ - (.25 if not hundida else .35), 1.55 if not hundida else 2.0, prof=.14) for i in range(n_)]
        if hundida:                                                  # galería: el paño se mete 1,6 m bajo la planta de arriba
            gal = g.mueve(0, 0, -1.6)
            m.muro(gal, 0, l, y, y + 3.0, hs, "c_pintura", CLARO)
            for h in hs:
                m.ventana(gal, h, "corredera", MARCO_P, cuerpos=(1, 1), marco=.07)
            m.caja(g, 0, l, y, y + .8, -.2, 0, "c_pintura", CLARO, sin=())
            for x in np.linspace(.2, l - .2, 3):
                m.caja(g, x - .22, x + .22, y + .8, y + 3.0, -.35, 0, "c_pintura", CLARO, sin=())
            m.caja(g, 0, l, y + 3.0, y + 3.45, -1.7, .05, "c_pintura", CLARO, sin=())
        else:
            m.muro(g, 0, l, y, y + 3.45, hs, "c_pintura", CLARO)
            for h in hs:
                m.ventana(g, h, "corredera", MARCO_P, cuerpos=(1, 1), marco=.07)
    with m.en(0):
        for x in np.arange(.1, l, .3):                               # junquillos de las tablillas
            m.caja(g, x, x + .035, 6.1, 6.9, 0, .03, "c_pintura", "#c4b598")
    m.caja(g, -.15, l + .15, 6.9, 7.15, -.2, .2, "c_pintura", CLARO, sin=())
m.caja(f, L * .34 - .35, L * .34 + .35, base, base + 7.6, -3.3, -2.5, LAD, "#7c3c2c", sin=("abajo",))
m.tri(np.column_stack([pol, np.full(len(pol), b + ALTO_P + .15)])[triangular(pol)], "c_cubierta", "#55514a")
m.tri(np.column_stack([alta, np.full(len(alta), b + base + 7.0)])[triangular(alta)], "c_cubierta", "#4a4642")

# n.º 300: las dos naves ciegas de las cámaras frigoríficas de Quincy Market (1975). Su estado en 1981 es SUPUESTO.
from PIL import ImageFilter          # noqa: E402


def pintura_vieja():
    """Anuncio pintado y medio borrado sobre el ladrillo, con las letras «SION CO» que se leen en la foto de 1975."""
    r = np.random.default_rng(300)
    ruido = np.zeros((512, 512))
    for lado, peso in ((8, .55), (24, .3), (96, .15)):
        ruido += peso * np.asarray(Image.fromarray((r.random((lado, lado)) * 255).astype(np.uint8)).resize((512, 512), Image.BICUBIC), float) / 255
    k = np.clip((ruido - .38) * 3.2, 0, 1)[..., None]
    k[:, :18] *= .2
    base_, blanco = np.array([158, 101, 76.0]), np.array([205, 185, 164.0])
    im = Image.fromarray((base_ + (blanco - base_) * k).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 14, 512, 88], fill=(166, 108, 84))
    fu = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 78)
    d.text((14, 10), "SION CO", font=fu, fill=(214, 196, 176))
    for y in range(0, 512, 7):
        d.line([0, y, 512, y], fill=(150, 108, 90), width=1)
    im.filter(ImageFilter.GaussianBlur(.8)).save(AQUI / "tex/pintura.png")
    return pz.material("commercial_pintura", tipo="opaco", color="tex/pintura.png", color_vertice=True, lado_m=1.0, media=[1, 1, 1])


VIEJA = pintura_vieja()
QUINCY = rotulo_png("quincy", ["QUINCY MARKET"], 768, 128, (58, 38, 34), (228, 220, 205))
FRIO = rotulo_png("frio", ["COLD STORAGE & WAREHOUSE COMPANY"], 1536, 128, (58, 38, 34), (228, 220, 205))
for nombre, pol, alto, color in (("frio_910", ED[910]["p"], 31.0, "#9c6149"), ("frio_914", [(261, -366), (277, -369), (277, -379), (261, -377)], 23.0, "#a1684f")):
    pol = antihorario(pol)
    m = pz.malla(nombre)
    b = z_de(pol)
    for f, L in marcos_de(pol, b):
        hs = []
        norte = f.n[1] > .7 or f.n[0] > .7
        chica = nombre == "frio_914" and f.n[1] > .7
        if L > 8 and not chica:
            for x in (L * .42, L * .66):                             # troneras en dos calles
                hs += [Hueco(x, y, .6, 1.5, prof=.25) for y in np.arange(5.5, alto - 4, 3.3)]
            hs.append(Hueco(L * .15, .1, 1.8, 3.1, flecha=.6, prof=.4))
        m.muro(f, 0, L, -1.2, alto, hs, LAD, color)
        for h in hs:
            m.plano(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h - h.flecha, -h.prof, "c_negro", "#181513")
            if h.w < 1:
                m.alfeizar(f, h, PIEDRA, "#b9ad98", .06, .1, .1)
        if chica:                                                    # paño pintado, cobertizo blanco volado y los dos rótulos
            cartel(m, f, .85, L * .62, 9.0, alto - 1.6, VIEJA, .17)
            x0, x1 = .3, L * .36
            q = np.array([(x0, 2.6), (x1, 5.0), (x1, 12.4), (x1 - 1.8, 13.0), (x0, 9.0)])
            T = triangular(q)
            m.tri(f.p(q[:, 0], q[:, 1], 2.4)[T], PINT, "#dcd6c6", marco=f)
            for i in range(len(q)):
                (xa, ya), (xb, yb) = q[i], q[(i + 1) % len(q)]
                tono = "#4a3c34" if i == 0 else "#8d877c" if i in (2, 3) else "#cfc8b8"
                m.cuad([f.p([xa, xa, xb, xb], [ya, ya, yb, yb], [2.4, 0, 0, 2.4])], PINT, tono, marco=f)
            with m.en(0):
                for x in np.arange(x0 + .5, x1, .62):
                    m.caja(f, x, x + .03, 5.2, 9.0, 2.4, 2.42, PINT, "#c9c2b2")
            cartel(m, f, x1 + .3, L * .62, 10.6, 11.6, QUINCY, .2)
            cartel(m, f, x1 + .3, L * .62, 8.6, 9.6, FRIO, .2)
        if L > 8:
            with m.en(0, 1):
                for x in np.linspace(.4, L - .4, max(3, int(L / 5)) + 1) if not chica else (.4, L - .4):
                    m.caja(f, x - .35, x + .35, -.2 if chica else 4.0, alto - 1.6, 0, .14, LAD, color)
                if not chica:                                        # impostas y paños ciegos tapiados
                    for y in (8.6, 9.6):
                        m.caja(f, 0, L, y, y + .25, 0, .17, LAD, "#8a503c")
                    for x in (L * .2, L * .86):
                        m.plano(f, x - .7, x + .7, alto - 12, alto - 4, .006, LAD, "#86503e")
            m.cornisa(f, 0, L, alto - 1.6, IMPOSTA, .35, .7, LAD, "#8a4a37", dentellon=.4)
            if not chica and norte:
                m.caja(f, L * .12, L * .12 + 3.2, 3.6, 3.9, 0, 1.0, "c_hormigon", "#a89f8e", sin=())
                m.caja(f, L * .74, L * .74 + 1.3, 5.0, 6.9, 0, .06, PINT, "#e2ddcd")
                m.caja(f, L * .9 - .9, L * .9 + .9, 5.4, 6.6, 0, .12, PINT, "#a8392b")
        m.caja(f, -.05, L + .05, alto, alto + .5, -.3, .1, LAD, "#8c4d39", sin=("abajo",))
    m.tri(np.column_stack([pol, np.full(len(pol), b + alto - .2)])[triangular(pol)], "c_cubierta", "#44403b")

# Union Wharf (343 Commercial): sillería oscura y hastial con su nombre (1975); en viviendas desde 1977-79, con vidrios
UNION = rotulo_png("union", ["UNION WHARF"], 1024, 128, (66, 58, 52), (198, 188, 170))
pol = antihorario(ED[916]["p"])
m = pz.malla("union_wharf")
b = z_de(pol)
SILLAR, JUNTA = "#514841", "#2e2925"
for f, L in marcos_de(pol, b):
    hastial = abs(f.n[0]) > .8
    k = max(2, int(L / 3.6))
    hs = [Hueco(L * (i + .5) / k, y, 1.15, 1.9, prof=.3) for y in (4.4, 7.6, 10.8) for i in range(k)]
    bajos_ = [Hueco(L * (i + .5) / k, .1, 1.6, 3.0, prof=.35) for i in range(k)]
    m.muro(f, 0, L, -1.2, 14.0, hs + bajos_, "c_granito", JUNTA)
    with m.en(0):
        m.sillares(f, 0, L, 3.95, 13.6, .48, 1.15, GRAN, SILLAR, saliente=.075, junta=.035, bisel=.03, huecos=hs, varia_=.14)
    with m.en(1, 2):
        m.cuad([f.p([0, L, L, 0], [3.95, 3.95, 4.4, 4.4], .01)], "c_granito", SILLAR, marco=f)
    for h in hs:
        ventana(f, h.a, h.b, h.w, h.h, "o", -.26)
        m.dintel(f, h, .35, GRAN, "#776c61", .1, .12)
        m.alfeizar(f, h, GRAN, "#776c61")
    for i, h in enumerate(bajos_):
        m.puerta(f, h, 2, "#2f3a33" if i % 3 else "#3b2c24", PINT, montante=.6)
    m.sillares(f, 0, L, 0, 3.6, .6, 1.3, GRAN, "#453d37", saliente=.09, junta=.035, bisel=.035, huecos=bajos_, varia_=.14)
    m.cornisa(f, 0, L, 3.6, IMPOSTA, .2, .35, GRAN, "#80766b")
    if hastial:
        q = np.array([[0, 14.0], [L, 14.0], [L / 2, 19.6]])
        m.tri([[f.p(*q[i], 0) for i in (0, 1, 2)]], "c_granito", JUNTA, marco=f)
        with m.en(0):
            y = 14.0
            while y < 19.0:
                medio = (L / 2) * (19.6 - y - .45) / 5.6
                if medio > .8:
                    m.sillares(f, L / 2 - medio, L / 2 + medio, y, y + .45, .45, 1.15, GRAN, SILLAR, saliente=.075, junta=.035, bisel=.03, varia_=.14)
                y += .45
        with m.en(1, 2):
            m.tri([[f.p(*q[i], .01) for i in (0, 1, 2)]], "c_granito", SILLAR, marco=f)
        m.barras(f.p([0, L], [14.0, 14.0], [0, 0]), f.p([L / 2, L / 2], [19.6, 19.6], [0, 0]), .45, GRAN, "#857b70")
        if f.n[0] < 0:
            cartel(m, f, L / 2 - 5.0, L / 2 + 5.0, 14.6, 15.85, UNION, .12)
            m.caja(f, L / 2 - 5.0, L / 2 + 5.0, 14.6, 15.85, 0, .11, GRAN, "#3f3833", sin=("atras", "delante"))
    else:
        m.cornisa(f, 0, L, 13.6, IMPOSTA, .35, .5, GRAN, "#80766b")
ys, x0, x1 = (pol[:, 1].min(), pol[:, 1].max()), pol[:, 0].min(), pol[:, 0].max()
ym = sum(ys) / 2
for ya, za, yb, zb in ((ys[0], 14.0, ym, 19.6), (ym, 19.6, ys[1], 14.0)):
    m.cuad([[[x0, ya, b + za], [x1, ya, b + za], [x1, yb, b + zb], [x0, yb, b + zb]]], "c_pizarra", "#37373a")
for x in np.linspace(x0 + 8, x1 - 8, 6):
    for y in (ym - 6, ym + 6):
        g = Marco((x, y, b + 14.0), (1, 0))
        m.caja(g, -.6, .6, 0, 7.0, -.45, .45, LAD, "#7c4132", sin=("abajo",))


fabrica_ventanas()
# se escribe aparte y se cambia al final: el montaje no ve la pieza a medias
pz.dir = AQUI / "_tmp"
pz.guardar(rayos=8)
for viejo in AQUI.glob("*.glb"):
    if not (pz.dir / viejo.name).exists():
        viejo.unlink()
for nuevo in pz.dir.iterdir():
    if nuevo.is_file():
        nuevo.replace(AQUI / nuevo.name)
pz.dir.rmdir()
(R / "datos/exclusiones/commercial.json").write_text(json.dumps([314, 336, 338, 339, 341, 344, 346, 350, 293, 294, 296, 301, 302, 303, 307, 331, 657, 295, 297, 298, 299, 300, 306, 328, 329, 330, 1445, 1426, 1429, 1430, 1431, 1432, 1433, 1401, 910, 914, 1008, 916]) + "\n", encoding="utf-8")
(AQUI / "ESTADO.txt").write_text("v6\n", encoding="utf-8")
