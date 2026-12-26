"""Patios, muros de granito de las mansiones, pilares, faroles, torrecilla, verja y placa. También la textura de la vidriera."""
import json
import math
from pathlib import Path

from comun import *  # noqa: F403
from mark import MACETAS, SUELO_PATIO, TER, TERC, TER2, marco_portico

GRAN, GRANC = "c_granito", "#57554f"
CREMA = "#d9ceb4"


def textura(pz):
    """Vidrio emplomado de colores para la cúpula de la puerta cochera (dibujada aquí: no hay foto de la de verdad)."""
    from PIL import Image, ImageDraw
    n = 256
    im = Image.new("RGB", (n, n), (38, 32, 24))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(7)
    cols = [(214, 168, 72), (196, 120, 52), (108, 138, 96), (70, 104, 134), (222, 204, 150), (150, 62, 46)]
    for j in range(8):
        for i in range(8):
            x, y = i * 32 + (j % 2) * 16, j * 32
            c = cols[(i + 2 * j + int(r.integers(0, 2))) % len(cols)]
            for dx in (0, -n):
                d.polygon([(x + dx + 16, y + 2), (x + dx + 30, y + 16), (x + dx + 16, y + 30), (x + dx + 2, y + 16)], fill=c)
                d.polygon([(x + dx + 32, y + 18), (x + dx + 46, y + 32), (x + dx + 32, y + 46), (x + dx + 18, y + 32)], fill=cols[(i + j) % 2 + 4 if False else 4])
    carpeta = Path(pz.dir) / "tex"
    carpeta.mkdir(parents=True, exist_ok=True)
    im.save(carpeta / "vidriera.png")
    media = [float(v) for v in (np.asarray(im, float) / 255).reshape(-1, 3).mean(0) ** 2.2]
    pz.material("mark_vidriera", tipo="opaco", color="tex/vidriera.png", color_vertice=True, lado_m=1.0, media=media, rugosidad=.12)


def muro_piedra(m, p, q, z_arriba, hilada=.55, color=GRANC, albardilla="#8b857a", sillar=True, prof=0.8, largo=1.1):
    hilada, largo = hilada * 1.25, largo * 1.45
    """Muro de sillería rústica de p a q (s, t), con la coronación a z_arriba y el pie bajo la acera."""
    f, L = cara(p, q)
    pies = [suelo_en(f, a, .4) for a in np.linspace(0, L, 6)]
    base = min(pies) - 1.0
    m.muro(f, 0, L, base, z_arriba, (), GRAN, color, orla=0)
    with m.en(0, 1):
        m.plano(f, 0, L, base, z_arriba, -prof, GRAN, color) if False else None
        m.cornisa(f, 0, L, z_arriba - .06, ALBARDILLA, .16, .3, "c_piedra", albardilla)
        m.caja(f, 0, L, z_arriba - .1, z_arriba + .22, -prof, 0.0, "c_piedra", albardilla, sin=("abajo", "delante"))
    if sillar:
        x = 0.0
        while x < L - .2:
            x1 = min(L, x + 4.5)
            pie = min(suelo_en(f, x, .4), suelo_en(f, x1, .4)) - .25
            nh = max(1, round((z_arriba - .1 - pie) / hilada))
            with m.en(0):
                m.sillares(f, x, x1, pie, z_arriba - .08, (z_arriba - .08 - pie) / nh, largo, GRAN, color, saliente=.07, junta=.035, bisel=0.0, varia_=.22)
            x = x1
    return f, L


