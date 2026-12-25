"""Constructor de mallas en numpy y escritura de GLB (sin imágenes, Y arriba). Ejes locales: X adelante, Y izquierda, Z arriba; metros."""
import json
import math
import os
import struct

import numpy as np


def lin(c):
    """'#rrggbb' (sRGB) o terna lineal -> RGB lineal."""
    if not isinstance(c, str):
        return np.array(c, float)
    v = np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


class Malla:
    nivel = 0        # nivel de detalle con que se construye: en 1 y 2 sin biseles y con menos lados (quitar triángulos sueltos dejaba agujeros)

    def __init__(self):
        self.partes = {}                                    # ranura -> [(p (t,3,3), n (t,3,3), uv (t,3,2), col (t,3,3))]

    def crudo(self, ranura, p, n, uv, col):
        if len(p):
            self.partes.setdefault(ranura, []).append((np.asarray(p, np.float64), np.asarray(n, np.float64), np.asarray(uv, np.float64), np.asarray(col, np.float64)))

    def tris(self, ranura, p, col="#888888", n=None, uv=None, lado_uv=1.0):
        p = np.asarray(p, np.float64).reshape(-1, 3, 3)
        fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        l = np.linalg.norm(fn, axis=1)
        ok = l > 1e-7
        p, fn, l = p[ok], fn[ok] / l[ok, None], l[ok]
        n = np.repeat(fn[:, None], 3, 1) if n is None else np.asarray(n, np.float64).reshape(-1, 3, 3)[ok]
        if uv is None:                                      # proyección de caja en metros
            eje = np.abs(fn).argmax(1)
            ii = np.array([[1, 2], [0, 2], [0, 1]])[eje]
            uv = np.take_along_axis(p, np.repeat(ii[:, None], 3, 1), 2) / lado_uv
        else:
            uv = np.asarray(uv, np.float64).reshape(-1, 3, 2)[ok]
        c = np.broadcast_to(lin(col), (len(p), 3, 3))
        self.crudo(ranura, p, n, uv, c)

    def quad(self, ranura, q, col="#888888", uv=None, lado_uv=1.0):
        """q: 4 puntos en sentido antihorario visto desde fuera."""
        q = np.asarray(q, float)
        t = [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        u = None if uv is None else [[uv[0], uv[1], uv[2]], [uv[0], uv[2], uv[3]]]
        self.tris(ranura, t, col, uv=u, lado_uv=lado_uv)

    def convexo(self, ranura, caras, col, lado_uv=1.0):
        """caras: lista de polígonos; se orientan hacia fuera respecto al centro."""
        c = np.mean([v for f in caras for v in f], axis=0)
        t = []
        for f in caras:
            f = [np.asarray(v, float) for v in f]
            for i in range(1, len(f) - 1):
                a, b, d = f[0], f[i], f[i + 1]
                if np.dot(np.cross(b - a, d - a), (a + b + d) / 3 - c) < 0:
                    b, d = d, b
                t.append([a, b, d])
        self.tris(ranura, t, col, lado_uv=lado_uv)

    def caja(self, ranura, x0, x1, y0, y1, z0, z1, col, bisel=0.0, lado_uv=1.0):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        z0, z1 = sorted((z0, z1))
        lo, hi = (x0, y0, z0), (x1, y1, z1)
        if Malla.nivel:
            bisel = 0.0
            d = sorted((x1 - x0, y1 - y0, z1 - z0))
            if Malla.nivel > 1 and (d[2] < 0.3 or d[1] < 0.09):
                return
        b =min(bisel, 0.45 * min(x1 - x0, y1 - y0, z1 - z0))
        # punto de la esquina (i,j,k) que pertenece a la cara del eje e
        def v(s, e):
            return [(hi[a] if s[a] else lo[a]) + (0 if a == e else (-b if s[a] else b)) for a in range(3)]
        caras = []
        for e in range(3):
            o = [a for a in range(3) if a != e]
            for se in (0, 1):
                f = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    s = [0, 0, 0]
                    s[e], s[o[0]], s[o[1]] = se, i, j
                    f.append(v(s, e))
                caras.append(f)
        if b > 0:
            for e in range(3):                              # aristas biseladas, paralelas al eje e
                o = [a for a in range(3) if a != e]
                for i in (0, 1):
                    for j in (0, 1):
                        s0, s1 = [0, 0, 0], [0, 0, 0]
                        s0[o[0]] = s1[o[0]] = i
                        s0[o[1]] = s1[o[1]] = j
                        s1[e] = 1
                        caras.append([v(s0, o[0]), v(s1, o[0]), v(s1, o[1]), v(s0, o[1])])
            for i in (0, 1):
                for j in (0, 1):
                    for k in (0, 1):
                        caras.append([v((i, j, k), 0), v((i, j, k), 1), v((i, j, k), 2)])
        self.convexo(ranura, caras, col, lado_uv)

    def cil(self, ranura, p0, p1, r, col, n=8, r1=None, tapas=True):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        r1 = r if r1 is None else r1
        if Malla.nivel:
            if max(r, r1) < (0.012 if Malla.nivel == 1 else 0.02):
                return
            n = min(n, (8 if max(r, r1) > 0.08 else 4) if Malla.nivel == 1 else (6 if max(r, r1) > 0.08 else 3))
            tapas = tapas and max(r, r1) > 0.08
        d = p1 - p0
        d /= np.linalg.norm(d)
        a = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0])
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        an = np.linspace(0, 2 * math.pi, n + 1)
        dirs = np.outer(np.cos(an), a) + np.outer(np.sin(an), b)
        t, nn = [], []
        for i in range(n):
            q = [p0 + dirs[i] * r, p0 + dirs[i + 1] * r, p1 + dirs[i + 1] * r1, p1 + dirs[i] * r1]
            m = [dirs[i], dirs[i + 1], dirs[i + 1], dirs[i]]
            t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            nn += [[m[0], m[1], m[2]], [m[0], m[2], m[3]]]
        self.tris(ranura, t, col, n=nn)
        if tapas:
            for c, rr, s in ((p0, r, -1), (p1, r1, 1)):
                if rr > 1e-4:
                    tt = [[c, c + dirs[i] * rr, c + dirs[i + 1] * rr] if s > 0 else [c, c + dirs[i + 1] * rr, c + dirs[i] * rr] for i in range(n)]
                    self.tris(ranura, tt, col)

    def tubo(self, ranura, puntos, r, col, n=6):
        for a, b in zip(puntos[:-1], puntos[1:]):
            self.cil(ranura, a, b, r, col, n)

    def loft(self, ranura, anillos, col, suave=True, lado_uv=1.0, cerrar=True):
        """anillos: lista de polilíneas cerradas (N,3) de abajo arriba, antihorarias vistas desde arriba."""
        a = [np.asarray(r, float) for r in anillos]
        N = len(a[0])
        t, nn = [], []
        for k in range(len(a) - 1):
            lo, hi = a[k], a[k + 1]
            for i in range(N if cerrar else N - 1):
                j = (i + 1) % N
                t += [[lo[i], lo[j], hi[j]], [lo[i], hi[j], hi[i]]]
        self.tris(ranura, t, col, lado_uv=lado_uv)

    def abanico(self, ranura, anillo, col, arriba=True, lado_uv=1.0):
        a = np.asarray(anillo, float)
        c = a.mean(0)
        N = len(a)
        t = [[c, a[i], a[(i + 1) % N]] if arriba else [c, a[(i + 1) % N], a[i]] for i in range(N)]
        self.tris(ranura, t, col, lado_uv=lado_uv)

    def unir(self, otra, m=None):
        for r, l in otra.partes.items():
            for p, n, uv, c in l:
                if m is not None:
                    p = p @ m[:3, :3].T + m[:3, 3]
                    n = n @ m[:3, :3].T
                self.crudo(r, p, n, uv, c)
        return self

    def arrays(self):
        return {r: tuple(np.concatenate([x[i] for x in l]) for i in range(4)) for r, l in self.partes.items()}

    def n_tris(self):
        return sum(len(x[0]) for l in self.partes.values() for x in l)

    def guardar(self, fichero):
        """GLB con una primitiva por ranura."""
        binario, vistas, accs, prims, materiales = bytearray(), [], [], [], []

        def acc(a, tipo, comp, objetivo, minmax=False):
            while len(binario) % 4:
                binario.append(0)
            vistas.append({"buffer": 0, "byteOffset": len(binario), "byteLength": a.nbytes, "target": objetivo})
            binario.extend(a.tobytes())
            d = {"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
            if minmax:
                d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
            accs.append(d)
            return len(accs) - 1

        for r, (p, n, uv, c) in sorted(self.arrays().items()):
            p, n, uv, c = (v.reshape(-1, v.shape[-1]) for v in (p, n, uv, c))
            n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            yup = lambda v: np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])
            atr = np.column_stack([yup(p), yup(n), uv, np.clip(c, 0, 1), np.ones(len(p))]).astype(np.float32)
            clave = np.round(atr * 8192).astype(np.int64)
            _, ix, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True)
            atr = atr[ix]
            idx = inv.reshape(-1, 3).astype(np.uint32)
            tt = atr[idx, :3].astype(np.float64)
            ok = np.linalg.norm(np.cross(tt[:, 1] - tt[:, 0], tt[:, 2] - tt[:, 0]), axis=1) > 4e-9
            a = {"POSITION": acc(np.ascontiguousarray(atr[:, :3]), "VEC3", 5126, 34962, True), "NORMAL": acc(np.ascontiguousarray(atr[:, 3:6]), "VEC3", 5126, 34962),
                 "TEXCOORD_0": acc(np.ascontiguousarray(atr[:, 6:8]), "VEC2", 5126, 34962), "COLOR_0": acc(np.ascontiguousarray(atr[:, 8:12]), "VEC4", 5126, 34962)}
            prims.append({"attributes": a, "indices": acc(idx[ok].ravel(), "SCALAR", 5125, 34963), "material": len(materiales)})
            materiales.append({"name": r})
        while len(binario) % 4:
            binario.append(0)
        j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "meshes": [{"primitives": prims}], "materials": materiales,
             "accessors": accs, "bufferViews": vistas, "buffers": [{"byteLength": len(binario)}]}
        js = json.dumps(j, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        tmp = str(fichero) + ".tmp"
        with open(tmp, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(binario)))
            f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
            f.write(struct.pack("<II", len(binario), 0x004E4942) + bytes(binario))
        os.replace(tmp, fichero)
