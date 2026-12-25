"""Jardineras en rampa de California, entrada con escalera y toldo, machón de granito y jardineras.json.
Medidas sobre la HAER CA-12-4 (septiembre de 1981) con la cámara recalibrada (s 176, t 7,0): ver NOTAS.md."""
import json
from pathlib import Path

from comun import *  # noqa: F403

CARA = 12.0          # cara a la calle de los muretes (entre la acera y el zócalo)
MURO, ALBARD = "#77736a", "#bbb7ab"


def fondo_de(s):
    """t del zócalo detrás de cada punto: el cuerpo central está retranqueado."""
    if 187.9 <= s <= 219.1:
        return 15.0
    return 15.45 if s > 237.7 else 13.3


# (id, s0, s1, alto sobre la acera en cada extremo, contenido, alto de la planta sobre la acera)
CALIFORNIA = (("fm-J1", 199.8, 208.0, .22, 1.15, "arbustos densos verde oscuro y trepadora que rebosa la albardilla", 2.7),
              ("fm-J2", 216.4, 222.4, .22, .95, "arbustos densos verde oscuro y trepadora que rebosa la albardilla", 2.3))
MASON = (("fm-J4", 163.5, 168.6, 82.0, 95.0),)
# Sur de la entrada de Mason, leído en las aéreas de 1981 y 1984 (datos/revision/z5.json, z5-007): césped, paseo claro que lo
# rodea por el sur y el este y sale a Mason, y arriate triangular contra California. Error de la lectura: unos 2,5 m en s.
CESPED = ((156.3, 19.3), (162.0, 19.8), (166.2, 21.6), (168.0, 26.0), (167.5, 32.5), (157.0, 34.0))
PASEO = ((154.0, 17.0), (160.0, 17.7), (165.8, 19.7), (168.9, 23.5), (169.2, 30.0), (169.0, 34.0))
ARRIATE_SUR = ((161.0, 13.2), (169.8, 12.8), (169.8, 16.6), (165.0, 16.0))


def bloque(m, pts, slot, color):
    """Prisma de 8 vértices (s, t, z): los 4 de abajo en antihorario y los 4 de arriba en el mismo orden."""
    V = np.array([[*xy(s, t), z] for s, t, z in pts])
    for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
        m.cuad([V[list(q)]], slot, color)


def murete(m, p, q, z_p, z_q, grueso, color=MURO, alb=ALBARD, paso=1.0):
    """Murete de (s,t) a (s,t) con la coronación recta de z_p a z_q, albardilla de 0,22 m volada y juntas."""
    (s0, t0), (s1, t1) = p, q
    L = math.hypot(s1 - s0, t1 - t0)
    n = max(1, round(L / paso))
    ds, dt = (s1 - s0) / L, (t1 - t0) / L
    ns, nt = -dt * grueso, ds * grueso            # hacia la izquierda del recorrido: el interior
    for i in range(n):
        a, b = i / n, (i + 1) / n
        sa, ta, sb, tb = s0 + (s1 - s0) * a, t0 + (t1 - t0) * a, s0 + (s1 - s0) * b, t0 + (t1 - t0) * b
        za, zb = z_p + (z_q - z_p) * a, z_p + (z_q - z_p) * b
        ga, gb = suelo(sa, ta) - .35, suelo(sb, tb) - .35
        col = varia(color, .05, m.azar)
        bloque(m, [(sa, ta, ga), (sb, tb, gb), (sb + ns, tb + nt, gb), (sa + ns, ta + nt, ga),
                   (sa, ta, za - .2), (sb, tb, zb - .2), (sb + ns, tb + nt, zb - .2), (sa + ns, ta + nt, za - .2)], "c_hormigon", col)
        v = .055                                   # vuelo de la albardilla y junta entre piezas
        j = .008 / max(L, .1)                      # junta de 8 mm (a y b van en fracción del largo)
        a2, b2 = a + j, b - j
        sa, ta, sb, tb = s0 + (s1 - s0) * a2, t0 + (t1 - t0) * a2, s0 + (s1 - s0) * b2, t0 + (t1 - t0) * b2
        za, zb = z_p + (z_q - z_p) * a2, z_p + (z_q - z_p) * b2
        os_, ot = dt * v, -ds * v
        col = varia(alb, .06, m.azar)
        bloque(m, [(sa + os_, ta + ot, za - .2), (sb + os_, tb + ot, zb - .2), (sb + ns - os_, tb + nt - ot, zb - .2), (sa + ns - os_, ta + nt - ot, za - .2),
                   (sa + os_ * .6, ta + ot * .6, za), (sb + os_ * .6, tb + ot * .6, zb), (sb + ns - os_ * .6, tb + nt - ot * .6, zb), (sa + ns - os_ * .6, ta + nt - ot * .6, za)],
               "c_hormigon", col)
        with m.en(0):                              # chorretón de riego bajo la albardilla
            if m.azar.random() < .7:
                f, l = fac(s0, t0, s1, t1, z=0)
                x = l * a + m.azar.random() * l / n
                zz = z_p + (z_q - z_p) * x / l - .21
                m.cuad([f.p([x - .03, x + .03, x + .09, x - .09], [zz - .2 - m.azar.random() * .5] * 2 + [zz] * 2, .006)], "c_hormigon", "#6e6a5e")


