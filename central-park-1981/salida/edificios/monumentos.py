"""Los edificios que se reconocen: silueta y fachada propias. Cada función recibe F (marco del solar)."""
import numpy as np

from base import (ALMOHADILLA, ARRIBA, AZOTEA, BLANCO, COBRE, HORMIGON, LADRILLO, LISO, LOD, LONA, METAL, PIEDRA, PIZARRA, SILLAR, Muro, cono,
                  deposito, encoge, faldon, ngono, plano, poste, quad, rect, tinte, tri, uv_ven, v_pz, xy)
from fachadas import P_, T, Est, azotea_cosas, bloque, bordes, caliza, ladrillo, pared, toldo

VERDIN = (118, 158, 138)


class F:
    """Solar en coordenadas locales: s a lo largo del frente (0..1), t desde el frente hacia el fondo (0..1)."""

    def __init__(self, caja, lado, ctx):
        self.u0, self.u1, self.v0, self.v1 = caja
        self.lado, self.ctx = lado, ctx
        self.zs = ctx["zs"]
        self.rng = ctx["rng"]
        du, dv = self.u1 - self.u0, self.v1 - self.v0
        self.W, self.D = (dv, du) if lado == "S" else (du, dv)

    def uv(self, s, t):
        du, dv = self.u1 - self.u0, self.v1 - self.v0
        if self.lado == "S":        # edificio de Central Park South: mira al norte (+u)
            return self.u1 - t * du, self.v0 + s * dv
        if self.lado == "O":        # Central Park West: mira al este (+v)
            return self.u0 + s * du, self.v1 - t * dv
        return self.u0 + s * du, self.v0 + t * dv   # Quinta: mira al oeste (-v)

    def R(self, s0, s1, t0, t1):
        a, b = self.uv(s0, t0), self.uv(s1, t1)
        return rect(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]))

    def C(self, s, t):
        return xy(*self.uv(s, t))

    def Z(self, h):
        return self.zs + h

    def blq(self, s0, s1, t0, t1, h0, h1, est, **kw):
        p = self.R(s0, s1, t0, t1)
        kw.setdefault("planta_baja", h0 < 1)
        bloque(p, self.Z(h0) - (1.0 if h0 < 1 else 0), self.Z(h1), est, self.ctx, **kw)
        return p

    def frente(self, t=0.0):
        """Muro del frente principal (antihorario visto desde arriba)."""
        a, b = self.C(0, t), self.C(1, t)
        mu = Muro(a, b)
        if mu.n[:2] @ self.ctx["frente"] < 0:
            mu = Muro(b, a)
        return mu


def mansarda(p, z, alto, entra, col, k=COBRE, buhardillas=True, cresta=True, est=None, filas=1):
    """Mansarda con buhardillas: la marca de la Plaza, el Pierre, el Dakota..."""
    q = encoge(p, entra)
    faldon(p, q, z, z + alto, k, col)
    plano(q, z + alto, k, col)
    if LOD[0] == 2:
        return q
    trim = est.trim if est else P_(PIEDRA, (205, 196, 176))
    for a, b in bordes(q):
        mu = Muro(a, b)
        mu.caja(0, mu.L, z + alto, z + alto + 0.35, -0.15, 0.15, col, k=COBRE, caras="fkt")
    if buhardillas and LOD[0] < 2:
        for a, b in bordes(p):
            mu = Muro(a, b)
            for f in range(filas):
                zz = z + 0.5 + f * alto * 0.42
                d = -entra * (0.5 + f * alto * 0.42) / alto
                paso = 3.4 if f == 0 else 5.2
                n = int((mu.L - 2) / paso)
                for i in range(n):
                    c = (mu.L - n * paso) / 2 + (i + 0.5) * paso
                    w, h = (1.5, 2.1) if f == 0 else (1.0, 1.3)
                    mu.caja(c - w / 2 - 0.18, c + w / 2 + 0.18, zz, zz + h + 0.2, d - 0.9, d + 0.12, trim)
                    mu.plana(c - w / 2, c + w / 2, zz + 0.1, zz + h, 2, int(i % 8), d=d + 0.13)
                    pts = [mu.P(c - w / 2 - 0.25, zz + h + 0.2, d + 0.2), mu.P(c + w / 2 + 0.25, zz + h + 0.2, d + 0.2),
                           mu.P(c, zz + h + 0.95, d + 0.2)]
                    tri("ed_piezas", pts, [(0, v_pz(PIEDRA, 0)), (0.1, v_pz(PIEDRA, 0)), (0.05, v_pz(PIEDRA, 0.4))], trim)
                    atras = [mu.P(c - w / 2 - 0.25, zz + h + 0.2, d - 1.2), mu.P(c + w / 2 + 0.25, zz + h + 0.2, d - 1.2),
                             mu.P(c, zz + h + 0.95, d - 1.2)]
                    for x, y in ((0, 2), (2, 1)):
                        quad("ed_piezas", [pts[x], pts[y], atras[y], atras[x]],
                             [(0, v_pz(k, 0)), (0.1, v_pz(k, 0)), (0.1, v_pz(k, 0.5)), (0, v_pz(k, 0.5))], col, ARRIBA)
    return q


def chimenea(c, z, alto, w, col):
    g = ngono(c, w, 4, np.pi / 4 + 0.5044)
    faldon(g, g, z, z + alto, PIEDRA, col)
    faldon(ngono(c, w * 1.15, 4, np.pi / 4 + 0.5044), ngono(c, w * 1.15, 4, np.pi / 4 + 0.5044), z + alto, z + alto + 0.4, PIEDRA, col)
    plano(ngono(c, w * 1.15, 4, np.pi / 4 + 0.5044), z + alto + 0.4, AZOTEA, P_(AZOTEA, (40, 36, 34)))


def aguja(c, z, alto, r, col):
    if LOD[0] < 2:
        cono(c, r, z, z + alto * 0.55, 8, COBRE, col, r1=r * 0.25)
        poste(c, z + alto * 0.55, z + alto, max(0.06, r * 0.12), col, k=COBRE)
        for k in (0.62, 0.74):
            cono(c, r * 0.4, z + alto * k, z + alto * k + r * 0.5, 6, COBRE, col)
    else:
        cono(c, r, z, z + alto * 0.8, 4, COBRE, col)


def pinaculos(p, z, alto, col, paso=4.0):
    if LOD[0] > 0:
        return
    for a, b in bordes(p):
        mu = Muro(a, b)
        n = max(1, int(mu.L / paso))
        for i in range(n):
            s = (i + 0.0) * mu.L / n
            c = mu.P(s, 0, -0.2)[:2]
            poste(c, z, z + alto * 0.7, 0.28, col, k=PIEDRA)
            cono(c, 0.34, z + alto * 0.7, z + alto, 4, PIEDRA, col)


