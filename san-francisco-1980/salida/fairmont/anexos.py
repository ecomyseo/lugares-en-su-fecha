"""Basamento de hormigón, explanada de Mason, cuerpo de Powell con su pabellón, y la torre de 1961."""
from comun import *  # noqa: F403

PINTADO = "#c9c5b8"


def tramo_base(m, s0, t0, s1, t1, huecos_s=(), rejillas=True, sube=0.0):
    """Zócalo de hormigón pintado bajo el granito, hasta 1,5 m por debajo de la acera. huecos_s: (s, ancho, alto, tipo)."""
    f, L = fac(s0, t0, s1, t1)
    fuera = -1.2 if t0 < 50 else 1.2
    zs = [suelo(s0 + (s1 - s0) * k / 12, t0 + (t1 - t0) * k / 12 + fuera) for k in range(13)]
    bajo = min(zs) - Z0 - 1.5
    if bajo > -1.6:
        bajo = -1.6

    def acera(a):
        return float(np.interp(a / L * 12, np.arange(13), zs)) - Z0
    H, tipos = [], []
    for s, w, h, tipo in huecos_s:
        a = (s - s0) / (s1 - s0) * L
        if w / 2 < a < L - w / 2:
            b = max(acera(a - w / 2), acera(a + w / 2), acera(a)) + (.02 if tipo == "puerta" else 1.1)
            if tipo == "puerta":
                b = min(acera(a - w / 2), acera(a + w / 2)) + .05
            if b + h < sube - .5:
                H.append(Hueco(a, b, w, h, prof=.35))
                tipos.append(tipo)
    if rejillas:                                            # fila de ventanucos altos donde la cuesta deja sitio
        a = 2.0
        while a < L - 1.5:
            b = sube - 2.3
            if acera(a) < -4.5 and all(abs(a - h.a) > (h.w + 1.2) / 2 or h.b + h.h < b - .2 for h in H):
                H.append(Hueco(a, b, .9, 1.0, prof=.3))
                tipos.append("ventanuco")
            a += 3.1
    m.muro(f, 0, L, bajo, sube - .02, H, "c_estuco", PINTADO)
    for h, tipo in zip(H, tipos):
        if tipo == "puerta":
            m.puerta(f, h, 2, "#2f241a", paneles=((.1, .92, 1),), tirador="c_dorado")
            m.recercado(f, h, .14, .06, slot="c_estuco", color="#bdb8ab")
        elif tipo == "ventana":
            m.ventana(f, h, "fija", MARCO, paneles=(2, 2), cortina=("cortinas", .3))
            m.alfeizar(f, h, "c_estuco", "#bdb8ab")
        else:
            m.ventana(f, h, "fija", MARCO, paneles=(2, 1))
            with m.en(0):
                m.verja(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.h, paso=.13, c=-.12, puntas=False)
    m.moldura(f, 0, L, sube - .42, ALBARDILLA, .3, .4, "c_estuco", "#b9b4a8")
    # juntas de obra, humedad y rozaduras
    with m.en(0):
        for k in range(1, int(L / 4.5)):
            a = k * 4.5
            if all(abs(a - h.a) > h.w / 2 + .1 for h in H):
                m.plano(f, a - .012, a + .012, bajo, sube - .45, .006, "c_estuco", "#9d998e")
        for k in range(int(L / .9)):
            a = (k + .5) * .9
            if m.azar.random() < .5 and all(abs(a - h.a) > h.w / 2 + .3 for h in H):
                largo = .5 + m.azar.random() * 2.2
                C = np.array([[m.tinte("c_estuco", PINTADO)] * 2 + [m.tinte("c_estuco", "#948d7c")] * 2])
                m.cuad([f.p([a - .06, a + .06, a + .2, a - .2], [sube - .45 - largo, sube - .45 - largo, sube - .45, sube - .45], .008)], "c_estuco", C=C)
    for k in range(int(L / 1.6)):                                       # banda sucia junto a la acera
        a0, a1 = k * L / int(L / 1.6), (k + 1) * L / int(L / 1.6)
        with m.en(0, 1):
            m.cuad([f.p([a0, a1, a1, a0], [acera(a0) - .1, acera(a1) - .1, acera(a1) + .45, acera(a0) + .45], .004)], "c_estuco", "#9f9a8d") if all(h.b > acera(h.a) + .5 or abs((a0 + a1) / 2 - h.a) > h.w / 2 + .8 for h in H) else None
    if L > 10:
        m.bajante(f, 1.1, acera(1.1), sube - .5, color="#a7a298")
        with m.en(0):
            for a in (L * .42, L * .8):
                y = acera(a) + .7
                m.caja(f, a - .22, a + .22, y, y + .6, 0, .16, "c_pintura", "#6f7068", bisel=.02)
                m.barras([f.p(a, y + .6, .08)], [f.p(a, y + 1.6, .08)], .04, "c_pintura", "#6f7068", lados=6)
    return f, L


