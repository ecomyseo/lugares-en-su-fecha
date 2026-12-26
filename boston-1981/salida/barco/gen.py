"""USS Constitution amarrado en el muelle 1 de Charlestown, empavesado, sábado 4 de julio de 1981.

    python -X utf8 salida/barco/gen.py

Ejes del modelo: x a lo largo (proa +, origen a media eslora entre el coronamiento y el mascarón), y a babor, z sobre la flotación.
Medidas tomadas de la foto de Arnie Jarmak (1977-1981), 16,96 px por metro, y de la eslora publicada (62,2 m) y la manga (13,3 m).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
sys.path.insert(0, str(Path(__file__).parent))
from kit import *                      # noqa: E402,F403
from cota import agua                  # noqa: E402
import banderas as BD                  # noqa: E402

AQUI = Path(__file__).parent
POS = (-159.0, 424.0)                                   # centro del casco (huella OSM way 166151194)
RUMBO = math.degrees(math.atan2(32, -53))               # proa hacia tierra, ONO (supuesto para 1981)

pz = Pieza("barco")
media = BD.pintar(AQUI / "tex" / "barco_banderas.png")
pz.material("barco_banderas", tipo="opaco", color="tex/barco_banderas.png", color_vertice=True, lado_m=1.0, media=media, rugosidad_valor=.85)

NEGRO, BLANCO, BLANCO_V, ROJO, MADERA, PALO, JARCIA, CUBIERTA = "#17181a", "#e9e6da", "#d9d5c6", "#6e3128", "#6a3a22", "#ddd8c6", "#191816", "#b09a76"
G = [(POS[0], POS[1], round(agua("puerto"), 3), RUMBO, 1)]
casco = pz.malla("constitution_casco", instancias=G)
arbol = pz.malla("constitution_arboladura", instancias=G, colision="ninguna")
jarcia = pz.malla("constitution_jarcia", instancias=G, colision="ninguna", sombra=False)
flags = pz.malla("constitution_banderas", instancias=G, colision="ninguna", sombra=False)

# ------------------------------------------------------------------ casco, portas, popa y proa
exec((AQUI / "casco.py").read_text(encoding="utf-8"))

# cubierta: toldo blanco a dos aguas sobre el combés, batayolas, cabrestante, rueda, escotillas y fanal
for x0, x1 in ((-6.0, -1.0), (-1.0, 4.5), (4.5, 10.0), (10.0, 15.0)):
    for s in (1, -1):
        q = [(x0, 0, 8.55), (x1, 0, 8.55), (x1, s * 5.6, 7.55), (x0, s * 5.6, 7.55)]
        casco.cuad([q[::-1] if s > 0 else q], "c_pintura", "#eeebe2")
        casco.cuad([q if s > 0 else q[::-1]], "c_lona", "#cfccc2")
        casco.barras([(x0, s * 5.5, 5.6)], [(x0, s * 5.5, 7.6)], .09, "c_pintura", NEGRO)
    casco.barras([(x0, 0, 5.6)], [(x0, 0, 8.55)], .12, "c_pintura", BLANCO_V)
for x in np.arange(-27, 25, 1.6):
    for s in (1, -1):
        y = manga(x, 5.8) - .18
        bloque(casco, x, x + 1.35, *sorted((s * (y - .2), s * (y + .12))), 6.85 + arrufo(x), 7.25 + arrufo(x), "c_lona", "#2a2a2c")
for x, rx, h in ((-14, .55, 1.1), (19, .55, 1.0)):
    casco.barras([(x, 0, 5.6)], [(x, 0, 5.6 + h)], rx * 1.6, "c_madera", "#4a2c1c", lados=12)
for x in (-10.5, -2.5, 8.0, 21.0):
    bloque(casco, x - 1.1, x + 1.1, -.9, .9, 5.6, 6.15, "c_madera", "#553522")
for t in range(12):
    a0, a1 = t * math.pi / 6, (t + 1) * math.pi / 6
    casco.barras([(-23.5, .9 * math.cos(a0), 6.8 + .9 * math.sin(a0))], [(-23.5, .9 * math.cos(a1), 6.8 + .9 * math.sin(a1))], .1, "c_madera", "#5a3522")
    casco.barras([(-23.5, 0, 6.8)], [(-23.5, 1.05 * math.cos(a0), 6.8 + 1.05 * math.sin(a0))], .06, "c_madera", "#5a3522")
# botes en sus pescantes, a popa: uno por banda y uno de espejo


def bote(x, y, z, largo, ancho, atraves=False):
    n = 9
    us = np.linspace(-1, 1, n)
    w = ancho / 2 * np.clip(1 - np.abs(us) ** 2.4, .06, 1)
    for i in range(n - 1):
        for s in (1, -1):
            def p(j, v):
                a, b = us[j] * largo / 2, s * w[j] * (.45, .92, 1.0)[v]
                return (x + b, y + a, z + (0, .35, .95)[v]) if atraves else (x + a, y + b, z + (0, .35, .95)[v])
            for v in range(2):
                q = [p(i, v), p(i + 1, v), p(i + 1, v + 1), p(i, v + 1)]
                casco.cuad([q], "c_pintura", BLANCO if v else "#2b2b2e")
                casco.cuad([q[::-1]], "c_pintura", BLANCO_V)


for s in (1, -1):
    bote(-24.0, s * 7.3, 6.0, 8.2, 2.2)
    for x in (-27.0, -21.0):
        casco.barras([(x, s * (manga(x, 6) - .2), 6.6), (x, s * (manga(x, 6) + .5), 8.3)], [(x, s * (manga(x, 6) + .5), 8.3), (x, s * 7.3, 8.3)], .2, "c_pintura", NEGRO, lados=6)
        casco.barras([(x, s * 7.3, 8.3)], [(x, s * 7.3, 6.9)], .04, "c_madera", "#8a7a5a")
# sin bote en el espejo: la foto de 1986 enseña la popa despejada
for y in (-2.4, 2.4):
    casco.barras([(-31.6, y, 8.3)], [(-33.0, y, 8.6)], .18, "c_pintura", NEGRO)
# fanal de popa
casco.barras([(-32.2, 0, 8.0)], [(-32.4, 0, 9.1)], .14, "c_hierro", "#1c1c1c", lados=6)
casco.barras([(-32.4, 0, 9.1)], [(-32.4, 0, 9.75)], .55, "c_bronce", "#8a6d32", lados=8)
# pasarela a estribor (el muelle), con las lonas blancas rotuladas
a_, b_ = np.array((4.0, -manga(4, 5.8), 5.8)), np.array((11.0, -12.2, 2.9))
q = [a_ + (-.8, 0, 0), b_ + (-.8, 0, 0), b_ + (.8, 0, 0), a_ + (.8, 0, 0)]
casco.cuad([q], "c_madera_tabla", "#6a5a44")
casco.cuad([q[::-1]], "c_madera_tabla", "#6a5a44")
for dx in (-.82, .82):
    r = [a_ + (dx, 0, 0), b_ + (dx, 0, 0), b_ + (dx, 0, 1.15), a_ + (dx, 0, 1.15)]
    uvs = [(0, 1), (1, 1), (1, .5), (0, .5)]
    for Q, U_ in ((r, uvs), (r[::-1], [(0, .5), (1, .5), (1, 1), (0, 1)])):
        casco.cuad([Q], "barco_rotulo", UV=[U_])
# amarras al muelle
for x0, x1 in ((24, 29), (8, 3), (-12, -7), (-29, -34)):
    jarcia.barras([(x0, -manga(x0, 4), 4.8)], [(x1, -11.5, 2.6)], .11, "c_lona", "#8d7f62", lados=3)

# ------------------------------------------------------------------ arboladura
# palo: x en cubierta, x en el tope, altura del tope; alturas y largos de vergas (mayor, gavia, juanete, sobrejuanete); cofa y crucetas
PALOS = [("trinquete", 16.4, 12.7, 51.8, [18.6, 27.0, 39.2, 45.8], [24.7, 19.0, 12.6, 8.6], 21.5, 37.0, .92),
         ("mayor", -6.3, -9.9, 54.8, [19.8, 28.6, 41.6, 48.6], [29.0, 21.4, 14.2, 9.6], 23.0, 39.5, 1.05),
         ("mesana", -20.8, -24.1, 44.8, [17.6, 23.6, 33.8, 39.6], [20.0, 14.6, 10.2, 7.0], 18.8, 31.5, .70)]
ejes = {}
BRAZA = math.radians(28)
for nombre, x0, x1, alto, zv, lv, cofa, cruceta, gr in PALOS:
    def eje(z, x0=x0, x1=x1, alto=alto):
        return np.array([x0 + (x1 - x0) * (z - 5.6) / (alto - 5.6), 0.0, z])
    ejes[nombre] = eje
    # macho (blanco), mastelero y mastelerillos (barnizados), cada uno algo por delante del anterior
    for z0, z1, d, col, dx in ((2.0, cofa + 2.4, 1.05 * gr, PALO, 0), (cofa - .3, cruceta + 1.6, .68 * gr, MADERA, .55 * gr), (cruceta - .5, alto, .34 * gr, MADERA, .95 * gr)):
        n = 5
        zs = np.linspace(z0, z1, n + 1)
        for a, b in zip(zs[:-1], zs[1:]):
            da = d * (1 - .25 * (a - z0) / (z1 - z0))
            arbol.barras([eje(a) + (dx, 0, 0)], [eje(b) + (dx, 0, 0)], da, "c_pintura", col, lados=10)
    for z0, z1, d, dx in ((cofa - .9, cofa + .1, 1.2 * gr, 0), (cofa + 1.9, cofa + 2.5, 1.0 * gr, .2), (cruceta + .9, cruceta + 1.7, .7 * gr, .7)):
        arbol.barras([eje(z0) + (dx, 0, 0)], [eje(z1) + (dx, 0, 0)], d, "c_pintura", NEGRO, lados=10)       # tamboretes
    arbol.barras([eje(alto)], [eje(alto + .45)], .3, "c_pintura", PALO, lados=8)                             # perilla
    # cofa (plataforma con su barandilla) y crucetas
    c = eje(cofa)
    w = 3.4 * gr
    bloque(arbol, c[0] - 1.6 * gr, c[0] + 2.0 * gr, -w, w, cofa, cofa + .22, "c_pintura", "#cdc7b4")
    for y in np.linspace(-w, w, 9):
        arbol.barras([(c[0] - 1.6 * gr, y, cofa + .2)], [(c[0] - 1.6 * gr, y, cofa + 1.25)], .07, "c_pintura", NEGRO)
    arbol.barras([(c[0] - 1.6 * gr, -w, cofa + 1.25)], [(c[0] - 1.6 * gr, w, cofa + 1.25)], .1, "c_pintura", NEGRO)
    c2 = eje(cruceta)
    for dx in (-.5, .7):
        arbol.barras([(c2[0] + dx, -1.9 * gr, cruceta)], [(c2[0] + dx, 1.9 * gr, cruceta)], .14, "c_pintura", NEGRO)
    for y in (-.45, .45):
        arbol.barras([(c2[0] - .9, y, cruceta)], [(c2[0] + 1.4, y, cruceta)], .16, "c_pintura", NEGRO)
    # vergas braceadas en cruz, negras, más finas en los penoles
    for z, l in zip(zv, lv):
        c = eje(z) + (.75 * gr, 0, 0)
        d = .022 * l
        V = np.array((math.sin(BRAZA), math.cos(BRAZA), 0.0))      # vergas braceadas, como en las fotos
        for s in (1, -1):
            arbol.barras([c], [c + s * l * .28 * V], d, "c_pintura", NEGRO, lados=8)
            arbol.barras([c + s * l * .28 * V], [c + s * l * .43 * V], d * .78, "c_pintura", NEGRO, lados=8)
            arbol.barras([c + s * l * .43 * V], [c + s * l * .5 * V], d * .48, "c_pintura", NEGRO, lados=6)
            # amantillos y brazas
            jarcia.barras([c + s * l * .48 * V], [eje(min(alto, z + l * .3))], .06, "c_hierro", JARCIA, lados=3)
            bx = {"trinquete": -6.3, "mayor": -20.8, "mesana": -6.3}[nombre]
            jarcia.barras([c + s * l * .48 * V], [(bx - 1.0, s * .7, max(8.0, z * .62))], .06, "c_hierro", JARCIA, lados=3)
    # obenques con flechastes: tres tramos (macho, mastelero, mastelerillo)
    for s in (1, -1):
        for z_bajo, y_bajo, x_bajo, z_alto, n, sep in ((5.1, manga(x0, 5) + .55, eje(5.1)[0] - .6, cofa - .2, 8, .72), (cofa + .2, w - .1, eje(cofa)[0] - .9 * gr, cruceta - .1, 5, .45),
                                                       (cruceta + .1, 1.85 * gr, eje(cruceta)[0] - .4, alto - 3.0, 2, .4)):
            pie = np.array([(x_bajo - i * sep * gr, s * y_bajo, z_bajo + arrufo(x_bajo) * (z_bajo < 6)) for i in range(n)])
            cab = np.array([eje(z_alto) + (0, s * .35 * gr, 0) for _ in range(n)])
            jarcia.barras(pie, cab, .09 if n > 5 else .065, "c_hierro", JARCIA, lados=3)
            with jarcia.en(0):
                for t in np.arange(.06, .93, .42 / max(1.0, z_alto - z_bajo)):
                    a, b = pie[0] + (cab[0] - pie[0]) * t, pie[-1] + (cab[-1] - pie[-1]) * t
                    jarcia.barras([a], [b], .028, "c_hierro", "#2a2723", lados=3)
        # brandales
        for z, dx in ((cruceta + 1.0, 4.4), (cruceta + 1.0, 5.4), (alto - 2.2, 6.4), (alto - .4, 7.2)):
            x = x0 - dx
            jarcia.barras([(x, s * (manga(x, 5) + .5), 5.2 + arrufo(x))], [eje(z)], .07, "c_hierro", JARCIA, lados=3)

# bauprés, botalón de foque, botavara y pico
bau = [np.array(p) for p in ((24.0, 0, 6.0), (40.5, 0, 15.9), (47.0, 0, 19.0), (53.0, 0, 21.4))]
arbol.barras([bau[0]], [bau[1]], .95, "c_pintura", PALO, lados=10)
arbol.barras([bau[1] + (-4.0, 0, -1.5)], [bau[2]], .48, "c_pintura", MADERA, lados=8)
arbol.barras([bau[2] + (-2.0, 0, -1.0)], [bau[3]], .28, "c_pintura", NEGRO, lados=8)
arbol.barras([bau[1] + (0, 0, 0)], [bau[1] + (.6, 0, -4.2)], .22, "c_pintura", NEGRO, lados=6)          # moco
for p in (bau[1], bau[2], bau[3]):
    jarcia.barras([p], [(32.6, 0, 3.0)], .08, "c_hierro", JARCIA, lados=3)                              # barbiquejos
    for s in (1, -1):
        jarcia.barras([p], [(28.0, s * manga(28, 6), 6.5)], .06, "c_hierro", JARCIA, lados=3)
for s in (1, -1):
    arbol.barras([(36.0, 0, 12.2)], [(36.0, s * 6.0, 12.2)], .26, "c_pintura", NEGRO, lados=6)          # verga de cebadera
# estays
fo, ma, me = ejes["trinquete"], ejes["mayor"], ejes["mesana"]
for a, b in ((fo(23.5), bau[0] + (10, 0, 5.3)), (fo(23.5), bau[1]), (fo(38.5), bau[2]), (fo(48.0), bau[3]), (fo(51.0), bau[3]),
             (ma(23.5), (15.0, 0, 8.0)), (ma(39.0), fo(23.0)), (ma(49.0), fo(37.0)), (ma(54.0), fo(49.0)),
             (me(19.0), (-7.0, 0, 9.0)), (me(31.0), ma(23.0)), (me(40.0), ma(39.0)), (me(44.0), ma(47.0))):
    jarcia.barras([a], [np.array(b, float)], .1, "c_hierro", JARCIA, lados=3)
# cangreja: botavara sobre la toldilla y pico, donde va la enseña
arbol.barras([me(9.6)], [(-37.0, 0, 9.8)], .42, "c_pintura", NEGRO, lados=8)
pico = np.array((-33.5, 0, 21.0))
arbol.barras([me(15.5)], [pico], .3, "c_pintura", NEGRO, lados=8)
jarcia.barras([pico, pico, (-37.0, 0, 9.8)], [me(20.5), (-37.0, 0, 9.8), me(19.0)], .06, "c_hierro", JARCIA, lados=3)
# asta de proa
arbol.barras([(34.0, 0, 8.6)], [(34.4, 0, 12.6)], .1, "c_pintura", PALO, lados=6)

# ------------------------------------------------------------------ banderas


def pano(clave, p0, dirx, alto, ancho, forma="cuadra", onda=.14, fase=0.0):
    """Un paño colgado: p0 = esquina alta junto a la driza, dirx = sentido en que vuela, alto y ancho en m. Se ve por las dos caras."""
    u0, v0, u1, v1 = BD.uv(clave)
    d = np.asarray(dirx, float)
    d = d / np.linalg.norm(d)
    lat = np.cross((0, 0, 1.0), d)
    lat /= np.linalg.norm(lat)
    n = 4
    pts = []
    for i in range(n + 1):
        t = i / n
        o = p0 + d * ancho * t + lat * math.sin(fase + t * 5.0) * onda * t
        if forma == "gallardete":
            a, b = alto * (.5 - .5 * (1 - t * .9)), alto * (.5 + .5 * (1 - t * .9))
        else:
            a, b = 0.0, alto
        pts.append((o - (0, 0, a), o - (0, 0, b), (u0 + (u1 - u0) * t, v0 + (v1 - v0) * a / alto), (u0 + (u1 - u0) * t, v0 + (v1 - v0) * b / alto)))
    for (A, B, a, b), (C, D, c, e) in zip(pts[:-1], pts[1:]):
        flags.cuad([[B, D, C, A]], "barco_banderas", UV=[[b, e, c, a]])
        flags.cuad([[A, C, D, B]], "barco_banderas", UV=[[a, c, e, b]])


# líneas de señales: botavara -> pico -> topes de mesana, mayor y trinquete -> botalón, de popa a proa
tope = [ejes[n](h + .2) + (.3, 0, 0) for n, h in (("mesana", 44.8), ("mayor", 54.8), ("trinquete", 51.8))]
linea = [np.array((-37.0, 0, 10.2)), pico, tope[0], tope[1], tope[2], bau[3].astype(float)]
caidas = [.3, .5, .9, 1.2, 2.2]
puestos = []
for (a, b), flecha in zip(zip(linea[:-1], linea[1:]), caidas):
    L = float(np.linalg.norm(b - a))
    ts = np.linspace(0, 1, max(8, int(L / 3)) + 1)
    P = [a + (b - a) * t - (0, 0, flecha * 4 * t * (1 - t)) for t in ts]
    jarcia.barras(P[:-1], P[1:], .045, "c_lona", "#5c564a", lados=3)
    n = int((L - 1.0) / 1.55)
    for i in range(n):
        t = (i + .5) / n
        puestos.append(a + (b - a) * t - (0, 0, flecha * 4 * t * (1 - t)))
# de proa a popa siguiendo la secuencia; la segunda vuelta la repite
for k, p in enumerate(puestos[::-1]):
    clave = BD.EMPAVESADO[k % len(BD.EMPAVESADO)]
    gall = clave in BD.NUMS or clave in BD.ESPECIALES
    pano(clave, p + np.array((-.55, 0, 0)), (1, .12 * math.sin(k * 2.1), 0), .95 if gall else 1.15, 1.7 if gall else 1.25, "gallardete" if gall else "cuadra", fase=k * 1.7)
# enseña de 50 estrellas al pico, roda en el asta de proa y grímpola de mando en el tope mayor
pano("ensena", pico + (0, 0, -.1), (-1, .25, 0), 2.6, 4.2, onda=.4)
pano("jack", np.array((34.4, 0, 12.5)), (-1, .25, 0), 1.3, 1.8, onda=.2)
pano("2", tope[1] + (0, 0, 1.4), (-1, .25, 0), .7, 4.5, "gallardete", onda=.5)
print("banderas de señales:", len(puestos))

pz.guardar(oclusion=True, rayos=24, suelo=False)
