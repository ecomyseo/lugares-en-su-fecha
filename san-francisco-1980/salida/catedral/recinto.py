"""El recinto de 1980: suelos, terraza, escalinata de Taylor, muro de California, verja Crocker con su puerta, aparcamiento y talud de hiedra."""
import math

import numpy as np

from lib_cat import *  # noqa: F403

TERRAZA, APARC = 93.2, 94.0
S_VERJA, T_VERJA = -11.5, 96.1            # la de Sacramento se mete dentro de la parcela que deja «suelo» (hasta t 96,4)
NEGRO, PIEDRA_OSC, GRANITO = "#23211f", "#5d5853", "#8f8b85"
HOJA = ("#33431f", "#3d5027", "#2a3a1c", "#47592c")


def hojas(m, puntos, tam, semilla, colores=HOJA):
    """Matas: hojas sueltas como rombos inclinados, por las dos caras."""
    r = np.random.default_rng(semilla)
    pts = np.asarray(puntos, float)
    n = len(pts)
    u = r.normal(size=(n, 3))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(u, r.normal(size=(n, 3)))
    v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
    t = tam * r.uniform(.7, 1.3, n)[:, None]
    Q = np.stack([pts - u * t, pts - v * t * .65, pts + u * t, pts + v * t * .65], 1)
    k = r.integers(0, len(colores), n)
    for i, c in enumerate(colores):
        q = Q[k == i]
        if len(q):
            m.cuad(q, "c_lona", c)
            m.cuad(q[:, ::-1], "c_lona", c)


def mata(m, s0, s1, t0, t1, z, alto, n, tam, semilla, nucleo=True):
    """Masa de follaje sobre un rectángulo; z(s, t) = suelo."""
    if nucleo:
        with m.en(0, 1):
            for a in np.arange(s0, s1 - .01, 1.5):
                b = min(s1, a + 1.5)
                for u in np.arange(t0, t1 - .01, 3.0):
                    v = min(t1, u + 3.0)
                    zz = z((a + b) / 2, (u + v) / 2)
                    caja_st(m, a, b, u + .12, v - .12, zz - .5, zz + alto * .84, "c_lona", "#35472a", sin="b")
    r = np.random.default_rng(semilla)
    s, t = r.uniform(s0, s1, n), r.uniform(t0, t1, n)
    h = r.uniform(0, 1, n) ** .6 * alto
    if nucleo:                                   # las hojas, en la piel de la mata: arriba y en las dos caras largas
        cara = r.integers(0, 4, n)
        h = np.where(cara < 2, alto * r.uniform(.8, 1.02, n), h)
        t = np.where(cara == 2, t0 + r.uniform(-.02, .16, n), np.where(cara == 3, t1 - r.uniform(-.02, .16, n), t))
    pts = np.array([P(a, b, z(a, b) + c) for a, b, c in zip(s, t, h)])
    with m.en(0):
        hojas(m, pts, tam, semilla)
    with m.en(1):
        hojas(m, pts[::5], tam * 2.2, semilla)
    with m.en(2):
        caja_st(m, s0, s1, t0, t1, z((s0 + s1) / 2, (t0 + t1) / 2) - .3, z((s0 + s1) / 2, (t0 + t1) / 2) + alto * .7, "c_lona", HOJA[0], sin="b")


# ============================================================ suelos
def zona(s, t):
    """(clase, z) del suelo del recinto en (s, t); None: ahí hay edificio o escalera."""
    if (-108.8 < s < -40.9 and 23.7 < t < 53.4) or (-108.8 < s < -93.6 and 15.6 < t < 60.8) or (-134 < s < -108 and 24 < t < 53) or (-124 < s < -95 and 53 < t < 60) or (-135 < s < -126 and 55 < t < 68.4):
        return None
    if (-24.9 < s < -13 and 33.6 < t < 64.3) or (-23.6 < s < -13.4 and 78 < t < 95.6) or (-21.6 < s < -14.2 and 72.1 < t < 78) or (-135.9 < s < -90.8 and 73.1 < t < 96):
        return None
    if (-24.9 < s < -11.5 and 19 < t < 28) or (-37 < s < -24.9 and 16.85 < t < 23):
        return None
    if -24.9 < s < -11.4 and 28.0 < t < 33.6:          # el acceso lateral, que lo pone escaleras()
        return None
    if t < 16.85 or (s > -21 and t < 19):
        return "jardin", suelo(s, max(t, 12.6)) + .04
    if s < -40.8 and t < 24:
        k = min(1, (t - 16.85) / 7)
        return "jardin", (suelo(s, 16.85) + .06) * (1 - k) + 93.4 * k
    if -40.9 <= s < -24.9 and 22.9 <= t < 66 or (-40.9 <= s < -23.6 and 66 <= t < 66.5):
        return "terraza", TERRAZA
    if s >= -24.9:
        if s > -13 and 33.6 < t < 64.3:
            return "jardin", suelo(-11.3, t) + .5
        return "jardin", suelo(min(s, -11.3), t) + .35
    if s >= -37 and t >= 66:
        return "jardin", suelo(s, t) + .3
    if s < -109 and (t < 30 or t > 53):
        return "asfalto" if t > 53 else "jardin", suelo(s, t) + .05
    if t > 91:
        k = min(1, (t - 91) / 4.6)
        return "jardin", APARC * (1 - k) + (suelo(s, t) + .55) * k
    return "asfalto", APARC


