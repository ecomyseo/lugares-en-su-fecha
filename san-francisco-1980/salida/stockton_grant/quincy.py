"""Traseras de Grant a Quincy, detrás de Sun Yat-sen: fachada este (s 603,6) de cuatro casas; el resto de cada edificio es de «fondo».

Crema (t -65 a -54): sfmemory sfm005-01302 (octubre de 1974) y foto de Fred W. Clayton de 1959. Oscura (t -54 a -47): las mismas y sfm012-00501 (h. 1956).
Las dos casas de t -47 a -34 no salen en ninguna foto de cerca: se les pone el mismo orden que a la oscura (supuesto).
Medidas sacadas de las fotos con la estatua (6,71 m, base a 30,0) como escala; precisión de medio metro."""
from base import *  # noqa: F403

S = 603.65
LAD, PIEDRA = "#dfcd98", "#cdbd92"
METAL = "#a9adaa"
HIERRO = "#1e201f"


def cara(t0, t1):
    """Marco de la fachada que mira al este: a = metros desde t0 hacia el norte, b = altitud."""
    return Marco.calle(S, t0, 0.0, "este"), t1 - t0


def suelo_q(t):
    return float(cota.cota(*geo.de_calle(S + .9, t)))


def paño(m, f, t0, ancho, z1, huecos_, color):
    base = min(suelo_q(t0), suelo_q(t0 + ancho)) - 1.5
    m.muro(f, 0, ancho, base, z1, huecos_, "c_ladrillo_pintado", color, orla=0)
    m.caja(f, -.02, ancho + .02, z1, z1 + .1, -.25, .06, "c_estuco", "#9a958a", sin=())


def ventana_(m, f, h, carp, reja=False, cor=PIEDRA):
    m.ventana(f, h, "guillotina", carp, marco=.065)
    m.alfeizar(f, h, "c_piedra", cor)
    if h.flecha:
        m.recercado(f, h, .13, .04, ARQUITRABE, "c_ladrillo_pintado", cor, hasta_abajo=False)
    if reja:
        with m.en(0, 1):
            m.verja(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.h - h.flecha, .13, .018, color=HIERRO, c=.03, puntas=False)


def crema(pz):
    t0, t1 = -65.0, -54.3
    m = ligera(pz, "sg_quincy_crema")
    f, W = cara(t0, t1)
    z1 = 44.1
    a = lambda t: t - t0
    bajas = [Hueco(a(t), 33.1, 1.15, 2.0, flecha=.3, prof=.25) for t in (-55.7, -58.6, -61.2, -63.7)]
    medias = [Hueco(a(t), 37.9, w, 1.45, prof=.22) for t, w in ((-56.9, 1.2), (-59.6, .95), (-61.9, .95), (-63.9, .95))]
    altas = [Hueco(a(t), 40.1, .9, 1.65, flecha=.18, prof=.25) for t in (-55.0, -56.95, -59.1, -61.3, -63.6)]
    paño(m, f, t0, W, z1, bajas + medias + altas, LAD)
    for h in bajas:
        ventana_(m, f, h, "#3a332c", reja=True)
    for h in medias:
        ventana_(m, f, h, "#2e2a27")
    for h in altas:
        ventana_(m, f, h, "#7a3a2e", reja=abs(h.a - a(-55.0)) > .1)
    # alero metálico a media altura
    m.caja(f, a(-58.2), a(-55.0), 36.55, 36.72, 0, .85, "c_pintura_vieja", METAL, sin=(), bisel=.01)
    with m.en(0, 1):
        for x in (a(-58.1), a(-56.6), a(-55.1)):
            m.barras(f.p(x, 36.0, .02), f.p(x, 36.56, .7), .035, "c_hierro", HIERRO)
    # conducto de chapa que sube y sobresale de la cornisa
    m.caja(f, a(-58.7), a(-57.65), 37.0, 45.4, 0, .55, "c_pintura_vieja", METAL, sin=(), bisel=.03)
    m.caja(f, a(-58.8), a(-57.55), 45.4, 45.55, -.05, .65, "c_pintura_vieja", "#8d918e", sin=())
    with m.en(0, 1):
        for z in (38.6, 40.4, 42.2, 43.9):
            m.caja(f, a(-58.73), a(-57.62), z, z + .06, 0, .58, "c_pintura_vieja", "#80847f", sin=())
    # rótulo «PRIV…» (lo demás lo tapa el árbol)
    m.caja(f, a(-57.55), a(-56.55), 42.05, 42.55, 0, .05, "c_pintura_vieja", "#4a2e26", sin=())
    with m.en(0):
        x, z, al, an, c = a(-57.48), 42.15, .3, .13, .065
        for letra in ([[(0, 0), (0, 1), (1, 1), (1, .5), (0, .5)]], [[(0, 0), (0, 1), (1, 1), (1, .5), (0, .5), (1, 0)]],
                      [[(.5, 0), (.5, 1)]], [[(0, 1), (.5, 0), (1, 1)]]):
            for trazo in letra:
                for (u0, v0), (u1, v1) in zip(trazo[:-1], trazo[1:]):
                    m.barras(f.p(x + u0 * an, z + v0 * al, c), f.p(x + u1 * an, z + v1 * al, c), .03, "c_pintura", "#e8e0c8")
            x += .22
    m.cornisa(f, 0, W, z1 - .55, CORNISA, .32, .45, "c_ladrillo_pintado", PIEDRA)
    m.bajante(f, W - .12, suelo_q(t1) + .1, z1 - .6, color="#8a8268")


