"""Casco del Constitution: forma, forro, portas, proa y popa. Lo carga gen.py con exec (comparte sus nombres).

Perfil de la roda, medido en la foto de Jarmak: (x, z) = (25.2, -0.4), (26.7, 1.35), (28.4, 3.3), (29.9, 5.2), (31.0, 6.9).
Popa, según la foto de Vin Catania (1986): espejo negro con molduras blancas, seis ventanas, águila, estrellas, rótulo y jardines.
"""
from PIL import Image, ImageDraw, ImageFont

# rótulos: fila 0, el del espejo (blanco sobre negro); fila 1, el de la pasarela (oscuro sobre blanco)
_im = Image.new("RGB", (1024, 256), "#141416")
_d = ImageDraw.Draw(_im)
_d.rectangle([0, 128, 1024, 256], fill="#eceae2")
for _fila, _txt, _col, _fuente, _tam in ((0, "CONSTITUTION", "#f0eee6", "timesbi.ttf", 112), (1, "USS CONSTITUTION", "#14161a", "arialbd.ttf", 92)):
    _f = ImageFont.truetype("C:/Windows/Fonts/" + _fuente, _tam)
    _d.text((512, 64 + 128 * _fila), _txt, font=_f, fill=_col, anchor="mm")
_im.save(AQUI / "tex" / "barco_rotulo.png")
pz.material("barco_rotulo", tipo="opaco", color="tex/barco_rotulo.png", color_vertice=True, lado_m=1.0, media=[.2, .2, .2], rugosidad_valor=.7)