def pilar_farol(m, s, t, giro_deg=45):
    """Pilar gótico de terracota con hornacinas y, encima, el farol negro y dorado."""
    _, us, nt, _ = geo.eje_california()
    g = math.radians(giro_deg)
    u = us * math.cos(g) + nt * math.sin(g)
    z = SUELO_PATIO
    base = min(z, suelo(s, t)) - .8
    lados = []
    for k in range(4):
        a = g + k * math.pi / 2
        d = us * math.cos(a) + nt * math.sin(a)
        nrm = np.array([d[1], -d[0]])
        o = np.array(XY(s, t)) + nrm * .8 - d * .8
        f = Marco((o[0], o[1], 0.0), d)
        lados.append(f)
        h = Hueco(.8, z + 1.35, .66, 2.4, flecha=.33, prof=.24)
        m.muro(f, 0, 1.6, base, z + 4.55, [h], TER, TERC, orla=0, fondo=TER)
        with m.en(0):
            m.torno(f.p(.8, z + 1.9, -.16), [(0, 0), (.16, .25), (.1, .7), (.19, 1.05), (0, 1.35)], "c_pintura", "#2f3a2a", 7, marco=f)
        with m.en(0, 1):
            for x in (.08, 1.52):
                m.caja(f, x - .1, x + .1, z + .9, z + 4.3, 0.0, .1, TER, TERC, sin=("atras",))
        with m.en(0):
            m.recercado(f, h, ancho=.09, vuelo=.05, slot=TER, color=TERC, hasta_abajo=False)
            florón(m, f, .8, z + 4.05, .2, TER, TERC, .0, 8)
        m.cornisa(f, -.06, 1.66, z + .75, IMPOSTA, .16, .24, TER, TERC)
        m.cornisa(f, -.06, 1.66, z + 4.45, IMPOSTA, .24, .32, TER, TERC)
        pinaculo(m, f.p(.05, z + 4.75, 0.0), 1.05, .12, TER, TERC)
    c = PT(s, t, z + 4.75)
    m.torno(c, [(.85, 0), (.5, .2), (.3, .3)], TER, TERC, 8)
    with m.en(0, 1):
        m.torno(c, [(.16, .3), (.11, .75), (.34, .85), (.3, .95)], "c_hierro", "#161512", 8)
        for k in range(4):
            a = math.radians(45 + 90 * k)
            d = np.array([math.cos(a), math.sin(a), 0])
            m.barras([c + d * .5 + (0, 0, .2), c + d * .18 + (0, 0, .7)], [c + d * .18 + (0, 0, .7), c + d * .36 + (0, 0, .98)], .06, "c_hierro", "#3a3120")
        for k in range(6):
            a = k * math.pi / 3
            d = np.array([math.cos(a), math.sin(a), 0])
            m.barras([c + d * .34 + (0, 0, .98)], [c + d * .44 + (0, 0, 1.9)], .05, "c_hierro", "#161512")
    m.torno(c, [(.3, .98), (.4, 1.9)], "c_ventana", "#cfc8a8", 6, suave=5)
    m.torno(c, [(.55, 1.88), (.48, 2.02), (.2, 2.28), (.08, 2.36), (.1, 2.48), (0, 2.72)], "c_hierro", "#1b1a15", 6, suave=20)
    with m.en(0):
        m.torno(c, [(.11, 2.46), (.13, 2.56), (0, 2.66)], "c_dorado", "#c9a227", 6)


def suelo_poligono(m, pts, slot, color, paso=2.6, z=None, alza=.02):
    """Pavimento sobre un polígono (s, t), troceado para que siga la cota."""
    p = np.array(pts, float)
    if geo.area(p) < 0:
        p = p[::-1]
    cola = [p[t] for t in triangular(p)]
    while cola:
        c = cola.pop()
        lados = [np.linalg.norm(c[(i + 1) % 3] - c[i]) for i in range(3)]
        i = int(np.argmax(lados))
        if lados[i] > paso * 1.5:                        # se parte por el lado mayor hasta que siga la cota
            a, b, o = c[i], c[(i + 1) % 3], c[(i + 2) % 3]
            med = (a + b) / 2
            cola += [np.array([a, med, o]), np.array([med, b, o])]
            continue
        V = np.array([PT(a, b, (z(a, b) if callable(z) else z if z is not None else suelo(a, b)) + alza) for a, b in c])
        with m.en(0, 1):
            m.tri([V], slot, color)
    with m.en(2):
        for t in triangular(p):
            m.tri([np.array([PT(a, b, (z(a, b) if callable(z) else z if z is not None else suelo(a, b)) + alza) for a, b in p[t]])], slot, color)


