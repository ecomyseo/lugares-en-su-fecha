"""Losa, arriates y jardineras de la aérea de 1956, escalera en chaflán de California, aceras de Pine y solar."""
from base import *  # noqa: F401,F403
from shapely.ops import substring  # noqa: F401

from arriates import arriates, cota_tierra

def aparcamiento_1981():
    """AP-S1: el aparcamiento al aire libre lleno de coches que las aéreas de 1981 y 1982 enseñan al este de la plaza
    (datos/observado1981.json). La plaza de entonces acababa ahí; el damero hasta s 671 era la ampliación posterior."""
    import json
    d = json.load(open(R + "/datos/observado1981.json", encoding="utf-8"))
    q = next(e for e in d["suelos"] if e[0] == "AP-S1")[3]
    s, t = geo.a_calle(np.array(q)[:, 0], np.array(q)[:, 1])
    # el canto norte y el este se llevan al borde de la losa: entre la lectura y el borde quedaban rendijas de menos de 2 m
    g = Polygon(np.column_stack([s, t])).union(box(653.0, -90.0, 671.7, -45.0))
    return g.intersection(LOSA_P)


def asfalto(m, g, r):
    """Asfalto del aparcamiento con sus plazas pintadas (las dos filas donde «vehiculos» deja los coches) y el bordillo que lo separa."""
    for x in np.arange(648.0, 674.0, 3.0):
        for y in np.arange(-96.0, -40.0, 3.0):
            c = g.intersection(box(x, y, x + 3.0, y + 3.0))
            if not c.is_empty:
                with m.en(0):
                    superficie(m, c, H, "c_hormigon", varia("#57565a", .06, r))
    with m.en(1, 2):
        superficie(m, g, H, "c_hormigon", "#57565a", celda=9.0)
    for s0 in (659.6, 666.5):
        for t in -48.2 - 2.55 * np.arange(18):
            raya = g.intersection(box(s0, t - .05, s0 + 4.9, t + .05))
            if not raya.is_empty:
                with m.en(0, 1):
                    superficie(m, raya, lambda a, b: H(a, b) + .006, "c_pintura", varia("#bdb9ac", .07, r))
    for _ in range(90):                                                      # manchas de aceite bajo los motores
        c = shapely.Point(r.choice((660.6, 667.6)) + r.uniform(-.5, .5), r.uniform(-90, -49)).buffer(r.uniform(.12, .42), quad_segs=2)
        if g.contains(c):
            with m.en(0):
                superficie(m, c, lambda a, b: H(a, b) + .008, "c_hormigon", varia("#38373a", .08, r))
    canto = LineString(g.exterior.coords).difference(LOSA_P.exterior.buffer(.4))
    for linea in shapely.get_parts(shapely.ops.linemerge(canto) if canto.geom_type == "MultiLineString" else canto):
        for d in np.arange(0, linea.length - .1, 1.2):
            tramo = substring(linea, d, min(d + 1.18, linea.length)).buffer(.09, cap_style=2, join_style=2)
            for q in trozos(tramo):
                q = shapely.geometry.polygon.orient(q, 1.0)
                tono = varia("#b0aa9b", .07, r)
                with m.en(0, 1):
                    superficie(m, q, lambda a, b: H(a, b) + .14, "c_hormigon", tono)
                    faja(m, list(q.exterior.coords), lambda a, b: H(a, b) - .02, lambda a, b: H(a, b) + .14, "c_hormigon", tono)


def losa(pz, o):
    m = pz.malla("losa")
    r = np.random.default_rng(12)
    paso, junta = 2.9, .012                                              # damero de Royston en dos tonos: hormigón liso claro y árido visto (TCLF)
    coches = aparcamiento_1981()
    plaza = LOSA_P.difference(coches)
    asfalto(m, max(trozos(coches), key=lambda q: q.area), r)
    x0, y0, x1, y1 = LOSA_P.bounds
    for i, a in enumerate(np.arange(x0, x1, paso)):
        for j, b in enumerate(np.arange(y0, y1, paso)):
            celda = plaza.intersection(box(a, b, a + paso, b + paso))
            if celda.is_empty:
                continue
            panel = celda.intersection(box(a + junta, b + junta, a + paso - junta, b + paso - junta))
            claro = (i + j) % 2 == 0
            with m.en(0):
                superficie(m, panel, H, "c_hormigon" if claro else "plaza_arido", varia("#bcb9b0" if claro else "#a09a8d", .05, r))
                superficie(m, celda.difference(panel), H, "c_hormigon", varia("#77736a", .04, r))
    with m.en(1, 2):
        superficie(m, plaza, H, "plaza_arido", "#aea99e", celda=9.0)
    # manchas de uso y chicles
    for _ in range(420):
        s, t = r.uniform(611, 670), r.uniform(-93, -13)
        if not plaza.contains(shapely.Point(s, t).buffer(.4)):
            continue
        k = r.uniform(.02, .06) if r.random() < .93 else r.uniform(.15, .4)
        a = np.linspace(0, 2 * np.pi, 7)[:-1]
        c = P(s, t, H(s, t) + .008)
        Q = [c + np.array([np.cos(v) * k, np.sin(v) * k, 0]) for v in a]
        with m.en(0):
            m.tri(np.array([[c, Q[n], Q[(n + 1) % 6]] for n in range(6)]), "c_hormigon", "#6f6a60" if k < .1 else "#8f897c")