# ====================================================================== Central Park South y calle 59
def plaza(f):
    e = caliza(1, k=LADRILLO, col=T(LADRILLO, (232, 224, 206)), kb=ALMOHADILLA, colb=T(ALMOHADILLA, (228, 218, 198)), fh=3.45, bay=2.9, ww=1.2,
               wh=2.0, base_pisos=3, cintas=(4, -1, -3), cornisa=(1.1, 1.3), aire=0.05)
    cob = P_(COBRE, VERDIN)
    f.blq(0.02, 0.98, 0.02, 0.98, 0, 61, e, peto=0.6, azotea=False)
    q = mansarda(f.R(0.02, 0.98, 0.02, 0.98), f.Z(61), 13, 6.0, cob, est=e, filas=2)
    plano(q, f.Z(74), COBRE, cob)
    for s in (0.035, 0.965):                      # torreones redondos de las esquinas con cono verde
        for t in (0.05, 0.95):
            c = f.C(s, t)
            g = ngono(c, 4.2, 14)
            for a, b in bordes(g):
                pared(Muro(a, b), f.Z(17), f.Z(63), e.copia(bay=1.85, ww=0.95, cornisa=(0.5, 0.8), cintas=(1, -1), base_pisos=0), 1, f.zs, f.rng, planta_baja=False)
            cono(c, 4.7, f.Z(63), f.Z(76), 14, COBRE, cob, r1=0.6)
            aguja(c, f.Z(76), 5, 0.6, cob)
    for s in (0.25, 0.5, 0.75):                   # frontones altos del frente al parque y chimeneas
        p = f.blq(s - 0.07, s + 0.07, 0.015, 0.16, 61, 68, e, peto=0, azotea=False, cornisa=False)
        mansarda(p, f.Z(68), 8, 3.0, cob, buhardillas=False, est=e)
    for s in (0.14, 0.37, 0.63, 0.86):
        chimenea(f.C(s, 0.3), f.Z(72), 9, 1.3, e.trim)
    azotea_cosas(f.R(0.2, 0.8, 0.3, 0.7), f.Z(74), e, f.rng, n_dep=0, casetones=2)


def park_lane(f):
    e = caliza(1, fh=3.15, bay=3.4, ww=1.9, wh=1.6, fila=1, cornisa=(0.15, 0.6), base_pisos=3, aire=0.02, dintel=False, lejos=4)
    f.blq(0, 1, 0, 1, 0, 14, e)
    f.blq(0.06, 0.94, 0.08, 0.92, 14, 130, e, cornisa=False, peto=0, azotea=False)
    f.blq(0.06, 0.94, 0.08, 0.92, 130, 139, e.copia(fh=8.5, wh=6.5, bay=3.4, ww=2.4, fila=2, sill=1.0), peto=1.2)
    azotea_cosas(f.R(0.15, 0.85, 0.2, 0.8), f.Z(139), e, f.rng, n_dep=0, casetones=2)


def st_moritz(f):
    e = ladrillo((184, 158, 120), fh=3.0, bay=2.6, ww=1.1, wh=1.6, base_pisos=3, cintas=(4,), cornisa=(0.35, 0.8))
    f.blq(0, 1, 0, 1, 0, 68, e)
    f.blq(0.05, 0.95, 0.07, 0.9, 68, 82, e)
    f.blq(0.14, 0.86, 0.12, 0.8, 82, 96, e)
    f.blq(0.25, 0.75, 0.2, 0.7, 96, 107, e)
    p = f.blq(0.36, 0.64, 0.28, 0.6, 107, 113, e, peto=0, azotea=False)
    mansarda(p, f.Z(113), 5, 2.5, P_(COBRE, VERDIN), buhardillas=False, est=e)
    for s in (0.1, 0.9):
        azotea_cosas(f.R(s - 0.08, s + 0.08, 0.2, 0.7), f.Z(68), e, f.rng, n_dep=1, casetones=1)


def hampshire(f):
    e = ladrillo((172, 144, 112), fh=3.0, bay=2.5, ww=1.05, wh=1.6, base_pisos=3, cintas=(3,), cornisa=(0.3, 0.7))
    cob = P_(COBRE, (104, 142, 124))
    f.blq(0, 1, 0, 1, 0, 62, e)
    f.blq(0.08, 0.92, 0.05, 0.9, 62, 82, e)
    p = f.blq(0.14, 0.86, 0.08, 0.82, 82, 106, e, peto=0, azotea=False)
    # gran tejado verde a dos aguas, empinado, con sus dos chimeneas
    a, b, c, d = f.C(0.14, 0.08), f.C(0.86, 0.08), f.C(0.86, 0.82), f.C(0.14, 0.82)
    r0, r1 = f.C(0.2, 0.45), f.C(0.8, 0.45)
    cum = np.array([r0, r1, r1, r0])
    orden = [r0, r1, r1, r0]
    base = np.array([a, b, c, d])
    if np.cross(np.append(b - a, 0), np.append(c - b, 0))[2] < 0:
        base = base[::-1]
        cum = np.array(orden[::-1])
    faldon(base, cum, f.Z(106), f.Z(130), COBRE, cob)
    for s in (0.22, 0.78):
        chimenea(f.C(s, 0.45), f.Z(118), 17, 1.8, e.trim)
    if LOD[0] < 2:
        mu = f.frente(0.10)
        for i in range(5):
            x = mu.L * (0.22 + 0.14 * i)
            mu.caja(x - 1.2, x + 1.2, f.Z(106), f.Z(111), -3.0, -0.2, e.trim)
            mu.plana(x - 0.7, x + 0.7, f.Z(107), f.Z(110), 2, i, d=-0.19)


def essex(f):
    e = ladrillo((170, 138, 108), fh=3.0, bay=2.5, ww=1.05, wh=1.65, base_pisos=3, cintas=(3,), cornisa=(0.3, 0.7))
    f.blq(0, 1, 0, 1, 0, 58, e)
    for s0, s1 in ((0.02, 0.3), (0.7, 0.98)):
        f.blq(s0, s1, 0.02, 0.8, 58, 88, e)
    f.blq(0.22, 0.78, 0.1, 0.85, 58, 108, e)
    f.blq(0.3, 0.7, 0.14, 0.75, 108, 122, e)
    f.blq(0.4, 0.6, 0.25, 0.65, 122, 129, e)
    # letrero de la azotea en letras rojas sobre armazón: ESSEX HOUSE, en dos líneas
    mu = f.frente(0.14)
    x0, x1 = mu.L * 0.31, mu.L * 0.69
    hierro = P_(METAL, (50, 46, 44))
    if LOD[0] == 0:
        for i in range(9):
            x = x0 + (x1 - x0) * i / 8
            mu.caja(x - 0.08, x + 0.08, f.Z(122), f.Z(134), -0.55, -0.4, hierro, k=METAL, caras="fklr")
    for i in range(2):
        za = f.Z(123.0 + (1 - i) * 5.3)
        v0, v1 = (i * 512 + 510) / 1024, (i * 512 + 2) / 1024
        quad("ed_letrero", [mu.P(x0, za, -0.3), mu.P(x1, za, -0.3), mu.P(x1, za + 5.0, -0.3), mu.P(x0, za + 5.0, -0.3)],
             [(0, v0), (1, v0), (1, v1), (0, v1)], BLANCO, mu.n)


