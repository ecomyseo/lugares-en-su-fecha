"""blender -b -t 2 -P gen.py [-- pieza...] : modela el mobiliario (lod0, lod1, lod2) y escribe materiales_mob.json.
+x = frente de la pieza, y = a lo largo, z arriba, origen en el pie. Calle (semáforo, buzón, cabina, boca de riego, báculo)
se copia de Verrazano 1980 en colocar.py."""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
from atlas import K, M, R, uv  # noqa: E402
from malla import Malla, exportar  # noqa: E402

AT, ROT, CAL, MAL = "mob_atlas", "mob_rotulo", "mob_calca", "mob_malla"
rnd = random.Random(81)


class P(Malla):
    def __init__(self, lod):
        super().__init__()
        self.lod, self.l = lod, (10, 7, 5)[lod]

    def t(self, camino, r, c, r2=None, lados=None, tapas=False):
        self.tubo(camino, r, AT, lados or self.l, uv(c, margen=20), r2, tapas)

    def c(self, centro, dim, c, giro=0.0):
        self.caja(centro, dim, AT, uv(c, margen=12), giro, suelo=self.lod == 0)

    def placa(self, centro, n, ancho, alto, celda, atlas=R, mat=ROT, dorso=None):
        c, n = np.array(centro, float), np.array(n, float)
        r = np.cross((0, 0, 1), n)
        u0, v0, u1, v1 = uv(celda, atlas)
        h = np.array((0, 0, alto / 2))
        self.cara([c - r * ancho / 2 - h, c + r * ancho / 2 - h, c + r * ancho / 2 + h, c - r * ancho / 2 + h], mat,
                  [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], n)
        if dorso:
            c2 = c - n * 0.012
            self.cara([c2 - r * ancho / 2 - h, c2 + r * ancho / 2 - h, c2 + r * ancho / 2 + h, c2 - r * ancho / 2 + h], AT,
                      [uv(dorso)[:2]] * 4, -n)

    def calca(self, pts, celda, out):
        u0, v0, u1, v1 = uv(celda, K)
        self.cara(pts, CAL, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], out)

    def liston(self, x, z, ancho, grueso, y0, y1, c="verde", incl=0.0, bisel=True):
        """Tabla a lo largo de y: sección ancho (en el plano inclinado `incl`) x grueso, con bisel; la veta corre a lo largo."""
        a, g = ancho / 2, grueso / 2
        b = 0.007 if (bisel and self.lod == 0) else 0.0
        sec = [(-a + b, -g), (a - b, -g), (a, -g + b), (a, g - b), (a - b, g), (-a + b, g), (-a, g - b), (-a, -g + b)] if b else \
            [(-a, -g), (a, -g), (a, g), (-a, g)]
        co, si = math.cos(incl), math.sin(incl)
        q = [(x + s * co - t * si, z + s * si + t * co) for s, t in sec]
        u0, v0, u1, v1 = uv(c)
        du = (u1 - u0) * min(1.0, (y1 - y0) / 2.4)
        o = rnd.uniform(0, u1 - u0 - du)
        n = len(q)
        v = v0 + rnd.uniform(0, 0.6) * (v1 - v0)
        for i in range(n):
            (ax, az), (bx, bz) = q[i], q[(i + 1) % n]
            vv = (v1 - v0) * 0.35 * math.hypot(bx - ax, bz - az) / 0.1
            self.cara([(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], AT,
                      [(u0 + o, v), (u0 + o, v + vv), (u0 + o + du, v + vv), (u0 + o + du, v)], ((ax + bx) / 2 - x, 0, (az + bz) / 2 - z))
        for y, s in ((y0, -1), (y1, 1)):
            self.cara([(px, y, pz) for px, pz in q], AT, [(u0 + o, v)] * n, (0, s, 0))

    def perfil(self, pts, y, grueso, c):
        """Polígono (x, z) extruido en y."""
        u0, v0, u1, v1 = uv(c)
        xs, zs = [p[0] for p in pts], [p[1] for p in pts]
        m = lambda x, z: (u0 + (u1 - u0) * (x - min(xs)) / (max(xs) - min(xs)), v0 + (v1 - v0) * (z - min(zs)) / (max(zs) - min(zs)))
        for yy, s in ((y - grueso / 2, -1), (y + grueso / 2, 1)):
            self.cara([(x, yy, z) for x, z in pts], AT, [m(x, z) for x, z in pts], (0, s, 0))
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            dx, dz = b[0] - a[0], b[1] - a[1]
            out = (dz, 0, -dx) if area > 0 else (-dz, 0, dx)
            w = u0 + (u1 - u0) * min(1.0, grueso / 0.6)
            self.cara([(a[0], y - grueso / 2, a[1]), (b[0], y - grueso / 2, b[1]), (b[0], y + grueso / 2, b[1]), (a[0], y + grueso / 2, a[1])],
                      AT, [(u0, m(*a)[1]), (u0, m(*b)[1]), (w, m(*b)[1]), (w, m(*a)[1])], out)

    def torno(self, perfil, c, lados=None, centro=(0, 0), ondas=0, amp=0.0):
        """Superficie de revolución: perfil [(r, z), ...]; con ondas, acanaladuras."""
        L = lados or (16, 9, 6)[self.lod]
        u0, v0, u1, v1 = uv(c, margen=12)
        zs = [z for _, z in perfil]
        rmax = max(r for r, _ in perfil)

        def p(r, z, k):
            a = 2 * math.pi * k / L
            rr = r * (1 + amp * math.cos(ondas * a)) if ondas else r
            return (centro[0] + rr * math.cos(a), centro[1] + rr * math.sin(a), z)

        v = lambda z: v0 + (v1 - v0) * (z - min(zs)) / (max(zs) - min(zs) + 1e-6)
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            for k in range(L):
                q = [p(r0, z0, k), p(r0, z0, k + 1), p(r1, z1, k + 1), p(r1, z1, k)]
                am = 2 * math.pi * (k + 0.5) / L
                dz, dr = z1 - z0, r1 - r0
                s, t = u0 + (u1 - u0) * k / L, u0 + (u1 - u0) * (k + 1) / L
                out = (dz * math.cos(am), dz * math.sin(am), -dr)
                if abs(dz) < 1e-6 and abs(dr) < 1e-6 or rmax == 0:
                    continue
                if r1 < 1e-4:
                    self.cara(q[:3], AT, [(s, v(z0)), (t, v(z0)), (t, v(z1))], out)
                elif r0 < 1e-4:
                    self.cara([q[0], q[2], q[3]], AT, [(s, v(z0)), (t, v(z1)), (s, v(z1))], out)
                else:
                    self.cara(q, AT, [(s, v(z0)), (t, v(z0)), (t, v(z1)), (s, v(z1))], out)


# ------------------------------------------------------------------ bancos (módulo de 2,4 m)
LARGO = 2.4


def asiento_y_respaldo(p, falta=(), c="verde", pintada=None):
    y0, y1 = -LARGO / 2 + 0.005, LARGO / 2 - 0.005
    # asiento: cuatro tablas; respaldo: tres, inclinado
    tablas = [(0.235, 0.455, 0.085, 0.0), (0.135, 0.458, 0.085, 0.0), (0.035, 0.455, 0.085, 0.0), (-0.065, 0.45, 0.085, 0.0),
              (-0.163, 0.575, 0.09, 1.79), (-0.188, 0.69, 0.09, 1.79), (-0.213, 0.805, 0.09, 1.79)]
    for i, (x, z, ancho, incl) in enumerate(tablas):
        if i in falta:
            if p.lod == 0 and i in (1, 5):                    # tabla partida: queda un trozo colgando
                p.liston(x, z - 0.012, ancho, 0.035, y0, y0 + 0.42, c, incl + 0.12)
            continue
        if p.lod == 2 and i in (1, 3):
            continue
        p.liston(x, z, ancho if p.lod < 2 else ancho * 1.5, 0.036, y0, y1, c, incl)
    if pintada and p.lod < 2 and 5 not in falta:
        y = rnd.uniform(-0.6, 0.6)
        x = -0.188 + 0.022
        p.calca([(x + 0.012, y - 0.26, 0.6), (x + 0.012, y + 0.26, 0.6), (x - 0.037, y + 0.26, 0.82), (x - 0.037, y - 0.26, 0.82)], pintada, (1, 0, 0.2))


def banco_hormigon(p, falta=(), c="verde", pintada=None):
    """El de 1981 (F037, F038): tablas verdes sobre apoyos de hormigón prefabricado."""
    apoyo = [(0.31, 0), (0.30, 0.30), (0.27, 0.418), (-0.12, 0.418), (-0.215, 0.88), (-0.285, 0.875), (-0.27, 0.40), (-0.31, 0),
             (-0.17, 0), (-0.13, 0.27), (0.14, 0.29), (0.17, 0)]
    for y in (-1.02, 0.0, 1.02):
        if p.lod < 2:
            p.perfil(apoyo, y, 0.115, "hormigon")
        else:
            p.c((-0.2, y, 0.43), (0.12, 0.11, 0.86), "hormigon")
            p.c((0.22, y, 0.21), (0.11, 0.11, 0.42), "hormigon")
    asiento_y_respaldo(p, falta, c, pintada)


def banco_hierro(p, falta=(), c="verde", pintada=None, aro=False):
    """Patas y brazos de fundición curvos (F025); con aro, el brazo circular del World's Fair."""
    n = 4 if p.lod else 8
    for y in (-1.14, 0.0, 1.14):
        curva = [(0.34, y, 0.0), (0.295, y, 0.12), (0.275, y, 0.3), (0.285, y, 0.43)]
        p.t(curva, 0.026, "hierro", lados=6)
        p.t([(-0.34, y, 0), (-0.22, y, 0.2), (-0.14, y, 0.43), (-0.19, y, 0.62), (-0.245, y, 0.86)], 0.026, "hierro", lados=6)
        p.t([(0.285, y, 0.425), (-0.14, y, 0.42)], 0.022, "hierro", lados=4)
        if y == 0.0 or p.lod == 2:
            continue
        if aro:
            p.t([(0.04 + 0.2 * math.cos(a), y, 0.52 + 0.17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n * 2 + 1)],
                0.02, "hierro", lados=6)
        else:
            p.t([(0.285, y, 0.43), (0.33, y, 0.55), (0.30, y, 0.65), (0.20, y, 0.665), (0.0, y, 0.645), (-0.17, y, 0.65)],
                0.027, "hierro", lados=6)
    if p.lod == 0:
        p.t([(0.0, -1.14, 0.2), (0.0, 1.14, 0.2)], 0.012, "hierro", lados=4)
    asiento_y_respaldo(p, falta, c, pintada)


# ------------------------------------------------------------------ farolas
def fuste_bacon(p):
    """Fuste tipo B de Henry Bacon (1911): basa ochavada con molduras, corona de hojas, fuste que adelgaza."""
    p.torno([(0.0, -0.02), (0.235, -0.02), (0.235, 0.07), (0.205, 0.10), (0.215, 0.13), (0.17, 0.19)], "hierro", lados=(12, 8, 6)[p.lod])
    if p.lod < 2:
        p.torno([(0.17, 0.19), (0.155, 0.24), (0.185, 0.33), (0.19, 0.42), (0.15, 0.56), (0.105, 0.68), (0.125, 0.71), (0.095, 0.76)],
                "hierro", lados=(32, 16)[p.lod], ondas=8, amp=0.13)
        p.torno([(0.095, 0.76), (0.082, 0.86), (0.098, 0.9), (0.075, 0.94)], "hierro")
        p.torno([(0.075, 0.94), (0.052, 2.92)], "hierro", lados=(24, 10)[p.lod], ondas=8 if p.lod == 0 else 0, amp=0.07)
        p.torno([(0.052, 2.92), (0.085, 2.95), (0.085, 2.99), (0.05, 3.02), (0.045, 3.16), (0.09, 3.22), (0.06, 3.27)], "hierro")
    else:
        p.torno([(0.17, 0.19), (0.1, 0.7), (0.05, 3.27)], "hierro")


def farola(p, rota=False):
    """Luminaria industrial de serie «bola de chicle» (globo sobre collar, con sombrerete metálico)."""
    fuste_bacon(p)
    p.torno([(0.06, 3.27), (0.115, 3.31), (0.13, 3.40), (0.11, 3.42)], "alum")
    if rota:
        p.torno([(0.11, 3.42), (0.05, 3.43), (0.04, 3.55), (0.0, 3.56)], "negro")
        if p.lod == 0:
            for a in (0.3, 2.4, 4.0):                                   # restos del globo
                co, si = math.cos(a), math.sin(a)
                p.cara([(0.11 * co, 0.11 * si, 3.42), (0.1 * math.cos(a + 0.6), 0.1 * math.sin(a + 0.6), 3.42),
                        (0.15 * co, 0.15 * si, 3.52)], AT, [uv("globo")[:2]] * 3, (co, si, 0.3))
        return
    p.torno([(0.11, 3.42), (0.175, 3.48), (0.215, 3.58), (0.212, 3.67), (0.175, 3.75), (0.14, 3.78)], "globo", lados=(20, 12, 8)[p.lod])
    p.torno([(0.14, 3.78), (0.165, 3.785), (0.15, 3.83), (0.09, 3.875), (0.03, 3.895), (0.025, 3.93), (0.0, 3.945)], "alum")


def farola_avenida(p):
    """Poste de la Quinta y Central Park West: fuste alto con brazo curvo y luminaria de cabeza de cobra."""
    p.torno([(0.0, 0), (0.2, 0), (0.19, 0.5), (0.14, 0.55), (0.085, 8.6)], "alum")
    n = 6 if p.lod == 0 else 3
    arco = [(2.2 * s, 0, 8.6 + 0.9 * math.sin(math.pi / 2 * s)) for s in np.linspace(0, 1, n)]
    p.t(arco, 0.055, "alum", 0.04)
    p.t([(2.15, 0, 9.5), (2.45, 0, 9.51)], 0.07, "galv", 0.2)
    p.t([(2.45, 0, 9.51), (2.9, 0, 9.47)], 0.2, "galv", 0.08, tapas=True)
    p.t([(2.55, 0, 9.36), (2.55, 0, 9.24)], 0.13, "globo", 0.06, tapas=True)


# ------------------------------------------------------------------ vallas
def red(p, x, L, z0, z1, comba=0.0):
    n = 4 if p.lod == 0 else 1
    for i in range(n):
        a, b = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
        xa, xb = x + comba * math.sin(math.pi * i / n), x + comba * math.sin(math.pi * (i + 1) / n)
        u = [(a / 0.5, z0 / 0.5), (b / 0.5, z0 / 0.5), (b / 0.5, z1 / 0.5), (a / 0.5, z1 / 0.5)]
        p.cara([(xa, a, z0), (xb, b, z0), (xb, b, z1), (xa, a, z1)], MAL, u, (1, 0, 0))
        p.cara([(xa, a, z0), (xa, a, z1), (xb, b, z1), (xb, b, z0)], MAL, [u[0], u[3], u[2], u[1]], (-1, 0, 0))


def valla_malla(p):
    p.t([(0, -1.5, -0.1), (0, -1.5, 2.02)], 0.033, "galv", tapas=True)
    p.t([(0, -1.5, 1.95), (0.015, 0, 1.92), (0, 1.5, 1.95)], 0.022, "galv", lados=5)
    red(p, 0.0, 3.0, 0.06, 1.94, 0.03)


def cartel_ogg(p):
    p.c((-0.075, 0.12, 1.0), (0.13, 0.13, 2.05), "hormigon")          # un solo poste gris (F026)
    p.placa((0.02, 0, 1.78), (1, 0, 0), 1.2, 0.8, "ogg", dorso="verde_p")


def barandilla_madera(p):
    """Postes cuadrados de madera oscura con travesaños junto a las calzadas (F022)."""
    for y in (-1.2, 0.0):
        p.c((0, y, 0.40), (0.16, 0.16, 0.92), "madera_osc", rnd.uniform(-0.08, 0.08))
        if p.lod == 0:
            p.c((0, y, 0.875), (0.12, 0.12, 0.035), "madera_osc")
    for z in (0.72, 0.42):
        p.liston(0.0, z, 0.11, 0.07, -1.2, 1.2, "madera_osc", math.pi / 2)


def valla_nieve(p):
    """Listones rojos atados con alambre, medio caídos (F027)."""
    paso = (0.085, 0.17, 0.4)[p.lod]
    y = -1.0
    while y < 1.0:
        inc = 0.08 * math.sin(y * 2.7) + rnd.uniform(-0.03, 0.03)
        ancho = 0.038 * (1, 2, 4.7)[p.lod]
        a = (inc, y, 0.0)
        b = (inc * 4, y + rnd.uniform(-0.02, 0.02), 1.12 + rnd.uniform(-0.05, 0.03))
        for s in (1, -1):
            p.cara([(a[0], a[1] - ancho / 2, a[2]), (a[0], a[1] + ancho / 2, a[2]), (b[0], b[1] + ancho / 2, b[2]),
                    (b[0], b[1] - ancho / 2, b[2])], AT, [uv("liston")[:2], (uv("liston")[0] + 0.02, uv("liston")[1]),
                                                        (uv("liston")[0] + 0.02, uv("liston")[3]), (uv("liston")[0], uv("liston")[3])], (s, 0, 0))
        y += paso
    for z in (0.25, 0.9):
        p.t([(z * 0.2, -1.0, z), (z * 0.25, 0, z + 0.01), (z * 0.2, 1.0, z)], 0.006, "oxido", lados=4)
    p.t([(-0.03, -1.0, 0), (0.02, -1.0, 1.25)], 0.025, "oxido", lados=5)


def barandilla_tubo(p):
    """Tubo oscuro sobre muro bajo de piedra (F025)."""
    for y in (-1.0, 0.0):
        p.t([(0, y, -0.05), (0, y, 1.05)], 0.03, "hierro", tapas=True)
    for z in (1.04, 0.62):
        p.t([(0, -1.0, z), (0, 1.0, z)], 0.035 if z > 1 else 0.022, "hierro")


def aro(p):
    """Verja baja de aros de hierro."""
    n = 10 if p.lod == 0 else 5
    for y in (-0.3, 0.3):
        p.t([(0, y + 0.3 * math.cos(a), 0.45 * math.sin(a)) for a in np.linspace(0, math.pi, n)], 0.012, "hierro", lados=5)


# ------------------------------------------------------------------ piezas sueltas
def fuente(p):
    """Fuente de beber de granito: pedestal ochavado, taza y caño; escalón para niños."""
    L = 8
    p.torno([(0.0, 0.0), (0.24, 0.0), (0.24, 0.08), (0.175, 0.13), (0.155, 0.72), (0.19, 0.78), (0.25, 0.83), (0.255, 0.95),
             (0.215, 0.955), (0.17, 0.90), (0.03, 0.885), (0.0, 0.885)], "granito", lados=L)
    p.torno([(0.022, 0.885), (0.02, 0.985), (0.035, 0.995), (0.0, 1.01)], "galv", lados=8)
    p.c((0.34, 0, 0.09), (0.3, 0.36, 0.2), "granito")


def bidon(p, inclinado=False):
    """Bidón de 200 litros usado como papelera."""
    L = (18, 10, 7)[p.lod]
    p.torno([(0.0, 0.01), (0.285, 0.0), (0.292, 0.02), (0.283, 0.04), (0.283, 0.28), (0.296, 0.30), (0.283, 0.32), (0.283, 0.56),
             (0.296, 0.58), (0.283, 0.60), (0.283, 0.85), (0.296, 0.875), (0.272, 0.88), (0.268, 0.55), (0.0, 0.55)], "bidon", lados=L)
    if p.lod < 2:
        for _ in range(9):                                      # basura asomando
            x, y = rnd.uniform(-0.18, 0.18), rnd.uniform(-0.18, 0.18)
            z = rnd.uniform(0.78, 0.9)
            p.cara([(x - 0.1, y - 0.05, z - 0.08), (x + 0.09, y - 0.07, z), (x + 0.06, y + 0.1, z - 0.03)], AT,
                   [uv(rnd.choice(["papel", "kraft", "papel", "rojo"]))[:2]] * 3, (0, 0, 1))


def cesta(p):
    """Cesta de alambre."""
    L = (20, 12, 8)[p.lod]
    for k in range(L):
        a, b = 2 * math.pi * k / L, 2 * math.pi * (k + 1) / L
        q = [(0.22 * math.cos(a), 0.22 * math.sin(a), 0.03), (0.22 * math.cos(b), 0.22 * math.sin(b), 0.03),
             (0.30 * math.cos(b), 0.30 * math.sin(b), 0.82), (0.30 * math.cos(a), 0.30 * math.sin(a), 0.82)]
        u = [(k * 0.25, 0), ((k + 1) * 0.25, 0), ((k + 1) * 0.25, 1.6), (k * 0.25, 1.6)]
        n = (math.cos((a + b) / 2), math.sin((a + b) / 2), 0)
        p.cara(q, MAL, u, n)
        p.cara(q[::-1], MAL, u[::-1], (-n[0], -n[1], 0))
    for r, z in ((0.222, 0.03), (0.305, 0.83)):
        p.t([(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, L + 1)], 0.014, "galv", lados=5)
    for i in range(8 if p.lod == 0 else 0):
        x, y = rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12)
        z = rnd.uniform(0.1, 0.45)
        p.cara([(x - 0.1, y - 0.06, z), (x + 0.1, y - 0.04, z + 0.06), (x, y + 0.11, z + 0.02)], AT,
               [uv(rnd.choice(["papel", "kraft"]))[:2]] * 3, (0, 0, 1))