def encofrado(m, s0, t0, s1, t1, sube=0.0):
    """Franja de hormigón de encofrado estriado y vierteaguas oscuro inclinado bajo el granito (HAER 1981)."""
    f, L = fac(s0, t0, s1, t1, z=Z0 + sube)
    n = int(L / .3)
    for i in range(n):
        a = L * i / n
        col = varia("#a9a599", .07, m.azar)
        with m.en(0):
            m.caja(f, a + .035, a + L / n - .035, -1.0, -.25, 0, .07, "c_estuco", col, bisel=.012)
        with m.en(1):
            if i % 2 == 0:
                m.plano(f, a + .02, a + L / n - .02, -1.0, -.25, .02, "c_estuco", col)
    x = np.linspace(0, L, max(2, int(L / 1.8)) + 1)
    for a0, a1 in zip(x[:-1], x[1:]):
        col = varia("#4d4b45", .1, m.azar)
        m.cuad([f.p([a0, a1 - .012, a1 - .012, a0], [-.25, -.25, .04, .04], [.45, .45, .08, .08])], "c_hormigon", col)
        m.cuad([f.p([a0, a1 - .012, a1 - .012, a0], [-.29, -.29, -.25, -.25], [.45, .45, .45, .45])], "c_hormigon", col)
        m.cuad([f.p([a0, a0, a1 - .012, a1 - .012], [-.29, -.29, -.29, -.29], [0, .45, .45, 0])], "c_hormigon", "#6a675f")


def basamento(m):
    # California: la entrada de Canlis' (toldo, asta y disco: pieza carteles, s 218,2-221,8) y la puerta bajo el rótulo Tonga
    huecos = [(212.3, 2.6, 3.1, "puerta"), (233.5, 1.8, 2.8, "puerta"), (220.6, 1.7, 2.2, "ventana"), (224.5, 1.7, 2.2, "ventana"),
              (229.0, 1.2, 2.0, "ventana"), (194.0, 1.3, 1.6, "ventana")]
    for q in ((170, 13.5, 187.9, 13.6), (187.9, 15, 219.1, 15), (219.2, 13.3, 237.6, 13.3)):
        tramo_base(m, *q, huecos, sube=ALFEIZAR - .42)
        encofrado(m, *q, sube=ALFEIZAR - .42)
    for q in ((187.9, 13.6, 187.9, 15), (219.1, 15, 219.2, 13.3), (237.6, 13.3, 237.95, 15.7)):
        tramo_base(m, *q, (), rejillas=False, sube=ALFEIZAR - .42 if q[1] < 16 and q[0] < 230 else 0)
    for q in ((238.2, 100.3, 219.1, 100.3), (219, 98.4, 188.5, 97.7), (188.5, 99.6, 170.1, 99.3)):
        tramo_base(m, *q, [(230.0, 3.2, 3.4, "puerta"), (200.0, 2.4, 2.8, "puerta")])