def bordillo(m, p, a, r, paso=.45, trozo=1.2):
    """Bordillo de hormigón de 18 cm de ancho con el canto matado, en piezas de 1,2 m que no salen todas iguales."""
    alto = lambda s, t, d: max(H(s, t), a["med"]) + d
    ancho = {"jardinera": .14, "alta": .17}.get(a["clase"], .24)
    anillo = np.array(p.exterior.coords)[:-1]
    dentro = p.buffer(-ancho, join_style=2)
    Q = np.array(p.exterior.segmentize(paso).coords)[:-1]                    # anillo antihorario
    d = np.roll(Q, -1, 0) - Q
    n1 = np.column_stack([-d[:, 1], d[:, 0]]) / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
    n0 = np.roll(n1, 1, 0)
    # inglete en cada vértice: las piezas vecinas comparten canto y no se pisan en las curvas
    N = (n0 + n1) / np.maximum(1 + (n0 * n1).sum(1), .5)[:, None]
    recorrido, col, al = trozo, None, a["alto"]
    for i, u in enumerate(Q):
        k = (i + 1) % len(Q)
        v = Q[k]
        if recorrido >= trozo:
            recorrido, col = 0.0, varia("#b4afa1", .06, r)
        recorrido += np.linalg.norm(v - u)
        fila = lambda e, q, h: P(*(q + N[e] * h[0]), h[1](*q))
        perfil = [(0.0, lambda s, t: H(s, t) - .03), (0.0, lambda s, t: alto(s, t, al - .03)), (.025, lambda s, t: alto(s, t, al)),
                  (ancho - .025, lambda s, t: alto(s, t, al)), (ancho, lambda s, t: alto(s, t, al - .06))]
        for h0, h1 in zip(perfil[:-1], perfil[1:]):
            m.cuad([[fila(i, u, h0), fila(k, v, h0), fila(k, v, h1), fila(i, u, h1)]], "c_hormigon", col)
    return dentro


def cespedes(pz):
    """Los arriates de la aérea: césped, tierra con cubresuelos y jardineras."""
    m = pz.malla("cespedes")
    j = pz.malla("jardineras", colision="caja")
    r = np.random.default_rng(5)
    for a in arriates():
        g = a["g"]
        zt = lambda s, t, a=a: cota_tierra(a, s, t)
        malla = m if a["clase"] in ("cesped", "tierra") else j
        with malla.en(0):
            dentro = bordillo(malla, g, a, r)
        for niv, tol in ((1, .12), (2, .45)):
            with malla.en(niv):
                bordillo(malla, shapely.geometry.polygon.orient(g.simplify(tol), 1.0), a, r, paso=40, trozo=40)
        if a["clase"] == "cesped":
            verde = varia("#4d672c", .06, r)
            with m.en(0):
                superficie(m, dentro, zt, "plaza_cesped", verde, celda=1.5)
            with m.en(1, 2):
                superficie(m, dentro.simplify(.4), zt, "plaza_cesped", verde, celda=9.0)
            for _ in range(int(g.area / 25)):                                # calvas y hierba seca
                c = shapely.Point(r.uniform(*g.bounds[::2]), r.uniform(*g.bounds[1::2]))
                k = r.uniform(.25, .8)
                if dentro.contains(c.buffer(k + .1)):
                    with m.en(0):
                        superficie(m, c.buffer(k, quad_segs=2), lambda s, t: zt(s, t) + .008, "plaza_cesped", varia("#6b6a38", .1, r))
        else:
            tono = varia("#4a3d2f", .06, r)
            with malla.en(0):
                superficie(malla, dentro, zt, "c_hormigon", tono, celda=1.5)
            with malla.en(1, 2):
                superficie(malla, dentro.simplify(.3), zt, "c_hormigon", tono, celda=8.0)
            if malla is j:                                                  # agapantos y matas bajas al pie del árbol
                matas(j, dentro, a["z_tierra"], r, alto=(.2, .45) if a["clase"] == "jardinera" else (.3, .6))


