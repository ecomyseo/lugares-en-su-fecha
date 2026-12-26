"""Sun Yat-sen de Beniamino Bufano (1937): 6,71 m; pedestal de granito rosa (2,15) y figura de chapa de acero con cabeza y manos de granito."""
from base import *  # noqa: F401,F403

ROSA, PIEL, PELO = "#b39288", "#c0a68e", "#8c7260"


def anillos(m, f, filas, slot, color, n=40, suave=50, tapa=True, base=False):
    """Superficie por secciones: filas = [(b, semiancho, semifondo, c_centro, exponente)]."""
    an = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = []
    for b, a, c, cc, e in filas:
        x, y = np.cos(an), np.sin(an)
        x, y = np.sign(x) * np.abs(x) ** (2 / e) * a, np.sign(y) * np.abs(y) ** (2 / e) * c
        V.append(f.p(x, np.full(n, b), cc + y))
    V = np.concatenate(V)
    F = []
    for k in range(len(filas) - 1):
        for i in range(n):
            j = (i + 1) % n
            p, q, r, s = k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i
            F += [(p, q, r), (p, r, s)]
    F = np.array(F)
    # que la cara mire hacia fuera
    P0 = V[F]
    cen = V.mean(0)
    nor = np.cross(P0[:, 1] - P0[:, 0], P0[:, 2] - P0[:, 0])
    if (nor * (P0.mean(1) - cen)).sum() < 0:
        F = F[:, ::-1]
    m.malla_suelta(V, F, slot, color, suave)
    for hacer, k, s in ((tapa, len(filas) - 1, 1), (base, 0, -1)):
        if hacer:
            R = V[k * n:(k + 1) * n]
            c = R.mean(0)
            T = np.array([[c, R[i], R[(i + 1) % n]] for i in range(n)])
            if np.cross(T[0, 1] - c, T[0, 2] - c)[2] * s < 0:
                T = T[:, ::-1]
            m.tri(T, slot, color)


def bola(m, f, a, b, c, ra, rb, rc, slot, color, n=10, k=6):
    fil = [(b - rb * np.cos(v), max(ra * np.sin(v), ra * .04), max(rc * np.sin(v), rc * .04), c, 2.0) for v in np.linspace(0, np.pi, k + 1)]
    g = f.mueve(a, 0, 0)
    anillos(m, g, fil, slot, color, n=n, suave=60, tapa=False)


def tubo(m, puntos, radios, slot, color, n=14):
    """Tubo de radio variable por una polilínea del mundo, con las puntas cerradas."""
    Q = np.asarray(puntos, float)
    R = np.broadcast_to(np.asarray(radios, float), (len(Q),))
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    ref = np.array([1.0, .3, .2])
    V = []
    for p, t, r in zip(Q, T, R):
        u = np.cross(t, ref)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        V.append(p + np.outer(np.cos(a), u) * r + np.outer(np.sin(a), v) * r)
    V = np.concatenate(V + [Q[:1] - T[:1] * R[0] * .5, Q[-1:] + T[-1:] * R[-1] * .5])
    F = []
    for k in range(len(Q) - 1):
        for i in range(n):
            j = (i + 1) % n
            F += [(k * n + i, k * n + j, (k + 1) * n + j), (k * n + i, (k + 1) * n + j, (k + 1) * n + i)]
    for i in range(n):
        j = (i + 1) % n
        F += [(len(Q) * n, j, i), (len(Q) * n + 1, (len(Q) - 1) * n + i, (len(Q) - 1) * n + j)]
    m.malla_suelta(V, np.array(F), slot, color, 60)


