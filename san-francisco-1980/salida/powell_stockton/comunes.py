"""Piezas que se repiten: paños de ventanas, miradores, almohadillado de punta de diamante, escaleras."""
from base import *  # noqa: F403


def cols_auto(L, paso, ancho, margen=.45):
    """Ejes de ventana que caben en un paño de largo L."""
    if L < ancho + .35:
        return []
    n = max(1, int(round(L / paso)))
    while n > 1 and L / n < ancho + margen:
        n -= 1
    return [L / n * (i + .5) for i in range(n)]


def bajo_tierra(c, a, w, z):
    """¿Quedaría el hueco que empieza en z enterrado en la cuesta?"""
    return max(c.suelo_en(a - w / 2, .05), c.suelo_en(a + w / 2, .05)) + .25 > z


def huecos_de(c, ejes, ancho, filas, prof=.2, flecha=0.0):
    """filas: [(z0, alto)]. Solo los que quedan sobre la acera."""
    out = []
    for a in ejes:
        for z0, h in filas:
            if not bajo_tierra(c, a, ancho, z0):
                out.append(Hueco(a, z0, ancho, h, flecha=flecha, prof=prof))
    return out


def ventanas(m, c, H, marco="#e4ddcf", tipo="guillotina", piedra="#c9c2b2", alfeizar=True, dintel=False, recerco=False, paneles=(1, 1),
             muro_slot="c_estuco", muro_color=None, mancha=.5, slot_piedra="c_estuco"):
    for h in H:
        vent(m, c.f, h, tipo, color=marco, paneles=paneles)
        if alfeizar:
            with m.en(0):
                m.alfeizar(c.f, h, slot_piedra, piedra, orejas=.07)
        if dintel:
            with m.en(0, 1):
                m.dintel(c.f, h, .2, slot_piedra, piedra, orejas=.1)
        if recerco:
            with m.en(0):
                m.recercado(c.f, h, .11, .035, ARQUITRABE, slot_piedra, piedra)
        if muro_color and m.azar.random() < mancha:
            chorreton(m, c.f, h.a, h.w, h.b - .1, .9, muro_slot, muro_color, .2)


def mirador(m, c, a0, a1, z0, filas, vuelo, muro, marco, panel_color, slot="c_pintura", tejado="#4a4a4e", cornisa_z=None, remate=True, vent_h=None):
    """Mirador poligonal: sale `vuelo` desde el plano c = -vuelo de la cara hasta c = 0. filas: [(z0 de ventana, alto)].
    z0: su arranque; cornisa_z: donde termina (alero del tejadillo)."""
    f = c.f
    w = a1 - a0
    ch = min(vuelo, w * .24)
    pts = [(a0, -vuelo), (a0 + ch, 0.0), (a1 - ch, 0.0), (a1, -vuelo)]
    z1 = cornisa_z
    for (p, q) in zip(pts[:-1], pts[1:]):
        g = Marco.entre(f.p(p[0], 0, p[1]), f.p(q[0], 0, q[1]), 0.0)
        L = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        an = min(L - .28, 1.35)
        H = [Hueco(L / 2, b, an, h, prof=.12) for b, h in filas] if an > .4 else []
        pano(m, g, 0, L, z0, z1, H, slot, muro)
        for h in H:
            vent(m, g, h, "guillotina", color=marco)
            with m.en(0):
                m.alfeizar(g, h, slot, marco, vuelo=.08, orejas=.1)
                m.recercado(g, h, .09, .04, LISO, slot, marco)
                # tablero bajo la ventana
                m.caja(g, h.a - an / 2, h.a + an / 2, h.b - .75, h.b - .18, 0, .025, slot, panel_color, bisel=.012)
    # fondo (suelo del mirador) y ménsula
    per = [(a, b) for a, b in pts]
    T = np.array([f.p(a, z0, cc) for a, cc in per])
    m.tri([[T[0], T[2], T[1]], [T[0], T[3], T[2]]], slot, muro, marco=f)
    with m.en(0, 1):
        cam = f.p([p[0] for p in pts], z0, [p[1] for p in pts])
        m.barrido(cam, f.k, escala(IMPOSTA, .14, .28), slot, marco, marco=f)
        for b, h in filas[1:]:
            m.barrido(f.p([p[0] for p in pts], b - .95, [p[1] for p in pts]), f.k, escala(CORDON, .07, .1), slot, marco, marco=f)
        m.barrido(f.p([p[0] for p in pts], z1 - .3, [p[1] for p in pts]), f.k, escala(CORNISA, .2, .3), slot, marco, marco=f)
    if remate:
        # tejadillo facetado
        e = .28
        bajo = [f.p(a0 - e * .5, z1, -vuelo), f.p(a0 + ch - e * .4, z1, e), f.p(a1 - ch + e * .4, z1, e), f.p(a1 + e * .5, z1, -vuelo)]
        am = (a0 + a1) / 2
        alto = [f.p(am - w * .22, z1 + .95, -vuelo), f.p(am - w * .12, z1 + .95, -vuelo + .02), f.p(am + w * .12, z1 + .95, -vuelo + .02), f.p(am + w * .22, z1 + .95, -vuelo)]
        for i in range(3):
            m.cuad([[bajo[i], bajo[i + 1], alto[i + 1], alto[i]]], "c_pizarra", tejado, marco=f)
            m.cuad([[bajo[i + 1], bajo[i], bajo[i] - f.k * .1, bajo[i + 1] - f.k * .1][::-1]], slot, marco, marco=f)
        with m.en(0, 1):
            for i in range(3):
                m.barras([bajo[i]], [alto[i]], .07, "c_pizarra", "#35353a")
            m.barras([bajo[3]], [alto[3]], .07, "c_pizarra", "#35353a")