def suave(x, xs, ys):
    """Interpolación cúbica de Catmull-Rom: curvas sin quiebros."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2)
    m = np.gradient(ys, xs)
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    return ((2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * h * m[i + 1])


def x_proa(z):
    return float(suave(z, [-2.2, -.4, 1.35, 3.3, 5.2, 6.9, 9.0], [23.6, 25.2, 26.7, 28.4, 29.9, 31.0, 31.9]))


def x_popa(z):
    return float(suave(z, [-2.2, 0, 2.6, 3.6, 4.6, 8.6], [-27.6, -28.8, -29.6, -30.6, -31.1, -32.2]))


U = [0, .03, .08, .16, .28, .42, .5, .6, .7, .78, .85, .9, .94, .97, .99, 1.0]
BU = [.62, .71, .82, .92, .985, 1.0, 1.0, .985, .945, .875, .765, .635, .47, .30, .14, .015]        # manga relativa a lo largo
SZ, SF = [-2.0, -1.0, 0.0, 1.2, 2.2, 3.05, 3.8, 4.55, 5.6, 6.4, 7.4], [.84, .935, .98, 1.0, 1.0, .99, .977, .955, .92, .89, .855]


def arrufo_u(u):
    return float(suave(u, [0, .12, .3, .5, .7, .85, 1.0], [1.25, .75, .2, 0, .12, .45, .95]))


def u_de(x, z=3.0):
    return float(np.clip((x - x_popa(z)) / (x_proa(z) - x_popa(z)), 0, 1))


def arrufo(x):
    return arrufo_u(u_de(x, 5.0))


def altura(u, z):
    """z de la línea de forro de altura nominal z en el punto u: sigue el arrufo por encima del agua."""
    return z + arrufo_u(u) * min(1.0, max(0.0, z / 4.0))


def forro(u, z, lado, fuera=0.0):
    zr = altura(u, z)
    x = x_popa(zr) + u * (x_proa(zr) - x_popa(zr))
    w = 6.65 * float(suave(u, U, BU)) * float(suave(z, SZ, SF))
    return np.array((x, lado * (w + fuera), zr))


def manga(x, z):
    return float(6.65 * suave(u_de(x, z), U, BU) * suave(z, SZ, SF))


NU = 44
us = .5 - .5 * np.cos(np.linspace(0, math.pi, NU)) * 1.0
us = .5 * us + .5 * np.linspace(0, 1, NU)
BANDAS = [(-2.0, -.9, ROJO), (-.9, -.15, ROJO), (-.15, .45, ROJO), (.45, 1.1, NEGRO), (1.1, 1.75, "#202124"), (1.75, 2.4, NEGRO), (2.4, 2.75, "#08080a"), (2.75, 3.05, NEGRO),
          (3.05, 3.55, BLANCO), (3.55, 4.05, "#dedbce"), (4.05, 4.55, BLANCO), (4.55, 5.05, NEGRO), (5.05, 5.35, "#08080a"), (5.35, 5.9, NEGRO), (5.9, 6.4, "#202124"), (6.4, 6.9, NEGRO)]


def malla_uv(m, pts, slot, color, voltear):
    """Rejilla pts[i][j] (i a lo largo, j hacia arriba) con normales suaves."""
    n, k = len(pts), len(pts[0])
    V = np.array(pts).reshape(-1, 3)
    F = []
    for i in range(n - 1):
        for j in range(k - 1):
            a, b, c, d = i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1
            F += [[a, c, b], [a, d, c]] if voltear else [[a, b, c], [a, c, d]]
    m.malla_suelta(V, F, slot, color, suave=45)


for lado in (1, -1):
    for z0, z1, col in BANDAS:
        zs = np.linspace(z0, z1, 3)
        malla_uv(casco, [[forro(u, z, lado) for z in zs] for u in us], "c_pintura", col, lado > 0)
# espejo de popa (negro) y roda
for u, sentido in ((0.0, -1), (1.0, 1)):
    for z0, z1, col in BANDAS:
        a, b, c, d = forro(u, z0, 1), forro(u, z0, -1), forro(u, z1, -1), forro(u, z1, 1)
        casco.cuad([[a, b, c, d] if sentido < 0 else [b, a, d, c]], "c_pintura", col if sentido > 0 or col in (ROJO,) else "#101113")
# cubierta a 5,6 m, cara interior de las amuras y regala
for a, b in zip(us[:-1], us[1:]):
    p, q, r, s = forro(b, 5.6, -1), forro(b, 5.6, 1), forro(a, 5.6, 1), forro(a, 5.6, -1)
    casco.cuad([[s, p, q, r]], "c_madera_tabla", CUBIERTA)
    for lado in (1, -1):
        p0, p1, p2, p3 = forro(a, 5.6, lado, -.32), forro(b, 5.6, lado, -.32), forro(b, 6.9, lado, -.32), forro(a, 6.9, lado, -.32)
        casco.cuad([[p0, p1, p2, p3] if lado > 0 else [p1, p0, p3, p2]], "c_pintura", "#cfc9b8")
        o2, o3 = forro(b, 6.9, lado), forro(a, 6.9, lado)
        r_ = [o3, o2, p2, p3]
        casco.cuad([r_ if lado < 0 else r_[::-1]], "c_pintura", NEGRO)


def linea(m, z, lado, g, col, u0=0.0, u1=1.0, fuera=.04, n=30, slot="c_pintura", lados=4):
    P = [forro(u, z, lado, fuera) for u in np.linspace(u0, u1, n)]
    m.barras(P[:-1], P[1:], g, slot, col, lados=lados)


for lado in (1, -1):
    linea(casco, 6.93, lado, .24, NEGRO, fuera=-.1)
    linea(casco, 6.4, lado, .08, "#d8d3c2")
    linea(casco, 4.98, lado, .22, NEGRO)
    linea(casco, 3.03, lado, .14, "#08080a")
    linea(casco, 2.55, lado, .2, NEGRO)
    # mesas de guarnición
    for x0, x1 in ((14.0, 20.5), (-9.0, -2.0), (-23.5, -18.5)):
        for x in np.arange(x0, x1 - .1, (x1 - x0) / 4):
            a, b = forro(u_de(x), 5.1, lado, .3), forro(u_de(x + (x1 - x0) / 4), 5.1, lado, .3)
            casco.barras([a], [b], .5, "c_pintura", NEGRO)


def bloque(m, x0, x1, y0, y1, z0, z1, slot, color):
    m.caja(M, x0, x1, z0, z1, -y1, -y0, slot, color, sin="")


M = Marco((0, 0, 0), (1, 0, 0))
# batería: 15 portas por banda, hueco negro, tapa abierta hacia arriba (blanca por dentro, roja no: en la foto se ven negras) y el cañón asomando
for i in range(15):
    x = -23.6 + i * 3.25
    u = u_de(x)
    for lado in (1, -1):
        du = .48 / 60.0
        q = [forro(u - du, 3.3, lado, .03), forro(u + du, 3.3, lado, .03), forro(u + du, 4.3, lado, .03), forro(u - du, 4.3, lado, .03)]
        casco.cuad([q if lado < 0 else [q[1], q[0], q[3], q[2]]], "c_negro", "#050506")
        a, b = forro(u - du, 4.32, lado, .05), forro(u + du, 4.32, lado, .05)
        t = [a, b, b + (0, lado * .5, .18), a + (0, lado * .5, .18)]
        casco.cuad([t], "c_pintura", NEGRO)
        casco.cuad([t[::-1]], "c_pintura", "#1b1c1f")
        c = forro(u, 3.72, lado)
        casco.barras([c - (0, lado * .2, 0)], [c + (0, lado * .42, 0)], .42, "c_hierro", "#101011", lados=10)
        casco.barras([c + (0, lado * .42, 0)], [c + (0, lado * .62, 0)], .5, "c_hierro", "#0c0c0d", lados=10)
for i in range(11):
    x = -19 + i * 3.7
    for lado in (1, -1):
        u = u_de(x)
        du = .45 / 60.0
        q = [forro(u - du, 5.75, lado, .03), forro(u + du, 5.75, lado, .03), forro(u + du, 6.4, lado, .03), forro(u - du, 6.4, lado, .03)]
        casco.cuad([q if lado < 0 else [q[1], q[0], q[3], q[2]]], "c_negro", "#050506")
        c = forro(u, 6.05, lado)
        casco.barras([c - (0, lado * .3, 0)], [c + (0, lado * .42, 0)], .34, "c_hierro", "#161617", lados=10)

# ------------------------------------------------------------------ popa
zs_ = lambda z: altura(0.0, z)
ancho = lambda z: float(forro(0.0, z, 1)[1])
popa_x = lambda z: x_popa(zs_(z))


def curva(z, g, col, comba=.28, fuera=.1, slot="c_pintura"):
    w = ancho(z) - .05
    P = [(popa_x(z) - fuera, y, zs_(z) + comba * (1 - (y / w) ** 2)) for y in np.linspace(-w, w, 17)]
    casco.barras(P[:-1], P[1:], g, slot, col)


curva(6.75, .16, BLANCO, .45)
curva(6.35, .1, BLANCO, .45)
curva(4.55, .24, BLANCO, .12, .16)
curva(3.85, .1, BLANCO, .1)
curva(3.25, .24, BLANCO, .1, .16)
for lado in (1, -1):
    for z0, z1 in ((6.75, 6.4), (6.35, 6.0), (4.55, 4.55), (3.25, 3.25)):
        P = [forro(u, z0 + (z1 - z0) * min(1, u / .12), lado, .07) for u in np.linspace(0, .13, 8)]
        casco.barras(P[:-1], P[1:], .14, "c_pintura", BLANCO)
for j in range(6):
    y = -3.0 + j * 1.2
    xx = popa_x(5.2) - .06
    z0, z1 = zs_(4.72), zs_(5.82)
    bloque(casco, xx - .1, xx + .6, y - .42, y + .42, z0, z1, "c_negro", "#101820")
    for dy in (-.47, .47):
        casco.barras([(popa_x(4.7) - .13, y + dy, z0 - .05)], [(popa_x(5.85) - .13, y + dy, z1 + .08)], .11, "c_pintura", BLANCO)
    casco.barras([(xx - .14, y - .47, z1 + .05)], [(xx - .14, y + .47, z1 + .05)], .09, "c_pintura", BLANCO)
    casco.barras([(xx - .14, y, z0)], [(xx - .14, y, z1)], .04, "c_pintura", BLANCO)
    casco.barras([(xx - .14, y - .4, (z0 + z1) / 2)], [(xx - .14, y + .4, (z0 + z1) / 2)], .04, "c_pintura", BLANCO)


def estrella(y, z, r, x):
    a = np.arange(10) * math.pi / 5
    rr = np.where(np.arange(10) % 2 == 0, r, r * .42)
    P = [(x, y + rr[i] * math.sin(a[i]), z + rr[i] * math.cos(a[i])) for i in range(10)]
    for i in range(10):
        casco.tri([[(x, y, z), P[(i + 1) % 10], P[i]]], "c_pintura", BLANCO)


for y in (-3.5, -2.5, -1.6, 1.6, 2.5, 3.5):
    estrella(y, zs_(6.1) + .12, .25, popa_x(6.1) - .14)
# águila blanca con las alas abiertas y escudo
xa, za = popa_x(6.2) - .18, zs_(6.15) + .15
for s in (1, -1):
    for k in range(5):
        casco.barras([(xa, s * .2, za + .2 - k * .09)], [(xa, s * (1.25 - k * .17), za + .42 - k * .2)], .13, "c_pintura", BLANCO)
casco.barras([(xa, 0, za - .4)], [(xa, 0, za + .35)], .34, "c_pintura", BLANCO, lados=8)
casco.barras([(xa, 0, za + .35)], [(xa - .1, .12, za + .62)], .18, "c_pintura", BLANCO, lados=8)
bloque(casco, xa - .22, xa - .15, -.18, .18, za - .3, za + .1, "c_pintura", "#2a3a6a")
# rótulo
xr, zr = popa_x(3.7) - .2, zs_(3.62)
q = [(xr, 2.7, zr - .08), (xr, -2.7, zr - .08), (xr - .03, -2.7, zr + .5), (xr - .03, 2.7, zr + .5)]
casco.cuad([q], "barco_rotulo", UV=[[(0, .5), (1, .5), (1, 0), (0, 0)]])
# jardines (galerías de las aletas) con sus ventanas
for lado in (1, -1):
    for u0, u1 in ((.012, .045), (.05, .083)):
        for z0, z1, fu, slot, col in ((4.65, 6.0, .42, "c_pintura", NEGRO), (4.55, 4.68, .55, "c_pintura", BLANCO), (6.0, 6.14, .55, "c_pintura", BLANCO), (4.9, 5.75, .45, "c_pintura", BLANCO),
                                      (4.98, 5.67, .47, "c_negro", "#101820")):
            d = .004 if col == BLANCO and z0 == 4.9 else (.008 if slot == "c_negro" else 0)
            q = [forro(u0 + d, z0, lado, fu), forro(u1 - d, z0, lado, fu), forro(u1 - d, z1, lado, fu), forro(u0 + d, z1, lado, fu)]
            casco.cuad([q if lado < 0 else [q[1], q[0], q[3], q[2]]], slot, col)
            if col == NEGRO:
                for z in (z0, z1):
                    r_ = [forro(u0, z, lado), forro(u1, z, lado), forro(u1, z, lado, fu), forro(u0, z, lado, fu)]
                    casco.cuad([r_], slot, col)
                    casco.cuad([r_[::-1]], slot, col)

# ------------------------------------------------------------------ proa: tajamar, volutas, beques, barandillas
# tajamar: plancha entre la roda del casco y el filo que sale por delante
perfil = [(-2.0, 23.9), (-.4, 25.8), (1.35, 27.7), (3.3, 29.9), (5.2, 32.0), (6.3, 33.4), (7.0, 34.2)]
for (z0, a0), (z1, a1) in zip(perfil[:-1], perfil[1:]):
    for lado in (1, -1):
        q = [(x_proa(z0) - .2, lado * .28, z0 + .0), (a0, lado * .14, z0), (a1, lado * .14, z1), (x_proa(z1) - .2, lado * .28, z1)]
        casco.cuad([q if lado < 0 else q[::-1]], "c_pintura", NEGRO if z0 > 0 else ROJO)
    casco.barras([(a0, 0, z0)], [(a1, 0, z1)], .34, "c_pintura", NEGRO if z0 > 0 else ROJO, lados=8)


def espiral(cx, cz, r, y, giro, col, g, slot="c_pintura", vueltas=1.6, fase=0.0, lado=1):
    n = 18
    P = []
    for i in range(n + 1):
        t = i / n
        a = fase + giro * t * vueltas * 2 * math.pi
        rr = r * (1 - .75 * t)
        P.append((cx + rr * math.cos(a), lado * y, cz + rr * math.sin(a)))
    casco.barras(P[:-1], P[1:], g, slot, col)


# voluta del billethead
for lado in (1, -1):
    espiral(34.15, 7.0, .72, .2, 1, "#e6dcc0", .2, fase=-math.pi / 2, lado=lado, vueltas=1.8)
casco.barras([(34.15, -.22, 7.0)], [(34.15, .22, 7.0)], .3, "c_dorado", "#d2ae4e", lados=10)


def cuerda(P, g, col, slot="c_pintura"):
    P = np.array(P, float)
    t = np.linspace(0, 1, len(P))
    s = np.linspace(0, 1, 18)
    Q = np.column_stack([suave(s, t, P[:, k]) for k in range(3)])
    casco.barras(Q[:-1], Q[1:], g, slot, col)


def borde(x, z):
    """Media anchura de la obra de la proa: la del casco hasta la roda; por delante, el tajamar."""
    return max(.2, manga(min(x, x_proa(z) - .5), min(z, 7.0)) + .08) if x < x_proa(z) - .5 else .2


for lado in (1, -1):
    # tres brazales blancos de las serviolas al billethead y el que baja por el tajamar (tablón de guirnaldas)
    cuerda([(26.0, lado * (borde(26, 6.9) + .05), 6.75), (27.6, lado * 3.3, 6.0), (30.0, lado * 2.0, 5.95), (32.3, lado * .85, 6.4), (34.0, lado * .25, 6.85)], .17, BLANCO)
    cuerda([(25.6, lado * (borde(25.6, 6.1) + .05), 6.2), (27.3, lado * 3.4, 5.25), (29.8, lado * 2.0, 5.15), (32.0, lado * .8, 5.7), (33.6, lado * .25, 6.35)], .15, BLANCO)
    cuerda([(24.8, lado * (borde(24.8, 4.6) + .05), 4.75), (27.4, lado * 3.0, 4.0), (29.5, lado * 1.4, 3.9), (31.2, lado * .4, 4.5), (32.8, lado * .2, 5.6)], .16, BLANCO)
    cuerda([(24.0, lado * (borde(24, 3.0) + .05), 3.15), (26.6, lado * 2.6, 2.7), (28.6, lado * 1.0, 2.8), (30.2, lado * .3, 3.6), (32.4, lado * .2, 5.3)], .13, BLANCO)
    # volutas talladas entre los dos brazales de abajo
    for k, (x, y, z) in enumerate(((27.0, 3.25, 3.55), (28.2, 2.4, 3.4), (29.3, 1.5, 3.5), (30.3, .85, 3.9), (31.3, .45, 4.65), (32.2, .3, 5.35))):
        espiral(x, z, .42, y + .12, 1 if k % 2 else -1, BLANCO, .09, lado=lado, fase=k * 1.3)
    # barraganetes de los beques
    for x, y in ((28.0, 2.9), (29.2, 2.25), (30.5, 1.6), (31.7, 1.05)):
        casco.barras([(x, lado * (y + .1), 4.2)], [(x + .25, lado * y, 6.2)], .12, "c_pintura", NEGRO)
    # serviolas y anclas
    casco.barras([forro(u_de(25.5), 6.3, lado)], [(29.0, lado * 7.0, 7.9)], .5, "c_pintura", NEGRO)
    casco.barras([(28.3, lado * 6.0, 7.3)], [(28.3, lado * 5.4, 2.2)], .3, "c_hierro", "#141414", lados=8)
    casco.barras([(28.3, lado * 5.9, 7.0), (28.3, lado * 4.9, 7.0)], [(28.3, lado * 5.9, 7.0), (28.3, lado * 6.9, 7.0)], .2, "c_madera", "#2a2018")
    cuerda([(28.3, lado * 6.7, 3.3), (28.3, lado * 6.0, 2.4), (28.3, lado * 5.4, 2.1), (28.3, lado * 4.8, 2.4), (28.3, lado * 4.1, 3.3)], .24, "#141414", "c_hierro")
# suelo de rejilla de los beques
for lado in (1, -1):
    q = [(27.0, 0, 5.5), (33.0, 0, 5.9), (30.0, lado * 1.8, 5.6), (27.0, lado * 3.4, 5.4)]
    casco.cuad([q if lado > 0 else q[::-1]], "c_madera_tabla", "#4a3d30")
    casco.cuad([q[::-1] if lado > 0 else q], "c_madera_tabla", "#2e261e")
# timón y marcas de calado
bloque(casco, x_popa(0) - 1.1, x_popa(0) + .1, -.2, .2, -2.0, 2.6, "c_pintura", NEGRO)
# coys (sacos blancos) colgados a popa, como en la foto de 1986
for j in range(5):
    y = -2.4 + j * 1.2
    casco.barras([(-32.5, y, 7.55)], [(-32.5, y, 7.15)], .3, "c_lona", "#e8e6de", lados=8)
