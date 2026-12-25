"""Verja de bronce con sus pilares, muro de Cushman, césped, patio trasero y setos."""
import math

from comun import *

GIRO = math.degrees(math.atan2(*geo.eje_california()[1][::-1]))
MOD = 1.24                                  # largo del módulo de bronce: dos círculos
ALTO_MURO = .85
PIEDRA = "#85594b"

CAL = [71.5, 79.8, 88.2, 96.6, 105.4, 113.0, 120.6, 128.2, 135.5]
MASON = [13.3, 22.5, 31.8, 41.0, 50.5, 60.0, 69.5, 79.0, 88.0, 96.2]
SAC = [71.5, 79.8, 88.2, 96.6, 105.4, 113.0, 120.6, 128.2, 135.6]


def acera(s, t):
    """Cota de la acera por fuera de la verja que pasa por (s, t)."""
    if t < 14.5:
        t = 13.0
    elif s > 135:
        s = 136.0
    elif t > 95.5:
        t = 96.8
    return float(cota.cota(*geo.de_calle(s, t)))


# ============================================================ paño de bronce

def cinta(m, f, P, ancho, c, hondo=.014, color=BRONCE, alterna=False, puntas=False):
    """Pletina de sección triangular por los puntos (a, b): la arista mira a la calle."""
    P = np.asarray(P, float)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    n = np.column_stack([-d[:, 1], d[:, 0]])
    w = np.full(len(P), ancho) if np.isscalar(ancho) else np.asarray(ancho, float)
    iz, de = P + n * w[:, None] / 2, P - n * w[:, None] / 2
    I = f.p(iz[:, 0], iz[:, 1], c - hondo)
    D = f.p(de[:, 0], de[:, 1], c - hondo)
    R = f.p(P[:, 0], P[:, 1], c + hondo)
    for i in range(len(P) - 1):
        col = varia(color, .03, m.azar) if not alterna else (color if i % 2 else "#3b5046")
        m.cuad([[D[i], D[i + 1], R[i + 1], R[i]], [R[i], R[i + 1], I[i + 1], I[i]]], "mansion_bronce", col)


def curva(pts, n):
    """Catmull-Rom por los puntos de control."""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    k = len(p) - 3
    for x in np.linspace(0, k - 1e-6, n + 1):
        i, u = int(x), x - int(x)
        p0, p1, p2, p3 = p[i:i + 4]
        out.append(.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)


def voluta(x, y, r, a0, giro, n=6):
    a = np.linspace(a0, a0 + giro, n)
    rr = np.linspace(r, r * .35, n)
    return np.column_stack([x + rr * np.cos(a), y + rr * np.sin(a)])