def nyac(f):
    e = caliza(3, k=LADRILLO, col=T(LADRILLO, (182, 152, 116)), fh=3.9, bay=3.2, ww=1.4, wh=2.3, base_pisos=4, cintas=(5, -2, -4), cornisa=(1.2, 1.5),
               arco_ultimo=True, fila=0, aire=0.05)
    f.blq(0, 1, 0, 1, 0, 90, e)
    azotea_cosas(f.R(0.1, 0.9, 0.2, 0.9), f.Z(90), e, f.rng, n_dep=1, casetones=2)


def cps200(f):
    e = ladrillo((214, 210, 198), fh=2.8, bay=3.3, ww=3.0, wh=1.5, fila=1, cornisa=(0.1, 0.3), dintel=False, alfeizar=False, aire=0.12, lejos=3)
    f.blq(0, 1, 0.12, 1, 0, 95, e)
    if LOD[0] < 2:                      # bandas voladas de terrazas curvas hacia la glorieta
        mu = f.frente(0.12)
        for k in range(2, 33):
            z = f.Z(4.6 + k * 2.8)
            n = 10 if LOD[0] == 0 else 4
            for i in range(n):
                a, b = mu.L * i / n, mu.L * (i + 1) / n
                d = 1.0 + 2.2 * np.sin(np.pi * (i + 0.5) / n)
                mu.caja(a, b, z, z + 0.9, 0, d, e.trim, caras="ftb")
    azotea_cosas(f.R(0.2, 0.8, 0.3, 0.8), f.Z(95), e, f.rng, n_dep=1, casetones=2)


def cps240(f):
    e = ladrillo((170, 100, 70), fh=2.95, bay=3.0, ww=1.7, wh=1.6, fila=1, cornisa=(0.2, 0.5), balcon=0.3, dintel=False)
    f.blq(0, 1, 0, 1, 0, 24, e)
    f.blq(0.02, 0.42, 0.05, 0.9, 24, 84, e)
    f.blq(0.58, 0.98, 0.1, 0.95, 24, 62, e)
    f.blq(0.1, 0.34, 0.2, 0.7, 84, 90, e)
    azotea_cosas(f.R(0.6, 0.95, 0.2, 0.8), f.Z(62), e, f.rng, n_dep=1, casetones=2)


def sherry(f):
    e = ladrillo((132, 112, 94), fh=3.15, bay=2.6, ww=1.05, wh=1.75, base_pisos=3, cintas=(3, -1, -3), cornisa=(0.6, 1.0), arco_ultimo=True,
                 trim=P_(PIEDRA, (188, 174, 150)), aire=0.1)
    cob = P_(COBRE, VERDIN)
    f.blq(0, 1, 0, 1, 0, 56, e)
    f.blq(0.04, 0.96, 0.03, 0.94, 56, 70, e)
    for s0, s1, h in ((0.04, 0.2, 77), (0.8, 0.96, 77)):
        f.blq(s0, s1, 0.04, 0.4, 70, h, e)
    f.blq(0.14, 0.86, 0.1, 0.82, 70, 84, e)
    # fuste cuadrado esbelto
    t = f.blq(0.22, 0.78, 0.16, 0.72, 84, 126, e, cornisa=False, peto=0, azotea=False)
    f.blq(0.22, 0.78, 0.16, 0.72, 126, 137, e.copia(fh=10.5, wh=7.0, bay=3.3, ww=1.3, fila=2, sill=1.5, cornisa=(0.9, 1.0)), azotea=False, peto=0.8)
    pinaculos(t, f.Z(137), 6.0, e.trim, 5.0)
    c = f.C(0.5, 0.44)
    r = 0.5 * min(f.W, f.D) * 0.52
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        k = f.C(0.25 + dx * 0.5, 0.2 + dy * 0.48)
        g = ngono(k, 1.6, 8)
        faldon(g, g, f.Z(137), f.Z(144), PIEDRA, e.trim)
        cono(k, 1.9, f.Z(144), f.Z(151), 8, COBRE, cob)
    # flecha gótica de cobre con hastiales
    g = f.R(0.28, 0.72, 0.22, 0.66)
    q = encoge(g, min(f.W, f.D) * 0.13)
    faldon(g, q, f.Z(137), f.Z(153), COBRE, cob)
    plano(q, f.Z(153), COBRE, cob)
    for a, b in bordes(g):
        mu = Muro(a, b)
        x = mu.L / 2
        mu.caja(x - 2.0, x + 2.0, f.Z(137), f.Z(143), -2.0, 0.1, e.trim)
        mu.plana(x - 0.9, x + 0.9, f.Z(138), f.Z(142.5), 2, 1, d=0.11)
        tri("ed_piezas", [mu.P(x - 2.3, f.Z(143), 0.15), mu.P(x + 2.3, f.Z(143), 0.15), mu.P(x, f.Z(148), 0.15)],
            [(0, v_pz(PIEDRA, 0)), (0.2, v_pz(PIEDRA, 0)), (0.1, v_pz(PIEDRA, 0.9))], e.trim)
    cono(c, 3.6, f.Z(153), f.Z(161), 8, COBRE, cob, r1=1.2)
    aguja(c, f.Z(161), 14, 1.4, cob)


def pierre(f):
    e = ladrillo((196, 180, 150), fh=3.2, bay=2.8, ww=1.15, wh=1.8, base_pisos=3, cintas=(4, -2), cornisa=(0.6, 1.0), trim=P_(PIEDRA, (208, 198, 176)))
    cob = P_(COBRE, VERDIN)
    f.blq(0, 1, 0, 1, 0, 46, e)
    f.blq(0.06, 0.94, 0.04, 0.66, 46, 62, e)
    p = f.blq(0.2, 0.8, 0.08, 0.46, 62, 124, e, cornisa=False, peto=0, azotea=False)
    f.blq(0.2, 0.8, 0.08, 0.46, 124, 137, e.copia(fh=12, wh=8, bay=3.4, ww=1.7, fila=2, sill=2.0, cornisa=(1.1, 1.2)), azotea=False)
    q = mansarda(f.R(0.21, 0.79, 0.09, 0.45), f.Z(137), 17, 6.5, cob, est=e, filas=2)
    for s in (0.3, 0.7):
        chimenea(f.C(s, 0.27), f.Z(150), 8, 1.1, e.trim)
    pinaculos(f.R(0.2, 0.8, 0.08, 0.46), f.Z(137), 4.5, e.trim, 6.0)
    azotea_cosas(f.R(0.05, 0.95, 0.6, 0.95), f.Z(46), e, f.rng, n_dep=2, casetones=2)