def rampa_mark(m, mason, sur, norte, california):
    """Desde los dos bordillos de la parcela hasta la junta con el ladrillo, entre los pilares."""
    def falda(a, b):
        # Cierra el canto bajo el piso. La acera y la rampa tienen triangulaciones distintas.
        dz = np.array([0., 0., .35])
        return [a, b, b - dz, a - dz]

    esquina = (mason[0], california[1])
    umbral = SUELO_PATIO - .01
    for niveles, n in (((0, 1), 16), ((2,), 6)):
        with m.en(*niveles):
            exterior = np.vstack([np.linspace(mason, esquina, n, endpoint=False),
                                  np.linspace(esquina, california, n + 1)])
            acera = np.array([PT(s, t, suelo(s, t) + .015) for s, t in exterior])
            junta = np.array([PT(s, t, umbral) for s, t in np.linspace(sur, norte, 2 * n + 1)])
            caras = [[a, p, q, b] for a, b, p, q in zip(acera, acera[1:], junta, junta[1:])]
            m.cuad(caras, "c_hormigon", "#97948c")
            m.cuad([falda(a, b) for a, b in zip(acera, acera[1:])], "c_hormigon", "#86847e")
            # Extremo corto junto al pilar de California, hasta el primer sillar.
            arriba = PT(*california, umbral)
            m.tri([[junta[-1], arriba, acera[-1]]], GRAN, GRANC)


def patios(m):
    # patio de ladrillo del Mark Hopkins: llano a la altura de las puertas
    patio = [(157.0, -24.367742), (163.0, -20.4), (170.9, -13.6), (170.9, -12.95), (181.8, -12.95), (181.6, -21.4), (178.5, -24.5), (169.3, -33.6), (165.8, -37.3), (160.4, -37.3), (160.4, -78.5), (157.0, -78.5)]
    suelo_poligono(m, patio, "c_ladrillo_rojo", "#7c3f35", paso=1.8, z=lambda s, t: max(SUELO_PATIO - .03, suelo(s, t) + .025))
    rampa_mark(m, patio[0], patio[1], patio[2], patio[3])
    with m.en(0):                                          # hiladas de canto que dividen el ladrillo en cuadros de 1,8 m
        _, us, nt, _ = geo.eje_california()
        o = np.array(XY(170.0, -26.0))
        u = (us + nt) / math.sqrt(2)
        v = np.array([-u[1], u[0]])
        for eje, otro in ((u, v), (v, u)):
            for i in range(-5, 6):
                for j in range(-12, 12):
                    a_ = o + otro * (i * 1.8) + eje * (j * .8)
                    b_ = a_ + eje * .78
                    s_, t_ = geo.a_calle(*((a_ + b_) / 2))
                    if not (161.5 < s_ < 178 and -34 < t_ < -15 and s_ - t_ > 186.5 and s_ - t_ < 201.5):
                        continue
                    P = [(*(a_ - otro * .05), SUELO_PATIO - .006), (*(b_ - otro * .05), SUELO_PATIO - .006), (*(b_ + otro * .05), SUELO_PATIO - .006), (*(a_ + otro * .05), SUELO_PATIO - .006)]
                    m.cuad([P if np.cross(np.subtract(P[1], P[0]), np.subtract(P[3], P[0]))[2] > 0 else P[::-1]], "c_ladrillo_rojo", "#69332c")
    # franja ajardinada ante el ala de California y paso entre los dos hoteles
    suelo_poligono(m, [(181.8, -12.9), (219.4, -12.9), (219.4, -15.9), (181.8, -15.9)], "c_hormigon", "#8e8a80")
    suelo_poligono(m, [(219.4, -12.9), (223.6, -12.9), (223.6, -79.0), (219.4, -79.0)], "c_hormigon", "#7d7a73")
    # patio interior y paso del Stanford Court
    suelo_poligono(m, [(238.0, -26.6), (264.0, -26.6), (264.0, -61.0), (238.0, -61.0)], "c_ladrillo_rojo", "#8a6152", paso=4, z=76.55)
    suelo_poligono(m, [(246.9, -12.9), (254.7, -12.9), (254.7, -26.6), (246.9, -26.6)], "c_granito", "#8b867d", paso=1.3)
    # planta baja del muro entre los dos
    f, L = cara((223.6, -20.0), (219.4, -20.0))
    base = suelo_en(f, L / 2) - 1
    h = Hueco(L / 2, base + 1.0, 2.8, 2.8, prof=.2)
    m.muro(f, 0, L, base, base + 4.6, [h], "c_estuco", "#b29873", orla=0)
    m.verja(f, h.a - 1.4, h.a + 1.4, h.b, 2.7, paso=.16)
    m.plano(f, h.a - 1.4, h.a + 1.4, h.b, h.b + h.h, -1.2, "c_negro", "#161513")