def explanada(m):
    """Calzada de coches de Mason (polígono «fairmont» de datos/terrenos.json), parterres y faroles."""
    import json
    import sys

    sys.path.append("D:/dev/san-francisco-1980/salida/suelo/_lib")          # shapely (la instaló «suelo»; solo se lee)
    import shapely
    from shapely.geometry import Polygon, box
    m.sin_terreno = True
    d = json.loads(open("D:/dev/san-francisco-1980/datos/terrenos.json", encoding="utf-8").read())
    for poli in d["fairmont"]:
        poli = np.asarray(poli, float)
        s, t = geo.a_calle(poli[:, 0], poli[:, 1])
        P = np.column_stack([s, t])
        # cortada por su contorno y 12 cm metida bajo la acera: por la junta se veía el cielo
        zona = Polygon(P).buffer(0).buffer(.12, join_style=2)
        # bajo el césped y el paseo no hay calzada: con celdas de 3 m asomaba por encima de ellos de lejos (z5-007)
        from shapely.geometry import LineString
        from jardines import CESPED, PASEO
        verde = Polygon(CESPED)
        zona = zona.difference(verde.union(LineString(PASEO).buffer(1.3, cap_style=2).difference(Polygon([(170.4, 10), (175, 10), (175, 40), (170.4, 40)]))).buffer(-.05))
        for paso, niveles in ((1.0, (0,)), (3.0, (1, 2))):
            x0, y0, x1, y1 = zona.bounds
            tris, tonos = [], []
            for a in np.arange(np.floor(x0 / paso) * paso, x1, paso):
                for b in np.arange(np.floor(y0 / paso) * paso, y1, paso):
                    for r in shapely.get_parts(zona.intersection(box(a, b, a + paso, b + paso))):
                        if r.geom_type == "Polygon" and r.area > 1e-3:
                            for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(r)):
                                q = np.array(tri.exterior.coords[:3])
                                (ax, ay), (bx, by) = q[1] - q[0], q[2] - q[0]
                                if ax * by - ay * bx < 0:
                                    q = q[::-1]
                                tris.append([[*xy(*p), suelo(*p) + .004] for p in q])
                                tonos.append(a < 163.5)
            tris, tonos = np.array(tris), np.array(tonos)
            with m.en(*niveles):
                for k, col in ((True, "#7d7a74"), (False, "#9a958b")):
                    if (tonos == k).any():
                        m.tri(tris[tonos == k], "c_hormigon", col)
    # faroles de varios brazos sobre pedestal
    for s, t in ((158.4, 50.0), (158.4, 62.0)):
        x, y = xy(s, t)
        z = suelo(s, t)
        m.torno((x, y, z - .1), [(.45, 0), (.45, .5), (.28, .62), (.2, .9)], "c_granito_claro", "#a9a69e", 8)
        m.torno((x, y, z + .75), [(.16, 0), (.09, .3), (.07, 2.0), (.12, 2.1), (.05, 2.3)], "c_bronce", "#33332a", 10)
        for dx, dy, h in ((0, 0, 2.95), (.42, 0, 2.45), (-.42, 0, 2.45), (0, .42, 2.45), (0, -.42, 2.45)):
            p = (x + dx, y + dy, z + h)
            with m.en(0, 1):
                if dx or dy:
                    m.barras([(x, y, z + 2.45)], [(p[0], p[1], p[2])], .05, "c_bronce", lados=6)
                m.torno(p, [(.05, -.05), (.12, .05), (.17, .42)], "c_azulejo", "#d9d6c4", 6, suave=20)
                m.torno(p, [(.2, .42), (.1, .55), (.02, .7)], "c_bronce", "#33332a", 6, suave=20)
    # marquesina sobria sobre postes, sin letras (la forma de 1980 no consta)
    f, L = fac(158.3, 59.3, 158.3, 52.5, z=Z0)
    fondo = 5.6
    m.caja(f, 0, L, 3.25, 3.75, -fondo, 0, "c_lona", "#3a2420", sin=())
    with m.en(0, 1):
        for a in np.arange(.2, L, .4):
            losa(m, f, [(a - .2, 3.26), (a, 3.06), (a + .2, 3.26)], -.02, .004, "c_lona", "#3a2420")
        for a in (.12, L - .12):
            zz = suelo(158.3, 59.3) - Z0
            m.barras([f.p(a, zz - .05, -.1)], [f.p(a, 3.3, -.1)], .09, "c_dorado", lados=8)


LADRILLO = 88.2


def arquillos(m, f, L, b):
    """Peto calado de la esquina: albardilla, antepecho con arquillos de medio punto y pasamanos."""
    n = max(1, round(L / 1.15))
    hu = [Hueco(L * (i + .5) / n, b + .16, .42, .66, flecha=.21, prof=.24) for i in range(n)]
    m.moldura(f, 0, L, b - .12, ALBARDILLA, .22, .16, "c_hormigon", "#b9b5a9")
    m.muro(f, 0, L, b + .04, b + 1.0, hu, "c_estuco", "#cbc7ba", c=.02, fondo=None)
    m.caja(f, 0, L, b + 1.0, b + 1.14, -.24, .1, "c_estuco", "#d3cfc2", sin=(), bisel=.02)


