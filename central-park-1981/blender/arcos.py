"""Puentes y arcos de Central Park (1981). blender -b -t 2 -P blender/arcos.py -- [nombre...]

Cada arco es una malla «arco_<nombre>» (LOD0, LOD1, LOD2) y otra «arco_<nombre>_pintadas», con origen en (x, y, cota_abajo) de
datos/arcos.json y los ejes del mundo (x este, y norte). Coordenadas internas: s a lo largo del tablero, t a lo largo del paso, z
sobre el suelo del paso. Sillares, dovelas, molduras y calados son geometría; el tono de la piedra y la suciedad van en el color de vértice.
"""
import json
import math
import random
import sys
import zlib
from pathlib import Path

import bpy
from mathutils import Vector, noise

RAIZ = Path("D:/dev/central-park-1981")
SAL = RAIZ / "salida" / "arcos"
ARCOS = {a["nombre"]: a for a in json.loads((RAIZ / "datos" / "arcos.json").read_text(encoding="utf-8"))["arcos"]}
TAM = {"piedra": 1.6, "rustica": 1.8, "ladrillo": 1.15, "hierro": 0.9, "suelo": 2.5, "madera": 1.6, "pintada": 1.0, "hiedra": 1.0}


def lin(c):
    return [(v / 255 / 12.92) if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in c]


def piedra(rgb):
    """tono final en sRGB -> color de vértice (la textura de piedra ronda 0,5 lineal)."""
    return [min(1.0, v / 0.5) for v in lin(rgb)]