def a800(f):
    e = ladrillo((198, 182, 156), fh=2.8, bay=3.2, ww=2.3, wh=1.5, fila=1, cornisa=(0.1, 0.4), dintel=False, lejos=1)
    f.blq(0, 1, 0, 1, 0, 9, caliza(0, fh=4, bay=3, ww=1.6, wh=2.4))
    f.blq(0.05, 0.95, 0.05, 0.9, 9, 92, e)
    azotea_cosas(f.R(0.2, 0.8, 0.3, 0.8), f.Z(92), e, f.rng, n_dep=0, casetones=2)


# ====================================================================== Columbus Circle
def gulf_western(f):
    """Muro cortina oscuro original (1970): losa esbelta sobre un zócalo, sin la piel dorada de 1996."""
    e = Est(k=LISO, col=T(LISO, (52, 50, 50)), fh=3.75, bay=1.5, ww=1.46, wh=3.5, sill=0.12, fila=4, cornisa=(0, 0), aire=0, alfeizar=False, dintel=False,
            lejos=5, trim=P_(METAL, (60, 58, 56)))
    ctx = dict(f.ctx, cerca=False)
    zocalo = caliza(1, fh=5.0, bay=4.0, ww=3.2, wh=3.6, fila=4, sill=0.4, cornisa=(0.2, 0.8), aire=0, dintel=False, alfeizar=False, lejos=2)
    bloque(f.R(-0.25, 1.1, 0.0, 1.25), f.Z(-1), f.Z(11), zocalo, f.ctx, planta_baja=False)
    p = f.R(0.02, 0.98, 0.05, 0.95)
    bloque(p, f.Z(11), f.Z(163), e, ctx, peto=0, azotea=False, cornisa=False)
    bloque(p, f.Z(163), f.Z(171), e.copia(fh=7.6, wh=5.6, bay=3.0, ww=2.8, sill=0.8), ctx, peto=1.5)
    for a, b in bordes(p):                      # banda clara de coronación
        Muro(a, b).caja(0, Muro(a, b).L, f.Z(162.4), f.Z(163.4), 0, 0.3, P_(METAL, (150, 146, 138)), k=METAL, caras="ftb")


def coliseum(f):
    """New York Coliseum (1956): caja ciega de ladrillo claro con cuatro medallones y torre de oficinas detrás."""
    zs = f.zs
    claro = ladrillo((214, 204, 184), fh=3.3, bay=2.7, ww=1.9, wh=1.6, fila=1, cornisa=(0.1, 0.4), dintel=False, lejos=3)
    u0, u1, v0, v1 = f.u0, f.u1, f.v0, f.v1
    frente_v = v1 - 34                      # el frente plano mira a la glorieta (este)
    caja = rect(u0 + 4, u1 - 4, v0 + 30, frente_v)
    for a, b in bordes(caja):
        mu = Muro(a, b)
        mu.pano(LADRILLO, 0, mu.L, zs - 1, zs + 6, T(LADRILLO, (120, 112, 100)), zref=zs - 1)
        mu.pano(LADRILLO, 0, mu.L, zs + 6, zs + 36, claro.col, zref=zs + 6)
        mu.caja(0, mu.L, zs + 36, zs + 37.2, -0.3, 0.25, claro.trim)
    plano(caja, zs + 37, AZOTEA, P_(AZOTEA, (110, 106, 100)))
    a, b = xy(u0 + 4, frente_v), xy(u1 - 4, frente_v)
    mu = Muro(a, b)
    if mu.n[:2] @ xy(0, 1) < 0:
        mu = Muro(b, a)
    if LOD[0] < 2:
        for i in range(12):                 # puertas de vidrio bajo la marquesina
            x = mu.L * (i + 0.5) / 12
            mu.plana(x - 3.3, x + 3.3, zs, zs + 4.2, 3, 2, d=0.05)
        mu.caja(3, mu.L - 3, zs + 4.6, zs + 5.6, 0, 4.0, P_(METAL, (200, 196, 186)), k=METAL, caras="ftblr")
        v0r, v1r = (9 * 128 + 126) / 2048, (9 * 128 + 2) / 2048
        quad("ed_rotulo", [mu.P(mu.L / 2 - 17, zs + 6.2, 0.2), mu.P(mu.L / 2 + 17, zs + 6.2, 0.2), mu.P(mu.L / 2 + 17, zs + 8.4, 0.2),
                           mu.P(mu.L / 2 - 17, zs + 8.4, 0.2)], [(0, v0r), (1, v0r), (1, v1r), (0, v1r)], BLANCO, mu.n)
        for i in range(4):                  # medallones
            x = mu.L * (0.2 + 0.2 * i)
            n = 20
            c = mu.P(x, zs + 23, 0.35)
            for k in range(n):
                a0, a1 = 2 * np.pi * k / n, 2 * np.pi * (k + 1) / n
                p0 = c + mu.t * np.cos(a0) * 3.6 + ARRIBA * np.sin(a0) * 3.6
                p1 = c + mu.t * np.cos(a1) * 3.6 + ARRIBA * np.sin(a1) * 3.6
                col = P_(METAL, (150, 128, 90) if k % 2 else (128, 108, 76))
                tri("ed_piezas", (c + mu.n * 0.3, p0, p1), [(0, v_pz(METAL, 0.5)), (0.1, v_pz(METAL, 0)), (0.1, v_pz(METAL, 1))], col)
    # torre de oficinas al fondo (lado sur-oeste)
    bloque(rect(u0 + 4, u0 + 48, v0, v0 + 30), zs - 1, zs + 98, claro, dict(f.ctx, cerca=False))
    azotea_cosas(rect(u0 + 8, u0 + 40, v0 + 4, v0 + 26), zs + 98, claro, f.rng, n_dep=0, casetones=2)


def mayflower(f):
    e = ladrillo((150, 108, 82), fh=3.0, bay=2.6, ww=1.1, wh=1.65, base_pisos=2, cintas=(3, -2), cornisa=(0.7, 1.0))
    f.blq(0, 1, 0, 1, 0, 52, e)
    f.blq(0.12, 0.88, 0.1, 0.85, 52, 62, e)
    azotea_cosas(f.R(0.1, 0.9, 0.2, 0.9), f.Z(62), e, f.rng, n_dep=2, casetones=2)