def cuerpo_powell(m):
    """Cuerpo bajo: el anexo de terracota de California (foto de Roger Puta, 1967), el paño de ladrillo gris de la esquina y la cara de Powell."""
    z0 = 72.0
    # ---- anexo, s 238-266,5
    f, L = fac(237.7, 15.45, 266.5, 15.5, z=z0)
    p = L / 7
    alto = [Hueco(p * (i + .5), 81.0 - z0, 1.45, 3.3, prof=.3) for i in range(7)]
    bajo = []
    for i in range(7):
        a = p * (i + .5)
        zc = max(suelo(237.7 + a - .8, 12.6), suelo(237.7 + a + .8, 12.6))
        if 79.2 - (zc + .5) > 1.0:
            bajo.append(Hueco(a, zc + .5 - z0, 1.4, min(2.4, 79.2 - zc - .5), prof=.3))
    m.muro(f, 0, L, 0, 85.4 - z0, alto + bajo, "c_terracota", "#d8d3c5")
    for h in alto:
        m.ventana(f, h, "guillotina", MARCO, paneles=(2, 2), reparto=.45)
        m.recercado(f, h, .24, .1, slot="c_terracota", color="#dedacd")
        m.caja(f, h.a - 1.0, h.a + 1.0, h.b + h.h + .28, h.b + h.h + .55, 0, .14, "c_terracota", "#dedacd", bisel=.01)
        with m.en(0, 1):
            m.cornisa(f, h.a - 1.15, h.a + 1.15, h.b + h.h + .55, CORNISA, .42, .32, "c_terracota", "#d3cdbd", vueltas=(.3, .3))
        m.alfeizar(f, h, "c_terracota", "#cdc7b7", vuelo=.18, alto=.18, orejas=.3)
        chorreton(m, f, h.a, h.b - .2, 1.0, 1.4, m.azar, color="#938c7a")
    for h in bajo:
        m.ventana(f, h, "fija", MARCO, paneles=(2, 2))
        m.recercado(f, h, .2, .07, slot="c_terracota", color="#d3cdbd")
        with m.en(0, 1):
            losa(m, f, [(h.a - .17, h.b + h.h - .02), (h.a + .17, h.b + h.h - .02), (h.a + .3, h.b + h.h + .55), (h.a - .3, h.b + h.h + .55)], 0, .2, "c_terracota", "#dedacd")
    for k in range(8):                                                  # pilastrillas entre vanos
        a = min(max(p * k, .3), L - .3)
        with m.en(0, 1):
            m.caja(f, a - .3, a + .3, 80.4 - z0, 85.4 - z0, 0, .07, "c_terracota", "#dbd6c8", bisel=.015)
    m.moldura(f, 0, L, 80.0 - z0, IMPOSTA, .34, .45, "c_terracota", "#d3cdbd")
    m.moldura(f, 0, L, 85.4 - z0, [(0, 0), (.3, 0), (.3, .5), (0, .5)], .25, .5, "c_terracota", "#d8d3c5")
    m.cornisa(f, -.1, L + .1, 85.9 - z0, CORNISA, .75, .7, "c_terracota", "#d3cdbd", vueltas=(.5, .5), dentellon=.14)
    baranda(m, f, 0, L, 86.6 - z0, 1.25, .42, "c_terracota", "#d8d3c5", c=-.15, pedestales=p)
    zs = [suelo(237.7 + L * k / 14, 12.6) for k in range(15)]
    for k in range(14):
        a0, a1 = L * k / 14, L * (k + 1) / 14
        with m.en(0, 1):
            m.cuad([f.p([a0, a1, a1, a0], [zs[k] - z0 - .2, zs[k + 1] - z0 - .2, zs[k + 1] - z0 + .5, zs[k] - z0 + .5], .012)], "c_granito_claro", "#8f8c84") if not any(h.b + z0 < zs[k] + .55 and abs(h.a - (a0 + a1) / 2) < h.w / 2 + 1.1 for h in bajo) else None
    g, l = fac(266.5, 15.5, 266.5, 14.2, z=z0)
    m.muro(g, 0, l, 0, LADRILLO - z0, (), "c_ladrillo_pintado", "#74757a")
    # ---- paño de ladrillo gris de la esquina (el escudo con la F y el letrero KSFO los pone «carteles»)
    f, L = fac(266.5, 14.2, 282.2, 14.2, z=z0)
    # cinco ventanas estrechas en lo alto (KSFO, foto de 1971; sin foto de 1976-1991 que lo confirme ni lo contradiga)
    ejes = (5.0, 7.2, 9.4, 11.6, 13.8)
    altas = [Hueco(a, LADRILLO - z0 - 3.6, .70, 2.4, prof=.25) for a in ejes]
    m.muro(f, 0, L, 0, LADRILLO - z0, altas, "c_ladrillo_pintado", "#74757a")
    for h in altas:
        m.ventana(f, h, "guillotina", "#d9d5c8")
        m.alfeizar(f, h, "c_hormigon", "#9a978e")
    arquillos(m, f, L, LADRILLO - z0)
    with m.en(0):
        for k in range(26):
            a = m.azar.random() * (L - .6) + .3
            h = .6 + m.azar.random() * 2.4
            if min(abs(a - x) for x in ejes) < .75:          # los chorretones no pasan por encima de los huecos
                continue
            C = np.array([[m.tinte("c_ladrillo_pintado", "#74757a")] * 2 + [m.tinte("c_ladrillo_pintado", "#55565a")] * 2])
            m.cuad([f.p([a - .1, a + .1, a + .35, a - .35], [LADRILLO - .1 - z0 - h, LADRILLO - .1 - z0 - h, LADRILLO - .1 - z0, LADRILLO - .1 - z0], .006)], "c_ladrillo_pintado", C=C)
    m.bajante(f, L - .5, suelo(281, 12.6) - z0, LADRILLO - .4 - z0, color="#55565a")
    # ---- Powell
    f, L = fac(282.2, 14.2, 282.1, 32.8, z=z0)
    hu = [Hueco(a, b - z0, 1.3, 2.0, prof=.3) for a in (4.0, 9.3, 14.6) for b in (77.0, 82.5)]
    m.muro(f, 0, L, -6, LADRILLO - z0, hu, "c_ladrillo_pintado", "#74757a")
    for h in hu:
        m.ventana(f, h, "guillotina", MARCO)
        m.alfeizar(f, h, "c_hormigon", "#9a978e")
    arquillos(m, f, L, LADRILLO - z0)
    f, L = fac(282.1, 32.8, 282.0, 77.2, z=z0)
    n = 11
    hu = [Hueco(L * (i + .5) / n, b - z0, 1.7, h, prof=.3) for i in range(n) for b, h in ((74.0, 2.6), (79.2, 2.4), (83.6, 2.4))]
    m.muro(f, 0, L, -6, 87.6 - z0, hu, "c_estuco_viejo", "#c3bdae")
    for h in hu:
        m.ventana(f, h, "fija", MARCO, paneles=(2, 2))
        m.alfeizar(f, h, "c_hormigon", "#aaa598")
    for k in range(n + 1):
        a = min(max(L * k / n, .3), L - .3)
        m.caja(f, a - .3, a + .3, -6, 87.0 - z0, 0, .18, "c_estuco_viejo", "#cbc5b6")
    m.cornisa(f, 0, L, 86.9 - z0, CORNISA, .7, .7, "c_terracota", "#d3cdbd")
    baranda(m, f, 0, L, 87.6 - z0, 1.1, .5, "c_terracota", "#d8d3c5", c=-.15, pedestales=L / n)
    # cierres ocultos y azoteas
    for q, zz, col in (((266.5, 30, 266.5, 14.2), LADRILLO, "#74757a"), ((282.1, 30, 266.5, 30), LADRILLO, "#74757a")):
        g, l = fac(*q, z=z0)
        m.muro(g, 0, l, 87.3 - z0, zz - z0, (), "c_ladrillo_pintado", col)
    for r, z in (((238.3, 266.5, 15.6, 76), 87.4), ((266.5, 282, 30, 77), 87.4), ((266.5, 282, 14.3, 30), LADRILLO - .1)):
        s0, s1, t0, t1 = r
        m.cuad([camino([(s0, t0), (s1, t0), (s1, t1), (s0, t1)], z)], "c_cubierta", "#77736b")
    for s0, s1, t0, t1, z in ((268, 276, 42, 52, 90.0), (262, 268, 60, 70, 89.6), (245, 252, 55, 62, 89.2), (272, 280, 64, 72, 89.0)):
        for q in ((s0, t0, s1, t0), (s1, t0, s1, t1), (s1, t1, s0, t1), (s0, t1, s0, t0)):
            g, l = fac(*q, z=87.3)
            with m.en(0, 1):
                m.plano(g, 0, l, 0, z - 87.3, 0, "c_pintura_vieja", "#a39d90")
        m.cuad([camino([(s0, t0), (s1, t0), (s1, t1), (s0, t1)], z)], "c_cubierta", "#77736b")


