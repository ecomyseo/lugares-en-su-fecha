"""Planta cenital y vista de cámara de lo construido, desde los GLB y sin Blender, para compararlo con las aéreas de la época.

    python -X utf8 tools/planta.py planta x0 x1 y0 y1 salida.png [px por metro=4]
    python -X utf8 tools/planta.py camara salida.png           (la cámara de la aérea oblicua de hacia 1976, BPL 6h440x90z)

Lee la copia congelada _monta/salida (nunca está a medias): nivel 1 de cada malla (o 0) con sus instancias, z-buffer,
color medio del material por el color de vértice y un sol fijo sin sombra arrojada. Metros locales, x este, y norte.
Las hojas de los árboles salen opacas (no se lee el recorte de la textura): la copa abulta algo más.
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from numba import njit
from PIL import Image

R = Path(__file__).resolve().parents[1]
SAL = R / '_monta' / 'salida'
TIPOS = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
ANCHO = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
NORMA = {'uint8': 255.0, 'uint16': 65535.0, 'int8': 127.0, 'int16': 32767.0}
# Cámara ajustada con cinco puntos (dos Harbor Towers, Custom House, agujas de Old North y St. Stephen's), error de 0 a 5 px
# sobre la foto a 2379 x 1568: x, y, z, rumbo, inclinación, alabeo (radianes) y focal en píxeles.
CAMARA = (-136.296, 276.437, 137.473, 2.989, -0.19, 0.05, 3790.345)
TAM = (2379, 1568)


def proyecta(P):
    """(x, y, z) del juego a (u, v) de la foto de 1976 y profundidad."""
    x, y, z, az, el, rl, f = CAMARA
    fw = np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)])
    rt = np.array([math.cos(az), -math.sin(az), 0.0])
    up = np.cross(rt, fw)
    rt, up = rt * math.cos(rl) + up * math.sin(rl), up * math.cos(rl) - rt * math.sin(rl)
    d = P - np.array([x, y, z])
    zc = d @ fw
    s = f / np.where(np.abs(zc) < 1e-6, 1e-6, zc)
    return TAM[0] / 2 + s * (d @ rt), TAM[1] / 2 - s * (d @ up), zc


def glb(f):
    b = f.read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    j, d = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i, norma=False):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        t, k = np.dtype(TIPOS[a['componentType']]), ANCHO[a['type']]
        paso = v.get('byteStride', t.itemsize * k)
        ini = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        crudo = np.frombuffer(d, np.uint8, paso * (a['count'] - 1) + t.itemsize * k, ini)
        q = crudo[np.arange(a['count'])[:, None] * paso + np.arange(t.itemsize * k)].copy().view(t).reshape(a['count'], k)
        return q / NORMA[t.name] if norma and t.kind != 'f' else q

    out = []
    for m in j['meshes']:
        for p in m['primitives']:
            at = p['attributes']
            v = acc(at['POSITION']).astype(float)
            c = acc(at['COLOR_0'], True)[:, :3].astype(float) if 'COLOR_0' in at else None
            ix = acc(p['indices']).ravel().astype(np.int64) if 'indices' in p else np.arange(len(v))
            mat = j['materials'][p['material']]['name'] if 'material' in p else ''
            out.append((np.stack([v[:, 0], -v[:, 2], v[:, 1]], -1), c, ix.reshape(-1, 3), mat))
    return out


@njit(cache=True)
def pinta(X, Y, Z, C, im, zb):
    h, w = zb.shape
    for i in range(X.shape[0]):
        x0, x1, x2 = X[i, 0], X[i, 1], X[i, 2]
        y0, y1, y2 = Y[i, 0], Y[i, 1], Y[i, 2]
        a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(a) < 1e-9:
            continue
        u0, u1 = max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1)
        v0, v1 = max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1)
        for v in range(v0, v1 + 1):
            for u in range(u0, u1 + 1):
                px, py = u + .5, v + .5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / a
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / a
                if l1 < 0 or l2 < 0 or l1 + l2 > 1:
                    continue
                z = Z[i, 0] + l1 * (Z[i, 1] - Z[i, 0]) + l2 * (Z[i, 2] - Z[i, 0])
                if z > zb[v, u]:
                    zb[v, u] = z
                    im[v, u, 0], im[v, u, 1], im[v, u, 2] = C[i, 0], C[i, 1], C[i, 2]


def color_base(carpeta, mats, comun, nombre, cache={}):
    k = (carpeta.name, nombre)
    if k not in cache:
        m = mats.get(nombre) or comun.get(nombre) or {}
        c = m.get('media') or m.get('color')
        if isinstance(c, str) and c.startswith('#'):
            c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        elif isinstance(c, str):
            f = carpeta / c
            f = f if f.exists() else SAL / 'comun' / c
            c = [.5, .5, .5]
            if f.exists():
                a = np.asarray(Image.open(f).convert('RGBA').resize((32, 32)), float) / 255
                p = a[..., 3:] + 1e-4
                c = list((a[..., :3] * p).sum((0, 1)) / p.sum((0, 1)))
        c = list(c)[:3] if isinstance(c, (list, tuple)) else [.5, .5, .5]
        if max(c) > 1.5:
            c = [v / 255 for v in c]
        t = m.get('tinte')
        if isinstance(t, (list, tuple)):
            c = [a * b for a, b in zip(c, t)]
        cache[k] = np.array(c[:3], float)
    return cache[k]


def lee_json(f):
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}


def pinta_todo(lienzo, W, H, caja=None):
    """lienzo(T) -> (U, V, cercanía, visible) de triángulos (n, 3, 3). caja = (x0, x1, y0, y1) para saltar lo de fuera."""
    im, zb = np.full((H, W, 3), .55), np.full((H, W), -1e12)
    sol = np.array([-.45, -.55, .70])
    comun = lee_json(SAL / 'comun' / 'materiales.json')
    for inst in sorted(SAL.glob('*/instancias.json')):
        carpeta = inst.parent
        if carpeta.name in ('cesped', 'comun'):
            continue
        d = lee_json(inst)
        mats = lee_json(carpeta / 'materiales.json')
        for malla, lista in d.get('instancias', {}).items():
            g = carpeta / f'{malla}_lod1.glb'
            g = g if g.exists() else carpeta / f'{malla}.glb'
            if not g.exists() or not lista:
                continue
            prims = None
            for q in lista:
                x, y, z = q[:3]
                gi, e = math.radians(q[3] if len(q) > 3 else 0), q[4] if len(q) > 4 else 1
                ex, ey, ez = e if isinstance(e, list) else (e, e, e)
                if prims is None:
                    prims = [p for p in glb(g) if len(p[0])]
                    lo = np.min([p[0].min(0) for p in prims], 0)
                    hi = np.max([p[0].max(0) for p in prims], 0)
                    rad = float(np.hypot(*np.maximum(np.abs(lo[:2]), np.abs(hi[:2]))))
                    cen, r2 = (lo[:2] + hi[:2]) / 2, float(np.hypot(*(hi[:2] - lo[:2])) / 2)
                co, se = math.cos(gi), math.sin(gi)
                if caja:
                    cx = x + cen[0] * co * ex - cen[1] * se * ey
                    cy = y + cen[0] * se * ex + cen[1] * co * ey
                    r = r2 * max(abs(ex), abs(ey))
                    if cx < caja[0] - r or cx > caja[1] + r or cy < caja[2] - r or cy > caja[3] + r:
                        continue
                for p, col, ix, mat in prims:
                    a = p * (ex, ey, ez)
                    a = np.stack([a[:, 0] * co - a[:, 1] * se + x, a[:, 0] * se + a[:, 1] * co + y, a[:, 2] + z], -1)
                    T = a[ix]
                    U, V, Z, vis = lienzo(T)
                    vis &= (U.max(1) >= 0) & (U.min(1) < W) & (V.max(1) >= 0) & (V.min(1) < H)
                    if not vis.any():
                        continue
                    T, U, V, Z, ix = T[vis], U[vis], V[vis], Z[vis], ix[vis]
                    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
                    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
                    n[n[:, 2] < 0] *= -1
                    luz = .50 + .65 * np.clip(n @ sol, 0, 1)
                    base = color_base(carpeta, mats, comun, mat)
                    C = np.broadcast_to(base, (len(T), 3)) if col is None or mat.startswith('arb_') or mat == 'c_ventana' else base * np.clip(col[ix].mean(1), 0, 1) ** (1 / 2.2)
                    pinta(np.ascontiguousarray(U), np.ascontiguousarray(V), np.ascontiguousarray(Z), C * luz[:, None], im, zb)
    return Image.fromarray((np.clip(im, 0, 1) ** .65 * 255).astype(np.uint8))


def planta(x0, x1, y0, y1, e=4.0):
    def lienzo(T):
        return (T[..., 0] - x0) * e, (y1 - T[..., 1]) * e, T[..., 2].copy(), np.ones(len(T), bool)
    return pinta_todo(lienzo, round((x1 - x0) * e), round((y1 - y0) * e), (x0, x1, y0, y1))


def camara():
    def lienzo(T):
        U, V, zc = proyecta(T)
        return U, V, 1.0 / np.where(np.abs(zc) < 1e-6, 1e-6, zc), (zc > 20).all(1)
    return pinta_todo(lienzo, *TAM)


if __name__ == '__main__':
    if sys.argv[1] == 'camara':
        camara().save(sys.argv[2])
    else:
        x0, x1, y0, y1 = map(float, sys.argv[2:6])
        planta(x0, x1, y0, y1, float(sys.argv[7]) if len(sys.argv) > 7 else 4).save(sys.argv[6])