def balaustrada_mark(m, f, a0, a1, b, c=-.25):
    """La de la diapositiva de 1974: grupos de balaustres entre pedestales macizos, con zócalo y pasamanos anchos."""
    n = max(1, round((a1 - a0) / 2.6))
    e = np.linspace(a0, a1, n + 1)
    for x0, x1 in zip(e[:-1], e[1:]):
        baranda(m, f, x0 + .26, x1 - .26, b + .06, alto=.98, paso=.27, slot=TER, color=CREMA, c=c, grueso=.28, radio=.095)
    with m.en(0, 1):
        for x in e:
            m.caja(f, max(a0, x - .29), min(a1, x + .29), b, b + 1.14, c - .18, c + .18, TER, CREMA, sin=("abajo",), bisel=.03)
        m.caja(f, a0, a1, b + 1.02, b + 1.13, c - .2, c + .2, TER, CREMA, sin=())
    with m.en(2):
        m.plano(f, a0, a1, b, b + 1.1, c, TER, CREMA)


def muros(m):
    z = SUELO_PATIO
    # Mark Hopkins a California: granito abajo y balaustrada crema encima
    for p, q in (((182.0, -12.95), (170.9, -12.95)),):
        muro_piedra(m, p, q, z - .15, hilada=.5)
        f, L = cara(p, q)
        balaustrada_mark(m, f, 0, L, z + .05)
    muro_piedra(m, (182.0, -15.5), (182.0, -12.95), z - .15, sillar=False)
    # placa de bronce del muro, sin letras
    f, L = cara((182.0, -12.95), (170.9, -12.95))
    with m.en(0, 1):
        m.caja(f, L - 6.0, L - 5.1, 85.4, 86.1, .06, .12, "c_bronce", "#4a3a22", bisel=.02)
    # Mason: del pilar sur, a la acera, y bajando hasta donde acaba el hotel
    tramos = [((163.0, -20.4), (156.8, -24.5), z - .1), ((156.8, -24.5), (156.8, -40.0), z - .1), ((156.8, -40.0), (156.8, -52.0), z - 1.9),
              ((156.8, -52.0), (156.8, -66.0), z - 5.2), ((156.8, -66.0), (156.8, -79.2), z - 8.5)]
    for p, q, top in tramos:
        muro_piedra(m, p, q, top, hilada=.6, largo=1.2)
        f, L = cara(p, q)
        if top > z - 1:
            balaustrada_mark(m, f, .1, L - .1, top + .18)
        else:
            with m.en(0, 1):
                m.verja(f, 0, L, top + .2, 1.0, paso=.22, c=-.25)
        # suelo de la terraza por detrás del muro
    suelo_poligono(m, [(156.8, -52.0), (160.4, -52.0), (160.4, -40.0), (156.8, -40.0)], "c_hormigon", "#8e8a80", z=z - 1.95)
    pilar_farol(m, 162.9, -20.0)
    pilar_farol(m, 170.2, -12.9 - .72)
    # pilares de granito junto al aparcamiento
    for s in (212.9, 219.4):
        f, L = cara((s + .6, -12.95), (s - .6, -12.95))
        base = suelo_en(f, .6) - .6
        top = suelo_en(f, .6) + 3.4
        for g, l in ((f, 1.2), (cara((s - .6, -12.95), (s - .6, -14.15))[0], 1.2), (cara((s + .6, -14.15), (s + .6, -12.95))[0], 1.2), (cara((s - .6, -14.15), (s + .6, -14.15))[0], 1.2)):
            m.muro(g, 0, l, base, top, (), GRAN, "#77767a", orla=0)
            with m.en(0):
                m.sillares(g, 0, l, base + .3, top, .5, .62, GRAN, "#77767a", saliente=.05, junta=.025, bisel=.03, varia_=.14)
            m.cornisa(g, -.1, l + .1, top, ALBARDILLA, .2, .35, "c_piedra", "#aaa49a")
        m.torno(PT(s, -13.55, top + .3), [(.75, 0), (.45, .25), (.2, .35), (.3, .6), (0, .85)], "c_piedra", "#aaa49a", 8)

    # ---------------- Stanford Court: muro de Powell con su verja
    for t0, t1, top in ((-13.0, -34.0, 74.6), (-34.0, -52.0, 72.6), (-52.0, -70.0, 70.6), (-70.0, -82.0, 68.4), (-82.0, -95.5, 67.0)):
        p, q = (282.7, t1), (282.7, t0)
        top = max(top, max(suelo(283.3, t0), suelo(283.3, t1)) + 1.4)
        f, L = muro_piedra(m, p, q, top, hilada=.55, color="#6f6b66", albardilla="#958e82", largo=1.0)
        with m.en(0, 1):
            m.verja(f, .15, L - .15, top + .2, 1.45, paso=.19, c=-.35, postes=3.4, travesanos=(.1, .86))
        with m.en(2):
            m.plano(f, .15, L - .15, top + 1.35, top + 1.5, -.35, "c_hierro", "#1d1f1e")
        g, l = cara((282.7, t0), (281.5, t0))
        m.muro(g, 0, l, top - 6, top + .2, (), GRAN, "#6f6b66", orla=0)
    muro_piedra(m, (282.7, -12.95), (281.5, -12.95), max(74.6, suelo(283.3, -13) + 1.4), color="#6f6b66")
    suelo_poligono(m, [(280.3, -30.0), (282.0, -30.0), (282.0, -13.0), (280.3, -13.0)], "c_hormigon", "#6c675c", z=73.0)
    # ---------------- muro de Pine, alto y oscuro, con la torrecilla
    f, L = muro_piedra(m, (222.0, -97.0), (282.7, -95.5), 70.4, hilada=.6, color="#57575a", albardilla="#8b8578", largo=1.05)
    with m.en(0, 1):
        for a in (16.0, 30.0, 44.0):
            s0 = suelo_en(f, a)
            m.caja(f, a - .28, a + .28, s0 + 2.4, s0 + 3.9, .06, .09, "c_negro", "#101010")
            m.caja(f, a - .5, a + .5, s0 + 3.9, s0 + 4.2, .02, .18, "c_piedra", "#8b8578")
            m.caja(f, a - .5, a + .5, s0 + 2.2, s0 + 2.4, .02, .2, "c_piedra", "#8b8578")
    torrecilla(m, 228.0, -97.3)