def suelos(pz):
    m = pz.malla("catedral_suelo")
    ss = np.unique(np.concatenate([np.arange(-136.3, -11.4, 2.6), [-135.9, -108.8, -95, -90.8, -40.8, -37, -24.9, -23.6, -21, -13, -11.4]]))
    tt = np.unique(np.concatenate([np.arange(12.6, 96.3, 2.6), [16.85, 19, 22.9, 23.7, 28, 33.6, 53.4, 60.8, 64.3, 66, 73.1, 91, 96.3]]))
    col = {"jardin": ("c_lona", "#35422a"), "asfalto": ("c_hormigon", "#565451"), "terraza": ("c_hormigon", "#b9b5ab")}
    celdas = {}
    for i in range(len(ss) - 1):
        for j in range(len(tt) - 1):
            a, b, c, d = ss[i], ss[i + 1], tt[j], tt[j + 1]
            if b - a < .05 or d - c < .05:
                continue
            z = zona((a + b) / 2, (c + d) / 2)
            if z is None:
                continue
            e = .001
            Z = [zona(min(max(x, a + e), b - e), min(max(y, c + e), d - e)) for x, y in ((a, c), (b, c), (b, d), (a, d))]
            celdas[i, j] = (z[0], [q[1] if q and q[0] == z[0] else z[1] for q in Z])
    for (i, j), (cl, z) in celdas.items():
        a, b, c, d = ss[i], ss[i + 1], tt[j], tt[j + 1]
        esq = [(a, c), (b, c), (b, d), (a, d)]
        slot, color = col[cl]
        if cl == "terraza":
            color = varia(color, .05, np.random.default_rng(i * 97 + j))
        caras(m, [P(*p, h) for p, h in zip(esq, z)], Z3, slot, color)
        if cl == "jardin":
            with m.en(0):
                r = np.random.default_rng(i * 131 + j)
                k = int(.35 * (b - a) * (d - c))
                pts = np.array([P(x, y, z[0] + (z[1] - z[0]) * (x - a) / (b - a) * .5 + (z[3] - z[0]) * (y - c) / (d - c) + r.uniform(0, .05))
                                for x, y in zip(r.uniform(a, b, k), r.uniform(c, d, k))])
                if len(pts) and (c > 90 or (a > -38)):
                    hojas(m, pts, .075, i * 131 + j, ("#3d4c2a", "#47572f", "#364526", "#516136"))
        if cl == "asfalto":
            with m.en(0):
                pass
        # muretes en los saltos de nivel
        for (vi, vj), (p, q, zp, zq), (rp, rq) in (((i + 1, j), ((b, c), (b, d), z[1], z[2]), (0, 3)), ((i, j + 1), ((a, d), (b, d), z[3], z[2]), (0, 1))):
            if (vi, vj) in celdas:
                z2 = celdas[vi, vj][1]
                if abs(z2[rp] - zp) > .08 or abs(z2[rq] - zq) > .08:
                    n = (S3 if vi > i else T3) * (1 if zp > z2[rp] else -1)
                    caras(m, [P(*p, zp), P(*q, zq), P(*q, z2[rq]), P(*p, z2[rp])], n, "c_hormigon", "#8d897e")
    # juntas de las losas de la terraza
    with m.en(0):
        for s in np.arange(-40.8, -24.9, 1.6):
            caja_st(m, s - .012, s + .012, 23, 66, TERRAZA, TERRAZA + .006, "c_hormigon", "#77746c", sin="b")
        for t in np.arange(23, 66, 1.6):
            caja_st(m, -40.8, -24.9, t - .012, t + .012, TERRAZA, TERRAZA + .007, "c_hormigon", "#77746c", sin="b")


# ============================================================ escaleras
def pasamanos(m, p0, p1, alto=.92, color="#4d4f50"):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    m.barras([p0 + Z3 * alto], [p1 + Z3 * alto], .055, "c_acero", color, lados=8)
    n = max(2, round(np.linalg.norm(p1 - p0) / 1.6) + 1)
    for u in np.linspace(0, 1, n):
        q = p0 + (p1 - p0) * u
        m.barras([q], [q + Z3 * alto], .045, "c_acero", color)


