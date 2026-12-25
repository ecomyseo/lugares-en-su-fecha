"""Acera sur: garaje del 875, 851, 845, 655 Stockton y los fondos (750 y 720-730 Powell, 645 Stockton)."""
from comunes import *  # noqa: F403


def garaje(pz):
    """Garaje de dos plantas del 875 (HAER c. 1981): muro liso casi blanco, ventanas estrechas y aparcamiento en la azotea."""
    m = pz.malla("garaje_875")
    CLARO = "#d7d4cb"
    z_top = 75.3
    for c in caras("0003525"):
        if c.L < 1.0:
            lienzo(m, c, z_top, "c_estuco", CLARO)
            continue
        H, bocas = [], []
        if c.lado == "N":
            for s in (320.3, 321.9, 323.5, 325.1):
                a = c.a(s)
                H.append(Hueco(a, max(c.suelo_en(a) + 1.3, 72.0), .5, 1.75, prof=.25))
            a = c.a(334.6)
            g = min(c.suelo_en(a - 2.1), c.suelo_en(a + 2.1))
            boca = Hueco(a, g - .1, 4.2, 3.05, prof=1.6)
            a2 = c.a(329.8)
            puerta = Hueco(a2, c.suelo_en(a2) - .05, 1.0, 2.3, prof=.2)
            bocas = [boca, puerta]
        if c.lado == "W":
            H = [Hueco(a, max(c.suelo_en(a) + 1.6, 72.3), .5, 1.6, prof=.25) for a in np.linspace(c.L * .14, c.L * .42, 4)] if c.L > 20 else []
        lienzo(m, c, z_top, "c_estuco", CLARO, H + bocas)
        for h in H:
            vent(m, c.f, h, "fija", color="#4c4a44", cortina=("nada", 0))
            m.alfeizar(c.f, h, "c_hormigon", "#b6b2a8", orejas=.04)
            chorreton(m, c.f, h.a, h.w, h.b - .09, 1.5, "c_estuco", CLARO, .25)
        if bocas:
            b, p = bocas
            f = c.f
            a0, a1 = b.a - b.w / 2, b.a + b.w / 2
            m.plano(f, a0, a1, b.b, b.b + b.h, -1.6, "c_negro")
            # puerta basculante a medio subir
            m.caja(f, a0, a1, b.b + 2.25, b.b + b.h, -.5, -.42, "c_pintura_vieja", "#8a857a", sin=())
            with m.en(0, 1):
                m.cajas(f, [(a0, a1, b.b + 2.3 + .2 * k, b.b + 2.44 + .2 * k, -.42, -.4) for k in range(4)], "c_pintura_vieja", "#7b766c")
                m.cajas(f, [(a0 - .12, a0, b.b, b.b + b.h + .12, -.05, .06), (a1, a1 + .12, b.b, b.b + b.h + .12, -.05, .06), (a0 - .12, a1 + .12, b.b + b.h, b.b + b.h + .14, -.05, .06)], "c_hormigon", "#a9a69c", bisel=.015)
                for x in (a0 - .35, a1 + .35):
                    g = c.suelo_en(x, .25)
                    m.torno(f.p(x, g - .1, .25), [(.11, 0), (.11, .85), (.075, .93), (.01, .96)], "c_pintura_vieja", "#c8a02c", 10)
            m.puerta(f, p, 1, "#5c5f62", "c_pintura", marco=.05, color_marco="#4a4c4e", slot_marco="c_pintura", paneles=((.6, .9, 1),), tirador="c_acero")
        # pretil de la azotea y albardilla
        m.caja(c.f, -.04, c.L + .04, z_top, z_top + .16, -.3, .07, "c_hormigon", "#b9b6ac", sin=())
        with m.en(0, 1):
            for k in range(int(c.L / 2.4) + 1):
                a = min(c.L - .1, .3 + k * 2.4)
                m.barras(c.f.p([a], z_top + .16, -.14), c.f.p([a], z_top + .72, -.14), .05, "c_hierro", "#2b2c29")
            for z in (.45, .72):
                m.barras(c.f.p([0], z_top + z, -.14), c.f.p([c.L], z_top + z, -.14), .055, "c_hierro", "#2b2c29")
        if c.lado in "NWE":
            zocalo(m, c, "c_hormigon", "#8d897f", .4, .04)
            suciedad(m, c, 1.5, .35)
            for i in range(int(c.L / 2.6)):
                chorreton(m, c.f, m.azar.uniform(.8, c.L - .8), m.azar.uniform(.3, 1.4), z_top - .02, m.azar.uniform(.8, 3.0), "c_estuco", CLARO, .16)
    azotea(m, huella("0003525"), z_top - .35, "#3d3b37")
    # seto o barandilla tupida oscura del fondo de la azotea (HAER)
    for s0, s1, h in ((318.4, 322.6, 1.35), (322.6, 330.0, .95), (330.0, 338.0, 1.05)):
        bloque(m, s0, s1, -50.6, -49.7, z_top - .35, z_top + h, "c_hormigon", "#2b2d27")
    bloque(m, 333.6, 337.4, -24.0, -19.5, z_top - .35, z_top + 1.9, "c_estuco", "#cfccc3")
    tubo(m, 324, -44, z_top - .35, 1.4)


