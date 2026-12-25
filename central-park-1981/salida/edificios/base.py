"""Primitivas de la pieza edificios: mallas, UV de atlas, muros con huecos, cubiertas, depósitos y GLB.
Coordenadas de obra (u, v): u hacia el norte de la cuadrícula (avenida arriba), v hacia el este (hacia la Quinta).
(v, u) es un sistema a derechas igual que (x, y)."""
import json
import struct
import sys
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "tools"))
sys.dont_write_bytecode = True
import geo  # noqa: E402

_r = np.radians(28.9)
EU = np.array([np.sin(_r), np.cos(_r)])
EV = np.array([np.cos(_r), -np.sin(_r)])
ARRIBA = np.array([0.0, 0.0, 1.0])


def xy(u, v):
    return u * EU + v * EV


def uv_de(p):
    p = np.asarray(p, float)
    return p @ EU, p @ EV


def _lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _media(nombre, filas):
    a = _lin(np.asarray(Image.open(AQUI / "tex" / nombre).convert("RGB"), float) / 255)
    n = a.shape[0] // filas
    return [a[i * n:(i + 1) * n].reshape(-1, 3).mean(0) for i in range(filas)]


M_MURO = _media("muro.png", 4)
M_PIEZAS = _media("piezas.png", 8)
LADRILLO, SILLAR, LISO, ALMOHADILLA = 0, 1, 2, 3
PIEDRA, COBRE, PIZARRA, AZOTEA, DUELAS, METAL, LONA, HORMIGON = range(8)


def tinte(slot, k, rgb):
    """Color sRGB 0..255 que se quiere ver -> color de vértice (lineal) sobre la franja k."""
    m = M_MURO[k] if slot == "ed_muro" else M_PIEZAS[k]
    return tuple(np.clip(_lin(np.asarray(rgb, float) / 255) / m, 0, 1))


BLANCO = (1.0, 1.0, 1.0)

# ------------------------------------------------------------------ mallas
MALLAS = {}
LOD = [0]


def malla(nombre):
    if nombre not in MALLAS:
        MALLAS[nombre] = defaultdict(lambda: ([], [], []))
    return MALLAS[nombre]


class M:
    """Destino actual de la geometría."""
    actual = None


def tri(slot, p, uv, col=BLANCO):
    P, U, C = M.actual[slot]
    P.extend(p)
    U.extend(uv)
    C.extend((col, col, col))


def quad(slot, p, uv, col=BLANCO, n=None):
    """Cuadrilátero; si se da n, se orienta para que su cara mire hacia allí."""
    if n is not None:
        c = np.cross(np.subtract(p[2], p[0]), np.subtract(p[3], p[1]))
        if c @ n < 0:
            p, uv = p[::-1], uv[::-1]
    tri(slot, (p[0], p[1], p[2]), (uv[0], uv[1], uv[2]), col)
    tri(slot, (p[0], p[2], p[3]), (uv[0], uv[2], uv[3]), col)


def v_muro(k, h):
    return (k * 512 + 510.5 - np.clip(h / 3.6, 0, 1) * 509) / 2048.0


def v_pz(k, f):
    return (k * 256 + 253 - np.clip(f, 0, 1) * 250) / 2048.0


# ventanas: celda (fila, columna); en la fila 3 las celdas son de 512 (4 columnas)
def uv_ven(fila, i):
    w = 512 if fila == 3 else 256
    u0, u1 = (i * w + 1.5) / 2048, ((i + 1) * w - 1.5) / 2048
    v0, v1 = (fila * 256 + 254.5) / 2048, (fila * 256 + 1.5) / 2048
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


