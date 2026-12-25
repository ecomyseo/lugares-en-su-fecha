"""Paso 3 (Blender): arquitectura de la pieza bethesda -> *.glb + arq.json.   blender -b -t 2 -P gen.py"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from lib import AQUI, Malla, arco, exporta

bpy.ops.wm.read_factory_settings(use_empty=True)
D = json.loads((AQUI / "_datos.json").read_text(encoding="utf-8"))
R = random.Random(1981)
ORI, GIRO = D["origen"], D["giro"]
H = 5.9                                   # de la plaza a Terrace Drive
INST, INFO = {}, {}


def pon(malla, x, y, z, giro=0.0, escala=1.0, colision="compleja", dist=0, sombra=True):
    """Exporta la malla (si es nueva) y anota una instancia en coordenadas del mundo."""
    if isinstance(malla, Malla):
        tris, n = exporta(malla.objeto())
        nombre = malla.nombre
        INFO[nombre] = {"lods": n, "colision": colision, "sombra": sombra, "distancia_max": dist, "pantallas": [1.0, 0.25, 0.08][:n],
                        "tris": tris}
        print(nombre, tris)
    else:
        nombre = malla
    INST.setdefault(nombre, []).append([round(x, 3), round(y, 3), round(z, 3), round(giro, 2), escala])


def terraza(m, **kw):
    pon(m, ORI[0], ORI[1], ORI[2], GIRO, **kw)


# ------------------------------------------------------------------ piezas repetidas
def calado(m, p0, p1, alto=0.95, grueso=0.2, roto=True):
    """Balaustrada calada de p0 a p1 (puntos 3D del pie; puede ir en pendiente): zócalo, paños con cuadrifolios y pasamanos."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    largo = math.hypot(d.x, d.y)
    if largo < 0.3:
        return
    ax = Vector((d.x / largo, d.y / largo, d.z / largo))        # s avanza en planta; la pendiente va en ax.z
    lado = Vector((-d.y, d.x, 0)).normalized()
    n = max(1, round(largo / 0.95))
    paso = largo / n
    o = a + lado * (grueso / 2)
    z = (0, 0, 1)

    def banda(t0, t1, ancho, mat):
        m.prisma([(0, t0), (largo, t0), (largo, t1), (0, t1)], a + lado * (ancho / 2), ax, z, ancho, mat)

    banda(0.0, 0.17, grueso + 0.12, "moldura")
    banda(alto - 0.14, alto - 0.06, grueso + 0.06, "moldura")
    banda(alto - 0.06, alto + 0.04, grueso + 0.18, "moldura")
    alto_p = alto - 0.31
    for i in range(n):
        s0 = i * paso
        cx, cz = s0 + paso / 2, 0.17 + alto_p / 2
        marco = [(s0, 0.17), (s0 + paso, 0.17), (s0 + paso, alto - 0.14), (s0, alto - 0.14)]
        rx, rz = paso / 2 - 0.09, alto_p / 2 - 0.05
        hueco = []
        for k in range(32):                                      # cuadrifolio
            g = k * math.tau / 32
            f = 0.62 + 0.38 * abs(math.cos(2 * g))
            hueco.append((cx + rx * f * math.cos(g), cz + rz * f * math.sin(g)))
        if roto and R.random() < 0.035:                          # tallas rotas en 1981
            hueco = [(s0 + 0.06, 0.2), (s0 + paso - 0.07, 0.2), (s0 + paso - 0.1, 0.38), (cx, 0.3), (s0 + 0.2, 0.62), (s0 + 0.05, 0.55)]
        m.prisma(marco, o, ax, z, grueso, "moldura", huecos=[hueco])


def pilar(m, x, y, z, lado=0.95, alto=1.75, remate="jarron", tallas=True):
    h = lado / 2
    m.caja((x - h - .1, y - h - .1, z), (x + h + .1, y + h + .1, z + .28), "sillar", .04)
    m.caja((x - h, y - h, z + .28), (x + h, y + h, z + alto), "moldura", .03)
    if tallas:
        t, z0, z1, e = h - 0.1, z + 0.42, z + alto - 0.14, h + 0.012
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for nx, ny in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            tx, ty = -ny, nx
            m.cara([(x + nx * e - tx * t, y + ny * e - ty * t, z0), (x + nx * e + tx * t, y + ny * e + ty * t, z0),
                    (x + nx * e + tx * t, y + ny * e + ty * t, z1), (x + nx * e - tx * t, y + ny * e - ty * t, z1)], "talla", uv)
    m.caja((x - h - .09, y - h - .09, z + alto), (x + h + .09, y + h + .09, z + alto + .12), "moldura", .03)
    m.caja((x - h - .16, y - h - .16, z + alto + .12), (x + h + .16, y + h + .16, z + alto + .24), "moldura", .05)
    top = z + alto + .24
    k = lado / 0.95
    if remate == "jarron":
        perfil = [(.30, 0), (.30, .08), (.14, .14), (.11, .24), (.30, .36), (.40, .56), (.41, .66), (.34, .70), (.37, .75),
                  (.30, .80), (.20, .92), (.07, 1.0), (.10, 1.08), (.001, 1.17)]
        m.torno((x, y, top), [(r * k, q * k) for r, q in perfil], "moldura", 16)
    elif remate == "piramide":
        m.torno((x, y, top), [(.55 * k, 0), (.55 * k, .1), (.24 * k, .34), (.16 * k, .5), (.001, .66)], "moldura", 8, False, math.pi / 8)


