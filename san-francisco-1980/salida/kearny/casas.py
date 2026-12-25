"""Las esquinas bajas de Kearny: Pacific Mutual (600 California), Fireman's Fund (KE-1) y sus vecinos KE-2 a KE-5."""
from comunk import *  # noqa: F403

def lejos(m, f, a0, a1, z0, z1, slot, color, huecos=(), pilas=None):
    """Niveles 1 y 2: paño liso y las ventanas como lunas a ras."""
    with m.en(1, 2):
        m.plano(f, a0, a1, z0, z1, 0, slot, color)
    with m.en(1):
        for h in huecos:
            vidrio(m, f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, .04, cortina=("nada", 0))
    with m.en(2):
        for h in huecos[::2]:
            vidrio(m, f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, .06, cortina=("nada", 0))


# ================================================================ Pacific Mutual Life, 600 California (1954; derribado en 1991)
PS0, PS1, PT0, PT1 = 672.2, 705.5, 14.0, 60.0
P_PISO = 3.6
P_PRIMERA = 25.2
P_ALTO = P_PRIMERA + 6 * P_PISO          # 46,8
BEIS, GRIS = "#c4b49a", "#5d5e63"


def pacific(pz):
    m = pz.malla("pacific_mutual")
    for nombre, (f, L) in caras(PS0, PS1, PT0, PT1).items():
        zmin, zmax = pie(f, 0, L)
        oeste = nombre == "O"
        piel, tono = ("c_hormigon", GRIS) if oeste else ("c_prefabricado", BEIS)
        a0, a1 = (2.0, L - 2.0) if oeste else (.7, L - .7)
        m.caja(f, -.02, a0, zmin - 1.5, P_ALTO + 1.2, -.4, .06, piel, tono, sin=("atras", "abajo"))
        m.caja(f, a1, L + .02, zmin - 1.5, P_ALTO + 1.2, -.4, .06, piel, tono, sin=("atras", "abajo"))
        for k in range(6):
            y = P_PRIMERA + P_PISO * k
            # antepecho de plaqueta y tira corrida de ventanas
            m.plano(f, a0, a1, y, y + 1.6, 0, piel, tono)
            with m.en(0):
                m.caja(f, a0, a1, y + 1.55, y + 1.68, -.22, .09, "c_acero", "#a9acad", sin=("atras",))
                m.caja(f, a0, a1, y + P_PISO - .08, y + P_PISO + .02, -.22, .05, "c_acero", "#a9acad", sin=("atras",))
                for a in np.arange(a0 + 3.6, a1 - 1, 3.6):          # juntas de la plaqueta
                    m.plano(f, a - .012, a + .012, y + .02, y + 1.55, .006, "c_pintura", "#8f8470")
            marco_vidrio(m, f, a0, a1, y + 1.68, y + P_PISO - .08, -.2, montantes=max(1, int((a1 - a0) / 1.15)), g=.045, color="#b3b7b8")
        m.caja(f, -.06, L + .06, P_ALTO, P_ALTO + 1.2, -.35, .12, piel, tono, bisel=.04, sin=("atras",))
        # planta baja: zócalo de granito oscuro, lunas y marquesina corrida (las letras son de «carteles»)
        base = min(zmax, zmin + 4)
        m.plano(f, a0, a1, P_PRIMERA - 1.0, P_PRIMERA, 0, piel, tono)
        m.caja(f, a0, a1, P_PRIMERA - 1.25, P_PRIMERA - 1.0, -.6, .7 if nombre in "SE" else .1, "c_pintura", "#d6d2c6", bisel=.03, sin=("atras",))
        n = max(1, int(L / 4.6))
        w = (a1 - a0) / n
        for i in range(n):
            x0, x1 = a0 + w * i + .28, a0 + w * (i + 1) - .28
            zl, zh = pie(f, x0, x1)
            piso = zh + .12
            m.caja(f, x0, x1, zl - 1.5, piso + .35, -.75, -.35, "c_granito", "#3f3c3b", sin=("atras", "abajo"))
            if P_PRIMERA - 1.25 - piso > 2.2:
                marco_vidrio(m, f, x0, x1, piso + .35, P_PRIMERA - 1.25, -.55, montantes=2, travesanos=(piso + 3.0,) if piso + 3.6 < P_PRIMERA - 1.25 else (), g=.07,
                             color="#8c8f90", vslot="c_escaparate", cortina=("nada", 0))
        for i in range(n + 1):
            x = a0 + w * i
            m.caja(f, max(a0, x - .3), min(a1, x + .3), zmin - 1.5, P_PRIMERA - 1.25, -.8, 0, "c_granito", "#4a4644", bisel=.03, sin=("atras", "abajo"))
        m.manchas(((min(f.p(0, 0, 1)[0], f.p(L, 0, -1)[0]) - 1, min(f.p(0, 0, 1)[1], f.p(L, 0, -1)[1]) - 1, zmin - 1), (max(f.p(0, 0, 1)[0], f.p(L, 0, -1)[0]) + 1, max(f.p(0, 0, 1)[1], f.p(L, 0, -1)[1]) + 1, zmin + 2.0)), .18, hacia_abajo=False)
        del base
    m.prisma(rect(PS0 + .3, PS1 - .3, PT0 + .3, PT1 - .3), P_ALTO - .1, P_ALTO + .05, "c_cubierta")
    for s, t, ds, dt, h in ((682, 30, 7, 9, 3.4), (693, 44, 5, 6, 2.4)):
        m.prisma(rect(s, s + ds, t, t + dt), P_ALTO, P_ALTO + h, "c_estuco", "#a89d8a")
    with m.en(0, 1):
        for s, t in ((697, 25), (699, 30), (678, 50)):
            m.torno(W(s, t, P_ALTO), [(.35, 0), (.35, 1.1), (.5, 1.2), (0, 1.45)], "c_acero", "#8d9092", n=10)


