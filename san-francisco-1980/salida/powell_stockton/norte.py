"""Acera norte al este de Miles: 105 Miles, 842-860, 840, 814, 707 Stockton, 120 Joice y la obra de Sacramento."""
from comunes import *  # noqa: F403


def bloque_liso(pz, nombre, bid, z_tejado, muro, color, filas, paso=3.2, ancho=1.15, marco="#d9d3c4", cornisa=(.35, .45), color_cor="#b9ae98",
                zoc="#6f6a63", tipo="guillotina", puerta_s=None, garaje_s=None, peto=.4, casetas=()):
    """Edificio sobrio sin foto: paños, ventanas en filas, cornisa sencilla."""
    m = pz.malla(nombre)
    for c in caras(bid):
        if c.L < 1.2:
            lienzo(m, c, z_tejado + peto, muro, color)
            continue
        H = huecos_de(c, cols_auto(c.L, paso, ancho), ancho, filas)
        extra = []
        for q, w, h_, es_garaje in ((puerta_s, 1.25, 2.75, False), (garaje_s, 3.0, 2.7, True)):
            if q is not None and c.lado == "S" and c.s0 - .1 < q < c.s1 + .1:
                a = c.a(q)
                g = min(c.suelo_en(a - w / 2), c.suelo_en(a + w / 2))
                hu = Hueco(a, g - .05, w, h_, prof=.4)
                H = [x for x in H if abs(x.a - a) > (x.w + w) / 2 + .15 or x.b > hu.b + hu.h + .3]
                extra.append((hu, es_garaje))
        lienzo(m, c, z_tejado + peto, muro, color, H + [h for h, _ in extra])
        ventanas(m, c, H, marco, tipo, piedra=color_cor, muro_slot=muro, muro_color=color)
        for h, es_garaje in extra:
            if es_garaje:
                m.plano(c.f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -h.prof, "c_pintura_vieja", "#5d5a52")
                with m.en(0, 1):
                    m.cajas(c.f, [(h.a - h.w / 2, h.a + h.w / 2, h.b + .42 * k, h.b + .42 * k + .36, -h.prof, -h.prof + .03) for k in range(1, 6)], "c_pintura_vieja", "#66625a", bisel=.01)
            else:
                m.puerta(c.f, h, 1, "#3e2c20", "c_madera", montante=.4)
                m.recercado(c.f, h, .16, .06, ARQUITRABE, "c_estuco", color_cor)
        m.cornisa(c.f, 0, c.L, z_tejado - cornisa[1] + peto - .12, CORNISA, cornisa[0], cornisa[1], "c_pintura_vieja", color_cor)
        zocalo(m, c, "c_granito", zoc, .5, .06)
        suciedad(m, c)
        if c.L > 8:
            contador(m, c, c.L - .6)
            m.bajante(c.f, .45, c.suelo_en(.45), z_tejado - .4, color="#6d695f")
    azotea(m, huella(bid), z_tejado, "#6a645b")
    for s, t, w, d, h in casetas:
        bloque(m, s - w / 2, s + w / 2, t, t + d, z_tejado, z_tejado + h, "c_estuco_viejo", "#948d80")
        tubo(m, s + w, t + d, z_tejado, .9)
    return m


