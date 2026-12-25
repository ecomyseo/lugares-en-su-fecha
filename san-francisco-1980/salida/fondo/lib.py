"""Constructor de mallas y escritor GLB de la pieza «fondo» (numpy; mismo formato que pide CONTRATO.md)."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
import geo  # noqa: E402,F401

sys.path.append("D:/dev/san-francisco-1980/salida/suelo/_lib")   # shapely (la instaló «suelo»; solo se lee)

AQUI = Path(__file__).parent
ARRIBA = np.array([0., 0., 1.])


def lin(r, g, b):
    c = np.array([r, g, b], float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


BLANCO = np.ones(3)


class Malla:
    def __init__(self):
        self.p = {}

    def tri(self, mat, a, b, c, ua=(0, 0), ub=(0, 0), uc=(0, 0), col=BLANCO, cols=None):
        l = self.p.setdefault(mat, [[], [], []])
        l[0] += (a, b, c)
        l[1] += (ua, ub, uc)
        l[2] += cols if cols is not None else (col, col, col)

    def quad(self, mat, a, b, c, d, uv=None, col=BLANCO, cols=None):
        """a b c d en sentido antihorario visto desde fuera."""
        uv = uv or ((0, 0), (1, 0), (1, -1), (0, -1))
        k = cols if cols is not None else (col, col, col, col)
        self.tri(mat, a, b, c, uv[0], uv[1], uv[2], cols=(k[0], k[1], k[2]))
        self.tri(mat, a, c, d, uv[0], uv[2], uv[3], cols=(k[0], k[2], k[3]))

    def caja(self, mat, c, ejx, sx, sy, z0, z1, col=BLANCO, suelo=False, lado=3.0):
        """Prisma rectangular: centro en planta c, eje ejx (unitario), largos sx, sy."""
        ex = np.array([ejx[0], ejx[1]]) * sx / 2
        ey = np.array([-ejx[1], ejx[0]]) * sy / 2
        q = [c - ex - ey, c + ex - ey, c + ex + ey, c - ex + ey]
        for i in range(4):
            A, B = q[i], q[(i + 1) % 4]
            L = float(np.hypot(*(B - A)))
            self.quad(mat, P(A, z0), P(B, z0), P(B, z1), P(A, z1), ((0, -z0 / lado), (L / lado, -z0 / lado), (L / lado, -z1 / lado), (0, -z1 / lado)), col)
        self.quad(mat, P(q[0], z1), P(q[1], z1), P(q[2], z1), P(q[3], z1), ((0, 0), (sx / lado, 0), (sx / lado, sy / lado), (0, sy / lado)), col)
        if suelo:
            self.quad(mat, P(q[3], z0), P(q[2], z0), P(q[1], z0), P(q[0], z0), col=col)

    def palo(self, mat, a, b, ancho, col=BLANCO):
        """Barra de sección cuadrada entre dos puntos 3D (sin tapas)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        d /= np.linalg.norm(d)
        u = np.cross(d, ARRIBA if abs(d[2]) < .9 else np.array([1., 0, 0]))
        u *= ancho / 2 / np.linalg.norm(u)
        v = np.cross(d, u)
        q = [u + v, -u + v, -u - v, u - v]
        for i in range(4):
            self.quad(mat, a + q[i], a + q[(i + 1) % 4], b + q[(i + 1) % 4], b + q[i], col=col)

    def techo(self, mat, poli, z, col=BLANCO, lado=4.0):
        for i, j, k in orejas(poli):
            self.tri(mat, P(poli[i], z), P(poli[j], z), P(poli[k], z), poli[i] / lado, poli[j] / lado, poli[k] / lado, col=col)

    def triangulos(self):
        return sum(len(v[0]) // 3 for v in self.p.values())

    def glb(self, fichero):
        bufs, vistas, acc, prims, mats = [], [], [], [], []
        off = 0

        def mete(a, tipo, extra=None):
            nonlocal off
            b = a.tobytes()
            vistas.append({"buffer": 0, "byteOffset": off, "byteLength": len(b), "target": 34962})
            x = {"bufferView": len(vistas) - 1, "componentType": 5126, "count": len(a), "type": tipo}
            x.update(extra or {})
            acc.append(x)
            bufs.append(b)
            off += len(b)
            return len(acc) - 1

        def indices(a):
            nonlocal off
            b = a.astype(np.uint32).tobytes()
            vistas.append({"buffer": 0, "byteOffset": off, "byteLength": len(b), "target": 34963})
            acc.append({"bufferView": len(vistas) - 1, "componentType": 5125, "count": len(a), "type": "SCALAR"})
            bufs.append(b)
            off += len(b)
            return len(acc) - 1

        for mat, (pos, uv, col) in self.p.items():
            p = np.asarray(pos, np.float64)
            t = p.reshape(-1, 3, 3)
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            ln = np.linalg.norm(n, axis=1)
            ok = np.repeat(ln > 8e-4, 3)
            n = (n / np.maximum(ln, 1e-12)[:, None]).repeat(3, 0)[ok]
            p, u, c = p[ok], np.asarray(uv, np.float64)[ok], np.asarray(col, np.float32)[ok]
            if not len(p):
                continue
            # UV cerca del origen (la GPU guarda poca precisión): se resta la parte entera por triángulo
            u = (u.reshape(-1, 3, 2) - np.floor(u.reshape(-1, 3, 2).min(1))[:, None, :]).reshape(-1, 2)
            y = np.column_stack([p[:, 0], p[:, 2], -p[:, 1]]).astype(np.float32)
            nn = np.column_stack([n[:, 0], n[:, 2], -n[:, 1]]).astype(np.float32)
            junto = np.hstack([y, nn, u.astype(np.float32), c]).astype(np.float32)
            unico, ind = np.unique(junto, axis=0, return_inverse=True)
            y, nn, u, c = (np.ascontiguousarray(q) for q in (unico[:, :3], unico[:, 3:6], unico[:, 6:8], unico[:, 8:]))
            mats.append({"name": mat, "pbrMetallicRoughness": {}})
            prims.append({"attributes": {"POSITION": mete(y, "VEC3", {"min": y.min(0).tolist(), "max": y.max(0).tolist()}),
                                         "NORMAL": mete(nn, "VEC3"), "TEXCOORD_0": mete(u.astype(np.float32), "VEC2"),
                                         "COLOR_0": mete(c, "VEC3")}, "indices": indices(ind.ravel()), "material": len(mats) - 1})
        j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": fichero.stem}],
             "meshes": [{"primitives": prims}], "materials": mats, "accessors": acc, "bufferViews": vistas, "buffers": [{"byteLength": off}]}
        js = json.dumps(j).encode()
        js += b" " * (-len(js) % 4)
        tmp = fichero.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + off))
            f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
            f.write(struct.pack("<II", off, 0x004E4942))
            for b in bufs:
                f.write(b)
        tmp.replace(fichero)