# ================================================================ Fireman's Fund, esquina noreste (KE-1)
FS0, FS1, FT0, FT1 = 727.6, 744.0, 14.2, 45.0
LADRILLO, PIEDRA, CARP = "#8d4c3c", "#c9c0ae", "#e6e0d2"
F_ZOC, F_CORN = 19.6, 30.4


def _casa_esfera(m, f, a, y):
    """Esfera de reloj con su corona de laurel; marca las cuatro, la hora del juego."""
    cen = f.p(a, y, .06)
    t = np.linspace(0, 2 * np.pi, 25)

    def aro(r0, r1, c, slot, color):
        Q = [[f.p(a + r0 * np.sin(p), y + r0 * np.cos(p), c), f.p(a + r1 * np.sin(p), y + r1 * np.cos(p), c),
              f.p(a + r1 * np.sin(q), y + r1 * np.cos(q), c), f.p(a + r0 * np.sin(q), y + r0 * np.cos(q), c)][::-1] for p, q in zip(t[:-1], t[1:])]
        m.cuad(Q, slot, color, marco=f)
    aro(.0, 1.12, .05, "c_pintura", "#ece8da")
    aro(1.12, 1.28, .1, "c_hierro", "#2c2a28")
    with m.en(0, 1):
        for k in range(24):                                           # la corona labrada
            p = 2 * np.pi * k / 24
            m.torno(f.p(a + 1.55 * np.sin(p), y + 1.55 * np.cos(p) - .12, .08), [(0, 0), (.17, .1), (.12, .25), (0, .32)], "c_piedra", varia(PIEDRA, .08, m.azar), n=6, marco=f)
    with m.en(0):
        for k in range(12):
            p = 2 * np.pi * k / 12
            m.barras(f.p(a + .86 * np.sin(p), y + .86 * np.cos(p), .08), f.p(a + 1.04 * np.sin(p), y + 1.04 * np.cos(p), .08), .05, "c_hierro", "#141414")
        for p, r, g in ((np.radians(120), .62, .09), (0.0, .95, .055)):
            m.barras(cen, f.p(a + r * np.sin(p), y + r * np.cos(p), .11), g, "c_hierro", "#141414")