def pabellon(m):
    """Pabellón de cubierta curva sobre el cuerpo bajo (visto en la HAER de 1981)."""
    s0, s1, t0, t1, z = 267.6, 281.4, 15.0, 31.8, 88.7
    for q in ((s0, t1, s0, t0), (s0, t0, s1, t0), (s1, t0, s1, t1), (s1, t1, s0, t1)):
        f, L = fac(*q, z=z)
        m.caja(f, 0, L, 0, .6, -.25, 0, "c_estuco", "#d5d0c2", sin=())
        n = int(L / 1.8)
        for i in range(n):
            m.cristal(f, L * i / n + .06, L * (i + 1) / n - .06, .6, 3.1, -.15, (0, L, .6, 3.1), "c_ventana", ("cortinas", .2))
        with m.en(0, 1):
            for i in range(n + 1):
                a = L * i / n
                m.caja(f, a - .07, a + .07, .6, 3.3, -.2, -.05, "c_pintura", "#e2ded2")
        m.caja(f, 0, L, 3.1, 3.55, -.3, 0, "c_estuco", "#d5d0c2", sin=())
    # cubierta: arco rebajado de norte a sur con el borde sur vuelto hacia abajo
    N = 24
    tt = np.linspace(t0 - 1.4, t1 + 1.2, N)
    u = (tt - tt[0]) / (tt[-1] - tt[0])
    zz = z + 3.55 + 1.55 * np.sin(np.pi * np.clip(u * .9 + .08, 0, 1)) - .7 * np.clip(.14 - u, 0, 1) / .14
    g = .38
    for i in range(N - 1):
        a, b = tt[i], tt[i + 1]
        za, zb = zz[i], zz[i + 1]
        A = np.array([[*xy(s0 - 1.1, a), za + g], [*xy(s1 + 1.1, a), za + g], [*xy(s1 + 1.1, b), zb + g], [*xy(s0 - 1.1, b), zb + g]])
        m.cuad([A], "c_pintura", "#e6e3d8")
        B = A - [0, 0, g]
        m.cuad([B[::-1]], "c_pintura", "#cfccc0")
        m.cuad([np.array([A[0], B[0], A[0] * 0 + B[3], A[3]])[::-1]], "c_pintura", "#e6e3d8")
        m.cuad([np.array([A[1], B[1], B[2], A[2]])], "c_pintura", "#e6e3d8")
    for i, inv in ((0, False), (N - 1, True)):
        A = np.array([[*xy(s0 - 1.1, tt[i]), zz[i] + g], [*xy(s0 - 1.1, tt[i]), zz[i]], [*xy(s1 + 1.1, tt[i]), zz[i]], [*xy(s1 + 1.1, tt[i]), zz[i] + g]])
        m.cuad([A[::-1] if inv else A], "c_pintura", "#e6e3d8")
    for s in (s0, s1):                                                   # hastiales curvos
        for i in range(N - 1):
            a, b = tt[i], tt[i + 1]
            if a < t0 or b > t1:
                continue
            P = np.array([[*xy(s, a), z + 3.5], [*xy(s, b), z + 3.5], [*xy(s, b), zz[i + 1]], [*xy(s, a), zz[i]]])
            m.cuad([P[::-1] if s == s0 else P], "c_estuco", "#d5d0c2")


