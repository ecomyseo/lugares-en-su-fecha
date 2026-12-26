# Segunda tanda de Hanover (v3). Lo ejecuta gen.py en su mismo espacio de nombres, antes de guardar.
# Con foto de cerca: Modern Pastry, 239-251 (Caffè Roma), 225, 215-221 con Mother Anna's y el lado par al sur de Richmond.
# Sin foto de cerca: lado par Richmond-Prince y Prince-Fleet (huella y alto del láser; color y ritmo, de las aéreas en color de 1975: supuesto).

# ------------------------------------------------------------ rótulos
rotulo("modern", 300, 260, "#1f6b45", [("", "arialbd.ttf", "#000000", .1, .5)])
_x, _y = ROTULOS["modern"][:2]
_d = ImageDraw.Draw(atlas)
_d.ellipse([_x + 8, _y + 8, _x + 292, _y + 150], fill="#b02a5c", outline="#f2eee2", width=6)
_d.text((_x + 150, _y + 78), "modern", font=fuente("georgiaz.ttf", 66), fill="#f7f3ea", anchor="mm")
_d.text((_x + 150, _y + 205), "PASTRY", font=fuente("arialbd.ttf", 62), fill="#f7f3ea", anchor="mm")
rotulo("modern_b", 600, 90, "#1f6b45", [("MODERN PASTRY SHOP", "georgiab.ttf", "#f2eee2", .55, .5)])
rotulo("barber_intl", 620, 80, "#e9e6da", [("INTERNATIONAL BARBER SHOP STYLIST", "impact.ttf", "#1a1a1a", .6, .5)])
rotulo("razor", 220, 90, "#e9e6da", [("RAZOR CUT", "impact.ttf", "#1a1a1a", .5, .5)])
rotulo("styling", 220, 90, "#e9e6da", [("HAIR STYLING", "impact.ttf", "#1a1a1a", .5, .5)])
rotulo("roma", 1200, 130, "#201a1a", [("Caffé Roma  ·  Italian Pastry", "georgiaz.ttf", "#e3b98a", .66, .5)])
rotulo("roma_faldon", 620, 60, "#1f2b24", [("Caffé Roma Inc.", "georgiaz.ttf", "#e8e2d2", .74, .5)])
rotulo("nobile", 520, 130, "#eeebe0", [("Nobile INSURANCE", "georgiai.ttf", "#1d1d1d", .55, .5)])
rotulo("nobile_b", 230, 180, "#eeebe0", [("Nobile", "segoesc.ttf", "#1d1d1d", .34, .33), ("INSURANCE", "georgia.ttf", "#1d1d1d", .2, .74)])
rotulo("travel", 640, 300, "#efe8d2", [("", "arialbd.ttf", "#000000", .1, .5)])
_x, _y = ROTULOS["travel"][:2]
_d = ImageDraw.Draw(atlas)
for _t, _px, _py in (("BOSTON", 70, 62), ("TRAVEL", 220, 152), ("AGENCY", 320, 244)):
    _d.text((_x + _px, _y + _py), _t[0], font=fuente("georgiaz.ttf", 88), fill="#4f7288", anchor="lm")
    _d.text((_x + _px + 72, _y + _py + 8), _t[1:], font=fuente("ariblk.ttf", 46), fill="#4f7288", anchor="lm")
rotulo("anna", 900, 140, "#eee9d8", [("Mother Anna's  RESTAURANT", "georgiaz.ttf", "#a8332a", .6, .5)])
rotulo("anna_b", 240, 300, "#eee9d8", [("Mother", "georgiaz.ttf", "#a8332a", .2, .18), ("Anna's", "georgiaz.ttf", "#a8332a", .2, .43), ("RESTAURANT", "arialbd.ttf", "#a8332a", .1, .68), ("BEER  WINE", "arialbd.ttf", "#a8332a", .08, .86)])
rotulo("musicco", 560, 100, "#9a5a48", [("MUSIC CO.", "arialbd.ttf", "#cfd2cc", .8, .5)])
rotulo("bank260", 420, 110, "#23262a", [("BANK OF BOSTON", "arialbd.ttf", "#e8e4d8", .34, .34), ("260", "georgiab.ttf", "#c9a648", .46, .74)])
rotulo("italiano", 260, 260, "#e9e4d4", [("ITALIAN", "arialbd.ttf", "#2c6b3a", .14, .36), ("RESTAURANT", "arialbd.ttf", "#a8332a", .12, .62)])
atlas.save(AQUI / "tex/hanover_rotulos.png")