def oscura(pz, nombre, t0, t1, z1, color, puerta_t=None, conducto=False):
    m = ligera(pz, nombre)
    f, W = cara(t0, t1)
    n = max(2, round(W / 2.3))
    ejes = [W * (i + .5) / n for i in range(n)]
    H = [Hueco(x, z, 1.0, 1.55, prof=.2) for z in (35.0, 38.3, 40.9) for x in ejes if z + 2.0 < z1]
    bajos = []
    for x in ejes:
        g = suelo_q(t0 + x)
        if puerta_t is not None and abs(t0 + x - puerta_t) < W / n / 2:
            bajos.append(Hueco(x, g + .02, 1.05, 2.9, flecha=.25, prof=.35))
        else:
            bajos.append(Hueco(x, g + 1.0, .95, 1.5, prof=.25))
    paño(m, f, t0, W, z1, H + bajos, color)
    for h in H:
        ventana_(m, f, h, "#c8c2b2", cor="#8a8070")
    for h in bajos:
        if h.flecha:
            m.puerta(f, h, 1, "#2a211c", "c_madera", montante=.35)
        else:
            ventana_(m, f, h, "#4a423a", reja=True, cor="#8a8070")
    m.escalera_incendios(f, .45, W - .45, [37.6, 40.3], vuelo=.85, color=HIERRO)
    m.cornisa(f, 0, W, z1 - .5, CORNISA, .25, .4, "c_ladrillo_pintado", "#8a8070")
    m.bajante(f, W - .15, suelo_q(t1) + .1, z1 - .6, color="#4f4a42")
    if conducto:                                  # conducto curvo junto a la escalera (foto de 1959)
        p = [(W - .9, 36.0, .25), (W - .9, 38.4, .25), (W - .6, 39.0, .3), (W - .2, 39.2, .3)]
        for q0, q1 in zip(p[:-1], p[1:]):
            m.barras(f.p(*q0), f.p(*q1), .38, "c_pintura_vieja", METAL, lados=8)


def construir(pz):
    crema(pz)
    oscura(pz, "sg_quincy_oscura", -54.3, -47.2, 42.8, "#6f6252", puerta_t=-49.6, conducto=True)
    oscura(pz, "sg_quincy_sur_a", -46.5, -40.4, 46.6, "#8a7258")
    oscura(pz, "sg_quincy_sur_b", -40.4, -34.3, 43.5, "#776656")