def senal_parks(p, celda="parks"):
    for y in (-0.3, 0.3):
        p.t([(-0.02, y, 0), (-0.02, y, 1.45)], 0.025, "negro")
    p.placa((0.01, 0, 1.3), (1, 0, 0), 0.75, 0.25, celda, dorso="verde_p")


def senal_parrillas(p):
    senal_parks(p, "parrillas")


def sombrilla_cafe(p):
    """Sombrillas amarillas junto a la casa de los veleros (F039, mayo de 1982)."""
    p.t([(0, 0, 0), (0, 0, 2.25)], 0.025, "galv", tapas=True)
    p.torno([(1.15, 1.98), (0.75, 2.2), (0.04, 2.38), (0.0, 2.39)], "amarillo", lados=(16, 8, 8)[p.lod])
    p.torno([(1.15, 1.86), (1.15, 1.98)], "amarillo", lados=(16, 8, 8)[p.lod])
    p.torno([(0.0, 2.36), (1.13, 1.96)], "amarillo", lados=(16, 8, 8)[p.lod])
    p.torno([(0.0, 0.0), (0.22, 0.0), (0.05, 0.08)], "hierro")


def senal_bici(p):
    p.t([(-0.02, 0, 0), (-0.02, 0, 2.35)], 0.032, "galv", tapas=True)
    p.placa((0.016, 0, 2.08), (1, 0, 0), 0.6, 0.45, "bici", dorso="alum")