def casa_842(pz):
    """842-860 California como en sfmemory.org (1974): a poniente una casa baja blanca; junto a Joice, la casa de miradores
    gris claro con carpinterías oscuras, escalera y murete rojos y marquesina negra con placa blanca (z3-017)."""
    m = pz.malla("california_842")
    GRIS, OSCURO, ROJO, BLANCO = "#c9c4b8", "#3a3a40", "#b02a22", "#e6e3da"
    # ---- casa baja blanca (cuerpo de poniente)
    z_roof = 71.9
    for c in caras("0038854"):
        if c.L < 1.2:
            lienzo(m, c, z_roof + .3, "c_madera_tabla", BLANCO)
            continue
        calle = c.lado in "SW"
        ejes = cols_auto(c.L, 2.2 if calle else 3.6, 1.0)
        H = huecos_de(c, ejes, 1.0, [(66.9, 1.7), (69.3, 1.75)])
        lienzo(m, c, z_roof + .3, "c_madera_tabla", BLANCO, H)
        ventanas(m, c, H, OSCURO, piedra=BLANCO, recerco=calle, slot_piedra="c_pintura", muro_slot="c_madera_tabla", muro_color=BLANCO, mancha=.3)
        m.cornisa(c.f, 0, c.L, z_roof - .1, CORNISA, .3, .4, "c_pintura", "#d5d1c6")
        zocalo(m, c, "c_hormigon", "#8d887d", .6, .05)
        suciedad(m, c, 1.5, .25)
    azotea(m, huella("0038854"), z_roof, "#5e5a54")
    # ---- casa de miradores
    z_roof, z_base = 73.5, 66.3
    filas = [(67.2, 2.2), (70.45, 2.2)]
    for c in caras("0049833"):
        if c.L < 1.2:
            lienzo(m, c, z_roof + .3, "c_madera_tabla", GRIS)
            continue
        sur = c.lado == "S" and c.t < 17
        calle = sur or c.lado in "EW" and c.L > 5
        ejes_b = cols_auto(c.L, 2.8, 1.0) if calle and not sur else []
        Hb = [Hueco(a, max(c.suelo_en(a - .5), c.suelo_en(a + .5)) + .9, 1.0, 1.6, prof=.25) for a in ejes_b]
        Hb = [h for h in Hb if h.b + h.h < z_base - .3]
        if sur:
            prof = .75
            entrada = Hueco(1.3, c.suelo_en(1.3) + 1.15, 1.25, 2.7, prof=.35)
            baja = Hueco(c.L - 1.6, max(c.suelo_en(c.L - 2.1), c.suelo_en(c.L - 1.1)) + 1.0, 1.3, 1.45, prof=.2)
            pano(m, c.f, 0, c.L, min(c.suelos()) - 1.5, z_base, [entrada, baja], "c_estuco", GRIS)
            pano(m, c.f, 0, c.L, z_base, z_roof + .3, [], "c_madera_tabla", GRIS, c=-prof)
            mirador(m, c, 2.35, c.L - .15, z_base + .25, filas, prof, GRIS, OSCURO, GRIS, "c_madera_tabla", cornisa_z=73.2, remate=False)
            for x, lado in ((0, -1), (c.L, 1)):
                m.cuad([[c.f.p(x, z_base, 0), c.f.p(x, z_base, -prof), c.f.p(x, z_roof + .3, -prof), c.f.p(x, z_roof + .3, 0)][::-lado]], "c_madera_tabla", GRIS, marco=c.f)
            m.moldura(c.f, 2.15, c.L, z_base, IMPOSTA, .2, .3, "c_pintura", OSCURO)
            m.cornisa(c.f, -.1, c.L + .1, z_roof - .25, CORNISA, .55, .65, "c_pintura", OSCURO)
            # puerta roja, escalera y murete rojos, marquesina negra con placa blanca
            m.puerta(c.f, entrada, 1, ROJO, "c_pintura", montante=.35, color_marco=OSCURO, slot_marco="c_pintura")
            g = c.suelo_en(1.3)
            m.escalones(c.f, entrada.a - .65, entrada.a + .65, g - .4, entrada.b, .28, "c_pintura_vieja", ROJO, c0=-.55, n=5)
            for x in (entrada.a - .82, entrada.a + .82):
                m.caja(c.f, x - .14, x + .14, g - .5, entrada.b + .55, -.02, .42, "c_pintura_vieja", ROJO, bisel=.02)
            m.caja(c.f, entrada.a - 1.2, entrada.a + 1.3, entrada.b + entrada.h + .12, entrada.b + entrada.h + .57, -.05, .75, "c_pintura", "#17171a", sin=(), bisel=.02)
            with m.en(0, 1):
                m.caja(c.f, entrada.a + .15, entrada.a + 1.05, entrada.b + entrada.h + .22, entrada.b + entrada.h + .46, .75, .765, "c_pintura", "#e4e2da", bisel=.006)
            # ventana baja junto a la escalera
            h = baja
            vent(m, c.f, h, "guillotina", color=OSCURO)
            m.recercado(c.f, h, .12, .08, LISO, "c_pintura", OSCURO)
        else:
            ejes = cols_auto(c.L, 3.0, 1.1) if calle else cols_auto(c.L, 3.8, 1.0)
            H = huecos_de(c, ejes, 1.1, filas)
            pano(m, c.f, 0, c.L, min(c.suelos()) - 1.5, z_base, Hb, "c_estuco", GRIS)
            pano(m, c.f, 0, c.L, z_base, z_roof + .3, H, "c_madera_tabla", GRIS)
            ventanas(m, c, H, OSCURO, piedra=OSCURO, recerco=calle, slot_piedra="c_pintura", muro_slot="c_madera_tabla", muro_color=GRIS)
            for h in Hb:
                vent(m, c.f, h, "guillotina", color=OSCURO)
                with m.en(0):
                    m.recercado(c.f, h, .11, .06, LISO, "c_pintura", OSCURO)
            m.moldura(c.f, 0, c.L, z_base, IMPOSTA, .18, .3, "c_pintura", OSCURO)
            if calle:
                m.cornisa(c.f, 0, c.L, z_roof - .25, CORNISA, .4, .55, "c_pintura", OSCURO)
        zocalo(m, c, "c_hormigon", "#77736b", .45, .06)
        suciedad(m, c, 1.5, .25)
    azotea(m, huella("0049833"), z_roof, "#5e5a54")
    for s, t in ((359, 22), (361.5, 30)):
        chimenea(m, s, t, z_roof, 1.2, .5, .5, "#8d877b", "c_estuco")