def _fachada_ff(m, f, L, huecos_baja, portal=None):
    zmin, zmax = pie(f, 0, L)
    n_ = max(3, round((L - 2.2) / 2.55))
    w_ = (L - 2.2) / n_
    lejos(m, f, 0, L, zmin - 1.5, F_ZOC, "c_sillar", PIEDRA)
    lejos(m, f, 0, L, F_ZOC, 32.5, "c_ladrillo_rojo", LADRILLO, [Hueco(1.1 + w_ * (i + .5), F_ZOC + .95 + 3.55 * k, 1.15, 2.0) for k in range(3) for i in range(n_)])
    with m.en(1, 2):
        m.caja(f, -.3, L + .3, F_CORN, F_CORN + .95, -.2, .6, "c_piedra", PIEDRA)
    with m.en(0):
        _cerca_ff(m, f, L, huecos_baja, portal)


def _cerca_ff(m, f, L, huecos_baja, portal):
    zmin, zmax = pie(f, 0, L)
    # basamento de piedra con arcos
    hb = [Hueco(a, pie(f, a - 1, a + 1)[1] + .9, 1.75, F_ZOC - 1.3 - pie(f, a - 1, a + 1)[1] - .9, flecha=.87, prof=.35) for a in huecos_baja]
    hp = []
    if portal:
        z = pie(f, portal - 1.2, portal + 1.2)[1]
        hp = [Hueco(portal, z + .15, 2.1, 3.5, prof=.55)]
    m.muro(f, 0, L, zmin - 1.5, F_ZOC, hb + hp, "c_sillar", PIEDRA)
    if not (portal is None and len(huecos_baja) == 4):
        m.sillares(f, 0, L, zmin, F_ZOC - .35, .62, 1.6, "c_piedra", PIEDRA, saliente=.035, huecos=hb + hp)
    for h in hb:
        m.ventana(f, h, "guillotina", "#4b4a46", paneles=(2, 1))
        m.alfeizar(f, h, "c_piedra", PIEDRA)
        with m.en(0, 1):
            m.recercado(f, h, .22, .08, slot="c_piedra", color=PIEDRA, c=.03, hasta_abajo=False)
    for h in hp:
        m.puerta(f, h, 2, "#3f2c1e", montante=.6, tirador="c_bronce")
        m.pilastra(f, h.a - 1.55, h.a - 1.1, h.b, h.b + h.h + .1, vuelo=.14, color=PIEDRA)
        m.pilastra(f, h.a + 1.1, h.a + 1.55, h.b, h.b + h.h + .1, vuelo=.14, color=PIEDRA)
        m.cornisa(f, h.a - 1.7, h.a + 1.7, h.b + h.h + .1, IMPOSTA, .35, .35, "c_piedra", PIEDRA)
        y = h.b + h.h + .45
        with m.en(0, 1):                                              # frontón partido con su remate
            for s in (-1, 1):
                m.cuad([f.p([h.a + s * 1.7, h.a + s * .35, h.a + s * .35, h.a + s * 1.7][::s], [y, y + .8, y + 1.05, y + .25][::s], .28)], "c_piedra", PIEDRA, marco=f)
                m.barras(f.p(h.a + s * 1.7, y + .15, .2), f.p(h.a + s * .35, y + .92, .2), .22, "c_piedra", PIEDRA)
            m.torno(f.p(h.a, y, .2), [(.3, 0), (.34, .3), (.12, .55), (.22, .85), (0, 1.15)], "c_piedra", PIEDRA, n=10, marco=f)
    m.cornisa(f, -.05, L + .05, F_ZOC - .1, IMPOSTA, .28, .45, "c_piedra", PIEDRA, vueltas=(.3, .3))
    # tres plantas de ladrillo con ventanas de guillotina y claves de piedra
    n = max(3, round((L - 2.2) / 2.55))
    w = (L - 2.2) / n
    hv = [Hueco(1.1 + w * (i + .5), F_ZOC + .95 + 3.55 * k, 1.15, 2.15 if k < 2 else 1.9, prof=.18) for k in range(3) for i in range(n)]
    m.muro(f, 0, L, F_ZOC, F_CORN, hv, "c_ladrillo_rojo", LADRILLO)
    for h in hv:
        if portal is None and len(huecos_baja) == 4:                  # norte y este: casi no se ven
            vidrio(m, f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -.16)
        else:
            m.ventana(f, h, "guillotina", CARP)
        m.alfeizar(f, h, "c_piedra", PIEDRA)
        m.dintel(f, h, .3, "c_piedra", PIEDRA, orejas=.08, clave=.24)
    m.esquinas(f, 0, F_ZOC + .35, F_CORN, alto=.45, largos=(.85, .55), color=PIEDRA)
    m.esquinas(f, L, F_ZOC + .35, F_CORN, alto=.45, largos=(.85, .55), color=PIEDRA, lado=-1)
    m.cornisa(f, -.05, L + .05, F_CORN, CORNISA, .75, .95, "c_piedra", PIEDRA, vueltas=(.6, .6), dentellon=.16)
    m.muro(f, 0, L, F_CORN + .95, 32.5, (), "c_ladrillo_rojo", LADRILLO)
    m.moldura(f, -.05, L + .05, 32.5, ALBARDILLA, .16, .22, "c_piedra", PIEDRA)
    x0, y0 = f.p(0, 0, .6)[:2]
    x1, y1 = f.p(L, 0, -.6)[:2]
    m.manchas(((min(x0, x1) - .5, min(y0, y1) - .5, zmin - 1), (max(x0, x1) + .5, max(y0, y1) + .5, zmin + 2.2)), .22, hacia_abajo=False)