def california(m):
    salen = []
    for ident, s0, s1, h0, h1, planta, alto in CALIFORNIA:
        z0, z1 = suelo(s0, CARA) + h0, suelo(s1, CARA) + h1
        murete(m, (s0, CARA), (s1, CARA), z0, z1, .26)
        t0, t1 = fondo_de(s0 + .3), fondo_de(s1 - .3)
        murete(m, (s0, t0), (s0, CARA), z0, z0, .24, paso=1.6)       # costado oeste
        murete(m, (s1, CARA), (s1, t1), z1, z1, .24, paso=1.6)       # costado este
        def tierra(s, t):                              # en rampa, y nunca por debajo del terreno (la cuesta asomaba)
            return max(z0 + (z1 - z0) * (s - s0) / (s1 - s0) - .1, suelo(s, t) + .03)

        n = max(2, round((s1 - s0) / .8))
        cortes = sorted(set([float(v) for v in np.linspace(s0 + .2, s1 - .2, n + 1)] + ([219.1] if s0 < 219.1 < s1 else [])))
        poli = [[s0 + .2, CARA + .25, tierra(s0 + .2, CARA + .25)], [s1 - .2, CARA + .25, tierra(s1 - .2, CARA + .25)]]
        for a, b in zip(cortes[:-1], cortes[1:]):
            tf = fondo_de((a + b) / 2)
            tt = np.linspace(CARA + .25, tf, 4)
            for c, d in zip(tt[:-1], tt[1:]):
                V = np.array([[*xy(p, q), tierra(p, q)] for p, q in ((a, c), (b, c), (b, d), (a, d))])
                m.cuad([V], "c_hormigon", "#3f3426")
        atras = [[s1 - .2, fondo_de(s1 - .3) - .05, tierra(s1 - .2, fondo_de(s1 - .3))]]
        if s0 < 219.1 < s1:
            atras += [[219.1, 13.25, tierra(219.1, 13.25)], [219.1, 14.95, tierra(219.1, 14.95)]]
        atras.append([s0 + .2, fondo_de(s0 + .3) - .05, tierra(s0 + .2, fondo_de(s0 + .3))])
        with m.en(0):                              # tierra suelta, grava y hojas secas
            for _ in range(int((s1 - s0) * 18)):
                s = s0 + .3 + m.azar.random() * (s1 - s0 - .6)
                t = CARA + .3 + m.azar.random() * (fondo_de(s) - CARA - .4)
                z = tierra(s, t) + .005
                r = .02 + m.azar.random() * .05
                V = np.array([[*xy(s - r, t), z], [*xy(s, t - r * .7), z], [*xy(s + r, t), z + .01], [*xy(s, t + r * .7), z + .01]])
                m.cuad([V], "c_hormigon", ["#57472f", "#6b5a3a", "#8a7248", "#2c241a"][int(m.azar.integers(4))])
        salen.append((ident, "Jardinera en rampa de la fachada a California", planta, alto, poli + atras))
    return salen