def bici(p):
    """Bicicleta de carreras de diez marchas apoyada en su pata. Larga en x."""
    for x in (-0.53, 0.53):
        rueda(p, (x, 0, 0.34), 0.325, 16, llanta="negro", radio="galv")
    pedal, sillin, direccion, eje_t, eje_d = (-0.08, 0, 0.30), (-0.19, 0, 0.82), (0.37, 0, 0.80), (-0.53, 0, 0.34), (0.53, 0, 0.34)
    cuadro = [(pedal, sillin), (sillin, direccion), (direccion, pedal), (pedal, eje_t), (sillin, eje_t), ((0.34, 0, 0.90), eje_d),
              (sillin, (-0.22, 0, 0.92)), ((0.34, 0, 0.90), (0.40, 0, 0.98))]
    for a, b in cuadro:
        p.t([a, b], 0.016, "rojo", lados=(6, 4, 3)[p.lod])
    p.c((-0.23, 0, 0.945), (0.26, 0.1, 0.05), "cuero")
    for s in (-1, 1):
        p.t([(0.40, 0, 0.98), (0.44, s * 0.2, 0.98), (0.54, s * 0.21, 0.92), (0.50, s * 0.21, 0.83)], 0.013, "negro", lados=4)
        p.t([(-0.08, 0, 0.30), (-0.08 + s * 0.16, s * 0.09, 0.30 - s * 0.05)], 0.012, "galv", lados=4)
    p.t([(-0.1, 0, 0.30), (-0.16, 0.2, 0.0)], 0.011, "galv", lados=4)