def casa_840(pz):
    """840 California (1908): miradores (los trae la huella), gran cornisa con ménsulas y portal en arco."""
    m = pz.malla("california_840")
    CLARO, BAJO, MARCO = "#d3d0c6", "#bcae90", "#3c3a34"
    z_base, z_roof = 63.7, 73.2
    for c in caras("0008594"):
        if c.L < 1.15:
            lienzo(m, c, z_roof + .4, "c_estuco", CLARO)
            continue
        frente = c.t < 16
        lat = c.lado in "EW" and c.t < 37
        an = min(1.15, c.L - .34)
        ejes = cols_auto(c.L, 2.9, an, .4) if (frente or lat) else cols_auto(c.L, 3.6, 1.0)
        H = huecos_de(c, ejes, an, [(64.35, 2.2), (67.4, 2.2), (70.35, 2.0)])
        Hb = huecos_de(c, cols_auto(c.L, 3.2, an) if (frente or lat) else [], an, [(61.2, 1.7)], prof=.3)
        entrada = None
        if frente and c.lado == "S" and c.s0 < 377.5 < c.s1:
            a = c.a(377.5)
            g = c.suelo_en(a)
            entrada = Hueco(a, g - .05, 1.55, 3.0, flecha=.775, prof=.8)
            Hb = []
        pano(m, c.f, 0, c.L, z_base, z_roof + .4, H, "c_estuco", CLARO)
        base_h = Hb + ([entrada] if entrada else [])
        lienzo(m, c, z_base, "c_ladrillo_pintado", BAJO, base_h)
        with m.en(0, 1):
            for h in H:
                m.jambas(c.f, h, "c_estuco", CLARO)
        ventanas(m, c, H, MARCO, piedra="#c4c0b2", recerco=frente, muro_slot="c_estuco", muro_color=CLARO)
        for h in Hb:
            vent(m, c.f, h, "guillotina", color=MARCO)
            m.alfeizar(c.f, h, "c_piedra", "#a89d88")
            with m.en(0):
                m.verja(c.f, h.a - h.w / 2 + .03, h.a + h.w / 2 - .03, h.b + .03, h.h - .2, .12, .016, color="#1f1e1c", c=-.1, puntas=False)
        if entrada:
            m.puerta(c.f, entrada, 2, "#231b15", "c_madera", color_marco="#1c1612")
            m.recercado(c.f, entrada, .26, .1, ARQUITRABE, "c_piedra", "#c7bda8")
            m.escalones(c.f, entrada.a - .9, entrada.a + .9, c.suelo_en(entrada.a) - .4, entrada.b + .14, .3, "c_granito", "#7d786e")
        m.moldura(c.f, 0, c.L, z_base, IMPOSTA, .2, .34, "c_estuco", "#c8c3b4")
        with m.en(0, 1):
            m.moldura(c.f, 0, c.L, 69.9, CORDON, .1, .14, "c_estuco", "#c8c3b4")
            for h in H:
                if h.b > 70 and frente:
                    m.dintel(c.f, h, .16, "c_estuco", "#c4c0b2", vuelo=.1, orejas=.14)
        gran = .95 if (frente or lat) else .35
        m.cornisa(c.f, -.0, c.L, z_roof - .15, CORNISA, gran, .9, "c_pintura_vieja", "#c9c5b6", vueltas=(0, 0))
        if frente or lat:
            with m.en(0):
                m.mensulas(c.f, 0, c.L, z_roof - .12, .55, gran * .72, .5, "c_pintura_vieja", "#bcb7a6", ancho=.13)
            with m.en(0):
                m.dentellones(c.f, 0, c.L, z_roof - .74, .09, .12, .09, "c_pintura_vieja", "#c9c5b6")
        zocalo(m, c, "c_granito", "#77726a", .45, .07)
        suciedad(m, c, 1.6, .28)
    azotea(m, huella("0008594"), z_roof + .15, "#67625a")
    bloque(m, 374, 379, 30, 35, z_roof, z_roof + 2.2, "c_estuco_viejo", "#948d80")


