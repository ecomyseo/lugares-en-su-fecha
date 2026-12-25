"""Miller Outdoor Theatre, tal como estaba antes de la reforma de 1996. Uso: python gen.py"""
import math
import sys

import numpy as np

sys.path.insert(0, "D:/dev/hermann-park-1994/salida/monumentos")
from comun import *  # noqa: E402,F403

pz = Pieza("teatro")
CORTEN, OSCURO, NERVIO = "#7d4230", "#2a1c17", "#3a2620"
AC = "c_acero"

# ---------------------------------------------------------------- ejes: A = punta delantera; u hacia el fondo; v lateral
u = np.array([.475, -.880, 0.0])
v = np.array([.880, .475, 0.0])
k = np.array([0.0, 0.0, 1.0])
A0 = np.array([198.0, -235.0, 0.0])
Z0 = 13.0                                                    # suelo al pie del escenario (lidar 2001)


def P(a, l, h=0.0):
    """a metros hacia el fondo desde la punta, l metros a la derecha, h sobre Z0."""
    return A0 + u * a + v * l + k * (Z0 + h)


def S(a, l, dz=0.0):
    """Igual, pero apoyado en el terreno."""
    q = P(a, l)
    q[2] = cota(q[0], q[1]) + dz
    return q


def marco(a, l, mira):
    """Marco vertical en (a, l); mira: 'frente' (al público), 'atras', 'izq', 'der'."""
    d = {"frente": v, "atras": -v, "izq": u, "der": -u}[mira]
    q = P(a, l)
    return Marco(q, d[:2])


# ---------------------------------------------------------------- cubierta
A = P(0, 0, 22.0)
D = P(40, 0, 17.0)
B = P(50, -34, 2.0)
C = P(50, 34, 2.0)
cub = pz.malla("cubierta")


def viga(m, a, b, ancho, canto, color):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    d /= np.linalg.norm(d)
    x = np.cross(d, k if abs(d[2]) < .95 else u)
    x /= np.linalg.norm(x)
    y = np.cross(x, d)
    q = [(-ancho / 2, -canto / 2), (ancho / 2, -canto / 2), (ancho / 2, canto / 2), (-ancho / 2, canto / 2)]
    for i in range(4):
        (p0, p1), (r0, r1) = q[i], q[(i + 1) % 4]
        fuera = x * (p0 + r0) + y * (p1 + r1)
        placa(m, [a + x * p0 + y * p1, a + x * r0 + y * r1, b + x * r0 + y * r1, b + x * p0 + y * p1], AC, color, arriba=fuera)
    for p, s in ((a, -1), (b, 1)):
        placa(m, [p + x * i + y * j for i, j in q], AC, color, arriba=d * s)


for lado, (X, borde) in enumerate(((B, -34), (C, 34))):
    n = np.cross(X - A, D - A)
    n /= np.linalg.norm(n)
    if n[2] < 0:
        n = -n
    g = n * .55
    placa(cub, [A, X, D], AC, "#5a382c", arriba=n)                                   # chapa exterior
    placa(cub, [A - g, X - g, D - g], AC, OSCURO, arriba=-n)                         # cara inferior
    # cantos
    for p, q, r in ((A, X, D), (X, D, A), (D, A, X)):
        fuera = (p + q) / 2 - r
        placa(cub, [p, q, q - g, p - g], AC, CORTEN, arriba=fuera)
    # nervios de la chapa, paralelos a la cumbrera, por arriba y por debajo
    paso = .62
    lon = np.linalg.norm(X - D)
    for i in range(1, int(lon / paso)):
        t = i / (lon / paso)
        p0, p1 = D + (X - D) * t, A + (X - A) * t
        with cub.en(0):
            viga(cub, p0 + n * .05, p1 + n * .05, .07, .09, "#6a3c2c")
            viga(cub, p0 - g - n * .05, p1 - g - n * .05, .10, .11, NERVIO)
    # vigas de borde
    viga(cub, A, X, 1.0, 1.25, CORTEN)
    viga(cub, X, D, .9, 1.1, CORTEN)
    viga(cub, A + n * .2, D + n * .2, .7, .8, CORTEN)
    # celosía vista por fuera (diagonales cruzadas)

    def en(s, t):
        """s: de la cumbrera (A-D) hacia el apoyo X; t: de delante atrás."""
        return A + (D - A) * t * (1 - s) + (X - A) * s + n * .42

    with cub.en(0, 1):
        for t0 in (.0, .34, .67, 1.0):
            viga(cub, en(0, t0), en(1, t0), .34, .55, "#6e3a29")
        for t0, t1 in ((0, .67), (.34, 0), (.34, 1), (.67, .34), (1, .34), (.67, 1)):
            viga(cub, en(0, t0), en(.72, t1), .24, .4, "#6e3a29")
        for s in (.28, .55):
            viga(cub, en(s, 0), en(s, 1), .2, .3, "#6e3a29")
    # apoyo: bloque de hormigón inclinado y rótula
    suelo = cota(X[0], X[1])
    f = Marco((X[0], X[1], suelo), (u[0], u[1]))
    for i in range(6):
        h = (X[2] - .75 - suelo)
        cub.caja(f, -2.2 + i * .16, 2.2 - i * .16, h * i / 6, h * (i + 1) / 6, -1.8 + i * .14, 1.8 - i * .14, "c_hormigon", "#c2bcae", sin="", bisel=.03)
    viga(cub, X - k * .75 - u * .5, X - k * .75 + u * .5, .7, .5, "#4a302a")
