"""Generador de la pieza Edificios (Blender 4.2).

    blender -b -P blender/edificios.py -- exportar           -> salida/edificios/*.glb, instancias.json, materiales.json
    blender -b -P blender/edificios.py -- render [vista ...] -> salida/edificios/_trabajo/r_<vista>.jpg
    (se pueden pedir las dos cosas a la vez: -- exportar render)

Antes: python blender/edificios_prep.py y python blender/edificios_tex.py
"""
import json
import math
import random
import sys
import time
import zlib
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

RAIZ = Path("D:/dev/verrazano-1980")
SAL = RAIZ / "salida/edificios"
sys.path.insert(0, str(RAIZ / "tools"))
sys.dont_write_bytecode = True
import suelo_altura as suelo  # noqa: E402

T0 = time.time()
datos = json.loads((RAIZ / "datos/edificios1980.json").read_text(encoding="utf-8"))
datos = datos if isinstance(datos, list) else datos["edificios"]
previo = json.loads((SAL / "_trabajo/previo.json").read_text())
TEJADO = previo["tejado"]
NOMBRES_SUELO = [str(n) for n in suelo._datos()["nombres"]]


def V(x, y, z=0.0):
    return np.array((x, y, z), float)


def alt(x, y):
    return float(suelo.altura(x, y))


def tipo_suelo(x, y):
    return NOMBRES_SUELO[int(suelo.tipo(x, y))]


def area2(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def dentro(p, q):
    x, y = q
    r = False
    j = len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]:
            r = not r
        j = i
    return r


# ====================================================================== malla
class Malla:
    def __init__(self):
        self.f = {}

    def cara(self, slot, pts, uvs, nrm=None):
        """Polígono; se invierte si su normal no mira hacia `nrm`."""
        if nrm is not None:
            a, b, c = pts[0], pts[1], pts[2]
            u, w = b - a, c - a
            if len(pts) > 3:
                u, w = c - a, pts[3] - b
            cr = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            if cr[0] * nrm[0] + cr[1] * nrm[1] + cr[2] * nrm[2] < 0:
                pts, uvs = pts[::-1], uvs[::-1]
        self.f.setdefault(slot, []).append((pts, uvs))

    def tris(self):
        return sum(len(p) - 2 for l in self.f.values() for p, _ in l)

    def suma(self, otra):
        for k, v in otra.f.items():
            self.f.setdefault(k, []).extend(v)


# ---------------- coordenadas de textura
def v_tira(k, n, f):
    return 1 - (k + 1) / n + (0.03125 + f * 0.9375) / n


def pz(x, y, w, h):
    return ((x + 1.5) / 2048, 1 - (y + h - 1.5) / 2048, (x + w - 1.5) / 2048, 1 - (y + 1.5) / 2048)


def rect_uv(r):
    u0, v0, u1, v1 = r
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