def torrecilla(m, s, t):
    base = suelo(s, t - 1) - 1
    c = PT(s, t, base)
    s0 = suelo(s, t - 1) - base
    m.torno(c, [(1.05, 0), (1.05, s0 + 1.2), (.92, s0 + 1.5), (.9, s0 + 10.2), (1.08, s0 + 10.45), (1.08, s0 + 10.75), (.86, s0 + 10.9), (.86, s0 + 12.3), (1.1, s0 + 12.5), (1.1, s0 + 12.8)], GRAN, "#5d5c5c", 18)
    h = s0 + 12.8
    for i, (r0, r1, a, b, col) in enumerate(((1.12, .82, 0, .7, "#57575a"), (.84, .7, .7, .98, "#b9b4a8"), (.7, .42, .98, 1.75, "#57575a"), (.44, .34, 1.75, 1.98, "#b9b4a8"), (.34, .06, 1.98, 2.9, "#57575a"))):
        m.torno(c, [(r0, h + a), (r1, h + b)], GRAN if "57" in col else "c_piedra", col, 16)
    m.torno(c, [(.05, h + 2.9), (.16, h + 3.05), (.04, h + 3.25), (.025, h + 4.2), (0, h + 4.25)], "c_hierro", "#1d1d1b", 6)
    for y in (s0 + 4.0, s0 + 7.4):
        m.torno(c, [(.9, y), (1.0, y + .08), (1.0, y + .26), (.9, y + .34)], "c_piedra", "#8b8578", 18)
    f, _ = cara((s + .9, t - .9), (s - .9, t - .9))
    g = f.mueve(.9, 0, .02)
    with m.en(0, 1):
        m.caja(g, -.18, .18, base + s0 + 11.1, base + s0 + 12.1, -.05, .02, "c_negro", "#0d0d0d")


