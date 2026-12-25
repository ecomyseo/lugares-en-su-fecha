"""Constructor de la pieza «sur»: cada malla en su marco (x, y girados; z desde el suelo), UV a escala real según la ranura."""
import json
import math
from pathlib import Path

import numpy as np

from malla import Malla

AQUI = Path(__file__).parent
M = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
UP = np.array((0.0, 0.0, 1.0))


class B(Malla):
    def ca(self, pts, mat, out=None, uv=None):
        pts = [np.array(p, float) for p in pts]
        mat = "sur_" + mat
        if uv is None:
            n = np.zeros(3)
            for i, a in enumerate(pts):
                b = pts[(i + 1) % len(pts)]
                n += ((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1]))
            n /= np.linalg.norm(n) + 1e-12
            s = M[mat]["m"]
            if abs(n[2]) > 0.95:
                uv = [(p[0] / s, p[1] / s) for p in pts]
            else:
                t = np.cross(UP, n)
                t /= np.linalg.norm(t)
                w = np.cross(n, t)
                if w[2] < 0:
                    w, t = -w, -t
                uv = [(float(p @ t) / s, float(p @ w) / s) for p in pts]
        self.cara(pts, mat, uv, out)

    def box(self, x0, y0, z0, x1, y1, z1, mat, abajo=False, arriba=True):
        self.ca([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], mat, (0, -1, 0))
        self.ca([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], mat, (0, 1, 0))
        self.ca([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], mat, (1, 0, 0))
        self.ca([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], mat, (-1, 0, 0))
        if arriba:
            self.ca([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat, (0, 0, 1))
        if abajo:
            self.ca([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], mat, (0, 0, -1))

    def viga(self, a, b, g, mat, h=None):
        """Listón de sección g x (h or g) entre dos puntos."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        d /= np.linalg.norm(d) + 1e-12
        u = np.cross(d, UP if abs(d[2]) < 0.95 else (1.0, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(u, d)
        u, w = u * g / 2, w * (h or g) / 2
        e = [-u - w, u - w, u + w, -u + w]
        for i in range(4):
            j = (i + 1) % 4
            self.ca([a + e[i], a + e[j], b + e[j], b + e[i]], mat, e[i] + e[j])
        self.ca([a + x for x in e], mat, -d)
        self.ca([b + x for x in e], mat, d)

    def torno(self, c, perfil, mat, n=16, a0=0.0, arco=2 * math.pi, suave=True):
        """Superficie de revolución: perfil [(radio, z), ...] de abajo arriba."""
        cx, cy, cz = c
        ang = [a0 + arco * k / n for k in range(n + 1)]
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            for k in range(n):
                q = []
                for r, z, a in ((r0, z0, ang[k]), (r0, z0, ang[k + 1]), (r1, z1, ang[k + 1]), (r1, z1, ang[k])):
                    q.append((cx + r * math.cos(a), cy + r * math.sin(a), cz + z))
                am = (ang[k] + ang[k + 1]) / 2
                out = (math.cos(am) * (z1 - z0), math.sin(am) * (z1 - z0), r0 - r1)
                if r1 < 1e-4:
                    q = q[:3]
                elif r0 < 1e-4:
                    q = [q[0], q[2], q[3]]
                self.ca(q, mat, out)

    def poli(self, pts, z0, z1, mat, tapa=None, fondo=False):
        """Prisma de un polígono antihorario."""
        n = len(pts)
        for i in range(n):
            (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
            self.ca([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], mat, (by - ay, ax - bx, 0))
        if tapa is not False:
            self.ca([(x, y, z1) for x, y in pts], tapa or mat, (0, 0, 1))

    def pared(self, p0, p1, z0, z1, mat, huecos=(), lod=0, fondo=0.28, marco="pintura_blanca", piedra="caliza", vidrio="vidrio", fino=True):
        """Pared de p0 a p1 (cara exterior a la derecha del recorrido) con huecos de verdad.
        hueco = (s centro, ancho, z bajo, z alto, arco, tipo) con tipo: 'v' ventana, 'p' puerta, 'a' abierto, 't' tapiado."""
        p0, p1 = np.array(p0, float), np.array(p1, float)
        L = float(np.linalg.norm(p1 - p0))
        if L < 0.02:
            return
        t = (p1 - p0) / L
        n = np.array((t[1], -t[0]))

        def P(s, z, d=0.0):
            q = p0 + t * s - n * d
            return (q[0], q[1], z)

        out = (n[0], n[1], 0)

        def q(s0, s1, za, zb, m=mat, d=0.0):
            if s1 - s0 > 0.005 and zb - za > 0.005:
                self.ca([P(s0, za, d), P(s1, za, d), P(s1, zb, d), P(s0, zb, d)], m, out)

        hs = sorted([h for h in huecos if h[1] / 2 < h[0] < L - h[1] / 2], key=lambda h: h[0])
        if lod == 2:
            q(0, L, z0, z1)
            for s, w, zb, zt, arco, tipo in hs:
                q(s - w / 2, s + w / 2, zb, zt, "vidrio", -0.02)
            return
        cols = {}
        for h in hs:
            cols.setdefault((round(h[0], 3), round(h[1], 3)), []).append(h)
        ant = 0.0
        for (s, w), lista in sorted(cols.items()):
            a, b = s - w / 2, s + w / 2
            q(ant, a, z0, z1)
            ant = b
            base = z0
            for s_, w_, zb, zt, arco, tipo in sorted(lista, key=lambda h: h[2]):
                q(a, b, base, zb)
                r = w / 2
                ya = zt - r if arco else zt
                ns = (8 if lod == 0 and fino else 4) if arco else 1
                xs = [a + w * i / ns for i in range(ns + 1)]
                tops = [ya + math.sqrt(max(0.0, r * r - (x - s) ** 2)) if arco else zt for x in xs]
                if arco:
                    for i in range(ns):
                        self.ca([P(xs[i], tops[i]), P(xs[i + 1], tops[i + 1]), P(xs[i + 1], zt), P(xs[i], zt)], mat, out)
                base = zt
                d = fondo
                # mochetas, alféizar y dintel
                self.ca([P(a, zb), P(a, ya), P(a, ya, d), P(a, zb, d)], mat, (t[0], t[1], 0))
                self.ca([P(b, zb), P(b, ya), P(b, ya, d), P(b, zb, d)], mat, (-t[0], -t[1], 0))
                self.ca([P(a, zb), P(b, zb), P(b, zb, d), P(a, zb, d)], piedra, (0, 0, 1))
                for i in range(ns):
                    self.ca([P(xs[i], tops[i]), P(xs[i + 1], tops[i + 1]), P(xs[i + 1], tops[i + 1], d), P(xs[i], tops[i], d)], piedra, (0, 0, -1))
                if tipo != "a":
                    m = {"v": vidrio, "p": "pintura_verde", "t": "madera"}[tipo]
                    self.ca([P(a, zb, d), P(b, zb, d)] + [P(xs[i], tops[i], d) for i in range(ns, -1, -1)], m, out)
                if lod == 0 and fino and tipo in "vp":
                    dm = d - 0.03
                    g = 0.07
                    self.viga(P(a + g / 2, zb, dm), P(a + g / 2, ya, dm), g, marco)
                    self.viga(P(b - g / 2, zb, dm), P(b - g / 2, ya, dm), g, marco)
                    self.viga(P(s, zb, dm), P(s, zt - 0.02, dm), 0.05, marco)
                    for z in [zb + g / 2, ya] + ([zb + (ya - zb) / 2] if ya - zb > 1.3 else []):
                        self.viga(P(a, z, dm), P(b, z, dm), 0.06, marco)
                    for i in range(ns):
                        self.viga(P(xs[i], tops[i] - 0.03, dm), P(xs[i + 1], tops[i + 1] - 0.03, dm), 0.06, marco)
                if lod == 0:
                    # alféizar saliente y arco o dintel de piedra
                    if tipo == "v":
                        self.viga(P(a - 0.1, zb - 0.07, -0.03), P(b + 0.1, zb - 0.07, -0.03), 0.16, piedra, 0.13)
                    if arco:
                        na = 9 if fino else 3
                        ang = [math.pi - math.pi * i / na for i in range(na + 1)]
                        for i in range(na):
                            q0 = P(s + (r + 0.11) * math.cos(ang[i]), ya + (r + 0.11) * math.sin(ang[i]), -0.02)
                            q1 = P(s + (r + 0.11) * math.cos(ang[i + 1]), ya + (r + 0.11) * math.sin(ang[i + 1]), -0.02)
                            self.viga(q0, q1, 0.08, piedra, 0.22)
                    else:
                        self.viga(P(a - 0.12, zt + 0.11, -0.02), P(b + 0.12, zt + 0.11, -0.02), 0.08, piedra, 0.22)
            q(a, b, base, z1)
        q(ant, L, z0, z1)

    def fila(self, L, ancho, sep, zb, zt, arco=False, tipo="v", margen=1.0):
        """Huecos repartidos a lo largo de una pared de largo L."""
        n = int((L - 2 * margen - ancho) // sep) + 1
        if n < 1:
            return []
        ini = L / 2 - (n - 1) * sep / 2
        return [(ini + i * sep, ancho, zb, zt, arco, tipo) for i in range(n)]

    def dos_aguas(self, x0, y0, x1, y1, ze, zc, eje, mat, hastial=None, vuelo=0.45, lod=0, canto="pintura_roja", g=0.12):
        """Tejado a dos aguas con la cumbrera según eje; hastiales cerrados."""
        if eje == "y":
            def P(u, v, z):
                return (u, v, z)
            a0, a1, b0, b1 = x0, x1, y0, y1
        else:
            def P(u, v, z):
                return (v, u, z)
            a0, a1, b0, b1 = y0, y1, x0, x1
        am = (a0 + a1) / 2
        k = (zc - ze) / (am - a0)
        for lado, ax in ((-1, a0 - vuelo), (1, a1 + vuelo)):
            zv = ze - k * vuelo
            out = P(lado * k, 0, 1)
            self.ca([P(ax, b0 - vuelo, zv + g), P(am, b0 - vuelo, zc + g), P(am, b1 + vuelo, zc + g), P(ax, b1 + vuelo, zv + g)], mat, out)
            self.ca([P(ax, b0 - vuelo, zv), P(am, b0 - vuelo, zc), P(am, b1 + vuelo, zc), P(ax, b1 + vuelo, zv)], "madera",
                   (-out[0], -out[1], -1))
            self.viga(P(ax, b0 - vuelo, zv + g / 2), P(ax, b1 + vuelo, zv + g / 2), 0.06, canto, g + 0.06)
            for b in (b0 - vuelo, b1 + vuelo):
                self.viga(P(ax, b, zv + g / 2), P(am, b, zc + g / 2), 0.08, canto, g + 0.14)
        self.viga(P(am, b0 - vuelo, zc + g + 0.04), P(am, b1 + vuelo, zc + g + 0.04), 0.16, "cobre", 0.1)
        if hastial:
            for b, s in ((b0, -1), (b1, 1)):
                self.ca([P(a0, b, ze), P(a1, b, ze), P(am, b, zc)], hastial, P(0, s, 0))

    def piramide(self, pts, ze, zc, mat, vuelo=0.5, apice=None, linterna=False, canto="pintura_verde"):
        c = np.mean(np.array(pts, float), axis=0) if apice is None else np.array(apice, float)
        e = [c + (np.array(p, float) - c) * (1 + vuelo / (np.linalg.norm(np.array(p) - c) + 1e-9)) for p in pts]
        n = len(e)
        for i in range(n):
            a, b = e[i], e[(i + 1) % n]
            self.ca([(*a, ze), (*b, ze), (*c, zc)], mat, (b[1] - a[1], a[0] - b[0], 3))
            self.viga((*a, ze - 0.06), (*b, ze - 0.06), 0.1, canto, 0.18)
            self.viga((*a, ze + 0.03), (*c, zc + 0.03), 0.14, "cobre", 0.08)
        self.ca([(*p, ze - 0.12) for p in e], "madera", (0, 0, -1))
        if linterna:
            self.torno((c[0], c[1], zc - 0.5), [(0.8, 0), (0.8, 1.2), (1.1, 1.25), (0.45, 1.9), (0.06, 2.2), (0.05, 3.1), (0, 3.15)], "cobre", 8)