def medio(m, f, x0, espejo, fino):
    """Medio módulo (0,62 m), según la foto de detalle de HABS: círculo de borde estriado, tallo de acanto en diagonal, roleo en S que lo cruza,
    hoja grande abierta en abanico hacia el círculo siguiente, cinta estriada en ángulo, capullos y volutas."""
    def P(a):
        a = np.asarray(a, float).copy()
        a[:, 0] += x0
        if espejo:
            a[:, 1] = .40 - a[:, 1]
        return a

    def hoja(pts, ancho, n, c, hondo=.014, dientes=0.0):
        h = curva(pts, n)
        w = ancho * np.sin(np.linspace(.28, math.pi - .04, len(h))) ** .8 + .006
        if dientes:
            w = w * (1 + dientes * (np.arange(len(h)) % 2 * 2 - 1))
        cinta(m, f, P(h), w, c, hondo)

    cx, cy, R = .205, .2, .178
    n = 16 if fino else 6
    g = np.linspace(0, 2 * math.pi, n + 1)
    cinta(m, f, P(np.column_stack([cx + R * np.cos(g), cy + R * np.sin(g)])), .042, 0, .012, alterna=fino)
    r2 = curva([(.03, .345), (.11, .31), (.155, .22), (.245, .155), (.30, .07), (.40, .04), (.49, .085)], 9 if fino else 3)
    cinta(m, f, P(r2), .021, -.01)
    r1 = curva([(.035, .055), (.115, .10), (.20, .195), (.285, .30), (.37, .355), (.47, .31)], 7 if fino else 3)
    if not fino:
        cinta(m, f, P(r1), .03, .014)
        return
    # tallo de acanto en diagonal, con el borde dentado, y sus hojas
    cinta(m, f, P(r1), np.linspace(.022, .03, len(r1)) * (1 + .45 * (np.arange(len(r1)) % 2 * 2 - 1)), .018, .016)
    hoja([(.20, .19), (.14, .165), (.10, .115), (.075, .14)], .058, 4, .024, .018, .3)          # capullo bajo
    hoja([(.19, .175), (.20, .11), (.165, .075), (.13, .085)], .05, 4, .02, .016, .3)
    hoja([(.085, .165), (.082, .25), (.115, .315), (.165, .31)], .046, 4, .016)                 # hoja en gancho
    hoja([(.29, .305), (.29, .36), (.345, .385), (.41, .38)], .03, 3, .006)
    # hoja grande que sale del círculo y se abre
    hoja([(.335, .085), (.385, .17), (.425, .28), (.50, .355), (.615, .36)], .078, 7, .004, .02, .12)
    hoja([(.385, .20), (.405, .30), (.45, .375)], .028, 3, .012)
    # cinta estriada en ángulo entre los círculos
    cinta(m, f, P([(.39, .105), (.445, .17), (.50, .225), (.56, .17), (.62, .105)]), .072, -.012, .006, alterna=True)
    hoja([(.50, .105), (.53, .055), (.585, .04), (.625, .06)], .05, 3, .012)
    cinta(m, f, P(voluta(.047, .085, .034, -1.6, -4.4, 4)), .019, .016)
    cinta(m, f, P(voluta(.05, .315, .034, 1.6, 4.4, 4)), .019, -.008)
    cinta(m, f, P(voluta(.205, .04, .028, 3.1, 4.2, 4)), .016, .012)


def modulo_bronce(pz, nombre, inst, niveles=((0, True), (1, False))):
    m = pz.malla(nombre, instancias=inst, colision="ninguna", pantallas=(1.0, .025, .006))
    f = Marco((0, 0, 0), (1, 0, 0))
    for niv, fino in niveles:
        with m.en(niv):
            medio(m, f, 0.0, False, fino)
            medio(m, f, MOD / 2, True, fino)
            m.barras(f.p(0, .425, 0), f.p(MOD, .425, 0), .055, "mansion_bronce", BRONCE, lados=6 if fino else 3)
            if fino:
                m.caja(f, 0, MOD, -.035, .012, -.025, .025, "mansion_bronce", BRONCE, sin=())
    with m.en(0):
        m.caja(f, -.012, .012, -.02, .41, -.02, .02, "mansion_bronce", BRONCE, sin=("abajo",))           # montante fino
    with m.en(2):
        for y0, y1 in ((0, .06), (.16, .26), (.38, .45)):
            for c, giro in ((0.0, 1), (0.0, -1)):
                q = f.p([0, MOD, MOD, 0], [y0, y0, y1, y1], c)
                m.cuad([q if giro > 0 else q[::-1]], "mansion_bronce", BRONCE)


# ============================================================ pilares y murete