def _torre_ff(m):
    """La torre del reloj sobre la esquina suroeste."""
    s0, s1, t0, t1 = FS0 + .2, FS0 + 7.0, FT0 + .2, FT0 + 7.0
    cs, ct = (s0 + s1) / 2, (t0 + t1) / 2
    for f, L in caras(s0, s1, t0, t1).values():
        hv = [Hueco(L * x, 33.2, .9, 1.6, prof=.15) for x in (.22, .5, .78)]
        m.muro(f, 0, L, 31.4, 35.4, hv, "c_ladrillo_rojo", LADRILLO)
        for h in hv:
            m.ventana(f, h, "guillotina", CARP, paneles=(2, 2))
            m.dintel(f, h, .22, "c_piedra", PIEDRA, orejas=.06)
        m.esquinas(f, 0, 32.5, 35.4, alto=.4, largos=(.6, .4), color=PIEDRA)
        m.esquinas(f, L, 32.5, 35.4, alto=.4, largos=(.6, .4), color=PIEDRA, lado=-1)
        m.cornisa(f, -.02, L + .02, 35.4, CORNISA, .4, .55, "c_piedra", PIEDRA, vueltas=(.35, .35))
    # cuerpo del reloj
    for f, L in caras(cs - 2.75, cs + 2.75, ct - 2.75, ct + 2.75).values():
        m.plano(f, 0, L, 35.9, 39.9, 0, "c_piedra", "#d6cfbe")
        for a in (.0, L - .5):
            m.pilastra(f, a, a + .5, 35.9, 39.6, vuelo=.1, color="#d6cfbe")
        _casa_esfera(m, f, L / 2, 37.8)
        m.cornisa(f, -.02, L + .02, 39.5, CORNISA, .45, .6, "c_piedra", PIEDRA, vueltas=(.4, .4))
        m.balaustrada(f, -.05, L + .05, 40.1, 1.05, paso=.8, color="#d6cfbe", c=.05, pedestales=2.7, grueso=.22)
    m.prisma(rect(cs - 3, cs + 3, ct - 3, ct + 3), 40.0, 40.1, "c_cubierta")
    # linterna ochavada con arcos de medio punto
    R = 2.05
    ang = np.radians(np.arange(8) * 45 - 22.5) + np.arctan2(geo.eje_california()[1][1], geo.eje_california()[1][0])
    c = W(cs, ct)
    pts = [(c[0] + R * np.cos(a), c[1] + R * np.sin(a)) for a in ang]
    for i in range(8):
        f = Marco.entre(pts[i], pts[(i + 1) % 8], 0)
        L = float(np.hypot(*np.subtract(pts[(i + 1) % 8], pts[i])))
        h = [Hueco(L / 2, 41.3, L - .65, 3.2, flecha=(L - .65) / 2, prof=.35)]
        m.muro(f, 0, L, 40.1, 45.1, h, "c_pintura", "#ddd8ca")
        with m.en(0, 1):
            m.recercado(f, h[0], .14, .06, slot="c_pintura", color="#e8e4d8", hasta_abajo=False)
        m.pilastra(f, 0, .22, 40.1, 44.8, vuelo=.09, slot="c_pintura", color="#e8e4d8")
        m.pilastra(f, L - .22, L, 40.1, 44.8, vuelo=.09, slot="c_pintura", color="#e8e4d8")
        m.cornisa(f, -.02, L + .02, 44.9, CORNISA, .3, .45, "c_pintura", "#e8e4d8")
    m.torno(c, [(0, 41.0), (1.55, 41.0), (1.55, 45.2), (0, 45.2)], "c_negro", None, n=8)
    base = 45.35
    m.torno(c, [(2.3, base), (2.25, base + .3), (2.05, base + 1.0), (1.6, base + 1.8), (1.0, base + 2.4), (.55, base + 2.65), (.55, base + 2.9)], "c_pintura", "#6b302c", n=24)
    for i in range(8):                                                # linternilla
        a = np.radians(i * 45)
        m.barras(c + [.5 * np.cos(a), .5 * np.sin(a), base + 2.9], c + [.5 * np.cos(a), .5 * np.sin(a), base + 4.2], .12, "c_pintura", "#e8e4d8")
    m.torno(c, [(0, base + 2.9), (.34, base + 2.9), (.34, base + 4.2), (0, base + 4.2)], "c_negro", None, n=8)
    m.torno(c, [(.75, base + 4.2), (.7, base + 4.45), (.48, base + 5.0), (.2, base + 5.4), (.16, base + 6.0), (.04, base + 9.2), (0, base + 9.25)], "c_pintura", "#5c2a27", n=14)
    m.torno(c, [(0, base + 9.2), (.2, base + 9.32), (.26, base + 9.5), (.2, base + 9.68), (0, base + 9.8)], "c_dorado", None, n=10)
    m.barras(c + [0, 0, base + 9.7], c + [0, 0, base + 11.2], .07, "c_hierro", "#222222")
    with m.en(0, 1):
        u = np.r_[geo.eje_california()[1], 0]
        for dz, r in ((10.3, .55), (10.8, .4)):
            m.barras(c + u * -r + [0, 0, base + dz], c + u * r + [0, 0, base + dz], .06, "c_hierro", "#222222")