def c851(pz):
    """851 California (1910), Residence Club: casa blanca alta con bays, dos columnas de escaleras de incendios, piñones
    agudos y mansarda de pizarra (HAER c. 1981, z3-008). Testero de poniente, ciego y blanco, detrás."""
    m = pz.malla("california_851")
    BLANCO, CALLE, MARCO, PIZ = "#dfddd6", "#e6e4dc", "#45413a", "#3c3a3a"
    z_alero = 82.6
    z_roof = 83.9
    filas = [(z, 2.15) for z in (70.0, 73.15, 76.3, 79.45)]
    for c in caras("0004981"):
        if c.L < 1.2:
            lienzo(m, c, z_roof, "c_estuco", CALLE)
            continue
        if c.lado == "W" and c.t < -22:
            medianera(m, c, z_roof + .5, "c_estuco", BLANCO, ventanas=[(-30.5, 79.2, 1.9, 1.05)] if min(c.t0, c.t1) < -30.5 < max(c.t0, c.t1) else [])
            suciedad(m, c, 1.5, .25)
            continue
        if c.lado == "S":
            medianera(m, c, z_roof, "c_estuco", BLANCO, ventanas=[])
            continue
        frente = c.lado == "N" and c.t > -20
        fach = frente or (c.lado == "W" and c.s < 341.5)
        ejes = cols_auto(c.L, 2.6 if fach else 3.2, 1.05)
        H = huecos_de(c, ejes, 1.05, filas)
        Hb = huecos_de(c, ejes if fach else [], 1.15, [(66.6, 2.25)], prof=.3)
        entrada = None
        if frente and c.s > 355:
            a = c.a(354.8)
            g = c.suelo_en(a)
            entrada = Hueco(a, g - .05, 1.6, 3.2, prof=.9)
            Hb = [h for h in Hb if abs(h.a - a) > 1.6]
        tope = z_alero if fach else z_roof
        lienzo(m, c, tope, "c_estuco", CALLE, H + Hb + ([entrada] if entrada else []))
        ventanas(m, c, H, MARCO, piedra="#c6c2b6", recerco=fach, muro_slot="c_estuco", muro_color=CALLE, mancha=.45)
        for h in Hb:
            vent(m, c.f, h, "guillotina", color=MARCO, paneles=(2, 1))
            m.alfeizar(c.f, h, "c_piedra", "#a8a294")
        if entrada:
            m.puerta(c.f, entrada, 2, "#33261c", "c_madera", montante=.55)
            m.recercado(c.f, entrada, .2, .08, ARQUITRABE, "c_estuco", "#c6c2b6")
            m.escalones(c.f, entrada.a - 1.0, entrada.a + 1.0, c.suelo_en(entrada.a) - .4, entrada.b + .12, .3, "c_granito", "#7d786e")
        if fach:
            m.moldura(c.f, 0, c.L, 69.3, IMPOSTA, .2, .34, "c_estuco", "#cfcabc")
            with m.en(0, 1):
                for z in (72.6, 75.75, 78.9):
                    m.moldura(c.f, 0, c.L, z, CORDON, .09, .14, "c_estuco", "#d5d1c4")
            m.cornisa(c.f, -.1, c.L + .1, z_alero - .35, CORNISA, .6, .6, "c_pintura_vieja", "#d8d4c8")
            with m.en(0):
                m.mensulas(c.f, 0, c.L, z_alero - .32, .65, .42, .34, "c_pintura_vieja", "#cbc6b8", ancho=.11)
            # mansarda de pizarra
            f = c.f
            m.cuad([f.p([0, c.L, c.L, 0], [z_alero + .2, z_alero + .2, z_roof + 1.2, z_roof + 1.2], [.12, .12, -.75, -.75])], "c_pizarra", PIZ, marco=f)
            for x, lado in ((0, 1), (c.L, -1)):
                t = f.p([x, x, x], [z_alero + .2, z_alero + .2, z_roof + 1.2], [-.75, .12, -.75])
                m.tri([t[::lado]], "c_pizarra", PIZ, marco=f)
            with m.en(0, 1):
                m.caja(f, 0, c.L, z_roof + 1.14, z_roof + 1.3, -.9, -.68, "c_pintura", "#2f2d2c", sin=())
            # piñones agudos
            n = 3 if c.lado == "W" else max(1, int(c.L / 4.0))
            for k in range(n):
                a = c.L / n * (k + .5)
                w = min(2.3, c.L / n - .35)
                buhardilla(m, f, a, z_alero + .25, w, 3.4, CALLE, PIZ, c=.1, remate="#e6e4dc", grueso=1.0)
                h = Hueco(a, z_alero + .75, min(.8, w - .9), 1.2, prof=.0)
                with m.en(0, 1):
                    m.cristal(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, .125, (h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h))
                    m.recercado(f, h, .09, .06, LISO, "c_pintura", "#d8d4c8", c=.11)
                with m.en(0):
                    m.barras([f.p(a, z_alero + 3.6, .12)], [f.p(a, z_alero + 4.3, .12)], .07, "c_pintura", "#2f2d2c")
        else:
            m.cornisa(c.f, 0, c.L, z_roof - .2, CORNISA, .25, .5, "c_pintura_vieja", "#c9c3b2")
        zocalo(m, c, "c_granito", "#77726a", .5, .07)
        suciedad(m, c, 1.6, .3)
        if frente:
            # dos columnas de escaleras; la primera plataforma del tramo de levante y su rótulo los pone «carteles»
            a = c.a(359.3) if c.s > 355 else c.L / 2
            m.escalera_incendios(c.f, max(.1, a - 1.5), min(c.L - .1, a + 1.5), [z - .1 for z, _ in filas[1:]], vuelo=.8, color="#1d1f1e", suelta=c.s < 355)
            if c.s < 355:
                m.escalera_incendios(c.f, max(.1, a - 1.5), min(c.L - .1, a + 1.5), [69.9], vuelo=.8, suelta=False)
        if c.lado == "E" and c.L > 15:
            m.escalera_incendios(c.f, c.L * .42, c.L * .42 + 3.0, [z - .1 for z, _ in filas], vuelo=.9)
            m.bajante(c.f, 2.0, c.suelo_en(2.0), z_roof - .5, color="#6d695f")
    azotea(m, huella("0004981"), z_roof, "#6a645b")
    bloque(m, 343, 348, -36, -30, z_roof, z_roof + 2.0, "c_estuco", "#cfccc3")
    for s, t in ((342, -15), (344, -15), (356, -20), (345, -40)):
        chimenea(m, s, t, z_roof, 2.4, .45, .45, "#c9c5ba", "c_estuco")