def pilar_verja(pz, inst):
    """Pilar de arenisca (HABS): basa, fuste con recuadro, collarino, capitel muy volado y bloque encima."""
    m = pz.malla("pilar_verja", instancias=inst, colision="caja", pantallas=(1.0, .035, .008))
    f = Marco((0, 0, 0), (1, 0, 0))
    perfil = [(.39, -.45), (.39, .30), (.36, .36), (.315, .38), (.305, 1.30), (.345, 1.325), (.345, 1.37), (.31, 1.39), (.31, 1.46),
              (.36, 1.52), (.43, 1.585), (.47, 1.60), (.47, 1.695), (.34, 1.71), (.33, 1.98), (.30, 2.0), (0, 2.02)]
    # pilar cuadrado con caras planas: el torno de cuatro lados redondeaba las normales y parecía un cilindro
    def fuste(per):
        for dirx in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)):
            g = Marco((0, 0, 0), dirx)
            for (r0, z0), (r1, z1) in zip(per[:-1], per[1:]):
                m.cuad([g.p([-r0, r0, r1, -r1], [z0, z0, z1, z1], [r0, r0, r1, r1])], S, PIEDRA)

    with m.en(0, 1):
        fuste(perfil)
    with m.en(2):
        fuste([(.32, -.2), (.32, 1.55), (.45, 1.65), (.33, 2.0), (0, 2.0)])
    with m.en(0):
        for g in (f, Marco((0, 0, 0), (0, 1, 0)), Marco((0, 0, 0), (-1, 0, 0)), Marco((0, 0, 0), (0, -1, 0))):
            h = .31
            m.cajas(g, [(-.2, .2, .47, .515, h - .005, h + .022), (-.2, .2, 1.17, 1.215, h - .005, h + .022), (-.2, -.155, .515, 1.17, h - .005, h + .022), (.155, .2, .515, 1.17, h - .005, h + .022)], S, "#8c6152", bisel=.008)


PERFIL_MURO = [(.215, -.4), (.215, .29), (.195, .31), (.18, .32), (.18, .645), (.215, .665), (.245, .70), (.25, .735), (.245, .77), (.215, .805), (.17, .835), (.16, ALTO_MURO), (-.17, ALTO_MURO), (-.18, -.4)]


def murete(m, p, q):
    """Zócalo, sillar y albardilla con bocel entre dos puntos (s, t), siguiendo la pendiente, en piezas con su junta."""
    L = math.dist(p, q)
    n = max(1, round(L / 1.55))
    for i in range(n):
        pts = []
        for k in (i / n + .003 / L, (i + 1) / n - .003 / L):
            s, t = p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k
            pts.append(pt(s, t, acera(s, t)))
        col = varia(PIEDRA, .08, m.azar)
        with m.en(0):
            m.barrido(np.array(pts), (0, 0, 1), PERFIL_MURO, S, col, tapas=False)
        with m.en(1, 2):
            m.barrido(np.array(pts), (0, 0, 1), [(.2, -.4), (.2, ALTO_MURO), (-.18, ALTO_MURO), (-.18, -.4)], S, col, tapas=False)


def verja(pz):
    muro = pz.malla("verja_muro")
    pilares, panos, norte = [], [], []

    def pon_pilar(s, t, giro=0.0, escala_=1.0):
        x, y = xy(s, t)
        pilares.append([x, y, acera(s, t), GIRO + giro, escala_])

    def vano(p, q, hp=.31, hq=.31):
        """p y q: (s, t) de dos pilares, de izquierda a derecha visto desde fuera. hp, hq: medio ancho de cada pilar."""
        L = math.dist(p, q)
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        a, b = (p[0] + u[0] * hp, p[1] + u[1] * hp), (q[0] - u[0] * hq, q[1] - u[1] * hq)
        murete(muro, a, b)
        libre = math.dist(a, b)
        n = max(1, round(libre / MOD))
        e = libre / (n * MOD)
        giro = GIRO + math.degrees(math.atan2(u[1], u[0]))
        for i in range(n):
            k = i / n
            s, t = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
            sm, tm = a[0] + (b[0] - a[0]) * (i + .5) / n, a[1] + (b[1] - a[1]) * (i + .5) / n
            (norte if tm > 95.5 else panos).append([*xy(s, t), acera(sm, tm) + ALTO_MURO + .035, giro, e])

    grande = 1.42
    for s in CAL[:-1]:
        pon_pilar(s, 13.3, 0, 1.28 if s in (96.6, 105.4) else 1.0)
    pon_pilar(135.6, 13.35, 0, grande)
    for t in MASON[1:]:
        pon_pilar(135.6, t)
    for s in SAC[:-1]:
        pon_pilar(s, 96.3)
    for a, b in zip(CAL[:-1], CAL[1:]):
        if a == 96.6:                                                # aquí arranca la escalinata
            continue
        vano((a, 13.3), (b, 13.3), .31, .31 * (grande if b == 135.5 else 1))
    for i, (a, b) in enumerate(zip(MASON[:-1], MASON[1:])):
        vano((135.6, a), (135.6, b), .31 * (grande if i == 0 else 1))
    for a, b in zip(SAC[::-1][:-1], SAC[::-1][1:]):
        vano((a, 96.3), (b, 96.3))
    # arranque de la escalinata: el vano queda libre, con un pilar interior y una portezuela a cada lado
    pon_pilar(96.95, 14.75, 0, 1.28)
    pon_pilar(104.45, 14.75, 0, 1.28)
    vano((96.6, 13.3), (96.95, 14.75), .3, .3)
    vano((104.45, 14.75), (105.4, 13.3), .3, .3)

    pilar_verja(pz, pilares)
    modulo_bronce(pz, "verja_bronce", panos)
    modulo_bronce(pz, "verja_bronce_norte", norte, ((0, False), (1, False)))       # Sacramento: no se anda por ahí