def construir(pz):
    s, t = 612.9, -52.1
    z = H(s, t)
    m = pz.malla("sunyatsen", pantallas=(1.0, .2, .05))
    f = Marco.calle(s, t, z, "este")                                       # a: norte; c: este (hacia donde mira)
    # ---- pedestal
    anillos(m, f, [(-.3, 1.52, 1.29, 0, 3.2), (.28, 1.52, 1.29, 0, 3.2), (.34, 1.47, 1.24, 0, 3.2)], "c_granito", ROSA, n=48, suave=45)
    anillos(m, f, [(.34, 1.02, .98, 0, 3.6), (2.12, .775, .70, 0, 3.6), (2.15, .75, .68, 0, 3.6)], "c_granito", ROSA, n=48, suave=45)
    for l in (-1, 1):                                                       # contrafuertes escalonados de los costados
        g = f.mueve(l * .95, 0, -.08)
        anillos(m, g, [(.34, .28, .66, 0, 8), (.95, .21, .58, 0, 8), (.98, .19, .56, 0, 8)], "c_granito", "#ad8b81", n=32, suave=30)
        g = f.mueve(l * .80, 0, -.12)
        anillos(m, g, [(.34, .24, .45, 0, 8), (2.02, .12, .33, 0, 8), (2.05, .11, .32, 0, 8)], "c_granito", "#ad8b81", n=32, suave=30)
    # ---- medallón en el frente (inclinado como la cara del pedestal)
    bm, rm = 1.05, .55
    cara = lambda b: .98 + (.70 - .98) * (b - .34) / (2.12 - .34) + .012
    an = np.linspace(0, 2 * np.pi, 49)
    perfil = [(rm, .0), (rm - .012, .045), (rm - .13, .05), (rm - .15, .02), (.0, .012)]
    for (r0, c0), (r1, c1) in zip(perfil[:-1], perfil[1:]):
        Q, UV = [], []
        for a0, a1 in zip(an[:-1], an[1:]):
            q, u = [], []
            for r, c, a in ((r0, c0, a0), (r0, c0, a1), (r1, c1, a1), (r1, c1, a0)):
                b = bm + r * np.cos(a)
                q.append(f.p(r * np.sin(a) * -1, b, cara(b) + c))
                u.append((.5 - r * np.sin(a) / (2 * rm) * -1, .5 - r * np.cos(a) / (2 * rm)))
            Q.append(q)
            UV.append(u)
        Q, UV = np.array(Q), np.array(UV)
        n_ = np.cross(Q[0, 1] - Q[0, 0], Q[0, 2] - Q[0, 0])
        if np.linalg.norm(n_) < 1e-9:
            n_ = np.cross(Q[0, 2] - Q[0, 0], Q[0, 3] - Q[0, 0])
        if n_ @ f.n < 0:
            Q, UV = Q[:, ::-1], UV[:, ::-1]
        # a crece hacia el norte = derecha de quien lo mira desde el este
        a_loc = f.local(Q)[..., 0]
        b_loc = f.local(Q)[..., 1]
        UV = np.stack([.5 + a_loc / (2 * rm), .5 - (b_loc - bm) / (2 * rm)], -1)
        m.cuad(Q, "plaza_medallon", UV=UV)
    with m.en(0):
        for a in np.linspace(0, 2 * np.pi, 92, endpoint=False):
            b = bm + (rm - .03) * np.cos(a)
            bola(m, f, (rm - .03) * np.sin(a), b, cara(b) + .048, .012, .012, .012, "plaza_inox", "#e4e6e6", n=6, k=3)
    # ---- figura: el faldón cónico
    y0 = 2.15
    robe = [(y0, .66, .455, 0, 2.5), (y0 + .9, .585, .41, 0, 2.5), (y0 + 1.8, .515, .365, 0, 2.5), (y0 + 2.45, .465, .33, 0, 2.5)]
    anillos(m, f, robe, "plaza_inox", "#e4e6e6", n=22, suave=9)        # chapas planas soldadas: cada paño coge la luz a su aire

    def borde(b, ang):
        k = np.interp(b, [r[0] for r in robe], [r[1] for r in robe])
        d = np.interp(b, [r[0] for r in robe], [r[2] for r in robe])
        x, y = np.cos(ang), np.sin(ang)
        return f.p(np.sign(x) * np.abs(x) ** .8 * k, b, np.sign(y) * np.abs(y) ** .8 * d)

    # costuras: la tapeta central y las dos laterales que bajan de las mangas
    for ang, gr in ((np.pi / 2, .045), (np.pi * .12, .028), (np.pi * .88, .028), (np.pi * 1.5, .03)):
        tubo(m, [borde(b, ang) for b in np.linspace(y0 + .02, y0 + 2.42, 8)], gr, "plaza_inox", "#c2c7c9", n=8)
    with m.en(0):
        for b in (y0 + .09, y0 + 2.36):                                     # hileras de remaches
            for ang in np.linspace(0, 2 * np.pi, 34, endpoint=False):
                p = borde(b, ang)
                bola(m, f, f.local(p)[0], b, f.local(p)[2], .014, .014, .014, "plaza_inox", "#eef0f0", n=6, k=3)
    anillos(m, f, [(y0 + 2.42, .475, .34, 0, 2.5), (y0 + 2.47, .478, .342, 0, 2.5), (y0 + 2.50, .465, .33, 0, 2.5)], "plaza_inox", "#e2e5e6", n=56, suave=30)
    # ---- torso y hombros
    torso = [(y0 + 2.50, .455, .32, 0, 2.3), (y0 + 2.90, .47, .33, .0, 2.2), (y0 + 3.25, .50, .33, -.01, 2.2), (y0 + 3.48, .49, .31, -.02, 2.2),
             (y0 + 3.66, .41, .26, -.03, 2.1), (y0 + 3.77, .27, .20, -.02, 2.0), (y0 + 3.82, .16, .15, -.01, 2.0)]
    anillos(m, f, torso, "plaza_inox", "#d8dcde", n=56, suave=70)
    for l in (-1, 1):                                                       # mangas anchas que se juntan en el vientre
        pts = [(.30, 3.52, -.05), (.45, 3.32, -.03), (.50, 3.00, .02), (.47, 2.74, .12), (.33, 2.64, .27), (.15, 2.66, .34)]
        tubo(m, [f.p(l * a, y0 + b, c) for a, b, c in pts], [.13, .15, .16, .155, .14, .11], "plaza_inox", "#d2d6d8", n=20)
    anillos(m, f, [(y0 + 3.80, .135, .135, 0, 2), (y0 + 3.93, .118, .118, 0, 2), (y0 + 3.945, .10, .10, 0, 2)], "plaza_inox", "#cfd3d5", n=28, suave=30)
    with m.en(0, 1):                                                        # botonadura
        for b in np.linspace(y0 + 2.88, y0 + 3.79, 14):
            c = np.interp(b, [r[0] for r in torso], [r[2] + r[3] for r in torso])
            bola(m, f, 0, b, c + .006, .022, .022, .016, "plaza_inox", "#eceeee", n=8, k=4)
    # ---- manos de granito: la de encima con los dedos cruzados, la de debajo con los dedos hacia abajo
    bola(m, f, -.02, y0 + 2.72, .39, .17, .085, .07, "c_granito", PIEL, n=16, k=8)
    for i in range(4):
        b = y0 + 2.775 - i * .042
        tubo(m, [f.p(-.14, b + .012, .40), f.p(0, b, .455), f.p(.15, b - .012, .43)], [.022, .024, .02], "c_granito", PIEL, n=8)
    bola(m, f, .02, y0 + 2.62, .40, .11, .10, .065, "c_granito", PIEL, n=14, k=8)
    for i in range(4):
        a = -.072 + i * .048
        tubo(m, [f.p(a, y0 + 2.62, .43), f.p(a, y0 + 2.48, .435), f.p(a, y0 + 2.36 + abs(i - 1.5) * .02, .40)], [.025, .023, .019], "c_granito", PIEL, n=8)
    # ---- cabeza (0,62 m), de granito, con los rasgos
    h0 = y0 + 3.93
    cab = [(h0 - .02, .09, .10, .0, 2), (h0 + .05, .145, .165, .025, 2.2), (h0 + .12, .19, .20, .025, 2.3), (h0 + .24, .215, .225, .012, 2.3), (h0 + .36, .225, .235, .0, 2.2),
           (h0 + .48, .215, .23, -.008, 2.1), (h0 + .56, .18, .20, -.012, 2.0), (h0 + .615, .12, .135, -.015, 2.0), (h0 + .64, .04, .045, -.015, 2.0)]
    anillos(m, f, cab, "c_granito", PIEL, n=32, suave=70)
    anillos(m, f, [(y0 + 3.90, .10, .10, 0, 2), (h0 + .06, .10, .105, 0, 2)], "c_granito", PIEL, n=20, tapa=False)
    with m.en(0, 1):
        anillos(m, f, [(h0 + .40, .228, .215, -.04, 2.2), (h0 + .50, .22, .215, -.04, 2.1), (h0 + .58, .175, .185, -.04, 2), (h0 + .645, .06, .07, -.035, 2)], "c_granito", PELO, n=28, suave=70)
        tubo(m, [f.p(a, h0 + .385, c) for a, c in ((-.155, .185), (-.08, .24), (0, .232), (.08, .24), (.155, .185))], [.02, .028, .022, .028, .02], "c_granito", PIEL, n=8)
        for l in (-1, 1):
            bola(m, f, l * .08, h0 + .335, .222, .038, .017, .016, "c_granito", "#8a705e", n=10, k=4)
            tubo(m, [f.p(l * .08 - .045, h0 + .352, .228), f.p(l * .08, h0 + .362, .243), f.p(l * .08 + .045, h0 + .352, .228)], .009, "c_granito", PIEL, n=6)
            bola(m, f, l * .222, h0 + .29, -.015, .025, .075, .045, "c_granito", PIEL, n=10, k=6)
        tubo(m, [f.p(0, h0 + .37, .232), f.p(0, h0 + .27, .268), f.p(0, h0 + .235, .272)], [.018, .026, .032], "c_granito", PIEL, n=10)
        for l in (-1, 1):
            bola(m, f, l * .028, h0 + .232, .252, .022, .019, .022, "c_granito", PIEL, n=8, k=4)
            tubo(m, [f.p(0, h0 + .19, .248), f.p(l * .05, h0 + .182, .243), f.p(l * .095, h0 + .155, .212)], [.014, .013, .006], "c_granito", PELO, n=6)
        tubo(m, [f.p(-.06, h0 + .145, .218), f.p(0, h0 + .15, .234), f.p(.06, h0 + .145, .218)], .013, "c_granito", "#a8806e", n=8)
        bola(m, f, 0, h0 + .075, .175, .065, .04, .035, "c_granito", PIEL, n=10, k=5)


