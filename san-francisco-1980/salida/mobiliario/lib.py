"""Constructor de mallas en numpy y escritura de GLB (sin Blender). Ejes del juego: x este, y norte, z arriba.
El frente de cada objeto es +x. Colores en sRGB hexadecimal; se guardan lineales en COLOR_0."""
import json
import math
import os
import struct
from contextlib import contextmanager

import numpy as np


def lin(h, k=1.0):
    """'#rrggbb' -> color lineal (3,)."""
    if isinstance(h, str):
        c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    else:
        c = np.asarray(h, float)
    return np.clip(c * k, 0, 1)


def rz(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-12, 1, n)


LADO = {"mob_pintura": 1.0, "mob_metal": 1.0, "mob_oro": 0.2, "mob_vidrio": 1.0, "mob_luz": 1.0}


class Malla:
    def __init__(self):
        self.g = {}
        self.M = np.eye(3)
        self.t = np.zeros(3)
        self.sucio = True  # oscurece el pie (suciedad y oclusión)

    @contextmanager
    def en(self, pos=(0, 0, 0), giro=0.0):
        M, t = self.M, self.t
        self.t = t + M @ np.asarray(pos, float)
        self.M = M @ rz(giro)
        try:
            yield
        finally:
            self.M, self.t = M, t

    def add(self, mat, P, N, UV, col, T, k=None):
        P = np.asarray(P, float) @ self.M.T + self.t
        N = unit(np.asarray(N, float) @ self.M.T)
        C = np.tile(lin(col), (len(P), 1))
        if self.sucio:
            z = P[:, 2] - getattr(self, "zs", 0.0)  # zs: cota del pie de la parte que se está haciendo
            f = 0.72 + 0.28 * np.clip(z / 0.45, 0, 1)
            C = C * f[:, None]
        if k is not None:
            C = C * np.asarray(k)[:, None]
        T = np.asarray(T, np.int64).reshape(-1, 3)
        # sin triángulos degenerados
        fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        a = np.linalg.norm(fn, axis=1)
        nm = N[T].mean(1)
        d = (fn * nm).sum(1) / np.maximum(a * np.linalg.norm(nm, axis=1), 1e-12)
        T = T[(a > 1e-8) & (d > -0.15)]  # fuera degenerados y pliegues internos de los tubos en codos cerrados
        if not len(T):
            return
        g = self.g.setdefault(mat, [[], [], [], [], [], 0])
        g[0].append(P)
        g[1].append(N)
        g[2].append(np.asarray(UV, float))
        g[3].append(np.clip(C, 0, 1))
        g[4].append(T + g[5])
        g[5] += len(P)

    def uv_caja(self, mat, P, n):
        """UV en metros proyectadas según la normal (v hacia abajo)."""
        lado = LADO.get(mat, 1.0)
        P = np.asarray(P, float)
        n = unit(n)
        if abs(n[2]) > 0.7:
            return P[:, :2] / lado
        h = unit(np.cross((0, 0, 1), n))
        return np.stack([P @ h, -P[:, 2]], 1) / lado

    def cara(self, pts, col, mat="mob_pintura", uv=None, k=None):
        """Polígono plano convexo, antihorario visto desde fuera. uv = (u0, v0, u1, v1) para un cuadrilátero."""
        P = np.asarray(pts, float)
        n = np.zeros(3)
        for i in range(len(P)):
            n += np.cross(P[i], P[(i + 1) % len(P)])
        n = unit(n)
        if uv is None:
            UV = self.uv_caja(mat, P, n)
        elif len(uv) == 4 and np.ndim(uv[0]) == 0:
            u0, v0, u1, v1 = uv
            UV = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]
        else:
            UV = uv
        T = [(0, i, i + 1) for i in range(1, len(P) - 1)]
        self.add(mat, P, np.tile(n, (len(P), 1)), UV, col, T, k)

    def caja(self, c, s, col, mat="mob_pintura", giro=0.0, bisel=0.0, tapas=(True, True)):
        x, y, z = s[0] / 2, s[1] / 2, s[2] / 2
        b = min(bisel, x * 0.9, y * 0.9)
        if b > 0:
            pol = [(x, -y + b), (x, y - b), (x - b, y), (-x + b, y), (-x, y - b), (-x, -y + b), (-x + b, -y), (x - b, -y)]
        else:
            pol = [(x, -y), (x, y), (-x, y), (-x, -y)]
        with self.en(c, giro):
            self.prisma(pol, -z, z, col, mat, tapas=tapas)

    def prisma(self, pol, z0, z1, col, mat="mob_pintura", escala=1.0, tapas=(True, True)):
        pol = np.asarray(pol, float)
        n = len(pol)
        a = [(p[0], p[1], z0) for p in pol]
        b = [(p[0] * escala, p[1] * escala, z1) for p in pol]
        for i in range(n):
            j = (i + 1) % n
            self.cara([a[i], a[j], b[j], b[i]], col, mat)
        if tapas[1] and escala > 1e-4:
            self.cara(b, col, mat)
        if tapas[0]:
            self.cara(a[::-1], col, mat)

    def torno(self, perfil, n, col, mat="mob_pintura", estrias=0, hondo=0.0, liso=True, fase=0.0, c=(0, 0, 0), sy=1.0):
        """Superficie de revolución. perfil = [(r, z), ...] de abajo arriba."""
        lado = LADO.get(mat, 1.0)
        if estrias:
            n = max(n, estrias * 3)
        a = np.linspace(0, 2 * math.pi, n + 1) + math.radians(fase)
        rmax = max(r for r, _ in perfil)
        for (r0, z0), (r1, z1) in zip(perfil[:-1], perfil[1:]):
            if abs(r1 - r0) < 1e-9 and abs(z1 - z0) < 1e-9:
                continue
            d = unit((r1 - r0, z1 - z0))
            nr, nz = d[1], -d[0]
            m = np.ones(n + 1)
            if estrias and abs(z1 - z0) > 0.25:
                m = 1 - hondo * (np.cos(a * estrias) > 0.2)
            aa = a
            cs, sn = np.cos(aa), np.sin(aa) * sy
            if liso:
                P = np.concatenate([np.stack([r0 * m * cs, r0 * m * sn, np.full(n + 1, z0)], 1),
                                    np.stack([r1 * m * cs, r1 * m * sn, np.full(n + 1, z1)], 1)]) + np.asarray(c)
                N = np.stack([nr * cs, nr * np.sin(aa) / sy, np.full(n + 1, nz)], 1)
                N = np.concatenate([N, N])
                u = (aa - aa[0]) * max(rmax, 0.02) / lado
                UV = np.concatenate([np.stack([u, np.full(n + 1, -z0 / lado)], 1), np.stack([u, np.full(n + 1, -z1 / lado)], 1)])
                T = []
                for i in range(n):
                    T += [(i, i + 1, n + 2 + i), (i, n + 2 + i, n + 1 + i)]
                k = None
                if estrias and abs(z1 - z0) > 0.25:
                    k = np.concatenate([np.where(m < 1, 0.7, 1.0)] * 2)
                self.add(mat, P, N, UV, col, T, k)
            else:
                for i in range(n):
                    q = [(r0 * cs[i], r0 * sn[i], z0), (r0 * cs[i + 1], r0 * sn[i + 1], z0),
                         (r1 * cs[i + 1], r1 * sn[i + 1], z1), (r1 * cs[i], r1 * sn[i], z1)]
                    q = [tuple(np.add(p, c)) for p in q]
                    if r0 < 1e-6:
                        q = [q[0], q[2], q[3]]
                    elif r1 < 1e-6:
                        q = q[:3]
                    self.cara(q, col, mat)

    def tubo(self, pts, radios, n, col, mat="mob_pintura", tapas=True, plano=1.0):
        P = np.asarray(pts, float)
        m = len(P)
        r = np.full(m, radios, float) if np.ndim(radios) == 0 else np.asarray(radios, float)
        tg = np.zeros_like(P)
        tg[1:-1] = P[2:] - P[:-2]
        tg[0], tg[-1] = P[1] - P[0], P[-1] - P[-2]
        tg = unit(tg)
        ref = np.array((0, 0, 1.0)) if abs(tg[0, 2]) < 0.9 else np.array((1.0, 0, 0))
        u = unit(np.cross(ref, tg[0]))
        a = np.linspace(0, 2 * math.pi, n + 1)
        V, N, UV = [], [], []
        largo = 0.0
        lado = LADO.get(mat, 1.0)
        for i in range(m):
            u = unit(u - tg[i] * (u @ tg[i]))
            w = np.cross(tg[i], u)
            d = np.outer(np.cos(a), u) + np.outer(np.sin(a), w) * plano
            if i:
                largo += np.linalg.norm(P[i] - P[i - 1])
            V.append(P[i] + d * r[i])
            N.append(np.outer(np.cos(a), u) + np.outer(np.sin(a), w) / plano)
            UV.append(np.stack([a * r.max() / lado, np.full(n + 1, -largo / lado)], 1))
        V, N, UV = map(np.concatenate, (V, N, UV))
        T = []
        for i in range(m - 1):
            for j in range(n):
                p = i * (n + 1) + j
                q = p + n + 1
                T += [(p, p + 1, q + 1), (p, q + 1, q)]
        self.add(mat, V, N, UV, col, T)
        if tapas:
            for i, s in ((0, -1), (m - 1, 1)):
                if r[i] > 0.004:
                    anillo = V[i * (n + 1): i * (n + 1) + n]
                    self.cara(anillo if s > 0 else anillo[::-1], col, mat)

    def bola(self, c, r, col, mat="mob_pintura", n=10, m=6):
        rx, ry, rz_ = (r, r, r) if np.ndim(r) == 0 else r
        a = np.linspace(0, 2 * math.pi, n + 1)
        V, N, UV = [], [], []
        for i in range(m + 1):
            b = -math.pi / 2 + math.pi * i / m
            d = np.stack([np.cos(a) * math.cos(b), np.sin(a) * math.cos(b), np.full(n + 1, math.sin(b))], 1)
            V.append(d * (rx, ry, rz_) + np.asarray(c))
            N.append(d / (rx, ry, rz_))
            UV.append(np.stack([a * rx, -d[:, 2] * rz_], 1))
        T = []
        for i in range(m):
            for j in range(n):
                p = i * (n + 1) + j
                q = p + n + 1
                T += [(p, p + 1, q + 1), (p, q + 1, q)]
        self.add(mat, np.concatenate(V), np.concatenate(N), np.concatenate(UV), col, T)

    def placa(self, c, giro, w, h, uv, col_canto="#9a9a96", uv_tras=None, grosor=0.012, mat="mob_rotulo", col="#ffffff", tras="#8f9290"):
        """Chapa vertical que mira hacia `giro`; uv = recorte del atlas. Con uv_tras lleva letrero por las dos caras."""
        with self.en(c, giro):
            x, y, z = grosor / 2, w / 2, h / 2
            self.cara([(x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z)], col, mat, uv)
            if uv_tras is not None:
                self.cara([(-x, y, -z), (-x, -y, -z), (-x, -y, z), (-x, y, z)], col, mat, uv_tras)
            else:
                self.cara([(-x, y, -z), (-x, -y, -z), (-x, -y, z), (-x, y, z)], tras, "mob_metal" if mat != "mob_calca" else mat,
                          None if mat != "mob_calca" else uv)
            if mat != "mob_calca" and col_canto:
                for q in ([(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(-x, y, -z), (x, y, -z), (x, -y, -z), (-x, -y, -z)],
                          [(x, y, -z), (-x, y, -z), (-x, y, z), (x, y, z)], [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)]):
                    self.cara(q, col_canto, "mob_metal")

    def pegatina(self, c, giro, w, h, uv, mat="mob_rotulo"):
        with self.en(c, giro):
            self.cara([(0, -w / 2, -h / 2), (0, w / 2, -h / 2), (0, w / 2, h / 2), (0, -w / 2, h / 2)], "#ffffff", mat, uv)

    def triangulos(self):
        return sum(len(t) for g in self.g.values() for t in g[4])

    def datos(self):
        return {m: [np.concatenate(g[i]) for i in range(5)] for m, g in self.g.items()}

    def glb(self, ruta):
        bufs, vistas, accs, prims, mats = bytearray(), [], [], [], []

        def acc(a, tipo, comp, norm=False, minmax=False, objetivo=34962):
            while len(bufs) % 4:
                bufs.append(0)
            vistas.append({"buffer": 0, "byteOffset": len(bufs), "byteLength": a.nbytes, "target": objetivo})
            bufs.extend(a.tobytes())
            d = {"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
            if norm:
                d["normalized"] = True
            if minmax:
                d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
            accs.append(d)
            return len(accs) - 1

        for mat, (P, N, UV, C, T) in sorted(self.datos().items()):
            yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype("<f4")
            C4 = (np.column_stack([C, np.ones(len(C))]) * 65535 + 0.5).astype("<u2")
            at = {"POSITION": acc(yup(P), "VEC3", 5126, minmax=True), "NORMAL": acc(yup(N), "VEC3", 5126),
                  "TEXCOORD_0": acc(UV.astype("<f4"), "VEC2", 5126), "COLOR_0": acc(C4, "VEC4", 5123, True)}
            idx = acc(T.astype("<u4").reshape(-1), "SCALAR", 5125, objetivo=34963)
            prims.append({"attributes": at, "indices": idx, "material": len(mats)})
            mats.append({"name": mat})
        while len(bufs) % 4:
            bufs.append(0)
        nom = os.path.splitext(os.path.basename(ruta))[0]
        js = {"asset": {"version": "2.0", "generator": "mobiliario SF1980"}, "scene": 0, "scenes": [{"nodes": [0]}],
              "nodes": [{"mesh": 0, "name": nom}], "meshes": [{"name": nom, "primitives": prims}], "materials": mats,
              "buffers": [{"byteLength": len(bufs)}], "bufferViews": vistas, "accessors": accs}
        j = json.dumps(js, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        tmp = str(ruta) + ".tmp"
        with open(tmp, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(bufs)))
            f.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
            f.write(struct.pack("<II", len(bufs), 0x004E4942) + bytes(bufs))
        os.replace(tmp, ruta)