def escaleras(pz):
    m = pz.malla("catedral_escalinata")
    z_ac = suelo(-11.5, 23.5)
    # escalinata de Taylor: 26 peldaños con descansillo, dos tramos
    n, h = 26, (TERRAZA - z_ac) / 26
    s = -11.75
    huellas = []
    for i in range(n):
        ancho = 1.1 if i in (8, 17) else .31                  # dos descansillos (lámina HABS A-1)
        z = z_ac + h * (i + 1)
        huellas.append((s, z))
        caja_st(m, s - ancho, s, 19.6, 27.4, z_ac - 1.6, z - .045, "c_hormigon", "#a29e93", sin="b")
        caja_st(m, s - ancho, s + .025, 19.6, 27.4, z - .045, z, "c_hormigon", "#b5b1a6")          # vuelo del peldaño
        s -= ancho
    caja_st(m, -24.95, s, 19.6, 27.4, z_ac - 1.6, TERRAZA, "c_hormigon", "#b5b1a6", sin="b")
    s_arriba = s
    # muretes escalonados
    for t0, t1 in ((19.0, 19.6), (27.4, 28.0)):
        tramos = [(-11.6, -14.4, z_ac + 1.6), (-14.4, -17.4, z_ac + 2.9), (-17.4, -20.6, z_ac + 4.3), (-20.6, -24.9, TERRAZA + 1.0)]
        for a, b, z in tramos:
            caja_st(m, b, a, t0, t1, z_ac - 1.6, z, "c_hormigon", "#9f9b90", sin="b")
            caja_st(m, b - .06, a + .06, t0 - .06, t1 + .06, z, z + .14, "c_hormigon", "#b3afa4")
    with m.en(0, 1):
        for t in (23.3, 23.7):                                             # barandilla central doble
            pasamanos(m, P(-11.9, t, z_ac), P(huellas[8][0] - .2, t, huellas[8][1]))
            pasamanos(m, P(huellas[9][0], t, huellas[8][1]), P(huellas[17][0] - .2, t, huellas[17][1]))
            pasamanos(m, P(huellas[18][0], t, huellas[17][1]), P(s_arriba, t, TERRAZA))
    acceso_lateral(m, z_ac)
    # escalones de la terraza hacia California, con su rellano y dos pasamanos
    za = 91.6
    poligono_h(m, [(-37, 16.85), (-24.9, 16.85), (-24.9, 18.2), (-37, 18.2)], za, "c_hormigon", "#a9a59a")
    for i in range(9):
        z = za + (TERRAZA - za) / 9 * (i + 1)
        t = 18.2 + i * .5
        caja_st(m, -35.0, -25.4, t, 23.0, z - 1.0, z - .045, "c_hormigon", "#a29e93", sin="b")
        caja_st(m, -35.0, -25.4, t - .025, t + .5, z - .045, z, "c_hormigon", "#b9b5ab")
    for a, b in ((-37.0, -35.0), (-25.4, -24.9)):
        caja_st(m, a, b, 18.2, 23.0, za - 1.5, TERRAZA + .02, "c_hormigon", "#9f9b90", sin="b")
    with m.en(0, 1):
        for s in (-32.2, -28.2):
            pasamanos(m, P(s, 18.3, za + .15), P(s, 22.6, TERRAZA))
    ensuciar(m, cornisas=(), base=z_ac, semilla=71, fuerza=.9)