CLARO = "#cfc6b2"


def toldo_rayas(m, F, a0, a1, b, vuelo=1.0, caida=.75, colores=("#a93a2e", "#e8e2d0", "#2f5a3a")):
    n = max(3, int((a1 - a0) / .28))
    w = (a1 - a0) / n
    for i in range(n):
        x0, x1 = a0 + i * w, a0 + (i + 1) * w
        Q = F.p([x0, x1, x1, x0], [b - caida, b - caida, b, b], [vuelo, vuelo, .02, .02])
        m.cuad([Q, Q[::-1]], "c_lona", colores[i % 3], marco=F)
    Q = F.p([a0, a1, a1, a0], [b - caida - .28] * 2 + [b - caida] * 2, vuelo)
    m.cuad([Q, Q[::-1]], "c_lona", "#1f2b24", marco=F)


def cerrada(m, F, L, alto, color, slot=LAD, fondo=2.5):
    """Vueltas en los dos extremos de la fachada, a dos caras, para que no se vea por ninguna rendija."""
    for a in (.01, L - .01):
        Q = F.p([a] * 4, [-1.5, -1.5, alto, alto], [0, -fondo, -fondo, 0])
        m.cuad([Q, Q[::-1]], slot, color, marco=F)


def casa(nombre, ids, p0, p1, color, plantas, n, *, huella=None, alto=None, mans=None, arco=False, marco="#ddd8ca", piedra="#c3b9a6", bajo="#3f3b36", cornisa="ladrillo", esc=None, aires=1, tienda=True,
         toldo=None, piso0=3.9, buh="#4f5f55", genero_=True, slot_muro=None):
    """Casa de ladrillo sobre tienda. Devuelve (malla, marco, largo, cota de cornisa)."""
    m = pz.malla(nombre)
    F, L = frente(p0, p1)
    total = alto if alto else max(ED[i]["alto"] for i in ids)
    corn = total - (3.2 if mans else .9)
    pisos = plantas - 1 - (1 if mans else 0) if plantas > 1 else 0
    # Una planta baja no lleva ventanas encima de la cornisa (298 y 358 Hanover).
    pisos = max(0, pisos)
    paso = (corn - piso0 - .35) / pisos if pisos else 0
    cols = [L * (i + .5) / n for i in range(n)]
    ancho = min(1.05, L / n * .55)
    hs = [Hueco(a, piso0 + paso * j + .62, ancho, min(2.25, paso - 1.1), flecha=.13 if arco else 0.0, prof=.13) for j in range(pisos) for a in cols]
    m.muro(F, 0, L, piso0, corn + .3, hs, slot_muro or LAD, color)
    for h in hs:
        m.ventana(F, h, "guillotina", marco, marco=.065, cortina=(str(az.choice(["lamas", "estor", "visillo", "nada"])), float(az.uniform(.2, .9))))
        m.alfeizar(F, h, PIEDRA, piedra)
        if arco:
            with m.en(0, 1):
                q = h.arco(10)
                m.cuad(np.stack([F.p(q[:-1, 0], q[:-1, 1], .035), F.p(q[1:, 0], q[1:, 1], .035), F.p(q[1:, 0], q[1:, 1] + .23, .035), F.p(q[:-1, 0], q[:-1, 1] + .23, .035)], 1), LAD, varia(color, .14, az), marco=F)
        else:
            m.dintel(F, h, .24, PIEDRA, piedra)
    for h in [hs[int(k)] for k in az.choice(len(hs), min(aires, len(hs)), replace=False)]:
        aire(m, F, h.a, h.b, -.05)
    if cornisa == "ladrillo":
        cornisa_ladrillo(m, F, 0, L, corn - .75, color)
    else:
        m.cornisa(F, 0, L, corn - .25, CORNISA, .4, .55, PINT, cornisa, mensula=.55)
    if mans:
        mansarda(m, F, 0, L, corn + .3, total, 1.1, mans)
        nb = n
        for i in range(nb):
            lucarna(m, F.mueve(0, 0, -.08), L * (i + .5) / nb, corn + .55, min(.95, L / nb * .5), 1.95, color=buh, punta=False)
    if esc is not None:
        for j in range(pisos):
            m.escalera_incendios(F, cols[esc] - .8, cols[min(esc + 1, n - 1)] + .8, [piso0 + paso * j + .3], vuelo=.85, color="#232426", suelta=False)
    if tienda:
        puerta = [(L - .75, .85)] if L > 3 else []
        bajo_tienda(m, F, 0, L, piso0, bajo, puertas=puerta, pilar=.15, con_genero=genero_)
        if toldo:
            m.toldo(F, .2, L - (1.4 if L > 3 else .2), 3.1, .9, .55, .25, color=toldo)
    else:
        m.muro(F, 0, L, -1.5, piso0, [], LAD, color)
    m.bajante(F, L - .07, 0, corn, color="#5f5a52")
    cerrada(m, F, L, corn, color)
    resto(m, huella or ids, F, corn + .3, color, pisos, piso0=piso0)
    chimeneas(m, F, [(min(.7, L / 2), -4.0)], total - .2, color)
    return m, F, L, corn