GUILLOTINA = [pz(i * 128, 0, 128, 256) for i in range(16)]
ALUMINIO = [pz(i * 256, 256, 256, 256) for i in range(8)]
PUERTA = [pz(i * 128, 512, 128, 256) for i in range(16)]
ESCAPARATE = [pz(i * 512, 768, 512, 256) for i in range(4)]
ROTULO = [pz((i % 4) * 512, 1024 + (i // 4) * 128, 512, 128) for i in range(12)]
LONA = [pz(i * 256, 1408, 256, 128) for i in range(8)]
PORTON = [pz(i * 256, 1536, 256, 256) for i in range(4)]
AIRE = pz(1024, 1536, 128, 128)
_L = ["blanco", "hierro", "madera", "piedra", "hormigon", "cobre", "teja", "verde", "plata", "cuba", "plomo", "marron"]
_H = [(1152 + 128 * i, 1536) for i in range(7)] + [(1024 + 128 * i, 1664) for i in range(1, 8)]
LISO = {n: pz(x + 8, y + 8, 112, 112) for n, (x, y) in zip(_L, _H)}
CANONERA, VIDRIERA, PORTAL, ARCO = (pz(i * 256, 1792, 256, 256) for i in range(4))


# ====================================================================== primitivas
class Muro:
    """Sistema local de una pared de A a B (contorno antihorario): u a lo largo, z arriba, d hacia fuera."""

    def __init__(self, m, a, b):
        self.m = m
        self.a = V(a[0], a[1])
        d = V(b[0], b[1]) - self.a
        self.L = float(np.hypot(d[0], d[1]))
        self.t = d / max(self.L, 1e-6)
        self.n = V(self.t[1], -self.t[0])

    def P(self, u, z, d=0.0):
        p = self.a + self.t * u + self.n * d
        p[2] = z
        return p

    def plano(self, slot, u0, u1, z0, z1, uv, d=0.0):
        self.m.cara(slot, [self.P(u0, z0, d), self.P(u1, z0, d), self.P(u1, z1, d), self.P(u0, z1, d)], rect_uv(uv), self.n)

    def pieza(self, u0, u1, z0, z1, uv, d=0.0):
        self.plano("piezas", u0, u1, z0, z1, uv, d)

    def pano(self, slot, k, u0, u1, z0, z1, d=0.0, zref=0.0, du=0.0):
        """Paño de textura en franjas (2 m por franja; ladrillo 8, exterior 16)."""
        if u1 - u0 < 0.02 or z1 - z0 < 0.02:
            return
        n = 8 if slot.startswith("ladrillo") else 16
        z = z0
        while z < z1 - 1e-4:
            base = zref + math.floor((z - zref) / 2 + 1e-4) * 2
            zs = min(z1, base + 2)
            if zs - z < 1e-3:
                zs = min(z1, base + 4)
                base += 2
            ua, ub = (u0 + du) / 16, (u1 + du) / 16
            va, vb = v_tira(k, n, (z - base) / 2), v_tira(k, n, (zs - base) / 2)
            self.m.cara(slot, [self.P(u0, z, d), self.P(u1, z, d), self.P(u1, zs, d), self.P(u0, zs, d)],
                        [(ua, va), (ub, va), (ub, vb), (ua, vb)], self.n)
            z = zs

    def pared(self, slot, k, z0, z1, huecos=(), zref=0.0, du=0.0, u0=0.0, u1=None):
        """Pared con huecos [(u0, u1, z0, z1)]: se trocea en tiras horizontales y en los tramos entre huecos."""
        u1 = self.L if u1 is None else u1
        cortes = sorted({z0, z1, *[h[i] for h in huecos for i in (2, 3) if z0 < h[i] < z1]})
        for za, zb in zip(cortes, cortes[1:]):
            x = u0
            for h in sorted(h for h in huecos if h[2] < zb - 1e-4 and h[3] > za + 1e-4):
                self.pano(slot, k, x, h[0], za, zb, 0, zref, du)
                x = max(x, h[1])
            self.pano(slot, k, x, u1, za, zb, 0, zref, du)
        self.suciedad(slot, k, z0, z1, huecos, zref, du, u0, u1)

    def suciedad(self, slot, k, z0, z1, huecos, zref, du, u0, u1):
        """Mugre bajo alféizares y cornisas, chorretones en las esquinas del alféizar y salpicado del zócalo."""
        def mancha(a, b, za, zb, clase, d=0.006):
            a, b = max(a, u0), min(b, u1)
            za = max(za, z0)
            if b - a < 0.03 or zb - za < 0.08 or any(h[0] < b - 0.01 and h[1] > a + 0.01 and h[2] < zb - 0.02 and h[3] > za + 0.02 for h in huecos):
                return
            self.pano(f"{slot}@{clase}|{za:.3f}|{zb:.3f}", k, a, b, za, zb, d, zref, du)
        for i, h in enumerate(huecos):
            if h[2] - z0 < 0.55 or h[3] > z1 + 0.01:
                continue
            zt = h[2] - 0.09
            mancha(h[0] - 0.08, h[1] + 0.08, zt - 0.34, zt, "s")
            largo = 0.55 + (int(abs(h[0] * 37 + h[2] * 11 + self.a[0] * 13)) % 9) * 0.11
            mancha(h[0] - 0.09, h[0] + 0.03, zt - 0.34 - largo, zt - 0.34, "c", 0.007)
            if i % 2:
                mancha(h[1] - 0.04, h[1] + 0.09, zt - 0.34 - largo * 0.6, zt - 0.34, "c", 0.007)
        if u1 - u0 > 1.0 and z1 - z0 > 2.5:
            mancha(u0, u1, z1 - 0.95, z1 - 0.38, "s", 0.005)
            zs = zref if z0 < zref < z0 + 2.5 else z0 + 0.4
            mancha(u0, u1, zs - 0.45, zs + 0.45, "b", 0.005)

    def caja(self, u0, u1, z0, z1, d0, d1, uv, caras="ftblr", slot="piezas"):
        P, q = self.P, rect_uv(uv)
        c = self.m.cara
        if "f" in caras:
            c(slot, [P(u0, z0, d1), P(u1, z0, d1), P(u1, z1, d1), P(u0, z1, d1)], q, self.n)
        if "k" in caras:
            c(slot, [P(u0, z0, d0), P(u1, z0, d0), P(u1, z1, d0), P(u0, z1, d0)], q, -self.n)
        if "t" in caras:
            c(slot, [P(u0, z1, d0), P(u1, z1, d0), P(u1, z1, d1), P(u0, z1, d1)], q, (0, 0, 1))
        if "b" in caras:
            c(slot, [P(u0, z0, d0), P(u1, z0, d0), P(u1, z0, d1), P(u0, z0, d1)], q, (0, 0, -1))
        if "l" in caras:
            c(slot, [P(u0, z0, d0), P(u0, z0, d1), P(u0, z1, d1), P(u0, z1, d0)], q, -self.t)
        if "r" in caras:
            c(slot, [P(u1, z0, d0), P(u1, z0, d1), P(u1, z1, d1), P(u1, z1, d0)], q, self.t)

    def hueco(self, u0, u1, z0, z1, uv, fondo=0.14, jamba="piedra", alfeizar=True, dintel=True, guillotina=True):
        """Ventana hundida: derrames, dos hojas a distinta profundidad, alféizar y dintel."""
        P, c, q = self.P, self.m.cara, rect_uv(LISO[jamba])
        c("piezas", [P(u0, z0, 0), P(u0, z0, -fondo), P(u0, z1, -fondo), P(u0, z1, 0)], q, self.t)
        c("piezas", [P(u1, z0, 0), P(u1, z0, -fondo), P(u1, z1, -fondo), P(u1, z1, 0)], q, -self.t)
        c("piezas", [P(u0, z1, 0), P(u1, z1, 0), P(u1, z1, -fondo), P(u0, z1, -fondo)], q, (0, 0, -1))
        c("piezas", [P(u0, z0, 0), P(u1, z0, 0), P(u1, z0, -fondo), P(u0, z0, -fondo)], q, (0, 0, 1))
        a, b, e, f = uv
        if int(abs(u0 * 7.3 + z0 * 3.1 + self.a[0] * 1.7 + self.a[1])) % 2:
            a, e = e, a
            uv = (a, b, e, f)
        if guillotina:
            zm, vm = (z0 + z1) / 2, (b + f) / 2
            self.pieza(u0, u1, z0, zm, (a, b, e, vm), -fondo + 0.035)
            self.pieza(u0, u1, zm, z1, (a, vm, e, f), -fondo)
        else:
            self.pieza(u0, u1, z0, z1, uv, -fondo)
        if alfeizar:
            self.caja(u0 - 0.08, u1 + 0.08, z0 - 0.09, z0, 0, 0.07, LISO["piedra"], "ftb")
        if dintel:
            self.pieza(u0 - 0.08, u1 + 0.08, z1, z1 + 0.17, LISO["piedra"], 0.012)

    def reja(self, u0, u1, za0, zb0, za1, zb1, d0, d1, franja):
        """Cuadrilátero recortado. franja: (v0, v1) del atlas de rejas; u repite cada 2 m."""
        v0, v1 = franja
        p = [self.P(u0, za0, d0), self.P(u1, zb0, d1), self.P(u1, zb1, d1), self.P(u0, za1, d0)]
        r = max(math.hypot(u1 - u0, d1 - d0) / 2, 0.05)
        self.m.cara("rejas", p, [(0, v0), (r, v0), (r, v1), (0, v1)])


BARANDA, VERJA = (0.75, 1.0), (0.5, 0.75)


def teselar(m, slot, anillos, z, uvf, nrm=(0, 0, 1)):
    pts = [Vector((float(p[0]), float(p[1]), 0)) for r in anillos for p in r]
    for tri in tessellate_polygon([[Vector((float(p[0]), float(p[1]), 0)) for p in r] for r in anillos]):
        q = [V(pts[i].x, pts[i].y, z) for i in tri]
        m.cara(slot, q, [uvf(p) for p in q], nrm)


def cubierta_plana(m, anillos, z, k):
    teselar(m, "exterior", anillos, z, lambda p: (p[0] / 16, v_tira(k, 16, (p[1] % 2) / 2 * 0.999)))


def cubierta(m, anillos, z, k):
    """Cubierta plana: se corta en tiras de 2 m en y para que la franja no se estire."""
    p = anillos[0]
    y0, y1 = p[:, 1].min(), p[:, 1].max()
    if len(anillos) > 1 or y1 - y0 < 2.2:
        teselar(m, "exterior", anillos, z, lambda q: (q[0] / 16, v_tira(k, 16, min(max((q[1] - y0) / max(y1 - y0, 2), 0), 1))))
        return
    y = y0
    while y < y1 - 0.01:
        ys = min(y + 2, y1)
        r = recorta(recorta(p, y, 1), ys, -1)
        if len(r) >= 3:
            teselar(m, "exterior", [r], z, lambda q, y=y: (q[0] / 16, v_tira(k, 16, min(max((q[1] - y) / 2, 0), 1))))
        y = ys


def recorta(p, y, s):
    out = []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        ia, ib = (a[1] - y) * s >= 0, (b[1] - y) * s >= 0
        if ia:
            out.append(a)
        if ia != ib:
            out.append(a + (b - a) * ((y - a[1]) / (b[1] - a[1])))
    return np.array(out)


def inset(p, d):
    n = len(p)
    out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        e1, e2 = b - a, c - b
        e1 = e1 / (np.linalg.norm(e1) + 1e-9)
        e2 = e2 / (np.linalg.norm(e2) + 1e-9)
        n1, n2 = np.array((-e1[1], e1[0])), np.array((-e2[1], e2[0]))
        k = 1 + float(n1 @ n2)
        v = (n1 + n2) / max(k, 0.35)
        out.append(b + v * d)
    return np.array(out)


def obb(p):
    mejor = None
    for i in range(len(p)):
        e = p[(i + 1) % len(p)] - p[i]
        le = np.linalg.norm(e)
        if le < 0.5:
            continue
        t = e / le
        s = np.array((-t[1], t[0]))
        a, b = p @ t, p @ s
        ar = (a.max() - a.min()) * (b.max() - b.min())
        if mejor is None or ar < mejor[0]:
            mejor = (ar, t, s, a.min(), a.max(), b.min(), b.max())
    ar, t, s, a0, a1, b0, b1 = mejor
    if (a1 - a0) < (b1 - b0):   # t = eje largo
        t, s, a0, a1, b0, b1 = s, -t, b0, b1, -a1, -a0
    return ar, t, s, a0, a1, b0, b1


def simplifica(p, tol):
    q = [v for v in p]
    while len(q) > 4:
        peor, ip = 1e9, -1
        for i in range(len(q)):
            a, b, c = q[i - 1], q[i], q[(i + 1) % len(q)]
            base = np.linalg.norm(c - a)
            h = abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / max(base, 1e-6)
            if h < peor:
                peor, ip = h, i
        if peor > tol:
            break
        q.pop(ip)
    return np.array(q)


def dos_aguas(m, p, ze, rise, k, muro, cadera=False, alero=0.32, tapa=True):
    """Tejado a dos o cuatro aguas sobre el rectángulo envolvente. muro = (slot, franja) para los hastiales."""
    _, t, s, a0, a1, b0, b1 = obb(p)
    bm = (b0 + b1) / 2
    medio = (b1 - b0) / 2

    def W(a, b, z):
        q = t * a + s * b
        return V(q[0], q[1], z)

    ret = min(medio, (a1 - a0) / 2 * 0.8) if cadera else 0.0
    zr = ze + rise
    caida = rise * alero / max(medio, 0.5)
    for lado, b in ((-1, b0), (1, b1)):
        e0, e1 = W(a0 - alero, b + lado * alero, ze - caida), W(a1 + alero, b + lado * alero, ze - caida)
        r0, r1 = W(a0 + ret - (0 if cadera else alero), bm, zr), W(a1 - ret + (0 if cadera else alero), bm, zr)
        largo = math.hypot(medio + alero, rise + caida)
        nf = max(1, int(math.ceil(largo / 2.0)))
        for i in range(nf):
            f0, f1 = i / nf, (i + 1) / nf
            q = [e0 + (r0 - e0) * f0, e1 + (r1 - e1) * f0, e1 + (r1 - e1) * f1, e0 + (r0 - e0) * f1]
            L = float(np.linalg.norm(e1 - e0)) / 16
            vv = v_tira(k, 16, min(1, largo / nf / 2))
            m.cara("exterior", q, [(0, v_tira(k, 16, 0)), (L, v_tira(k, 16, 0)), (L, vv), (0, vv)], (0, 0, 1))
            m.cara("piezas", [v - V(0, 0, 0.07) for v in q], rect_uv(LISO["blanco"]), (0, 0, -1))
        m.cara("piezas", [e0, e1, e1 - V(0, 0, 0.14), e0 - V(0, 0, 0.14)], rect_uv(LISO["blanco"]), (s[0] * lado, s[1] * lado, 0))
    for lado, a in ((-1, a0), (1, a1)):
        out = V(t[0] * lado, t[1] * lado, 0)
        if cadera:
            q = [W(a + lado * alero, b0 - alero, ze - caida), W(a + lado * alero, b1 + alero, ze - caida), W(a - lado * ret, bm, zr)]
            uv = [(0, v_tira(k, 16, 0)), ((b1 - b0) / 16, v_tira(k, 16, 0)), ((b1 - b0) / 32, v_tira(k, 16, 1))]
            m.cara("exterior", q, uv, out + V(0, 0, 0.3))
            m.cara("piezas", [v - V(0, 0, 0.07) for v in q], rect_uv(LISO["blanco"])[:3], (0, 0, -1))
        else:
            slot, kk = muro
            n = 8 if slot.startswith("ladrillo") else 16
            q = [W(a, b0, ze), W(a, b1, ze), W(a, bm, zr)]
            m.cara(slot, q, [(0, v_tira(kk, n, 0)), ((b1 - b0) / 16, v_tira(kk, n, 0)), ((b1 - b0) / 32, v_tira(kk, n, min(1, rise / 2)))], out)
    if tapa:
        q = [W(a0, b0, ze - 0.02), W(a1, b0, ze - 0.02), W(a1, b1, ze - 0.02), W(a0, b1, ze - 0.02)]
        m.cara("piezas", q, rect_uv(LISO["blanco"]), (0, 0, -1))


def faldones(m, p, ze, rise, k, d):
    """Tejado de faldones sobre un contorno cualquiera (barracones en U)."""
    a = abs(area2(p))
    while d > 0.6:
        q = inset(p, d)
        if 0.05 * a < area2(q) < a and all(dentro(p, v) for v in q):
            break
        d *= 0.7
    q = inset(p, d)
    o = inset(p, -0.3)
    for i in range(len(p)):
        j = (i + 1) % len(p)
        L = float(np.linalg.norm(o[j] - o[i])) / 16
        pts = [V(*o[i], ze - 0.12), V(*o[j], ze - 0.12), V(*q[j], ze + rise), V(*q[i], ze + rise)]
        m.cara("exterior", pts, [(0, v_tira(k, 16, 0)), (L, v_tira(k, 16, 0)), (L, v_tira(k, 16, 1)), (0, v_tira(k, 16, 1))], (0, 0, 1))
        m.cara("piezas", [V(*o[i], ze - 0.13), V(*o[j], ze - 0.13), V(*p[j], ze - 0.05), V(*p[i], ze - 0.05)], rect_uv(LISO["blanco"]), (0, 0, -1))
    cubierta(m, [q], ze + rise, k)


def cilindro(m, c, r, z0, z1, uv, lados=10, punta=0.0, uv2=None):
    q = rect_uv(uv)
    for i in range(lados):
        a, b = 2 * math.pi * i / lados, 2 * math.pi * (i + 1) / lados
        p0, p1 = c + r * np.array((math.cos(a), math.sin(a))), c + r * np.array((math.cos(b), math.sin(b)))
        nr = (math.cos((a + b) / 2), math.sin((a + b) / 2), 0)
        m.cara("piezas", [V(*p0, z0), V(*p1, z0), V(*p1, z1), V(*p0, z1)], q, nr)
        if punta:
            m.cara("piezas", [V(*p0, z1), V(*p1, z1), V(*c, z1 + punta)], rect_uv(uv2 or uv)[:3], (nr[0], nr[1], 0.6))


def bloque(m, c, ang, w, f, z0, z1, muro, techo=8):
    """Caja suelta orientada (casetón, chimenea, ático)."""
    t = np.array((math.cos(ang), math.sin(ang)))
    s = np.array((-t[1], t[0]))
    p = np.array([c - t * w / 2 - s * f / 2, c + t * w / 2 - s * f / 2, c + t * w / 2 + s * f / 2, c - t * w / 2 + s * f / 2])
    for i in range(4):
        mu = Muro(m, p[i], p[(i + 1) % 4])
        mu.pano(muro[0], muro[1], 0, mu.L, z0, z1, zref=z0)
    cubierta(m, [p], z1, techo)
    return p


def antena(m, c, z, rng):
    a = rng.uniform(0, math.pi)
    i = rng.randrange(4)
    h = rng.uniform(1.6, 2.6)
    for g in (a, a + math.pi / 2):
        d = np.array((math.cos(g), math.sin(g))) * 0.55
        m.cara("rejas", [V(*(c - d), z), V(*(c + d), z), V(*(c + d), z + h), V(*(c - d), z + h)],
               [(i / 4, 0), ((i + 1) / 4, 0), ((i + 1) / 4, 0.25), (i / 4, 0.25)])


def puntos_dentro(p, n, rng, margen=1.2):
    q = inset(p, margen)
    if area2(q) <= 1:
        return []
    out = []
    mn, mx = q.min(0), q.max(0)
    for _ in range(n * 12):
        c = np.array((rng.uniform(mn[0], mx[0]), rng.uniform(mn[1], mx[1])))
        if dentro(p, c) and dentro(q, c) and all(np.linalg.norm(c - o) > 2.0 for o in out):
            out.append(c)
            if len(out) >= n:
                break
    return out


# ====================================================================== contexto: vecinos y suelo
class Ed:
    def __init__(self, e):
        self.e = e
        self.id = e["id"]
        p = np.array(e["puntos"], float)
        if np.linalg.norm(p[0] - p[-1]) < 0.01:
            p = p[:-1]
        p = p[np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > 0.06]
        if area2(p) < 0:
            p = p[::-1]
        self.p = p
        self.huecos = []
        for h in e.get("huecos") or []:
            h = np.array(h, float)
            if np.linalg.norm(h[0] - h[-1]) < 0.01:
                h = h[:-1]
            self.huecos.append(h[::-1] if area2(h) > 0 else h)
        self.c = p.mean(0)
        self.area = abs(area2(p))
        # frentes: calle_frente indexa los lados del contorno original
        orig = np.array(e["puntos"], float)
        medios = [(orig[i] + orig[(i + 1) % len(orig)]) / 2 for i in e.get("calle_frente", []) if i < len(orig)]
        self.frente = set()
        for mm in medios:
            mejor = min(range(len(p)), key=lambda i: seg_dist(mm, p[i], p[(i + 1) % len(p)]))
            if seg_dist(mm, p[mejor], p[(mejor + 1) % len(p)]) < 0.3:
                self.frente.add(mejor)
        rod = []
        o = inset(p, -0.7)
        for i in range(len(p)):
            for f in (0.25, 0.75):
                q = o[i] + (o[(i + 1) % len(p)] - o[i]) * f
                if tipo_suelo(*q) != "edificio":
                    rod.append(alt(*q))
        rod = rod or [alt(*self.c)]
        self.zg = float(np.median(rod))
        self.zmin = min(rod + [alt(*v) for v in p]) - 0.35
        self.top = self.zg + float(e["alto"])


def seg_dist(q, a, b):
    d = b - a
    t = max(0, min(1, float((q - a) @ d) / max(float(d @ d), 1e-9)))
    return float(np.linalg.norm(a + d * t - q))


def _foto(puntos):
    """Puntos tomados del recorte de foto1996 (5 px por metro, esquina x=370, y=140)."""
    return [[370 + px / 5, 140 - py / 5] for px, py in puntos]


def _extra(ident, puntos, alto, plantas, seguro=True):
    return {"id": ident, "puntos": puntos, "huecos": [], "alto": alto, "plantas": plantas, "clase": "Y3", "anio": 1900, "seguro": seguro,
            "direccion": "WHITE AVENUE", "uso": "edificio militar", "calle_frente": []}


datos = [e for e in datos if e["id"] != "c993"] + [          # c993: el lomo de u_white_n, ya contado entero
    _extra("u_white_n", _foto([(610, 2), (797, 88), (768, 137), (662, 82), (596, 192), (668, 250), (633, 332), (466, 228), (478, 200), (600, 35)]), 11.0, 3),
    _extra("u_white_s", _foto([(400, 308), (583, 395), (553, 458), (443, 405), (388, 520), (455, 582), (420, 655), (250, 548), (264, 520), (385, 335)]), 11.0, 3),
    # construcción pequeña de la terraza del club en 1980 (solo se conoce el sitio: contorno supuesto)
    _extra("caseta_club", [[115.5, -286.5], [122.5, -286.5], [122.5, -281.5], [115.5, -281.5]], 3.4, 1, False)]
EDS = [Ed(e) for e in datos]
REJ = {}
for ed in EDS:
    mn, mx = ed.p.min(0), ed.p.max(0)
    for i in range(int(mn[0] // 20), int(mx[0] // 20) + 1):
        for j in range(int(mn[1] // 20), int(mx[1] // 20) + 1):
            REJ.setdefault((i, j), []).append(ed)


def vecino(q, yo):
    for o in REJ.get((int(q[0] // 20), int(q[1] // 20)), []):
        if o is not yo and dentro(o.p, q):
            return o
    return None


def medianera(ed, mu):
    """Altura hasta la que tapa el vecino ese lado (None si está libre)."""
    tapas = []
    for f in (0.2, 0.5, 0.8):
        q = mu.P(mu.L * f, 0, 0.45)[:2]
        v = vecino(q, ed)
        tapas.append(v.top if v else None)
    hay = [t for t in tapas if t is not None]
    return min(hay) if len(hay) >= 2 else None


# ====================================================================== clasificación
def clasifica(ed, rng):
    e = ed.e
    uso, cl, pl = e["uso"].lower(), e["clase"], int(e["plantas"])
    anio = int(e["anio"]) or 1930
    libre = sum(1 for i in range(len(ed.p)) if medianera(ed, Muro(None, ed.p[i], ed.p[(i + 1) % len(ed.p)])) is None) == len(ed.p)
    if cl.startswith("Y") or "militar" in uso or "barrac" in uso:
        if "hilera" in uso:
            t = "hilera_militar"
        elif "torre" in uso:
            t = "torre"
        else:
            t = "cuartel"
    elif cl.startswith("G") and pl <= 2 or "garaje" in uso:
        t = "garaje"
    elif pl >= 5:
        t = "torre" if anio >= 1948 else "bloque"
    elif pl == 4:
        t = "bloque"
    elif cl.startswith("W") or "colegio" in uso:
        t = "colegio"
    elif cl.startswith(("K", "S", "O")) or "tienda" in uso or "comercio" in uso or cl == "D7":
        t = "comercio"
    elif cl == "B2" or (cl in ("A1", "A2", "A9") and libre) or (cl in ("B3", "C0", "B9") and libre and rng.random() < 0.6):
        t = "madera"
    else:
        t = "casa"
    return t, anio, libre


# ====================================================================== un edificio
def portada(mu, u, zs, rng, ed, ancho=1.0, alto_p=2.25, puerta=None, marco="piedra"):
    """Puerta hundida con montante. Devuelve el hueco."""
    u0, u1 = u - ancho / 2, u + ancho / 2
    i = puerta if puerta is not None else rng.randrange(16)
    mu.hueco(u0, u1, zs, zs + alto_p, PUERTA[i], 0.22, marco, False, False, False)
    mu.caja(u0 - 0.16, u1 + 0.16, zs + alto_p, zs + alto_p + 0.22, 0, 0.12, LISO[marco], "ftblr")
    return (u0, u1, zs, zs + alto_p)


def escalera(mu, u, zs, ancho, rng, baranda=True):
    """Escalinata desde la puerta hasta el terreno. Devuelve el punto del pie."""
    pie = mu.P(u, 0, 1.6)
    zpie = alt(pie[0], pie[1])
    n = max(1, int(math.ceil((zs - zpie) / 0.19)))
    huella = 0.27
    largo = 0.7 + n * huella
    if tipo_suelo(*mu.P(u, 0, largo + 0.3)[:2]) == "calzada":
        huella = 0.19
        largo = 0.45 + n * huella
    zpie = alt(*mu.P(u, 0, largo)[:2])
    n = max(1, int(math.ceil((zs - zpie) / 0.2)))
    paso = max(0.0, (zs - zpie) / n)
    d = largo - n * huella
    u0, u1 = u - ancho / 2, u + ancho / 2
    mu.caja(u0, u1, zpie - 0.3, zs, 0, d, LISO["hormigon"], "ftlr")
    for i in range(1, n + 1):
        z = zs - paso * i
        mu.caja(u0, u1, zpie - 0.3, max(z, zpie + 0.02), d, d + huella, LISO["piedra" if i % 9 == 0 else "hormigon"], "ftlr")
        d += huella
    if baranda and zs - zpie > 0.45:
        d0 = d - n * huella
        for uu in (u0 + 0.04, u1 - 0.04):
            mu.reja(uu, uu, zs, zs, zs + 0.95, zs + 0.95, 0.05, d0, BARANDA)
            mu.reja(uu, uu, zs, zpie, zs + 0.95, zpie + 0.95, d0, d, BARANDA)
    return mu.P(u, zpie, d)


def camino(m, mu, desde):
    """Senda de hormigón desde el pie de la escalera hasta la acera: cada vértice apoyado en el terreno, con canto."""
    p = desde[:2].copy()
    n2 = mu.n[:2]
    if tipo_suelo(*p) in ("acera",):
        return True
    t2 = mu.t[:2] * 0.45
    uv = rect_uv(LISO["hormigon"])

    def pto(c, dz):
        return V(*c, alt(*c) + dz)
    for k in range(1, 61):
        q = desde[:2] + n2 * k * 0.25
        t = tipo_suelo(*q)
        if t in ("calzada", "edificio", "agua"):
            return False
        if abs(alt(*q) - alt(*p)) > 0.22:                    # un muro o un salto: la senda no vuela por encima
            return False
        dz = 0.035 if k % 5 else 0.03
        m.cara("piezas", [pto(p - t2, dz), pto(p + t2, dz), pto(q + t2, 0.035), pto(q - t2, 0.035)], uv, (0, 0, 1))
        for lado in (-1, 1):
            a_, b_ = p + t2 * lado, q + t2 * lado
            m.cara("piezas", [pto(a_, -0.08), pto(b_, -0.08), pto(b_, 0.035), pto(a_, dz)], uv, (mu.t[0] * lado, mu.t[1] * lado, 0))
        p = q
        if t == "acera":
            return True
    return False


def escalera_incendios(mu, uc, niveles, ancho=3.0):
    u0, u1 = uc - ancho / 2, uc + ancho / 2
    for k, z in enumerate(niveles):
        mu.caja(u0, u1, z - 0.07, z, 0, 0.95, LISO["hierro"], "ftblr")
        mu.reja(u0, u1, z, z, z + 1.0, z + 1.0, 0.95, 0.95, BARANDA)
        for uu in (u0, u1):
            mu.reja(uu, uu, z, z, z + 1.0, z + 1.0, 0.0, 0.95, BARANDA)
        if k + 1 < len(niveles):
            a, b = (u0 + 0.35, u1 - 0.55) if k % 2 == 0 else (u1 - 0.35, u0 + 0.55)
            z2 = niveles[k + 1]
            for d in (0.3, 0.8):
                mu.reja(a, b, z - 0.05, z2 - 0.05, z + 0.3, z2 + 0.3, d, d, (0.375, 0.5))
            mu.m.cara("piezas", [mu.P(a, z + 0.01, 0.3), mu.P(a, z + 0.01, 0.8), mu.P(b, z2, 0.8), mu.P(b, z2, 0.3)], rect_uv(LISO["hierro"]))


def aire(mu, u, z):
    mu.caja(u - 0.33, u + 0.33, z + 0.02, z + 0.42, -0.1, 0.32, LISO["plata"], "tblr")
    mu.pieza(u - 0.33, u + 0.33, z + 0.02, z + 0.42, AIRE, 0.32)


def toldo(mu, u0, u1, z, i, vuelo=0.75, caida=0.55):
    a, b, c, d = LONA[i]
    b2 = b + (d - b) * 0.2
    mu.m.cara("piezas", [mu.P(u0, z - caida, vuelo), mu.P(u1, z - caida, vuelo), mu.P(u1, z, 0.02), mu.P(u0, z, 0.02)],
              [(a, b2), (c, b2), (c, d), (a, d)], (0, 0, 1))
    mu.m.cara("piezas", [mu.P(u0, z - caida - 0.14, vuelo), mu.P(u1, z - caida - 0.14, vuelo), mu.P(u1, z - caida, vuelo), mu.P(u0, z - caida, vuelo)],
              [(a, b), (c, b), (c, b2), (a, b2)], mu.n)
    for uu, s in ((u0, -1), (u1, 1)):
        mu.m.cara("piezas", [mu.P(uu, z - caida, 0.02), mu.P(uu, z - caida, vuelo), mu.P(uu, z, 0.02)], [(a, b), (c, b), (a, d)], mu.t * s)


def mirador(mu, u, ancho, zb, zt, niveles, hw, slot, k, rng, vent, remate):
    """Mirador de tres caras."""
    f, sal = ancho * 0.22, 0.6
    pts = [(u - ancho / 2, 0.0), (u - ancho / 2 + f, sal), (u + ancho / 2 - f, sal), (u + ancho / 2, 0.0)]
    W = [mu.P(a, 0, d)[:2] for a, d in pts]
    for i in range(3):
        cara = Muro(mu.m, W[i], W[i + 1])
        ww = min(cara.L - 0.2, 1.1 if i == 1 else 0.55)
        hs = [(cara.L / 2 - ww / 2, cara.L / 2 + ww / 2, z + 0.85, z + 0.85 + hw) for z in niveles]
        cara.pared(slot, k, zb, zt, hs, zref=zb)
        for h in hs:
            cara.hueco(*h, GUILLOTINA[vent], 0.08, "blanco")
    ring = np.array([mu.P(a, 0, d)[:2] for a, d in [(u - ancho / 2 - 0.1, -0.02), (u - ancho / 2 + f - 0.05, sal + 0.12),
                                                     (u + ancho / 2 - f + 0.05, sal + 0.12), (u + ancho / 2 + 0.1, -0.02)]])
    for i in range(3):
        c = Muro(mu.m, ring[i], ring[i + 1])
        c.pieza(0, c.L, zt, zt + 0.3, LISO[remate])
    teselar(mu.m, "piezas", [ring], zt + 0.3, lambda p: rect_uv(LISO["plomo"])[0])


def zocalo(mu, zmin, zs):
    """Cimiento de bloque visto y tabla de remate bajo la madera."""
    mu.pano("exterior", 6, 0, mu.L, zmin, zs - 0.14, 0.035, zs)
    mu.caja(0, mu.L, zs - 0.14, zs - 0.03, 0, 0.06, LISO["blanco"], "ft")


def porche(mu, u0, u1, zs, rng, color, k_techo, puerta):
    """Porche con zócalo de celosía o fábrica, columnas con basa y capitel, barandilla y alero con canalón. puerta: centro de los peldaños."""
    fondo = 1.8
    if tipo_suelo(*mu.P((u0 + u1) / 2, 0, fondo + 0.3)[:2]) in ("calzada", "acera"):
        fondo = 1.0
    zg = min(alt(*mu.P(u0, 0, fondo)[:2]), alt(*mu.P(u1, 0, fondo)[:2]))
    azar = rng.random()
    r, blanco = random.Random(int(azar * 1e9)), color == "blanco"
    c = LISO[color]
    mu.caja(u0, u1, zs - 0.05, zs, 0, fondo, LISO["madera"], "ftblr")
    mu.caja(u0 + 0.03, u1 - 0.03, zs - 0.24, zs - 0.05, 0, fondo - 0.04, c, "flr")
    mu.caja(u0 + 0.07, u1 - 0.07, zg - 0.3, zs - 0.24, 0, fondo - 0.1, LISO["hierro" if azar < .3 else "hormigon"], "flr")
    zt = zs + 2.55
    n = max(2, int(round((u1 - u0) / 2.4)) + 1)
    pilar = not blanco or r.random() < 0.4                      # machones de ladrillo hasta la barandilla y columna corta encima
    us, d = [u0 + 0.2 + (u1 - u0 - 0.4) * k / (n - 1) for k in range(n)], fondo - 0.22
    for u in us:
        z = zs
        if pilar:
            alto = 0.95 if blanco or r.random() < 0.5 else 2.55
            esq = [np.array(mu.P(u + a, 0, d + b)[:2]) for a, b in ((-0.19, -0.19), (0.19, -0.19), (0.19, 0.19), (-0.19, 0.19))]
            centro = np.mean(esq, 0)
            for q in range(4):
                x, y = esq[q], esq[(q + 1) % 4]
                lado = Muro(mu.m, x, y)
                if np.dot(lado.n[:2], (x + y) / 2 - centro) < 0:
                    lado = Muro(mu.m, y, x)
                lado.pano("ladrillo", 0 if blanco else 1, 0, lado.L, zs, zs + alto - 0.07, zref=zs)
            mu.caja(u - 0.23, u + 0.23, zs + alto - 0.07, zs + alto, d - 0.23, d + 0.23, LISO["piedra"], "fkblrt")
            z = zs + alto
        if z < zt - 0.2:
            mu.caja(u - 0.14, u + 0.14, z, z + 0.09, d - 0.14, d + 0.14, c, "fklrt")
            eje = np.array(mu.P(u, 0, d)[:2])
            medio = z + (zt - z) * 0.35
            cilindro(mu.m, eje, 0.105, z + 0.09, medio, c, 12)
            cilindro(mu.m, eje, 0.094, medio, zt - 0.17, c, 12)
            cilindro(mu.m, eje, 0.118, zt - 0.17, zt - 0.10, c, 12)
        mu.caja(u - 0.15, u + 0.15, zt - 0.10, zt, d - 0.15, d + 0.15, c, "fklrb")
    # barandilla entre columnas, salvo donde llegan los peldaños
    hierro = r.random() < 0.45
    for a, b in zip(us, us[1:]):
        for x, y in ((a, min(b, puerta - 0.72)), (max(a, puerta + 0.72), b)) if a < puerta + 0.72 and b > puerta - 0.72 else ((a, b),):
            if y - x < 0.25:
                continue
            if hierro:
                mu.reja(x, y, zs + 0.02, zs + 0.02, zs + 0.88, zs + 0.88, d, d, BARANDA)
                continue
            mu.caja(x, y, zs + 0.80, zs + 0.87, d - 0.045, d + 0.045, c, "fkbt")
            mu.caja(x, y, zs + 0.10, zs + 0.15, d - 0.03, d + 0.03, c, "fkbt")
            k = max(2, int((y - x) / 0.15))
            for q in range(1, k):
                v = x + (y - x) * q / k
                mu.caja(v - 0.018, v + 0.018, zs + 0.15, zs + 0.80, d - 0.018, d + 0.018, c, "fklr")
            if min(abs(x - puerta), abs(y - puerta)) < 0.8:     # montante junto a los peldaños
                v = x if abs(x - puerta) < abs(y - puerta) else y
                mu.caja(v - 0.05, v + 0.05, zs, zs + 0.98, d - 0.05, d + 0.05, c, "fklrt")
    # arquitrabe, alero y canalón
    mu.caja(u0, u1, zt, zt + 0.20, fondo - 0.34, fondo - 0.10, c, "fkblr")
    mu.caja(u0 - 0.12, u1 + 0.12, zt + 0.20, zt + 0.27, 0, fondo + 0.14, c, "flrb")
    mu.caja(u0 - 0.2, u1 + 0.2, zt + 0.17, zt + 0.29, fondo + 0.14, fondo + 0.25, LISO["plata" if r.random() < 0.5 else color], "fkblr")
    q = [mu.P(u0 - 0.2, zt + 0.28, fondo + 0.22), mu.P(u1 + 0.2, zt + 0.28, fondo + 0.22), mu.P(u1 + 0.2, zt + 0.86, 0), mu.P(u0 - 0.2, zt + 0.86, 0)]
    L = (u1 - u0 + 0.4) / 16
    mu.m.cara("exterior", q, [(0, v_tira(k_techo, 16, 0)), (L, v_tira(k_techo, 16, 0)), (L, v_tira(k_techo, 16, 1)), (0, v_tira(k_techo, 16, 1))], (0, 0, 1))
    for u, s in ((u0 - 0.12, -1), (u1 + 0.12, 1)):              # los dos costados del tejadillo
        mu.m.cara("piezas", [mu.P(u, zt + 0.27, 0), mu.P(u, zt + 0.27, fondo + 0.14), mu.P(u, zt + 0.84, 0)], rect_uv(c)[:3], mu.t * s)
    return fondo


def construye(ed):
    """Devuelve (lod0, lod1, lod2, informe)."""
    rng = random.Random(zlib.crc32(ed.id.encode()))
    e = ed.e
    tipo, anio, libre = clasifica(ed, rng)
    tej = TEJADO.get(ed.id, "blanco" if ed.id.startswith("u_") else "gris")
    m = Malla()
    p = ed.p
    n = len(p)
    pl = max(1, int(e["plantas"]))
    top, zmin, zg = ed.top, ed.zmin, ed.zg

    # ---- material de muro
    if tipo == "madera":
        slot, k = "exterior", rng.choice([0, 0, 0, 1, 2, 2, 3, 4])
    elif tipo == "bloque":
        slot, k = "ladrillo", rng.choice([0, 1, 1, 3, 3, 4, 5, 2])
    elif tipo == "torre":
        slot, k = "ladrillo", 5 if "militar" in e["uso"] else rng.choice([0, 3, 4, 2])
    elif tipo in ("cuartel", "colegio"):
        slot, k = "ladrillo", 0 if tipo == "cuartel" else rng.choice([0, 3])
    elif tipo == "hilera_militar":
        slot, k = "ladrillo", 0
    elif tipo == "garaje":
        slot, k = rng.choice([("ladrillo", 0), ("ladrillo", 1), ("ladrillo", 3), ("exterior", 5), ("exterior", 5), ("ladrillo", 6)])
    else:
        # las casas de una misma hilera comparten a veces piedra caliza
        calle = e["direccion"].split(" ", 1)[-1]
        num = e["direccion"].split(" ", 1)[0]
        grupo = zlib.crc32(f"{calle}{num[:-1]}".encode()) % 11
        if grupo == 0 and anio < 1940:
            slot, k = "ladrillo", 7
        else:
            slot, k = rng.choice([("ladrillo", 0), ("ladrillo", 0), ("ladrillo", 1), ("ladrillo", 2), ("ladrillo", 3), ("ladrillo", 4),
                                  ("ladrillo", 5), ("ladrillo", 6), ("exterior", 5)])
    madera = tipo == "madera"
    # ---- tejado
    rect = ed.area / max(obb(p)[0], 1e-3)
    inclinado = (madera or tipo == "hilera_militar" or (tipo == "cuartel" and ed.area > 90 and tej in ("gris", "verde", "blanco"))
                 or (tipo in ("casa", "colegio") and tej in ("rojo", "verde") and pl <= 3 and (libre or tej == "rojo"))
                 or (tipo == "garaje" and tej in ("rojo", "verde")))
    k_tej = {"rojo": 12, "verde": 13, "negro": 11, "blanco": 15, "gris": 11}[tej]
    if madera and tej in ("gris", "negro") and rng.random() < 0.3:
        k_tej = 14
    k_plano = {"blanco": 9, "negro": 8, "gris": 10, "rojo": 10, "verde": 8}[tej]
    if "torre de viviendas" in e["uso"]:
        k_plano = 8
    rise = 0.0
    if inclinado:
        _, _, _, _, _, b0, b1 = obb(p)
        rise = min((b1 - b0) / 2 * 0.65, 2.4, float(e["alto"]) * 0.32)
    pret = 0.0 if inclinado else {"bloque": 0.9, "torre": 0.9, "comercio": 0.7, "garaje": 0.2}.get(tipo, 0.45)
    ze = top - rise                      # alero o coronación
    zc = ze - pret                       # techo útil (bajo el alero en los inclinados)

    frentes = sorted(ed.frente, key=lambda i: -np.linalg.norm(p[(i + 1) % n] - p[i]))
    principal = frentes[0] if frentes else None
    if principal is None and tipo not in ("garaje",):
        libres = [i for i in range(n) if medianera(ed, Muro(m, p[i], p[(i + 1) % n])) is None]
        if libres and ed.area > 45:
            principal = max(libres, key=lambda i: np.linalg.norm(p[(i + 1) % n] - p[i]))
    # ---- alturas
    zs = zg
    hs = 0.0
    if principal is not None:
        mu = Muro(m, p[principal], p[(principal + 1) % n])
        zpuerta = alt(*mu.P(mu.L / 2, 0, 1.2)[:2])
        if tipo in ("casa", "hilera_militar", "madera"):
            hs = {"casa": rng.choice([0.45, 0.9, 1.15, 1.3]), "madera": rng.choice([0.5, 0.75, 0.9]), "hilera_militar": 0.3}[tipo]
            if float(e["alto"]) - hs - pret - rise < pl * 2.45:
                hs = max(0.18, float(e["alto"]) - pret - rise - pl * 2.45)
        elif tipo in ("bloque", "colegio"):
            hs = 0.55
        elif tipo == "cuartel":
            hs = 0.5
        else:
            hs = 0.08
        zs = zpuerta + hs
    zs = min(zs, zc - 2.3)
    fh = (zc - zs) / pl
    if tipo == "comercio" and pl > 1:
        fh0 = min(3.6, max(3.1, (zc - zs) - (pl - 1) * 2.7))
        niveles = [zs] + [zs + fh0 + (zc - zs - fh0) / (pl - 1) * i for i in range(pl - 1)]
    else:
        niveles = [zs + fh * i for i in range(pl)]
    fh = (zc - zs - (niveles[1] - zs if len(niveles) > 1 else 0)) / max(1, pl - 1) if len(niveles) > 1 else zc - zs
    hw = max(0.7, min(1.6 if tipo in ("casa", "madera", "hilera_militar") else 1.75, fh - 1.15))
    vent = rng.choice([0, 1, 2, 3, 4, 5, 6, 8, 9, 11])
    jamba = "blanco" if madera or rng.random() < 0.55 else rng.choice(["piedra", "marron", "plata"])
    lona = rng.randrange(8)
    remate = rng.choice(["blanco", "cobre", "marron", "piedra", "verde", "hierro"])
    con_toldo = rng.random() < (0.3 if tipo in ("casa", "madera") else 0.0)
    puerta_ok = None

    anillos_muro = [p] + ed.huecos
    for ia, an in enumerate(anillos_muro):
        du = rng.uniform(0, 16)
        for i in range(len(an)):
            mu = Muro(m, an[i], an[(i + 1) % len(an)])
            if mu.L < 0.05:
                continue
            med = medianera(ed, mu) if ia == 0 else None
            if med is not None:
                if ze - med > 0.25:
                    mu.pared(slot if not madera else "exterior", k, max(zmin, med - 0.1), ze, zref=zs, du=du)
                continue
            es_frente = ia == 0 and (i in ed.frente or i == principal)
            huecos, pinta = [], []
            paso = {"bloque": 2.55, "torre": 3.0, "cuartel": 2.5, "colegio": 2.8, "hilera_militar": 2.4}.get(tipo, 1.85)
            nb = int((mu.L - 0.3) / paso + 0.35)
            if mu.L < 1.5:
                nb = 0
            elif nb < 1:
                nb = 1
            ancho_v = 0.0
            if nb:
                ancho_v = min(mu.L / nb - 0.5, {"bloque": 1.15, "torre": 1.7, "colegio": 1.8, "cuartel": 1.0}.get(tipo, 1.05))
            cen = [(j + 0.5) * mu.L / nb for j in range(nb)] if nb else []
            if tipo == "garaje":
                cen = []
                if (i == principal) or (principal is None and i == int(np.argmax(np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)))):
                    nportes = max(1, int(mu.L // 3.2))
                    col = rng.randrange(4)
                    for j in range(nportes):
                        u = (j + 0.5) * mu.L / nportes
                        w = min(2.6, mu.L / nportes - 0.35)
                        if w < 1.2:
                            continue
                        zf = alt(*mu.P(u, 0, 0.5)[:2]) + 0.02
                        h = (u - w / 2, u + w / 2, zf, min(zf + 2.25, ze - 0.2))
                        huecos.append(h)
                        mu.hueco(*h, PORTON[col], 0.09, "piedra", False, True, False)
                elif mu.L > 3 and rng.random() < 0.4:
                    h = (mu.L * 0.6, mu.L * 0.6 + 0.8, zg + 1.2, min(zg + 2.1, ze - 0.2))
                    if h[3] - h[2] > 0.4:
                        mu.pieza(*h, GUILLOTINA[vent], 0.015)
                mu.pared(slot, k, zmin, ze, huecos, zref=zs, du=du)
                if madera:
                    zocalo(mu, zmin, zs)
            elif es_frente:
                puerta_j = None
                if i == principal and tipo != "comercio" and nb:
                    puerta_j = (nb // 2) if tipo in ("bloque", "torre", "cuartel", "colegio") else (0 if rng.random() < 0.5 else nb - 1)
                mir_j = None
                if tipo == "casa" and nb >= 2 and mu.L > 4.3 and i == principal and rng.random() < 0.38:
                    mir_j = nb - 1 if puerta_j == 0 else 0
                niv_v = niveles
                if tipo == "comercio":
                    niv_v = niveles[1:]
                    zf = zs
                    nt = max(1, int(round(mu.L / 5.0)))
                    for j in range(nt):
                        a, b = j * mu.L / nt + 0.22, (j + 1) * mu.L / nt - 0.22
                        if b - a < 1.0:
                            continue
                        h = (a, b, zf + 0.02, min(zf + 2.65, zc - 0.3))
                        huecos.append(h)
                        mu.hueco(*h, ESCAPARATE[rng.randrange(4)], 0.25, "hierro", False, False, False)
                        zr = h[3] + 0.08
                        hr = min(0.62, top - zr - 0.05)
                        if hr > 0.25:
                            mu.caja(a - 0.05, b + 0.05, zr, zr + hr, 0, 0.14, LISO["hierro"], "tblr")
                            mu.pieza(a - 0.05, b + 0.05, zr, zr + hr, ROTULO[rng.randrange(12)], 0.14)
                        if rng.random() < 0.45:
                            toldo(mu, a, b, h[3] + 0.05, rng.randrange(8), 1.1, 0.6)
                for j, u in enumerate(cen):
                    if j == mir_j:
                        continue
                    for f, z in enumerate(niv_v):
                        if ancho_v < 0.45:
                            continue
                        base = z + min(0.85, (fh - hw) * 0.6)
                        if f == 0 and j == puerta_j and tipo != "comercio":
                            continue
                        h = (u - ancho_v / 2, u + ancho_v / 2, base, min(base + hw, zc - 0.12))
                        if h[3] - h[2] < 0.5:
                            continue
                        huecos.append(h)
                        pinta.append((h, f, j))
                if puerta_j is not None:
                    u = cen[puerta_j]
                    if tipo == "bloque":
                        a, b = u - 1.3, u + 1.3
                        huecos = [h for h in huecos if not (h[1] > a - 0.1 and h[0] < b + 0.1 and h[2] < zs + 3.0)]
                        pinta = [x for x in pinta if x[0] in huecos]
                        h = (a, b, zs, min(zs + 2.9, zc - 0.2))
                        huecos.append(h)
                        mu.hueco(*h, PORTAL, 0.3, "piedra", False, False, False)
                        mu.caja(a - 0.35, b + 0.35, h[3], h[3] + 0.35, 0, 0.22, LISO["piedra"], "ftblr")
                        pie = escalera(mu, u, zs, 2.4, rng, False)
                        if rng.random() < 0.6:          # toldo de entrada hasta la acera
                            largo = min(4.0, max(1.6, float(np.linalg.norm((pie - mu.P(u, pie[2], 0))[:2])) + 1.2))
                            zt = h[3] - 0.15
                            mu.caja(u - 1.1, u + 1.1, zt - 0.3, zt, 0, largo, LONA[lona], "ftlr")
                            for uu in (u - 1.05, u + 1.05):
                                mu.caja(uu - 0.03, uu + 0.03, alt(*mu.P(uu, 0, largo)[:2]), zt - 0.3, largo - 0.08, largo - 0.02, LISO["plata"], "fklr")
                    else:
                        h = portada(mu, u, zs, rng, ed, 1.0, min(2.25, fh - 0.3), rng.randrange(8) if tipo != "madera" else 8 + rng.randrange(8),
                                    "blanco" if madera else "piedra")
                        huecos.append(h)
                        porch = madera or (tipo == "casa" and rng.random() < 0.22 and mir_j is None and mu.L > 3.8)
                        if porch:
                            fd = porche(mu, 0.15, mu.L - 0.15, zs, rng, "blanco" if madera else "piedra", 11 if k_tej != 12 else 12, u)
                            # peldaños por delante del porche
                            zpie = alt(*mu.P(u, 0, fd + 0.8)[:2])
                            ne = max(1, int(math.ceil((zs - zpie) / 0.2)))
                            for s in range(1, ne + 1):
                                mu.caja(u - 0.7, u + 0.7, zpie - 0.3, max(zpie + 0.02, zs - s * (zs - zpie) / ne), fd + (s - 1) * 0.26, fd + s * 0.26,
                                        LISO["madera" if madera else "hormigon"], "ftlr")
                            pie = mu.P(u, zpie, fd + ne * 0.26)
                        else:
                            pie = escalera(mu, u, zs, 1.35, rng, tipo != "cuartel")
                            if tipo in ("casa", "madera"):
                                if rng.random() < 0.6:
                                    toldo(mu, u - 0.85, u + 0.85, h[3] + 0.5, lona, 0.9, 0.3)
                    puerta_ok = camino(m, mu, pie)
                    if hs >= 0.95 and tipo == "casa":      # ventanas del semisótano
                        for j, uu in enumerate(cen):
                            if j != puerta_j and ancho_v > 0.5:
                                h = (uu - ancho_v / 2, uu + ancho_v / 2, zs - 0.75, zs - 0.2)
                                huecos.append(h)
                                mu.hueco(*h, GUILLOTINA[vent], 0.1, "piedra", False, True, False)
                if tipo == "casa" and hs >= 0.9:
                    base_k = 7 if k != 7 and rng.random() < 0.5 else k
                    mu.pared("ladrillo" if slot == "ladrillo" else slot, base_k if slot == "ladrillo" else 6, zmin, zs - 0.1,
                             [h for h in huecos if h[2] < zs - 0.1], zref=zs, du=du)
                    mu.caja(0, mu.L, zs - 0.1, zs + 0.02, 0, 0.05, LISO["piedra"], "ft")
                    mu.pared(slot, k, zs + 0.02, ze, huecos, zref=zs, du=du)
                elif tipo == "bloque" and len(niveles) > 2:
                    mu.pared("ladrillo", 7, zmin, niveles[1], huecos, zref=zs, du=du)
                    mu.caja(0, mu.L, niveles[1], niveles[1] + 0.2, 0, 0.09, LISO["piedra"], "ftb")
                    mu.pared(slot, k, niveles[1] + 0.2, ze, huecos, zref=zs, du=du)
                else:
                    mu.pared(slot, k, zmin, ze, huecos, zref=zs, du=du)
                    if madera:
                        zocalo(mu, zmin, zs)
                for h, f, j in pinta:
                    if tipo == "torre":
                        mu.hueco(*h, ALUMINIO[vent % 8], 0.1, "plata", True, False, False)
                    elif tipo == "colegio":
                        mu.hueco(*h, ALUMINIO[(vent + j) % 8], 0.16, "piedra", True, True, False)
                    elif tipo == "bloque" and rect > 0 and (h[1] - h[0]) > 0.7:
                        mu.hueco(*h, GUILLOTINA[(vent + f * 3 + j) % 16 if rng.random() < .6 else vent], 0.13, jamba, True, True)
                    else:
                        mu.hueco(*h, GUILLOTINA[vent if rng.random() < .65 else rng.randrange(16)], 0.1 if madera else 0.14, jamba, True, not madera)
                        if con_toldo and f == 0:
                            toldo(mu, h[0] - 0.12, h[1] + 0.12, h[3] + 0.28, lona, 0.6, 0.5)
                    if rng.random() < (0.3 if tipo in ("bloque", "torre") else 0.14):
                        aire(mu, (h[0] + h[1]) / 2, h[2])
                if mir_j is not None:
                    w = min(2.4, mu.L / nb - 0.1)
                    u = min(max(cen[mir_j], w / 2 + 0.05), mu.L - w / 2 - 0.05)
                    zt = niveles[-1] + min(0.85, (fh - hw) * 0.6) + hw + 0.35
                    mirador(mu, u, w, zmin, min(zt, ze - 0.35), niveles, hw, slot, k, rng, vent, remate)
                # remates
                if tipo == "casa" and not inclinado:
                    if rng.random() < 0.35:     # falso alero de teja
                        kt = rng.choice([12, 12, 13, 14])
                        q = [mu.P(0, ze - 0.55, 0.45), mu.P(mu.L, ze - 0.55, 0.45), mu.P(mu.L, ze + 0.12, 0), mu.P(0, ze + 0.12, 0)]
                        L = mu.L / 16
                        m.cara("exterior", q, [(0, v_tira(kt, 16, 0)), (L, v_tira(kt, 16, 0)), (L, v_tira(kt, 16, 0.45)), (0, v_tira(kt, 16, 0.45))], (0, 0, 1))
                        m.cara("piezas", [mu.P(0, ze - 0.55, 0.45), mu.P(mu.L, ze - 0.55, 0.45), mu.P(mu.L, ze - 0.55, 0), mu.P(0, ze - 0.55, 0)],
                               rect_uv(LISO["marron"]), (0, 0, -1))
                        for uu, s in ((0, -1), (mu.L, 1)):
                            m.cara("piezas", [mu.P(uu, ze - 0.55, 0), mu.P(uu, ze - 0.55, 0.45), mu.P(uu, ze + 0.12, 0)],
                                   rect_uv(LISO["blanco"])[:3], mu.t * s)
                    else:
                        mu.caja(0, mu.L, ze - 0.38, ze - 0.02, 0, 0.2, LISO[remate], "ftblr")
                        mu.caja(0, mu.L, ze - 0.52, ze - 0.38, 0, 0.07, LISO[remate], "fb")
                elif tipo in ("bloque", "comercio", "colegio") and not inclinado:
                    r = remate if tipo == "comercio" else rng.choice(["piedra", "cobre", "piedra", "marron"])
                    mu.caja(0, mu.L, ze - pret - 0.15, ze - pret + 0.25, 0, 0.38, LISO[r], "ftblr")
                    for j in range(int(mu.L / 0.8)):
                        u = 0.4 + j * 0.8
                        mu.caja(u - 0.09, u + 0.09, ze - pret - 0.42, ze - pret - 0.15, 0, 0.22, LISO[r], "fblr")
                # escaleras de incendios
                if tipo in ("bloque", "comercio") and pl >= 3 and anio < 1942 and mu.L > 5 and cen:
                    zsil = [z + min(0.85, (fh - hw) * 0.6) - 0.12 for z in niveles[1:]]
                    for u in ([cen[len(cen) // 4], cen[(3 * len(cen)) // 4]] if mu.L > 17 else [cen[min(len(cen) - 1, len(cen) // 3)]]):
                        a = min(max(u, 1.6), mu.L - 1.6)
                        escalera_incendios(mu, a, zsil, min(3.0, mu.L - 0.4))
                if tipo in ("casa", "madera") and i == principal:    # bajante
                    mu.caja(mu.L - 0.14, mu.L - 0.05, zg - 0.1, ze - 0.4, 0, 0.09, LISO["plata"], "flr")
                # verja del jardincillo
                if tipo in ("casa", "madera") and i == principal:
                    for dv in (4.0, 3.0, 2.2):
                        if all(tipo_suelo(*mu.P(u, 0, dv)[:2]) not in ("acera", "calzada", "edificio") for u in (0.3, mu.L - 0.3)):
                            break
                    else:
                        dv = 0
                    if dv:
                        uc = cen[0] if cen else mu.L / 2
                        for a, b in ((0.0, mu.L),):
                            za, zb = alt(*mu.P(a, 0, dv)[:2]), alt(*mu.P(b, 0, dv)[:2])
                            corte = 0.85
                            pu = cen[0 if rng.random() < .5 else -1] if cen else uc
                            for x0, x1 in ((a, pu - corte), (pu + corte, b)):
                                if x1 - x0 > 0.3:
                                    z0_, z1_ = alt(*mu.P(x0, 0, dv)[:2]), alt(*mu.P(x1, 0, dv)[:2])
                                    mu.reja(x0, x1, z0_, z1_, z0_ + 0.95, z1_ + 0.95, dv, dv, VERJA)
            else:
                # laterales y traseras: ventanas pegadas al muro
                if nb and tipo != "garaje" and ancho_v > 0.45:
                    cada = 1 if tipo in ("bloque", "torre", "cuartel", "hilera_militar", "colegio") or ia else 1
                    for j, u in enumerate(cen[::cada]):
                        if madera is False and tipo == "casa" and rng.random() < 0.18:
                            continue
                        for z in niveles:
                            a = z + min(0.9, (fh - hw) * 0.6)
                            w = min(ancho_v, 0.95)
                            h1 = min(a + hw * 0.92, zc - 0.1)
                            if h1 - a < 0.5 or vecino(mu.P(u, 0, 0.3)[:2], ed):
                                continue
                            if a < alt(*mu.P(u, 0, 0.5)[:2]) + 0.2:
                                continue
                            mu.pieza(u - w / 2, u + w / 2, a, h1, GUILLOTINA[(vent + j) % 16] if tipo != "torre" else ALUMINIO[vent % 8], 0.015)
                            mu.pieza(u - w / 2 - 0.05, u + w / 2 + 0.05, a - 0.08, a, LISO["piedra"], 0.02)
                mu.pared(slot, k, zmin, ze, zref=zs, du=du)
                if madera:
                    zocalo(mu, zmin, zs)
            if not inclinado and pret > 0:
                pass

    # ---- cubierta
    if inclinado:
        if rect > 0.93 and not ed.huecos:
            dos_aguas(m, p, ze, rise, k_tej, (slot, k), cadera=(tipo in ("colegio", "cuartel") or rng.random() < 0.3))
        else:
            faldones(m, p, ze, rise, k_tej, 3.2)
        _, t, s, a0, a1, b0, b1 = obb(p)
        for _ in range(1 if ed.area < 200 else 4):
            a = rng.uniform(a0 + 1, a1 - 1) if a1 - a0 > 2.4 else (a0 + a1) / 2
            c = t * a + s * ((b0 + b1) / 2 + rng.uniform(-0.4, 0.4))
            if dentro(p, c):
                bloque(m, c, math.atan2(t[1], t[0]), 0.55, 0.55, ze, top + 0.5, ("ladrillo", 0), 8)
                if rng.random() < 0.6:
                    antena(m, c, top + 0.5, rng)
    else:
        cubierta(m, [p] + ed.huecos, zc, k_plano)
        if pret > 0:
            for an in [p] + ed.huecos:
                q = inset(an, 0.24)
                for i in range(len(an)):
                    j = (i + 1) % len(an)
                    if np.linalg.norm(an[j] - an[i]) < 0.1:
                        continue
                    med = medianera(ed, Muro(m, an[i], an[j]))
                    zt = top + 0.04
                    m.cara("ladrillo" if slot == "ladrillo" else "exterior", [V(*q[i], zc), V(*q[j], zc), V(*q[j], zt), V(*q[i], zt)],
                           [(0, v_tira(k, 8 if slot == "ladrillo" else 16, 0)), (np.linalg.norm(q[j] - q[i]) / 16, v_tira(k, 8 if slot == "ladrillo" else 16, 0)),
                            (np.linalg.norm(q[j] - q[i]) / 16, v_tira(k, 8 if slot == "ladrillo" else 16, pret / 2)),
                            (0, v_tira(k, 8 if slot == "ladrillo" else 16, pret / 2))], (-(q[j] - q[i])[1], (q[j] - q[i])[0], 0))
                    m.cara("piezas", [V(*an[i], zt), V(*an[j], zt), V(*q[j], zt), V(*q[i], zt)], rect_uv(LISO["hormigon" if med else "piedra"]), (0, 0, 1))
                    if med is not None and ze - med <= 0.25:
                        pass
                    elif med is not None:
                        pass
        ang = math.atan2(*obb(p)[1][::-1])
        if tipo in ("bloque", "torre", "colegio"):
            pts = puntos_dentro(p, 3 + int(ed.area // 350), rng, 2.0)
            for i, c in enumerate(pts):
                if i == 0:
                    bloque(m, c, ang, 3.2, 3.0, zc, zc + 2.7, (slot, k), 8)
                elif i == 1 and tipo == "bloque" and ed.area > 300:      # depósito de agua
                    for dx in (-1.2, 1.2):
                        for eje in (0, 1):
                            d = np.array((math.cos(ang + eje * math.pi / 2), math.sin(ang + eje * math.pi / 2)))
                            o = np.array((-d[1], d[0])) * dx
                            a, b = c + o - d * 1.2, c + o + d * 1.2
                            m.cara("rejas", [V(*a, zc), V(*b, zc), V(*b, zc + 2.6), V(*a, zc + 2.6)], [(0.5, 0.25), (1, 0.25), (1, 0.5), (0.5, 0.5)])
                    cilindro(m, c, 1.7, zc + 2.6, zc + 5.6, LISO["cuba"], 10, 1.1, LISO["plomo"])
                elif i % 2:
                    bloque(m, c, ang, 1.4, 0.7, zc, zc + 1.3, ("ladrillo", 1), 8)
                else:
                    antena(m, c, zc, rng)
        elif tipo != "garaje":
            pts = puntos_dentro(p, 2 + rng.randrange(3) + int(ed.area // 150), rng, 0.9)
            for i, c in enumerate(pts):
                r = i % 5
                if r == 0 and ed.area > 60:     # casetón de la escalera
                    bloque(m, c, ang, 1.5, 2.2, zc, zc + 2.0, (slot, k), 8)
                elif r == 1:
                    bloque(m, c, ang, 0.5, 0.9, zc, zc + 1.1, ("ladrillo", rng.choice([0, 1, 2])), 8)
                elif r == 2:                    # claraboya
                    q = bloque(m, c, ang, 1.1, 1.3, zc, zc + 0.3, ("exterior", 9), 9)
                    m.cara("piezas", [V(*q[0], zc + 0.32), V(*q[1], zc + 0.32), V(*q[2], zc + 0.7), V(*q[3], zc + 0.7)],
                           rect_uv(GUILLOTINA[0]), (0, 0, 1))
                elif r == 3:
                    antena(m, c, zc, rng)
                else:
                    cilindro(m, c, 0.18, zc, zc + 0.8, LISO["plata"], 6, 0.2)

    # ---------------- lod1 y lod2
    base_lejos = {"ladrillo": k, "exterior": 8 + min(k, 4)}[slot]
    l1, l2 = Malla(), Malla()
    ps = simplifica(p, 0.8)
    obb_ok = rect > 0.72
    for i in range(len(ps)):
        mu = Muro(l1, ps[i], ps[(i + 1) % len(ps)])
        med = medianera(ed, mu)
        if med is not None and ze - med < 0.25:
            continue
        z0 = zmin if med is None else med - 0.1
        cortes = [z0] + [z for z in niveles[1:] if z > z0 + 0.5] + [ze]
        for j, (a, b) in enumerate(zip(cortes, cortes[1:])):
            kk = base_lejos
            if med is not None:
                mu.pano(slot, k, 0, mu.L, a, b, zref=a) if b - a <= 2 else mu.plano(slot, 0, mu.L, a, b, (0, v_tira(k, 8 if slot == "ladrillo" else 16, 0), mu.L / 16, v_tira(k, 8 if slot == "ladrillo" else 16, 1)))
                continue
            if tipo == "comercio" and j == 0 and i in ed.frente:
                kk = 13
            if tipo == "garaje":
                kk = 15 if slot == "ladrillo" else base_lejos
            mu.plano("lejos", 0, mu.L, a, b, (0, v_tira(kk, 16, 0), max(1, round(mu.L / 2)) / 8, v_tira(kk, 16, 1)))
    ns = 8 if slot == "ladrillo" else 16
    if inclinado and obb_ok:
        dos_aguas(l1, p, ze, rise, k_tej, (slot, k), tapa=False, alero=0.2)
    elif inclinado:
        faldones(l1, ps, ze, rise, k_tej, 3.0)
    else:
        teselar(l1, "exterior", [ps], top, lambda q: (q[0] / 16, v_tira(k_plano, 16, (q[1] % 16) / 16)))
    if obb_ok:
        _, t, s, a0, a1, b0, b1 = obb(p)
        # rectángulo de igual área
        f = math.sqrt(ed.area / max((a1 - a0) * (b1 - b0), 1e-3))
        am, bm, wa, wb = (a0 + a1) / 2, (b0 + b1) / 2, (a1 - a0) / 2 * f, (b1 - b0) / 2 * f
        r = np.array([t * (am - wa) + s * (bm - wb), t * (am + wa) + s * (bm - wb), t * (am + wa) + s * (bm + wb), t * (am - wa) + s * (bm + wb)])
        if area2(r) < 0:
            r = r[::-1]
    else:
        r = simplifica(p, 3.0)
    for i in range(len(r)):
        mu = Muro(l2, r[i], r[(i + 1) % len(r)])
        mu.plano(slot, 0, mu.L, zmin, ze, (0, v_tira(k, ns, 0), mu.L / 16, v_tira(k, ns, 1)))
    if inclinado and obb_ok:
        dos_aguas(l2, r, ze, rise, k_tej, (slot, k), tapa=False, alero=0.0)
    else:
        teselar(l2, "exterior", [r], top, lambda q: (q[0] / 16, v_tira(k_tej if inclinado else k_plano, 16, (q[1] % 16) / 16)))
    return m, l1, l2, {"tipo": tipo, "puerta": puerta_ok}


# ====================================================================== edificios singulares
def nave(m, p, z0, h, rise, muro, k_tej, ventana, paso=3.6, hv=3.4, puerta_en=None, lod=0):
    """Iglesia o pabellón: muros con ventanales de arco y tejado a dos aguas."""
    ze = z0 + h
    for i in range(len(p)):
        mu = Muro(m, p[i], p[(i + 1) % len(p)])
        nb = int(mu.L // paso)
        hs = []
        if lod == 0:
            for j in range(nb):
                u = (j + 0.5) * mu.L / nb
                if vecino(mu.P(u, 0, 0.4)[:2], None):
                    continue
                a = (u - 0.75, u + 0.75, z0 + 1.6, min(z0 + 1.6 + hv, ze - 0.5))
                hs.append(a)
                mu.hueco(*a, ventana, 0.25, "piedra", True, True, False)
        mu.pared(muro[0], muro[1], z0 - 1.0, ze, hs, zref=z0)
        if lod == 0:
            for j in range(nb + 1):            # contrafuertes
                u = min(max(j * mu.L / max(nb, 1), 0.3), mu.L - 0.3)
                if not vecino(mu.P(u, 0, 0.6)[:2], None) and mu.L > 7:
                    mu.caja(u - 0.25, u + 0.25, z0 - 1, ze - 1.4, 0, 0.45, LISO["piedra"], "ftlr")
    dos_aguas(m, p, ze, rise, k_tej, muro, alero=0.25, tapa=lod == 0)
    return ze


def torre_cuadrada(m, c, ang, lado, z0, h, muro, k_tej, aguja, lod=0):
    t = np.array((math.cos(ang), math.sin(ang)))
    s = np.array((-t[1], t[0]))
    p = np.array([c + (-t - s) * lado / 2, c + (t - s) * lado / 2, c + (t + s) * lado / 2, c + (-t + s) * lado / 2])
    zt = z0 + h
    for i in range(4):
        mu = Muro(m, p[i], p[(i + 1) % 4])
        hs = []
        if lod == 0:
            for za, zb, w in ((z0 + 7, z0 + 10, 0.9), (zt - 5.0, zt - 1.2, 2.2)):
                a = (mu.L / 2 - w / 2, mu.L / 2 + w / 2, za, zb)
                hs.append(a)
                mu.hueco(*a, ARCO, 0.4, "piedra", True, True, False)
            mu.caja(0, mu.L, zt - 6, zt - 5.6, 0, 0.2, LISO["piedra"], "ftb")
            mu.caja(-0.2, mu.L + 0.2, zt - 0.4, zt, 0, 0.3, LISO["piedra"], "ftblr")
        mu.pared(muro[0], muro[1], z0 - 1, zt, hs, zref=z0)
    ap = V(*c, zt + aguja)
    for i in range(4):
        a, b = V(*p[i], zt), V(*p[(i + 1) % 4], zt)
        nr = (a + b) / 2 - V(*c, zt) + V(0, 0, 1)
        m.cara("exterior", [a, b, ap], [(0, v_tira(k_tej, 16, 0)), (lado / 16, v_tira(k_tej, 16, 0)), (lado / 32, v_tira(k_tej, 16, 1))], nr)
    if lod == 0:
        cruz(m, c, ang, zt + aguja)


def cruz(m, c, ang, z):
    bloque_liso(m, c, ang, 0.14, 0.14, z - 0.1, z + 1.4, "plomo")
    bloque_liso(m, c, ang, 0.8, 0.12, z + 0.85, z + 1.0, "plomo")


def bloque_liso(m, c, ang, w, f, z0, z1, color):
    t = np.array((math.cos(ang), math.sin(ang)))
    s = np.array((-t[1], t[0]))
    p = np.array([c - t * w / 2 - s * f / 2, c + t * w / 2 - s * f / 2, c + t * w / 2 + s * f / 2, c - t * w / 2 + s * f / 2])
    for i in range(4):
        mu = Muro(m, p[i], p[(i + 1) % 4])
        mu.pieza(0, mu.L, z0, z1, LISO[color])
    m.cara("piezas", [V(*v, z1) for v in p], rect_uv(LISO[color]), (0, 0, 1))


POR_ID = {e.id: e for e in EDS}


def san_patricio():
    out = []
    for lod in range(3):
        m = Malla()
        ed = POR_ID["c2019"]
        _, t, s, a0, a1, b0, b1 = obb(ed.p)
        r = np.array([t * a0 + s * (b0 + 2.0), t * a1 + s * (b0 + 2.0), t * a1 + s * (b1 - 2.0), t * a0 + s * (b1 - 2.0)])
        if area2(r) < 0:
            r = r[::-1]
        nave(m, r, ed.zg, 11.5, 6.5, ("ladrillo", 3), 13, VIDRIERA, 4.6, 6.0, lod=min(lod, 1))
        torre_cuadrada(m, np.array((238.8, 506.0)), math.atan2(t[1], t[0]), 6.4, ed.zg, 25.0, ("ladrillo", 3), 13, 5.0, lod=min(lod, 1))
        if lod == 0:
            # portada del hastial hacia la 4.ª Avenida
            i = min((1, 3), key=lambda i: float((r[i] + r[(i + 1) % 4]) @ np.array((1.0, -0.2))))
            mu = Muro(m, r[i], r[(i + 1) % 4])
            mu.pieza(mu.L / 2 - 1.8, mu.L / 2 + 1.8, ed.zg, ed.zg + 4.2, ARCO, 0.06)
            mu.pieza(mu.L / 2 - 2.0, mu.L / 2 + 2.0, ed.zg + 6.0, ed.zg + 10.0, VIDRIERA, 0.06)
        out.append(m)
    return out


def san_juan():
    out = []
    for lod in range(3):
        m = Malla()
        for ident, h, rise, ventana in (("c2724", 6.0, 4.2, VIDRIERA), ("c2721", 5.2, 3.0, ARCO)):
            ed = POR_ID[ident]
            r = simplifica(ed.p, 1.0)
            nave(m, r, ed.zg, h, rise, ("exterior", 6), 15, ventana, 3.4, 2.8, lod=min(lod, 1))
            if lod == 0:
                _, t, s, a0, a1, b0, b1 = obb(r)
                for a in (a0, a1):
                    cruz(m, t * a + s * (b0 + b1) / 2, math.atan2(t[1], t[0]) + math.pi / 2, ed.zg + h + rise)
        if lod == 0:
            ed = POR_ID["c2721"]
            i = max(ed.frente, key=lambda i: np.linalg.norm(ed.p[(i + 1) % len(ed.p)] - ed.p[i])) if ed.frente else 0
            mu = Muro(m, ed.p[i], ed.p[(i + 1) % len(ed.p)])
            zp = alt(*mu.P(mu.L / 2, 0, 1)[:2])
            mu.pieza(mu.L / 2 - 1.2, mu.L / 2 + 1.2, zp, zp + 3.3, ARCO, 0.05)
            camino(m, mu, mu.P(mu.L / 2, zp, 0.6))
        out.append(m)
    return out


def fuerte():
    ed = POR_ID["c2717"]
    out = []
    z0 = ed.zg
    zt = z0 + 7.4
    for lod in range(3):
        m = Malla()
        p = simplifica(ed.p, [0.15, 0.8, 2.5][lod])
        for i in range(len(p)):
            mu = Muro(m, p[i], p[(i + 1) % len(p)])
            if lod == 2:
                mu.plano("exterior", 0, mu.L, ed.zmin, zt, (0, v_tira(6, 16, 0), mu.L / 16, v_tira(6, 16, 1)))
                continue
            hs = []
            if lod == 0 and mu.L > 3.4:
                nb = max(1, int(mu.L // 4.2))
                for j in range(nb):
                    u = (j + 0.5) * mu.L / nb
                    g = alt(*mu.P(u, 0, 0.8)[:2])
                    for za in (g + 1.0, g + 4.2):
                        if za + 1.7 < zt - 0.5:
                            a = (u - 0.85, u + 0.85, za, za + 1.7)
                            hs.append(a)
                            mu.hueco(*a, CANONERA, 0.45, "plomo", False, False, False)
            mu.pared("exterior", 6, ed.zmin, zt, hs, zref=z0)
            if lod == 0:
                mu.caja(0, mu.L, zt - 0.5, zt - 0.15, 0, 0.28, LISO["piedra"], "ftblr")
                mu.caja(0, mu.L, zt, zt + 0.85, -0.45, 0, LISO["hormigon"], "ftk")
        cubierta(m, [p], zt, 10) if lod < 2 else teselar(m, "exterior", [p], zt, lambda q: (q[0] / 16, v_tira(10, 16, (q[1] % 16) / 16)))
        # crujía larga de tejado claro y pabellones de ladrillo de los extremos
        cuerpos = [((124.0, -205.0), (162.0, -272.0), 7.5, 2.8, 1.7, ("ladrillo", 6), 15),
                   ((142.0, -301.0), (162.0, -286.0), 9.5, 6.0, 2.6, ("ladrillo", 1), 11),
                   ((103.0, -199.0), (118.0, -192.0), 8.0, 4.0, 2.2, ("ladrillo", 1), 11)]
        for a, b, ancho, h, rise, muro, kt in cuerpos:
            a, b = np.array(a), np.array(b)
            t = (b - a) / np.linalg.norm(b - a)
            s = np.array((-t[1], t[0])) * ancho / 2
            r = np.array([a - s, b - s, b + s, a + s])
            if area2(r) < 0:
                r = r[::-1]
            for i in range(4):
                mu = Muro(m, r[i], r[(i + 1) % 4])
                hs = []
                if lod == 0:
                    nb = int(mu.L // 2.6)
                    for z in [zt + 0.7 + 2.9 * f for f in range(max(1, int(h // 2.9)))]:
                        for j in range(nb):
                            u = (j + 0.5) * mu.L / nb
                            a_ = (u - 0.5, u + 0.5, z, z + 1.6)
                            hs.append(a_)
                            mu.hueco(*a_, GUILLOTINA[(j % 3) * 2], 0.12, "blanco")
                mu.pared(muro[0], muro[1], zt, zt + h, hs, zref=zt)
            dos_aguas(m, r, zt + h, rise, kt, muro, tapa=False)
            if lod == 0 and h > 3:
                for f in (0.15, 0.5, 0.85):
                    c = a + (b - a) * f
                    bloque(m, c, math.atan2(t[1], t[0]), 0.7, 1.0, zt + h, zt + h + rise + 1.2, ("ladrillo", 1), 8)
        if lod == 0:
            # entrada con toldo verde en el flanco nordeste
            i = max(range(len(p)), key=lambda i: np.linalg.norm(p[(i + 1) % len(p)] - p[i]) * max(0.0, float(Muro(m, p[i], p[(i + 1) % len(p)]).n[:2] @ np.array((0.8, 0.6)))))
            mu = Muro(m, p[i], p[(i + 1) % len(p)])
            u = mu.L * 0.72
            g = alt(*mu.P(u, 0, 2.0)[:2])
            mu.pieza(u - 1.0, u + 1.0, g, g + 2.6, PUERTA[3], 0.47 - 0.45 + 0.01)
            toldo(mu, u - 4.5, u + 4.5, g + 4.0, 0, 3.2, 1.0)
            for uu in (u - 4.3, u, u + 4.3):
                mu.caja(uu - 0.05, uu + 0.05, alt(*mu.P(uu, 0, 3.1)[:2]), g + 3.0, 3.05, 3.15, LISO["plata"], "fklr")
        out.append(m)
    return out


def pabellones(zona, nombre):
    """Hospital de veteranos y Poly Prep: huellas del catastro fuera de edificios1980."""
    lista = [x for x in previo["extra"] if x["zona"] == zona]
    out = []
    for lod in range(3):
        m = Malla()
        for x in lista:
            p = np.array(x["puntos"], float)
            p = simplifica(p, [0.2, 0.8, 3.0][lod])
            rod = [alt(*v) for v in p]
            zg, zmin = float(np.median(rod)), min(rod) - 0.5
            alto = x["alto"]
            top = zg + alto
            hosp = zona == "hospital_va"
            k = 3 if hosp else 0
            fh = 4.2 if hosp else 3.8
            pl = max(1, int(round(alto / fh)))
            fh = (alto - 0.9) / pl
            for i in range(len(p)):
                mu = Muro(m, p[i], p[(i + 1) % len(p)])
                if mu.L < 0.2:
                    continue
                if lod == 2:
                    mu.plano("ladrillo", 0, mu.L, zmin, top, (0, v_tira(k, 8, 0), mu.L / 16, v_tira(k, 8, 1)))
                    continue
                if lod == 1:
                    for f in range(pl):
                        mu.plano("lejos", 0, mu.L, zg + f * fh if f else zmin, zg + (f + 1) * fh if f < pl - 1 else top,
                                 (0, v_tira(k, 16, 0), max(1, round(mu.L / 2)) / 8, v_tira(k, 16, 1)))
                    continue
                paso = 2.4 if hosp else 3.2
                nb = int(mu.L // paso)
                hs = []
                for f in range(pl):
                    z = zg + f * fh + 1.0
                    for j in range(nb):
                        u = (j + 0.5) * mu.L / nb
                        w = 0.65 if hosp else 1.15
                        a = (u - w, u + w, z, z + (2.0 if hosp else 2.4)) if not hosp else (u - 0.65, u + 0.65, z, z + 2.0)
                        if hosp or i % 2:
                            mu.pieza(*a, ALUMINIO[(j + f) % 3] if not hosp else GUILLOTINA[(j * 3 + f) % 6], 0.02)
                            mu.pieza(a[0] - 0.06, a[1] + 0.06, z - 0.1, z, LISO["piedra"], 0.03)
                        else:
                            hs.append(a)
                            mu.hueco(*a, ALUMINIO[(j + f) % 8], 0.18, "piedra", True, True, False)
                mu.pared("ladrillo", k, zmin, top, hs, zref=zg)
                mu.caja(0, mu.L, top - 0.75, top - 0.45, 0, 0.2, LISO["piedra"], "ftb")
            if lod == 2:
                teselar(m, "exterior", [p], top, lambda q: (q[0] / 16, v_tira(8 if not hosp else 10, 16, (q[1] % 16) / 16)))
            else:
                cubierta(m, [p], top - 0.3, 10 if hosp else 8)
            if hosp and alto > 50:
                c = np.array((820.0, -333.0))
                ang = math.atan2(*obb(p)[1][::-1])
                bloque(m, c, ang, 18, 13, top - 0.3, top + 6.5, ("ladrillo", 3), 10)
                bloque(m, c, ang, 8, 7, top + 6.5, top + 10, ("ladrillo", 3), 10)
            if zona == "poly_prep" and lod < 2:
                c = np.array((780.0, 148.0))
                bloque(m, c, 0.3, 7, 7, top - 0.3, top + 2.5, ("ladrillo", 0), 8)
                cilindro(m, c, 2.6, top + 2.5, top + 6.0, LISO["blanco"], 8)
                cilindro(m, c, 2.9, top + 6.0, top + 6.4, LISO["blanco"], 8, 2.6, LISO["cobre"])
        out.append(m)
    return out


SINGULARES = {"iglesia_san_patricio": (san_patricio, ["c2019"]), "iglesia_san_juan": (san_juan, ["c2724", "c2721"]),
              "fuerte": (fuerte, ["c2717"]), "hospital_va": (lambda: pabellones("hospital_va", "va"), []),
              "poly_prep": (lambda: pabellones("poly_prep", "poly"), ["d032"])}


# ====================================================================== montaje
def genera(cerca=None):
    """cerca: (x, y, radio) para hacer solo unas casas al probar."""
    mallas = {}
    informe = []
    fuera = {i for _, ids in SINGULARES.values() for i in ids}
    for ed in EDS:
        if ed.id in fuera or cerca and np.hypot(ed.c[0] - cerca[0], ed.c[1] - cerca[1]) > cerca[2]:
            continue
        if not (np.abs(ed.p).min(0) <= 760).all():
            continue
        m0, m1, m2, inf = construye(ed)
        inf.update(id=ed.id, tris=(m0.tris(), m1.tris(), m2.tris()))
        informe.append(inf)
        ci, cj = int(math.floor(ed.c[0] / 200)), int(math.floor(ed.c[1] / 200))
        nom = f"edif_{ci + 4}_{cj + 4}"
        if nom not in mallas:
            mallas[nom] = {"o": ((ci + 0.5) * 200, (cj + 0.5) * 200), "lods": [Malla(), Malla(), Malla()]}
        for a, b in zip(mallas[nom]["lods"], (m0, m1, m2)):
            a.suma(b)
    for nom, (fn, _) in ({} if cerca else SINGULARES).items():
        lods = fn()
        pts = np.concatenate([q for l in lods[0].f.values() for q, _ in l])
        c = (pts.min(0) + pts.max(0)) / 2
        mallas[nom] = {"o": (round(float(c[0]), 1), round(float(c[1]), 1)), "lods": lods}
    return mallas, informe


SLOTS = ["ladrillo", "exterior", "piezas", "rejas", "lejos"]


def materiales_blender():
    out = {}
    for s in SLOTS:
        mat = bpy.data.materials.new(s)
        mat.use_backface_culling = s != "rejas"
        out[s] = mat
    return out


def objeto(nombre, malla, origen, mats):
    verts, caras, uvs, idx = [], [], [], []
    slots = [s for s in SLOTS if any(c.split("@")[0] == s for c in malla.f)]
    o = V(origen[0], origen[1], 0)
    colores = []
    for clave in sorted(malla.f):
        s, _, marca = clave.partition("@")
        si = slots.index(s)
        if marca:
            clase, za, zb = marca.split("|")
            za, zb = float(za), float(zb)
        for pts, uv in malla.f[clave]:
            for q in pts:
                c = 1.0
                if marca:
                    t = min(1.0, max(0.0, (q[2] - za) / (zb - za)))
                    if clase == "b":                       # zócalo: oscuro abajo, limpio arriba
                        c = 0.68 + 0.32 * t
                    else:                                  # bajo alféizar o cornisa: oscuro arriba
                        c = 1.0 - (0.3 if clase == "s" else 0.14) * t
                colores.append((c, c * (0.985 if c < 1 else 1), c * (0.96 if c < 1 else 1), 1.0))
            n = len(verts)
            verts.extend((q - o).tolist() for q in pts)
            caras.append(tuple(range(n, n + len(pts))))
            uvs.extend(uv)
            idx.append(si)
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    capa = me.uv_layers.new(name="UVMap")
    capa.data.foreach_set("uv", np.array(uvs, dtype=np.float32).ravel())
    for s in slots:
        me.materials.append(mats[s])
    me.polygons.foreach_set("material_index", np.array(idx, dtype=np.int32))
    me.update()
    capa_c = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    capa_c.data.foreach_set("color", np.array(colores, dtype=np.float32).ravel())
    me.color_attributes.active_color_index = 0
    me.color_attributes.render_color_index = 0
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def exporta(mallas, mats, informe):
    for f in SAL.glob("*.glb"):
        f.unlink()
    inst = {"mallas": {}, "instancias": {}}
    for nom, d in mallas.items():
        for i, malla in enumerate(d["lods"]):
            ob = objeto(f"{nom}_l{i}", malla, d["o"], mats)
            bpy.ops.object.select_all(action="DESELECT")
            ob.select_set(True)
            fich = SAL / (f"{nom}.glb" if i == 0 else f"{nom}_lod{i}.glb")
            bpy.ops.export_scene.gltf(filepath=str(fich), export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE",
                                      export_materials="EXPORT", export_vertex_color="ACTIVE", export_normals=True, export_texcoords=True, export_apply=False)
            me = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
        inst["mallas"][nom] = {"lods": 3, "colision": "compleja", "colision_lod": 1, "sombra": True, "distancia_max": 0, "distancias_lod": [0, 120, 400]}
        inst["instancias"][nom] = [[d["o"][0], d["o"][1], 0.0, 0.0, 1.0]]
    (SAL / "instancias.json").write_text(json.dumps(inst, indent=1))
    mat = {}
    for s in SLOTS:
        mat[s] = {"tipo": {"rejas": "recortado", "piezas": "ventana"}.get(s, "opaco"), "color": f"tex/{s}.png", "rugosidad": 0.88, "metal": 0.0}
        if (SAL / f"tex/{s}_r.png").exists():
            mat[s]["rugosidad"] = f"tex/{s}_r.png"
        if s in ("ladrillo", "exterior"):
            mat[s].update(color_vertice=True, variacion=0.35)
        if (SAL / f"tex/{s}_n.png").exists():
            mat[s]["normal"] = f"tex/{s}_n.png"
    (SAL / "materiales.json").write_text(json.dumps(mat, indent=1))
    tot = [sum(d["lods"][i].tris() for d in mallas.values()) for i in range(3)]
    tipos = {}
    for r in informe:
        t = tipos.setdefault(r["tipo"], [0, 0, 0, 0])
        t[0] += 1
        for i in range(3):
            t[i + 1] += r["tris"][i]
    con = [r["puerta"] for r in informe if r["puerta"] is not None]
    res = {"edificios": len(informe), "mallas": len(mallas), "triangulos": tot,
           "por_tipo": {k: {"n": v[0], "media_lod0": v[1] // v[0], "media_lod1": v[2] // v[0], "media_lod2": v[3] // v[0]} for k, v in tipos.items()},
           "singulares": {k: [mallas[k]["lods"][i].tris() for i in range(3)] for k in SINGULARES},
           "puertas_principales": len(con), "puertas_que_llegan_a_la_acera": sum(con),
           "mayor_celda_lod0": max(d["lods"][0].tris() for d in mallas.values())}
    (SAL / "resumen.json").write_text(json.dumps(res, indent=1))
    print("RESUMEN", json.dumps(res))


# ====================================================================== renders de comprobación
def material_render(mat, s):
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(str(SAL / f"tex/{s}.png"))
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    mz = nt.nodes.new("ShaderNodeMixRGB")
    mz.blend_type = "MULTIPLY"
    mz.inputs["Fac"].default_value = 1.0
    nt.links.new(tx.outputs["Color"], mz.inputs["Color1"])
    nt.links.new(vc.outputs["Color"], mz.inputs["Color2"])
    nt.links.new(mz.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    if (SAL / f"tex/{s}_r.png").exists():
        rx = nt.nodes.new("ShaderNodeTexImage")
        rx.image = bpy.data.images.load(str(SAL / f"tex/{s}_r.png"))
        rx.image.colorspace_settings.name = "Non-Color"
        nt.links.new(rx.outputs["Color"], bsdf.inputs["Roughness"])
    if s == "rejas":
        nt.links.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"])
    if (SAL / f"tex/{s}_n.png").exists():
        nx = nt.nodes.new("ShaderNodeTexImage")
        nx.image = bpy.data.images.load(str(SAL / f"tex/{s}_n.png"))
        nx.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nx.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def terreno(centros):
    """Suelo real de salida/suelo (las celdas a menos de 320 m de alguna cámara), con sus materiales."""
    dirs = RAIZ / "salida/suelo"
    inst = json.loads((dirs / "instancias.json").read_text(encoding="utf-8"))["instancias"]
    mats = json.loads((dirs / "materiales.json").read_text(encoding="utf-8"))
    hechos = {}
    for nom, lista in inst.items():
        fich = dirs / f"{nom}.glb"
        x, y, z = lista[0][:3]
        if not fich.exists() or (abs(x) + abs(y) > 1 and min(math.hypot(x - c[0], y - c[1]) for c in centros) > 320):
            continue
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(fich))
        for ob in set(bpy.data.objects) - antes:
            ob.location = (x, y, z)
            for sl in getattr(ob, "material_slots", []):
                nombre = sl.material.name.split(".")[0] if sl.material else ""
                if nombre not in mats:
                    continue
                if nombre not in hechos:
                    d = mats[nombre]
                    mat = bpy.data.materials.new("s_" + nombre)
                    mat.use_nodes = True
                    bsdf = mat.node_tree.nodes["Principled BSDF"]
                    bsdf.inputs["Roughness"].default_value = 0.92
                    col = d.get("color")
                    if isinstance(col, str):
                        tx = mat.node_tree.nodes.new("ShaderNodeTexImage")
                        tx.image = bpy.data.images.load(str(dirs / col))
                        mat.node_tree.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
                        if d.get("tipo") in ("recortado", "hoja"):
                            mat.node_tree.links.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"])
                    elif isinstance(d.get("a"), str) and (dirs / f"tex/{d['a']}.png").exists():
                        nt = mat.node_tree
                        geo_n = nt.nodes.new("ShaderNodeNewGeometry")
                        esc = nt.nodes.new("ShaderNodeVectorMath")
                        esc.operation = "SCALE"
                        esc.inputs["Scale"].default_value = 1.0 / float(d.get("ea", 2.0))
                        nt.links.new(geo_n.outputs["Position"], esc.inputs[0])
                        tx = nt.nodes.new("ShaderNodeTexImage")
                        tx.image = bpy.data.images.load(str(dirs / f"tex/{d['a']}.png"))
                        nt.links.new(esc.outputs[0], tx.inputs["Vector"])
                        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
                    elif col:
                        bsdf.inputs["Base Color"].default_value = (*col[:3], 1)
                    hechos[nombre] = mat
                sl.material = hechos[nombre]


def libre_vista(a, b, propio):
    largo = float(np.linalg.norm(b - a))
    for k in range(int(largo / 0.4) + 1):
        t = k * 0.4 / max(largo, 0.4)
        if t > 0.85:
            break
        if vecino(a + (b - a) * t, propio if t > 0.6 else None):
            return False
    return not any(vecino(a + np.array((dx, dy)), None) for dx in (-1.5, 0, 1.5) for dy in (-1.5, 0, 1.5))


def calle(ident, lado=1, atras=17, fuera=9.5, alza=1.65):
    """Vista a la altura de los ojos delante de un edificio, mirando en diagonal a su fachada (sin meterse en otro)."""
    ed = POR_ID[ident]
    p = ed.p
    i = max(ed.frente, key=lambda i: np.linalg.norm(p[(i + 1) % len(p)] - p[i]))
    mu = Muro(None, p[i], p[(i + 1) % len(p)])
    obj = mu.P(mu.L / 2, 0, 0)
    for fu, at in ((f, a) for a in (atras, atras * 0.7, atras * 1.3, atras * 0.45) for f in (fuera, fuera * 1.25, fuera * 0.8, fuera * 1.5)):
        for l in (lado, -lado):
            c = mu.P(mu.L / 2, 0, fu) - mu.t * at * l
            if tipo_suelo(c[0], c[1]) in ("calzada", "acera") and libre_vista(c[:2], obj[:2], ed):
                o = obj + mu.t * 4 * l
                return (c[0], c[1], alt(c[0], c[1]) + alza), (o[0], o[1], ed.zg + 4.0)
    for dist in (14, 18, 11, 24, 9, 32, 45):
        for ang in (25, -25, 45, -45, 0, 65, -65):
            a = math.radians(ang)
            d = mu.n[:2] * math.cos(a) + mu.t[:2] * math.sin(a)
            c = obj[:2] + d * dist
            if tipo_suelo(*c) in ("calzada", "acera") and libre_vista(c, obj[:2], ed) and not vecino(c, None):
                return (c[0], c[1], alt(*c) + alza), (obj[0], obj[1], ed.zg + 4.0)
    raise RuntimeError(f"sin sitio para la cámara de {ident}")


def elige(cond, cerca):
    c = [e for e in EDS if e.frente and cond(e)]
    return min(c, key=lambda e: np.linalg.norm(e.c - np.array(cerca))).id


def vistas():
    v = {}
    v["calle95"] = (*calle(elige(lambda e: "95 STREET" in e.e["direccion"] and e.e["plantas"] == 2, (-60, 560))), 24)
    v["marine"] = (*calle(elige(lambda e: "MARINE" in e.e["direccion"] and e.e["plantas"] == 2, (0, 420)), -1), 24)
    v["avenida4"] = (*calle(elige(lambda e: "4 AVENUE" in e.e["direccion"] and e.e["clase"].startswith("S"), (130, 420)), 1, 22, 13), 24)
    v["bloques"] = (*calle(elige(lambda e: e.e["plantas"] >= 6 and e.e["anio"] < 1942, (-200, 400)), 1, 34, 17), 24)
    v["madera"] = (*calle(elige(lambda e: e.e["clase"] == "B2", (150, 300)), 1, 14, 9), 24)
    v["porche"] = (*calle(elige(lambda e: e.e["clase"] == "B2", (150, 300)), 1, 5, 7), 28)
    v["dahlgren"] = (*calle(elige(lambda e: "DAHLGREN" in e.e["direccion"] and e.e["plantas"] == 2, (660, 450))), 24)
    v["san_juan"] = ((232, 180, alt(232, 180) + 1.7), (196, 212, alt(196, 212) + 5), 26)
    v["san_patricio"] = ((196, 470, alt(196, 470) + 1.7), (245, 508, alt(245, 508) + 11), 22)
    v["fuerte"] = ((205, -205, alt(205, -205) + 5), (135, -265, alt(135, -265) + 6), 26)
    v["fuerte_aire"] = ((250, -370, 110), (140, -240, 15), 40)
    v["white"] = ((520, 25, alt(520, 25) + 1.7), (470, 80, alt(470, 80) + 5), 24)
    v["torres"] = ((405, -120, alt(405, -120) + 22), (515, -130, alt(515, -130) + 9), 24)
    v["hospital"] = ((560, -520, 70), (820, -320, 45), 32)
    v["poly"] = ((760, -10, 80), (740, 180, 15), 30)
    v["oblicua"] = ((-520, 120, 230), (0, 470, 10), 35)
    v["oblicua_fuerte"] = ((150, -720, 260), (480, -250, 10), 35)
    return v


def renderiza(mallas, mats, pedidas):
    for s in SLOTS:
        material_render(mats[s], s)
    for nom, d in mallas.items():
        ob = objeto(nom, d["lods"][0], d["o"], mats)
        ob.location = (d["o"][0], d["o"][1], 0)
    vs = vistas()
    terreno([vs[n][0] for n in (pedidas or vs) if n in vs] or [(0, 0)])
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 14
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.42, 0.55, 0.78, 1)
    bg.inputs["Strength"].default_value = 0.75
    sol = bpy.data.lights.new("sol", "SUN")
    sol.energy = 3.6
    sol.color = (1.0, 0.9, 0.76)
    so = bpy.data.objects.new("sol", sol)
    sc.collection.objects.link(so)
    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    cam.clip_end = 6000

    def orienta(az, al):
        d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(al)), math.cos(math.radians(az)) * math.cos(math.radians(al)), math.sin(math.radians(al))))
        so.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

    todas = vistas()
    nombres = pedidas or list(todas) + ["cenital"]
    for n in nombres:
        if n.startswith("cenital"):
            orienta(160, 38)
            cam.type = "ORTHO"
            if n == "cenital":
                cx, cy, ancho, px = 0, 0, 1520, 1800
            else:               # cenital:x0:x1:y0:y1
                _, x0, x1, y0, y1 = n.split(":")
                cx, cy, ancho, px = (float(x0) + float(x1)) / 2, (float(y0) + float(y1)) / 2, float(x1) - float(x0), 1200
                n = f"cenital_{int(cx)}_{int(cy)}"
            cam.ortho_scale = ancho
            co.location = (cx, cy, 1500)
            co.rotation_euler = (0, 0, 0)
            sc.render.resolution_x = sc.render.resolution_y = px
        else:
            pos, mira, lente = todas[n]
            print("CAMARA", n, [round(float(v), 1) for v in pos], [round(float(v), 1) for v in mira], flush=True)
            orienta(235.2, 19)
            cam.type = "PERSP"
            cam.lens = lente
            co.location = pos
            co.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            sc.render.resolution_x, sc.render.resolution_y = 1280, 720
        sc.render.filepath = str(SAL / f"_trabajo/r_{n}.jpg")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("VISTA", n, round(time.time() - t, 1), flush=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["exportar"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    zona = next((a for a in args if a.startswith("cerca:")), None)          # cerca:x:y:radio, solo con render
    args = [a for a in args if a != zona]
    mallas, informe = genera([float(q) for q in zona.split(":")[1:]] if zona and "exportar" not in args else None)
    print("generado en", round(time.time() - T0, 1), "s;", sum(d["lods"][0].tris() for d in mallas.values()), "triángulos", flush=True)
    mats = materiales_blender()
    if "exportar" in args:
        exporta(mallas, mats, informe)
        print("exportado", round(time.time() - T0, 1), flush=True)
    if "render" in args:
        renderiza(mallas, mats, [a for a in args[args.index("render") + 1:]])


main()