def P(xy, z):
    return np.array([xy[0], xy[1], z], float)


def antihorario(a):
    return a if geo.area(a) > 0 else a[::-1]


def limpia(a, tol=.3):
    """Anillo sin punto repetido, simplificado y antihorario."""
    from shapely.geometry import Polygon
    q = Polygon(a).buffer(0)
    if q.geom_type != "Polygon":
        q = max(q.geoms, key=lambda g: g.area)
    q = q.simplify(tol)
    r = np.array(q.exterior.coords)[:-1]
    return antihorario(r)


def orejas(a):
    """Triangulación por recorte de orejas de un polígono simple antihorario."""
    idx = list(range(len(a)))
    out = []

    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])

    vueltas = 0
    while len(idx) > 3 and vueltas < 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            A, B, C = a[i], a[j], a[l]
            if cr(A, B, C) <= 1e-9:
                continue
            if any(cr(A, B, a[m]) >= -1e-9 and cr(B, C, a[m]) >= -1e-9 and cr(C, A, a[m]) >= -1e-9 for m in idx if m not in (i, j, l)):
                continue
            out.append((i, j, l))
            idx.pop(k)
            vueltas = 0
            break
        else:
            vueltas += 1
            idx.pop(0) if vueltas >= 2 else None
    if len(idx) == 3:
        out.append(tuple(idx))
    return out
