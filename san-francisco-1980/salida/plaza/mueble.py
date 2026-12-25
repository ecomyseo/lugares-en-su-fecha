"""Bancos, farolas propias de la plaza y las sombrillas de la terraza del International Building (lo repetido, con instancias)."""
import math

import shapely.ops

from arriates import arriates
from suelo import aparcamiento_1981
from base import *  # noqa: F401,F403


def bancos(pz):
    o = objetos()
    lawn = shapely.unary_union([a["g"] for a in arriates()])
    sitios, puestos = [], []
    libre = LOSA_P.buffer(-.4).difference(CAJA_ESC.buffer(.6)).difference(shapely.Point(612.9, -52.1).buffer(2.6))
    for n in range(34, 45):
        a, b = st(o[f"PZ-{n:03d}"])
        k = max(1, int(round(np.linalg.norm(b - a) / 2.0)))
        for i in range(k):
            p0 = a + (b - a) * (i + .5) / k
            # al borde de arriate más cercano: espalda al arriate, asiento hacia el paseo
            for g in sorted((q["g"] for q in arriates() if q["clase"] in ("cesped", "tierra")), key=lambda g: g.distance(shapely.Point(*p0))):
                L_ = g.exterior.length
                d0 = g.exterior.project(shapely.Point(*p0))
                hallado = None
                for salto in (0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0, 4.5, -4.5, 6, -6):
                    q0 = np.array(g.exterior.interpolate((d0 + salto) % L_).coords[0])
                    u = np.array(g.exterior.interpolate((d0 + salto + .9) % L_).coords[0]) - np.array(g.exterior.interpolate((d0 + salto - .9) % L_).coords[0])
                    u /= np.linalg.norm(u)
                    nor = np.array([u[1], -u[0]])                            # hacia fuera (contorno antihorario)
                    p = q0 + nor * .48
                    cuerpo = LineString([p - u * .95, p + u * .95]).buffer(.36, cap_style=2)
                    if libre.contains(cuerpo) and not lawn.intersects(cuerpo) and not any(cuerpo.intersects(x) for x in puestos):
                        hallado = p, nor, cuerpo
                        break
                if hallado:
                    break
            if not hallado:
                continue
            p, nor, cuerpo = hallado
            puestos.append(cuerpo.buffer(.25))
            z = H(*p)
            w = P(*(p + nor), z) - P(*p, z)
            giro = math.degrees(math.atan2(-w[0], w[1]))                    # +y local hacia donde mira el asiento
            q = P(*p, z)
            sitios.append((q[0], q[1], z, giro, 1.0))
    m = pz.malla("banco", instancias=sitios, colision="caja", pantallas=(1.0, .2, .04))
    f = Marco((0, 0, 0), (-1, 0, 0))                                        # n = +y
    L = .93
    with m.en(0):
        for c in (.21, .09, -.03, -.15):
            m.caja(f, -L, L, .42, .46, c - .052, c + .052, "c_madera", varia("#b5793f", .08), sin=(), bisel=.007)
        for i, b in enumerate((.56, .69, .82)):
            c = -.25 - (b - .46) * .22
            m.caja(f, -L, L, b - .055, b + .055, c - .018, c + .018, "c_madera", varia("#b5793f", .08), sin=(), bisel=.006)
    with m.en(1, 2):
        m.caja(f, -L, L, .40, .46, -.21, .27, "c_madera", "#b5793f", sin=())
        m.caja(f, -L, L, .52, .88, -.34, -.29, "c_madera", "#b5793f", sin=())
    with m.en(0, 1):
        for a in (-.72, .72):
            m.barras(f.p(a, 0, .18), f.p(a, .42, .18), .045, "c_hierro", "#2a2724")
            m.barras(f.p(a, 0, -.14), f.p(a, .42, -.14), .045, "c_hierro", "#2a2724")
            m.barras(f.p(a, .40, -.24), f.p(a, .88, -.34), .045, "c_hierro", "#2a2724")
            m.barras(f.p(a, .40, -.25), f.p(a, .40, .25), .045, "c_hierro", "#2a2724")