def suave(v, a, b):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Malla:
    def __init__(self, a, lod):
        self.u, self.v = a["u"], a["v"]
        self.lod = lod
        self.P, self.F, self.UV, self.C, self.S, self.L = [], [], [], [], [], []
        self.slots = []
        self.cubierta = 4.0      # altura de la cornisa, para la costra negra de debajo
        self.semilla = 0.0

    def w(self, p):
        s, t, z = p
        return Vector((s * self.u[0] + t * self.v[0], s * self.u[1] + t * self.v[1], z))

    def slot(self, n):
        if n not in self.slots:
            self.slots.append(n)
        return self.slots.index(n)

    def color(self, tinte, p, mugre=1.0):
        s, t, z = p
        q = Vector((s + self.semilla, t * 0.7, z))
        n1 = noise.noise(q * 0.55)
        n2 = noise.noise(q * 1.7 + Vector((7, 3, 1)))
        n3 = noise.noise(Vector((q.x * 4.3, q.y * 4.3, q.z * 0.5)))
        f = 1.0 - mugre * (0.40 * suave(n1 + 0.4 * n2, 0.0, 0.55))                     # hollín a manchas
        cerca = suave(z, self.cubierta - 1.3, self.cubierta - 0.15) * (1 - suave(z, self.cubierta, self.cubierta + 0.4))
        f *= 1.0 - mugre * 0.55 * cerca * suave(n2 + n3 * 0.5, -0.15, 0.45)            # costra bajo la cornisa
        f *= 1.0 - mugre * 0.30 * suave(n3, 0.18, 0.55)                                # chorretones oscuros
        c = [tinte[0] * f, tinte[1] * f, tinte[2] * f]
        sal = mugre * suave(-n3 - 0.3 * n2, 0.34, 0.6) * suave(z, 0.6, 2.0)            # eflorescencias de sal
        c = [v + (0.75 - v) * 0.45 * sal for v in c]
        hum = mugre * (1 - suave(z, 0.05, 0.75 + 0.5 * n2))                            # salpicaduras y verdín abajo
        c = [c[0] * (1 - 0.45 * hum), c[1] * (1 - 0.34 * hum), c[2] * (1 - 0.48 * hum)]
        return (c[0], c[1], c[2], 1.0)

    def uv(self, pw, n, tam, off):
        if abs(n.z) > 0.7:
            return (pw.x / tam + off[0], pw.y / tam + off[1])
        h = Vector((-n.y, n.x, 0)).normalized()
        return (pw.dot(h) / tam + off[0], pw.z / tam + off[1])

    def cara(self, pts, fuera, slot, tinte, off=(0, 0), mugre=1.0, uvs=None, liso=False, idx=None):
        W = [self.w(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(len(W)):
            a, b = W[i], W[(i + 1) % len(W)]
            n.x += (a.y - b.y) * (a.z + b.z)
            n.y += (a.z - b.z) * (a.x + b.x)
            n.z += (a.x - b.x) * (a.y + b.y)
        if n.length < 1e-9:
            return
        n.normalize()
        orden = list(range(len(W)))
        if n.dot(self.w(fuera)) < 0:
            orden.reverse()
            n = -n
        if idx is None:
            base = len(self.P)
            self.P += W
            idx = list(range(base, base + len(W)))
        self.F.append([idx[i] for i in orden])
        tam = TAM[slot]
        self.UV.append([uvs[i] if uvs else self.uv(W[i], n, tam, off) for i in orden])
        self.C.append([self.color(tinte, pts[i], mugre) for i in orden])
        self.S.append(self.slot(slot))
        self.L.append(liso)

    def rejilla(self, filas, fuera, slot, tinte, mugre=1.0, cerrar=False):
        """filas[i][j] = punto local; normales suaves (vértices compartidos). fuera(p) da la dirección hacia la que mira."""
        base = len(self.P)
        nj = len(filas[0])
        for f in filas:
            self.P += [self.w(p) for p in f]
        tam = TAM[slot]
        acu = [0.0]
        for j in range(1, nj):
            acu.append(acu[-1] + (self.w(filas[0][j]) - self.w(filas[0][j - 1])).length)
        va = [0.0]
        for i in range(1, len(filas)):
            va.append(va[-1] + (self.w(filas[i][0]) - self.w(filas[i - 1][0])).length)
        for i in range(len(filas) - 1):
            for j in range(nj - 1 if not cerrar else nj):
                k = (j + 1) % nj
                pts = [filas[i][j], filas[i][k], filas[i + 1][k], filas[i + 1][j]]
                idx = [base + i * nj + j, base + i * nj + k, base + (i + 1) * nj + k, base + (i + 1) * nj + j]
                uj, uk = acu[j] / tam, (acu[k] if k else acu[j] + (acu[1] - acu[0])) / tam
                uvs = [(va[i] / tam, uj), (va[i] / tam, uk), (va[i + 1] / tam, uk), (va[i + 1] / tam, uj)]
                m = [sum(c) / 4 for c in zip(*pts)]
                self.cara(pts, fuera(m), slot, tinte, mugre=mugre, uvs=uvs, liso=True, idx=idx)

    # ---------------- piezas ----------------
    def sillar(self, lado, W, poli, d, bisel, slot, tinte, mugre=1.0, fondo=0.0, rugoso=0.0):
        """Sillar sobre el paramento t = lado*W: poli en (s, z), sobresale d, con bisel."""
        if len(poli) < 3:
            return
        off = (random.random() * 7, random.random() * 7)
        t = lambda o: lado * (W + o)
        n = (0, lado, 0)
        if self.lod > 0:
            self.cara([(s, t(d), z) for s, z in poli], n, slot, tinte, off, mugre)
            return
        cs = sum(p[0] for p in poli) / len(poli)
        cz = sum(p[1] for p in poli) / len(poli)
        ins = []
        for s, z in poli:
            ds, dz = cs - s, cz - z
            ins.append((s + math.copysign(min(abs(ds) * 0.45, bisel), ds), z + math.copysign(min(abs(dz) * 0.45, bisel), dz)))
        fr = [(s, t(d + (random.uniform(-rugoso, rugoso) if rugoso else 0)), z) for s, z in ins]
        ar = [(s, t(d - bisel), z) for s, z in poli]
        if rugoso:
            # cara partida a golpe de cantera: abanico desde un centro que sobresale o se hunde
            c = (cs, t(d + random.uniform(-0.3, 1.6) * rugoso), cz)
            for i in range(len(fr)):
                j = (i + 1) % len(fr)
                self.cara([fr[i], fr[j], c], n, slot, tinte, off, mugre)
        else:
            self.cara(fr, n, slot, tinte, off, mugre)
        for i in range(len(poli)):
            j = (i + 1) % len(poli)
            ds, dz = (poli[i][0] + poli[j][0]) / 2 - cs, (poli[i][1] + poli[j][1]) / 2 - cz
            fuera = (ds, lado * 0.6 * math.hypot(ds, dz), dz)
            self.cara([fr[i], fr[j], ar[j], ar[i]], fuera, slot, tinte, off, mugre)
            a0 = (poli[j][0], t(fondo - 0.02), poli[j][1])
            a1 = (poli[i][0], t(fondo - 0.02), poli[i][1])
            self.cara([ar[i], ar[j], a0, a1], (ds, 0, dz), slot, tinte, off, mugre)

    def bloque(self, s0, s1, t0, t1, z0, z1, slot, tinte, bisel=0.02, mugre=1.0, jit=0.0):
        """Caja achaflanada."""
        b = 0.0 if self.lod else min(bisel, (s1 - s0) * 0.3, abs(t1 - t0) * 0.3, (z1 - z0) * 0.3)
        t0, t1 = min(t0, t1), max(t0, t1)
        lim = ((s0, s1), (t0, t1), (z0, z1))
        mov = {}

        def v(c, eje):
            # vértice de la esquina c (0/1 por eje) perteneciente a la cara perpendicular a `eje`
            k = (c, eje)
            p = []
            for i in range(3):
                x = lim[i][c[i]]
                if i != eje:
                    x += b if c[i] == 0 else -b
                p.append(x)
            if jit:
                if c not in mov:
                    mov[c] = [random.uniform(-jit, jit) for _ in range(3)]
                p = [p[i] + mov[c][i] for i in range(3)]
            return tuple(p)

        off = (random.random() * 7, random.random() * 7)
        for eje in range(3):
            o = [i for i in range(3) if i != eje]
            for l in (0, 1):
                q = []
                for a, c in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = [0, 0, 0]
                    k[eje], k[o[0]], k[o[1]] = l, a, c
                    q.append(v(tuple(k), eje))
                n = [0, 0, 0]
                n[eje] = 1 if l else -1
                self.cara(q, n, slot, tinte, off, mugre)
        if b:
            for eje in range(3):
                o = [i for i in range(3) if i != eje]
                for a in (0, 1):
                    for c in (0, 1):
                        k0, k1 = [0, 0, 0], [0, 0, 0]
                        k0[eje], k1[eje] = 0, 1
                        k0[o[0]] = k1[o[0]] = a
                        k0[o[1]] = k1[o[1]] = c
                        n = [0, 0, 0]
                        n[o[0]], n[o[1]] = (1 if a else -1), (1 if c else -1)
                        self.cara([v(tuple(k0), o[0]), v(tuple(k1), o[0]), v(tuple(k1), o[1]), v(tuple(k0), o[1])], n, slot, tinte, off, mugre)
            for c0 in (0, 1):
                for c1 in (0, 1):
                    for c2 in (0, 1):
                        k = (c0, c1, c2)
                        n = [1 if k[i] else -1 for i in range(3)]
                        self.cara([v(k, 0), v(k, 1), v(k, 2)], n, slot, tinte, off, mugre)

    def barrido(self, camino, lado, W, perfil, slot, tinte, mugre=1.0):
        """Moldura: camino (s, z) sobre el paramento; perfil [(saliente, separación normal)] de abajo arriba."""
        if self.lod == 2:
            perfil = [perfil[0], max(perfil, key=lambda p: p[0]), perfil[-1]]
        filas = []
        off = (random.random(), random.random())
        for i, (s, z) in enumerate(camino):
            a, b = camino[max(0, i - 1)], camino[min(len(camino) - 1, i + 1)]
            ts, tz = b[0] - a[0], b[1] - a[1]
            l = math.hypot(ts, tz) or 1.0
            ns, nz = -tz / l, ts / l
            filas.append([(s + ns * n, lado * (W + o), z + nz * n) for o, n in perfil])
        for i in range(len(filas) - 1):
            for j in range(len(perfil) - 1):
                q = [filas[i][j], filas[i + 1][j], filas[i + 1][j + 1], filas[i][j + 1]]
                dn = perfil[j + 1][1] - perfil[j][1]
                do = perfil[j + 1][0] - perfil[j][0]
                a, b = camino[i], camino[i + 1]
                l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
                ns, nz = -(b[1] - a[1]) / l, (b[0] - a[0]) / l
                # perpendicular al perfil, hacia fuera
                fo, fn = dn, -do
                if fo == 0 and fn == 0:
                    fo = 1
                self.cara(q, (ns * fn, lado * fo, nz * fn), slot, tinte, off, mugre)
        for i, sg in ((0, -1), (len(camino) - 1, 1)):
            a, b = camino[max(0, i - 1)], camino[min(len(camino) - 1, i + 1)]
            self.cara(filas[i], (sg * (b[0] - a[0]), 0, sg * (b[1] - a[1])), slot, tinte, off, mugre)

    def tubo(self, camino, r, slot, tinte, lados=6, mugre=0.6, tapas=False):
        if self.lod:
            lados = 3 if self.lod == 2 else 4
        P = [Vector(p) for p in camino]
        filas = []
        ref = Vector((0, 1, 0))
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            x = ref.cross(d)
            if x.length < 0.2:
                x = Vector((1, 0, 0)).cross(d)
            x.normalize()
            y = d.cross(x)
            filas.append([tuple(p + (x * math.cos(6.2832 * k / lados) + y * math.sin(6.2832 * k / lados)) * r) for k in range(lados)])
        base = len(self.P)
        for f in filas:
            self.P += [self.w(p) for p in f]
        for i in range(len(filas) - 1):
            for k in range(lados):
                j = (k + 1) % lados
                q = [filas[i][k], filas[i][j], filas[i + 1][j], filas[i + 1][k]]
                m = Vector([sum(c) / 4 for c in zip(*q)])
                self.cara(q, tuple(m - (P[i] + P[i + 1]) / 2), slot, tinte, mugre=mugre, liso=True,
                          idx=[base + i * lados + k, base + i * lados + j, base + (i + 1) * lados + j, base + (i + 1) * lados + k])
        if tapas:
            self.cara(filas[0], tuple(P[0] - P[1]), slot, tinte, mugre=mugre)
            self.cara(filas[-1], tuple(P[-1] - P[-2]), slot, tinte, mugre=mugre)

    def torno(self, s, t, z0, perfil, slot, tinte, lados=8, mugre=0.7):
        """Sólido de revolución: perfil [(radio, z)]. Balaustres, remates, bolas."""
        if self.lod:
            lados = 4
            perfil = perfil[::2] + ([perfil[-1]] if len(perfil) % 2 == 0 else [])
        filas = [[(s + r * math.cos(6.2832 * k / lados), t + r * math.sin(6.2832 * k / lados), z0 + z) for k in range(lados)] for r, z in perfil]
        base = len(self.P)
        for f in filas:
            self.P += [self.w(p) for p in f]
        for i in range(len(filas) - 1):
            for k in range(lados):
                j = (k + 1) % lados
                q = [filas[i][k], filas[i][j], filas[i + 1][j], filas[i + 1][k]]
                m = [sum(c) / 4 for c in zip(*q)]
                dr, dz = perfil[i + 1][0] - perfil[i][0], perfil[i + 1][1] - perfil[i][1]
                rx, ry = m[0] - s, m[1] - t
                l = math.hypot(rx, ry) or 1
                self.cara(q, (rx / l * dz, ry / l * dz, -dr), slot, tinte, mugre=mugre, liso=True,
                          idx=[base + i * lados + k, base + i * lados + j, base + (i + 1) * lados + j, base + (i + 1) * lados + k])

    def calado(self, lado, t0, t1, sa, sb, za, zb, hueco, slot, tinte, inclina, mugre=0.8):
        """Losa calada entre los paramentos t0 y t1 (|t|), con el agujero `hueco` (polígono en s, z relativo al centro, estrellado)."""
        cs, cz = (sa + sb) / 2, (za + zb) / 2
        hs, hz = (sb - sa) / 2, (zb - za) / 2
        n = 8 if self.lod else 28
        dent, fue = [], []
        for k in range(n):
            a = 6.2832 * (k + 0.5) / n
            dx, dz = math.cos(a), math.sin(a)
            mejor = 0.02
            for i in range(len(hueco)):
                (x0, y0), (x1, y1) = hueco[i], hueco[(i + 1) % len(hueco)]
                ex, ey = x1 - x0, y1 - y0
                den = dx * ey - dz * ex
                if abs(den) < 1e-9:
                    continue
                r = (x0 * ey - y0 * ex) / den
                w = (x0 * dz - y0 * dx) / den
                if r > 0 and -1e-6 <= w <= 1 + 1e-6:
                    mejor = max(mejor, r)
            dent.append((dx * mejor, dz * mejor))
            r = min(hs / max(abs(dx), 1e-6), hz / max(abs(dz), 1e-6))
            fue.append((dx * r, dz * r))
        # las esquinas del rectángulo, exactas
        for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            k = min(range(n), key=lambda i: (fue[i][0] - sx * hs) ** 2 + (fue[i][1] - sz * hz) ** 2)
            fue[k] = (sx * hs, sz * hz)
        P = lambda p, t: (cs + p[0], lado * t, cz + p[1] + inclina(cs + p[0]))
        off = (random.random() * 7, random.random() * 7)
        for i in range(n):
            j = (i + 1) % n
            for t, sg in ((t1, 1), (t0, -1)):
                self.cara([P(dent[i], t), P(fue[i], t), P(fue[j], t), P(dent[j], t)], (0, lado * sg, 0), slot, tinte, off, mugre)
            if self.lod < 2:
                m = ((dent[i][0] + dent[j][0]) / 2, (dent[i][1] + dent[j][1]) / 2)
                self.cara([P(dent[i], t1), P(dent[j], t1), P(dent[j], t0), P(dent[i], t0)], (-m[0], 0, -m[1]), slot, tinte, off, mugre)

    def objeto(self, nombre):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in self.P], [], self.F)
        for s in self.slots:
            n = f"arcos_{s}"
            me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
        me.uv_layers.new(name="UVMap")
        me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        uv, col = me.uv_layers["UVMap"], me.color_attributes["Col"]      # crear una capa invalida las anteriores
        k = 0
        for i, p in enumerate(me.polygons):
            p.material_index = self.S[i]
            p.use_smooth = self.L[i]
            for j, li in enumerate(p.loop_indices):
                uv.data[li].uv = self.UV[i][j]
                col.data[li].color = self.C[i][j]
                k += 1
        me.color_attributes.active_color = col
        me.update()
        o = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(o)
        return o