def diamantes(m, c, z_alto, colores=("#4e4f53", "#7b7c80"), lado=.46, huecos=(), c0=0.0):
    """Zócalo de sillares en punta de diamante, de la acera a z_alto. De lejos, plano."""
    f = c.f
    zmin = min(c.suelos()) - .3
    n = max(1, round(c.L / lado))
    w = c.L / n
    filas = int(math.ceil((z_alto - zmin) / lado))
    for j in range(filas):
        y1 = z_alto - j * lado
        y0 = y1 - lado
        for i in range(n):
            x0, x1 = i * w, (i + 1) * w
            if y1 < c.suelo_en((x0 + x1) / 2, .05) - .1:
                continue
            if any(h.a - h.w / 2 < x1 - .03 and h.a + h.w / 2 > x0 + .03 and h.b < y1 - .03 and h.b + h.h > y0 + .03 for h in huecos):
                continue
            col = colores[(i + j) % 2]
            q = [f.p(x0, y0, c0), f.p(x1, y0, c0), f.p(x1, y1, c0), f.p(x0, y1, c0)]
            pico = f.p((x0 + x1) / 2, (y0 + y1) / 2, c0 + .11)
            with m.en(0, 1):
                m.tri([[q[k], q[(k + 1) % 4], pico] for k in range(4)], "c_granito", col, marco=f)
            with m.en(2):
                m.cuad([q], "c_granito", col, marco=f)


def escalera(m, s, ancho, t0, t1, color="#96928a", baranda=True):
    """Escalera de hormigón de callejón sobre el suelo medido: peldaños de 30 cm de huella, con pasamanos de tubo."""
    d = 1 if t1 > t0 else -1
    largo = abs(t1 - t0)
    n = int(largo / .34)
    paso = largo / n
    f = Marco(P(s, t0, 0), US3 * d)          # a a lo ancho; c = hacia el arranque de la escalera
    for i in range(n):
        u0, u1 = i * paso, (i + 1) * paso
        zt = suelo(s, t0 + d * u1) + .03
        zb = min(suelo(s - ancho / 2, t0 + d * u0), suelo(s + ancho / 2, t0 + d * u0), suelo(s, t0 + d * u0)) - .35
        if zt - zb < .02:
            continue
        with m.en(0, 1):
            m.caja(f, -ancho / 2, ancho / 2, zb, zt, -u1, -u0, "c_hormigon", varia(color, .05, m.azar), sin=("atras", "abajo"), bisel=.012)
        if i % 8 == 0:
            with m.en(2):
                j = min(n, i + 8)
                m.cuad([f.p([-ancho / 2, -ancho / 2, ancho / 2, ancho / 2], [suelo(s, t0 + d * u0) + .05, suelo(s, t0 + d * j * paso) + .05, suelo(s, t0 + d * j * paso) + .05, suelo(s, t0 + d * u0) + .05],
                            [-u0, -j * paso, -j * paso, -u0])], "c_hormigon", color, marco=f)
    if baranda:
        for lado in (-ancho / 2 + .12, 0.0 if ancho > 4 else ancho / 2 - .12):
            pts = [P(s + lado, t0 + d * largo * k / 6, suelo(s, t0 + d * largo * k / 6) + .95) for k in range(7)]
            m.barras(pts[:-1], pts[1:], .05, "c_hierro", "#2a2c2b", lados=6)
            m.barras([p - np.array([0, 0, 1.15]) for p in pts], pts, .045, "c_hierro", "#2a2c2b", lados=6)


def contador(m, c, a, z=None):
    """Caja de contadores con su tubo."""
    z = c.suelo_en(a) + .7 if z is None else z
    with m.en(0):
        m.caja(c.f, a - .18, a + .18, z, z + .45, 0, .14, "c_pintura_vieja", "#77756c", bisel=.015)
        m.barras(c.f.p([a, a], [z + .45, z + 2.6], .05), c.f.p([a, a], [z + 2.6, z + 3.4], .05), .05, "c_acero", "#6e6f6d")


def buhardilla(m, f, a, z, w, h, color, tejado="#4a4a4e", c=0.0, remate="#2a2826", grueso=.3):
    """Gablete con su tejadillo a dos aguas y ribete."""
    q = [(a - w / 2, z), (a + w / 2, z), (a + w / 2, z + h * .35), (a, z + h), (a - w / 2, z + h * .35)]
    V = f.p([p[0] for p in q], [p[1] for p in q], c)
    m.tri([[V[0], V[1], V[2]], [V[0], V[2], V[4]], [V[4], V[2], V[3]]], "c_pintura", color, marco=f)
    atras = f.p([p[0] for p in q], [p[1] for p in q], c - grueso)
    m.cuad([[V[1], atras[1], atras[2], V[2]], [atras[0], V[0], V[4], atras[4]]], "c_pintura", color, marco=f)
    for i, j in ((4, 3), (3, 2)):
        o = np.array([0, 0, .1])
        d = f.n * .18
        m.cuad([[V[i] + o + d, V[j] + o + d, atras[j] + o, atras[i] + o]], "c_pizarra", tejado, marco=f)
        with m.en(0, 1):
            m.barras([V[i] + o + d], [V[j] + o + d], .1, "c_pintura", remate)