def capa(m, zona, dz, color, material="c_hormigon"):
    """Suelo en (s, t) sobre el terreno, troceado a 1 m para que siga la cuesta."""
    import sys

    sys.path.append("D:/dev/san-francisco-1980/salida/suelo/_lib")          # shapely (la instaló «suelo»; solo se lee)
    import shapely
    from shapely.geometry import box
    x0, y0, x1, y1 = zona.bounds
    tris = []
    for a in np.arange(np.floor(x0), x1, 1.0):
        for b in np.arange(np.floor(y0), y1, 1.0):
            for r in shapely.get_parts(zona.intersection(box(a, b, a + 1, b + 1))):
                if r.geom_type == "Polygon" and r.area > 1e-3:
                    for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(r)):
                        q = np.array(tri.exterior.coords[:3])
                        (ax, ay), (bx, by) = q[1] - q[0], q[2] - q[0]
                        if ax * by - ay * bx < 0:
                            q = q[::-1]
                        tris.append([[*xy(*p), suelo(*p) + dz] for p in q])
    m.tri(np.array(tris), material, color)


def explanada_sur(m):
    import sys

    sys.path.append("D:/dev/san-francisco-1980/salida/suelo/_lib")
    from shapely.geometry import LineString, Polygon
    cesped = Polygon(CESPED)
    paseo = LineString(PASEO).buffer(1.3, cap_style=2).difference(cesped).difference(Polygon([(170.4, 10), (175, 10), (175, 40), (170.4, 40)]))
    capa(m, cesped, .03, "#4d672c", "fairmont_cesped")
    capa(m, paseo, .022, "#b9b4a8")
    z = max(suelo(*p) for p in ARRIATE_SUR)
    for p, q in zip(ARRIATE_SUR, ARRIATE_SUR[1:] + ARRIATE_SUR[:1]):
        murete(m, p, q, suelo(*p) + .22, suelo(*q) + .22, .18, color="#a9a69e", alb="#bcb8ae", paso=1.2)
    capa(m, Polygon(ARRIATE_SUR).buffer(-.15), .16, "#463a2a")
    poli = [[p, q, suelo(p, q) + .16] for p, q in ARRIATE_SUR]
    return [("fm-J3", "Arriate triangular al sur del césped de Mason", "seto recortado bajo y mata verde", min(.9, z), poli)]


def mason(m):
    """Arriates de la explanada de Mason: bordillo de piedra moldurado y tierra; el seto lo planta «vegetacion»."""
    salen = explanada_sur(m)
    for ident, s0, s1, t0, t1 in MASON:
        z = suelo((s0 + s1) / 2, (t0 + t1) / 2)
        for p, q in (((s0, t1), (s0, t0)), ((s0, t0), (s1, t0)), ((s1, t0), (s1, t1)), ((s1, t1), (s0, t1))):
            murete(m, p, q, suelo(*p) + .34, suelo(*q) + .34, .24, color="#a9a69e", alb="#bcb8ae", paso=1.2)
        ss = np.linspace(s0 + .2, s1 - .2, 5)
        tt = np.linspace(t0 + .2, t1 - .2, 9)
        for a, b in zip(ss[:-1], ss[1:]):
            for c, d in zip(tt[:-1], tt[1:]):
                V = np.array([[*xy(p, q), suelo(p, q) + .24] for p, q in ((a, c), (b, c), (b, d), (a, d))])
                m.cuad([V], "c_hormigon", varia("#463a2a", .12, m.azar))
        poli = [[p, q, suelo(p, q) + .24] for p, q in ((s0 + .25, t0 + .25), (s1 - .25, t0 + .25), (s1 - .25, t1 - .25), (s0 + .25, t1 - .25))]
        salen.append((ident, "Arriate de la explanada de Mason", "seto recortado bajo y mata verde", z + .9 - z, poli))
    return salen