# ============================================================ impar al sur de Richmond

def casa_257():
    """Modern Pastry (8w331099m, ca. 1990)."""
    m, F, L, corn = casa("n255_257", [1380, 1374, 1375, 1376, 1377, 1368], (-17.5, -588.4), (-24.7, -598.2), "#8d5443", 5, 4, alto=16.7, mans="#4a5058", bajo="#24503a", aires=2, huella=[1375])
    cartel(m, F, "modern_b", .4, L - 1.4, 3.05, 3.75, .14)
    bandera(m, F, "modern", L * .35, 4.1, 5.6, 1.5, .25)


def casa_249():
    """Barbería internacional (2z113d17d, 1975)."""
    m, F, L, corn = casa("n249_251", [1372], (-24.7, -598.2), (-27.3, -601.6), "#93503c", 5, 2, alto=15.0, bajo="#e2ded2", marco="#55634f", piedra="#cfc5ae", aires=0)
    cartel(m, F, "barber_intl", .05, L - .05, 3.3, 3.85, .12)
    cartel(m, F, "razor", .2, L * .42, 2.5, 2.95, -.1)
    cartel(m, F, "styling", L * .5, L - .25, 2.5, 2.95, -.1)


def casa_245():
    """Caffè Roma y Nobile Insurance: cuatro huecos, mansarda verde y arcos (2z113d17d, 1975)."""
    m, F, L, corn = casa("n245_247", [1371], (-27.3, -601.6), (-32.3, -609.2), "#97513c", 4, 4, alto=14.6, mans="#1d171b", arco=True, bajo="#2a2220", genero_=False, aires=1, piedra="#a8705a", marco="#d8d2bc", cornisa="ladrillo")
    cartel(m, F, "nobile", .1, L * .34, 3.15, 3.9, .14)
    cartel(m, F, "roma", L * .35, L - .02, 3.1, 3.92, .15)
    toldo_rayas(m, F, L * .37, L - .05, 3.05)
    cartel(m, F, "roma_faldon", L * .4, L - .3, 2.04, 2.3, 1.012, grueso=0)
    bandera(m, F, "nobile_b", L * .12, 4.0, 4.9, 1.1, .2)


def casa_239():
    """La mitad baja de Caffè Roma: una planta sobre la tienda y dos huecos en arco (2z113d17d, 1975)."""
    m, F, L, corn = casa("n239_243", [1370], (-32.3, -609.2), (-34.6, -612.2), "#9a5340", 2, 2, alto=7.9, arco=True, bajo="#2a2220", genero_=False, aires=0, cornisa="#3c3a36")
    cartel(m, F, "roma", .02, L - .05, 3.1, 3.92, .14)
    toldo_rayas(m, F, .05, L - .1, 3.05)