# ====================================================================== Central Park West
def century(f):
    e = ladrillo((188, 164, 132), fh=3.1, bay=3.0, ww=1.5, wh=1.65, fila=1, base_pisos=2, cintas=(), cornisa=(0.25, 0.8), dintel=False)
    f.blq(0, 1, 0, 1, 0, 60, e)
    for s0, s1 in ((0.04, 0.32), (0.68, 0.96)):
        f.blq(s0, s1, 0.04, 0.6, 60, 88, e, peto=0.5)
        f.blq(s0 + 0.03, s1 - 0.03, 0.07, 0.52, 88, 98, e, peto=0.3)
        f.blq(s0 + 0.07, s1 - 0.07, 0.12, 0.42, 98, 105, e, peto=0.2)
        if LOD[0] < 2:                  # aletas verticales déco de la coronación
            for k in range(5):
                s = s0 + (s1 - s0) * (k + 0.5) / 5
                f.blq(s - 0.008, s + 0.008, 0.02, 0.1, 80, 100 + (2 - abs(k - 2)) * 3.0, Est(k=e.k, col=e.col, bay=99, cornisa=(0, 0), trim=e.trim), peto=0)
    azotea_cosas(f.R(0.36, 0.64, 0.2, 0.8), f.Z(60), e, f.rng, n_dep=1, casetones=2)


def majestic(f):
    e = ladrillo((190, 162, 118), fh=3.1, bay=3.3, ww=2.3, wh=1.6, fila=1, base_pisos=2, cintas=(), cornisa=(0.2, 0.6), dintel=False, alfeizar=True,
                 trim=P_(PIEDRA, (196, 176, 140)))
    f.blq(0, 1, 0, 1, 0, 61, e)
    for s0, s1 in ((0.06, 0.34), (0.66, 0.94)):
        f.blq(s0, s1, 0.03, 0.55, 61, 96, e, peto=0.3, cornisa=False)
        f.blq(s0 + 0.02, s1 - 0.02, 0.05, 0.5, 96, 101, e, peto=0.3)
        for k in range(4):              # remate de láminas curvas verticales
            s = s0 + 0.02 + (s1 - s0 - 0.04) * (k + 0.5) / 4
            h = 109 if k in (1, 2) else 106
            f.blq(s - 0.022, s + 0.022, 0.07, 0.4, 101, h, Est(k=e.k, col=e.col, bay=99, cornisa=(0.15, 0.6), trim=e.trim), peto=0)
    azotea_cosas(f.R(0.38, 0.62, 0.3, 0.9), f.Z(61), e, f.rng, n_dep=1, casetones=2)


def dakota(f):
    e = ladrillo((200, 172, 122), fh=3.9, bay=2.9, ww=1.25, wh=2.3, base_pisos=1, cintas=(2, -1, -2), cornisa=(0.8, 0.9), arco_ultimo=True, aire=0.06,
                 trim=P_(PIEDRA, (150, 116, 92)), colb=T(SILLAR, (172, 150, 120)))
    piz = P_(PIZARRA, (92, 84, 80))
    cob = P_(COBRE, VERDIN)
    f.blq(0, 1, 0, 1, 0, 29, e, peto=0.4, azotea=False)
    plano(f.R(0, 1, 0, 1), f.Z(29), AZOTEA, P_(AZOTEA, (70, 66, 62)))
    for s0, s1, t0, t1 in ((0, 1, 0, 0.26), (0, 1, 0.74, 1), (0, 0.24, 0.26, 0.74), (0.76, 1, 0.26, 0.74)):
        mansarda(f.R(s0 + 0.004, s1 - 0.004, t0 + 0.004, t1 - 0.004), f.Z(29), 9, 5.0, piz, k=PIZARRA, est=e, filas=2)
    for s in (0.09, 0.5, 0.91):          # pabellones con hastial empinado
        p = f.blq(s - 0.085, s + 0.085, -0.01, 0.2, 29, 35, e.copia(fh=3.0, wh=2.0), peto=0, azotea=False, cornisa=False)
        q = encoge(p, 5.2)
        faldon(p, q, f.Z(35), f.Z(47), PIZARRA, piz)
        plano(q, f.Z(47), COBRE, cob)
        if LOD[0] < 2:
            mu = f.frente(-0.01)
            x = mu.L * s
            tri("ed_piezas", [mu.P(x - 4, f.Z(35), 0.1), mu.P(x + 4, f.Z(35), 0.1), mu.P(x, f.Z(43), 0.1)],
                [(0, v_pz(PIEDRA, 0)), (0.3, v_pz(PIEDRA, 0)), (0.15, v_pz(PIEDRA, 1))], e.trim)
            mu.plana(x - 0.8, x + 0.8, f.Z(36), f.Z(39), 2, 2, d=0.14)
        for ds in (-0.085, 0.085):
            aguja(f.C(s + ds, 0.02), f.Z(35), 9, 0.9, cob)
    for s, t in ((0.22, 0.13), (0.36, 0.13), (0.64, 0.13), (0.78, 0.13), (0.12, 0.5), (0.88, 0.5), (0.3, 0.87), (0.7, 0.87)):
        chimenea(f.C(s, t), f.Z(36), 7, 1.0, T(LADRILLO, (180, 150, 105)) and e.trim)


def mansardado(f, rgb, cubierta, alto, pabellones=(0.1, 0.9), k=COBRE):
    e = ladrillo(rgb, fh=3.5, bay=2.8, ww=1.2, wh=2.1, base_pisos=3, cintas=(4, -1), cornisa=(1.1, 1.2), trim=P_(PIEDRA, (206, 196, 174)), aire=0.1)
    col = P_(k, cubierta)
    f.blq(0, 1, 0, 1, 0, alto - 9, e, azotea=False, peto=0.3)
    mansarda(f.R(0.005, 0.995, 0.005, 0.995), f.Z(alto - 9), 7, 3.5, col, k=k, est=e)
    for s in pabellones:
        p = f.blq(s - 0.1, s + 0.1, -0.005, 0.4, alto - 9, alto - 4, e, peto=0, azotea=False)
        mansarda(p, f.Z(alto - 4), 8, 3.5, col, k=k, buhardillas=False, est=e)
        for ds in (-0.08, 0.08):
            chimenea(f.C(s + ds, 0.3), f.Z(alto), 6, 0.9, e.trim)
    azotea_cosas(f.R(0.3, 0.7, 0.3, 0.8), f.Z(alto - 2), e, f.rng, n_dep=1, casetones=1)


def langham(f):
    mansardado(f, (200, 184, 152), VERDIN, 50, (0.12, 0.5, 0.88))