# cumbrera y canto delantero
viga(cub, A, D, 1.0, 1.0, CORTEN)

# cierre posterior triangular entre la cumbrera y las alas, sobre la caja de escena
placa(cub, [D, P(48, -15, 9.0), P(48, 15, 9.0)], AC, OSCURO, arriba=u)

# butacas colgadas boca abajo del techo como reflectores acústicos (supuesto que seguían en 1994)
techo = pz.malla("butaca_techo", instancias=[], sombra=False, distancia_max=90)
techo.caja(Marco((0, 0, 0), (1, 0)), -.24, .24, -.08, 0, -.22, .22, "c_pintura", "#c85a2a", sin="", bisel=.03)
techo.caja(Marco((0, 0, 0), (1, 0)), -.22, .22, -.48, -.06, -.24, -.17, "c_pintura", "#c85a2a", sin="", bisel=.03)
inst = []
giro_butaca = math.degrees(math.atan2(v[1], v[0]))
for X in (B, C):
    for s in np.arange(.08, .5, .045):
        for t in np.arange(.15, .8, .035):
            q = A + (D - A) * t * (1 - s) + (X - A) * s
            n = np.cross(X - A, D - A)
            n /= np.linalg.norm(n)
            n = -n if n[2] < 0 else n
            q = q - n * .72
            if int(s * 1000 + t * 777) % 3 == 0:
                inst.append((q[0], q[1], q[2], giro_butaca, 1))
pz.inst["butaca_techo"] = [[round(float(a), 3) for a in i] for i in inst]

# puente de focos colgado y altavoces
foco = pz.malla("puente_focos")
for dz in (0.0, 1.3):
    viga(foco, P(9, -12.5, 10.6 + dz), P(9, 12.5, 10.6 + dz), .12, .12, "#2c2c2c")
    viga(foco, P(10.2, -12.5, 10.6 + dz), P(10.2, 12.5, 10.6 + dz), .12, .12, "#2c2c2c")
for i, l in enumerate(np.arange(-12.5, 12.6, 1.25)):
    viga(foco, P(9, l, 10.6), P(9, l, 11.9), .07, .07, "#2c2c2c")
    if l < 12:
        viga(foco, P(9, l, 10.6), P(9, l + 1.25, 11.9), .05, .05, "#2c2c2c")
    foco.caja(Marco(P(8.85, l, 10.2), v[:2]), -.16, .16, 0, .32, -.2, .2, "c_hierro", "#181818", sin="", bisel=.05)
for l in (-13.4, 13.4):
    foco.caja(Marco(P(9.5, l, 8.6), v[:2]), -.45, .45, 0, 2.4, -.4, .4, "c_pintura", "#1c1c1e", sin="", bisel=.08)
    viga(foco, P(9.5, l, 11), P(9.5, l, 16.5), .12, .12, "#202020")

# ---------------------------------------------------------------- caja de escena (frente en a = 36,5)
caja = pz.malla("caja_escena")
FR, FONDO, ANCHO, ALTO = 36.5, 53.5, 25.0, 22.0
REV = "#4c352c"


def paño(m, p0, p1, h0, h1, color, nervios=.55):
    """Pared de chapa nervada entre dos puntos (a, l), vista desde la derecha de p0 -> p1."""
    q0, q1 = P(*p1), P(*p0)
    f = Marco((q0[0], q0[1], Z0), (q1 - q0)[:2])
    L = float(np.linalg.norm((q1 - q0)[:2]))
    m.plano(f, 0, L, h0, h1, 0, AC, color)
    with m.en(0, 1):
        m.cajas(f, [(a, a + .09, h0, h1, 0, .09) for a in np.arange(.2, L, nervios)], AC, color)
    return f, L