# ================================================================ TORRE de 1961
TORRE, FRENTE, PISO = "#c6c3ba", "#d6d3ca", 3.18
CIMA = 162.0


def riel(m, f, a0, a1, b, c):
    """Barandilla de coronación de la torre: a 160 m solo se lee su perfil calado."""
    m.caja(f, a0, a1, b + .95, b + 1.12, c - .12, c + .12, "c_estuco", FRENTE, sin=())
    with m.en(0, 1):
        x = np.arange(a0 + .2, a1, .6)
        m.barras(f.p(x, b, c), f.p(x, b + .95, c), .16, "c_estuco", FRENTE)


def cara_torre(m, q, bahias=True, z0=65.0, corona=True):
    f, L = fac(*q, z=z0)
    b_top = CIMA - z0
    n = max(1, round(L / 2.75))
    pisos = [b_top - 2 * 3.5 - PISO * (k + 1) for k in range(27)]
    pisos = [b for b in pisos if b > 74.5 - z0]
    hu = [Hueco(L * (i + .5) / n, b + .9, min(2.0, L / n - .5), 1.75, prof=.22) for b in pisos for i in range(n)] if bahias and L > 3 else []
    m.muro(f, 0, L, 0, b_top - 7.0, (), "c_estuco", TORRE)
    for h in hu:
        m.cristal(f, h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, .025, (h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h), "c_ventana")
        with m.en(0):
            m.plano(f, h.a - .035, h.a + .035, h.b, h.b + h.h, .035, "c_acero", "#8e8f8c")
    if hu:
        for i in range(n + 1):
            a = min(max(L * i / n, .2), L - .2)
            with m.en(0, 1):
                m.caja(f, a - .2, a + .2, pisos[-1], b_top - 7.0, 0, .32, "c_estuco", FRENTE)
            with m.en(2):
                if i % 2 == 0:
                    m.plano(f, a - .25, a + .25, pisos[-1], b_top - 7.0, .06, "c_estuco", FRENTE)
        with m.en(0):
            for b in pisos:
                m.caja(f, 0, L, b - .12, b + .1, 0, .08, "c_estuco", FRENTE)
    # sala de la corona: dos plantas acristaladas entre losas voladas
    if corona:
        b = b_top - 7.0
        for k in range(2):
            y = b + 3.5 * k
            m.caja(f, -.5, L + .5, y, y + .45, -.3, .65, "c_estuco", FRENTE, sin=())
            nv = max(1, round(L / 1.6))
            for i in range(nv):
                m.cristal(f, L * i / nv + .04, L * (i + 1) / nv - .04, y + .45, y + 3.5, -.1, (0, L, y + .45, y + 3.5), "c_ventana", ("nada", 0))
            with m.en(0, 1):
                for i in range(nv + 1):
                    a = L * i / nv
                    m.caja(f, a - .05, a + .05, y + .45, y + 3.5, -.15, .03, "c_acero", "#9a9a94")
        m.caja(f, -.6, L + .6, b_top, b_top + .55, -.3, .75, "c_estuco", FRENTE, sin=())
        riel(m, f, -.3, L + .3, b_top + .55, .5)
    else:
        m.muro(f, 0, L, b_top - 7.0, b_top + .55, (), "c_estuco", TORRE)
    return f, L