def kenilworth(f):
    mansardado(f, (170, 120, 88), (80, 74, 72), 49, (0.14, 0.86), k=PIZARRA)


def templete(c, z, r, col, cob, trim):
    """Templete circular con columnas, cúpula y linterna (remate de las torres del San Remo)."""
    g = ngono(c, r, 16)
    faldon(g, g, z, z + 2.0, PIEDRA, col)
    plano(g, z + 2.0, PIEDRA, col)
    n = 12 if LOD[0] == 0 else 8
    for i in range(n):
        a = 2 * np.pi * i / n
        p = (c[0] + r * 0.82 * np.cos(a), c[1] + r * 0.82 * np.sin(a))
        poste(p, z + 2.0, z + 9.0, r * 0.09, trim, k=PIEDRA, n=6)
    nucleo = ngono(c, r * 0.55, 12)
    faldon(nucleo, nucleo, z + 2.0, z + 9.0, PIEDRA, P_(PIEDRA, (90, 82, 70)))
    g2 = ngono(c, r * 0.98, 16)
    faldon(g2, g2, z + 9.0, z + 10.4, PIEDRA, trim)
    plano(g2, z + 10.4, PIEDRA, trim)
    for k in range(4):                    # cúpula
        a0, a1 = k / 4 * np.pi / 2, (k + 1) / 4 * np.pi / 2
        faldon(ngono(c, r * 0.8 * np.cos(a0), 16), ngono(c, max(0.3, r * 0.8 * np.cos(a1)), 16), z + 10.4 + r * 0.7 * np.sin(a0),
               z + 10.4 + r * 0.7 * np.sin(a1), COBRE, cob)
    zc = z + 10.4 + r * 0.7
    for i in range(6):
        a = 2 * np.pi * i / 6
        poste((c[0] + 1.1 * np.cos(a), c[1] + 1.1 * np.sin(a)), zc, zc + 4.0, 0.16, cob, k=COBRE)
    cono(c, 1.6, zc + 4.0, zc + 6.0, 10, COBRE, cob)
    poste(c, zc + 6.0, zc + 9.0, 0.12, cob, k=COBRE)


def san_remo(f):
    e = ladrillo((196, 174, 140), fh=3.3, bay=2.9, ww=1.25, wh=1.9, base_pisos=3, cintas=(4, -3), cornisa=(0.7, 1.1), trim=P_(PIEDRA, (210, 198, 172)))
    cob = P_(COBRE, VERDIN)
    f.blq(0, 1, 0, 1, 0, 50, e)
    f.blq(0.03, 0.97, 0.03, 0.8, 50, 57, e)
    f.blq(0.09, 0.91, 0.05, 0.7, 57, 62, e)
    for s0, s1 in ((0.1, 0.37), (0.63, 0.9)):
        t = f.blq(s0, s1, 0.05, 0.6, 62, 92, e, cornisa=False, peto=0, azotea=False)
        f.blq(s0, s1, 0.05, 0.6, 92, 99, e.copia(fh=6.5, wh=4.5, fila=2, bay=2.9, sill=1.0, cornisa=(1.0, 1.2)), peto=0.8)
        pinaculos(t, f.Z(99), 3.5, e.trim, 5.0)
        p = f.blq(s0 + 0.04, s1 - 0.04, 0.12, 0.52, 99, 105, e.copia(cornisa=(0.6, 0.8), bay=3.2), peto=0.4)
        c = f.C((s0 + s1) / 2, 0.32)
        templete(c, f.Z(105), min(6.2, (s1 - s0) * f.W * 0.34), e.col and e.trim, cob, e.trim)
    azotea_cosas(f.R(0.4, 0.6, 0.2, 0.8), f.Z(57), e, f.rng, n_dep=2, casetones=1)


def beresford(f):
    e = ladrillo((188, 160, 122), fh=3.3, bay=2.8, ww=1.2, wh=1.9, base_pisos=3, cintas=(4, -2), cornisa=(0.8, 1.1), trim=P_(PIEDRA, (208, 196, 170)))
    cob = P_(COBRE, VERDIN)
    f.blq(0, 1, 0, 1, 0, 52, e)
    f.blq(0.02, 0.98, 0.02, 0.9, 52, 62, e)
    f.blq(0.06, 0.94, 0.04, 0.8, 62, 68, e)
    for s, t in ((0.13, 0.17), (0.87, 0.17), (0.13, 0.78)):      # tres torres octogonales con linterna de cobre
        c = f.C(s, t)
        r = 6.8
        g = ngono(c, r, 8, np.pi / 8 + 0.5044)
        for a, b in bordes(g):
            pared(Muro(a, b), f.Z(68), f.Z(78), e.copia(bay=2.4, ww=1.1, cornisa=(0.6, 0.9)), 1, f.zs, f.rng, planta_baja=False)
        plano(g, f.Z(78), AZOTEA, P_(AZOTEA, (90, 84, 76)))
        g2 = ngono(c, r * 0.68, 8, np.pi / 8 + 0.5044)
        for a, b in bordes(g2):
            mu = Muro(a, b)
            mu.pano(SILLAR, 0, mu.L, f.Z(78), f.Z(83), T(SILLAR, (206, 192, 166)), zref=f.Z(78))
            if LOD[0] < 2:
                mu.plana(mu.L / 2 - 0.7, mu.L / 2 + 0.7, f.Z(79), f.Z(82), 2, 3, d=0.05)
        cono(c, r * 0.78, f.Z(83), f.Z(88), 8, COBRE, cob, r1=r * 0.22, giro=np.pi / 8 + 0.5044)
        aguja(c, f.Z(88), 6, r * 0.24, cob)
    azotea_cosas(f.R(0.3, 0.7, 0.3, 0.9), f.Z(68), e, f.rng, n_dep=2, casetones=2)


def nyhs(f):
    e = caliza(1, fh=6.5, bay=4.2, ww=1.6, wh=3.6, fila=2, base_pisos=1, cintas=(), cornisa=(1.0, 1.4), aire=0, sill=1.4)
    f.blq(0, 1, 0, 1, 0, 24, e, peto=2.0)
    if LOD[0] < 2:
        mu = f.frente(0.0)
        for i in range(8):               # columnas adosadas del frente central
            x = mu.L * (0.28 + 0.063 * i)
            c = mu.P(x, 0, 0.55)[:2]
            poste(c, f.Z(6.5), f.Z(19.5), 0.55, e.trim, k=PIEDRA, n=10)
        mu.cornisa(f.Z(19.5), 1.2, 1.3, e.trim, mu.L * 0.26, mu.L * 0.74)
        mu.caja(mu.L * 0.27, mu.L * 0.73, f.Z(5.6), f.Z(6.5), 0, 1.3, e.trim)