def farolas(pz):
    o = objetos()
    sitios = []
    fuera = LOSA_P.difference(shapely.unary_union([a["g"] for a in arriates()]).buffer(.35))
    fuera = fuera.difference(aparcamiento_1981().buffer(.5))                # ninguna farola de la plaza dentro del aparcamiento
    for n in range(93, 100):
        ob = o[f"PZ-{n:03d}"]
        p = shapely.Point(ob["s"], ob["t"])
        if not fuera.contains(p):
            p = shapely.ops.nearest_points(fuera, p)[0]
        q = P(p.x, p.y, H(p.x, p.y))
        sitios.append((q[0], q[1], q[2], 0, 1.0))
    m = pz.malla("farola_plaza", instancias=sitios, colision="caja", pantallas=(1.0, .2, .05))
    negro = "#1e2022"
    c = (0, 0, 0)
    m.torno(c, [(.22, 0), (.22, .08), (.17, .14), (.13, .45), (.085, .7), (.095, .76), (.075, .82), (.05, 3.55), (.08, 3.6), (.05, 3.68), (.06, 3.75)], "c_hierro", negro, n=16)
    with m.en(0):
        for a in np.linspace(0, 2 * np.pi, 10, endpoint=False):
            m.barras(np.array([np.cos(a) * .074, np.sin(a) * .074, .84]), np.array([np.cos(a) * .051, np.sin(a) * .051, 3.5]), .016, "c_hierro", "#26282a")
    m.torno(c, [(.10, 3.75), (.135, 3.8), (.22, 4.2), (.225, 4.21)], "c_pintura", "#cfd2c6", n=6, suave=10)
    for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
        d = np.array([np.sin(a), np.cos(a), 0])
        m.barras(d * .137 + [0, 0, 3.8], d * .225 + [0, 0, 4.21], .022, "c_hierro", negro)
    m.torno(c, [(.0, 3.8), (.14, 3.78), (.14, 3.81)], "c_hierro", negro, n=6, suave=10)
    m.torno(c, [(.27, 4.2), (.28, 4.24), (.17, 4.34), (.09, 4.39), (.05, 4.40), (.035, 4.44), (.055, 4.47), (.0, 4.55)], "c_hierro", negro, n=12)


def sombrillas(pz):
    o = objetos()
    # cotas de la terraza y del cuerpo alto que construye «kearny» (salida/kearny/torres.py, bajo)
    for k, (n, col, z) in enumerate(((129, "#c9bfa6", 33.97), (130, "#7d3b30", 33.97), (131, "#41584a", 36.46))):
        ob = o[f"PZ-{n:03d}"]
        q = P(ob["s"], ob["t"], z)
        m = pz.malla(f"sombrilla_{k + 1}", instancias=[(q[0], q[1], q[2], 0, 1.0)], colision="ninguna", pantallas=(1.0, .2, .05))
        m.torno((0, 0, 0), [(.22, 0), (.2, .05), (.03, .08), (.025, 2.45), (.0, 2.55)], "c_acero", "#bfc2c2", n=10)
        ang = np.linspace(0, 2 * np.pi, 9)
        T = []
        for a0, a1 in zip(ang[:-1], ang[1:]):
            T.append([[0, 0, 2.45], [1.5 * np.cos(a0), 1.5 * np.sin(a0), 2.0], [1.5 * np.cos(a1), 1.5 * np.sin(a1), 2.0]])
        T = np.array(T, float)
        m.tri(T, "c_lona", col)
        m.tri(T[:, ::-1] - [0, 0, .02], "c_lona", col)
        for a0, a1 in zip(ang[:-1], ang[1:]):
            p, r = np.array([1.5 * np.cos(a0), 1.5 * np.sin(a0), 2.0]), np.array([1.5 * np.cos(a1), 1.5 * np.sin(a1), 2.0])
            m.cuad([[p - [0, 0, .18], r - [0, 0, .18], r, p]], "c_lona", col)
            m.cuad([[p, r, r - [0, 0, .18], p - [0, 0, .18]]], "c_lona", col)
        m.torno((0, 0, 0), [(.04, .70), (.45, .70), (.45, .73), (0, .73)], "c_pintura", "#d9d6cc", n=16)
        with m.en(0, 1):
            for a in (0.4, 2.0, 3.5, 5.2):
                d = np.array([np.cos(a), np.sin(a), 0])
                g = Marco(d * .85, (-d[1], d[0], 0))
                m.caja(g, -.22, .22, .43, .47, -.22, .22, "c_pintura", "#d9d6cc", sin=())
                for x in (-.2, .2):
                    for y in (-.2, .2):
                        m.barras(g.p(x, 0, y), g.p(x, .45, y), .025, "c_acero", "#bfc2c2")
                lejos = 1 if (g.n @ d) > 0 else -1
                m.barras(g.p([-.2, .2], .45, lejos * .2), g.p([-.2, .2], .88, lejos * .24), .025, "c_acero", "#bfc2c2")
                m.caja(g, -.22, .22, .68, .86, lejos * .23 - .012, lejos * .23 + .012, "c_pintura", "#d9d6cc", sin=())


def construir(pz):
    bancos(pz)
    farolas(pz)
    sombrillas(pz)