def casa_229():
    casa("n229_237", [1367], (-35.4, -613.8), (-46.4, -629.8), "#8a4c3c", 4, 8, alto=12.5, bajo="#54504a", cornisa="#b8b0a0", aires=3)


def casa_225():
    """Boston Travel Agency, la casa estrecha (wm11f7797, 1975)."""
    m = pz.malla("n225")
    F, L = frente((-46.4, -629.8), (-49.5, -633.7))
    col, crema, oscuro = "#8c4b3b", "#cbb582", "#4c2f2c"
    triples = [(4.95, 2.45, True), (8.45, 2.3, False)]
    hs = []
    for b, h, fr in triples:
        for x, w in ((-1.12, .62), (0, 1.15), (1.12, .62)):
            hs.append(Hueco(L / 2 + x, b, w, h, prof=.14))
    alto3 = [Hueco(L / 2 + x, 12.2, w, 1.85, prof=.14) for x, w in ((-1.33, .9), (0, 1.3), (1.33, .9))]
    m.muro(F, 0, L, 4.0, 16.0, hs + alto3, LAD, col)
    for h in hs + alto3:
        m.ventana(F, h, "guillotina", "#d9c99a", paneles=(2, 1) if h.w > 1 else (1, 1), marco=.07, cortina=("lamas", .9))
    for b, h, fr in triples:
        m.caja(F, L / 2 - 1.55, L / 2 + 1.55, b - .2, b, 0, .14, PINT, crema)
        for x in (-1.5, -.66, .66, 1.5):
            m.caja(F, L / 2 + x - .08, L / 2 + x + .08, b, b + h + .2, 0, .08, PINT, crema)
        m.cornisa(F, L / 2 - 1.6, L / 2 + 1.6, b + h + .14, CORNISA, .25, .28, PINT, crema, vueltas=(1, 1))
        if fr:
            m.fronton(F, L / 2 - .75, L / 2 + .75, b + h + .42, .42, PINT, crema, vuelo=.2)
    m.verja(F, L / 2 - .65, L / 2 + .65, 8.45, .55, color="#232426", c=.28)
    for h in alto3:
        m.alfeizar(F, h, PIEDRA, oscuro, vuelo=.12, alto=.14)
        x0, x1, y = h.a - h.w / 2 - .12, h.a + h.w / 2 + .12, 14.55
        m.caja(F, x0, x1, y, y + .2, 0, .1, PIEDRA, oscuro)
        for x in (x0 + .08, x1 - .08):
            m.caja(F, x - .09, x + .09, 14.0, y, 0, .09, PIEDRA, oscuro)
        m.caja(F, h.a - .2, h.a + .2, y + .18, y + .46, 0, .14, PIEDRA, oscuro, bisel=.08)
    aire(m, F, alto3[2].a, 12.2, -.05)
    m.caja(F, -.02, L + .02, 15.95, 16.2, -.35, .12, PINT, "#d6c9a4", sin=())
    m.muro(F, 0, L, -1.5, 4.0, [Hueco(L * .3, .1, 1.3, 2.3, prof=.2), Hueco(L * .76, .1, .9, 2.4, prof=.3)], PINT, "#e6dfc8")
    m.escaparate(F, Hueco(L * .3, .1, 1.3, 2.3, prof=.2), "#3b4a55")
    m.puerta(F, Hueco(L * .76, .1, .9, 2.4, prof=.3), 1, "#4a3a2c")
    cartel(m, F, "travel", .02, L - .02, 2.55, 4.0, .1, grueso=.08, marco="#e6dfc8")
    m.caja(F, L - .42, L - .2, 4.3, 7.3, .1, .75, PINT, "#a8332a")
    m.escalera_incendios(F, L - .05, L + 1.5, [5.0, 8.4, 11.8], vuelo=.7, color="#232426", suelta=True, c=-1.2)
    m.bajante(F, .12, 0, 15.6, color="#5c3a30")
    cerrada(m, F, L, 16.0, col, fondo=5)
    resto(m, [1411], F, 16.1, col, 4, piso0=4.0)