def entrada(m):
    """Escalera que sube hacia el este tras un paño blanco, con pasamanos oscuro y toldo blanco de faldón festoneado."""
    s0, s1 = 228.0, 240.0
    z0, z1 = suelo(s0, 12.3) + .15, suelo(232.0, 12.3) + .2
    murete(m, (s0, 12.3), (232.0, 12.3), z0, z1, .22, color="#dedbd0", alb="#d3cfc2")
    z2 = suelo(238.0, 12.3) + 1.95
    murete(m, (232.0, 12.3), (238.0, 12.3), z1, z2, .22, color="#dedbd0", alb="#d3cfc2")
    for k in range(12):                                           # peldaños detrás del paño
        a, b = 232.0 + k * .5, 232.5 + k * .5
        zz = suelo(232.0, 13.0) + .12 + k * .17
        bloque(m, [(a, 12.52, suelo(b, 13) - .3), (b, 12.52, suelo(b, 13) - .3), (b, 13.28, suelo(b, 13) - .3), (a, 13.28, suelo(b, 13) - .3),
                   (a, 12.52, zz), (b, 12.52, zz), (b, 13.28, zz), (a, 13.28, zz)], "c_granito_claro", varia("#96928a", .05, m.azar))
    P = lambda s, z: np.array([*xy(s, 12.2), z])
    m.barras([P(232.0, z1 + .55)], [P(238.0, z2 + .55)], .06, "c_hierro", "#242422", lados=6)
    for k in range(7):
        s = 232.0 + k
        z = z1 + (z2 - z1) * k / 6
        m.barras([P(s, z)], [P(s, z + .55)], .045, "c_hierro", "#242422", lados=6)
    # toldo de lona blanca a dos aguas suaves, con faldón festoneado
    za = suelo(236.0, 11.0) + 2.65
    for a, b in zip(np.arange(232.6, 240.0, .925), np.arange(233.525, 240.9, .925)):
        col = varia("#e7e4da", .025, m.azar)
        V = np.array([[*xy(a, 11.3), za], [*xy(b, 11.3), za], [*xy(b, 13.28), za + .55], [*xy(a, 13.28), za + .55]])
        m.cuad([V], "c_lona", col)
        m.cuad([V[::-1] - np.array([0, 0, .015])], "c_lona", "#bcb9ae")
        f, L = fac(a, 11.3, b, 11.3, z=za)
        onda = [(L * k / 8, -.2 - .1 * math.sin(math.pi * k / 8)) for k in range(9)]
        losa(m, f, onda + [(L, .02), (0, .02)], -.012, .004, "c_lona", col)
    for s in (232.7, 239.9):
        m.barras([np.array([*xy(s, 11.35), suelo(s, 11.35) - .05])], [np.array([*xy(s, 11.35), za])], .06, "c_dorado", lados=8)
        m.barras([np.array([*xy(s, 11.35), za])], [np.array([*xy(s, 13.28), za + .5])], .035, "c_acero", "#9a9a94", lados=6)


def machon(m):
    """Machón de granito rústico jaspeado junto a la entrada (la hiedra la pone «vegetacion»)."""
    s0, s1, t0, t1 = 196.2, 197.0, 12.05, 12.85
    z = suelo(s1, t0) - .3
    alto = 4.3
    n = 13
    for i in range(n):
        y0, y1 = z + alto * i / n, z + alto * (i + 1) / n - .018
        corte = s0 + .25 + m.azar.random() * .3
        for a, b in ((s0, corte - .008), (corte + .008, s1)):
            e = m.azar.random() * .035
            pts = [(a - e, t0 - e), (b + e, t0 - e), (b + e, t1 + e), (a - e, t1 + e)]
            bloque(m, [(p, q, y0) for p, q in pts] + [(p, q, y1) for p, q in pts], "c_granito",
                   varia(["#706b64", "#858077", "#5a5751"][int(m.azar.integers(3))], .08, m.azar))
        with m.en(0):
            for _ in range(14):
                s, y = s0 + m.azar.random() * (s1 - s0), y0 + m.azar.random() * (y1 - y0)
                r = .006 + m.azar.random() * .014
                V = np.array([[*xy(s - r, t0 - .04), y], [*xy(s, t0 - .04), y - r], [*xy(s + r, t0 - .04), y], [*xy(s, t0 - .04), y + r]])
                m.cuad([V], "c_granito", ["#55514b", "#99948a"][int(m.azar.integers(2))])
    bloque(m, [(s0 - .07, t0 - .07, z + alto), (s1 + .07, t0 - .07, z + alto), (s1 + .07, t1 + .07, z + alto), (s0 - .07, t1 + .07, z + alto),
               (s0, t0, z + alto + .2), (s1, t0, z + alto + .2), (s1, t1, z + alto + .2), (s0, t1, z + alto + .2)], "c_granito_claro", "#98938a")