def acceso_lateral(m, z_ac):
    """Entrada a nivel de calle entre la escalinata y Cathedral House (lámina HABS A-1): explanada, muro con puerta acristalada de dos hojas,
    verja a la derecha, poste y los muretes que contienen los parterres junto a la acera."""
    poligono_h(m, [(-19.0, 28.0), (-11.4, 28.0), (-11.4, 33.6), (-19.0, 33.6)], z_ac + .03, "c_hormigon", "#a5a197")
    caja_st(m, -24.9, -19.0, 28.0, 33.6, z_ac - 1.5, TERRAZA - .25, "c_prefabricado", "#9f9b90", sin="b")
    caja_st(m, -24.95, -18.92, 27.95, 33.6, TERRAZA - .25, TERRAZA - .1, "c_hormigon", "#b3afa4")
    f = E(-19.0, 29.2, z_ac)
    arco, _ = ojiva(1.2, 2.2, 2.4, .65, 9)                                                # arco apuntado (sfm005-00038)
    bloque(m, f, np.vstack([[0, 0], [2.4, 0], arco[::-1]]), 0, .14, "c_hierro", "#1d1f20")  # hueco oscuro
    cinta(m, f, np.vstack([[-.14, 0], arco + np.column_stack([(arco[:, 0] - 1.2) * .12, np.full(len(arco), .12)]), [2.54, 0]]),
          .28, 0, .24, "c_hormigon", "#bcb8ad")                                            # jambas y arquivolta de piedra
    with m.en(0, 1):
        for a in (.04, 1.16, 1.22, 2.34):                                                   # montantes de las dos hojas
            m.caja(f, a, a + .06, 0, 2.3, .14, .18, "c_hierro", "#3a2c20")
        for b in (.02, .28, 2.28, 2.74):
            m.caja(f, .04, 2.36, b, b + .06, .14, .18, "c_hierro", "#3a2c20")
    with m.en(0):
        for a in (1.05, 1.3):
            m.caja(f, a, a + .03, .95, 1.3, .18, .23, "c_acero", "#b59a55")                 # tiradores de latón
        m.caja(f, .1, 1.1, .3, 2.26, .141, .145, "c_acero", "#40494d")                      # vidrios
        m.caja(f, 1.3, 2.3, .3, 2.26, .141, .145, "c_acero", "#40494d")
        m.barras([P(-13.0, 29.0, z_ac)], [P(-13.0, 29.0, z_ac + 3.2)], .07, "c_acero", "#b9bab6")   # poste
        T = np.arange(31.6, 33.55, .14)                                                    # verja junto a la casa
        varillas(m, [P(-13.2, t, z_ac) for t in T], [P(-13.2, t, z_ac + 1.9) for t in T], .022, "c_hierro", NEGRO)
    for h in (.15, 1.75):
        m.barras([P(-13.2, 31.6, z_ac + h)], [P(-13.2, 33.6, z_ac + h)], .045, "c_hierro", NEGRO)
    for t0, t1 in ((12.6, 19.0), (28.0, 28.9)):                                            # muretes de los parterres
        for u in np.arange(t0, t1 - .01, 1.6):
            v = min(t1, u + 1.6)
            zz = suelo(-11.4, (u + v) / 2)
            caja_st(m, -11.65, -11.4, u, v - .01, zz - 1.2, zz + .48, "c_granito", GRANITO, sin="b")


# ============================================================ muro de California y antepechos
def muro_california(pz):
    m = pz.malla("catedral_muro_california")
    f = Su(-37.0, 16.85)
    L = 16.0
    COL = "#a09c92"
    top = 92.75
    base = suelo(-29, 16.8) - 1.6
    perfil_a(m, f, 0, L, [(-.45, base), (0, base), (0, 91.55), (-.45, 91.55)], "c_prefabricado", COL, puntas=True)
    for a0, a1 in ((0, .5), (4.1, 4.75), (8.35, 9.0), (12.6, 14.3), (15.5, 16)):          # machones entre los paños calados
        for z0, z1 in ((91.57, 92.05), (92.05, top - .18)):          # en dos alturas y 15 mm salidos: si no, la oclusión los deja negros
            caja_st(m, -37 + a0 + .048, -37 + a1 - .048, 16.835, 17.3, z0, z1, "c_prefabricado", COL, sin="ab")
    for a0, a1, n in ((.5, 4.1, 7), (4.75, 8.35, 7), (9.0, 12.6, 7), (14.3, 15.5, 3)):
        w = (a1 - a0) / n
        for c, atras in ((0.0, False), (-.45, True)):
            g = f.mueve(0, 0, c)
            for i in range(n):
                x = a0 + w * (i + .5)
                q, sube = ojiva(x, 0, w * .68, .9, 5)
                q = q + [0, top - .28 - sube]
                xi, xd = x - w / 2, x + w / 2
                cont = np.vstack([[xi, 91.55], [xi, top - .16], [xd, top - .16], [xd, 91.55], [x + w * .34, 91.55], q[::-1], [x - w * .34, 91.55]])
                T = triangular(cont)
                V = g.p(cont[:, 0], cont[:, 1], 0)
                caras(m, V[T], -f.n if atras else f.n, "c_prefabricado", COL)
        with m.en(0, 1):
            for i in range(n):
                x = a0 + w * (i + .5)
                q, sube = ojiva(x, 0, w * .68, .9, 5)
                q = np.vstack([[x - w * .34, 91.55], q + [0, top - .28 - sube], [x + w * .34, 91.55]])
                caras(m, [[f.p(*q[k], 0), f.p(*q[k + 1], 0), f.p(*q[k + 1], -.45), f.p(*q[k], -.45)] for k in range(len(q) - 1)],
                      [f.k * (-1) if 1 <= k < len(q) - 2 else f.u * (1 if k == 0 else -1) for k in range(len(q) - 1)], "c_hormigon", "#8d897f")
        with m.en(0):
            cinta(m, f, [(a0, 91.55), (a1, 91.55), (a1, top - .2), (a0, top - .2)], .09, 0, .05, "c_hormigon", "#aaa69b", cerrado=True)
    perfil_a(m, f, -.05, L + .05, [(-.52, top - .16), (.07, top - .16), (.09, top - .06), (.03, top), (-.52, top)], "c_hormigon", "#aca89d")
    with m.en(0):
        for a in (5.6, 11.3):                                               # juntas de encofrado
            m.caja(f, a, a + .02, base, 91.5, 0, .004, "c_hormigon", "#77746c")
    # continuación baja hasta la esquina de Taylor
    g = Su(-21.0, 16.85)
    perfil_a(m, g, 0, 9.4, [(-.4, base - .5), (0, base - .5), (0, 90.1), (.05, 90.2), (0, 90.3), (-.4, 90.3)], "c_prefabricado", COL)
    # antepecho calado al sur de la terraza, junto a Cathedral House
    calado(m, Su(-30.0, 23.0 + 10.0), 0, 5.1, TERRAZA, TERRAZA + 1.0, 0, paso=.55, grueso=.3)
    calado(m, Su(-24.9, 28.0), 0, .01, TERRAZA, TERRAZA + 1.0, 0) if False else None
    # seto recortado al pie del muro
    mata(m, -38.0, -20.0, 15.0, 16.2, lambda s, t: suelo(s, t), 1.15, 1400, .1, 81)
    ensuciar(m, cornisas=(top - .16, 91.5), base=base + 1.6, semilla=83)