def memorial(pz):
    """PZ-090: placa de bronce de 1951 sobre dos pies (la celosía de hoy no está probada)."""
    s, t = 636.0, -58.7
    z = H(s, t)
    m = pz.malla("memorial", colision="caja")
    f = Marco.calle(s, t, z, "norte")
    for a in (-.5, .5):
        m.caja(f, a - .05, a + .05, -.1, 1.28, -.08, -.02, "c_bronce", "#55503f", sin=())
    m.caja(f, -.66, .66, .72, 1.72, -.07, .0, "c_bronce", "#6e5f4e", sin=(), bisel=.015)
    m.cuad([f.p([-.62, .62, .62, -.62], [.755, .755, 1.685, 1.685], .004)], "plaza_placa", UV=[[[0, 1], [1, 1], [1, 0], [0, 0]]])
    with m.en(0, 1):                                                        # águila de alas rectas
        bola(m, f, 0, 1.53, .02, .045, .085, .028, "c_bronce", "#a08a62")
        bola(m, f, 0, 1.63, .025, .025, .03, .025, "c_bronce", "#a08a62", n=8, k=4)
        for l in (-1, 1):
            for i in range(7):
                a0, a1 = sorted((l * .035, l * (.36 - i * .035)))
                m.caja(f, a0, a1, 1.605 - i * .018, 1.62 - i * .018, 0, .022 - i * .002, "c_bronce", "#a08a62", bisel=.003)
        m.caja(f, -.11, .11, 1.425, 1.448, 0, .022, "c_bronce", "#a08a62", bisel=.004)