def plantas(pz):
    """Sitios de las plantas para la pieza vegetacion. giro: grados del eje del largo, desde el este y en sentido antihorario (x, y)."""
    f = marco_portico()
    out = []

    def pon(tipo, p, z, giro, alto, ancho, largo, prueba):
        out.append({"tipo": tipo, "x": round(float(p[0]), 2), "y": round(float(p[1]), 2), "z": round(float(z), 2), "giro": round(float(giro), 1),
                    "alto": alto, "ancho": ancho, "largo": largo, "prueba": prueba})

    def rumbo(v):
        return math.degrees(math.atan2(v[1], v[0]))
    for a in MACETAS:
        pon("bola_maceta", f.p(a, 0, .75), SUELO_PATIO + 1.0, rumbo(f.u), 2.0, .95, .95,
            "sfm005-01292 (1974): árbol en bola de unos 0,95 m (centro a 1,6 m sobre la tierra) en macetón blanco; z es la tierra de la maceta")
    pon("seto", f.p(17.1, 0, -.45), SUELO_PATIO, rumbo(f.u), 3.6, .65, 4.0,
        "sfm005-01292 (1974): seto recortado alto y oscuro a la derecha de la hornacina derecha; x, y en el centro")
    for t in (-26.0, -30.5, -35.0):
        pon("mata", XY(158.2, t), SUELO_PATIO, 0, 1.7, 1.2, 1.2, "sfm005-01294 (1974): mata en bola tras la balaustrada de Mason (asoma unos 0,6 m sobre el pasamanos)")
    pon("mata", XY(158.3, -39.0), SUELO_PATIO, 0, 2.6, 2.4, 2.4, "sfm005-01294 (1974): mata grande en el extremo sur de la balaustrada de Mason")
    p = XY(273.0, -12.9)
    a, b = XY(275.0, -12.9), XY(271.0, -12.9)
    pon("hiedra", p, suelo(273.0, -12.0), rumbo(np.subtract(b, a)), 7.0, .15, 4.0,
        "HAER CA-12-4 (1981): enredadera en la fachada junto a la pilastra de la esquina de Powell; posición y tamaño aproximados; paño que mira al norte, x, y sobre la fachada")
    (Path(__file__).parent / "plantas.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


def construir(pz):
    textura(pz)
    plantas(pz)
    patios(pz.malla("mark_patios", sombra=True))
    muros(pz.malla("mark_muros"))