def abanico(m, c, a, z, w, color="#bdb8ab"):
    """Panel art déco en abanico."""
    with m.en(0):
        m.caja(c.f, a - w / 2, a + w / 2, z, z + .14, 0, .1, "c_piedra", color, bisel=.02)
        for k in range(5):
            g = math.radians(25 + k * 130 / 4)
            m.barras([c.f.p(a, z + .14, .05)], [c.f.p(a + math.cos(g) * w * .46, z + .14 + math.sin(g) * .66, .05)], .09, "c_piedra", color)
        t = np.linspace(0, math.pi, 7)
        q = c.f.p(a + np.cos(t) * w * .46, z + .14 + np.sin(t) * .66, .06)
        m.barras(q[:-1], q[1:], .1, "c_piedra", color)
    with m.en(1):
        m.caja(c.f, a - w * .46, a + w * .46, z, z + .6, 0, .07, "c_piedra", color)


def c845(pz):
    """845 California (1931): art déco de ocho plantas con pilastras finas y paneles en abanico (fotos modernas; las fachadas
    altas de 1980 no están probadas con foto de la época)."""
    m = pz.malla("california_845")
    MURO, HUNDIDO, MARCO, FINO = "#d3d0c7", "#a9a8a3", "#45433d", "#dddad1"
    z_roof = 89.4
    plantas = [69.8 + 2.85 * k for k in range(7)]
    for c in caras("0007095"):
        if c.L < 1.0:
            lienzo(m, c, z_roof + 1.0, "c_estuco", MURO)
            continue
        frente = c.lado == "N"
        visto = frente or c.lado in "EW"
        an = min(1.15, max(.7, c.L - .5))
        ejes = cols_auto(c.L, 2.55 if visto else 3.4, an, .4)
        H = huecos_de(c, ejes, an, [(z, 1.9) for z in plantas])
        B = huecos_de(c, ejes, an, [(62.6, 2.2), (65.8, 2.3)], prof=.3)
        entrada = None
        if frente and c.L > 4 and c.s0 > 380.0 > c.s1:
            a = c.a(380.6)
            g = c.suelo_en(a)
            entrada = Hueco(a, g - .05, 1.9, 4.0, prof=1.0)
            B = [h for h in B if abs(h.a - a) > 1.7 or h.b > g + 4.2]
        lienzo(m, c, z_roof + 1.0, "c_estuco", MURO, H + B + ([entrada] if entrada else []))
        ventanas(m, c, H, MARCO, piedra="#bbb7ac", muro_slot="c_estuco", muro_color=MURO, mancha=.4)
        for h in B:
            vent(m, c.f, h, "guillotina", color=MARCO, paneles=(2, 1))
            m.alfeizar(c.f, h, "c_piedra", "#aaa598")
        if entrada:
            m.puerta(c.f, entrada, 2, "#2c2925", "c_hierro", montante=.8, color_marco="#2a2824", slot_marco="c_hierro", tirador="c_bronce")
            m.recercado(c.f, entrada, .3, .1, ARQUITRABE, "c_piedra", "#c6c1b4")
            abanico(m, c, entrada.a, entrada.b + entrada.h + .35, 2.3)
            m.escalones(c.f, entrada.a - 1.2, entrada.a + 1.2, c.suelo_en(entrada.a) - .4, entrada.b + .12, .32, "c_granito", "#7d786e")
        if visto:
            with m.en(0):
                for h in H:
                    if h.b > 70:
                        m.caja(c.f, h.a - h.w / 2, h.a + h.w / 2, h.b - .86, h.b - .14, 0, .035, "c_estuco", HUNDIDO, bisel=.02)
            cortes = [.12] + [(p + q) / 2 for p, q in zip(ejes[:-1], ejes[1:])] + [c.L - .12]
            for x in cortes:
                with m.en(0):
                    for d in (-.13, .13) if c.L > 2.2 else (0,):
                        m.caja(c.f, max(0, x + d - .06), min(c.L, x + d + .06), 69.1, z_roof + .45, 0, .13, "c_estuco", FINO, bisel=.02)
                with m.en(1):
                    m.caja(c.f, max(0, x - .15), min(c.L, x + .15), 69.1, z_roof + .45, 0, .1, "c_estuco", FINO)
            m.moldura(c.f, 0, c.L, 68.85, IMPOSTA, .24, .4, "c_piedra", "#c9c5b9")
            for x in ejes:
                abanico(m, c, x, 69.0, min(1.5, an + .3))
                if c.L > 1.8:
                    abanico(m, c, x, plantas[-1] + 2.15, an)
        m.cornisa(c.f, 0, c.L, z_roof + .65, ALBARDILLA, .2, .32, "c_piedra", "#cfcbc0")
        zocalo(m, c, "c_granito", "#63605b", .9, .09)
        suciedad(m, c, 2.0, .3)
        if frente:
            with m.en(0):
                for x in (.12, c.L - .12):
                    m.torno(c.f.p(x, z_roof + .95, -.1), [(.13, 0), (.13, .5), (.2, .58), (.1, .7), (.16, .84), (.02, 1.15)], "c_piedra", "#cfcbc0", 8)
    azotea(m, huella("0007095"), z_roof, "#6a645b")
    bloque(m, 375, 384, -27, -20, z_roof, 92.6, "c_estuco", "#c9c6bc")
    for s, t in ((372, -30), (386, -26)):
        tubo(m, s, t, z_roof, 1.2)