def casa_221():
    """215-221: el bloque alto de ladrillo tostado con mirador verde y, delante, Mother Anna's (1c18kx93h, 1975; vista desde la Custom House)."""
    m = pz.malla("n215_221")
    col, verde = "#a57a58", "#4a6250"
    F, L = frente((-51.4, -636.3), (-67.7, -656.6))
    S, Ls = frente((-67.7, -656.6), (-53.1, -667.2))
    corn = 23.6
    for G, largo, n in ((F, L, 9), (S, Ls, 6)):
        cols = [largo * (i + .5) / n for i in range(n)]
        hs = [Hueco(a, 5.6 + 3.55 * j, 1.0, 2.15, prof=.13) for j in range(5) for a in cols]
        m.muro(G, 0, largo, 4.4, corn + .4, hs, "c_ladrillo_crema", col)
        for h in hs:
            m.ventana(G, h, "guillotina", "#5a6b58", marco=.07)
            m.alfeizar(G, h, PIEDRA, "#8a6a50")
            m.dintel(G, h, .24, "c_ladrillo_crema", "#8e6146")
        m.cornisa(G, 0, largo, 4.4, IMPOSTA, .3, .55, PINT, verde)
        m.cornisa(G, 0, largo, corn - .2, CORNISA, .5, .7, PINT, verde, mensula=.6)
    bajo_tienda(m, F, 0, L, 4.4, "#46584a", puertas=[(L * .5, 1.2)], con_genero=True)
    m.muro(S, 0, Ls, -1.5, 4.4, [], "c_ladrillo_crema", col)
    m.escalera_incendios(S, Ls * .3, Ls * .92, [5.3 + 3.55 * j for j in range(5)], vuelo=1.0, color="#1b1c1e", suelta=False)
    # mirador verde de la esquina
    caras, planta = S.mirador(S, .2, 2.9, .65) if False else m.mirador(S, .25, 2.95, .65)
    for G, w in caras:
        hs = [Hueco(w / 2, 5.6 + 3.55 * j, w * .72, 2.15, prof=.06) for j in range(5)]
        m.muro(G, 0, w, 4.5, corn - .2, hs, PINT, verde, orla=0)
        for h in hs:
            m.ventana(G, h, "guillotina", "#c9c8b8", marco=.05)
    m.tapa(S, planta, corn - .2, PINT, verde)
    m.tapa(S, planta, 4.5, PINT, verde, abajo=True)
    # el restaurante de una planta
    R0 = S.mueve(0, 0, 3.6)
    R0.o[2] = float(cota(*R0.p(7.0, 0, .6)[:2]))
    vanos = [Hueco(5.0 + 1.55 * i, 1.55, .9, 1.45, flecha=.4, prof=.3) for i in range(5)]
    puerta = Hueco(1.9, .1, 1.1, 3.0, flecha=.4, prof=.3)
    m.muro(R0, 0, 13.0, -2.5, 4.0, vanos + [puerta], LAD, "#6e3226")
    for h in vanos:
        m.ventana(R0, h, "fija", "#3a2a24", marco=.05)
    m.puerta(R0, puerta, 1, "#7c2a22")
    for a in (0.0, 13.0):
        Q = R0.p([a] * 4, [-1.5, -1.5, 4.0, 4.0], [0, -3.6, -3.6, 0])
        m.cuad([Q, Q[::-1]], LAD, "#6e3226", marco=R0)
    m.cuad([R0.p([0, 13, 13, 0], [4.0, 4.0, 4.5, 4.5], [.1, .1, -3.6, -3.6])], PIZ, "#56403a", marco=R0)
    T = R0.p([0, 3.4, 0], [4.0, 4.0, 5.5], 0.02)                    # hastial de la entrada
    m.tri([T, T[::-1]], LAD, "#6e3226", marco=R0)
    m.barras(R0.p(-.1, 5.6, .08), R0.p(3.5, 4.05, .08), .2, "c_piedra", "#b9ad97")
    m.caja(R0, 3.3, 3.95, 0, 4.6, -.1, .18, LAD, "#6e3226")
    m.caja(R0, 3.24, 4.01, 4.6, 4.76, -.16, .24, "c_piedra", "#b9ad97", sin=())
    m.caja(R0, 3.95, 13.05, -2.5, .95, -.05, .14, "c_hormigon", "#a7a299")
    m.verja(R0, 3.5, 6.0, 0, 2.1, paso=.2, barra=.02, color="#c9c9c4", c=.9, puntas=False, postes=1.2)
    m.bajante(R0, 10.4, .9, 3.9, color="#8c3a2e", c=.02)
    cartel(m, R0, "anna", 3.9, 12.6, 4.1, 5.75, .12)
    bandera(m, R0, "anna_b", .5, 3.4, 5.0, 1.2, .2)
    cerrada(m, F, L, corn, col, "c_ladrillo_crema")
    resto(m, [1410], F, corn + .4, col, 5, piso0=4.4, slot="c_ladrillo_crema")
    chimeneas(m, F, [(2.0, -6), (L - 2, -6)], 24.6, col)