def cartel_pond(p):
    for y in (-0.76, 0.0, 0.76):
        p.t([(-0.03, y, 0), (-0.03, y, 2.62)], 0.028, "negro", tapas=True)
    p.placa((0.012, 0, 2.0), (1, 0, 0), 1.5, 1.2, "pond", dorso="verde_p")


def cartel_obras(p):
    for y in (-0.36, 0.36):
        p.c((-0.02, y, 0.8), (0.07, 0.07, 1.6), "liston")
    p.placa((0.035, 0, 1.45), (1, 0, 0), 0.9, 0.45, "obras", dorso="alum")


def rotulo_calle(p, a, b):
    p.t([(0, 0, 0), (0, 0, 2.95)], 0.04, "alum", tapas=True)
    for s in (1, -1):
        p.placa((s * 0.012, 0, 3.07), (s, 0, 0), 0.8, 0.2, a)
        p.placa((0, s * 0.012, 2.84), (0, s, 0), 0.8, 0.2, b)


def quiosco(p):
    p.c((0, 0, 1.15), (1.1, 2.4, 2.3), "verde_p")
    p.placa((0.556, 0, 1.0), (1, 0, 0), 2.2, 1.1, "prensa", atlas=M, mat=AT)
    p.c((0.72, 0, 0.42), (0.35, 2.3, 0.08), "verde_p")
    p.perfil([(-0.7, 2.3), (0.95, 2.3), (0.9, 2.4), (0.1, 2.62), (-0.7, 2.44)], 0, 2.65, "verde_p")
    for k in range(5 if p.lod < 2 else 0):
        p.c((0.73, -0.9 + 0.45 * k, 0.5), (0.3, 0.36, 0.08 + 0.02 * (k % 2)), "papel")