def c655(pz):
    """655 Stockton (1915) como en la foto de dpirmann (1975-1979): claro, gris azulado muy pálido, carpintería oscura,
    imposta inclinada que sigue la cuesta, portal de medio punto en el extremo bajo y escalera de incendios negra."""
    m = pz.malla("stockton_655")
    MURO, MARCO, CLARO = "#c9ccce", "#3b3d40", "#d6d8d8"
    z_roof = 68.5
    for c in caras("0006035"):
        if c.L < 1.2:
            lienzo(m, c, z_roof + .4, "c_estuco", MURO)
            continue
        frente = c.lado == "N" and c.L > 20
        calle = c.lado in "NE" or (c.lado == "W" and c.t > -25)
        grupos = max(1, int(round(c.L / (4.6 if calle else 6.0))))
        ejes, centros = [], []
        for g in range(grupos):
            x = c.L / grupos * (g + .5)
            k = 3 if c.L / grupos > 3.7 else 2 if c.L / grupos > 2.6 else 1
            centros.append((x, k))
            ejes += [x + (i - (k - 1) / 2) * 1.08 for i in range(k)]

        def imposta(a):
            u = a / c.L
            return c.suelo_en(0) * (1 - u) + c.suelo_en(c.L) * u + 3.5
        H = huecos_de(c, ejes, .92, [(59.25, 2.0), (62.35, 2.0), (65.4, 1.95)])
        if frente:
            H = [h for h in H if h.b > imposta(h.a) + .25]
        S = [Hueco(x, c.suelo_en(x) + 1.0, 1.3, 1.6, prof=.3) for x, _ in centros] if calle else []
        S = [h for h in S if h.b + h.h < (imposta(h.a) - .3 if frente else 59.0)]
        entrada = None
        if frente:
            a = c.a(425.0)
            g = c.suelo_en(a)
            entrada = Hueco(a, g - .05, 2.2, 3.05, flecha=1.1, prof=.9)
            S = [h for h in S if abs(h.a - a) > 1.9]
            H = [h for h in H if not (abs(h.a - a) < 1.6 and h.b < entrada.b + entrada.h + .25)]
        # paño en calles (no la retícula del kit): los cortes siguen los relieves, también la imposta inclinada
        def banda(u, v):
            return (lambda a: u, lambda a: v)
        bandas = [banda(64.85, 64.97), banda(61.28, 61.4), banda(64.33, 64.45), banda(z_roof - .65, z_roof + .27)]
        if calle:
            bandas.append((lambda a: imposta(a), lambda a: imposta(a) + .3) if frente else banda(58.6, 58.9))
        caja = [Hueco(entrada.a, entrada.b, entrada.w, entrada.h)] if entrada else []
        base = min(c.suelos()) - 1.5
        pano(m, c.f, 0, c.L, base, z_roof + .4, H + S + caja, "c_estuco", MURO, bandas=bandas)
        if entrada:                                          # las enjutas del portal
            with m.en(0, 1):
                m.muro(c.f, entrada.a - entrada.w / 2, entrada.a + entrada.w / 2, entrada.b, entrada.b + entrada.h, [entrada], "c_estuco", MURO, orla=0, jambas=False)
            with m.en(0):
                m.jambas(c.f, entrada, "c_estuco", MURO)
        ventanas(m, c, H, MARCO, piedra=CLARO, paneles=(2, 2), muro_slot="c_estuco", muro_color=MURO, mancha=.45)
        for h in S:
            vent(m, c.f, h, "guillotina", color=MARCO, paneles=(2, 1))
            m.alfeizar(c.f, h, "c_piedra", "#b3b4b0")
        if entrada:
            m.puerta(c.f, entrada, 2, "#2c2823", "c_madera", color_marco="#3b3d40", slot_marco="c_pintura")
            m.recercado(c.f, entrada, .32, .12, ARQUITRABE, "c_piedra", CLARO)
            m.escalones(c.f, entrada.a - 1.2, entrada.a + 1.2, c.suelo_en(entrada.a) - .4, entrada.b + .12, .32, "c_granito", "#7d786e")
        if calle:
            if frente:
                # imposta inclinada
                q = c.f.p([0, c.L], [imposta(0), imposta(c.L)], 0)
                m.barrido(q, c.f.k, escala(IMPOSTA, .18, .3), "c_estuco", CLARO, marco=c.f)
            else:
                m.moldura(c.f, 0, c.L, 58.6, IMPOSTA, .18, .3, "c_estuco", CLARO)
            with m.en(0, 1):
                m.moldura(c.f, 0, c.L, 64.85, CORDON, .08, .12, "c_estuco", CLARO)
                for x, k in centros:
                    for z in (61.4, 64.45):
                        m.caja(c.f, x - k * .54 - .2, x + k * .54 + .2, z - .12, z, 0, .12, "c_estuco", CLARO, bisel=.015)
            with m.en(0):
                m.dentellones(c.f, 0, c.L, z_roof - .65, .13, .18, .24, "c_pintura", CLARO)
        m.cornisa(c.f, 0, c.L, z_roof - .48, CORNISA, .8 if calle else .3, .75, "c_pintura_vieja", "#cfd1cf")
        zocalo(m, c, "c_granito", "#77736c", .6, .09)
        suciedad(m, c, 2.0, .32)
        if frente:
            a = c.a(408.0)
            m.escalera_incendios(c.f, a - 1.6, a + 1.6, [59.15, 62.25, 65.3], vuelo=.85, color="#1a1b1b", suelta=False)
            m.bajante(c.f, c.L - .3, c.suelo_en(c.L - .3), z_roof - .7, color="#8a8c8a")
            contador(m, c, .7)
    azotea(m, huella("0006035"), z_roof, "#65605a", peto=.35, color_peto=MURO)
    bloque(m, 408, 414, -24, -19, z_roof, z_roof + 2.0, "c_estuco", "#bfbbb0")
    for s in (417.0, 418.0):
        m.barras([P(s, -16, z_roof), P(s, -16, z_roof + 2.2)], [P(s, -16, z_roof + 2.2), P(s, -18.5, z_roof + 2.2)], .05, "c_hierro", "#2b2c29")