# ============================================================ verja Crocker
def _z(s, t):
    return suelo(min(s, -11.0), min(t, 96.4))


def reja(m, st0, st1, fuera):
    """Tramo de zócalo de sillería oscura, albardilla de granito y forja, siguiendo la cuesta. fuera: hacia la calle."""
    p0, p1 = np.array(st0, float), np.array(st1, float)
    L = float(np.linalg.norm(p1 - p0))
    u = (p1 - p0) / L
    nrm = S3 * fuera[0] + T3 * fuera[1]
    pos = lambda d, o: p0 + u * d + np.array(fuera) * o
    z = lambda d: _z(*(p0 + u * d))
    pt = lambda d, o, h: P(*pos(d, o), z(d) + h)
    n = max(1, round(L / 1.5))
    d = np.linspace(0, L, n + 1)
    for a, b in zip(d[:-1], d[1:]):
        for o, sg in ((.2, 1), (-.2, -1)):
            caras(m, [pt(a, o, -1.3), pt(b, o, -1.3), pt(b, o, .8), pt(a, o, .8)], nrm * sg, "c_sillar", "#3f3b37")
            caras(m, [pt(a, o * 1.45, .8), pt(b, o * 1.45, .8), pt(b, o * 1.3, .9), pt(a, o * 1.3, .9)], nrm * sg + Z3 * .4, "c_granito", GRANITO)
            caras(m, [pt(a, o * 1.3, .9), pt(b, o * 1.3, .9), pt(b, 0, .98), pt(a, 0, .98)], Z3, "c_granito", GRANITO)
            caras(m, [pt(a, o, .8), pt(b, o, .8), pt(b, o * 1.45, .8), pt(a, o * 1.45, .8)], -Z3, "c_granito", GRANITO)
    with m.en(0):                                                              # sillares rústicos de la cara a la calle
        r = np.random.default_rng(int(abs(p0[0] * 13 + p0[1] * 7)))
        for k, (y0, y1) in enumerate(((-.05, .24), (.25, .53), (.54, .79))):
            x = -r.uniform(0, .4)
            while x < L:
                largo = r.uniform(.32, .72)
                a, b = max(0, x) + .012, min(L, x + largo) - .012
                x += largo
                if b - a < .08:
                    continue
                sal = .2 + r.uniform(.015, .05)
                col = varia(PIEDRA_OSC, .2, r)
                c = [pt(a, sal, y0 + .025), pt(b, sal, y0 + .025), pt(b, sal, y1 - .025), pt(a, sal, y1 - .025)]
    # forja
    paso = .15
    nb = max(2, int(L / paso))
    D = (np.arange(nb) + .5) * L / nb
    with m.en(0):
        B = [pt(x, 0, .96) for x in D]
        alt = [2.02 if i % 4 == 2 else (1.9 if i % 2 else 1.82) for i in range(nb)]
        A = [pt(x, 0, h) for x, h in zip(D, alt)]
        varillas(m, B, A, .022, "c_hierro", NEGRO)
        for i, (x, h) in enumerate(zip(D, alt)):
            piramide(m, *pos(x, 0), z(x) + h - .03, z(x) + h + (.13 if i % 4 == 2 else .085), .034, "c_hierro", NEGRO)
            if i % 4 == 2:                                                      # lanza en flor: dos pétalos
                for lado in (-1, 1):
                    varillas(m, [pt(x, 0, h - .2)], [pt(x + lado * .075, 0, h - .06)], .016, "c_hierro", NEGRO)
                    varillas(m, [pt(x + lado * .075, 0, h - .06)], [pt(x + lado * .1, 0, h + .03)], .012, "c_hierro", NEGRO)
                varillas(m, [pt(x, 0, 1.55), pt(x, 0, 1.55)], [pt(x - .12, 0, 1.3), pt(x + .12, 0, 1.3)], .014, "c_hierro", NEGRO)
        for i, x in enumerate(np.arange(.14, L - .1, .27)):                        # friso de roleos
            ang = np.linspace(0, 2 * math.pi, 5)
            q = [pt(x + .075 * math.cos(a), 0, 1.09 + .075 * math.sin(a)) for a in ang]
            varillas(m, q[:-1], q[1:], .016, "c_hierro", NEGRO)
    with m.en(1):
        D1 = (np.arange(max(1, int(L / .45))) + .5) * L / max(1, int(L / .45))
        m.barras([pt(x, 0, .96) for x in D1], [pt(x, 0, 1.95) for x in D1], .04, "c_hierro", NEGRO)
    for h, g in ((1.0, .045), (1.19, .035), (1.72, .045)):
        m.barras([pt(a, 0, h) for a in d[:-1]], [pt(b, 0, h) for b in d[1:]], g, "c_hierro", NEGRO)