def muro_cushman(pz):
    """Muro de piedra pintado del lado de Cushman Street (sin verja)."""
    m = pz.malla("muro_cushman")
    ts = np.linspace(13.55, 96.3, 33)
    for i, (a, b) in enumerate(zip(ts[:-1], ts[1:])):
        pts = []
        for t in (a + .004, b - .004):
            pts.append(pt(71.25, t, float(cota.cota(*geo.de_calle(70.6, t)))))
        col = varia("#8d6a5c", .05, m.azar)
        # el muro se recorre de norte a sur para que su cara buena mire a Cushman
        with m.en(0, 1):
            m.barrido(np.array(pts[::-1]), (0, 0, 1), [(.2, -1.2), (.2, .25), (.17, .3), (.17, 1.55), (.25, 1.6), (.25, 1.74), (.14, 1.82), (-.14, 1.82), (-.17, 1.55), (-.17, -1.2)], "c_pintura_vieja", col, tapas=False)
        with m.en(2):
            m.barrido(np.array(pts[::-1]), (0, 0, 1), [(.2, -1.2), (.2, 1.8), (-.17, 1.8), (-.17, -1.2)], "c_pintura_vieja", col, tapas=False)


# ============================================================ jardín

def dentro_casa(s, t):
    if 83.6 < s < 117.8 and 31.5 < t < 72.2:
        return True
    if 73.7 < s < 127.7 and 41.0 < t < 55.4:
        return True
    if 92.6 < s < 109.0 and 25.3 < t < 31.6:
        return True
    if 96.6 < s < 113.4 and 72.0 < t < 82.0:
        return True
    return 96.9 < s < 104.5 and t < 25.4


def suelo_jardin(s, t):
    z = float(cota.cota(*geo.de_calle(s, t)))
    borde = min(t - 13.3, 135.6 - s, 96.3 - t)
    s_ = s
    if t < 16:
        a = acera(s_, 13.0)
        z = min(max(z, a + .72), a + .8 + max(0, t - 13.45) * .5)
    elif borde < 2.5:
        a = acera(s, t if t > 90 else 50) if s > 130 or t > 90 else z
        z = min(z, a + .75 + max(0, borde) * .4)
    return z