def fondo_blanco(pz, nombre, huellas_, z_roof, color, paso, ancho, pitch, escalera=None, crestas=False, marco="#55524a", z_min=None):
    """Edificios del fondo de la manzana: se ven sus traseras y sus partes altas."""
    m = pz.malla(nombre)
    for bid in huellas_:
        for c in caras(bid):
            if c.L < 1.6:
                lienzo(m, c, z_roof + .5, "c_estuco", color)
                continue
            base = min(c.suelos()) if z_min is None else max(min(c.suelos()), z_min)
            filas = [(z, pitch * .58) for z in np.arange(base + 1.2, z_roof - 2.2, pitch)]
            H = huecos_de(c, cols_auto(c.L, paso, ancho), ancho, filas, prof=.16)
            lienzo(m, c, z_roof + .5, "c_estuco", color, H)
            for h in H:
                for niveles, fondo_ in (((0, 1), -.15), ((2,), .02)):
                    with m.en(*niveles):
                        m.cristal(c.f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, fondo_, (h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h))
                with m.en(0):
                    m.caja(c.f, h.a - h.w / 2, h.a + h.w / 2, h.b + h.h / 2 - .03, h.b + h.h / 2 + .03, -.15, -.12, "c_pintura", marco)
                    m.caja(c.f, h.a - h.w / 2 - .06, h.a + h.w / 2 + .06, h.b - .09, h.b, 0, .07, "c_estuco", "#bdb9ad")
            with m.en(0, 1):
                m.moldura(c.f, 0, c.L, z_roof - 1.3, IMPOSTA, .14, .22, "c_estuco", "#cfccc2")
            m.cornisa(c.f, 0, c.L, z_roof - .15, CORNISA, .4, .65, "c_pintura_vieja", "#d6d3c8")
            suciedad(m, c, 2.0, .25)
            if crestas and c.L > 3:
                with m.en(0, 1):
                    for k in range(int(c.L / 2.6)):
                        a = (k + .5) * c.L / int(c.L / 2.6)
                        m.caja(c.f, a - .35, a + .35, z_roof + .5, z_roof + .95, -.25, .02, "c_estuco", color, sin=("abajo",), bisel=.05)
                        m.torno(c.f.p(a, z_roof + .95, -.1), [(.2, 0), (.17, .4), (.02, .72)], "c_piedra", "#dedbd0", 5)
            if escalera and c.lado == escalera and c.L > 9:
                m.escalera_incendios(c.f, c.L * .3, c.L * .3 + 3.0, [z - .1 for z, _ in filas[1:]], vuelo=.9, color="#3a3c39")
        azotea(m, huella(bid), z_roof, "#635e56")
    return m


def construir(pz):
    garaje(pz)
    c851(pz)
    c845(pz)
    c655(pz)
    fondo_blanco(pz, "powell_750", ["0158893"], 78.8, "#cbc6ba", 3.0, 1.1, 3.2)
    m = fondo_blanco(pz, "powell_720", ["0034420", "0010684"], 78.4, "#d9d7cf", 3.2, 1.15, 3.2, escalera="N")
    for s, t in ((305, -60), (311, -58), (318, -62), (327, -60)):
        chimenea(m, s, t, 78.4, 1.6, .5, .5, "#cfcbc0", "c_estuco")
    fondo_blanco(pz, "stockton_645", ["0005667"], 92.8, "#dedcd4", 3.0, 1.2, 3.2, crestas=True)