# ============================================================ par al sur de Richmond (mw233x59t, ca. 1988-1993)

def casa_248():
    """Music Co.: dos plantas de ladrillo con ventanales corridos."""
    m = pz.malla("n248_252")
    F, L = frente((-32.1, -575.8), (-25.0, -566.7))
    col = "#94584a"
    hs = [Hueco(L * t, 4.7, L * .34, 1.8, prof=.12) for t in (.27, .73)]
    m.muro(F, 0, L, 3.8, 8.6, hs, LAD, col)
    for h in hs:
        m.ventana(F, h, "fija", "#c9ccc6", cuerpos=(1, 1, 1, 1), marco=.06)
        m.alfeizar(F, h, PIEDRA, CLARO)
    m.caja(F, 0, L, 8.45, 8.7, -.3, .08, "c_hormigon", "#8d857a", sin=())
    cartel(m, F, "musicco", L * .2, L * .8, 3.95, 4.55, .08, grueso=0)
    bajo_tienda(m, F, 0, L, 3.8, "#35383a", puertas=[(L * .62, 1.0)], pilar=.15)
    m.caja(F, .1, L - .1, 3.15, 3.35, 0, .8, PINT, "#2b2d2e", sin=())
    cerrada(m, F, L, 8.5, col)
    resto(m, [1292], F, 8.6, col, 1, piso0=3.8)


def casa_260():
    """El banco de piedra del n.º 260."""
    m = pz.malla("n256_262")
    F, L = frente((-25.0, -566.7), (-12.6, -550.7))
    piedra = "#cdc6b6"
    puerta = Hueco(1.6, .1, 1.5, 4.2, flecha=.75, prof=.5)
    huecos = [Hueco(a, .5, 3.6, 7.0, prof=.45) for a in (6.3, 11.0, 15.7)]
    alto = [Hueco(L * (i + .5) / 6, 10.2 + 3.4 * j, 1.25, 2.3, prof=.25) for j in range(2) for i in range(6)]
    m.muro(F, 0, L, -1.5, 18.2, [puerta] + huecos + alto, "c_piedra", piedra)
    with m.en(0):
        for b in np.arange(.4, 8.2, .48):
            for x0, x1 in ((0, .7), (2.5, 4.4)):
                m.caja(F, x0, x1, b, b + .03, 0, .012, "c_piedra", "#a39d8f")
    m.puerta(F, puerta, 2, "#33302c", montante=1.0)
    for h in huecos:
        x0, x1 = h.a - h.w / 2, h.a + h.w / 2
        m.plano(F, x0, x1, h.b, h.b + h.h, -h.prof, PINT, "#24262a")
        for x in (x0 + .06, h.a, x1 - .06):
            m.caja(F, x - .06, x + .06, h.b, h.b + h.h, -h.prof, -h.prof + .14, PINT, "#3a3d40")
        for y in (h.b + .06, 3.9, 4.5, h.b + h.h - .06):
            m.caja(F, x0, x1, y - .07, y + .07, -h.prof, -h.prof + .14, PINT, "#3a3d40")
        with m.en(0, 1):
            for x in np.arange(x0 + .2, x1 - .1, .3):
                m.caja(F, x - .022, x + .022, 4.55, h.b + h.h - .1, -.3, -.26, "c_bronce", "#c9a44c")
            for y in np.arange(4.75, h.b + h.h - .15, .34):
                m.caja(F, x0 + .1, x1 - .1, y - .02, y + .02, -.3, -.26, "c_bronce", "#c9a44c")
    for h in alto:
        m.ventana(F, h, "guillotina", "#d8d5ca", marco=.08)
        m.alfeizar(F, h, "c_piedra", piedra)
    for x in (.15, L / 3, 2 * L / 3, L - .15):
        m.pilastra(F, x - .3, x + .3, 9.6, 16.8, .14, "c_piedra", piedra)
    m.cornisa(F, 0, L, 8.4, CORNISA, .55, .9, "c_piedra", "#c4bdac", dentellon=.2)
    m.cornisa(F, 0, L, 17.0, CORNISA, .6, .8, "c_piedra", "#c4bdac", mensula=.6)
    cartel(m, F, "bank260", 9.9, 12.1, 3.7, 4.3, -.3)
    cerrada(m, F, L, 18.0, piedra, "c_piedra")
    resto(m, [1297], F, 18.2, "#b8b0a0", 4, piso0=4.5, slot="c_piedra")