class Muro:
    """Pared de A a B (contorno antihorario en xy): s a lo largo, z arriba, d hacia fuera."""

    def __init__(self, a, b):
        self.a = np.array([a[0], a[1], 0.0])
        d = np.array([b[0] - a[0], b[1] - a[1], 0.0])
        self.L = float(np.hypot(d[0], d[1]))
        self.t = d / max(self.L, 1e-6)
        self.n = np.array([self.t[1], -self.t[0], 0.0])

    def P(self, s, z, d=0.0):
        p = self.a + self.t * s + self.n * d
        p[2] = z
        return p

    def pano(self, k, s0, s1, z0, z1, col, d=0.0, zref=0.0):
        if s1 - s0 < 0.02 or z1 - z0 < 0.02:
            return
        z = z0
        while z < z1 - 1e-3:
            base = zref + np.floor((z - zref) / 3.6 + 1e-4) * 3.6
            zs = min(z1, base + 3.6)
            u0, u1 = s0 / 14.4, s1 / 14.4
            va, vb = v_muro(k, z - base), v_muro(k, zs - base)
            quad("ed_muro", [self.P(s0, z, d), self.P(s1, z, d), self.P(s1, zs, d), self.P(s0, zs, d)],
                 [(u0, va), (u1, va), (u1, vb), (u0, vb)], col)
            z = zs

    def pz(self, k, s0, s1, z0, z1, col, d=0.0):
        u0, u1 = s0 / 16, s1 / 16
        va, vb = v_pz(k, 0), v_pz(k, min(1, (z1 - z0) / 2))
        quad("ed_piezas", [self.P(s0, z0, d), self.P(s1, z0, d), self.P(s1, z1, d), self.P(s0, z1, d)],
             [(u0, va), (u1, va), (u1, vb), (u0, vb)], col)

    def caja(self, s0, s1, z0, z1, d0, d1, col, k=PIEDRA, caras="ftblr"):
        P = self.P
        u0, u1 = s0 / 16, s1 / 16
        va, vb = v_pz(k, 0.1), v_pz(k, 0.1 + min(0.8, max(z1 - z0, d1 - d0) / 2))
        q = [(u0, va), (u1, va), (u1, vb), (u0, vb)]
        if "f" in caras:
            quad("ed_piezas", [P(s0, z0, d1), P(s1, z0, d1), P(s1, z1, d1), P(s0, z1, d1)], q, col, self.n)
        if "t" in caras:
            quad("ed_piezas", [P(s0, z1, d0), P(s1, z1, d0), P(s1, z1, d1), P(s0, z1, d1)], q, col, ARRIBA)
        if "b" in caras:
            quad("ed_piezas", [P(s0, z0, d0), P(s1, z0, d0), P(s1, z0, d1), P(s0, z0, d1)], q, col, -ARRIBA)
        q2 = [(0.0, va), ((d1 - d0) / 16, va), ((d1 - d0) / 16, vb), (0.0, vb)]
        if "l" in caras:
            quad("ed_piezas", [P(s0, z0, d0), P(s0, z0, d1), P(s0, z1, d1), P(s0, z1, d0)], q2, col, -self.t)
        if "r" in caras:
            quad("ed_piezas", [P(s1, z0, d0), P(s1, z0, d1), P(s1, z1, d1), P(s1, z1, d0)], q2, col, self.t)

    def ventana(self, s0, s1, z0, z1, fila, i, col, k, jamba, zref, fondo=0.22, alfeizar=True, dintel=True):
        """LOD0: hueco hundido con derrames; el vidrio y la carpintería van en el atlas."""
        P = self.P
        va, vb = v_muro(k, z0 - zref), v_muro(k, min(z1 - zref, 3.6))
        q = [(0, va), (fondo / 14.4, va), (fondo / 14.4, vb), (0, vb)]
        quad("ed_muro", [P(s0, z0, 0), P(s0, z0, -fondo), P(s0, z1, -fondo), P(s0, z1, 0)], q, col, self.t)
        quad("ed_muro", [P(s1, z0, 0), P(s1, z0, -fondo), P(s1, z1, -fondo), P(s1, z1, 0)], q, col, -self.t)
        vp = [(0, v_pz(PIEDRA, 0.2)), ((s1 - s0) / 16, v_pz(PIEDRA, 0.2)), ((s1 - s0) / 16, v_pz(PIEDRA, 0.3)), (0, v_pz(PIEDRA, 0.3))]
        quad("ed_piezas", [P(s0, z1, 0), P(s1, z1, 0), P(s1, z1, -fondo), P(s0, z1, -fondo)], vp, jamba, -ARRIBA)
        quad("ed_ventana", [P(s0, z0, -fondo), P(s1, z0, -fondo), P(s1, z1, -fondo), P(s0, z1, -fondo)], uv_ven(fila, i))
        if alfeizar:
            self.caja(s0 - 0.08, s1 + 0.08, z0 - 0.11, z0, -fondo, 0.09, jamba, caras="ftb")
        else:
            quad("ed_piezas", [P(s0, z0, 0), P(s1, z0, 0), P(s1, z0, -fondo), P(s0, z0, -fondo)], vp, jamba, ARRIBA)
        if dintel:
            self.pz(PIEDRA, s0 - 0.1, s1 + 0.1, z1, z1 + 0.24, jamba, 0.025)

    def plana(self, s0, s1, z0, z1, fila, i, d=0.035):
        quad("ed_ventana", [self.P(s0, z0, d), self.P(s1, z0, d), self.P(s1, z1, d), self.P(s0, z1, d)], uv_ven(fila, i))

    def cornisa(self, z, vuelo, alto, col, s0=None, s1=None):
        """Cornisa escalonada de dos o tres cuerpos con dentículos en LOD0."""
        s0 = -vuelo * 0.6 if s0 is None else s0
        s1 = self.L + vuelo * 0.6 if s1 is None else s1
        if LOD[0] >= 1:
            self.caja(s0, s1, z, z + alto, 0, vuelo * 0.8, col, caras="ftb")
            return
        self.caja(s0 + vuelo * 0.4, s1 - vuelo * 0.4, z, z + alto * 0.35, 0, vuelo * 0.35, col, caras="fblr")
        self.caja(s0, s1, z + alto * 0.55, z + alto, 0, vuelo, col, caras="ftblr")
        self.caja(s0 + vuelo * 0.3, s1 - vuelo * 0.3, z + alto * 0.35, z + alto * 0.55, 0, vuelo * 0.55, col, caras="fb")
        if vuelo > 0.45:
            x = 0.1
            while x < self.L - 0.2:
                self.caja(x, x + 0.16, z + alto * 0.33, z + alto * 0.55, vuelo * 0.5, vuelo * 0.85, col, caras="fblr")
                x += 0.48