# vista desde fuera: el primer punto queda a la izquierda
paño(caja, (FONDO, ANCHO / 2), (FONDO, -ANCHO / 2), 0, ALTO, REV)
paño(caja, (FR, ANCHO / 2), (FONDO, ANCHO / 2), 0, ALTO, REV)
paño(caja, (FONDO, -ANCHO / 2), (FR, -ANCHO / 2), 0, ALTO, REV)
# frente con la boca de 18,3 x 7,9 m sobre el escenario (1,2 m)
f = Marco(P(FR, ANCHO / 2), -v[:2])
boca = Hueco(ANCHO / 2, 1.2, 18.3, 7.9, prof=.9)
caja.muro(f, 0, ANCHO, 0, ALTO, [boca], AC, "#2e211c")
with caja.en(0, 1):
    caja.cajas(f, [(a, a + .12, 9.4, ALTO, 0, .1) for a in np.arange(.3, ANCHO, .7)], AC, "#2e211c")
    caja.cajas(f, [(a, a + .14, 0, 9.3, 0, .22) for a in (.4, 1.3, 2.2, ANCHO - 2.34, ANCHO - 1.44, ANCHO - .54)], AC, "#8a5638")
T = [P(FR, -ANCHO / 2, ALTO), P(FR, ANCHO / 2, ALTO), P(FONDO, ANCHO / 2, ALTO), P(FONDO, -ANCHO / 2, ALTO)]
placa(caja, T, "c_cubierta_clara", "#d8d8d2")

# escenario, fondo, telón rojo recogido y bambalinas
esc = pz.malla("escenario")
fe = Marco(P(FR, 9.15), -v[:2])                              # a: a lo ancho; c: hacia el público
esc.caja(fe, 0, 18.3, 0, 1.2, -13.7, 1.6, "c_madera_tabla", "#4a382a", sin="")
esc.plano(fe, -.5, 18.8, 1.2, 9.4, -13.6, "c_lona", "#1a1414")
esc.plano(fe, 1.5, 16.8, 1.3, 8.0, -13.4, "c_lona", "#7d8ea6")
for lado in (0, 1):
    for i in range(12):
        a = (i * .28 + .15) if lado == 0 else 18.3 - (i * .28 + .15)
        esc.torno(fe.p(a, 1.2, -1.0), [(.2, 0), (.15, 4), (.19, 7.9)], "c_lona", "#8e1b1b", n=8)
for c in (-1.3, -5.5, -9.5):
    esc.caja(fe, -.2, 18.5, 7.9, 9.3, c - .1, c, "c_lona", "#6e1616" if c > -2 else "#141010", sin="")

# foso de orquesta: hueco limitado por un antepecho curvo de hormigón
foso = pz.malla("foso")
arco = [(FR - 1.7 - 3.6 * math.cos(t), 10.5 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 25)]
for (a0, l0), (a1, l1) in zip(arco[:-1], arco[1:]):
    p0, p1 = S(a0, l0), S(a1, l1)
    n = np.cross(p1 - p0, k)
    fuera = n if n @ (-u) > 0 else -n
    fuera /= np.linalg.norm(fuera)
    g = fuera * .3
    placa(foso, [p0 + g, p1 + g, p1 + g + k * .95, p0 + g + k * .95], "c_hormigon", "#bcb6a8", arriba=fuera)
    placa(foso, [p0, p1, p1 + k * .95, p0 + k * .95], "c_hormigon", "#8d887c", arriba=-fuera)
    placa(foso, [p0 + k * .95, p1 + k * .95, p1 + g + k * .95, p0 + g + k * .95], "c_hormigon", "#cfc9bb")

# ---------------------------------------------------------------- cuerpos bajos (camerinos, aseos y puesto de comida)
anex = pz.malla("anexos")
for a0, a1, l0, l1 in ((43, 56, -30.5, -13.0), (43, 56, 13.0, 30.5)):
    h = 4.2
    paño(anex, (a1, l1), (a1, l0), 0, h, "#6b4636", .4)
    paño(anex, (a0, l0), (a0, l1), 0, h, "#6b4636", .4)
    paño(anex, (a0, l1), (a1, l1), 0, h, "#6b4636", .4)
    paño(anex, (a1, l0), (a0, l0), 0, h, "#6b4636", .4)
    placa(anex, [P(a0, l0, h), P(a0, l1, h), P(a1, l1, h), P(a1, l0, h)], "c_cubierta_clara", "#e8e8e2")
    f = Marco(P(a0, l1), -v[:2])
    for x in (2.0, 6.0, 13.0):
        anex.caja(f, x, x + 1.1, 0, 2.3, .09, .14, "c_pintura", "#2b2320")
        anex.caja(f, x + .88, x + .94, 1.0, 1.06, .14, .2, "c_acero", "#b8b8b8")