def pilar(m, s, t, alto=2.15, lado=.56):
    z = _z(s, t)
    h = lado / 2
    caja_st(m, s - h - .06, s + h + .06, t - h - .06, t + h + .06, z - 1.2, z + .98, "c_granito", "#77736d", sin="b")
    caja_st(m, s - h, s + h, t - h, t + h, z + .98, z + alto, "c_granito", GRANITO, sin="ab")
    caja_st(m, s - h - .05, s + h + .05, t - h - .05, t + h + .05, z + alto, z + alto + .09, "c_granito", GRANITO)
    piramide(m, s, t, z + alto + .09, z + alto + .27, (h + .03) * 1.414, "c_granito", GRANITO)


def pilar_grande(m, s, t):
    """Pilar cilíndrico anillado con remate abultado (tipos 2 y 4 de la lámina)."""
    z = _z(s, t)
    caja_st(m, s - .62, s + .62, t - .62, t + .62, z - 1.2, z + .95, "c_granito", "#77736d", sin="b")
    per = [(.6, .95), (.56, 1.08), (.46, 1.14), (.45, 1.5), (.55, 1.55), (.55, 1.68), (.45, 1.74), (.45, 2.1), (.55, 2.15), (.55, 2.28), (.45, 2.34), (.45, 2.66),
           (.52, 2.72), (.62, 2.82), (.62, 2.96), (.48, 3.06), (.44, 3.14), (.04, 3.2)]
    m.torno(P(s, t, z), per, "c_granito", GRANITO, n=18)


def puerta_crocker(m):
    """Puerta de Sacramento: dos pilares grandes, dos pilarillos con jarrón y farol y hojas de forja con volutas, abiertas hacia dentro."""
    sa, sb = -45.6, -53.7
    for s in (sa - .45, sb + .45):
        pilar_grande(m, s, T_VERJA)
    cen = (sa + sb) / 2
    for s in (cen + 2.35, cen - 2.35):
        z = _z(s, T_VERJA)
        caja_st(m, s - .3, s + .3, T_VERJA - .3, T_VERJA + .3, z - 1.0, z + 2.3, "c_granito", GRANITO, sin="b")
        caja_st(m, s - .38, s + .38, T_VERJA - .38, T_VERJA + .38, z + 2.3, z + 2.45, "c_granito", GRANITO)
        with m.en(0, 1):
            m.torno(P(s, T_VERJA, z + 2.45), [(.24, 0), (.1, .12), (.09, .3), (.2, .42), (.17, .62), (.08, .72), (.06, .85)], "c_granito", "#6f6c66", n=12)
            m.torno(P(s, T_VERJA, z + 3.3), [(.06, 0), (.17, .12), (.19, .42), (.22, .45), (.06, .58), (.035, .7)], "c_hierro", NEGRO, n=8)
        for dz in (2.45,):
            reja(m, (s + (.3 if s > cen else -.3), T_VERJA), ((sa - 1.0) if s > cen else (sb + 1.0), T_VERJA), (0, 1))
        # hoja abierta
        lado = 1 if s > cen else -1
        bisagra = np.array([s - lado * .34, T_VERJA])
        ang = math.radians(76)
        dirv = np.array([-lado * math.cos(ang), -math.sin(ang)])
        ancho = 1.98
        zb = _z(bisagra[0], bisagra[1]) + .06
        pt = lambda d, h: P(*(bisagra + dirv * d), zb + h)
        cima = lambda d: 1.75 + .5 * (d / ancho) ** 2
        with m.en(0, 1):
            for h in (.08, .3, 1.55):
                m.barras([pt(0, h)], [pt(ancho, h)], .045, "c_hierro", NEGRO)
            m.barras([pt(0, 0), pt(ancho, 0)], [pt(0, 2.05), pt(ancho, cima(ancho))], .06, "c_hierro", NEGRO)
        with m.en(0):
            for d in np.arange(.14, ancho - .05, .14):
                varillas(m, [pt(d, .08)], [pt(d, cima(d))], .022, "c_hierro", NEGRO)
                m.barras([pt(d, cima(d))], [pt(d, cima(d) + .1)], .035, "c_hierro", NEGRO)
            for d0, h0, r in ((ancho - .38, 1.92, .3), (ancho - .9, 1.8, .2), (.35, 1.8, .16)):
                a = np.linspace(0, 3.6 * math.pi, 26)
                rr = r * (1 - a / (4.4 * math.pi))
                q = [pt(d0 + x * math.cos(y), h0 + x * math.sin(y)) for x, y in zip(rr, a)]
                m.barras(q[:-1], q[1:], .022, "c_hierro", NEGRO)
            for d in np.arange(.2, ancho - .1, .24):
                a = np.linspace(0, 2 * math.pi, 9)
                q = [pt(d + .09 * math.cos(x), .19 + .09 * math.sin(x)) for x in a]
                m.barras(q[:-1], q[1:], .014, "c_hierro", NEGRO)
        with m.en(2):
            m.barras([pt(0, 1.0)], [pt(ancho, 1.0)], .3, "c_hierro", NEGRO)