def matas(m, g, z, r, densidad=26, alto=(.35, .9)):
    """Arbustos bajos hechos de hojas sueltas."""
    x0, y0, x1, y1 = g.bounds
    for s in np.arange(x0 + .4, x1, .75):
        for t in np.arange(y0 + .4, y1, .75):
            s_, t_ = s + r.uniform(-.2, .2), t + r.uniform(-.2, .2)
            if not g.contains(shapely.Point(s_, t_).buffer(.25)):
                continue
            h = r.uniform(*alto)
            c = P(s_, t_, z + h * .5)
            verde = varia(("#35502a", "#40602f", "#2c4526", "#4f6b33")[int(r.integers(4))], .1, r)
            for niv, n, hoja in ((0, int(densidad * 2.4), .085), (1, 7, .28), (2, 3, .48)):
                d = r.normal(size=(n, 3))
                d /= np.linalg.norm(d, axis=1, keepdims=True)
                p = c + d * [.45, .45, h * .55] * r.uniform(.55, 1.05, (n, 1))
                u = np.cross(d, r.normal(size=(n, 3)))
                u /= np.linalg.norm(u, axis=1, keepdims=True)
                v = np.cross(d, u)
                Q = np.stack([p - u * hoja, p - v * hoja * .45, p + u * hoja, p + v * hoja * .45], 1)
                with m.en(niv):
                    m.cuad(Q, "c_pintura", verde)
                    m.cuad(Q[:, ::-1], "c_pintura", varia(verde, .12, r))