def natural_history(f):
    """Museo de Historia Natural: granito rosa románico hacia la 77 y arco de Roosevelt al parque. Planetario Hayden (1935) a la 81."""
    zs = f.zs
    u0, u1, v0, v1 = f.u0, f.u1, f.v0, f.v1
    rosa = Est(k=SILLAR, col=T(SILLAR, (168, 122, 106)), kb=ALMOHADILLA, colb=T(ALMOHADILLA, (150, 110, 96)), trim=P_(PIEDRA, (176, 140, 122)),
               fh=5.6, bay=3.6, ww=1.5, wh=3.4, fila=2, base_pisos=1, cintas=(-1,), cornisa=(0.7, 1.0), aire=0, sill=1.2, lejos=7)
    ctx = dict(f.ctx, cerca=True, frente=None)
    piz = P_(PIZARRA, (110, 80, 72))
    # ala de la 77 (sur) con torres redondas de cubierta cónica en las esquinas
    ala = rect(u0 + 2, u0 + 30, v0 + 30, v1 - 18)
    bloque(ala, zs - 1, zs + 25, rosa, ctx, peto=0.5, azotea=False, planta_baja=True)
    mansarda(ala, zs + 25, 7, 6.0, piz, k=PIZARRA, est=rosa)
    for u, v in ((u0 + 3, v0 + 32), (u0 + 3, v1 - 20), (u0 + 3, (v0 + v1) / 2 - 14), (u0 + 3, (v0 + v1) / 2 + 14)):
        c = xy(u, v)
        g = ngono(c, 5.5, 14)
        for a, b in bordes(g):
            pared(Muro(a, b), zs - 1, zs + 32, rosa.copia(bay=2.3, ww=1.0, wh=3.0), 1, zs, f.rng, planta_baja=False)
        cono(c, 6.2, zs + 32, zs + 46, 14, PIZARRA, piz, r1=0.4)
        aguja(c, zs + 46, 4, 0.5, P_(COBRE, VERDIN))
    # cuerpo interior y alas
    bloque(rect(u0 + 30, u0 + 118, v0 + 50, v1 - 30), zs - 1, zs + 24, rosa, ctx)
    bloque(rect(u0 + 30, u0 + 105, v1 - 30, v1 - 8), zs - 1, zs + 24, rosa, ctx, planta_baja=True)
    mansarda(rect(u0 + 30, u0 + 105, v1 - 30, v1 - 8), zs + 24, 6, 5.0, piz, k=PIZARRA, est=rosa)
    # arco de triunfo de Roosevelt (1936) sobre Central Park West
    cal = caliza(1, fh=30, bay=99, cornisa=(1.4, 1.8), base_pisos=0)
    uc = u0 + 122
    for du in (-17, 12):
        bloque(rect(uc + du, uc + du + 5, v1 - 30, v1 - 6), zs - 1, zs + 27, cal, ctx, peto=0, azotea=False)
    bloque(rect(uc - 17, uc + 17, v1 - 30, v1 - 6), zs + 22, zs + 33, cal, ctx, peto=1.0)
    frente = Muro(xy(uc + 12, v1 - 9), xy(uc - 12, v1 - 9))
    if frente.n[:2] @ xy(0, 1) < 0:
        frente = Muro(xy(uc - 12, v1 - 9), xy(uc + 12, v1 - 9))
    frente.plana(1, frente.L - 1, zs + 3, zs + 22, 2, 4, d=0.02)
    for du in (-15.5, -12, 12, 15.5):
        c = xy(uc + du, v1 - 3.6)
        poste(c, zs - 0.5, zs + 3.0, 1.5, cal.trim, k=PIEDRA, n=8)
        poste(c, zs + 3.0, zs + 20.0, 1.05, cal.trim, k=PIEDRA, n=12)
        poste(c, zs + 20.0, zs + 23.5, 0.7, cal.trim, k=PIEDRA, n=8)
    for i in range(5):                   # escalinata
        k = rect(uc - 19, uc + 19, v1 - 6, v1 + 3 - i * 1.5)
        faldon(k, k, zs - 0.6 + i * 0.3, zs - 0.3 + i * 0.3, PIEDRA, cal.trim)
        plano(k, zs - 0.3 + i * 0.3, PIEDRA, cal.trim)
    bloque(rect(u0 + 105, u0 + 160, v0 + 90, v1 - 30), zs - 1, zs + 20, rosa, ctx)
    # planetario: caja de ladrillo y cúpula
    lad = ladrillo((168, 112, 80), fh=4.5, bay=3.5, ww=1.3, wh=2.6, cornisa=(0.6, 0.9))
    uc, vc = u1 - 30, (v0 + v1) / 2 + 20
    bloque(rect(uc - 24, uc + 24, vc - 26, vc + 26), zs - 1, zs + 14, lad, ctx)
    c = xy(uc, vc)
    tambor = ngono(c, 17, 24)
    faldon(tambor, tambor, zs + 14, zs + 19, PIEDRA, P_(PIEDRA, (170, 140, 110)))
    for k in range(6):
        a0, a1 = k / 6 * np.pi / 2, (k + 1) / 6 * np.pi / 2
        faldon(ngono(c, 16.5 * np.cos(a0), 24), ngono(c, max(0.5, 16.5 * np.cos(a1)), 24), zs + 19 + 12 * np.sin(a0), zs + 19 + 12 * np.sin(a1),
               COBRE, P_(COBRE, (108, 132, 120)))