def mamposteria(m, f, a0, a1, b0, b1, lado=.42, c=0.0):
    """Muro de piedra irregular: celdas de Voronoi con cara abombada y junta hundida, entre (a0, b0) y (a1, b1)."""
    from scipy.spatial import Voronoi
    W, H = a1 - a0, b1 - b0
    na, nb = max(1, round(W / (lado * 1.25))), max(1, round(H / (lado * .82)))
    P = np.array([[(i + .5 + (.25 if j % 2 else -.25) + (m.azar.random() - .5) * .62) * W / na, (j + .5 + (m.azar.random() - .5) * .62) * H / nb]
                  for j in range(nb) for i in range(na)])
    P[:, 0] = np.clip(P[:, 0], .05, W - .05)
    espejo = np.concatenate([P, P * [-1, 1], P * [1, -1], P * [-1, 1] + [2 * W, 0], P * [1, -1] + [0, 2 * H]])   # así las celdas acaban en el borde
    V = Voronoi(espejo)
    m.plano(f, a0, a1, b0, b1, c, "c_estuco_viejo", "#8f8675")
    for k in range(len(P)):
        q = V.vertices[V.regions[V.point_region[k]]]
        cen = q.mean(0)
        q = q[np.argsort(np.arctan2(q[:, 1] - cen[1], q[:, 0] - cen[0]))]
        medio = max(.05, float(np.sqrt(geo.area(q) / math.pi)))
        for _ in range(2):                                        # esquinas gastadas: dos pasadas de Chaikin
            sig = np.roll(q, -1, 0)
            q = np.stack([q * .8 + sig * .2, q * .2 + sig * .8], 1).reshape(-1, 2)
        vuelo = .02 + .035 * m.azar.random()
        col = varia(["#b5a68c", "#a3967f", "#c2b59b", "#988d7c", "#af9a7c"][int(m.azar.integers(5))], .1, m.azar)
        slot = "c_arenisca" if m.azar.random() < .7 else "c_granito"
        # la piedra: contorno rehundido lo que mide la junta, canto redondeado y cara
        anillos = [(1 - .004 / medio, c - .006), (1 - .014 / medio, c + vuelo * .55), (1 - .05 / medio, c + vuelo * .9), (1 - .1 / medio, c + vuelo)]
        R = [f.p(a0 + cen[0] + (q[:, 0] - cen[0]) * e, b0 + cen[1] + (q[:, 1] - cen[1]) * e, z) for e, z in anillos]
        for r0, r1 in zip(R[:-1], R[1:]):
            m.cuad(np.stack([r0, np.roll(r0, -1, 0), np.roll(r1, -1, 0), r1], 1), slot, col, marco=f)
        n = len(q)
        m.tri(np.stack([R[-1][[0] * (n - 2)], R[-1][1:n - 1], R[-1][2:n]], 1), slot, col, marco=f)