def casa_814(pz):
    """814 California (1913): semisótano y tres plantas claras con cornisa de ménsulas."""
    m = pz.malla("california_814")
    CLARO, MARCO = "#d6cfbc", "#5a4a3a"
    z_roof = 71.0
    for c in caras("0008846"):
        if c.L < 1.2:
            lienzo(m, c, z_roof + .4, "c_estuco", CLARO)
            continue
        calle = c.lado in "SWE" and c.t < 25
        ejes = cols_auto(c.L, 2.95 if calle else 3.5, 1.25)
        H = huecos_de(c, ejes, 1.25, [(60.5, 2.3), (63.95, 2.3), (67.4, 2.15)])
        S = huecos_de(c, ejes if calle else [], 1.15, [(57.7, 1.5)], prof=.3)
        entrada = None
        if c.lado == "S" and c.L > 12:
            a = c.a(401.0)
            g = c.suelo_en(a)
            entrada = Hueco(a, g - .05, 1.7, 60.0 - g + 1.0, flecha=0, prof=1.1)
            S = [h for h in S if abs(h.a - a) > 1.8]
            H = [h for h in H if not (abs(h.a - a) < 1.6 and h.b < entrada.b + entrada.h + .2)]
        lienzo(m, c, z_roof + .4, "c_estuco", CLARO, H + S + ([entrada] if entrada else []))
        ventanas(m, c, H, MARCO, piedra="#bfb59e", recerco=calle, muro_slot="c_estuco", muro_color=CLARO)
        for h in S:
            vent(m, c.f, h, "guillotina", color=MARCO, paneles=(2, 1))
            m.alfeizar(c.f, h, "c_piedra", "#a89d88")
        if entrada:
            h = entrada
            puerta = Hueco(h.a, h.b + 1.0, 1.4, h.h - 1.05, prof=1.0)
            m.puerta(c.f, puerta, 2, "#3b2a1e", "c_madera", montante=.35)
            m.escalones(c.f, h.a - .85, h.a + .85, h.b - .4, h.b + 1.0, .3, "c_granito", "#8a857a", c0=-.95, n=6)
            m.recercado(c.f, h, .24, .1, ARQUITRABE, "c_piedra", "#c2b79e")
            m.cornisa(c.f, h.a - 1.25, h.a + 1.25, h.b + h.h + .2, CORNISA, .35, .35, "c_pintura", "#c9c0a8")
        if calle:
            m.moldura(c.f, 0, c.L, 59.9, IMPOSTA, .18, .3, "c_estuco", "#c6bda8")
            with m.en(0, 1):
                m.moldura(c.f, 0, c.L, 66.95, CORDON, .09, .13, "c_estuco", "#c6bda8")
                m.mensulas(c.f, 0, c.L, z_roof - .28, .62, .5, .42, "c_pintura_vieja", "#bfb59e", ancho=.12)
        m.cornisa(c.f, 0, c.L, z_roof - .32, CORNISA, .66 if calle else .3, .72, "c_pintura_vieja", "#cbc3ad")
        zocalo(m, c, "c_granito", "#77726a", .45, .07)
        suciedad(m, c, 1.6, .28)
        if c.L > 10:
            m.bajante(c.f, c.L - .3, c.suelo_en(c.L - .3), z_roof - .6, color="#6d695f")
    azotea(m, huella("0008846"), z_roof + .1, "#67625a")
    bloque(m, 396, 401, 27, 31, z_roof, z_roof + 1.6, "c_estuco_viejo", "#948d80")