# ---------------- curvas ----------------
def curva(tipo, a, hs, r, n, p=2.0):
    if tipo == "ojiva":
        cx = (r * r - a * a) / (2 * a)
        R = a + cx
        f1 = math.atan2(r, -cx)
        izq = [(cx + R * math.cos(math.pi + (f1 - math.pi) * i / (n // 2)), hs + R * math.sin(math.pi + (f1 - math.pi) * i / (n // 2))) for i in range(n // 2 + 1)]
        return izq + [(-s, z) for s, z in reversed(izq[:-1])]
    if tipo == "trebol":
        k = n // 4
        lob = [(-a, hs), (-a * 1.02, hs + r * 0.16), (-a * 0.99, hs + r * 0.32), (-a * 0.88, hs + r * 0.45), (-a * 0.70, hs + r * 0.50)]
        x0, z0 = -a * 0.70, r * 0.50
        cz = (x0 * x0 + z0 * z0 - r * r) / (2 * (z0 - r))
        R = r - cz
        f0 = math.atan2(z0 - cz, x0)
        alto = [(R * math.cos(f0 + (math.pi / 2 - f0) * i / (2 * k)), hs + cz + R * math.sin(f0 + (math.pi / 2 - f0) * i / (2 * k))) for i in range(1, 2 * k + 1)]
        izq = recorre(lob, k)[0] + alto
        return izq + [(-s, z) for s, z in reversed(izq[:-1])]
    if tipo == "seg":
        R = (a * a + r * r) / (2 * r)
        f = math.asin(min(1, a / R)) if r <= a else math.pi - math.asin(min(1, a / R))
        return [(R * math.sin(-f + 2 * f * i / n), hs + r - R + R * math.cos(-f + 2 * f * i / n)) for i in range(n + 1)]
    out = []
    for i in range(n + 1):
        th = math.pi * i / n
        c, s = math.cos(th), math.sin(th)
        out.append((-a * math.copysign(abs(c) ** (2 / p), c), hs + r * abs(s) ** (2 / p)))
    return out


def desplaza(c, d):
    out = []
    for i, (s, z) in enumerate(c):
        a, b = c[max(0, i - 1)], c[min(len(c) - 1, i + 1)]
        ts, tz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(ts, tz) or 1
        out.append((s - tz / l * d, z + ts / l * d))
    return out


def interp(pts, s):
    for (s0, z0), (s1, z1) in zip(pts, pts[1:]):
        if min(s0, s1) <= s <= max(s0, s1):
            return z0 if s1 == s0 else z0 + (z1 - z0) * (s - s0) / (s1 - s0)
    return pts[0][1] if s < pts[0][0] else pts[-1][1]


def recorre(c, n):
    """n+1 puntos repartidos por longitud."""
    L = [0.0]
    for a, b in zip(c, c[1:]):
        L.append(L[-1] + math.dist(a, b))
    out = []
    for i in range(n + 1):
        d = L[-1] * i / n
        k = 0
        while k < len(L) - 2 and L[k + 1] < d:
            k += 1
        f = (d - L[k]) / ((L[k + 1] - L[k]) or 1)
        out.append((c[k][0] + (c[k + 1][0] - c[k][0]) * f, c[k][1] + (c[k + 1][1] - c[k][1]) * f))
    return out, L[-1]


def franja(sa, sb, z0, z1, suelo, techo, quiebros, paso=0.25):
    """Recorta el sillar [sa,sb]x[z0,z1] contra suelo(s) y techo(s); devuelve polígonos."""
    xs = [sa + (sb - sa) * i / max(1, int((sb - sa) / paso) + 1) for i in range(int((sb - sa) / paso) + 2)]
    for q in quiebros:
        for e in (q - 1e-3, q + 1e-3):
            if sa < e < sb:
                xs.append(e)
    xs = sorted(set(xs))
    tramos, act = [], []
    for s in xs:
        lo, hi = max(z0, suelo(s)), min(z1, techo(s))
        if hi - lo > 0.035:
            act.append((s, lo, hi))
        else:
            if len(act) > 1:
                tramos.append(act)
            act = []
    if len(act) > 1:
        tramos.append(act)
    out = []
    for t in tramos:
        def limpia(l):
            r = [l[0]]
            for i in range(1, len(l) - 1):
                a, b, c = r[-1], l[i], l[i + 1]
                if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > 0.004:
                    r.append(b)
            r.append(l[-1])
            return r
        abajo = limpia([(s, lo) for s, lo, hi in t])
        arriba = limpia([(s, hi) for s, lo, hi in t])
        out.append(abajo + arriba[::-1])
    return out


def hueco_poli(tipo, a, b):
    """Calados: a y b son los semiejes disponibles."""
    r = min(a, b)
    if tipo == "cuatro":
        out = []
        for i in range(48):
            f = 6.2832 * i / 48
            mejor = 0.0
            for k in range(4):
                g = f - k * math.pi / 2
                d, q = 0.48 * r, 0.50 * r
                disc = q * q - (d * math.sin(g)) ** 2
                if disc > 0:
                    mejor = max(mejor, d * math.cos(g) + math.sqrt(disc))
            out.append((mejor * math.cos(f), mejor * math.sin(f)))
        return out
    if tipo == "trebol":
        out = []
        for i in range(48):
            f = 6.2832 * i / 48
            mejor = 0.0
            for g0 in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6):
                g = f - g0
                d, q = 0.50 * r, 0.52 * r
                disc = q * q - (d * math.sin(g)) ** 2
                if disc > 0:
                    mejor = max(mejor, d * math.cos(g) + math.sqrt(disc))
            out.append((mejor * math.cos(f) * a / r, mejor * math.sin(f) * b / r))
        return out
    if tipo == "corazon":   # el trenzado gótico de Greyshot: lancetas
        return [(0, b), (a * 0.55, b * 0.45), (a * 0.92, -b * 0.15), (a * 0.55, -b * 0.75), (0, -b * 0.35), (-a * 0.55, -b * 0.75),
                (-a * 0.92, -b * 0.15), (-a * 0.55, b * 0.45)]
    if tipo == "lanceta":
        return [(0, b), (a * 0.6, b * 0.6), (a * 0.82, b * 0.15), (a * 0.82, -b * 0.85), (-a * 0.82, -b * 0.85), (-a * 0.82, b * 0.15), (-a * 0.6, b * 0.6)]
    return [(r * math.cos(6.2832 * i / 24), r * math.sin(6.2832 * i / 24)) for i in range(24)]


# ---------------- el arco de fábrica ----------------
def fabrica(M, a, c):
    L, W = a["largo"], a["ancho"] / 2
    off = a.get("desfase_tablero", 0.0)
    luz = a["luz"] / 2
    H = a["cota_arriba"] - a["cota_abajo"]
    giba = c.get("giba", 0.0)
    cub = lambda s: H + giba * max(0.0, 1 - ((s - off) / (L / 2)) ** 2) - giba * 0.35
    M.cubierta = H - 0.1
    alto = a["alto"]
    r = c.get("flecha", alto * 0.6)
    hs = alto - r
    th = c.get("dovela", 0.45)
    z0 = c.get("fondo", -0.35)
    nseg = {0: 40, 1: 20, 2: 10}[M.lod]
    vanos = []      # (centro, semiluz, intradós, trasdós, semiancho del trasdós)
    for sc, lz in c.get("vanos", [(0.0, a["luz"])]):
        sa_ = lz / 2
        i_ = curva(c.get("curva", "eli"), sa_, hs, r, nseg, c.get("p", 2.3))
        e_ = desplaza(i_, th)
        ae_ = max(abs(e_[0][0]), sa_ + th)
        e_ = [(-ae_, hs)] + [q for q in e_ if -ae_ < q[0] < ae_] + [(ae_, hs)]
        vanos.append((sc, sa_, [(s + sc, z) for s, z in i_], [(s + sc, z) for s, z in e_], ae_))
    ae = max(abs(v[0]) + v[4] for v in vanos)
    quiebros = [v[0] + sg * v[4] for v in vanos for sg in (-1, 1)]

    def zext(s):
        for sc, _, _, ex, ae_ in vanos:
            if abs(s - sc) < ae_:
                return interp(ex, s)
        return -9.0

    def zint(s):
        for sc, sa_, it, _, _ in vanos:
            if abs(s - sc) < sa_:
                return interp(it, s)
        return -9.0
    qint = [v[0] + sg * v[1] for v in vanos for sg in (-1, 1)]
    wl = c.get("aleta", 3.0)
    s0, s1 = off - L / 2, off + L / 2

    macizo = c.get("macizo", 0.0)      # pretil del mismo aparejo que el muro (Gapstow, rústicos)

    def techo(s):
        if s0 <= s <= s1:
            return cub(s) + macizo
        d = (s0 - s if s < s0 else s - s1) / wl
        e = cub(s0 if s < s0 else s1) + macizo
        return max(0.35, e - (e - c.get("aleta_fin", 0.9)) * min(1.0, d) ** c.get("aleta_p", 1.4))

    tinte = piedra(c["tono"])
    tinte2 = piedra(c.get("tono2", c["tono"]))
    junta = piedra(c.get("junta", [86, 80, 70]))
    slot = c.get("piedra", "piedra")
    paredes = c.get("muro", "sillar")
    hmin, hmax = c.get("hilada", (0.30, 0.36))
    lmin, lmax = c.get("largo_s", (0.6, 1.2))
    if M.lod == 1:
        hmin, hmax, lmin, lmax = hmin * 1.8, hmax * 1.8, lmin * 1.6, lmax * 1.6
    for lado in (-1, 1):
        random.seed(zlib.crc32(f"{a['nombre']}{lado}".encode()))
        M.semilla = lado * 13.0
        # -- fondo de juntas (en LOD2 es el muro entero)
        x = s0 - wl
        while x < s1 + wl - 1e-6:
            xb = min(x + (0.5 if M.lod < 2 else 2.0), s1 + wl)
            for pol in franja(x, xb, z0, 99, zint, techo, (*qint, s0, s1)):
                if M.lod == 2:
                    M.cara([(s, lado * W, z) for s, z in pol], (0, lado, 0), "ladrillo" if paredes == "ladrillo" else slot,
                           [1, 1, 1] if paredes == "ladrillo" else tinte)
                elif paredes == "ladrillo":
                    M.cara([(s, lado * (W + 0.012), z) for s, z in pol], (0, lado, 0), "ladrillo", [0.95, 0.9, 0.9])
                else:
                    M.cara([(s, lado * (W + 0.004), z) for s, z in pol], (0, lado, 0), slot, junta)
            x = xb
        # -- sillares
        if M.lod < 2 and paredes != "ladrillo":
            z = z0
            fila = 0
            while z < H + giba + macizo + 0.1:
                h = random.uniform(hmin, hmax)
                x = s0 - wl - random.random() * lmax
                while x < s1 + wl:
                    l = random.uniform(lmin, lmax)
                    rus = c.get("rustico", 0.0)
                    jit = rus * 0.5
                    for pol in franja(x + 0.006, x + l - 0.006, z + random.uniform(-jit, jit) * h + 0.006, z + h - 0.006 + random.uniform(-jit, jit) * h,
                                      lambda s: max(zext(s) + 0.01, z0), lambda s: techo(s) - 0.05, (*quiebros, s0, s1), paso=0.2 if not rus else 0.28):
                        if rus:
                            pol = [(s + random.uniform(-0.03, 0.03), zz + random.uniform(-0.03, 0.03)) for s, zz in pol]
                        if random.random() < 0.004:
                            continue  # sillar perdido
                        v = random.uniform(0.80, 1.14)
                        base = tinte2 if random.random() < c.get("mezcla", 0.25) else tinte
                        col = [k * v for k in base]
                        dd = c.get("saliente", 0.03) + random.uniform(-0.008, 0.012) + (random.uniform(0, rus * 0.14) if rus else 0)
                        if c.get("diamante"):
                            M.sillar(lado, W, pol, dd, 0.05, slot, col, rugoso=0.028)
                        else:
                            M.sillar(lado, W, pol, dd, c.get("bisel", 0.018), slot, col, rugoso=rus * 0.032)
                    x += l
                z += h
                fila += 1
        # -- listas de piedra clara entre el ladrillo (Playmates)
        if c.get("franjas") and M.lod < 2:
            z = 0.25
            while z < H - 0.3:
                x = s0 - wl
                while x < s1 + wl:
                    l = random.uniform(0.7, 1.3)
                    for pol in franja(x + 0.004, x + l - 0.004, z, z + 0.11, lambda s: zext(s) + 0.01, lambda s: techo(s) - 0.05, (*quiebros, s0, s1)):
                        M.sillar(lado, W, pol, 0.028, 0.008, slot, [k * random.uniform(0.85, 1.12) for k in tinte2])
                    x += l
                z += c["franjas"]
        # -- dovelas y jambas
        for sc, luz, intr, _, _ in (vanos if M.lod < 2 else []):
            tv = piedra(c.get("tono_dovela", c["tono"]))
            _, largo_curva = recorre(intr, 2)
            nd = int(largo_curva / c.get("ancho_dovela", 0.42)) | 1
            dens = 3 if M.lod == 0 else 2
            pin, _ = recorre(intr, nd * dens)
            pex = desplaza(pin, th)
            rus = c.get("rustico", 0.0)
            for i in range(nd):
                k0, k1 = i * dens, (i + 1) * dens
                largo_d = 1.0 + (random.uniform(-0.3, 0.45) if rus else 0.0)
                if not rus and c.get("alterna"):
                    largo_d = 1.0 if i % 2 else 1.28
                ex = [(pin[k][0] + (pex[k][0] - pin[k][0]) * largo_d, pin[k][1] + (pex[k][1] - pin[k][1]) * largo_d) for k in range(k0, k1 + 1)]
                pol = pin[k0:k1 + 1] + ex[::-1]
                cs = sum(p[0] for p in pol) / len(pol)
                cz = sum(p[1] for p in pol) / len(pol)
                pol = [(s + math.copysign(0.005, cs - s), zz + math.copysign(0.005, cz - zz)) for s, zz in pol]
                v = random.uniform(0.82, 1.12)
                clave = i == nd // 2 and c.get("clave", True)
                if clave:
                    pol = [(s, zz + (0.12 if zz > cz else -0.02)) for s, zz in pol]
                M.sillar(lado, W, pol, c.get("saliente_dovela", 0.07) + (0.04 if clave else 0) + random.uniform(0, rus * 0.08), c.get("bisel", 0.02) * 1.2,
                         slot, [k * v for k in tv], rugoso=rus * 0.035)
            z = z0
            i = 0
            while z < hs - 0.05:
                zz = min(z + random.uniform(0.34, 0.42), hs)
                anc = th * (1.0 if i % 2 else 1.3)
                for sg in (-1, 1):
                    v = random.uniform(0.82, 1.12)
                    M.sillar(lado, W, [(sc + sg * luz, z + 0.006), (sc + sg * (luz + anc), z + 0.006), (sc + sg * (luz + anc), zz - 0.006), (sc + sg * luz, zz - 0.006)],
                             c.get("saliente_dovela", 0.07), 0.025, slot, [k * v for k in tv], rugoso=rus * 0.03)
                z = zz
                i += 1
            if c.get("imposta"):
                for sg in (-1, 1):
                    M.bloque(sc + min(sg * (luz - 0.07), sg * (luz + th * 1.4)), sc + max(sg * (luz - 0.07), sg * (luz + th * 1.4)),
                             lado * (W - 0.05), lado * (W + 0.14), hs - 0.14, hs + 0.08, slot, tv, 0.03)
            if c.get("arquivolta"):
                cam = [(s, z) for s, z in desplaza(recorre(intr, nseg)[0], th + 0.01)]
                M.barrido(cam, lado, W, [(0.0, -0.02), (0.10, -0.01), (0.13, 0.05), (0.09, 0.08), (0.0, 0.14)], slot, piedra(c.get("tono_moldura", c["tono"])))
            if c.get("hastial"):
                pico = hs + r + th + c["hastial"]
                cam = [(-luz - th - 0.35, hs + r * 0.45), (-luz - th, hs + r * 0.45), (0, pico), (luz + th, hs + r * 0.45), (luz + th + 0.35, hs + r * 0.45)]
                cam = recorre([(x + sc, z) for x, z in cam], 24)[0]
                M.barrido(cam, lado, W, [(0.0, -0.03), (0.09, -0.01), (0.13, 0.06), (0.13, 0.10), (0.0, 0.14)], slot, piedra(c.get("tono_moldura", c["tono"])))
        # -- cornisa a la altura del tablero
        tm = piedra(c.get("tono_moldura", c["tono"]))
        xs = [s0 + (s1 - s0) * i / 24 for i in range(25)]
        camino = [(x, cub(x) - 0.06) for x in xs]
        prof = c.get("cornisa", [(0.02, -0.14), (0.07, -0.12), (0.09, -0.05), (0.19, -0.01), (0.19, 0.09), (0.14, 0.12), (0.0, 0.13)])
        if not macizo:
            M.barrido(camino, lado, W, prof, slot, tm)
        else:
            # pretil: cara de dentro y albardilla seguida que acompaña la joroba
            x = s0
            while x < s1 - 0.05:
                l = min(random.uniform(0.35, 0.95), s1 - x)
                z = cub(x + l / 2) + 0.02
                h1 = macizo * random.uniform(0.35, 0.65)
                for za_, zb_ in ((z, z + h1), (z + h1, z + macizo - 0.06)):
                    M.bloque(x + 0.008, x + l - 0.008, lado * (W - 0.36), lado * (W - 0.02), za_ + 0.008, zb_ - 0.008, slot,
                             [v * random.uniform(0.75, 1.15) for v in tinte], 0.045, jit=0.025)
                x += l
            x = s0
            while x < s1 - 0.05:
                l = min(random.uniform(0.6, 1.3), s1 - x)
                xa_, xb_ = x + 0.006, x + l - 0.006
                za_, zb_ = cub(xa_) + macizo - 0.07, cub(xb_) + macizo - 0.07
                col = [v * random.uniform(0.9, 1.2) for v in tm]
                pa = [(xa_, lado * (W - 0.40), za_), (xb_, lado * (W - 0.40), zb_), (xb_, lado * (W + 0.13), zb_), (xa_, lado * (W + 0.13), za_)]
                pb = [(s_, t_, z_ + random.uniform(0.13, 0.17)) for s_, t_, z_ in pa]
                M.cara(pb, (0, 0, 1), slot, col)
                M.cara(pa, (0, 0, -1), slot, col)
                for i_, n_ in enumerate(((0, -lado, 0), (1, 0, 0), (0, lado, 0), (-1, 0, 0))):
                    j_ = (i_ + 1) % 4
                    M.cara([pa[i_], pa[j_], pb[j_], pb[i_]], n_, slot, col)
                x += l
        # -- albardilla de las aletas
        for sg, sa in ((-1, s0), (1, s1)):
            cam = [(sa + sg * wl * i / 10, techo(sa + sg * wl * i / 10 + sg * 0.001)) for i in range(11)]
            if sg < 0:
                cam = cam[::-1]
            M.barrido(cam, lado, W, [(-0.3, -0.04), (0.10, -0.03), (0.13, 0.08), (0.05, 0.15), (-0.3, 0.16)], slot, tm)
            fin = sa + sg * wl
            M.bloque(fin - 0.3, fin + 0.3, lado * (W - 0.35), lado * (W + 0.22), z0, techo(fin) + 0.32, slot, tm, 0.05)
            if c.get("remate_aleta") and M.lod < 2:
                M.torno(fin, lado * (W - 0.06), techo(fin) + 0.32, [(0.24, 0), (0.27, 0.07), (0.14, 0.13), (0.21, 0.28), (0.17, 0.42), (0.0, 0.52)], slot, tm, 10)
        # -- contrafuertes y pilastras
        for xp in c.get("pilastras", []):
            for sg in (-1, 1):
                x = sg * (ae + xp)
                an = c.get("ancho_pil", 0.55) / 2
                M.bloque(x - an, x + an, lado * (W - 0.1), lado * (W + 0.2), z0, cub(x) - 0.2, slot, tm, 0.04)
                M.bloque(x - an - 0.07, x + an + 0.07, lado * (W - 0.1), lado * (W + 0.27), z0, 0.55, slot, tm, 0.06)
                M.bloque(x - an - 0.05, x + an + 0.05, lado * (W - 0.1), lado * (W + 0.25), cub(x) - 0.55, cub(x) - 0.38, slot, tm, 0.04)
                if c.get("voluta") and M.lod < 2:
                    # pie curvo que se abre hacia abajo, a los lados de la pilastra
                    perf = [(0.0, 1.9), (0.09, 1.7), (0.14, 1.35), (0.22, 0.95), (0.40, 0.66), (0.62, 0.50), (0.74, 0.36), (0.72, 0.16), (0.60, 0.05), (0.60, z0), (0.0, z0)]
                    fr = [(x - an * 0.7, lado * (W + 0.2 + o), z) for o, z in perf]
                    tr = [(x + an * 0.7, lado * (W + 0.2 + o), z) for o, z in perf]
                    M.cara(fr, (-1, 0, 0), slot, tm)
                    M.cara(tr, (1, 0, 0), slot, tm)
                    for i in range(len(perf) - 1):
                        do, dz = perf[i + 1][0] - perf[i][0], perf[i + 1][1] - perf[i][1]
                        M.cara([fr[i], tr[i], tr[i + 1], fr[i + 1]], (0, lado * -dz, do), slot, tm)
        # -- medallones
        for xm in c.get("medallones", []):
            for sg in (-1, 1):
                if M.lod < 2:
                    x = sg * xm
                    zc = cub(x) - 0.85
                    cam = [(x + 0.28 * math.cos(6.2832 * i / 20), zc + 0.28 * math.sin(6.2832 * i / 20)) for i in range(21)]
                    M.barrido(cam, lado, W, [(0.0, -0.06), (0.09, -0.04), (0.09, 0.04), (0.0, 0.07)], slot, tm)
                    M.sillar(lado, W, [(s - 0.0, z) for s, z in cam[:-1]], 0.05, 0.03, slot, tm)
        # -- pretil
        if not macizo:
            pretil(M, a, c, lado, W, s0, s1, cub, tm)
    # -- bóveda y jambas interiores
    M.semilla = 3.0
    for sc, luz, intr, _, _ in vanos:
        cam = [(sc - luz, z0), (sc - luz, hs * 0.5)] + intr + [(sc + luz, hs * 0.5), (sc + luz, z0)]
        nt = max(2, int(2 * W / (1.2 if M.lod == 0 else 4)))
        filas = [[(s, -W + 2 * W * i / nt, z) for s, z in cam] for i in range(nt + 1)]
        bov = c.get("boveda", "ladrillo")
        M.cubierta = 99
        M.rejilla(filas, lambda m: (sc - m[0], 0, (hs * 0.4) - m[2]), "ladrillo" if bov == "ladrillo" else slot,
                  [0.85, 0.82, 0.82] if bov == "ladrillo" else [k * 0.8 for k in tinte], mugre=1.1)
        M.cubierta = H - 0.1
        if bov != "ladrillo" and M.lod == 0:
            # anillos de sillería cada metro y medio
            for i in range(1, int(2 * W / 1.6)):
                t = -W + i * 1.6
                for k in range(len(intr) - 1):
                    p, q = intr[k], intr[k + 1]
                    M.cara([(p[0], t, p[1] - 0.006), (q[0], t, q[1] - 0.006), (q[0], t + 0.018, q[1] - 0.006), (p[0], t + 0.018, p[1] - 0.006)],
                           (2 * sc - (p[0] + q[0]), 0, -1), slot, junta)
        if c.get("nichos") and M.lod < 2:
            tm = piedra(c.get("tono_moldura", c["tono"]))
            paso = c["nichos"]
            n = int(2 * W / paso)
            for sg in (-1, 1):
                for i in range(n + 1):
                    t = -W + 0.5 + i * (2 * W - 1.0) / n
                    M.bloque(sc + min(sg * luz, sg * (luz - 0.17)), sc + max(sg * luz, sg * (luz - 0.17)), t - 0.2, t + 0.2, z0, hs - 0.16, "ladrillo", [1, 0.95, 0.95], 0.012)
                    M.bloque(sc + min(sg * luz, sg * (luz - 0.22)), sc + max(sg * luz, sg * (luz - 0.22)), t - 0.25, t + 0.25, hs - 0.16, hs + 0.04, slot, tm, 0.025)
                    M.bloque(sc + min(sg * luz, sg * (luz - 0.22)), sc + max(sg * luz, sg * (luz - 0.22)), t - 0.26, t + 0.26, z0, 0.22, slot, tm, 0.025)
                    if i < n:
                        tc = t + (2 * W - 1.0) / n / 2
                        rr = (2 * W - 1.0) / n / 2 - 0.2
                        camn = [(sc + sg * (luz - 0.10), tc - rr * math.cos(math.pi * k / 12), hs + rr * math.sin(math.pi * k / 12) * 0.55) for k in range(13)]
                        M.tubo(camn, 0.09, "ladrillo", [1, 0.95, 0.95], 6, mugre=1.0)
    # -- tablero
    M.cubierta = H - 0.1
    xs = [s0 + (s1 - s0) * i / 20 for i in range(21)]
    bordillo = 0.34
    ts = [-(W - 0.3), -(W - bordillo - c.get("acera", 0.0) - 0.3), 0.0, (W - bordillo - c.get("acera", 0.0) - 0.3), W - 0.3]
    filas = [[(x, t, cub(x) + (0.04 if abs(t) < 0.01 else 0.0)) for t in ts] for x in xs]
    M.rejilla(filas, lambda m: (0, 0, 1), "suelo", [k * 1.0 for k in lin(c.get("suelo", [128, 126, 122]))], mugre=0.3)
    # -- cierres de los testeros
    for x, sg in ((s0, -1), (s1, 1)):
        M.cara([(x, -W, cub(x)), (x, W, cub(x)), (x, W, z0), (x, -W, z0)], (sg, 0, 0), slot, junta)


def pretil(M, a, c, lado, W, s0, s1, cub, tm):
    tipo = c.get("pretil", "liso")
    if tipo == "nada":
        M.barrido([(s0 + (s1 - s0) * i / 30, cub(s0 + (s1 - s0) * i / 30)) for i in range(31)], lado, W,
                  [(-0.34, 0.0), (0.06, 0.0), (0.12, 0.10), (0.06, 0.20), (-0.34, 0.20)], c.get("piedra", "piedra"), tm)
        return
    tp = piedra(c.get("tono_pretil", c.get("tono_moldura", c["tono"])))
    slot = c.get("piedra", "piedra")
    L = s1 - s0
    paso = c.get("poste_cada", 4.0)
    n = max(1, round(L / paso))
    postes = [s0 + L * i / n for i in range(n + 1)]
    hp = c.get("alto_pretil", 0.95)
    t0, t1 = W - 0.22, W + 0.04
    base = lambda x: cub(x) + 0.06
    incl = lambda x: cub(x) - cub((s0 + s1) / 2)
    zm = cub((s0 + s1) / 2) + 0.06
    xs = [s0 + L * i / 30 for i in range(31)]

    def pasamanos(prof, dz, slot_=slot, col=tp):
        M.barrido([(x, base(x) + dz) for x in xs], lado, W, prof, slot_, col, mugre=0.9)

    def poste(x, an, h, bola=True):
        M.bloque(x - an, x + an, lado * (t0 - 0.06), lado * (t1 + 0.1), base(x) - 0.05, base(x) + h, slot, tp, 0.035)
        M.bloque(x - an - 0.05, x + an + 0.05, lado * (t0 - 0.11), lado * (t1 + 0.15), base(x) + h, base(x) + h + 0.09, slot, tp, 0.03)
        if bola and M.lod < 2:
            M.torno(x, lado * (W - 0.09), base(x) + h + 0.09, [(an * 0.95, 0), (an * 0.75, 0.1), (an * 0.25, 0.17), (an * 0.45, 0.25), (0.0, 0.31)], slot, tp, 8)

    if tipo == "liso":
        x = s0
        while x < s1 - 0.05:
            l = min(random.uniform(0.5, 1.1), s1 - x)
            h = hp - 0.12
            # mampuestos del pretil en dos hiladas y losa de coronación
            for k in range(2):
                zz = (0, h * random.uniform(0.42, 0.58), h)
                if k == 1:
                    zz = (0, zz[1], h)
                M.bloque(x + 0.008, x + l - 0.008, lado * (W - 0.34), lado * (W + random.uniform(0.02, 0.08)), base(x + l / 2) + k * h / 2 + 0.006,
                         base(x + l / 2) + (k + 1) * h / 2 - 0.006, slot, [v * random.uniform(0.8, 1.15) for v in tp], 0.04,
                         jit=c.get("rustico", 0) * 0.04)
            x += l
        x = s0
        while x < s1 - 0.05:
            l = min(random.uniform(0.9, 1.6), s1 - x)
            M.bloque(x + 0.008, x + l - 0.008, lado * (W - 0.40), lado * (W + 0.14), base(x + l / 2) + hp - 0.13, base(x + l / 2) + hp + 0.03, slot,
                     [v * random.uniform(0.85, 1.12) for v in tp], 0.05, jit=c.get("rustico", 0) * 0.025)
            x += l
        return
    if tipo in ("cuatro", "corazon", "trebol", "roseta", "lanceta"):
        M.bloque(s0, s1, lado * (t0 - 0.02), lado * (t1 + 0.02), base(0) - 0.08, base(0) + 0.12, slot, tp, 0.02) if not c.get("giba") else \
            pasamanos([(-0.24, 0.0), (0.06, 0.0), (0.06, 0.12), (-0.24, 0.12)], 0.0)
        for i in range(len(postes) - 1):
            xa, xb = postes[i] + 0.2, postes[i + 1] - 0.2
            pw = c.get("panel", 0.5)
            m = max(1, round((xb - xa) / pw))
            for k in range(m):
                sa, sb = xa + (xb - xa) * k / m, xa + (xb - xa) * (k + 1) / m
                za, zb = zm + 0.06, zm + hp - 0.13
                if M.lod == 2:
                    M.bloque(sa, sb, lado * t0, lado * t1, za + incl((sa + sb) / 2), zb + incl((sa + sb) / 2), slot, [v * 0.7 for v in tp])
                    continue
                if c.get("roto", 0) and random.random() < c["roto"]:
                    continue  # pieza que falta
                forma = {"roseta": "cuatro"}.get(tipo, tipo)
                h = hueco_poli(forma, (sb - sa) / 2 * c.get("hueco_f", 0.86), (zb - za) / 2 * c.get("hueco_f", 0.86))
                col = [v * random.uniform(0.86, 1.1) for v in tp]
                if tipo == "corazon" and k % 2:
                    h = [(x, -y) for x, y in h]
                M.calado(lado, t0, t1, sa, sb, za, zb, h, slot, col, incl)
                if tipo == "roseta" and M.lod == 0:
                    cam = [((sa + sb) / 2 + 0.18 * math.cos(6.2832 * j / 16), (za + zb) / 2 + incl((sa + sb) / 2) + 0.18 * math.sin(6.2832 * j / 16)) for j in range(17)]
                    M.barrido(cam, lado, W, [(0.02, -0.025), (0.07, 0.0), (0.02, 0.03)], slot, col)
        pasamanos([(-0.30, -0.05), (0.09, -0.05), (0.13, 0.03), (0.08, 0.09), (-0.30, 0.09)], hp - 0.09)
        for x in postes:
            poste(x, 0.19, hp + 0.05, c.get("bolas", False))
        return
    if tipo == "balaustres":
        pasamanos([(-0.30, 0.0), (0.07, 0.0), (0.09, 0.14), (-0.30, 0.14)], 0.0)
        for i in range(len(postes) - 1):
            xa, xb = postes[i] + 0.3, postes[i + 1] - 0.3
            m = max(1, int((xb - xa) / 0.27))
            for k in range(m):
                if c.get("roto", 0) and random.random() < c["roto"]:
                    continue
                x = xa + (xb - xa) * (k + 0.5) / m
                if M.lod == 2:
                    continue
                hb = hp - 0.28
                M.torno(x, lado * (W - 0.09), base(x) + 0.14, [(0.075, 0), (0.075, 0.05), (0.04, 0.09), (0.09, hb * 0.36), (0.075, hb * 0.5), (0.035, hb * 0.82),
                                                              (0.07, hb * 0.9), (0.07, hb)], slot, [v * random.uniform(0.85, 1.1) for v in tp], 8)
        pasamanos([(-0.30, -0.05), (0.09, -0.05), (0.13, 0.03), (0.08, 0.10), (-0.30, 0.10)], hp - 0.09)
        for x in postes:
            poste(x, 0.3, hp + 0.02, False)
            if M.lod == 0:
                M.calado(lado, W + 0.06, W + 0.17, x - 0.24, x + 0.24, base(x) + 0.2, base(x) + hp - 0.2, hueco_poli("cuatro", 0.13, 0.13), slot, tp, lambda q: 0)
        return
    if tipo in ("hierro_x", "hierro_poste", "hierro_gotico"):
        hierro = lin(c.get("hierro", [46, 44, 40]))
        oxido = lin([112, 66, 40])
        t = lado * (W - 0.1)
        for x in postes:
            if tipo == "hierro_poste" or tipo == "hierro_x":
                poste(x, 0.16, hp + 0.12, True)
            else:
                M.torno(x, t, base(x), [(0.13, 0), (0.13, 0.18), (0.08, 0.22), (0.075, hp), (0.12, hp + 0.05), (0.07, hp + 0.12), (0.09, hp + 0.19), (0.0, hp + 0.3)], "hierro", hierro, 8)
        for dz, rad in ((0.09, 0.025), (hp * 0.82, 0.018), (hp, 0.04)):
            M.tubo([(x, t, base(x) + dz) for x in xs], rad, "hierro", hierro)
        for i in range(len(postes) - 1):
            xa, xb = postes[i] + 0.16, postes[i + 1] - 0.16
            paso_b = {"hierro_x": 0.42, "hierro_poste": 0.46, "hierro_gotico": 0.34}[tipo]
            m = max(1, round((xb - xa) / paso_b))
            for k in range(m):
                sa, sb = xa + (xb - xa) * k / m, xa + (xb - xa) * (k + 1) / m
                sm = (sa + sb) / 2
                if M.lod == 2:
                    M.tubo([(sa, t, base(sa) + 0.09), (sa, t, base(sa) + hp)], 0.02, "hierro", hierro)
                    continue
                col = oxido if random.random() < 0.18 else hierro
                M.tubo([(sa, t, base(sa) + 0.02), (sa, t, base(sa) + hp)], 0.014, "hierro", col, 5)
                if c.get("roto", 0) and random.random() < c["roto"]:
                    continue
                d = sb - sa
                if tipo == "hierro_x":
                    for p, q in ((sa, sb), (sb, sa)):
                        M.tubo([(p, t, base(p) + 0.09), (q, t, base(q) + hp * 0.82)], 0.012, "hierro", col, 4)
                    zc = base(sm) + 0.09 + (hp * 0.82 - 0.09) / 2
                    M.tubo([(sm + 0.09 * math.cos(6.2832 * j / 10), t, zc + 0.09 * math.sin(6.2832 * j / 10)) for j in range(11)], 0.01, "hierro", col, 4)
                elif tipo == "hierro_poste":
                    for sg, x_ in ((1, sa), (-1, sb)):
                        # volutas en C
                        cam = []
                        for j in range(16):
                            f = j / 15
                            ang = -1.57 + f * 5.0
                            rr = d * 0.26 * (1 - f * 0.6)
                            cam.append((x_ + sg * (d * 0.24 + rr * math.cos(ang)), t, base(x_) + hp * 0.45 + rr * 1.5 * math.sin(ang)))
                        M.tubo(cam, 0.011, "hierro", col, 4)
                    M.tubo([(sm, t, base(sm) + 0.09), (sm, t, base(sm) + hp * 0.82)], 0.009, "hierro", col, 4)
                else:
                    zs = hp * 0.50
                    for p, q in ((sa, sm + d * 0.5), (sb, sm - d * 0.5)):
                        cam = [(p + (q - p) * math.sin(f * 1.5708) * 1.0, t, base(p) + zs + (hp * 0.82 - zs) * (1 - math.cos(f * 1.5708))) for f in [j / 8 for j in range(9)]]
                        M.tubo(cam, 0.012, "hierro", col, 4)
                    M.tubo([(sm + 0.075 * math.cos(6.2832 * j / 10), t, base(sm) + 0.28 + 0.075 * math.sin(6.2832 * j / 10)) for j in range(11)], 0.011, "hierro", col, 4)
                    M.tubo([(sm, t, base(sm) + 0.09), (sm, t, base(sm) + hp * 0.82)], 0.01, "hierro", col, 4)
        return
    if tipo == "madera":
        mad = lin(c.get("madera", [120, 104, 86]))
        t = W - 0.14
        for x in [s0 + L * i / max(1, round(L / 1.9)) for i in range(max(1, round(L / 1.9)) + 1)]:
            M.bloque(x - 0.08, x + 0.08, lado * (t - 0.08), lado * (t + 0.08), base(x) - 0.05, base(x) + hp, "madera", mad, 0.02, jit=0.008)
        for dz, gr in ((0.42, 0.11), (hp - 0.1, 0.13)):
            x = s0
            while x < s1 - 0.1:
                x2 = min(x + 3.8, s1)
                if random.random() > c.get("roto", 0.06):
                    M.tubo([(x, lado * t, base(x) + dz + random.uniform(-0.02, 0.02)), (x2, lado * t, base(x2) + dz + random.uniform(-0.02, 0.02))], gr / 2, "madera", mad, 4, tapas=True)
                x = x2


def graffiti(M, a, c):
    random.seed(zlib.crc32(f"g{a['nombre']}".encode()))
    W = a["ancho"] / 2
    luz = a["luz"] / 2
    hs = max(1.2, a["alto"] - c.get("flecha", a["alto"] * 0.6))

    def cel():
        k = random.randrange(8)
        u0, v0 = (k % 4) / 4, 1 - (k // 4 + 1) / 2
        return [(u0 + 0.004, v0 + 0.004), (u0 + 0.246, v0 + 0.004), (u0 + 0.246, v0 + 0.496), (u0 + 0.004, v0 + 0.496)]

    for sg in (-1, 1):
        for _ in range(c.get("pintadas", 3)):
            tam = random.uniform(0.6, 1.3)
            t = random.uniform(-W + 0.8, W - 0.8)
            z = random.uniform(0.5, max(0.55, min(1.7, hs - tam * 0.5)))
            x = sg * (luz - (0.2 if c.get("nichos") else 0.012) - random.random() * 0.004)
            # mirando al interior, sin salir en espejo
            d = -sg * tam / 2
            pts = [(x, t - d, z), (x, t + d, z), (x, t + d, z + tam), (x, t - d, z + tam)]
            M.cara(pts, (-sg, 0, 0), "pintada", [1, 1, 1], uvs=cel(), mugre=0.0)
    for lado in (-1, 1):
        for _ in range(c.get("pintadas_fuera", 1)):
            tam = random.uniform(0.6, 1.1)
            sg = random.choice((-1, 1))
            x = sg * (luz + c.get("dovela", 0.45) * 1.35 + random.uniform(0.6, 2.2))
            z = random.uniform(0.4, 1.2)
            y = lado * (W + c.get("saliente", 0.03) + 0.035 + c.get("rustico", 0) * 0.14)
            d = -lado * tam / 2
            pts = [(x - d, y, z), (x + d, y, z), (x + d, y, z + tam), (x - d, y, z + tam)]
            M.cara(pts, (0, lado, 0), "pintada", [1, 1, 1], uvs=cel(), mugre=0.0)


sys.path.insert(0, str(RAIZ / "blender"))
def hiedra(M, a, c):
    """Hiedra trepadora: matas que nacen abajo o cuelgan de la coronación, hoja a hoja, sobre los dos paramentos."""
    random.seed(zlib.crc32(f"h{a['nombre']}".encode()))
    W, L, luz = a["ancho"] / 2, a["largo"], a["luz"] / 2
    H = a["cota_arriba"] - a["cota_abajo"]
    giba = c.get("giba", 0.0)
    cub = lambda s: H + giba * max(0.0, 1 - (s / (L / 2)) ** 2) - giba * 0.35 + c.get("macizo", 0.0) + 0.1
    hs = a["alto"] - c.get("flecha", a["alto"] * 0.6)
    verdes, rojos = lin([74, 98, 40]), lin([138, 44, 36])
    fuera = W + c.get("saliente", 0.03) + c.get("rustico", 0.0) * 0.16 + 0.03
    for lado in (-1, 1):
        for mata in range(int(c["hiedra"])):
            s = random.choice((-1, 1)) * random.uniform(0.4, L / 2)
            z = cub(s) - random.random() * 0.4
            tono = rojos if random.random() < c.get("rojo", 0.3) else verdes
            alcance = random.uniform(0.4, 1.6)
            for i in range(int(150 * alcance)):
                ds, dz = random.gauss(0, 0.36 * alcance), -abs(random.gauss(0, 0.62 * alcance))
                p, q = s + ds, z + dz + random.uniform(0, 0.25)
                q = min(q, cub(p) + 0.08)
                r = a["alto"] - hs
                dentro = abs(p) < luz + 0.15 and q < hs + r * math.sqrt(max(0, 1 - (p / (luz + 0.15)) ** 2)) + 0.15
                if dentro or q < 0.1 or abs(p) > L / 2 + 1.5:
                    continue
                g = random.uniform(-0.6, 0.6)
                tam = random.uniform(0.09, 0.17)
                ux, uz = math.cos(g - 1.57) * tam, math.sin(g - 1.57) * tam
                y = lado * (fuera + random.uniform(0, 0.09))
                alabeo = lado * random.uniform(-0.04, 0.05)
                pts = [(p - ux - uz * 0.8, y, q - uz + ux * 0.8), (p - ux + uz * 0.8, y, q - uz - ux * 0.8),
                       (p + ux + uz * 0.8, y + alabeo, q + uz - ux * 0.8), (p + ux - uz * 0.8, y + alabeo, q + uz + ux * 0.8)]
                k = random.randrange(6)
                u0, v0 = (k % 3) / 3, 1 - (k // 3 + 1) / 3
                uvs = [(u0 + 0.01, v0 + 0.32), (u0 + 0.01, v0 + 0.01), (u0 + 0.32, v0 + 0.01), (u0 + 0.32, v0 + 0.32)]
                col = [v * random.uniform(0.6, 1.35) for v in tono]
                M.cara(pts, (0, lado, 0.3), "hiedra", col, uvs=uvs, mugre=0.0)


from arcos_especiales import ESPECIALES, adornos, especial  # noqa: E402
from arcos_estilos import ESTILOS  # noqa: E402


def construir(nombre, lod):
    a = ARCOS[nombre]
    M = Malla(a, lod)
    random.seed(zlib.crc32(nombre.encode()))
    if nombre in ESPECIALES:
        especial(M, a, sys.modules[__name__])
    else:
        fabrica(M, a, ESTILOS[nombre])
        adornos(M, sys.modules[__name__], a, ESTILOS[nombre])
    return M


def exporta(o, ruta):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=str(ruta), use_selection=True, export_yup=True, export_image_format="NONE", export_normals=True,
                              export_texcoords=True, export_attributes=True, export_vertex_color="ACTIVE", export_all_vertex_colors=True,
                              export_materials="EXPORT")


def principal():
    nombres = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    nombres = nombres or list(ARCOS)
    SAL.mkdir(parents=True, exist_ok=True)
    fi = SAL / "instancias.json"
    ins = json.loads(fi.read_text()) if fi.exists() else {"mallas": {}, "instancias": {}}
    for n in nombres:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        a = ARCOS[n]
        tri = []
        for lod in (0, 1, 2):
            M = construir(n, lod)
            o = M.objeto(f"arco_{n}")
            exporta(o, SAL / (f"arco_{n}.glb" if lod == 0 else f"arco_{n}_lod{lod}.glb"))
            tri.append(sum(len(f) - 2 for f in M.F))
            bpy.data.objects.remove(o)
        pos = [[a["x"], a["y"], a["cota_abajo"], 0, 1]]
        ins["mallas"][f"arco_{n}"] = {"lods": 3, "colision": "compleja", "sombra": True, "distancia_max": 0, "pantallas": [1.0, 0.3, 0.08]}
        ins["instancias"][f"arco_{n}"] = pos
        if n not in ESPECIALES:
            M = Malla(a, 0)
            M.cubierta = 99
            graffiti(M, a, ESTILOS[n])
            if M.F:
                o = M.objeto(f"arco_{n}_pintadas")
                exporta(o, SAL / f"arco_{n}_pintadas.glb")
                bpy.data.objects.remove(o)
                ins["mallas"][f"arco_{n}_pintadas"] = {"lods": 1, "colision": "ninguna", "sombra": False, "distancia_max": 80, "pantallas": [1.0]}
                ins["instancias"][f"arco_{n}_pintadas"] = pos
        if n not in ESPECIALES and ESTILOS[n].get("hiedra"):
            M = Malla(a, 0)
            M.cubierta = 99
            hiedra(M, a, ESTILOS[n])
            o = M.objeto(f"arco_{n}_hiedra")
            exporta(o, SAL / f"arco_{n}_hiedra.glb")
            bpy.data.objects.remove(o)
            ins["mallas"][f"arco_{n}_hiedra"] = {"lods": 1, "colision": "ninguna", "sombra": True, "distancia_max": 150, "pantallas": [1.0]}
            ins["instancias"][f"arco_{n}_hiedra"] = pos
        print("ARCO", n, "triángulos", tri, flush=True)
    fi.write_text(json.dumps(ins, indent=1))


if __name__ == "__main__":
    sys.path.insert(0, str(RAIZ / "blender"))
    sys.modules.setdefault("arcos", sys.modules[__name__])
    principal()