def torre(m):
    caras = ((237.3, 82.4, 243.1, 82.2), (243.1, 82.2, 243.0, 79.9), (243.0, 79.9, 251.2, 79.9), (251.2, 79.9, 251.2, 76.4), (251.2, 76.4, 282.0, 77.2),
             (282.0, 77.2, 282.0, 94.0), (282.0, 94.0, 281.2, 98.7), (281.2, 98.7, 237.7, 100.3))
    for q in caras:
        cara_torre(m, q)
    # cara oeste casi ciega, con su columna de ventanas y el balconcillo curvo
    f, L = fac(237.3, 100.3, 237.3, 82.4, z=65.0)
    a = L * .66
    hu = [Hueco(a, 120.5 - 65 + PISO * k, 2.3, 1.55, prof=.22) for k in range(10)]
    m.muro(f, 0, L, 0, CIMA - 65 + .55, hu, "c_estuco", TORRE, orla=0)
    for h in hu:
        m.ventana(f, h, "fija", "#d6d4cc", cuerpos=(1, 2.4, 1))
    y = hu[-1].b + PISO
    arco = [(a - 2.2 + 4.4 * k / 12, 1.25 * math.sin(math.pi * k / 12) ** .6 + .05) for k in range(13)]
    m.tapa(f, [(a - 2.2, 0)] + arco + [(a + 2.2, 0)], y, "c_estuco", FRENTE)
    m.tapa(f, [(a - 2.2, 0)] + arco + [(a + 2.2, 0)], y - .45, "c_estuco", FRENTE, abajo=True)
    for (x0, c0), (x1, c1) in zip(arco[:-1], arco[1:]):
        P = f.p([x0, x1, x1, x0], [y - .45, y - .45, y, y], [c0, c1, c1, c0])
        m.cuad([P], "c_estuco", FRENTE)
        with m.en(0, 1):
            m.barras([f.p(x0, y + 1.0, c0)], [f.p(x1, y + 1.0, c1)], .07, "c_hierro", lados=4)
            m.barras([f.p(x0, y, c0)], [f.p(x0, y + 1.0, c0)], .05, "c_hierro", lados=4)
    m.cristal(f, a - 1.6, a + 1.6, y + .05, y + 2.3, .02, (a - 1.6, a + 1.6, y, y + 2.3))
    riel(m, f, -.3, L + .3, CIMA - 65 + .55, .1)
    # ascensor exterior de cristal (cara y recorrido sin probar): dos guías y la cabina
    at = L - 2.0
    for d in (-1.15, 1.15):
        m.barras([f.p(at + d, 119.0 - 65, .14)], [f.p(at + d, CIMA - 65, .14)], .2, "c_acero", "#9a9b97")
    y = 137.0 - 65
    m.caja(f, at - 1.1, at + 1.1, y - .3, y + .1, 0, 1.45, "c_acero", "#8d8e8a", sin=())
    m.caja(f, at - 1.1, at + 1.1, y + 2.6, y + 3.1, 0, 1.45, "c_acero", "#8d8e8a", sin=())
    for x0, c0, x1, c1 in ((at - 1.05, .2, at - .7, 1.4), (at - .7, 1.4, at + .7, 1.4), (at + .7, 1.4, at + 1.05, .2)):
        P = f.p([x0, x1, x1, x0], [y + .1, y + .1, y + 2.6, y + 2.6], [c0, c1, c1, c0])
        m.cuad([P], "c_ventana", C=np.array([[[.5, 0, 0]] * 4]))
        with m.en(0, 1):
            m.barras([f.p(x0, y + .1, c0)], [f.p(x0, y + 2.6, c0)], .08, "c_dorado", lados=4)
    # cubierta, cuerpo alto (láser: 168-170 m) y antenas
    P = [(237.3, 82.4), (243.1, 82.2), (243, 79.9), (251.2, 79.9), (251.2, 76.4), (282, 77.2), (282, 94), (281.2, 98.7), (237.7, 100.3)]
    V = camino(P, CIMA + .3)
    m.tri(V[triangular(V[:, :2])], "c_cubierta", "#77736b")
    for s0, s1, t0, t1, z in ((240.5, 256, 82, 97, 168.5), (243, 252, 85, 94, 170.5), (262, 270, 84, 92, 165.0)):
        for q in ((s0, t0, s1, t0), (s1, t0, s1, t1), (s1, t1, s0, t1), (s0, t1, s0, t0)):
            g, l = fac(*q, z=CIMA)
            m.plano(g, 0, l, 0, z - CIMA, 0, "c_estuco", TORRE)
            m.moldura(g, -.2, l + .2, z - CIMA - .35, ALBARDILLA, .3, .35, "c_estuco", FRENTE)
        m.cuad([camino([(s0, t0), (s1, t0), (s1, t1), (s0, t1)], z)], "c_cubierta", "#77736b")


def azotea(m):
    """Jardín y estanque sobre el cuerpo bajo (manchas de la aérea de 1981)."""
    z = 87.46
    m.cuad([camino([(259, 36), (282, 36), (282, 74), (259, 74)], z)], "c_hormigon", "#64704a")
    x, y = xy(271.4, 52.8)
    m.torno((x, y, z), [(5.4, 0), (5.4, .06), (0, .07)], "c_hormigon", "#b9ae9c", 28)
    m.torno((x, y, z + .07), [(3.55, 0), (3.5, .42), (3.25, .42), (3.25, .12)], "c_granito_claro", "#b4b0a6", 28)
    m.torno((x, y, z + .3), [(3.25, 0), (0, .001)], "c_azulejo", "#4f7d7c", 28)


def construir(pz):
    azotea(pz.malla("pabellon_jardin"))
    basamento(pz.malla("basamento"))
    explanada(pz.malla("explanada"))
    cuerpo_powell(pz.malla("cuerpo_powell"))
    pabellon(pz.malla("pabellon"))
    torre(pz.malla("torre"))