def corona(m, c, a, z, r=.55):
    """Corona circular blanca con lazo, entre las ventanas de la última planta del 707."""
    with m.en(0):
        t = np.linspace(0, 2 * math.pi, 13)
        q = c.f.p(a + r * np.cos(t), z + r * np.sin(t), .05)
        m.barras(q[:-1], q[1:], .11, "c_estuco", "#b4b0a4")
        for s in (-1, 1):
            m.barras(c.f.p([a], z - r, .06), c.f.p([a + s * .22], z - r - .5, .06), .07, "c_estuco", "#b4b0a4")
    with m.en(1, 2):
        m.plano(c.f, a - r * .7, a + r * .7, z - r * .7, z + r * .7, .03, "c_pintura", "#c9c8c0")


def casa_707(pz):
    """707 Stockton (1923), 46 apartamentos."""
    m = pz.malla("stockton_707")
    GRIS, BANDA, MARCO = "#cac6ba", "#bdb9ae", "#57524a"
    z_banda, z_roof = 70.05, 73.5
    for c in caras("0008933"):
        if c.L < 1.2:
            lienzo(m, c, z_roof + .5, "c_estuco", GRIS)
            continue
        calle = c.lado in "SEW" and c.L > 3
        ejes = cols_auto(c.L, 3.7 if calle else 4.2, 1.7 if calle else 1.2)
        an = 1.7 if calle else 1.2
        H = huecos_de(c, ejes, an, [(58.7, 2.15), (61.6, 2.15), (64.5, 2.15), (67.4, 2.15)])
        Hb = huecos_de(c, ejes, an, [(55.6, 2.0)], prof=.3)
        T = [Hueco(a, 70.75, 1.25, 1.85, prof=.2) for a in ejes]
        entrada = None
        if c.lado == "S" and c.L > 12:
            a = c.a(420.5)
            g = c.suelo_en(a)
            entrada = Hueco(a, g - .05, 2.0, 3.1, flecha=.5, prof=.7)
            Hb = [h for h in Hb if abs(h.a - a) > 2.0]
        lienzo(m, c, z_banda, "c_estuco", GRIS, H + Hb + ([entrada] if entrada else []), cortes=(57.7, 58.35, z_banda - .6, z_banda - .2))
        pano(m, c.f, 0, c.L, z_banda, z_roof + .5, T, "c_estuco", BANDA)
        for h in H + Hb:
            vent(m, c.f, h, "abatible" if h.w > 1.5 else "guillotina", color=MARCO, paneles=(1, 3))
            m.alfeizar(c.f, h, "c_estuco", "#cbc8bf")
            if m.azar.random() < .45:
                chorreton(m, c.f, h.a, h.w, h.b - .1, .9, "c_estuco", GRIS, .2)
        for h in T:
            vent(m, c.f, h, "guillotina", color=MARCO, paneles=(2, 1))
            with m.en(0):
                m.recercado(c.f, h, .1, .04, LISO, "c_pintura", "#dcd9cf")
        if calle and ejes:
            for x in [(p + q) / 2 for p, q in zip(ejes[:-1], ejes[1:])] + [ejes[0] / 2, c.L - ejes[0] / 2]:
                if x > .7 and x < c.L - .7:
                    corona(m, c, x, 71.85, .5)
        if entrada:
            m.puerta(c.f, entrada, 2, "#2e2a26", "c_madera", color_marco="#2a2622")
            m.recercado(c.f, entrada, .3, .1, ARQUITRABE, "c_estuco", "#cbc8bf")
            m.escalones(c.f, entrada.a - 1.1, entrada.a + 1.1, c.suelo_en(entrada.a) - .4, entrada.b + .12, .3, "c_granito", "#7d786e")
        m.moldura(c.f, 0, c.L, z_banda - .15, IMPOSTA, .22, .3, "c_estuco", "#d4d1c8")
        if calle:
            m.moldura(c.f, 0, c.L, 58.0, IMPOSTA, .18, .3, "c_estuco", "#c4c2ba")
        m.cornisa(c.f, 0, c.L, z_roof - .15, CORNISA, 1.0 if calle else .35, .8, "c_pintura_vieja", "#4a433c")
        if calle:
            with m.en(0):
                m.mensulas(c.f, 0, c.L, z_roof - .12, .72, .75, .55, "c_pintura_vieja", "#3d3732", ancho=.16)
        zocalo(m, c, "c_granito", "#6f6c66", .5, .08)
        suciedad(m, c, 1.8, .3)
        if c.L > 10 and calle:
            m.bajante(c.f, .35, c.suelo_en(.35), z_roof - .8, color="#77746b")
            contador(m, c, .9)
    azotea(m, huella("0008933"), z_roof + .2, "#64605a")
    bloque(m, 417, 424, 27, 34, z_roof, 76.7, "c_estuco_viejo", "#a09c92")
    tubo(m, 415, 22, z_roof + .2, 1.1)