# mostrador del puesto de comida (cuerpo de la derecha)
f = Marco(P(43, 30.5), -v[:2])
anex.caja(f, 7.5, 12.0, 1.0, 2.5, .1, .12, "c_negro", "#141414")
anex.caja(f, 7.4, 12.1, .95, 1.08, .1, .55, "c_acero", "#a9aaa8", sin="")

# máscaras de Harry Fulcher y rótulo, en el muro exterior del puesto de comida
masc = pz.malla("mascaras")
fm = Marco(P(55.5, 30.62), -u[:2])


def mascara(cx, cy, color, risa):
    e = []
    n = 24
    pts = [(cx + .95 * math.cos(t) * (1 - .18 * max(0, -math.sin(t))), cy + 1.2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    cen = fm.p(cx, cy, .42)
    for i in range(n):
        p0, p1 = fm.p(*pts[i], .14), fm.p(*pts[(i + 1) % n], .14)
        masc.tri([[cen, p0, p1]], "c_pintura", color)
    for s in (-1, 1):
        ojo = [(cx + s * .38 + .22 * math.cos(t), cy + .3 + .10 * math.sin(t) + (.07 if risa else -.07) * math.cos(t) * s) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
        masc.tri([[fm.p(cx + s * .38, cy + .3, .45), fm.p(*ojo[i], .4), fm.p(*ojo[(i + 1) % 10], .4)] for i in range(10)], "c_negro", "#101010")
    xs = np.linspace(-.5, .5, 9)
    q = lambda x, d: (cx + x, cy - .45 + (1 if risa else -1) * (x * x * 1.1 - .12) - d)
    for x0, x1 in zip(xs[:-1], xs[1:]):
        g0, g1 = .05 + .2 * (1 - (2 * x0) ** 2), .05 + .2 * (1 - (2 * x1) ** 2)
        placa(masc, [fm.p(*q(x0, 0), .45), fm.p(*q(x1, 0), .45), fm.p(*q(x1, g1), .45), fm.p(*q(x0, g0), .45)], "c_negro", "#101010", arriba=fm.n)


mascara(5.2, 3.3, "#f07a1e", True)
mascara(6.7, 2.7, "#1fb5ad", False)
letras, prop = rotulo(pz, "letrero", ["Miller Outdoor Theatre"], "#f2efe6", 128, negrita=True)
cartel(masc, fm, 6 - .42 * prop / 2, .7, .42 * prop, .42, .2, letras)

# ---------------------------------------------------------------- butacas: 1750, en abanico con dos pasillos
CENTRO_A = 52.0
sitios = []
for fila in range(40):
    r = 20.5 + fila * .92
    medio = math.radians(36)
    paso = .56 / r
    for t in np.arange(-medio, medio + 1e-6, paso):
        if abs(abs(t) - math.radians(12)) * r < .75:
            continue
        a, l = CENTRO_A - r * math.cos(t), r * math.sin(t)
        if a < 4 or a > FR - 7.0 + 4 * (l / 25) ** 2 or abs(l) > 29:
            continue
        q = S(a, l)
        # la butaca mira al escenario (su frente es -y antes de girar)
        d = P(CENTRO_A, 0) - P(a, l)
        g = math.degrees(math.atan2(d[1], d[0])) + 90
        sitios.append((round(float(q[0]), 3), round(float(q[1]), 3), round(float(q[2]), 3), round(g, 2), 1))
sitios = sitios[:1750]
but = pz.malla("butaca", instancias=sitios, colision="simple", distancia_max=160)
o = Marco((0, 0, 0), (1, 0))                                  # a = x, b = z, c = -y (el frente)
NAR = "#c9461f"
with but.en(0):
    but.caja(o, -.235, .235, .40, .455, -.16, .24, "c_pintura", NAR, sin="")
    but.caja(o, -.23, .23, .50, .86, -.245, -.185, "c_pintura", NAR, sin="")
    but.caja(o, -.03, .03, 0, .50, -.2, -.12, "c_hierro", "#3a3a3a", sin="")
with but.en(1):
    but.caja(o, -.235, .235, .40, .455, -.16, .24, "c_pintura", NAR, sin="")
    but.caja(o, -.23, .23, .46, .86, -.245, -.185, "c_pintura", NAR, sin="")
with but.en(2):
    but.plano(o, -.23, .23, .40, .86, -.2, "c_pintura", NAR)
print("butacas:", len(sitios))

# ---------------------------------------------------------------- Oliver Twist, junto a la puerta del escenario
oli = pz.malla("oliver_twist")
x, y = 244.0, -256.0
z = cota(x, y)
oli.caja(Marco((x, y, z), (1, 0)), -.405, .405, 0, .25, -.405, .405, "c_hormigon", "#cfc8b8", sin="", bisel=.06)
e = figura(1.37, (x, y, z + .25), giro=-110, brazos="ofrece")
m_ = arr(x, y, z + .25)
e.elipse(m_ + arr(-.24, .09, .9), (.13, .13, .065), .01)        # cuenco
e.cono(m_ + arr(-.24, .09, .92), m_ + arr(-.19, .02, 1.04), .012, .018, .01)   # cuchara
esculpe(oli, e, "c_bronce", "#3b2c20", (.022, .045, .09))

# ---------------------------------------------------------------- Atropos Key, en lo alto de la colina
atr = pz.malla("atropos_key")
x, y = 174.0, -184.0
z = cota(x, y) - .05
g = Marco((x, y, z), (v[0], v[1]))
for i, (w, h0, h1) in enumerate(((1.15, 0, .25), (1.0, .25, .55))):
    atr.caja(g, -w, w, h0, h1, -.6 + i * .08, .6 - i * .08, "c_pizarra", "#222326", sin="", bisel=.03)
BR, GR = "#69744a", .09


def chapa(pts):
    """Pieza plana de bronce (a, b) con grueso."""
    for c, s in ((GR, 1), (-GR, -1)):
        placa(atr, [g.p(a, b, c) for a, b in pts], "c_bronce", BR, arriba=g.n * s)
    cen = np.mean(pts, 0)
    for p0, p1 in zip(pts, pts[1:] + pts[:1]):
        med = (np.array(p0) + p1) / 2 - cen
        placa(atr, [g.p(*p0, GR), g.p(*p1, GR), g.p(*p1, -GR), g.p(*p0, -GR)], "c_bronce", BR, arriba=g.u * med[0] + g.k * med[1])


for s in (-1, 1):
    chapa([(s * .28, .55), (s * .46, .55), (s * .40, 1.30), (s * .24, 1.30)])
# rombo calado: anillo entre el contorno y el óvalo interior
N = 32
fuera = [(0, 2.48), (.42, 2.22), (.98, 1.78), (.42, 1.30), (0, 1.25), (-.42, 1.30), (-.98, 1.78), (-.42, 2.22)]
ang = np.linspace(math.pi / 2, math.pi / 2 - 2 * math.pi, N, endpoint=False)


def rayo(t):
    d = np.array([math.cos(t), math.sin(t)])
    o_ = np.array([0, 1.78])
    for p0, p1 in zip(fuera, fuera[1:] + fuera[:1]):
        M = np.column_stack([d, np.subtract(p0, p1)])
        if abs(np.linalg.det(M)) > 1e-9:
            r, s = np.linalg.solve(M, np.subtract(p0, o_))
            if r > 0 and -1e-9 <= s <= 1 + 1e-9:
                return tuple(o_ + d * r)
    return tuple(o_ + d)


Q = [rayo(t) for t in ang]
I_ = [(.45 * math.cos(t), 1.79 + .42 * math.sin(t)) for t in ang]
for i in range(N):
    j = (i + 1) % N
    chapa([I_[i], Q[i], Q[j], I_[j]])
for b in (1.62, 1.76, 1.90):
    chapa([(-.30, b), (.30, b), (.30, b + .06), (-.30, b + .06)])
chapa([(-.035, 1.55), (.035, 1.55), (.035, 2.2), (-.035, 2.2)])
bola = Escultura().elipse(g.p(0, 1.50), (.11, .11, .11), .01)
esculpe(atr, bola, "c_bronce", BR, (.02, .04, .08))
# copa en punta de estrella
for s in (-1, 1):
    chapa([(0, 2.45), (s * .08, 2.48), (s * .24, 2.82), (s * .12, 2.90)])
for t in np.linspace(math.radians(5), math.radians(175), 11):
    c0 = np.array([0, 2.90])
    d, p = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
    chapa([tuple(c0 + d * .13 - p * .05), tuple(c0 + d * (.45 if math.sin(t) > .99 else .40)), tuple(c0 + d * .13 + p * .05)])

pz.guardar()