def fireman(pz):
    m = pz.malla("fireman_fund_ke1")
    F = caras(FS0, FS1, FT0, FT1)
    f, L = F["O"]                                                     # Kearny; a = 0 al norte
    _fachada_ff(m, f, L, [3.2 + 3.45 * i for i in range(8)])
    f, L = F["S"]                                                     # California, con la portada al este
    _fachada_ff(m, f, L, [2.6, 6.0, 9.4], portal=13.3)
    for n in ("N", "E"):
        f, L = F[n]
        _fachada_ff(m, f, L, [L * (i + .5) / 4 for i in range(4)])
    m.prisma(rect(FS0 + .25, FS1 - .25, FT0 + .25, FT1 - .25), 31.3, 31.45, "c_cubierta")
    m.peto(rect(FS0, FS1, FT0, FT1), 31.45, 1.05, "c_ladrillo_rojo", LADRILLO)
    # el ala del fondo (norte), detrás de la terraza
    with m.en(1, 2):
        m.prisma(rect(FS1, 750.8, 35.7, 45.0), 9.5, 31.0, "c_ladrillo_rojo", "#7e4a3c")
    for g, l in marcos_de(rect(FS1, 750.8, 35.7, 45.0), 0):
        hv = [Hueco(l / 2, 15.8 + 3.55 * k, min(1.2, l - 1), 2.0) for k in range(4)] if l > 2.5 else []
        with m.en(0):
            m.muro(g, 0, l, 9.5, 31.0, hv, "c_ladrillo_rojo", "#7e4a3c")
            for h in hv:
                m.ventana(g, h, "guillotina", CARP)
    m.prisma(rect(FS1, 750.8, 35.7, 45.0), 30.6, 30.9, "c_cubierta")
    m.prisma(rect(735.5, 742.5, 33.0, 41.0), 31.4, 34.2, "c_estuco", "#aaa294")
    with m.en(0):
        _torre_ff(m)
    c = W(FS0 + 3.6, FT0 + 3.6)
    with m.en(1, 2):
        m.prisma(rect(FS0 + .2, FS0 + 7, FT0 + .2, FT0 + 7), 31.4, 35.9, "c_ladrillo_rojo", LADRILLO)
        m.prisma(rect(FS0 + .85, FS0 + 6.35, FT0 + .85, FT0 + 6.35), 35.9, 40.4, "c_piedra", "#d6cfbe")
        m.torno(c, [(2.05, 40.4), (2.05, 45.3), (2.3, 45.4), (1.6, 47.2), (.55, 48.0), (.55, 49.6), (.7, 49.6), (.1, 51.5), (.04, 55)], "c_pintura", "#8a6a62", n=8)