def rueda(p, c, r, radios, llanta="negro", radio="rojo"):
    cx, cy, cz = c
    n = (24, 14, 8)[p.lod]
    p.t([(cx + r * math.cos(a), cy, cz + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)], 0.022 + r * 0.02, llanta, lados=(6, 4, 3)[p.lod])
    if p.lod < 2:
        p.t([(cx + (r - 0.05) * math.cos(a), cy, cz + (r - 0.05) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)], 0.018, radio, lados=4)
        for a in np.linspace(0, 2 * math.pi, radios if p.lod == 0 else radios // 2, endpoint=False):
            p.t([(cx, cy, cz), (cx + (r - 0.04) * math.cos(a), cy, cz + (r - 0.04) * math.sin(a))], 0.012, radio, lados=4)
    p.t([(cx, cy - 0.07, cz), (cx, cy + 0.07, cz)], 0.06, radio, tapas=True)


def carrito(p):
    """Carro de perritos de acero con sombrilla Sabrett. Largo en y; el vendedor, en -x."""
    p.c((0, 0, 0.72), (0.72, 1.45, 0.66), "alum")
    p.c((0, 0, 1.075), (0.78, 1.52, 0.05), "galv")
    for y in (-0.42, 0.05, 0.45):
        p.torno([(0.14, 1.1), (0.14, 1.14), (0.1, 1.17), (0.0, 1.18)], "galv", centro=(0.05, y))
    p.placa((0.362, 0, 0.72), (1, 0, 0), 1.2, 0.36, "sombrilla", atlas=M, mat=AT)
    for x in (-0.4, 0.4):
        rueda(p, (x, -0.45, 0.25), 0.25, 8, radio="galv")
    p.t([(0, 0.6, 0.0), (0, 0.6, 0.4)], 0.025, "galv")
    p.t([(-0.3, -0.72, 0.95), (-0.3, -1.0, 1.0), (0.3, -1.0, 1.0), (0.3, -0.72, 0.95)], 0.018, "galv", lados=5)
    p.t([(0, 0.25, 1.08), (0, 0.25, 2.18)], 0.02, "galv")
    n = 16 if p.lod == 0 else 8
    u0, v0, u1, v1 = uv("sombrilla")
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        pa = (1.15 * math.cos(a), 0.25 + 1.15 * math.sin(a), 2.02)
        pb = (1.15 * math.cos(b), 0.25 + 1.15 * math.sin(b), 2.02)
        s, t = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
        for pts, us, out in (([pa, pb, (0, 0.25, 2.45)], [(s, v0), (t, v0), ((s + t) / 2, v1)], (0, 0, 1)),
                             ([pa, pb, (0, 0.25, 2.43)], [(s, v0), (t, v0), ((s + t) / 2, v1)], (0, 0, -1))):
            p.cara(pts, AT, us, out)
        if p.lod == 0:
            p.cara([pa, pb, (pb[0], pb[1], 1.9), (pa[0], pa[1], 1.9)], AT, [(s, v1 - 0.01), (t, v1 - 0.01), (t, v1), (s, v1)],
                   (math.cos((a + b) / 2), math.sin((a + b) / 2), 0))


def coche(p):
    """Victoria de paseo (F036, F070): caja negra, capota plegada atrás, pescante alto, ruedas rojas. +x = hacia el caballo."""
    for y in (-0.78, 0.78):
        rueda(p, (-0.75, y, 0.62), 0.62, 14)
        rueda(p, (0.95, y * 0.95, 0.45), 0.45, 12)
    p.perfil([(-1.25, 0.95), (-1.1, 0.72), (0.15, 0.68), (0.35, 0.95), (0.3, 1.05), (-0.05, 0.92), (-0.55, 0.92), (-0.65, 1.3), (-1.2, 1.32)],
             0, 1.18, "negro")
    p.perfil([(-1.18, 1.02), (-1.1, 0.84), (0.1, 0.8), (0.18, 0.9), (-0.6, 0.86), (-0.72, 1.2), (-1.14, 1.22)], 0, 1.2, "granate")
    p.c((-0.95, 0, 1.0), (0.42, 1.02, 0.14), "cuero")                          # asiento de atrás
    p.c((-1.17, 0, 1.3), (0.12, 1.02, 0.5), "cuero")
    p.c((0.02, 0, 0.9), (0.28, 0.98, 0.1), "cuero")
    capota = [(-1.22, 1.3), (-1.5, 1.55), (-1.45, 1.78), (-1.12, 1.9), (-0.86, 1.86), (-1.08, 1.7), (-1.22, 1.5)]
    p.perfil(capota, 0, 1.12, "negro")
    p.perfil([(0.35, 0.95), (0.55, 0.95), (1.0, 1.25), (0.95, 1.3), (0.5, 1.02), (0.3, 1.04)], 0, 0.95, "negro")   # tablero del pescante
    p.c((0.62, 0, 1.38), (0.34, 0.95, 0.12), "cuero")
    p.c((0.46, 0, 1.55), (0.06, 0.95, 0.3), "negro")
    for y in (-0.45, 0.45):
        p.t([(0.62, y, 1.32), (0.55, y, 0.95), (0.3, y, 0.9)], 0.025, "negro")
        p.t([(-0.75, y * 1.55, 0.62), (-0.75, y, 0.72)], 0.03, "negro")
        for x in (-0.75, 0.95):                                                 # guardabarros
            r = 0.72 if x < 0 else 0.54
            z = 0.62 if x < 0 else 0.45
            p.t([(x + r * math.cos(a), y * 1.72, z + r * math.sin(a)) for a in np.linspace(0.6, 2.55, 7)], 0.035, "negro", lados=4)
        p.t([(1.0, y * 0.9, 0.55), (2.0, y * 0.95, 0.95), (3.1, y * 0.85, 1.05)], 0.03, "negro")          # varas
        p.t([(1.02, y * 1.05, 1.35), (1.02, y * 1.05, 1.55)], 0.055, "negro", tapas=True)                  # faroles
    p.t([(-0.75, -0.85, 0.62), (-0.75, 0.85, 0.62)], 0.035, "negro")
    p.t([(0.95, -0.82, 0.45), (0.95, 0.82, 0.45)], 0.035, "negro")


def caseta(p):
    """Caseta de madera de guarda."""
    p.c((0, 0, 1.15), (1.8, 2.0, 2.3), "verde_p")
    p.perfil([(-1.15, 2.3), (1.15, 2.3), (0.0, 2.95)], 0, 2.3, "hierro")
    p.c((0.905, -0.45, 0.98), (0.03, 0.72, 1.9), "madera_osc")
    p.c((0.905, 0.45, 1.45), (0.03, 0.7, 0.62), "negro")


# ------------------------------------------------------------------ calcas sueltas
def suelo_calca(p, celda, lado):
    a = lado / 2
    p.calca([(-a, -a, 0.012), (a, -a, 0.012), (a, a, 0.012), (-a, a, 0.012)], celda, (0, 0, 1))


def lata(p):
    p.tubo([(-0.06, 0, 0.033), (0.06, 0, 0.033)], 0.033, AT, 7, uv("rojo", margen=30), None, True)


def pintada_muro(p, celda):
    """Calca vertical de 1,0 x 0,75 m, mirando a +x, centrada en el origen."""
    p.calca([(0.015, -0.5, -0.37), (0.015, 0.5, -0.37), (0.015, 0.5, 0.37), (0.015, -0.5, 0.37)], celda, (1, 0, 0))


PIEZAS = {
    "banco": banco_hormigon,
    "banco_pintado": lambda p: banco_hormigon(p, (), "verde", "tag0"),
    "banco_pintado2": lambda p: banco_hormigon(p, (), "verde_desc", "tag2"),
    "banco_viejo": lambda p: banco_hormigon(p, (), "verde_desc"),
    "banco_roto": lambda p: banco_hormigon(p, (5,), "verde_desc", "tag5"),
    "banco_roto2": lambda p: banco_hormigon(p, (1, 6), "verde_desc"),
    "banco_hierro": banco_hierro,
    "banco_hierro_viejo": lambda p: banco_hierro(p, (2,), "verde_desc", "tag8"),
    "banco_mundial": lambda p: banco_hierro(p, (), "verde", None, True),
    "farola": farola, "farola_rota": lambda p: farola(p, True), "farola_avenida": farola_avenida,
    "valla_malla": valla_malla, "cartel_ogg": cartel_ogg, "barandilla_madera": barandilla_madera, "valla_nieve": valla_nieve,
    "barandilla_tubo": barandilla_tubo, "aro": aro, "fuente_beber": fuente, "bidon": bidon, "cesta": cesta,
    "senal_parks": senal_parks, "senal_parrillas": senal_parrillas, "cartel_pond": cartel_pond, "cartel_obras": cartel_obras,
    "rotulo_59_5": lambda p: rotulo_calle(p, "5 AV", "W 59 ST"), "rotulo_cps": lambda p: rotulo_calle(p, "5 AV", "CENTRAL PARK SO"),
    "rotulo_72w": lambda p: rotulo_calle(p, "CENTRAL PARK W", "W 72 ST"), "rotulo_72e": lambda p: rotulo_calle(p, "5 AV", "E 72 ST"),
    "rotulo_81w": lambda p: rotulo_calle(p, "CENTRAL PARK W", "W 81 ST"), "rotulo_79e": lambda p: rotulo_calle(p, "5 AV", "E 79 ST"),
    "rotulo_65w": lambda p: rotulo_calle(p, "CENTRAL PARK W", "W 65 ST"),
    "sombrilla_cafe": sombrilla_cafe, "senal_bici": senal_bici, "bici": bici,
    "quiosco": quiosco, "carrito": carrito, "coche_caballos": coche, "caseta": caseta, "lata": lata,
}
for _k in ("periodico", "papel_bola", "vaso", "hojas0", "hojas1", "anillas", "colillas"):
    PIEZAS["s_" + _k] = lambda p, k=_k: suelo_calca(p, k, {"periodico": 0.45, "papel_bola": 0.3, "vaso": 0.28, "anillas": 0.3,
                                                           "colillas": 0.3}.get(k, 1.1))
for _i in (1, 3, 4, 6, 7, 9, 10, 11):
    PIEZAS[f"pintada{_i}"] = lambda p, i=_i: pintada_muro(p, f"tag{i}")


def main():
    global rnd
    solo = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    tris = {}
    for nombre in (solo or PIEZAS):
        for lod in (0, 1, 2):
            rnd = random.Random(81 + len(nombre))
            p = P(lod)
            PIEZAS[nombre](p)
            n = exportar(p, nombre + (f"_lod{lod}" if lod else ""), AQUI, suave=45)
            tris.setdefault(nombre, []).append(n)
    print("TRIS", tris)
    mats = {
        AT: {"tipo": "opaco", "color": "tex/mob.png", "normal": "tex/mob_n.png", "rugosidad": "tex/mob_r.png", "metal": 0.15, "variacion": 0.2},
        ROT: {"tipo": "opaco", "color": "tex/mob_rot.png", "rugosidad": 0.55, "metal": 0.0},
        CAL: {"tipo": "recortado", "color": "tex/mob_calca.png", "rugosidad": 0.75, "metal": 0.0},
        MAL: {"tipo": "recortado", "color": "tex/mob_malla.png", "rugosidad": 0.45, "metal": 0.6},
    }
    (AQUI / "materiales_mob.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")


main()