def peldanos(m, x0, x1, v_alto, v_bajo, z_alto, z_bajo, n, descansos, fondo=-0.3):
    """Escalera maciza de v_alto (arriba) a v_bajo (abajo) con n peldaños y «descansos» mesetas; devuelve el perfil [(v,z)]."""
    sentido = 1 if v_bajo > v_alto else -1
    largo = abs(v_bajo - v_alto)
    h = (z_alto - z_bajo) / n
    huella = min(0.44, largo / n)
    meseta = (largo - huella * n) / max(1, descansos)
    v, z, perfil = v_alto, z_alto, [(v_alto, z_alto)]
    for i in range(n):
        z1 = z - h
        v1 = v + sentido * huella
        m.caja((x0, min(v, v1), fondo), (x1, max(v, v1), z1), "granito", .025)
        v, z = v1, z1
        perfil.append((v, z))
        if descansos and (i + 1) % (n // (descansos + 1)) == 0 and (i + 1) // (n // (descansos + 1)) <= descansos:
            v1 = v + sentido * meseta
            m.caja((x0, min(v, v1), fondo), (x1, max(v, v1), z), "granito", .02)
            v = v1
            perfil.append((v, z))
    return perfil


def muro_pend(m, u, grueso, perfil, sobre=0.12, base=-0.3):
    """Zanca de una escalera: muro en el plano u = cte cuyo borde superior sigue la escalera."""
    pts = [(perfil[0][0], base)] + [(v, z + sobre) for v, z in perfil] + [(perfil[-1][0], base)]
    m.prisma(pts, (u - grueso / 2, 0, 0), (0, 1, 0), (0, 0, 1), grueso, "sillar")


# ------------------------------------------------------------------ fachadas de la arcada (tres arcos)
CENTROS, ANCHO_A, ARR = (-5.53, 0.0, 5.53), 4.5, 2.4


def fachada(m, v, cara):
    """Muro de tres arcos en el plano v; cara = +1 mira hacia +v. Grueso 0,8 hacia el lado contrario."""
    ra = ANCHO_A / 2
    pts = [(-13.0, 0)]
    for c in CENTROS:
        pts += [(c - ra, 0)] + arco(c, ARR, ra) + [(c + ra, 0)]
    pts += [(13.0, 0), (13.0, H), (-13.0, H)]
    o = (0, v if cara > 0 else v + 0.8, 0)
    m.prisma(pts, o, (1, 0, 0), (0, 0, 1), 0.8, "sillar", canto="moldura")
    y0 = v

    def resalte(pts2, sale, mat, huecos=()):
        m.prisma(pts2, (0, y0 + (sale if cara > 0 else 0), 0), (1, 0, 0), (0, 0, 1), sale, mat, huecos=huecos)

    for c in CENTROS:
        for r0, r1, s in ((ra, ra + .18, .2), (ra + .18, ra + .42, .11)):      # arquivolta en dos faldones
            resalte(arco(c, ARR, r1, 20) + arco(c, ARR, r0, 20, 0.0, math.pi), s, "moldura")
        resalte([(c - .24, ARR + ra - .05), (c + .24, ARR + ra - .05), (c + .32, ARR + ra + .55), (c - .32, ARR + ra + .55)], .28, "moldura")
        for x in (c - ra - .18, c + ra + .18):                                 # columnas de las jambas
            yc = y0 + cara * 0.16
            m.caja((x - .26, min(y0, y0 + cara * .42), 0), (x + .26, max(y0, y0 + cara * .42), .5), "moldura", .04)
            m.torno((x, yc, .5), [(.21, 0), (.17, .1), (.15, .2), (.14, 1.55), (.17, 1.6), (.15, 1.64), (.25, 1.86)], "moldura", 12)
            m.caja((x - .28, min(y0, y0 + cara * .42), 2.36), (x + .28, max(y0, y0 + cara * .42), 2.52), "moldura", .04)
    for a, b in ((-12.9, -8.55), (8.55, 12.9)):                                # paños laterales con talla
        yy = y0 + cara * 0.015
        q = [(a + .8, yy, 1.0), (b - .8, yy, 1.0), (b - .8, yy, 4.1), (a + .8, yy, 4.1)]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if cara > 0:
            q = [q[1], q[0], q[3], q[2]]
        m.cara(q, "talla", uv)
    for c0, c1 in zip(CENTROS, CENTROS[1:]):                                   # enjutas talladas
        x, yy = (c0 + c1) / 2, y0 + cara * 0.02
        q = [(x - .48, yy, 3.95), (x + .48, yy, 3.95), (x + .48, yy, 4.9), (x - .48, yy, 4.9)]
        if cara > 0:
            q = [q[1], q[0], q[3], q[2]]
        m.cara(q, "talla", [(0, 0), (1, 0), (1, 1), (0, 1)])
    for z0, z1, s in ((5.02, 5.14, .14), (5.14, 5.3, .26), (H - .2, H, .34)):  # impostas y cornisa
        resalte([(-13, z0), (13, z0), (13, z1), (-13, z1)], s, "moldura")
    for k in range(52):                                                        # canecillos
        x = -12.75 + k * 0.5
        m.caja((x - .09, min(y0, y0 + cara * .24), 5.57), (x + .09, max(y0, y0 + cara * .24), H - .2), "moldura", .03)


def arcada():
    m = Malla("bethesda_arcada")
    A, L = 8.3, 27.0
    fachada(m, 0.0, 1)
    fachada(m, -L, -1)
    techo = 4.78
    nc, nl = 3, 7
    du, dv = 2 * A / nc, (L - 1.6) / nl
    for i in range(nc):
        for j in range(nl):
            u0, v0 = -A + i * du, -L + 0.8 + j * dv
            mat = "minton_b" if (i * 5 + j * 3) % 7 == 0 else "minton_a"
            m.cara([(u0, v0, techo), (u0, v0 + dv, techo), (u0 + du, v0 + dv, techo), (u0 + du, v0, techo)], mat,
                   [(0, 0), (0, 1), (1, 1), (1, 0)])

    def viga(a, b, ancho=0.3):
        x0, x1, y0, y1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
        if x1 - x0 > y1 - y0:
            y0, y1 = y0 - ancho / 2, y0 + ancho / 2
        else:
            x0, x1 = x0 - ancho / 2, x0 + ancho / 2
        z = techo - 0.14
        lx = (x1 - x0) > (y1 - y0)
        pts = [(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)]
        m.cara(pts, "viga", [(p[0] / .6, (p[1] - y0) / ancho) if lx else (p[1] / .6, (p[0] - x0) / ancho) for p in pts])
        m.caja((x0, y0, z + .002), (x1, y1, techo + .05), "hierro")

    for i in range(nc + 1):
        u = -A + i * du
        viga((u, -L + .8), (u, -.8), .34)
    for j in range(nl + 1):
        v = -L + .8 + j * dv
        viga((-A, v), (A, v), .3)
    # suelo de la arcada
    m.cara([(-13, -L, 0.03), (13, -L, 0.03), (13, 0, 0.03), (-13, 0, 0.03)], "granito")
    # costados: siete arcos ciegos con nicho sobre medias columnas
    for s in (-1, 1):
        ra = dv / 2 - 0.3
        pts = [(-L + .8, 0)]
        for j in range(nl):
            c = -L + .8 + (j + .5) * dv
            pts += [(c - ra, 0)] + arco(c, 2.75, ra, 12) + [(c + ra, 0)]
        pts += [(-.8, 0), (-.8, techo), (-L + .8, techo)]
        m.prisma(pts, (s * A - (0.5 if s > 0 else 0), 0, 0), (0, 1, 0), (0, 0, 1), 0.5, "sillar", canto="moldura")
        x = s * (A + 0.5)
        m.caja((min(x, x + s * .3), -L, 0), (max(x, x + s * .3), 0, techo), "moldura")
        for j in range(nl):
            c = -L + .8 + (j + .5) * dv
            xx = s * (A + 0.49)
            q = [(xx, c - .85, .95), (xx, c + .85, .95), (xx, c + .85, 2.85), (xx, c - .85, 2.85)]
            if s > 0:
                q = [q[1], q[0], q[3], q[2]]
            m.cara(q, "talla", [(0, 0), (1, 0), (1, 1), (0, 1)])
            m.caja((min(s * A, x), c - ra, 0), (max(s * A, x), c + ra, .55), "granito", .03)      # poyo del nicho
        for j in range(nl + 1):
            v = -L + .8 + j * dv
            xc = s * (A - 0.56)
            m.caja((xc - .24, v - .24, 0), (xc + .24, v + .24, .45), "moldura", .04)
            m.torno((xc, v, .45), [(.2, 0), (.15, .12), (.135, 1.9), (.17, 1.95), (.15, 2.0), (.24, 2.2)], "moldura", 12)
            m.caja((xc - .27, v - .27, 2.65), (xc + .27, v + .27, 2.8), "moldura", .04)
    terraza(m)


def obra_exterior():
    """Muros de contención, tablero de Terrace Drive y antepechos de la terraza alta."""
    m = Malla("bethesda_tablero")
    for u0, u1, v0, v1, mat in ((-24, 24, -25, -15, "asfalto"), (-24, 24, -15, -4.5, "ladrillo"), (-24, -22, -4.5, 0, "ladrillo"),
                                (-13, 13, -4.5, 0, "ladrillo"), (22, 24, -4.5, 0, "ladrillo"), (-24, 24, -27.8, -25, "ladrillo")):
        m.cara([(u0, v0, H), (u1, v0, H), (u1, v1, H), (u0, v1, H)], mat)
    for v in (-25, -15):
        for i in range(48):
            m.caja((-24 + i, v - .15, H - .1), (-23.02 + i, v + .15, H + .12), "granito", .03)
    for s in (-1, 1):
        m.caja((min(s * 24, s * 24.7), -27.8, -.3), (max(s * 24, s * 24.7), 0, H - .02), "sillar", .03)
        m.caja((min(s * 22.3, s * 24.7), -.8, -.3), (max(s * 22.3, s * 24.7), 0, H - .02), "sillar", .03)
        m.caja((min(s * 13, s * 24), -27.8, -.3), (max(s * 13, s * 24), -27.0, H - .02), "sillar")
    terraza(m)


def balaustradas():
    m = Malla("bethesda_balaustradas")

    def tramo(pts, z=H, cada=4.4, remate="piramide"):
        for p0, p1 in zip(pts, pts[1:]):
            L = math.dist(p0, p1)
            n = max(1, round(L / cada))
            for i in range(n):
                a = [p0[k] + (p1[k] - p0[k]) * i / n for k in (0, 1)]
                b = [p0[k] + (p1[k] - p0[k]) * (i + 1) / n for k in (0, 1)]
                calado(m, (*a, z), (*b, z))
                pilar(m, a[0], a[1], z, .6, 1.05, remate, False)
        pilar(m, pts[-1][0], pts[-1][1], z, .6, 1.05, remate, False)

    tramo([(-12.6, -.4), (12.6, -.4)])
    for s in (-1, 1):
        tramo([(s * 22.9, -.4), (s * 24.3, -.4)])
        tramo([(s * 24.3, -.6), (s * 24.3, -14.2)])
        tramo([(s * 6.3, -51), (s * 6.3, -28)])
    tramo([(-6.3, -27.6), (6.3, -27.6)])
    terraza(m)


def escalinatas():
    for s, nombre in ((-1, "bethesda_escalinata_o"), (1, "bethesda_escalinata_e")):
        m = Malla(nombre)
        x0, x1 = sorted((s * 13.0, s * 22.0))
        perfil = peldanos(m, x0 + .3, x1 - .3, -4.5, 12.6, H, 0.02, 31, 2)
        for u in (s * 13.0, s * 22.0):
            muro_pend(m, u, 0.62, perfil)
            # moldura de coronación de la zanca y balaustrada calada en pendiente, con pilarcillos en las mesetas
            cortes = [perfil[0]]
            for a, b, c in zip(perfil, perfil[1:], perfil[2:]):
                if abs(b[1] - a[1]) < 1e-6 or (abs(c[1] - b[1]) < 1e-6 and abs(b[1] - a[1]) > 1e-6):
                    cortes.append(b)
            cortes.append(perfil[-1])
            for (va, za), (vb, zb) in zip(cortes, cortes[1:]):
                if abs(vb - va) > 0.5:
                    calado(m, (u, va, za + .12), (u, vb, zb + .12))
                    pilar(m, u, va, za, .62, 1.3, "piramide", False)
            pilar(m, u, -4.9, H - .35, 1.15, 2.0, "jarron")                    # arriba
            pilar(m, u, 13.2, -0.05, 1.3, 2.05, "jarron")                      # arranque: las estaciones
        x = s * 12.66                                                           # paramento hacia la plaza central
        for va, z1 in ((0.5, 3.6), (4.2, 2.6)):
            q = [(x, va, .6), (x, va + 3.0, .6), (x, va + 3.0, z1), (x, va, z1)]
            if s > 0:
                q = [q[1], q[0], q[3], q[2]]
            m.cara(q, "talla", [(0, 0), (1, 0), (1, 1), (0, 1)])
        terraza(m)


def escalinata_central():
    m = Malla("bethesda_escalinata_c")
    perfil = peldanos(m, -6.0, 6.0, -51.0, -27.0, H, 0.02, 30, 2)
    for s in (-1, 1):
        u = s * 6.3
        m.caja((u - .32, -51, -.3), (u + .32, -27.8, H + .02), "sillar", .03)
        pts = [(v, z + .95) for v, z in perfil]                                 # pasamanos de piedra junto al muro
        m.tubo([(s * 5.9, v, z) for v, z in pts], .07, "moldura", 8)
    terraza(m)


# ------------------------------------------------------------------ plaza
PL = D["plaza"]


def zp(u, v):
    i = min(len(PL["u"]) - 2, max(0, int(u - PL["u"][0])))
    j = min(len(PL["v"]) - 2, max(0, int(v - PL["v"][0])))
    fu, fv = u - PL["u"][i], v - PL["v"][j]
    z = PL["z"]
    h = (z[j][i] * (1 - fu) * (1 - fv) + z[j][i + 1] * fu * (1 - fv) + z[j + 1][i] * (1 - fu) * fv + z[j + 1][i + 1] * fu * fv)
    return min(h, 0.03) if v < 70 else min(h, 0.0)


FU, FV, RV = 1.2, 51.7, 13.6


def plaza():
    m = Malla("bethesda_plaza", mugre=True, base=-50)
    for j in range(len(PL["v"]) - 1):
        for i in range(len(PL["u"]) - 1):
            u0, v0 = PL["u"][i], PL["v"][j]
            c = (u0 + .5, v0 + .5)
            if not all(PL["ok"][j + a][i + b] for a in (0, 1) for b in (0, 1)) or math.dist(c, (FU, FV)) < RV or (12.5 < abs(c[0]) < 22.5 and v0 < 13):
                continue
            if c[1] > 75 + math.sqrt(max(0, 49 - c[0] ** 2)):
                continue
            q = [(u0, v0), (u0 + 1, v0), (u0 + 1, v0 + 1), (u0, v0 + 1)]
            # parches de asfalto y ladrillo levantado en 1981
            r = R.random()
            mat = "asfalto" if r < 0.012 else ("losa" if abs(abs(c[0]) - 9.5) < .5 or abs(c[1] - 29.5) < .5 else "ladrillo")
            m.cara([(u, v, zp(u, v) + .045) for u, v in q], mat)
    for r0, r1, mat, alza in ((RV - .1, 15.2, "losa", .055), (18.0, 18.6, "losa", .06)):
        n = 96
        for k in range(n):
            a, b = k * math.tau / n, (k + 1) * math.tau / n
            q = [(FU + r * math.cos(g), FV + r * math.sin(g)) for r, g in ((r0, a), (r1, a), (r1, b), (r0, b))]
            if all(abs(u) < 23 and v < 74 for u, v in q):
                m.cara([(u, v, zp(u, v) + alza) for u, v in q], mat)
    # pretil bajo de piedra al borde del lago, con el saliente semicircular
    pts = [(-23.0, 75.0), (-7.0, 75.0)] + [(7 * math.cos(a), 75 + 4.6 * math.sin(a)) for a in [math.pi - i * math.pi / 12 for i in range(1, 12)]] + [(7.0, 75.0), (23.0, 75.0)]
    for (a, b) in zip(pts, pts[1:]):
        L = math.dist(a, b)
        n = max(1, round(L / 3.2))
        for i in range(n):
            p = [a[k] + (b[k] - a[k]) * i / n for k in (0, 1)]
            q = [a[k] + (b[k] - a[k]) * (i + 1) / n for k in (0, 1)]
            z = zp(*p)
            g = math.atan2(q[1] - p[1], q[0] - p[0])
            c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            l = math.dist(p, q)
            m.caja((c[0] - l / 2, c[1] - .22, z - .8), (c[0] + l / 2, c[1] + .22, z + .42), "sillar", .03, g)
            m.caja((c[0] - l / 2, c[1] - .32, z + .42), (c[0] + l / 2, c[1] + .32, z + .57), "granito", .05, g)
            if i == 0:
                pilar(m, p[0], p[1], z, .62, .72, "piramide", False)
    terraza(m, sombra=False)


# ------------------------------------------------------------------ fuente
def fuente():
    z = zp(FU, FV)
    m = Malla("bethesda_fuente", base=z)
    c = (FU, FV, z)
    R1 = 13.0
    m.torno(c, [(R1 + .75, -.1), (R1 + .75, .16), (R1 + .55, .22), (R1 + .5, .5), (R1 + .66, .56), (R1 + .64, .68), (R1 + .5, .72),
                (R1 - .05, .72), (R1 - .18, .64), (R1 - .1, .52), (R1 - .1, -.1)], "granito", 96)
    m.torno(c, [(R1 - .1, .08), (.001, .08)], "losa", 64)
    # basamento octogonal y columna
    m.torno(c, [(3.0, 0), (3.0, .7), (2.8, .8), (2.45, .85), (2.3, 1.45), (2.55, 1.55), (2.5, 1.72), (1.6, 1.8)], "caliza", 8, False, math.pi / 8)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        m.torno((FU + 2.3 * math.cos(a), FV + 2.3 * math.sin(a), z), [(.45, 0), (.45, .9), (.55, 1.0), (.3, 1.75), (.42, 1.95), (.001, 2.05)], "caliza", 10)
    m.torno(c, [(1.6, 1.8), (.95, 2.05), (.8, 2.5), (.95, 3.0), (1.5, 3.2), (3.0, 3.32), (3.55, 3.55), (3.62, 3.7), (3.45, 3.76),
                (3.2, 3.62), (.9, 3.56)], "caliza", 32)                          # taza grande
    m.torno(c, [(.75, 3.56), (.55, 3.8), (.48, 5.0), (.62, 5.2), (.55, 5.35), (.85, 5.55), (1.75, 5.72), (1.95, 5.92), (1.85, 5.98),
                (1.65, 5.86), (.5, 5.84)], "caliza", 24)                         # taza alta
    m.torno(c, [(.55, 5.84), (.4, 6.1), (.33, 6.5), (.45, 6.62), (.3, 6.75), (.001, 6.78)], "bronce", 16)
    terraza(m)
    a = Malla("bethesda_agua", mugre=False)
    a.torno(c, [(R1 - .12, .48), (3.0, .48)], "agua", 64)
    a.torno(c, [(3.3, 3.67), (.8, 3.67)], "agua", 32)
    a.torno(c, [(1.7, 5.93), (.5, 5.93)], "agua", 24)
    terraza(a, colision="ninguna", sombra=False)
    ch = Malla("bethesda_chorros", mugre=False)
    for n, r0, z0, z1, sale, w in ((44, 3.6, 3.7, .48, .65, .045), (26, 1.93, 5.94, 3.7, .5, .035)):
        for k in range(n):
            g = k * math.tau / n + R.random() * .05
            pts = []
            for i in range(9):
                t = i / 8
                r = r0 + sale * t
                pts.append((FU + r * math.cos(g), FV + r * math.sin(g), z + z0 - (z0 - z1) * t * t))
            ch.tubo(pts, [w * (1 - .6 * i / 8) for i in range(9)], "chorro", 4)
    for k in range(12):                                          # surtidores bajos del vaso
        g = k * math.tau / 12
        pts = [(FU + (5.2 - 1.6 * t) * math.cos(g), FV + (5.2 - 1.6 * t) * math.sin(g), z + .48 + 3.6 * (t - t * t)) for t in [i / 8 for i in range(9)]]
        ch.tubo(pts, .025, "chorro", 4)
    terraza(ch, colision="ninguna", sombra=False)
    co, si = math.cos(math.radians(GIRO)), math.sin(math.radians(GIRO))
    return [ORI[0] + FU * co - FV * si, ORI[1] + FU * si + FV * co, ORI[2] + z]


# ------------------------------------------------------------------ Bow Bridge (x a lo largo, z desde el agua)
def bow():
    m = Malla("bethesda_bow", base=-1.0)
    S, A, W = 13.25, 22.0, 2.4

    def zd(s):
        return 2.85 + 0.85 * max(0.0, 1 - (s / A) ** 2)

    def zi(s):
        return 0.15 + (zd(0) - .55 - .15) * max(0.0, 1 - (s / S) ** 2) ** 0.8

    n = 48
    ss = [-S + 2 * S * i / n for i in range(n + 1)]
    for y in (-W, W):
        g = -.18 if y > 0 else .18
        pts = [(s, zi(s)) for s in ss] + [(s, zd(s)) for s in ss[::-1]]
        m.prisma(pts, (0, y + max(g, 0) if y > 0 else y, 0), (1, 0, 0), (0, 0, 1), .18, "fundicion")
        cara = y + (.02 if y > 0 else -.2)
        for f, rr in ((zi, .09), (zd, .11)):
            m.tubo([(s, cara, f(s) + (.02 if f is zi else -.1)) for s in ss], rr, "fundicion", 8)
        s = -S + .5                                              # enjutas: aros decrecientes hacia la clave
        while s < S - .4:
            hueco = zd(s) - zi(s) - .35
            r = min(.42, hueco / 2)
            if r > .09:
                zc = zd(s) - .2 - r
                m.tubo([(s + r * math.cos(t * math.tau / 14), cara, zc + r * math.sin(t * math.tau / 14)) for t in range(15)], .035, "fundicion", 5)
            s += max(.45, 2 * r + .06)
    for a, b in zip(ss, ss[1:]):
        m.cara([(a, -W, zi(a)), (a, W, zi(a)), (b, W, zi(b)), (b, -W, zi(b))], "fundicion")
    todo = [-A + 2 * A * i / 88 for i in range(89)]
    for a, b in zip(todo, todo[1:]):
        m.cara([(a, -W, zd(a)), (b, -W, zd(b)), (b, W, zd(b)), (a, W, zd(a))], "granito")
    for s in (-1, 1):                                            # estribos de piedra
        pts = [(s * S, -2.0), (s * A, -2.0)] + [(s * (A - i), zd(A - i) - .02) for i in [0, 2, 4, 6, A - S]]
        m.prisma(pts, (0, -W - .1, 0), (1, 0, 0), (0, 0, 1), -.02, "sillar") if False else None
        m.prisma(pts, (0, -W + .02, 0), (1, 0, 0), (0, 0, 1), 2 * W - .04, "sillar")
    for y in (-W + .08, W - .08):
        for dz, r in ((.12, .07), (1.02, .085)):
            m.tubo([(s, y, zd(s) + dz) for s in todo], r, "fundicion", 8)
        k = -A + .3
        while k < A - .3:                                        # círculos entrelazados
            zc = zd(k) + .57
            m.tubo([(k + .38 * math.cos(t * math.tau / 16), y, zc + .38 * math.sin(t * math.tau / 16)) for t in range(17)], .032, "fundicion", 5)
            k += .56
        for s in (-A, -S, -6.6, 0, 6.6, S, A):
            z = zd(s)
            m.caja((s - .2, y - .17, z), (s + .2, y + .17, z + 1.14), "fundicion", .03)
            if abs(abs(s) - S) < .1 or abs(s) == A:              # jarrones
                m.torno((s, y, z + 1.14), [(.2, 0), (.09, .08), (.08, .2), (.26, .34), (.33, .52), (.24, .56), (.3, .63), (.001, .66)], "fundicion", 14)
    c = D["arco"]["c"]
    pon(m, c[0], c[1], D["arco"]["agua"], D["arco"]["giro"])


# ------------------------------------------------------------------ Cherry Hill, Ladies' Pavilion, concha y bancos
def cherry():
    x, y, z, _ = D["sitios"]["cherry"]
    m = Malla("bethesda_cherry")
    m.torno((0, 0, 0), [(3.25, -.2), (3.25, .12), (2.95, .2), (2.85, .55), (3.05, .68), (3.0, .8), (2.7, .78), (2.65, .1), (.001, .1)], "granito", 48)
    m.torno((0, 0, 0), [(.75, 0), (.7, .9), (.45, 1.1), (.3, 1.7), (.42, 1.9), (1.25, 2.1), (1.35, 2.25), (1.1, 2.2), (.28, 2.2), (.2, 3.0),
                        (.3, 3.1), (.13, 3.3), (.1, 4.2), (.18, 4.3), (.001, 4.9)], "bronce", 20)
    for k in range(4):                                           # brazos con farolillos
        a = k * math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        m.tubo([(.1 * ca, .1 * sa, 3.3), (.45 * ca, .45 * sa, 3.2), (.7 * ca, .7 * sa, 3.45)], .03, "bronce", 6)
        m.torno((.7 * ca, .7 * sa, 3.45), [(.02, 0), (.14, .14), (.16, .3), (.1, .4), (.001, .5)], "caliza", 8, False)
    m.torno((0, 0, 0), [(2.66, .5), (.6, .5)], "agua", 40)
    pon(m, x, y, z)


def pabellon():
    x, y, z, g = D["sitios"]["pabellon"]
    m = Malla("bethesda_pabellon", mugre=False)
    n, rx, ry = 8, 3.9, 3.1
    ps = [(rx * math.cos(k * math.tau / n + math.pi / n), ry * math.sin(k * math.tau / n + math.pi / n)) for k in range(n)]
    m.prisma([(a * 1.08, b * 1.08) for a, b in ps], (0, 0, -.4), (1, 0, 0), (0, 1, 0), .55, "granito")
    for k in range(n):
        a, b = ps[k], ps[(k + 1) % n]
        for t in (0.0,):
            m.torno((a[0], a[1], .15), [(.11, 0), (.11, .3), (.055, .4), (.05, 2.6), (.1, 2.75), (.13, 2.9)], "hierro", 10)
        L = math.dist(a, b)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        arr = [(t, 2.45 + .42 * math.sin(math.pi * t / L)) for t in [L * i / 10 for i in range(11)]]
        huecos = [[(L * (i + .5) / 6 + .09 * math.cos(j * math.tau / 8), 3.13 + .09 * math.sin(j * math.tau / 8)) for j in range(8)] for i in range(6)]
        m.prisma(arr + [(L, 3.3), (0, 3.3)], (a[0], a[1], 0), (d[0], d[1], 0), (0, 0, 1), .05, "hierro", huecos=huecos)
        if k != 1:
            m.tubo([(a[0], a[1], 1.05), (b[0], b[1], 1.05)], .035, "hierro", 6)
            for i in range(1, int(L / .18)):
                p = (a[0] + d[0] * i * .18, a[1] + d[1] * i * .18)
                m.tubo([(p[0], p[1], .15), (p[0], p[1], 1.05)], .012, "hierro", 4)
        # faldón del tejado y crestería
        m.cara([(a[0] * 1.14, a[1] * 1.14, 3.28), (b[0] * 1.14, b[1] * 1.14, 3.28), (b[0] * .25, b[1] * .25, 4.45), (a[0] * .25, a[1] * .25, 4.45)], "losa")
        m.cara([(a[0] * 1.14, a[1] * 1.14, 3.27), (a[0] * .25, a[1] * .25, 4.42), (b[0] * .25, b[1] * .25, 4.42), (b[0] * 1.14, b[1] * 1.14, 3.27)], "hierro")
        m.tubo([(a[0] * 1.14, a[1] * 1.14, 3.31), (a[0] * .25, a[1] * .25, 4.48)], .045, "hierro", 6)
    m.torno((0, 0, 4.4), [(1.0, 0), (.8, .25), (.2, .45), (.12, .7), (.2, .85), (.03, 1.0), (.001, 1.4)], "hierro", 8, False)
    pon(m, x, y, z + .25, g)


def concha():
    """Naumburg Bandshell: +x mira a la explanada; boca de 16,6 m."""
    x, y, z, g = D["sitios"]["concha"]
    z = min(z, 24.0)
    m = Malla("bethesda_concha")
    E, Ri, AR = 1.25, 6.3, 5.2                    # escenario, radio interior, arranque de la bóveda
    esc = [(.6, -8.3), (.6, 8.3)] + [(-8.9 * math.sin(a), 8.3 * math.cos(a)) for a in [i * math.pi / 14 for i in range(1, 14)]]
    m.prisma(esc, (0, 0, -.4), (1, 0, 0), (0, 1, 0), E + .4, "granito")
    ztop = E + AR + Ri + 1.0
    # frente: muro con la gran boca en arco
    pts = [(-8.3, E)] + [(-Ri, E)] + arco(0, E + AR, Ri, 32) + [(Ri, E), (8.3, E), (8.3, ztop), (-8.3, ztop)]
    m.prisma(pts, (-.9, 0, 0), (0, 1, 0), (0, 0, 1), .9, "caliza")
    for r0, r1, s in ((Ri, Ri + .28, .22), (Ri + .28, Ri + .6, .12)):
        m.prisma(arco(0, E + AR, r1, 32) + arco(0, E + AR, r0, 32, 0.0, math.pi), (0, 0, 0), (0, 1, 0), (0, 0, 1), s, "moldura")
    for yy in (-7.9, -6.95, 6.95, 7.9):                                        # pilastras
        m.caja((-.05, yy - .36, E), (.3, yy + .36, E + .6), "caliza", .05)
        m.caja((-.05, yy - .29, E + .6), (.18, yy + .29, E + AR + 3.2), "caliza", .03)
        m.caja((-.05, yy - .4, E + AR + 3.2), (.32, yy + .4, E + AR + 3.75), "moldura", .08)
    for z0, z1, s in ((ztop - 1.0, ztop - .75, .25), (ztop - .75, ztop - .35, .14), (ztop - .05, ztop + .3, .55), (E + AR - .2, E + AR + .05, .3)):
        for a, b in (((-8.45, 8.45),) if z0 > E + AR else ((-8.45, -Ri), (Ri, 8.45))):
            m.caja((-.9, a, z0), (s, b, z1), "moldura", .04)
    for k in range(34):                                                        # dentículos
        yy = -8.2 + k * .5
        m.caja((0, yy - .12, ztop - .3), (.34, yy + .12, ztop - .05), "moldura", .02)
    m.torno((-.45, 0, ztop + .3), [(1.1, 0), (.5, .35), (.9, .8), (.5, 1.1), (.001, 1.5)], "moldura", 16)

    def esf(az, el, r):                                                        # az: -90..90 alrededor de -x
        return (-.9 - r * math.cos(el) * math.cos(az), r * math.cos(el) * math.sin(az), E + AR + r * math.sin(el))

    nel = 6
    for j in range(nel):                                                       # casetones
        e0, e1 = j * math.radians(72) / nel, (j + 1) * math.radians(72) / nel
        na = max(4, round(12 * math.cos((e0 + e1) / 2)))
        for i in range(na):
            a0, a1 = -math.pi / 2 + i * math.pi / na, -math.pi / 2 + (i + 1) * math.pi / na
            aros = []
            for ins, r in ((0.0, Ri), (.13, Ri), (.19, Ri + .2), (.3, Ri + .2), (.34, Ri + .3)):
                b0, b1 = a0 + (a1 - a0) * ins, a1 - (a1 - a0) * ins
                c0, c1 = e0 + (e1 - e0) * ins, e1 - (e1 - e0) * ins
                aros.append([esf(b0, c0, r), esf(b1, c0, r), esf(b1, c1, r), esf(b0, c1, r)])
            for p, q in zip(aros, aros[1:]):
                for k in range(4):
                    l = (k + 1) % 4
                    m.cara([p[k], p[l], q[l], q[k]], "caliza")
            m.cara(aros[-1], "moldura")
    n = 24
    for i in range(n):
        a0, a1 = -math.pi / 2 + i * math.pi / n, -math.pi / 2 + (i + 1) * math.pi / n
        m.cara([esf(a0, math.radians(72), Ri), esf(a1, math.radians(72), Ri), esf(0, math.pi / 2, Ri)], "caliza")
        # tambor interior y trasdós
        def cil(a, r, zz):
            return (-.9 - r * math.cos(a), r * math.sin(a), zz)
        m.cara([cil(a0, Ri, E), cil(a1, Ri, E), cil(a1, Ri, E + AR), cil(a0, Ri, E + AR)], "caliza")
        m.cara([cil(a0, Ri + 1.3, -.2), cil(a0, Ri + 1.3, E + AR + 2.4), cil(a1, Ri + 1.3, E + AR + 2.4), cil(a1, Ri + 1.3, -.2)], "caliza")
        m.cara([cil(a0, Ri + 1.3, E + AR + 2.4), (-.9, 0, ztop + .4), cil(a1, Ri + 1.3, E + AR + 2.4)], "losa")
        m.cara([cil(a0, Ri + 1.55, E + AR + 2.15), cil(a0, Ri + 1.55, E + AR + 2.5), cil(a1, Ri + 1.55, E + AR + 2.5), cil(a1, Ri + 1.55, E + AR + 2.15)], "moldura")
    pon(m, x, y, z, g)
    # bancos verdes de lamas sobre apoyos de hormigón (F037, F038)
    b = Malla("bethesda_banco")
    for s in (-.9, 0, .9):
        b.caja((s - .06, -.28, 0), (s + .06, .22, .42), "caliza", .02)
        b.caja((s - .06, .18, .3), (s + .06, .3, .86), "caliza", .02)
    for k in range(3):
        b.caja((-1.15, -.28 + k * .17, .42), (1.15, -.15 + k * .17, .465), "banco", .008)
        b.caja((-1.15, .135 + k * .018, .53 + k * .13), (1.15, .175 + k * .018, .63 + k * .13), "banco", .008)
    ca, sa = math.cos(math.radians(g)), math.sin(math.radians(g))
    primero = True
    for fila in range(8):
        for col in (-3, -2, -1, 1, 2, 3):
            lx, ly = 7.0 + fila * 1.6, col * 2.45 - math.copysign(.5, col)
            px, py = x + lx * ca - ly * sa, y + lx * sa + ly * ca
            pon(b if primero else "bethesda_banco", px, py, z, g + 90, 1.0, "caja", 180)
            primero = False


arcada()
obra_exterior()
balaustradas()
escalinatas()
escalinata_central()
plaza()
remate_fuente = fuente()
bow()
cherry()
pabellon()
concha()
(AQUI / "arq.json").write_text(json.dumps({"mallas": INFO, "instancias": INST, "fuente": remate_fuente}), encoding="utf-8")
print("TOTAL tris", sum(v["tris"] for v in INFO.values()))