# ================================================================ KE-2 a KE-5: vecinos bajos, de la foto aérea
def casa(pz, nombre, s0, s1, t0, t1, alto, plantas, slot, color, cubierta, tiendas=("S",), baja_color="#4a5048"):
    m = pz.malla(nombre)
    for k, (f, L) in caras(s0, s1, t0, t1).items():
        zmin, zmax = pie(f, 0, L)
        tope = pie(caras(s0, s1, t0, t1)["S"][0], 0, s1 - s0)[0] + alto
        y1 = zmax + 4.2
        ph = (tope - .9 - y1) / (plantas - 1)
        n = max(2, int((L - .8) / 2.6))
        w = L / n
        hv = [Hueco(w * (i + .5), y1 + ph * j + .7, 1.2, min(2.0, ph - 1.1), prof=.17) for j in range(plantas - 1) for i in range(n)]
        hb = []
        if k in tiendas:
            nb = max(2, int(L / 4.2))
            for i in range(nb):
                a = L / nb * (i + .5)
                z = pie(f, a - 1.5, a + 1.5)[1]
                hb.append(Hueco(a, z + .1, L / nb - .9, y1 - z - .7, prof=.35))
        lejos(m, f, 0, L, zmin - 1.5, tope, slot, color, hv + hb)
        with m.en(0):
            _cerca_casa(m, f, L, k, nombre, hv, hb, zmin, zmax, y1, ph, tope, plantas, slot, color, tiendas, baja_color)
        with m.en(1, 2):
            m.caja(f, -.2, L + .2, tope - .8, tope, -.2, .4, "c_pintura", "#c9c1ae")
    tope = pie(caras(s0, s1, t0, t1)["S"][0], 0, s1 - s0)[0] + alto
    m.prisma(rect(s0 + .25, s1 - .25, t0 + .25, t1 - .25), tope - .55, tope - .45, cubierta[0], cubierta[1])
    _azotea_casa(m, s0, s1, t0, t1, tope, slot, color)