def casa_240():
    """La casa blanca del restaurante italiano (letrero redondo)."""
    m = pz.malla("n240_242")
    F, L = frente((-41.4, -589.4), (-37.7, -583.9))
    col = "#d2cbbb"
    hs = [Hueco(L / 2, 4.6 + 3.0 * j, L - 1.2, 1.7, prof=.12) for j in range(3)]
    m.muro(F, 0, L, 3.8, 14.0, hs, "c_ladrillo_crema", col)
    for h in hs:
        m.ventana(F, h, "fija", "#e4e0d2", cuerpos=(1, 1.4, 1), marco=.07)
        m.alfeizar(F, h, PIEDRA, "#d8d2c2")
    bajo_tienda(m, F, 0, L, 3.8, "#e8e3d4", puertas=[(L * .75, 1.0)], pilar=.15)
    m.caja(F, .1, L - .1, 3.0, 3.45, 0, .9, PINT, "#35403a", sin=())
    bandera(m, F, "italiano", L * .3, 4.1, 5.3, 1.2, .25)
    cerrada(m, F, L, 14.0, col, "c_ladrillo_crema")
    resto(m, [1291], F, 14.0, "#9a6a54", 3, piso0=3.8)
    with m.en(0, 1):                                                 # patio de al lado (244): verja y mástil con bandera
        Y, Ly = frente((-37.7, -583.8), (-32.1, -575.8))
        m.verja(Y, 0, Ly, 0, 1.6, color="#232426")
        m.barras(Y.p(Ly * .5, 0, -.8), Y.p(Ly * .5, 9.5, -.8), .09, "c_acero", "#d8d6d0")
        for i in range(7):
            Q = Y.p([Ly * .5, Ly * .5 + 1.3, Ly * .5 + 1.3, Ly * .5], [8.4 + i * .12] * 2 + [8.52 + i * .12] * 2, -.8)
            m.cuad([Q, Q[::-1]], "c_lona", "#a8332a" if i % 2 == 0 else "#e8e6de", marco=Y)


def par_sur():
    casa_248()
    casa_260()
    casa_240()
    casa("n234_238", [1366], (-48.5, -601.6), (-41.1, -589.7), "#8e4a38", 5, 6, alto=17.7, bajo="#d8d4c6", cornisa="#4b3a34", esc=3, aires=2)
    casa("n216_228", [1364], (-71.2, -631.2), (-53.0, -606.8), "#99604a", 5, 11, alto=17.6, bajo="#40443f", aires=5, esc=2)


# ============================================================ sin foto de cerca (supuesto)