def escalera(pz):
    """Tres tramos (6, 6 y 5 peldaños) con dos descansillos, curva; contrahuellas de unos 15,5 cm y huella de 36."""
    m = pz.malla("escalera_california")
    r = np.random.default_rng(31)
    w = EANCHO / 2
    z0 = acera(*eje_esc(0)) + .02
    alto = H(*eje_esc(ELARGO)) - z0
    n = int(round(alto / .155))
    ch, huella = alto / n, .36
    tramos = [n - 2 * (n // 3), n // 3, n // 3]
    tramos.sort(reverse=True)
    ini, d = [], 1.3
    for k in tramos:                                                        # arranque de cada peldaño a lo largo del eje
        ini += [d + i * huella for i in range(k)]
        d += k * huella + 1.55

    def cota_d(d_):
        return z0 + ch * sum(1 for x in ini if x <= d_ + 1e-6)

    lados = np.linspace(-w, w, 9)
    # rellano de arranque: de la acera (en cuesta) al primer peldaño, con faldón donde la acera queda más baja
    for a, b in zip(lados[:-1], lados[1:]):
        A, B, C, D = eje_esc(-.6, a), eje_esc(-.6, b), eje_esc(ini[0], b), eje_esc(ini[0], a)
        m.cuad([[P(*A, acera(*A) + .006), P(*D, z0), P(*C, z0), P(*B, acera(*B) + .006)]], "c_hormigon", varia("#a29e95", .05, r))
        m.cuad([[P(*A, acera(*A) - .4), P(*B, acera(*B) - .4), P(*B, acera(*B) + .006), P(*A, acera(*A) + .006)]], "c_hormigon", "#8d897f")
    cortes = [*ini, ELARGO]
    for i, (d0, d1) in enumerate(zip(cortes[:-1], cortes[1:])):
        z1 = z0 + (i + 1) * ch
        D = np.linspace(d0, d1, max(2, int((d1 - d0) / .5) + 1))
        col = varia("#aca79b", .06, r)
        for u, v in zip(D[:-1], D[1:]):                                     # pisa
            for a, b in zip(lados[::2][:-1], lados[::2][1:]):
                m.cuad([[P(*eje_esc(u, a), z1), P(*eje_esc(v, a), z1), P(*eje_esc(v, b), z1), P(*eje_esc(u, b), z1)]], "c_hormigon", varia(col, .025, r))
        for a, b in zip(lados[:-1], lados[1:]):                             # contrahuella y mamperlán
            e, o_ = eje_esc(d0, a), eje_esc(d0, b)
            m.cuad([[P(*o_, z1 - ch - .02), P(*e, z1 - ch - .02), P(*e, z1), P(*o_, z1)]], "c_hormigon", "#8b867b")
            with m.en(0):
                m.barras(P(*e, z1 - .016), P(*o_, z1 - .016), .032, "c_hormigon", varia("#cbc6b8", .05, r))
                m.cuad([[P(*o_, z1 - ch + .004), P(*e, z1 - ch + .004), P(*eje_esc(d0 + .05, a), z1 - ch + .004),
                         P(*eje_esc(d0 + .05, b), z1 - ch + .004)]], "c_hormigon", "#6d685e")

    # mejillas: la del nordeste es el pretil del muro de California que entra en curva y sujeta la plaza; la del suroeste, baja y en pendiente
    for lado in (-1, 1):
        dentro, fuera = lado * w, lado * (w + .25)
        if lado > 0:
            d_a = next(d_ for d_ in np.linspace(-.6, 8, 200) if eje_esc(d_, fuera)[1] <= -11.15)
            zt = lambda d_: max(H(*eje_esc(d_, fuera)) + .65, cota_d(d_) + 1.0)
            tope = 30.70
            zt = lambda d_, f=fuera: tope if d_ < 9 else max(H(*eje_esc(d_, f)) + .45, tope - (d_ - 9) * .09)
            D = np.linspace(d_a + .9, ELARGO, 34)
        else:
            d_a = .7
            pend = [(d_a, z0 + .55), *[(x, cota_d(x) + .72) for x in ini[::3]], (ELARGO, H(*eje_esc(ELARGO, fuera)) + .45)]
            zt = lambda d_, p=pend: float(np.interp(d_, *zip(*p)))
            D = np.linspace(d_a, ELARGO, 34)
        dentro_ = [eje_esc(d_, dentro) for d_ in D]
        fuera_ = [eje_esc(d_, fuera) for d_ in D]
        alt = [zt(d_) for d_ in D]
        if lado > 0:                                                        # curva que enlaza con el muro de California
            C = eje_esc(d_a, fuera)
            # la cara de la calle sigue por la de la escalera (dentro_) y la de la plaza, por fuera_: al revés, el muro se retuerce y abre una rendija
            for pts, E, sep in ((fuera_, fuera_[0], .25), (dentro_, dentro_[0], 0.0)):
                W0 = np.array([C[0] + 1.6, -11.0 - sep])
                Cc = np.array([C[0] + sep, -11.0 - sep])
                pts[0:0] = [(1 - u) ** 2 * W0 + 2 * u * (1 - u) * Cc + u * u * E for u in np.linspace(0, 1, 9)[:-1]]
            alt[0:0] = [tope] * 8
        base_z = z0 - 1.6
        for i in range(len(alt) - 1):
            for pts, hacia in ((dentro_, fuera_), (fuera_, dentro_)):
                A, B = pts[i], pts[i + 1]
                Q = [P(*A, base_z), P(*B, base_z), P(*B, alt[i + 1] - .03), P(*A, alt[i])]
                Q[3] = P(*A, alt[i] - .03)
                n_ = np.cross(Q[1] - Q[0], Q[2] - Q[0])
                if n_ @ (Q[0] - P(*hacia[i], base_z)) < 0:
                    Q = Q[::-1]
                m.cuad([Q], "c_estuco", varia("#c3b9a2" if lado > 0 else "#cbc3b0", .025, r))
            Q = [P(*dentro_[i], alt[i]), P(*fuera_[i], alt[i]), P(*fuera_[i + 1], alt[i + 1]), P(*dentro_[i + 1], alt[i + 1])]
            if np.cross(Q[1] - Q[0], Q[2] - Q[0])[2] < 0:
                Q = Q[::-1]
            m.cuad([Q], "c_hormigon", varia("#c2bdae", .04, r))
            for pts in (dentro_, fuera_):                                   # canto matado de la albardilla
                m.barras(P(*pts[i], alt[i] - .025), P(*pts[i + 1], alt[i + 1] - .025), .035, "c_hormigon", "#b9b3a4")
        for i in (0, len(alt) - 1):
            A, B = dentro_[i], fuera_[i]
            Q = [P(*A, base_z), P(*B, base_z), P(*B, alt[i]), P(*A, alt[i])]
            sig = P(*dentro_[1 if i == 0 else -2], base_z)
            if np.cross(Q[1] - Q[0], Q[2] - Q[0]) @ (Q[0] - sig) < 0:
                Q = Q[::-1]
            m.cuad([Q], "c_estuco", "#b9ab93")
    # pasamanos de tubo a los dos lados y en el centro
    for pos in (-w + .10, 0.0, w - .10):
        D = [ini[0] - .35, ini[0]]
        k = 0
        for t_ in tramos:
            D += [ini[k], ini[k + t_ - 1] + huella]
            k += t_
        D = sorted(set(D)) + [ini[-1] + huella + .35]
        K = [P(*eje_esc(d_, pos), cota_d(d_ - .01) + .92) for d_ in D]
        m.barras(K[:-1], K[1:], .048, "c_hierro", "#22402f", 8)
        for d_, k_ in zip(D, K):
            m.barras(P(*eje_esc(d_, pos), cota_d(d_)), k_, .038, "c_hierro", "#22402f")
    return n, ch


def aceras_pine(pz):
    m = pz.malla("aceras_pine")
    r = np.random.default_rng(2)
    for s in np.arange(610.0, 707.9, 1.5):
        s2 = min(s + 1.5, 708.0)
        superficie(m, box(s, -99.85, s2, -94.95), lambda a, b: pine(a), "c_hormigon", varia("#98948b", .06, r))
        with m.en(0):
            superficie(m, box(s, -99.85, s + .025, -94.95), lambda a, b: pine(a) + .004, "c_hormigon", "#6c685f")


def solar(pz, o):
    """PZ-135: aparcamiento al aire libre, plano a la cota 20 (láser de 2010), con muretes donde la calle queda más baja."""
    m = pz.malla("solar")
    r = np.random.default_rng(21)
    g = box(671.7, -94.95, 704.5, -45.0)
    superficie(m, g, SOLAR, "c_hormigon", "#4c4c4e", celda=3.0)
    for s in (674.65, 681.25, 693.65):                                      # plazas pintadas
        for t in np.arange(-91.5, -48, 2.6):
            superficie(m, box(s, t, s + 4.6, t + .10), SOLAR + .006, "c_pintura", "#c9c5b8")
            caja = Marco.calle(s + .5, t + .5, SOLAR, "oeste")
            with m.en(0, 1):
                m.caja(caja, 0, 1.6, 0, .13, -.1, .1, "c_hormigon", varia("#a7a297", .1, r), sin=())
    for _ in range(60):                                                  # manchas de aceite
        s, t = r.uniform(673, 702), r.uniform(-92, -48)
        superficie(m, shapely.Point(s, t).buffer(r.uniform(.15, .5), quad_segs=2), SOLAR + .009, "c_hormigon", "#363637")
    # muro de contención a Kearny y a Pine
    zb = lambda s, t: min(acera(s, t) if s > 704 else pine(s), SOLAR) - 1.5
    zt = lambda s, t: SOLAR + .55
    faja(m, [(704.5, -94.95), (704.5, -45.0)], zb, zt, "c_hormigon", "#a59f92")
    faja(m, [(704.2, -45.0), (704.2, -94.65)], lambda s, t: SOLAR, zt, "c_hormigon", "#a59f92")
    superficie(m, box(704.2, -94.95, 704.5, -45.0), SOLAR + .55, "c_hormigon", "#b6b0a2")
    for s0, s1 in ((671.7, 675.0), (682.0, 704.5)):                        # entrada de coches entre s 675 y 682
        faja(m, [(s0, -94.95), (s1, -94.95)], zb, lambda s, t: max(pine(s), SOLAR) + .55, "c_hormigon", "#a59f92")
        faja(m, [(s1, -94.65), (s0, -94.65)], lambda s, t: SOLAR - .1, lambda s, t: max(pine(s), SOLAR) + .55, "c_hormigon", "#a59f92")
        superficie(m, box(s0, -94.95, s1, -94.65), lambda s, t: max(pine(s), SOLAR) + .55, "c_hormigon", "#b6b0a2", celda=1.0)
    faja(m, [(675.0, -94.95), (682.0, -94.95)], zb, lambda s, t: SOLAR, "c_hormigon", "#8f8a7f")


def construir(pz):
    o = objetos()
    losa(pz, o)
    cespedes(pz)
    escalera(pz)
    aceras_pine(pz)
    solar(pz, o)