def orejas(p):
    idx = list(range(len(p)))
    out = []
    cruz = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guard = 0
    while len(idx) > 3 and guard < 600:
        guard += 1
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = p[i], p[j], p[l]
            if cruz(a, b, c) <= 1e-9:
                continue
            if any(cruz(a, b, p[q]) >= 0 and cruz(b, c, p[q]) >= 0 and cruz(c, a, p[q]) >= 0 for q in idx if q not in (i, j, l)):
                continue
            out.append((i, j, l))
            idx.pop(k)
            break
        else:
            idx.pop(0)
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


def area2(p):
    x, y = p[:, 0], p[:, 1]
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def limpia(p, tol=0.35):
    p = list(np.asarray(p, float))
    if len(p) > 1 and np.allclose(p[0], p[-1]):
        p = p[:-1]
    while len(p) > 4:
        d = []
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            base = np.hypot(*(c - a)) + 1e-9
            d.append(abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / base)
        k = int(np.argmin(d))
        if d[k] > tol:
            break
        p.pop(k)
    p = np.array(p)
    return p if area2(p) > 0 else p[::-1]


def plano(p, z, k=AZOTEA, col=BLANCO, slot="ed_piezas"):
    """Tapa horizontal de un polígono xy."""
    lo, t = p.min(0), np.ptp(p, axis=0) + 1e-6
    for tr in orejas(p):
        tri(slot, [np.array((p[i][0], p[i][1], z)) for i in tr],
            [(float(p[i][0] - lo[0]) / 16, v_pz(k, (p[i][1] - lo[1]) / t[1])) for i in tr], col)


def rect(u0, u1, v0, v1):
    """Rectángulo en coordenadas de obra -> polígono xy antihorario."""
    return np.array([xy(u0, v0), xy(u0, v1), xy(u1, v1), xy(u1, v0)])


def ngono(c, r, n, giro=0.0):
    a = giro + np.arange(n) * 2 * np.pi / n
    return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def faldon(p, q, z0, z1, k, col):
    """Superficie entre dos contornos con el mismo número de vértices (mansardas, pirámides, conos)."""
    s = 0.0
    for i in range(len(p)):
        j = (i + 1) % len(p)
        L = float(np.linalg.norm(p[j] - p[i]))
        a, b = np.array((*p[i], z0)), np.array((*p[j], z0))
        c, d = np.array((*q[j], z1)), np.array((*q[i], z1))
        largo = float(np.linalg.norm((c + d) / 2 - (a + b) / 2))
        nf = max(1, int(np.ceil(largo / 2.0)))
        n = np.array((*((p[j] - p[i])[::-1] * (1, -1)), 0.0))
        n = n / (np.linalg.norm(n) + 1e-9) + ARRIBA * 0.4
        for h in range(nf):
            f0, f1 = h / nf, (h + 1) / nf
            vv = v_pz(k, min(1.0, largo / nf / 2))
            pts = [a + (d - a) * f0, b + (c - b) * f0, b + (c - b) * f1, a + (d - a) * f1]
            uv = [(s / 16, v_pz(k, 0)), ((s + L) / 16, v_pz(k, 0)), ((s + L) / 16, vv), (s / 16, vv)]
            if np.linalg.norm(pts[2] - pts[3]) < 1e-3:
                if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), n) < 0:
                    tri("ed_piezas", (pts[1], pts[0], pts[2]), (uv[1], uv[0], uv[2]), col)
                else:
                    tri("ed_piezas", pts[:3], uv[:3], col)
            else:
                quad("ed_piezas", pts, uv, col, n)
        s += L