def supuestas():
    # par, Richmond - Prince
    casa("p270", [1299, 1205, 1202], (-4.9, -540.7), (1.4, -532.8), "#8f4d3a", 4, 4, alto=13.3, bajo="#3f4a42", toldo="#2f5a3a")
    casa("p276", [1204], (1.4, -532.8), (5.2, -528.0), "#9a6450", 5, 3, alto=16.4, arco=True, bajo="#7a2f28")
    casa("p280", [1203], (5.2, -528.0), (9.3, -522.8), "#834536", 5, 3, alto=16.5, mans="#4b5054", bajo="#2c3440")
    casa("p284", [1209], (9.3, -522.8), (13.0, -518.2), "#b09a80", 5, 2, alto=16.3, cornisa="#7a6a54", bajo="#d8d0bc", aires=2)
    casa("p288", [1210], (13.0, -518.2), (16.9, -513.2), "#8a4a3a", 4, 3, alto=15.6, bajo="#54504a", toldo="#8c3028", esc=0)
    casa("p290", [1208], (19.6, -510.9), (29.1, -498.7), "#935341", 6, 6, alto=20.4, bajo="#3a3a3c", cornisa="#4f4038", esc=2, aires=4)
    casa("p298", [1211], (28.9, -498.4), (35.8, -489.6), "#a06048", 1, 4, alto=6.3, bajo="#e0dacb", cornisa="#8a8478", aires=0)
    casa("p304", [1099], (37.1, -487.9), (40.6, -483.6), "#7f4535", 5, 2, alto=17.2, bajo="#2f4a5a", arco=True)
    casa("p310", [1214], (40.6, -483.6), (46.0, -477.0), "#94543e", 4, 4, alto=16.0, bajo="#5a3a2a", toldo="#c0582a")
    # impar, Prince - Fleet
    casa("i333", [1220], (74.5, -467.9), (65.8, -479.9), "#90503c", 4, 6, alto=15.1, bajo="#e2dccb", toldo="#27406e", aires=3)
    for nombre, i, p0, p1, col, pl, n, k in (("i337", 1107, (78.7, -463.4), (75.1, -468.4), "#9b5a44", 5, 3, dict(bajo="#7a2f28")), ("i341", 1109, (81.8, -459.1), (78.7, -463.4), "#854436", 5, 2, dict(arco=True, bajo="#35443a")),
                                             ("i345", 1110, (85.7, -453.6), (81.8, -459.1), "#a46a52", 5, 3, dict(cornisa="#54463c", bajo="#d8d2c0", esc=0)), ("i349", 1111, (89.6, -448.2), (85.7, -453.6), "#8c4a38", 5, 3, dict(mans="#44494c", bajo="#3c3c40")),
                                             ("i353", 1115, (93.2, -443.2), (89.6, -448.2), "#b7a58c", 5, 2, dict(cornisa="#6f6252", bajo="#2f3a4a")), ("i357", 1116, (99.0, -435.1), (93.2, -443.2), "#90503e", 5, 4, dict(arco=True, bajo="#5c2a26", toldo="#2f5a3a", esc=1))):
        casa(nombre, [i], p0, p1, col, pl, n, alto=ED[i]["alto"], **k)
    # par, Prince - Fleet
    casa("p326", [1105], (67.9, -447.0), (71.8, -441.9), "#8f4f3d", 5, 3, alto=17.0, bajo="#3f4a42")
    casa("p328", [1106], (71.8, -441.9), (73.1, -440.2), "#a2634a", 3, 1, alto=11.7, bajo="#c9c2b0", aires=0)
    casa("p342", [969], (73.1, -440.2), (85.0, -424.3), "#96573f", 4, 7, alto=15.6, bajo="#4a4640", cornisa="#b8ad98", aires=4)


exec((AQUI / "norte.py").read_text(encoding="utf-8"))

NUEVAS = (casa_257, casa_249, casa_245, casa_239, casa_229, casa_225, casa_221, par_sur, supuestas, norte)
HECHAS_V3 = [1380, 1374, 1375, 1376, 1377, 1368, 1372, 1371, 1370, 1367, 1411, 1410, 1292, 1293, 1294, 1296, 1297, 1298, 1291, 1369, 1366, 1364, 1299, 1205, 1202, 1204, 1203, 1209, 1210, 1208, 1211, 1099, 1214,
             1220, 1107, 1109, 1110, 1111, 1115, 1116, 1105, 1106, 969] + HECHAS_NORTE