def porche(m):
    """Entrada de Canlis' bajo la marquesina: puerta oscura y muro de piedra irregular a los dos lados.
    La forma es la de la foto de 2008; en la HAER de 1981 el sitio queda en sombra. Lo decidió el usuario el 25/12/2026.
    La marquesina y el rótulo son de «carteles»."""
    s0, s1, p0, p1, fondo = 208.05, 216.35, 209.3, 211.4, 15.0
    z = suelo((s0 + s1) / 2, fondo)
    cima = 3.5
    f, L = fac(s0, fondo - .45, s1, fondo - .45, z=z)
    a0, a1 = p0 - s0, p1 - s0

    def caja(a, b, y0, y1, c0, c1, slot, color, bisel=.012):
        m.caja(f, a, b, y0, y1, c0, c1, slot, color, bisel=bisel)

    mamposteria(m, f, 0, a0, -.5, cima)
    mamposteria(m, f, a1, L, -.5, cima)
    mamposteria(m, f, a0, a1, 2.65, cima, lado=.34)
    # cantos del muro: jambas y dintel del hueco, y los dos extremos
    for a in (a0, a1):
        m.cuad([f.p([a, a, a, a], [-.5, -.5, 2.65, 2.65], [-.4, .02, .02, -.4])], "c_arenisca", "#857a69")
        m.cuad([f.p([a, a, a, a], [-.5, -.5, 2.65, 2.65], [.02, -.4, -.4, .02])], "c_arenisca", "#857a69")
    m.cuad([f.p([a0, a1, a1, a0], [2.65] * 4, [-.4, -.4, .02, .02])], "c_arenisca", "#6d6457")
    for a in (0, L):
        m.cuad([f.p([a, a, a, a], [-.5, -.5, cima, cima], [-.45, .02, .02, -.45])], "c_arenisca", "#857a69")
        m.cuad([f.p([a, a, a, a], [-.5, -.5, cima, cima], [.02, -.45, -.45, .02])], "c_arenisca", "#857a69")
    # puerta de dos hojas de madera oscura con vidrio, tras un retranqueo de 0,3 m
    med = (a0 + a1) / 2
    for a, b in ((a0, med - .006), (med + .006, a1)):
        m.plano(f, a + .12, b - .12, .3, 2.45, -.33, "c_ventana", "#15191b")
        for q in ((a, a + .13, -.4, 2.65), (b - .13, b, -.4, 2.65), (a + .13, b - .13, -.4, .32), (a + .13, b - .13, 2.43, 2.65)):
            caja(*q, -.4, -.28, "c_madera", "#2f241a")
        x = med + (-.17 if b < med else .17)
        m.barras([f.p(x, .85, -.22)], [f.p(x, 1.45, -.22)], .035, "c_dorado", lados=8)
    caja(-.05, L + .05, cima, cima + .3, -.45, .12, "c_hormigon", "#96928a")


def escribe(lista):
    out = []
    for ident, nombre, contenido, alto, poli in lista:
        out.append({"id": ident, "nombre": nombre, "contenido": contenido, "alto_m": round(alto, 2),
                    "z_tierra": round(float(np.mean([p[2] for p in poli])), 2),
                    "st": [[round(p[0], 2), round(p[1], 2)] for p in poli],
                    "poligono": [[round(v, 2) for v in xy(p[0], p[1])] for p in poli],
                    "tierra_z": [round(float(p[2]), 2) for p in poli],
                    "ya_modelado": False})
    out.append({"id": "fm-J5", "nombre": "Hiedra en la cara oeste y a la calle del machón de granito", "contenido": "hiedra trepadora", "alto_m": 3.6,
                "z_tierra": round(suelo(196.2, 12.0), 2), "st": [[196.15, 12.0], [196.6, 12.0]],
                "poligono": [[round(v, 2) for v in xy(196.15, 12.0)], [round(v, 2) for v in xy(196.6, 12.0)]],
                "tierra_z": [round(suelo(196.15, 12.0), 2), round(suelo(196.6, 12.0), 2)], "ya_modelado": False})
    f = Path(__file__).parent / "jardineras.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def construir(pz):
    m = pz.malla("jardineras")
    lista = california(m) + mason(m)
    entrada(m)
    machon(m)
    porche(m)
    escribe(lista)