def obra(pz):
    """901-945 Sacramento: el catastro la da terminada en 1982; en 1980, estructura de hormigón. Sin foto: lo mínimo, sin grúa."""
    m = pz.malla("obra_sacramento")
    f = CAL(50.0)
    zs = [58.0, 61.1, 64.2, 67.3, 70.4]
    for s in (371.6, 376.0, 380.4, 384.8, 389.2):
        for t in (50.6, 58.0, 66.0, 74.0, 82.0, 90.0, 97.0):
            alto = zs[-1] + (.9 if t < 74 else -3.0)
            m.caja(f, s - .25, s + .25, suelo(s, t) - 1.0, alto, -(t - 50) - .25, -(t - 50) + .25, "c_hormigon", "#8f8b82", sin=("abajo",))
    for i, z in enumerate(zs):
        t1 = 98.0 if i < 3 else 73.0
        m.caja(f, 371.0, 390.0, z - .28, z, -(t1 - 50), -.2, "c_hormigon", "#9b978d", sin=())
        with m.en(0):
            x = np.arange(371.2, 390.0, 2.1)
            m.barras(f.p(x, z, -.3), f.p(x, z + 1.05, -.3), .06, "c_madera", "#8a7350")
            m.barras(f.p(371.2, z + 1.0, -.3), f.p(389.8, z + 1.0, -.3), .08, "c_madera", "#9a825a")
    # armaduras que asoman
    with m.en(0):
        for s in (371.6, 376.0, 380.4, 384.8, 389.2):
            for d in (-.14, .14):
                m.barras([P(s + d, 50.6, zs[-1] + .9)], [P(s + d * 1.5, 50.6, zs[-1] + 1.8)], .03, "c_hierro", "#6a4030")