def jardin(pz):
    m = pz.malla("jardin", sombra=False)
    # de lejos: siete paños, con el hormigón del patio y del aparcamiento (antes salían verdes o faltaban)
    with m.en(1, 2):
        for s0, s1, t0, t1, col in ((71.4, 83.5, 13.5, 41, 0), (71.4, 83.5, 41, 84, 0), (117.9, 135.4, 13.5, 58, 0), (83.5, 96.9, 13.5, 31.4, 0),
                                    (104.5, 117.9, 13.5, 31.4, 0), (117.9, 135.4, 58, 84, 1), (71.4, 135.4, 84, 96.2, 1)):
            m.cuad([[pt(s, t, suelo_jardin(s, t)) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]], *(("c_hormigon", "#aca59a") if col else ("mansion_cesped", "#58722f")))
    ss = np.unique(np.concatenate([np.arange(71.45, 135.45, 1.35), [135.45, 96.9, 104.5, 83.6, 117.8]]))
    ts = np.unique(np.concatenate([[13.45, 13.9, 14.5], np.arange(15.2, 96.1, 1.35), [96.15, 25.4, 31.5, 72.2, 84.0]]))
    Z = {(i, j): suelo_jardin(s, t) for i, s in enumerate(ss) for j, t in enumerate(ts)}
    V = {k: pt(ss[k[0]], ts[k[1]], z) for k, z in Z.items()}
    for i in range(len(ss) - 1):
        for j in range(len(ts) - 1):
            s, t = (ss[i] + ss[i + 1]) / 2, (ts[j] + ts[j + 1]) / 2
            if dentro_casa(s, t):
                continue
            m.niveles = 1
            q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            if t > 84 or (s > 119 and t > 58):                       # patio y aparcamiento del club
                m.cuad([q], "c_hormigon", varia("#b0aa9e", .02, m.azar))
            elif t < 14.2 or (s > 130.5 and t > 30):                  # tierra junto a la verja
                m.cuad([q], "mansion_cesped", "#77664c")
            else:
                m.cuad([q], "mansion_cesped", varia("#58722f", .05, m.azar))
    m.niveles = 3
    # bordillo de piedra entre césped y patio
    m.niveles = 1
    for p, q in (((71.5, 84.0), (135.4, 84.0)), ((119.0, 58.0), (119.0, 84.0))):
        n = int(math.dist(p, q) / 1.5)
        for i in range(n):
            a = [p[k] + (q[k] - p[k]) * i / n for k in (0, 1)]
            b = [p[k] + (q[k] - p[k]) * (i + .98) / n for k in (0, 1)]
            f, L = entre(tuple(a), tuple(b))
            z = suelo_jardin((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            m.caja(f, 0, L, z - .2, z + .14, -.08, .08, "c_granito", "#a7a196", sin=("abajo",))


# ============================================================ setos

def seto_modulo(pz, inst):
    """Tramo de seto recortado de 1,2 m: volumen irregular cubierto de hojas."""
    m = pz.malla("seto_casa", instancias=inst, colision="caja", pantallas=(1.0, .04, .01))
    f = Marco((0, 0, 0), (1, 0, 0))
    az = np.random.default_rng(7)
    a0, a1, H, F = -.62, .62, .92, .55
    with m.en(0, 1):
        m.caja(f, a0 + .08, a1 - .08, -.25, H - .1, -F + .1, F - .1, "mansion_cesped", "#263a1a", sin=("abajo",))
    with m.en(2):
        m.caja(f, a0, a1, -.25, H, -F, F, "mansion_cesped", "#35501f", sin=("abajo",))
    nor = {0: f.n, 1: -f.n, 2: f.k, 3: -f.u, 4: f.u}
    for niv, n, tam in ((0, 100, .14), (1, 30, .24)):
        with m.en(niv):
            for k in range(n):
                cara = int(az.choice(5, p=[.3, .3, .3, .05, .05]))
                a, b, c = az.uniform(a0, a1), az.uniform(.02, H), az.uniform(-F, F)
                if cara == 0:
                    c = F - az.uniform(.02, .1)
                elif cara == 1:
                    c = -F + az.uniform(.02, .1)
                elif cara == 2:
                    b = H - az.uniform(.02, .1)
                else:
                    a = a0 + .06 if cara == 3 else a1 - .06
                p = f.p(a, b, c)
                fuera = nor[cara] + az.normal(size=3) * .45
                u = np.cross(fuera, az.normal(size=3))
                u /= np.linalg.norm(u)
                v = np.cross(fuera, u)
                v /= np.linalg.norm(v)
                q = [p - u * tam, p - v * tam * .65, p + u * tam, p + v * tam * .65]
                if np.cross(q[1] - q[0], q[2] - q[0]) @ nor[cara] < 0:
                    q = q[::-1]
                m.cuad([q], "mansion_hoja", ["#2f4a22", "#3c5a27", "#48682c", "#27401d"][k % 4])


def mata_flor(pz, inst):
    """z1-007: arriate de 0,4 m con flor roja rosada sobre verde."""
    m = pz.malla("flores_casa", instancias=inst, colision="ninguna", sombra=False, distancia_max=90, pantallas=(1.0, .03, .008))
    az = np.random.default_rng(11)
    for niv, n, tam in ((0, 34, .075), (1, 10, .13)):
        with m.en(niv):
            for k in range(n):
                p = np.array([az.uniform(-.55, .55), az.uniform(-.18, .18), az.uniform(.05, .36)])
                if k % 3 == 0:
                    p[2] += .12
                u = np.array([math.cos(g := az.uniform(0, 6.28)), math.sin(g), az.uniform(-.3, .3)])
                v = np.cross([0, 0, 1], u)
                r = tam * (.6 if k % 3 == 0 else 1)
                col = ["#c0424a", "#b23340", "#d05a68"][k % 9 // 3] if k % 3 == 0 else ["#3c5a27", "#2f4a22"][k % 2]
                m.cuad([[p - u * r, p - v * r, p + u * r, p + v * r]], "mansion_hoja", col)


def setos(pz):
    inst = []

    def fila(p, q, alto=1.0):
        L = math.dist(p, q)
        n = max(1, round(L / 1.15))
        giro = GIRO + math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        for i in range(n):
            s, t = [p[k] + (q[k] - p[k]) * (i + .5) / n for k in (0, 1)]
            inst.append([*xy(s, t), suelo_jardin(s, t), giro + (i % 2) * 180, alto * (.94 + .12 * ((i * 37) % 10) / 10)])

    fila((83.8, 30.3), (91.9, 30.3))                                  # MF-058
    fila((109.6, 30.3), (117.7, 30.3))                                # MF-059
    ang = np.radians(np.linspace(-62, 62, 7))                         # MF-060: rodea el ábside este
    arco = [(123.0 + 9.3 * math.cos(a), 48.15 + 9.3 * math.sin(a)) for a in ang]
    fila((118.8, 39.4), (127.8, 39.4))
    for p, q in zip(arco[:-1], arco[1:]):
        fila(p, q)
    fila((95.9, 14.8), (95.9, 24.5), .8)                              # a los lados de la escalinata
    fila((105.5, 24.5), (105.5, 14.8), .8)
    fila((72.0, 14.75), (95.4, 14.75), .68)                          # z1-002: tras la verja de California (1974)
    fila((106.6, 14.75), (134.6, 14.75), .68)
    seto_modulo(pz, inst)
    flores = []
    for (s0, t0), (s1, t1) in (((72.0, 13.95), (95.6, 13.95)), ((106.4, 13.95), (134.8, 13.95))):   # sin arriate al borde oeste: en las aéreas de 1981-1982 el césped está limpio
        L = math.dist((s0, t0), (s1, t1))
        n = max(1, round(L / 1.1))
        giro = GIRO + math.degrees(math.atan2(t1 - t0, s1 - s0))
        for i in range(n):
            s, tt = s0 + (s1 - s0) * (i + .5) / n, t0 + (t1 - t0) * (i + .5) / n
            flores.append([*xy(s, tt), suelo_jardin(s, tt), giro + (i % 2) * 180, .92 + .16 * ((i * 53) % 10) / 10])
    mata_flor(pz, flores)


def construye(pz):
    verja(pz)
    muro_cushman(pz)
    jardin(pz)
    setos(pz)