def _cerca_casa(m, f, L, k, nombre, hv, hb, zmin, zmax, y1, ph, tope, plantas, slot, color, tiendas, baja_color):
        m.muro(f, 0, L, zmin - 1.5, tope, hv + hb, slot, color)
        for h in hv:
            if k != "S" and k not in tiendas:
                vidrio(m, f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -.15)
                m.alfeizar(f, h, "c_piedra", "#bfb6a4")
                continue
            m.ventana(f, h, "guillotina", "#ddd6c6")
            m.alfeizar(f, h, "c_piedra", "#bfb6a4")
            m.dintel(f, h, .2, "c_piedra", "#bfb6a4")
        for i, h in enumerate(hb):
            if i == len(hb) // 2:
                m.puerta(f, h, 2, "#4a3626", montante=max(0, h.h - 2.7), tirador="c_bronce")
            else:
                m.escaparate(f, h, color=baja_color, lunas=2, slot_zocalo="c_granito", color_zocalo="#4b4745")
        if k in tiendas:
            m.cornisa(f, -.05, L + .05, y1 - .3, IMPOSTA, .25, .4, "c_piedra", "#c2b9a6")
            m.bajante(f, L - .25, zmin, tope - .8)
            if plantas >= 4 and nombre.endswith("ke3"):
                m.escalera_incendios(f, L / 2 - 2.0, L / 2 + 2.0, [y1 + ph * j + .45 for j in range(plantas - 1)])
        m.cornisa(f, -.05, L + .05, tope - .8, CORNISA, .5, .8, "c_pintura", "#c9c1ae")
        x0, ya = f.p(0, 0, .5)[:2]
        x1, yb = f.p(L, 0, -.5)[:2]
        m.manchas(((min(x0, x1) - .4, min(ya, yb) - .4, zmin - 1), (max(x0, x1) + .4, max(ya, yb) + .4, zmin + 1.8)), .25, hacia_abajo=False)


def _azotea_casa(m, s0, s1, t0, t1, tope, slot, color):
    m.peto(rect(s0, s1, t0, t1), tope - .45, .45, slot, color)
    with m.en(0, 1):
        m.prisma(rect(s0 + 2, s0 + 5, t1 - 4, t1 - 1.5), tope - .5, tope + 1.7, "c_estuco", "#9d9789")
        for d in (7.0, 9.5):
            if s0 + d < s1 - 1:
                m.torno(W(s0 + d, t0 + 3, tope - .5), [(.2, 0), (.2, .8), (.34, .9), (0, 1.15)], "c_acero", "#8d9092", n=8)


def vecinos(pz):
    casa(pz, "casa_ke3", 744.0, 761.0, 14.2, 34.6, 13.0, 4, "c_ladrillo_pardo", None, ("c_teja", "#a4573c"))
    casa(pz, "casa_ke4", 761.0, 773.4, 14.2, 34.6, 14.0, 4, "c_estuco", "#b7ab93", ("c_cubierta", None), baja_color="#3d3a36")
    casa(pz, "casa_ke2", 750.8, 771.5, 35.6, 46.6, 15.0, 4, "c_ladrillo_crema", None, ("c_cubierta", None), tiendas=("E",))
    casa(pz, "casa_ke5", 751.6, 772.0, 51.0, 53.2, 12.0, 3, "c_estuco", "#d8d3c4", ("c_cubierta_clara", None), tiendas=())