def casa_105(pz):
    """105 Miles Street como se ve en sfmemory.org sfm005-01299 (octubre de 1974): casa blanca de dos plantas con zócalo
    negro, seis ventanitas en banda, cornisa oscura con canes y portal con reja; al lado, muro rosado y verja de Miles."""
    m = pz.malla("miles_105")
    BLANCO, NEGRO, OSCURO = "#e8e4da", "#2a2a2c", "#33302e"
    z_roof = 76.6
    for c in caras("0005269"):
        if c.L < 1.2:
            lienzo(m, c, z_roof + .4, "c_estuco", BLANCO)
            continue
        sur = c.lado == "S"
        if sur:
            g_alto = max(c.suelo_en(0), c.suelo_en(c.L))
            z_banda = 73.0
            banda = [Hueco(c.L * .5 + (k - 2.5) * 1.05, z_banda, .72, 1.05, prof=.16) for k in range(6)]
            a = c.a(339.6)
            g = min(c.suelo_en(a - 1.2), c.suelo_en(a + 1.2))
            portal = Hueco(a, g - .05, 2.4, 71.6 - g, prof=.85)
            a2 = c.a(331.3)
            g2 = min(c.suelo_en(a2 - .6), c.suelo_en(a2 + .6))
            puerta = Hueco(a2, g2 - .05, 1.15, 2.6, prof=.3)
            H = banda + [portal, puerta]
            lienzo(m, c, z_roof + .4, "c_estuco", BLANCO, H)
            for h in banda:
                vent(m, c.f, h, "guillotina", color=OSCURO)
                with m.en(0):
                    m.recercado(c.f, h, .07, .04, LISO, "c_pintura", OSCURO)
            with m.en(0, 1):
                m.caja(c.f, banda[0].a - .6, banda[-1].a + .6, z_banda - .14, z_banda, 0, .12, "c_pintura", OSCURO, bisel=.012)
            # zócalo negro hasta 3 m
            pano(m, c.f, 0, c.L, min(c.suelos()) - .4, min(c.suelos()) + 3.0, [portal, puerta], "c_pintura_vieja", NEGRO, c=.035)
            m.plano(c.f, portal.a - 1.2, portal.a + 1.2, portal.b, portal.b + portal.h, -.85, "c_negro")
            with m.en(0, 1):
                m.verja(c.f, portal.a - 1.18, portal.a + 1.18, portal.b + .05, portal.h - .25, .14, .022, color="#161616", c=-.08, puntas=False, travesanos=(.05, .55, .97))
            m.puerta(c.f, puerta, 1, "#22211f", "c_madera", montante=.4, color_marco="#22211f")
            m.escalones(c.f, puerta.a - .7, puerta.a + .7, c.suelo_en(puerta.a) - .4, puerta.b + .12, .3, "c_granito", "#77736c")
        else:
            ejes = cols_auto(c.L, 3.3 if c.lado == "W" else 4.2, 1.0)
            H = huecos_de(c, ejes, 1.0, [(70.4, 1.7), (73.4, 1.7)])
            lienzo(m, c, z_roof + .4, "c_estuco", BLANCO, H)
            ventanas(m, c, H, OSCURO, piedra="#b9b4a8", muro_slot="c_estuco", muro_color=BLANCO)
            zocalo(m, c, "c_pintura_vieja", NEGRO, .7, .04)
        if sur or (c.lado == "W" and c.L > 8):
            m.cornisa(c.f, 0, c.L, z_roof - .15, CORNISA, .55, .55, "c_pintura_vieja", OSCURO)
            with m.en(0):
                m.mensulas(c.f, 0, c.L, z_roof - .12, .62, .42, .34, "c_pintura_vieja", OSCURO, ancho=.11)
        else:
            m.cornisa(c.f, 0, c.L, z_roof + .1, ALBARDILLA, .15, .25, "c_pintura_vieja", OSCURO)
        suciedad(m, c, 1.8, .28)
        if c.L > 8:
            contador(m, c, c.L - .6)
            m.bajante(c.f, .3, c.suelo_en(.3), z_roof - .5, color="#8a867c")
    azotea(m, huella("0005269"), z_roof, "#6a645b")
    bloque(m, 334.5, 337.5, 30, 33, z_roof, z_roof + 1.5, "c_estuco_viejo", "#948d80")
    # verja de Miles Street sobre murete rosado
    ROSA = "#c59d94"
    for s0, s1 in ((321.3, 322.9), (325.7, 327.55)):
        f = CAL(14.6)
        g0, g1 = suelo(s0, 14.6), suelo(s1, 14.6)
        m.cuad([f.p([s0, s1, s1, s0], [g0 - .5, g1 - .5, g1 + .8, g0 + .8], .12)], "c_estuco", ROSA, marco=f)
        m.cuad([f.p([s1, s0, s0, s1], [g1 - .5, g0 - .5, g0 + .8, g1 + .8], -.12)], "c_estuco", ROSA, marco=f)
        m.cuad([f.p([s0, s1, s1, s0], [g0 + .8, g1 + .8, g1 + .8, g0 + .8], [.12, .12, -.12, -.12])], "c_estuco", ROSA, marco=f)
    f = CAL(14.6)
    with m.en(0, 1):
        m.verja(f, 321.35, 327.5, suelo(324.4, 14.6) + .25, 1.75, .13, .02, color="#1f2020", postes=1.5, travesanos=(.08, .9))
    with m.en(2):
        m.verja(f, 321.35, 327.5, suelo(324.4, 14.6) + .25, 1.75, .13, .02, color="#1f2020", travesanos=(.9,))


def construir(pz):
    casa_105(pz)
    casa_842(pz)
    casa_840(pz)
    casa_814(pz)
    casa_707(pz)
    bloque_liso(pz, "joice_120", "0032203", 69.1, "c_estuco_viejo", "#c3bdb0", [(59.6, 1.6), (62.7, 1.6), (65.8, 1.6)], paso=3.4, marco="#8a8880", cornisa=(.15, .25), peto=.5)
    obra(pz)