# ====================================================================== Quinta Avenida
def emanuel(f):
    """Templo Emanu-El (1929): frente de caliza con gran arco, rosetón y torre."""
    zs = f.zs
    e = caliza(3, fh=30, bay=99, cornisa=(0.4, 0.8), base_pisos=0)
    nave = f.blq(0.02, 0.6, 0.0, 0.92, 0, 36, e, peto=0, azotea=False, planta_baja=False, cornisa=False)
    lat = caliza(3, fh=4.2, bay=3.2, ww=1.2, wh=2.6, fila=2, cornisa=(0.5, 0.8), aire=0)
    f.blq(0.6, 1.0, 0.04, 0.55, 0, 24, lat)
    # hastial
    mu = f.frente(0.0)
    s0, s1 = mu.L * 0.02, mu.L * 0.6
    if mu.n[:2] @ f.ctx["frente"] >= 0 and np.dot(mu.P(0, 0)[:2] - f.C(0, 0), mu.P(0, 0)[:2] - f.C(0, 0)) > 1:
        s0, s1 = mu.L * 0.4, mu.L * 0.98
    cx, w = (s0 + s1) / 2, (s1 - s0)
    tri("ed_muro", [mu.P(s0, f.Z(36), 0), mu.P(s1, f.Z(36), 0), mu.P(cx, f.Z(46), 0)], [(0, 0.45), (w / 14.4, 0.45), (w / 28.8, 0.27)], e.col)
    piz = P_(PIZARRA, (90, 84, 80))
    for a, b in ((s0, cx), (s1, cx)):
        quad("ed_piezas", [mu.P(a, f.Z(36), 0), mu.P(b, f.Z(46), 0), mu.P(b, f.Z(46), -f.D * 0.9), mu.P(a, f.Z(36), -f.D * 0.9)],
             [(0, v_pz(PIZARRA, 0)), (1, v_pz(PIZARRA, 0)), (1, v_pz(PIZARRA, 1)), (0, v_pz(PIZARRA, 1))], piz, ARRIBA)
    if LOD[0] < 2:
        r = w * 0.34
        for k, (rr, d, col) in enumerate(((r + 1.6, 0.25, e.trim), (r + 0.5, 0.35, P_(PIEDRA, (150, 130, 105))), (r - 0.4, 0.45, None))):
            pts = [mu.P(cx - rr, f.Z(8), d)] + [mu.P(cx - rr * np.cos(a), f.Z(27) + rr * np.sin(a), d) for a in np.linspace(0, np.pi, 17)] + [mu.P(cx + rr, f.Z(8), d)]
            c = mu.P(cx, f.Z(20), d)
            for a, b in zip(pts, pts[1:] + pts[:1]):
                if col is None:
                    tri("ed_ventana", (c, a, b), [(0.06, 0.93), (0.07, 0.95), (0.08, 0.93)])
                else:
                    tri("ed_piezas", (c, a, b), [(0, v_pz(PIEDRA, 0.5)), (0.05, v_pz(PIEDRA, 0)), (0.05, v_pz(PIEDRA, 1))], col)
        # rosetón: aros y radios de piedra
        c = mu.P(cx, f.Z(27), 0.6)
        for i in range(12):
            a = i * np.pi / 6
            for rr in (r * 0.45, r * 0.8):
                p = [c + mu.t * np.cos(x) * y + ARRIBA * np.sin(x) * y for x, y in ((a, rr), (a + np.pi / 6, rr), (a + np.pi / 6, rr - 0.3), (a, rr - 0.3))]
                quad("ed_piezas", p, [(0, v_pz(PIEDRA, 0))] * 4, e.trim, mu.n)
            p = [c + mu.t * (np.cos(a) * x - np.sin(a) * y) + ARRIBA * (np.sin(a) * x + np.cos(a) * y) for x, y in ((0, -0.12), (r * 0.8, -0.12), (r * 0.8, 0.12), (0, 0.12))]
            quad("ed_piezas", p, [(0, v_pz(PIEDRA, 0))] * 4, e.trim, mu.n)
        for i in range(3):
            x = cx + (i - 1) * r * 0.55
            mu.plana(x - 1.2, x + 1.2, f.Z(0.3), f.Z(5.8), 3, 0, d=0.55)
    f.blq(0.62, 0.85, 0.1, 0.45, 24, 54, caliza(3, fh=9, bay=2.2, ww=0.9, wh=5, fila=2, cornisa=(0.6, 1.0), aire=0, sill=2.0))
    pinaculos(f.R(0.62, 0.85, 0.1, 0.45), f.Z(54), 5.0, e.trim, 6.0)


def frick(f):
    e = caliza(1, fh=5.2, bay=3.8, ww=1.7, wh=3.0, fila=2, base_pisos=0, cintas=(1,), cornisa=(0.9, 1.0), aire=0)
    f.blq(0.0, 1.0, 0.3, 1.0, 0, 13, e, peto=1.0)
    f.blq(0.0, 0.2, 0.05, 0.3, 0, 13, e)
    f.blq(0.8, 1.0, 0.1, 0.3, 0, 9, e)
    f.blq(0.2, 0.6, 0.4, 0.8, 13, 18, e.copia(cintas=()), peto=0.8)


def carlyle(f):
    e = ladrillo((176, 136, 106), fh=3.1, bay=2.6, ww=1.1, wh=1.7, base_pisos=2, cintas=(3,), cornisa=(0.4, 0.8))
    cob = P_(COBRE, (100, 130, 112))
    f.blq(0, 1, 0, 1, 0, 52, e)
    f.blq(0.2, 0.8, 0.1, 0.9, 52, 68, e)
    f.blq(0.3, 0.7, 0.2, 0.8, 68, 104, e)
    c = f.C(0.5, 0.5)
    g = ngono(c, 6.0, 8, np.pi / 8 + 0.5044)
    for a, b in bordes(g):
        pared(Muro(a, b), f.Z(104), f.Z(113), e.copia(bay=2.2, ww=0.9, wh=3.0, fh=4.0), 1, f.zs, f.rng, planta_baja=False)
    cono(c, 6.6, f.Z(113), f.Z(124), 8, COBRE, cob, r1=0.7, giro=np.pi / 8 + 0.5044)
    aguja(c, f.Z(124), 6, 0.7, cob)


CARLYLE = (40.77440, -73.96330)

# (lat, lon) del solar -> función y lado del parque al que mira
MONUMENTOS = [
    ("plaza", 40.76448, -73.97457, plaza, "S", 0), ("parklane", 40.76485, -73.97539, park_lane, "S", 1),
    ("stmoritz", 40.76514, -73.97602, st_moritz, "S", 2), ("hampshire", 40.76605, -73.97794, hampshire, "S", 3),
    ("essex", 40.76617, -73.97851, essex, "S", 4), ("nyac", 40.76635, -73.97905, nyac, "S", 5),
    ("cps200", 40.76676, -73.97962, cps200, "S", None), ("cps240", 40.76732, -73.98129, cps240, "S", None),
    ("sherry", 40.76431, -73.97253, sherry, "Q", 7), ("pierre", 40.76508, -73.97166, pierre, "Q", 6),
    ("a800", 40.76562, -73.97151, a800, "Q", None), ("emanuel", 40.76802, -73.96958, emanuel, "Q", None),
    ("frick", 40.7712, -73.9671, frick, "Q", None), ("carlyle", 40.77440, -73.96330, carlyle, "Q", None),
    ("century", 40.77043, -73.98062, century, "O", 15), ("majestic", 40.77606, -73.97640, majestic, "O", 14),
    ("dakota", 40.7766, -73.9761, dakota, "O", 11), ("langham", 40.77734, -73.97552, langham, "O", None),
    ("sanremo", 40.77801, -73.97515, san_remo, "O", 12), ("kenilworth", 40.77853, -73.97472, kenilworth, "O", None),
    ("nyhs", 40.7793, -73.9740, nyhs, "O", None), ("beresford", 40.78258, -73.97191, beresford, "O", 13),
]
