"""blender -b -P gen.py : modela todos los vehículos (lod0, lod1, lod2) y los exporta a glb; escribe materiales.json
y piezas.json (medidas y triángulos). Ejes: morro a +x, z arriba, origen en el suelo bajo el centro."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent.parent / "tools"))
from malla import Malla, exportar  # noqa: E402
from modelos import CELDAS, FILAS, MODELOS  # noqa: E402

PINT, CROMO, DET, VID = "carroceria", "veh_cromo", "veh_detalle", "veh_vidrio"


def uvc(n):
    """Rectángulo UV (u0, v0, u1, v1) de una celda del atlas de detalle."""
    x, y, w, h = CELDAS[n]
    return ((x + 2) / 1024, 1 - (y + h - 2) / 1024, (x + w - 2) / 1024, 1 - (y + 2) / 1024)


class Coche(Malla):
    def __init__(self, nombre, lod):
        super().__init__()
        self.n, self.m, self.lod = nombre, MODELOS[nombre], lod
        m = self.m
        self.L, self.W, self.H = m["L"], m["W"], m["H"]
        self.pint = m.get("esmalte", PINT)
        if m.get("bus"):
            self.pint = "veh_esmalte_bus"
        if nombre == "camion_reparto":
            self.pint = PINT
        self.fila = FILAS[nombre]
        self.ejes = [m["eje_t"] * self.L + m["bat"] / 2, m["eje_t"] * self.L - m["bat"] / 2]
        self.hw = self.W / 2 * m.get("ancho_caja", 1.0)
        x0, x1 = ((m["inv"][k][0] - 0.5) * self.L for k in (0, -1))
        self.cab = (x0, x1, self.zt((x0 + x1) / 2) - 0.02, m["zr"], self.hw * 0.93, 0.0)

    # ---------------- UV
    def uvp(self, p):
        """UV en el atlas de pintura: proyección lateral (x, z); las caras de arriba van a una zona lisa."""
        u = (p[0] + self.L / 2) / self.L
        v = 1 - (self.fila + 1 - min(0.99, max(0.01, p[2] / self.H))) / 16
        return (u, v)

    def pintada(self, pts, out, arriba=False, mat=None, normales=None):
        uv = [(0.05 + 0.9 * (p[0] / self.L + 0.5), 0.03 + 0.05 * (p[1] / self.W + 0.5)) for p in pts] if arriba \
            else [self.uvp(p) for p in pts]
        self.cara(pts, mat or self.pint, uv, out, normales)

    def cristal(self, pts, out, bombeo=0.07):
        """Luna con los datos del habitáculo (x de atrás y de delante, borde bajo, techo, medio ancho) y un poco de curvatura en el reflejo."""
        P = np.array(pts, float)
        n = np.cross(P[1] - P[0], P[-1] - P[0])
        n = n / max(np.linalg.norm(n), 1e-9) * (1 if np.dot(n, out) > 0 else -1)
        c = P.mean(0)
        normales = [n + (p - c) * bombeo * 2 for p in P]
        self.cara(pts, VID, [(0, 0), (1, 0), (1, 1), (0, 1)][:len(pts)], out, [q / np.linalg.norm(q) for q in normales], self.cab)

    def det(self, pts, celda, out, mat=DET, rep=False):
        u0, v0, u1, v1 = uvc(celda)
        if len(pts) == 4:
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        else:
            uv = [((u0 + u1) / 2, (v0 + v1) / 2)] * len(pts)
        self.cara(pts, mat, uv, out)

    def caja_det(self, c, dim, celda, mat=DET):
        u0, v0, u1, v1 = uvc(celda)
        self.caja(c, dim, mat, (u0, v0, u1, v1))

    def cromo(self, c, dim):
        if self.m["cromado"]:
            self.caja(c, dim, CROMO)
        else:
            self.caja_det(c, dim, "gris")

    # ---------------- perfiles
    def zt(self, x):
        t = x / self.L + 0.5
        ts, zs = zip(*self.m["techo"])
        return float(np.interp(t, ts, zs))

    def zb(self, x):
        m = self.m
        z = m["sill"]
        t = x / self.L + 0.5
        z += 0.10 * max(0, (0.08 - t) / 0.08) + 0.06 * max(0, (t - 0.93) / 0.07)
        R = m["r"] + 0.065
        for e in self.ejes:
            if abs(x - e) < R:
                z = max(z, m["r"] + math.sqrt(R * R - (x - e) ** 2) * 1.0)
        return min(z, self.zt(x) - 0.08)

    def ancho(self, x):
        """Media anchura en planta: se redondea en los extremos."""
        m = self.m
        e = m["redondeo"] * (self.L if not m.get("bus") else 6.0)
        d = self.L / 2 - abs(x)
        f = 1.0
        if d < e:
            f = 1 - (0.06 if m["redondeo"] < 0.1 else 0.28) * (1 - d / e) ** 2
        return self.hw * f

    def anillo(self, x):
        m = self.m
        w, zb, zt = self.ancho(x), self.zb(x), self.zt(x)
        zm = min(max(m["medio"], zb + 0.035), zt - 0.11)
        c = m["corona"]
        p = [(0, zb), (w * (0.893 if self.lod == 0 else 0.86), zb), (w * 0.975, zb + 0.03), (w, zm), (w * 0.992, zm + 0.035), (w * 0.968, zt - 0.065),
             (w * 0.91, zt - 0.008), (w * 0.55, zt + c * 0.7), (0, zt + c)]
        if self.lod == 1:
            p = [p[i] for i in (0, 2, 3, 6, 8)]
        if self.lod == 2:
            p = [p[i] for i in (0, 3, 6, 8)]
        izq = [(-y, z) for y, z in p[-2:0:-1]]
        return [(x, y, z) for y, z in p + izq]

    def estaciones(self):
        L, m = self.L, self.m
        xs = {(t - 0.5) * L for t, _ in m["techo"]}
        if self.lod < 2:
            R = m["r"] + 0.065
            for e in self.ejes:
                for a in np.linspace(0, math.pi, 17 if self.lod == 0 else 7):
                    xs.add(e - R * math.cos(a))
                xs.update((e - R - 0.02, e + R + 0.02))
            paso = (0.12 if not m.get("bus") else 0.55) if self.lod == 0 else (1.2 if not m.get("bus") else 3)
            xs.update(np.arange(-L / 2, L / 2, paso))
            for d in (0.02, 0.06, 0.13):
                xs.update((-L / 2 + d, L / 2 - d))
        else:
            xs = {-L / 2, L / 2, self.ejes[0], self.ejes[1]}
        xs.update((-L / 2, L / 2))
        out = []
        for x in sorted(float(v) for v in xs):
            if -L / 2 <= x <= L / 2 and (not out or x - out[-1] > 0.012):
                out.append(x)
        out[-1] = L / 2
        return out

    # ---------------- carrocería baja
    def lado(self, x, z):
        """Media anchura de la chapa a la altura z: faldón metido, panza suave hasta la línea de carácter y hombro redondeado."""
        m = self.m
        w, zt = self.ancho(x), self.zt(x)
        zs, zm = m["sill"], min(m["medio"], zt - 0.16)
        zh = zt - 0.065
        if z <= zs + 0.05:
            f = max(0.0, (zs + 0.05 - z) / 0.05)
            return w * (0.978 - 0.085 * f * f)
        if z <= zm:
            return w * (1.0 - 0.022 * ((zm - z) / max(zm - zs - 0.05, 0.05)) ** 2)
        if z <= zh:
            return w * (0.996 - 0.030 * ((z - zm) / max(zh - zm, 0.05)) ** 1.6)
        f = min(1.0, (z - zh) / 0.057)                              # cuarto de elipse: de la cintura al capó
        return w * (0.966 - 0.056 * (1 - math.sqrt(max(0.0, 1 - f * f))))

    def piel(self, x, z):
        """Media anchura de la chapa donde se pegan los adornos: la curva en el modelo de cerca, el plano en los de lejos;
        por encima de la cintura (furgones y autobuses) la caja sube recta."""
        if self.lod:
            return self.ancho(x)
        if z > self.zt(x) - 0.065:
            return self.ancho(x) * (0.966 if not self.m.get("bus") else 0.995)
        return self.lado(x, z)

    def cotas(self, x):
        """Alturas a las que se corta el costado."""
        zs, zt = self.m["sill"], self.zt(x)
        zm, zh = min(self.m["medio"], zt - 0.16), zt - 0.065
        a = [zs, zs + 0.02, zs + 0.05, zs + 0.05 + (zm - zs - 0.05) * 0.4, zm, zm + (zh - zm) * 0.3, zm + (zh - zm) * 0.7, zh]
        return a + [zh + 0.057 * math.sin(t) for t in (0.45, 0.85, 1.2, math.pi / 2)]

    def costado(self, xs):
        """Los dos costados y el hombro, con la normal exacta de la superficie en cada esquina."""
        m = self.m
        zs = m["sill"]

        def normal(x, z, hacia, s):
            e = 0.004
            z = min(max(z, zs + 0.001), self.zt(x) - 0.0085)
            z1 = min(z + hacia * e, self.zt(x) - 0.0082)
            dz = (self.lado(x, z1) - self.lado(x, z)) / (z1 - z) if abs(z1 - z) > 1e-6 else -8.0
            x0, x1 = max(x - 0.05, -self.L / 2), min(x + 0.05, self.L / 2)
            k = min(max((z - zs) / (self.zt(x) - zs), 0), 1)
            en = lambda q: self.lado(q, zs + (self.zt(q) - 0.0085 - zs) * k)
            dx = (en(x1) - en(x0)) / (x1 - x0)
            n = np.array((-dx, 1.0, -dz))
            n /= np.linalg.norm(n)
            return (n[0], s * n[1], n[2])

        for xa, xb in zip(xs, xs[1:]):
            ca, cb = self.cotas(xa), self.cotas(xb)
            ba, bb = self.zb(xa), self.zb(xb)
            for k in range(len(ca) - 1):
                q = [(xa, max(ca[k], ba)), (xb, max(cb[k], bb)), (xb, max(cb[k + 1], bb)), (xa, max(ca[k + 1], ba))]
                if q[2][1] - q[1][1] < 1e-4 and q[3][1] - q[0][1] < 1e-4:
                    continue
                for s in (1, -1):
                    pts = [(x, s * self.lado(x, z), z) for x, z in q]
                    nor = [normal(q[0][0], q[0][1], 1, s), normal(q[1][0], q[1][1], 1, s), normal(q[2][0], q[2][1], -1, s), normal(q[3][0], q[3][1], -1, s)]
                    self.pintada(pts, (0, s, 0.05), normales=nor)

    def caja_baja(self):
        xs = self.estaciones()
        if self.lod == 0:
            self.costado(xs)
        an = [self.anillo(x) for x in xs]
        n = len(an[0])
        for i in range(len(xs) - 1):
            a, b = an[i], an[i + 1]
            for k in range(n):
                q = [a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]]
                cen = np.mean(q, axis=0)
                zc = (self.zb(cen[0]) + self.zt(cen[0])) / 2
                out = (0, cen[1], cen[2] - zc)
                medio = (n - 2) // 2 + 1
                if self.lod == 0 and k in (1, 2, 3, 4, 5, n - 2, n - 3, n - 4, n - 5, n - 6):
                    continue                                                 # los costados ya están (costado)
                if k in (0, n - 1):
                    self.det(q, "bajos", (0, 0, -1))
                else:
                    arriba = abs(cen[1]) < self.ancho(cen[0]) * 0.9 and cen[2] > zc
                    mat = None
                    self.pintada(q, out, arriba, mat)
                _ = medio
        for i, d in ((0, -1), (-1, 1)):
            r = an[i]
            if self.lod == 0:                                    # el testero casa punto a punto con los costados
                x, zb = xs[i], self.zb(xs[i])
                mitad = [(x, 0.0, zb)] + [(x, self.lado(x, max(z, zb)), max(z, zb)) for z in self.cotas(x)] + [r[k] for k in (7, 8)]
                r = mitad + [(a, -b, c) for a, b, c in mitad[-2:0:-1]]
                r = [p for k, p in enumerate(r) if k == 0 or np.linalg.norm(np.subtract(p, r[k - 1])) > 1e-4]
            self.pintada(list(r), (d, 0, 0), True)

    def pasos_de_rueda(self):
        m = self.m
        R = m["r"] + 0.065
        for e in self.ejes:
            for s in (1, -1):
                y = s * (self.hw - 0.30)
                pts = [(e - R, y, m["sill"] - 0.05)] + [(e - R * math.cos(a), y, m["r"] + R * math.sin(a))
                                                        for a in np.linspace(0, math.pi, 7)] + [(e + R, y, m["sill"] - 0.05)]
                self.det(pts, "bajos", (0, s, 0))
                if self.lod == 0:
                    arco = [(e - (R + 0.008) * math.cos(a), s * (self.ancho(e) + 0.004), m["r"] + (R + 0.008) * math.sin(a))
                            for a in np.linspace(0.12, math.pi - 0.12, 14)]
                    self.tubo(arco, 0.014, CROMO if m["cromado"] else DET, 3, uv=uvc("negro"))

    # ---------------- habitáculo
    def habitaculo(self):
        m, L = self.m, self.L
        zr, tumbo = m["zr"], m["tumbo"]
        bus = m.get("bus")
        inv = m["inv"]
        seg = m["seg"]
        if self.lod == 2:
            inv, seg = [inv[0], inv[-1]], "g"
        div = []
        for tb, ta in inv:
            xb, xa = (tb - 0.5) * L, (ta - 0.5) * L
            zb = self.zt(xb) - 0.02
            wb = self.ancho(xb) * (0.915 if not bus else 0.995)
            wa = wb - (zr - zb) * tumbo / 0.45 * 0.45
            za = zr - 0.07 if not bus else zr - 0.22
            if "alto_inv" in m and self.lod < 2:
                za = m["alto_inv"][len(div)]
            div.append(((xb, wb, zb), (xa, wa, za)))
        blanco = m.get("techo_blanco")
        for (b0, a0), (b1, a1), t in zip(div, div[1:], seg):
            for s in (1, -1):
                q = [(b0[0], s * b0[1], b0[2]), (b1[0], s * b1[1], b1[2]), (a1[0], s * a1[1], a1[2]), (a0[0], s * a0[1], a0[2])]
                out = (0, s, 0.2)
                if t == "g":
                    self.cristal(q, out)
                elif t == "v":
                    self.det(q, "vinilo", out)
                elif blanco:
                    self.det(q, "blanco", out)
                else:
                    self.pintada(q, out)
        # techo, parabrisas y luneta comparten la curva transversal

        def curva(x, w, z, alto, panza=0.0):
            """Sección del techo: del borde derecho al izquierdo."""
            pts = [(1, 0), (0.90, 0.75), (0.55, 0.95), (0, 1.0), (-0.55, 0.95), (-0.90, 0.75), (-1, 0)]
            if self.lod:
                pts = [pts[i] for i in (0, 1, 3, 5, 6)]
            return [(x + panza * (1 - abs(f) ** 2), f * w, z + (alto - z) * h) for f, h in pts]

        cima = zr + m["corona"] * 0.3
        t0, t1 = div[0][1], div[-1][1]
        xs = np.linspace(t0[0], t1[0], 2 if self.lod == 2 else (4 if self.lod else 8))
        if "alto_inv" in m and self.lod < 2:
            xs = np.array([d[1][0] for d in div])
        zs = np.interp(xs, [d[1][0] for d in div], [d[1][2] for d in div])
        ws = np.interp(xs, [d[1][0] for d in div], [d[1][1] for d in div])
        filas = [curva(x, w, z, z + 0.06 if "alto_inv" in m else cima) for x, w, z in zip(xs, ws, zs)]
        vinilo = m.get("vinilo")
        for a, b in zip(filas, filas[1:]):
            for k in range(len(a) - 1):
                q = [a[k], b[k], b[k + 1], a[k + 1]]
                out = (0, q[0][1] + q[2][1], 1.5)
                if vinilo:
                    self.det(q, "vinilo", out)
                elif blanco or bus:
                    self.det(q, "blanco", out)
                else:
                    self.pintada(q, out, True)
        panza = m.get("panza", 0.06)
        for (bajo, alto), fila, sentido, pz in ((div[-1], filas[-1], 1, panza), (div[0], filas[0], -1, -panza * 0.5)):
            n = len(fila)
            base = curva(bajo[0], bajo[1], bajo[2], bajo[2] + m["corona"], pz)
            base = [(p[0], p[1], bajo[2] + (m["corona"] * h if n else 0)) for p, h in zip(base, [0, .6, .9, 1, .9, .6, 0] if not self.lod else [0, .6, 1, .6, 0])]
            medio = [tuple(np.add(np.multiply(a, 0.5), np.multiply(b, 0.5)) + (pz * 0.5 * (1 - (a[1] / max(bajo[1], .1)) ** 2), 0, 0))
                     for a, b in zip(base, fila)]
            tiras = (base, medio, fila) if not self.lod else (base, fila)
            for a, b in zip(tiras, tiras[1:]):
                for k in range(n - 1):
                    q = [a[k], a[k + 1], b[k + 1], b[k]]
                    self.cara(q, VID, [(0, 0), (1, 0), (1, 1), (0, 1)], (sentido, 0, 0.6), None, self.cab)
            if bus:           # visera y caja de destino sobre el parabrisas; hastial trasero de chapa
                z = alto[2]
                if sentido > 0:
                    x = alto[0] + 0.02
                    w = alto[1]
                    self.det([(x, -w * 0.62, z - 0.02), (x, w * 0.62, z - 0.02), (x - 0.02, w * 0.62, zr - 0.07),
                              (x - 0.02, -w * 0.62, zr - 0.07)], "destino" if bus == "gmc" else "destino2", (1, 0, 0))
        if self.lod == 2:
            return
        # montantes y junquillos
        material = CROMO if m["cromado"] else DET
        uv = uvc("negro") if not m["cromado"] else None
        for s in (1, -1):
            if m["cromado"] or bus:
                self.tubo([(b[0], s * (b[1] + 0.004), b[2] + 0.012) for b, a in div], 0.013, material, 4 if not self.lod else 3, uv=uv)
                self.tubo([(a[0], s * (a[1] + 0.006), a[2] + 0.005) for b, a in div], 0.012, material, 4 if not self.lod else 3, uv=uv)
            for i, (b, a) in enumerate(div):
                ext = i in (0, len(div) - 1)
                r = 0.03 if ext else 0.018
                pintar = self.pint if not (blanco or m.get("bus") == "grumman") else DET
                u = uvc("blanco") if blanco else (uvc("negro") if m.get("bus") == "grumman" else None)
                self.tubo([(b[0], s * (b[1] + 0.002), b[2]), (a[0], s * (a[1] + 0.002), a[2])], r, pintar, 4, uv=u or
                          self.uvp((b[0], 0, b[2])) + self.uvp((b[0], 0, b[2])))
                if ext and self.lod == 0 and not bus:
                    self.tubo([(b[0], s * (b[1] - 0.03), b[2] + 0.02), (a[0], s * (a[1] - 0.03), a[2] + 0.03)], 0.011,
                              material, 3, uv=uv)
        if self.lod == 0:
            b, a = div[-1]
            for y in (-0.45, 0.15):                                        # limpiaparabrisas
                self.tubo([(b[0] + 0.05, y * self.hw, b[2] + 0.05), (b[0] - 0.02 + (a[0] - b[0]) * 0.18, (y + 0.42) * self.hw,
                            b[2] + (a[2] - b[2]) * 0.18 + 0.03)], 0.009, DET, 3, uv=uvc("negro"))

    # ---------------- ruedas
    def ruedas(self):
        m = self.m
        r = m["r"]
        grande = bool(m.get("bus")) or self.n == "camion_reparto"
        an = 0.28 if grande else 0.21
        y0 = self.W / 2 - an / 2 - (0.05 if not m.get("aletas") else 0.02)
        for e in self.ejes:
            for s in (1, -1):
                desde = len(self.f)
                if self.lod == 2:
                    c = [(e + r * math.cos(a), s * (y0 + an / 2), r + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
                    self.det(c, "goma", (0, s, 0))
                    continue
                if self.lod == 1:
                    perfil = [(-an / 2, r * .6, "goma"), (-an / 2, r * .98, "goma"), (an / 2, r * .98, "goma"),
                              (an / 2, r * .62, "gris"), (an / 2 + .02, 0, None)]
                    seg = 10
                else:
                    hub = "gris" if grande else None
                    perfil = [(-an / 2, r * .55, "goma"), (-an / 2, r * .90, "goma"), (-an / 2 + .035, r, "goma"),
                              (an / 2 - .035, r, "goma"), (an / 2, r * .93, "goma"), (an / 2 + .006, r * .80, "goma"),
                              (an / 2 + .002, r * .71, "banda_blanca" if self.n in ("coche_caprice", "coche_ltd", "coche_familiar") else "goma"),
                              (an / 2 + .002, r * .64, "goma"), (an / 2 - .03, r * .60, hub or "cromo"),
                              (an / 2 + .012, r * .53, hub or "cromo"), (an / 2 + .018, r * .34, hub or "cromo"),
                              (an / 2 + .045, r * .22, hub or "cromo"), (an / 2 + .052, 0, None)]
                    seg = 28
                for (a, ra, c), (b, rb, _) in zip(perfil, perfil[1:]):
                    for k in range(seg):
                        t0, t1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
                        q = [(e + ra * math.cos(t0), s * (y0 + a), r + ra * math.sin(t0)),
                             (e + ra * math.cos(t1), s * (y0 + a), r + ra * math.sin(t1)),
                             (e + rb * math.cos(t1), s * (y0 + b), r + rb * math.sin(t1)),
                             (e + rb * math.cos(t0), s * (y0 + b), r + rb * math.sin(t0))]
                        if rb == 0:
                            q = q[:3]
                        tm = (t0 + t1) / 2
                        out = (math.cos(tm) * (b - a), s * (ra - rb), math.sin(tm) * (b - a))
                        if c == "cromo" and m["cromado"]:
                            self.cara(q, CROMO, [(0, 0)] * len(q), out)
                        else:
                            self.det(q, "gris" if c == "cromo" else c, out)
                if self.lod == 0:                                            # ranuras del tapacubos o ventanas de la llanta
                    k_n = 5 if grande else 10
                    for k in range(k_n):
                        t = 2 * math.pi * k / k_n
                        ra, rb, da = r * (.36 if grande else .37), r * (.50 if grande else .515), (.20 if grande else .085)
                        y = s * (y0 + an / 2 + 0.0195)
                        q = [(e + rr * math.cos(t + dd), y, r + rr * math.sin(t + dd)) for rr, dd in ((ra, -da), (rb, -da * .8), (rb, da * .8), (ra, da))]
                        self.det(q, "negro", (0, s, 0))
                for j in range(desde, len(self.f)):                          # todo lo de la rueda gira con ella: centro del buje
                    self.dat[j] = (e, r, 1.0, 0.0, 0.0, 0.0)
                if m.get("aletas"):                                          # aletas abombadas del escarabajo
                    self.aleta(e, s, y0, an)

    def aleta(self, e, s, y0, an):
        m = self.m
        r = m["r"]
        n = 9 if self.lod == 0 else 5
        sec = [(-0.13, 0.0), (-0.08, 0.075), (0.06, 0.085), (0.15, 0.04), (0.165, -0.03)]
        arcos = []
        for dy, dr in sec:
            arcos.append([(e - (r + 0.06 + dr) * math.cos(a) * 1.12, s * (y0 + dy), r + (r + 0.04 + dr) * math.sin(a))
                          for a in np.linspace(0.02, math.pi - 0.02, n)])
        for A, B in zip(arcos, arcos[1:]):
            for k in range(n - 1):
                q = [A[k], A[k + 1], B[k + 1], B[k]]
                c = np.mean(q, axis=0)
                self.pintada(q, (c[0] - e, s * 0.3, c[2] - r))

    # ---------------- frente, trasera y adornos
    def quad_x(self, x, y, z, w, h, celda, d):
        """Rectángulo en un plano x = cte mirando a d*x."""
        self.det([(x, y - d * w / 2, z - h / 2), (x, y + d * w / 2, z - h / 2), (x, y + d * w / 2, z + h / 2),
                  (x, y - d * w / 2, z + h / 2)], celda, (d, 0, 0))

    def quad_y(self, x, z, w, h, celda, s, fuera=0.012):
        """Rectángulo en el costado s, centrado en (x, z), pegado a la chapa: se trocea para seguir su curva."""
        nx = max(1, int(round(w / (0.22 if self.lod == 0 else 1.0))))
        nz = max(1, int(round(h / 0.055))) if self.lod == 0 else 1
        u0, v0, u1, v1 = uvc(celda)
        for i in range(nx):
            a, b = i / nx, (i + 1) / nx
            ua, ub = (u0 + (u1 - u0) * a, u0 + (u1 - u0) * b) if s < 0 else (u1 - (u1 - u0) * a, u1 - (u1 - u0) * b)
            pa, pb = x - w / 2 + w * a, x - w / 2 + w * b
            for j in range(nz):
                c, d = j / nz, (j + 1) / nz
                za, zc = z - h / 2 + h * c, z - h / 2 + h * d
                va, vc = v0 + (v1 - v0) * c, v0 + (v1 - v0) * d
                self.cara([(pa, s * (self.piel(pa, za) + fuera), za), (pb, s * (self.piel(pb, za) + fuera), za),
                           (pb, s * (self.piel(pb, zc) + fuera), zc), (pa, s * (self.piel(pa, zc) + fuera), zc)], DET,
                          [(ua, va), (ub, va), (ub, vc), (ua, vc)], (0, s, 0))

    def parachoques(self, d):
        m = self.m
        x = d * self.L / 2
        w = self.ancho(x * 0.99)
        z = 0.52 if not m.get("bus") else 0.55
        if self.n == "camion_reparto":
            z = 0.62
        if m.get("aletas"):
            z, w = 0.46, self.W / 2 * 0.86
        camino = [(x - d * 0.30, -w - 0.015, z), (x - d * 0.02, -w - 0.005, z), (x + d * 0.055, -w * 0.82, z),
                  (x + d * 0.085, 0, z), (x + d * 0.055, w * 0.82, z), (x - d * 0.02, w + 0.005, z), (x - d * 0.30, w + 0.015, z)]
        if self.lod:
            camino = [camino[i] for i in (1, 3, 5)]
        cro = m["cromado"]
        alto = 0.15 if not m.get("aletas") else 0.07
        self.barra(camino, 0.09 if cro else 0.12, alto, CROMO if cro else DET, uvc("negro"))
        if self.lod == 0 and cro and not m.get("aletas"):
            self.barra([(p[0] + d * 0.05, p[1] * 1.002, p[2]) for p in camino[1:-1]], 0.02, 0.045, DET, uvc("goma"))
            for y in (-w * 0.42, w * 0.42):
                self.cromo((x + d * 0.11, y, z + 0.02), (0.06, 0.07, 0.19))

    def frente(self):
        m, L = self.m, self.L
        x = L / 2 + 0.006
        w = self.ancho(L / 2)
        zt = self.zt(L / 2 - 0.02)
        zc = max(zt - 0.15, 0.62)
        f = m["faros"]
        if m.get("bus"):
            zc = 0.95
        if self.n == "camion_reparto":
            zc = 0.98
        if f == "aletas":
            for s in (1, -1):
                c = (self.ejes[0] + 0.53, s * (self.W / 2 - 0.20), 0.74)
                self.disco(c, 0.095, (1, 0, 0.15), DET, uvc("faro_red"), 14 if not self.lod else 8, aro=CROMO if not self.lod else None)
        else:
            xs = w - 0.20 if f.endswith("4") else w - 0.24
            for s in (1, -1):
                if f == "cuad4":
                    for k in (0, 1):
                        self.quad_x(x + .012, s * (xs - 0.17 * k + 0.04), zc, 0.155, 0.12, "faro_cuad", 1)
                elif f == "red4":
                    for k in (0, 1):
                        self.disco((x + .012, s * (xs - 0.19 * k), zc), 0.085, (1, 0, 0), DET, uvc("faro_red"), 12)
                else:
                    self.disco((x + .014, s * xs, zc), 0.098, (1, 0, 0), DET, uvc("faro_red"), 16 if not self.lod else 8,
                               aro=CROMO if (self.lod == 0 and m["cromado"]) else None)
                if self.lod == 0 and not m.get("bus"):
                    self.quad_x(x + .012, s * (w - 0.17), 0.52 + 0.0, 0.17, 0.065, "piloto_amb", 1) if False else \
                        self.quad_x(L / 2 + 0.135, s * (w - 0.36), 0.51, 0.16, 0.06, "piloto_amb", 1)
            if m.get("rejilla"):
                gw = 2 * (xs - (0.27 if f.endswith("4") else 0.14))
                self.quad_x(x + .010, 0, zc, gw, 0.19 if self.n != "camion_reparto" else 0.34, m["rejilla"], 1)
                if self.lod == 0 and m["cromado"]:
                    self.cromo((x + .006, 0, zc + 0.115), (0.02, gw + 0.5, 0.022))
                    self.cromo((x + .006, 0, zc - 0.115), (0.02, gw + 0.5, 0.022))
        if self.lod < 2:
            self.quad_x(L / 2 + 0.158 if not m.get("aletas") else L / 2 + 0.10, 0, 0.51 if not m.get("aletas") else 0.55,
                        0.305, 0.152, f"placa{m['placa']}", 1)

    def trasera(self):
        m, L = self.m, self.L
        x = -L / 2 - 0.008
        w = self.ancho(-L / 2)
        zt = self.zt(-L / 2 + 0.03)
        p = m["pilotos"]
        for s in (1, -1):
            if p == "anchos":
                self.quad_x(x, s * (w * 0.62), zt - 0.14, w * 0.62, 0.13, "piloto", -1)
            elif p == "bloques":
                self.quad_x(x, s * (w - 0.20), zt - 0.17, 0.27, 0.19, "piloto", -1)
            elif p == "altos":
                self.quad_x(x, s * (w - 0.10), zt - 0.22, 0.13, 0.36, "piloto", -1)
            elif self.n == "coche_escarabajo":
                self.disco((self.ejes[1] - 0.47, s * (self.W / 2 - 0.19), 0.66), 0.075, (-1, 0, 0.1), DET, uvc("piloto"), 10)
            else:
                self.quad_x(x, s * (w - 0.16), 0.90 if not m.get("bus") else 1.05, 0.14, 0.14, "piloto", -1)
        if self.lod < 2:
            self.quad_x(-L / 2 - (0.14 if m.get("aletas") else 0.012), 0, 0.68 if not m.get("aletas") else 0.62, 0.305,
                        0.152, f"placa{m['placa']}", -1)
        if m.get("lamas_atras") and self.lod == 0:
            self.det([(-L / 2 + 0.30, -0.3, self.zt(-L / 2 + 0.30) + 0.085), (-L / 2 + 0.30, 0.3, self.zt(-L / 2 + 0.30) + 0.085),
                      (-L / 2 + 0.50, 0.3, self.zt(-L / 2 + 0.50) + 0.092), (-L / 2 + 0.50, -0.3, self.zt(-L / 2 + 0.50) + 0.092)],
                     "lamas", (-0.3, 0, 1))

    def adornos(self):
        m, L = self.m, self.L
        if self.lod == 2:
            return
        R = m["r"] + 0.09
        b = self.ejes[1]
        d = self.ejes[0]
        bus = m.get("bus")
        for s in (1, -1):
            if m.get("aletas"):
                self.barra([(b + R + 0.05, s * (self.W / 2 - 0.06), 0.33), (d - R - 0.05, s * (self.W / 2 - 0.06), 0.33)],
                           0.20, 0.05, DET, uvc("goma"))
                self.tubo([(b + R, s * (self.W / 2 + 0.035), 0.36), (d - R, s * (self.W / 2 + 0.035), 0.36)], 0.012, CROMO, 3)
            if m["banda"] and not m.get("policia"):
                z = m["medio"] + 0.035
                for a, c in ((-L / 2 + 0.05, b - R), (b + R, d - R), (d + R, L / 2 - 0.05)):
                    pts = [(x, s * (self.piel(x, z) + 0.004), z) for x in np.linspace(a, c, 9 if self.lod == 0 else 2)]
                    self.tubo(pts, 0.016, CROMO if m["cromado"] else DET, 3, uv=uvc("negro"))
                self.tubo([(b + R, s * (self.hw * 0.99), m["sill"] + 0.03), (d - R, s * (self.hw * 0.99), m["sill"] + 0.03)],
                          0.018, CROMO, 3)
            if self.lod == 0 and not bus:
                xm = (m["inv"][-1][0] - 0.5) * L - 0.12
                zb = self.zt(xm)
                y = s * (self.ancho(xm) * 0.93 + 0.11)
                if self.n in ("camion_reparto", "furgon_econoline"):
                    self.tubo([(xm, s * self.ancho(xm), zb - 0.1), (xm + 0.06, y + s * .08, zb + 0.05)], 0.012, DET, 3, uv=uvc("negro"))
                    self.caja_det((xm + 0.06, y + s * .08, zb + 0.18), (0.09, 0.15, 0.30), "negro")
                elif not m.get("aletas") or s > 0:
                    self.cromo((xm, y - s * 0.05, zb + 0.02), (0.04, 0.10, 0.035))
                    self.cromo((xm, y - s * 0.015, zb + 0.075), (0.055, 0.125, 0.085))
                    self.quad_x(xm - 0.029, y - s * 0.015, zb + 0.075, 0.105, 0.065, "gris", -1)
                for x, z in m["manillas"]:
                    if self.n not in ("camion_reparto",):
                        self.cromo((x, s * (self.piel(x, z) + 0.008), z), (0.14, 0.025, 0.028))
        if self.lod == 0 and not bus and not m.get("aletas"):               # juntas del capó y del maletero
            def junta(a, b, ancho=0.007):
                a, b = np.array(a, float), np.array(b, float)
                d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
                n = np.cross(d, (0, 0, 1)) * ancho / 2
                self.det([a - n, b - n, b + n, a + n], "negro", (0, 0, 1))

            sup = lambda x, y: self.zt(x) + m["corona"] * (1 - (y / self.ancho(x)) ** 2) * 1.0 - 0.001
            tp, tm = m["inv"][-1][0] + 0.015, m["inv"][0][0] - 0.012
            for t0, t1 in ((tp, 0.985), (0.02, tm)):
                if t1 - t0 < 0.06:
                    continue
                xs = np.linspace((t0 - 0.5) * L, (t1 - 0.5) * L, 9)
                for s in (1, -1):
                    for xa, xb in zip(xs, xs[1:]):
                        ya, yb = s * self.ancho(xa) * 0.86, s * self.ancho(xb) * 0.86
                        junta((xa, ya, sup(xa, ya) + 0.0035), (xb, yb, sup(xb, yb) + 0.0035))
                x = xs[0] if t0 == tp else xs[-1]
                ys = np.linspace(-1, 1, 9) * self.ancho(x) * 0.86
                for ya, yb in zip(ys, ys[1:]):
                    junta((x, ya, sup(x, ya) + 0.0035), (x, yb, sup(x, yb) + 0.0035))
        if m["antena"] and self.lod == 0:
            x = self.ejes[0] + 0.25
            self.tubo([(x, self.hw * 0.8, self.zt(x) - 0.02), (x - 0.12, self.hw * 0.82, self.zt(x) + 0.75)], 0.004, CROMO, 3)
        if m.get("madera"):
            for s in (1, -1):
                for a, c in ((-L / 2 + 0.16, b - R), (b + R, d - R), (d + R, L / 2 - 0.22)):
                    z0, z1 = m["sill"] + 0.14, 0.86
                    self.quad_y((a + c) / 2, (z0 + z1) / 2, c - a, z1 - z0, "madera", s, 0.005)
                    if self.lod == 0:
                        for z in (z0, z1):
                            self.tubo([(x, s * (self.piel(x, z) + 0.006), z) for x in np.linspace(a, c, 7)], 0.013, DET, 3,
                                      uv=uvc("banda_blanca"))
            self.quad_x(-L / 2 - 0.012, 0, 0.82, self.hw * 1.25, 0.30, "madera", -1)
        if m.get("baca") and self.lod == 0:
            x0, x1 = -L / 2 + 0.3, -0.25
            for y in (-0.6, -0.2, 0.2, 0.6):
                self.tubo([(x0, y, m["zr"] + 0.05), (x1, y, m["zr"] + 0.05)], 0.015, CROMO, 4)
            for x in (x0, x1):
                self.tubo([(x, -0.66, m["zr"] + 0.06), (x, 0.66, m["zr"] + 0.06)], 0.02, CROMO, 4)
        if m.get("damero"):
            for s in (1, -1):
                for a, c in ((-L / 2 + 0.2, b - R), (b + R, d - R), (d + R, L / 2 - 0.25)):
                    u0, v0, u1, v1 = uvc("damero")
                    z0, z1 = 0.77, 0.87
                    n = max(1, round((c - a) / 0.4))
                    corte = 4 if self.lod == 0 else 2      # trozos cortos: la aleta se curva y una pieza larga se mete en la chapa
                    for i in range(n * corte):
                        xa, xc = a + (c - a) * i / (n * corte), a + (c - a) * (i + 1) / (n * corte)
                        ua, uc = u0 + (u1 - u0) * (i % corte) / corte, u0 + (u1 - u0) * (i % corte + 1) / corte
                        zm, vm = (z0 + z1) / 2, (v0 + v1) / 2
                        for za, zc, va, vc in ((z0, zm, v0, vm), (zm, z1, vm, v1)):
                            self.cara([(xa, s * (self.piel(xa, za) + .006), za), (xc, s * (self.piel(xc, za) + .006), za),
                                       (xc, s * (self.piel(xc, zc) + .006), zc), (xa, s * (self.piel(xa, zc) + .006), zc)], DET,
                                      [(ua, va), (uc, va), (uc, vc), (ua, vc)], (0, s, 0))
        if m.get("rotulo_taxi"):
            z = m["zr"] + 0.10
            self.caja_det((-0.1, 0, z), (0.20, 0.55, 0.16), "blanco")
            self.quad_x(0.003, 0, z, 0.50, 0.13, "taxi", 1)
            self.quad_x(-0.203, 0, z, 0.50, 0.13, "taxi", -1)
        if m.get("policia"):
            for s in (1, -1):
                self.quad_y(0.35, 0.74, 0.85, 0.20, "policia", s)
                self.quad_y(0.35, 0.56, 1.2, 0.09, "nyc", s)
                self.quad_y(-1.45, 0.76, 0.55, 0.14, "numero", s)
            z = m["zr"] + 0.07
            self.cromo((0.0, 0, z - 0.02), (0.22, 1.05, 0.05))
            for y, c in ((-0.38, "rojo"), (0.38, "rojo"), (0, "gris")):
                self.caja_det((0.0, y, z + 0.07), (0.20, 0.28, 0.13), c)
        if m.get("rotulo_reparto"):
            for s in (1, -1):
                self.quad_y(-1.1, 2.15, 3.4, 0.55, "reparto", s, 0.035)
        if bus:
            self.decoracion_bus()

    def decoracion_bus(self):
        m, L = self.m, self.L
        g = m["bus"] == "gmc"
        b, d = self.ejes[1], self.ejes[0]
        R = m["r"] + 0.09
        for s in (1, -1):
            self.quad_y(0, 1.29, L - 0.5, 0.16 if not g else 0.22, "azul_bus", s)
            for a, c in ((-L / 2 + 0.15, b - R), (b + R, d - R), (d + R, L / 2 - 0.3)):
                if g:
                    self.quad_y((a + c) / 2, 0.80, c - a, 0.62, "acanalado", s)
                else:
                    self.quad_y((a + c) / 2, 0.53, c - a, 0.34, "azul_bus", s)
            self.quad_y(d - 1.0 if not g else d - 1.2, 1.09, 0.75, 0.17, "numero", s, 0.02)
            if s < 0:                                                # puertas al lado de la acera (derecha)
                for x in (L / 2 - 1.05, -0.45):
                    for k in (-0.27, 0.27):
                        u = uvc("negro")
                        y = s * (self.ancho(x) + 0.02)
                        self.cara([(x + k - 0.25, y, 0.45), (x + k + 0.25, y, 0.45), (x + k + 0.25, y, 2.42),
                                   (x + k - 0.25, y, 2.42)], DET, [(u[0], u[1])] * 4, (0, s, 0))
                        self.cristal([(x + k - 0.19, y + s * .006, 1.05), (x + k + 0.19, y + s * .006, 1.05),
                                      (x + k + 0.19, y + s * .006, 2.32), (x + k - 0.19, y + s * .006, 2.32)], (0, s, 0))
            if self.lod == 0:
                self.tubo([(L / 2 - 0.15, s * self.ancho(L / 2 - .15), 2.2), (L / 2 + 0.12, s * (self.hw + 0.12), 2.1)], 0.018,
                          DET, 3, uv=uvc("negro"))
                self.caja_det((L / 2 + 0.12, s * (self.hw + 0.12), 1.9), (0.07, 0.16, 0.38), "negro")
        x = L / 2 + 0.012
        self.quad_x(x, 0, 1.28, self.ancho(L / 2) * 1.9, 0.14, "azul_bus", 1)
        if not g:
            self.quad_x(x + .002, 0, 0.83, 0.55, 0.22, "numero", 1)
        for i in range(5):
            self.caja_det((L / 2 - 0.55, -0.8 + i * 0.4, m["zr"] - 0.02), (0.09, 0.09, 0.07), "ambar")
        self.quad_x(-L / 2 - 0.012, 0, 0.95, self.hw * 1.3, 0.55, "lamas", -1)
        if self.lod == 0:
            self.caja_det((-L / 4, 0, m["zr"] + 0.05), (2.2, 1.3, 0.10), "blanco")

    def construir(self):
        self.caja_baja()
        self.pasos_de_rueda()
        self.habitaculo()
        self.ruedas()
        self.frente()
        self.trasera()
        if self.lod < 2:
            self.parachoques(1)
            self.parachoques(-1)
        self.adornos()
        return self


def main():
    solo = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    info = {}
    for nombre in (solo or MODELOS):
        info[nombre] = {"tris": []}
        for lod in (0, 1, 2):
            c = Coche(nombre, lod).construir()
            tris = exportar(c, nombre + (f"_lod{lod}" if lod else ""), AQUI)
            info[nombre]["tris"].append(tris)
        m = MODELOS[nombre]
        info[nombre].update(largo=m["L"] + 0.2, ancho=m["W"], alto=m["H"])
        print(nombre, info[nombre]["tris"], flush=True)
    if solo:
        return
    (AQUI / "piezas.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    mats = {
        "carroceria": {"tipo": "coche", "color": "tex/pintura.png", "normal": "tex/pintura_n.png", "rugosidad": 0.24, "metal": 0.0,
                       "tono": True, "mate": 1.2},
        "veh_cromo": {"tipo": "coche", "color": [0.62, 0.63, 0.64], "rugosidad": 0.17, "metal": 1.0, "mate": 1.6},
        "veh_detalle": {"tipo": "coche", "color": "tex/veh.png", "normal": "tex/veh_n.png", "rugosidad": "tex/veh_r.png", "metal": 0.0, "mate": 4.5},
        "veh_vidrio": {"tipo": "luna", "color": [0.018, 0.024, 0.028], "rugosidad": 0.6, "metal": 0.0},
    }
    for n, t in (("taxi", "tex/pintura_taxi.png"), ("policia", "tex/pintura_policia.png"), ("ups", "tex/pintura_ups.png"),
                 ("bus", "tex/pintura.png")):
        mats[f"veh_esmalte_{n}"] = {"tipo": "coche", "color": t, "normal": "tex/pintura_n.png", "rugosidad": 0.24,
                                    "metal": 0.0, "tono": False, "mate": 1.2}
    mats.pop("veh_esmalte_ups")
    (AQUI / "materiales.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")


main()