def verja(pz):
    m = pz.malla("catedral_verja_taylor")
    pilares = [40.4, 56.7, 64.2, 72.0, 79.7]
    for t0, t1 in ((33.6, 47.4), (50.2, 81.0), (85.0, 97.3)):
        cortes = [t0] + [t for t in pilares if t0 + .5 < t < t1 - .5] + [t1]
        for a, b in zip(cortes[:-1], cortes[1:]):
            reja(m, (S_VERJA, a + (.28 if a in pilares else 0)), (S_VERJA, min(b, T_VERJA) - (.28 if b in pilares else 0)), (1, 0))
    for t in pilares:
        pilar(m, S_VERJA, t)
    for t in (33.7, 81.0, 85.0):
        pilar(m, S_VERJA, t, 2.0, .46)
    for t in (47.15, 50.45):                                               # postes de forja con bola junto a la escalinata
        z = _z(-11.5, t)
        with m.en(0, 1):
            m.barras([P(-11.5, t, z + .95)], [P(-11.5, t, z + 2.25)], .09, "c_hierro", NEGRO)
            m.torno(P(-11.5, t, z + 2.22), [(.04, 0), (.12, .08), (.12, .16), (.02, .24)], "c_hierro", NEGRO, n=10)
    for t, t2 in ((47.3, 47.3), (50.3, 50.3)):                              # vueltas de la reja hacia la puerta
        reja(m, (-11.6, t), (-12.95, t2), (0, -1 if t < 49 else 1))
    pilar_grande(m, S_VERJA - .15, T_VERJA)
    mata(m, -12.9, -12.0, 52.0, 80.0, lambda s, t: suelo(-11.3, t) + .5, .85, 1700, .12, 91)
    mata(m, -12.8, -12.0, 36.0, 46.0, lambda s, t: suelo(-11.3, t) + .5, .7, 400, .12, 92)
    ensuciar(m, cornisas=(), base=88.6, semilla=93, fuerza=.7)

    m = pz.malla("catedral_verja_sacramento")
    for a, b in ((-11.9, -45.6 + 0), (-53.7, -93.3)):
        n = max(1, round(abs(b - a) / 7.6))
        S = np.linspace(a, b, n + 1)
        for i, (x, y) in enumerate(zip(S[:-1], S[1:])):
            ini = x - (.28 if i else (1.05 if a == -53.7 else 0))
            fin = y + (.28 if i < n - 1 else (1.05 if b == -45.6 else 0))
            reja(m, (ini, T_VERJA), (fin, T_VERJA), (0, 1))
            if i:
                pilar(m, x, T_VERJA)
        pilar(m, b if b < -90 else a, T_VERJA) if b < -90 else None
    puerta_crocker(m)
    ensuciar(m, cornisas=(), base=89.0, semilla=95, fuerza=.7)


# ============================================================ aparcamiento
def raya(m, s0, t0, s1, t1, ancho=.11):
    a, b = np.array((s0, t0), float), np.array((s1, t1), float)
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array((-u[1], u[0])) * ancho / 2
    caras(m, [P(*(a - n), APARC + .012), P(*(b - n), APARC + .012), P(*(b + n), APARC + .012), P(*(a + n), APARC + .012)], Z3, "c_pintura", "#c9c7bd")