def encoge(p, d):
    """Desplaza hacia dentro (d > 0) un contorno antihorario."""
    n = len(p)
    out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        e1, e2 = b - a, c - b
        e1 = e1 / (np.linalg.norm(e1) + 1e-9)
        e2 = e2 / (np.linalg.norm(e2) + 1e-9)
        n1, n2 = np.array((-e1[1], e1[0])), np.array((-e2[1], e2[0]))
        k = 1 + float(n1 @ n2)
        out.append(b + (n1 + n2) / max(k, 0.35) * d)
    return np.array(out)


def cono(c, r, z0, z1, n, k, col, r1=0.0, giro=None):
    g = np.pi / n if giro is None else giro
    faldon(ngono(c, r, n, g), ngono(c, max(r1, 0.001), n, g), z0, z1, k, col)
    if r1 > 0.05:
        plano(ngono(c, r1, n, g), z1, k, col)


def poste(c, z0, z1, r, col, k=METAL, n=4):
    faldon(ngono(c, r, n, np.pi / 4), ngono(c, r * 0.9, n, np.pi / 4), z0, z1, k, col)


def deposito(c, z, rng):
    """Depósito de madera sobre patas con tejado cónico: la firma de las azoteas de 1981."""
    r = float(rng.uniform(1.7, 2.3))
    alto = r * 1.9
    hp = float(rng.uniform(2.0, 3.8))
    madera = tinte("ed_piezas", DUELAS, (105 + rng.integers(25), 82 + rng.integers(15), 62))
    if LOD[0] == 0:
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            poste((c[0] + dx * r * 0.65, c[1] + dy * r * 0.65), z, z + hp, 0.14, tinte("ed_piezas", METAL, (40, 36, 34)))
    else:
        poste(c, z, z + hp, r * 0.8, tinte("ed_piezas", METAL, (50, 45, 42)))
    n = 10 if LOD[0] == 0 else 6
    faldon(ngono(c, r, n), ngono(c, r * 0.97, n), z + hp, z + hp + alto, DUELAS, madera)
    cono(c, r * 1.08, z + hp + alto, z + hp + alto + r * 0.75, n, PIZARRA, tinte("ed_piezas", PIZARRA, (70, 62, 55)), giro=0.0)


# ------------------------------------------------------------------ GLB
def glb(ruta, partes, origen):
    bin_, vistas, accs, prims, mats = bytearray(), [], [], [], []

    def acc(a, tipo):
        vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": a.nbytes, "target": 34962})
        bin_.extend(a.tobytes())
        d = {"bufferView": len(vistas) - 1, "componentType": 5126, "count": len(a), "type": tipo}
        if tipo == "VEC3":
            d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accs.append(d)
        return len(accs) - 1

    total = 0
    for mat, (P, U, C) in partes.items():
        if not P:
            continue
        p = np.array(P, np.float64) - np.array(origen)
        p = np.column_stack([p[:, 0], p[:, 2], -p[:, 1]]).astype(np.float32)
        t = p.reshape(-1, 3, 3).astype(np.float64)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        largo = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.where(largo > 1e-9, n / np.maximum(largo, 1e-9), (0, 1, 0))
        n = np.repeat(n, 3, axis=0).astype(np.float32)
        col = np.column_stack([np.array(C, np.float32), np.ones(len(C), np.float32)]).astype(np.float32)
        mats.append({"name": mat, "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.85}})
        # vértices compartidos: la cuarta parte de disco y memoria
        junto = np.hstack([p, n, np.array(U, np.float32), col])
        junto, ind = np.unique(junto, axis=0, return_inverse=True)
        attrs = {"POSITION": acc(np.ascontiguousarray(junto[:, :3]), "VEC3"), "NORMAL": acc(np.ascontiguousarray(junto[:, 3:6]), "VEC3"),
                 "TEXCOORD_0": acc(np.ascontiguousarray(junto[:, 6:8]), "VEC2"), "COLOR_0": acc(np.ascontiguousarray(junto[:, 8:]), "VEC4")}
        ind = ind.astype(np.uint32).ravel()
        vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": ind.nbytes, "target": 34963})
        bin_.extend(ind.tobytes())
        accs.append({"bufferView": len(vistas) - 1, "componentType": 5125, "count": len(ind), "type": "SCALAR"})
        prims.append({"attributes": attrs, "indices": len(accs) - 1, "material": len(mats) - 1})
        total += len(P) // 3
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": ruta.stem}],
         "meshes": [{"name": ruta.stem, "primitives": prims}], "materials": mats, "accessors": accs, "bufferViews": vistas,
         "buffers": [{"byteLength": len(bin_)}]}
    s = json.dumps(j).encode()
    s += b" " * (-len(s) % 4)
    ruta.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(s) + len(bin_)) + struct.pack("<II", len(s), 0x4E4F534A) + s
                     + struct.pack("<II", len(bin_), 0x004E4942) + bytes(bin_))
    return total


def azar(clave):
    return np.random.default_rng(zlib.crc32(str(clave).encode()))