def aparcamiento(pz):
    m = pz.malla("catedral_aparcamiento")
    with m.en(0, 1):
        for s in np.arange(-86.0, -53.0, 2.75):
            raya(m, s, 85.6, s - 1.1, 90.8)
        for s in np.arange(-84.0, -40.0, 2.75):
            raya(m, s, 62.0, s, 67.4)
        for s in np.arange(-80.0, -50.0, 2.75):
            raya(m, s, 73.0, s, 78.4)
        raya(m, -50.0, 76.0, -50.0, 81.0, .18)                                  # flecha
        caras(m, [P(-50.45, 76.2, APARC + .012), P(-49.55, 76.2, APARC + .012), P(-50.0, 75.0, APARC + .012)], Z3, "c_pintura", "#c9c7bd")
        # bordillo del talud
        caja_st(m, -91.0, -54.0, 90.95, 91.15, APARC - .1, APARC + .16, "c_hormigon", "#9a978d", sin="b")
        caja_st(m, -41.0, -37.0, 90.95, 91.15, APARC - .1, APARC + .16, "c_hormigon", "#9a978d", sin="b")
    with m.en(0):                                                             # parches de asfalto
        r = np.random.default_rng(5)
        for k in r.permutation(35)[:18]:                                      # una por casilla: solapados salen negros
            s, t = -86 + (k % 7) * 6 + r.uniform(.4, 1.2), 57 + (k // 7) * 5.8 + r.uniform(.4, 1.6)
            caras(m, [P(s + x, t + y, APARC + .006) for x, y in ((0, 0), (r.uniform(1, 4), r.uniform(-.2, .3)), (r.uniform(1, 4), r.uniform(1, 3)), (r.uniform(-.3, .3), r.uniform(1, 2.5)))],
                  Z3, "c_hormigon", varia("#4c4a47", .12, r))
    # garita con tejadillo plano y barrera corta
    s, t = -44.5, 91.0
    for f, L in ((E(s + .8, t - .8, APARC), 1.6), (O(s - .8, t + .8, APARC), 1.6), (Su(s - .8, t - .8, APARC), 1.6), (No(s + .8, t + .8, APARC), 1.6)):
        h = Hueco(L / 2, 1.05, .95, .95, prof=.05)
        m.muro(f, 0, L, 0, 2.35, [h], "c_pintura", "#d8d6cc")
        m.ventana(f, h, "corredera", "#b9b8b0", cortina=("nada", 0))
        with m.en(0):
            m.caja(f, -.02, .06, 0, 2.35, -.02, .025, "c_pintura", "#c5c3b8")
            m.caja(f, .1, L - .1, .95, 1.05, 0, .1, "c_pintura", "#c5c3b8")
    caja_st(m, s - 1.05, s + 1.05, t - 1.05, t + 1.05, APARC + 2.35, APARC + 2.52, "c_pintura", "#e3e1d8")
    with m.en(0, 1):
        m.barras([P(s - 1.1, t + .3, APARC)], [P(s - 1.1, t + .3, APARC + 1.05)], .14, "c_pintura", "#d8d6cc")
        for i in range(6):
            m.barras([P(s - 1.15, t + .3 - i * .5, APARC + 1.02)], [P(s - 1.15, t + .3 - (i + 1) * .5, APARC + 1.02)], .09, "c_pintura", "#e8e6dc" if i % 2 else "#a33a2c")
        piramide(m, s + 1.6, t - .9, APARC, APARC + .6, .2, "c_pintura", "#c9682c", 8, r1=.04)
        # farola doble
        s, t = -72.0, 72.0
        fuste(m, s, t, APARC, APARC + 6.0, .08, "c_acero", "#7d8082", 8)
        fuste(m, s, t, APARC, APARC + .25, .2, "c_hormigon", "#8d897f", 8, tapa=True)
        m.barras([P(s - .6, t, APARC + 5.9)], [P(s + .6, t, APARC + 5.9)], .07, "c_acero", "#7d8082")
        for d in (-.62, .62):
            caja_st(m, s + d - .22, s + d + .22, t - .16, t + .16, APARC + 5.8, APARC + 6.05, "c_acero", "#8b8e90")
            caja_st(m, s + d - .17, s + d + .17, t - .11, t + .11, APARC + 5.77, APARC + 5.8, "c_pintura", "#d9d7cc")
        # postes de los carteles de aparcamiento (la leyenda la pone «carteles» si la tiene)
        for s, t in ((-34.0, 66.0),):
            fuste(m, s, t, TERRAZA, APARC + 2.4, .04, "c_acero", "#8a8d8f", 6, tapa=True)
            caja_st(m, s + .02, s + .05, t - .25, t + .25, APARC + 1.75, APARC + 2.4, "c_pintura", "#e6e4da")
    # talud de hiedra junto a la verja de Sacramento
    def zt(s, t):
        z = zona(s, t)
        return z[1] if z else APARC
    mata(m, -90.0, -56.0, 91.2, 95.6, zt, .35, 2600, .2, 97)


def construir(pz):
    suelos(pz)
    escaleras(pz)
    muro_california(pz)
    verja(pz)
    aparcamiento(pz)
