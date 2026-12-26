"""Dice qué malla corta el paso a pie en un sitio: rehace ahí el suelo andable igual que la fábrica (piezas/colision.mjs) y apunta quién tapa cada casilla.

    python -X utf8 por_que_no_se_pasa.py <proyecto> x0 x1 y0 y1 [x y del que se parte]

Lee salida/*/instancias.json y web/zona.json (fabrica.suelo, fabrica.troncos). Pinta un mapa: # suelo al que se llega, . suelo al que no se llega,
espacio sin suelo, y una letra donde algo sólido lo tapa (la leyenda dice qué malla es y cuántas casillas quita).
"""
import json
import math
import struct
import sys
from collections import Counter, deque
from pathlib import Path

import numpy as np

PASO, ESCALON, CABEZA = .25, .42, 1.7
TIPOS = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
ANCHO = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def glb(f):
    """Lista de (triángulos [n, 3, 3] en ejes del juego, material)."""
    b = Path(f).read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    j, d = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        t, k = np.dtype(TIPOS[a['componentType']]), ANCHO[a['type']]
        paso, ini = v.get('byteStride', t.itemsize * k), v.get('byteOffset', 0) + a.get('byteOffset', 0)
        crudo = np.frombuffer(d, np.uint8, paso * (a['count'] - 1) + t.itemsize * k, ini)
        return crudo[np.arange(a['count'])[:, None] * paso + np.arange(t.itemsize * k)].copy().view(t).reshape(a['count'], k)

    sal = []
    for nodo in j.get('nodes', []):
        if 'mesh' not in nodo:
            continue
        for p in j['meshes'][nodo['mesh']]['primitives']:
            v = acc(p['attributes']['POSITION']).astype(float) * np.array(nodo.get('scale', [1, 1, 1])) + np.array(nodo.get('translation', [0, 0, 0]))
            ix = acc(p['indices']).ravel().astype(np.int64) if 'indices' in p else np.arange(len(v))
            sal.append((np.stack([v[:, 0], -v[:, 2], v[:, 1]], -1)[ix.reshape(-1, 3)], j['materials'][p['material']]['name'] if 'material' in p else ''))
    return sal


def casa(patrones, clave):
    return any(clave.startswith(p.rstrip('*')) for p in patrones or [])


def main():
    R = Path(sys.argv[1])
    x0, x1, y0, y1 = map(float, sys.argv[2:6])
    z = json.loads((R / 'web/zona.json').read_text(encoding='utf-8'))
    F = z['fabrica']
    nx, ny = round((x1 - x0) / PASO), round((y1 - y0) / PASO)
    pisos = [[[] for _ in range(nx)] for _ in range(ny)]
    solidos, troncos = [], F.get('troncos', {})
    for inst in sorted((R / 'salida').glob('*/instancias.json')):
        pieza, d = inst.parent.name, json.loads(inst.read_text(encoding='utf-8'))
        fm = inst.parent / 'materiales.json'
        mats = json.loads(fm.read_text(encoding='utf-8')) if fm.exists() else {}
        for malla, lista in d.get('instancias', {}).items():
            clave, g = f'{pieza}/{malla}', inst.parent / f'{malla}.glb'
            info = d.get('mallas', {}).get(malla, {})
            suelo, tronco = casa(F.get('suelo'), clave), casa(troncos.get('mallas'), clave)
            if not g.exists() or casa(F.get('fuera'), clave) or not (suelo or tronco or info.get('colision', 'ninguna') != 'ninguna'):
                continue
            if tronco and not suelo:
                for q in lista:
                    e = q[4] if len(q) > 4 else 1
                    if x0 - 1 < q[0] < x1 + 1 and y0 - 1 < q[1] < y1 + 1:
                        solidos.append((clave, None, (q[0], q[1], troncos.get('radio', .3) * e, q[2])))
                continue
            T0 = [(t, m) for t, m in glb(g) if mats.get(m, {}).get('tipo') != 'agua']
            if not T0:
                continue
            for q in lista:
                gi, e = math.radians(q[3] if len(q) > 3 else 0), q[4] if len(q) > 4 else 1
                co, se = math.cos(gi) * e, math.sin(gi) * e
                for t, _ in T0:
                    w = np.stack([t[..., 0] * co - t[..., 1] * se + q[0], t[..., 0] * se + t[..., 1] * co + q[1], t[..., 2] * e + q[2]], -1)
                    ok = (w[..., 0].max(1) > x0) & (w[..., 0].min(1) < x1) & (w[..., 1].max(1) > y0) & (w[..., 1].min(1) < y1)
                    w = w[ok]
                    if not len(w):
                        continue
                    n = np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0])
                    llano = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-12) > .7
                    if suelo:
                        for a, b, c in w[llano]:
                            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
                            if abs(den) < 1e-9:
                                continue
                            for v in range(max(0, math.ceil((min(a[1], b[1], c[1]) - y0) / PASO - .5)), min(ny - 1, math.floor((max(a[1], b[1], c[1]) - y0) / PASO - .5)) + 1):
                                for u in range(max(0, math.ceil((min(a[0], b[0], c[0]) - x0) / PASO - .5)), min(nx - 1, math.floor((max(a[0], b[0], c[0]) - x0) / PASO - .5)) + 1):
                                    px, py = x0 + (u + .5) * PASO, y0 + (v + .5) * PASO
                                    l1 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den
                                    l2 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den
                                    if l1 >= -1e-4 and l2 >= -1e-4 and l1 + l2 <= 1.0001:
                                        pisos[v][u].append(l1 * a[2] + l2 * b[2] + (1 - l1 - l2) * c[2])
                        w = w[~llano]
                    if len(w):
                        solidos.append((clave + (' (canto)' if suelo else ''), w, None))
    for v in range(ny):
        for u in range(nx):
            sal = []
            for h in sorted(pisos[v][u], reverse=True):
                if not sal or sal[-1] - h > ESCALON:
                    sal.append(h)
            pisos[v][u] = [h for k, h in enumerate(sal) if k == 0 or sal[k - 1] - h > CABEZA]
    quita, letra = Counter(), {}
    marca = np.full((ny, nx), ' ', '<U1')

    def tapar(P, clave):
        u, v = np.floor((P[:, 0] - x0) / PASO).astype(int), np.floor((P[:, 1] - y0) / PASO).astype(int)
        ok = (u >= 0) & (v >= 0) & (u < nx) & (v < ny)
        for a, b, h in zip(u[ok], v[ok], P[ok, 2]):
            l = pisos[b][a]
            for k in range(len(l) - 1, -1, -1):
                if l[k] + ESCALON < h < l[k] + CABEZA:
                    l.pop(k)
                    quita[clave] += 1
                    letra.setdefault(clave, 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'[len(letra) % 52])
                    marca[b, a] = letra[clave]

    for clave, w, c in solidos:
        if c:
            g = np.stack(np.meshgrid(np.arange(-c[2], c[2] + .01, .1), np.arange(-c[2], c[2] + .01, .1)), -1).reshape(-1, 2)
            g = g[(g ** 2).sum(1) <= c[2] ** 2]
            for h in np.arange(0, 1.51, .3):
                tapar(np.c_[g + c[:2], np.full(len(g), c[3] + h)], clave)
            continue
        for a, b, d in w:
            n = min(400, math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(d - a), np.linalg.norm(d - b)) / .1) or 1)
            i, k = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
            s = (i + k <= n).ravel()
            i, k = i.ravel()[s, None] / n, k.ravel()[s, None] / n
            tapar(a + i * (b - a) + k * (d - a), clave)
    vale = lambda v, u, h: 0 <= v < ny and 0 <= u < nx and any(abs(w - h) <= ESCALON for w in pisos[v][u])
    m = [[[h for h in pisos[v][u] if all(vale(v + a, u + b, h) or not (0 <= v + a < ny and 0 <= u + b < nx) for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)))] for u in range(nx)] for v in range(ny)]
    ini = tuple(map(float, sys.argv[6:8])) if len(sys.argv) > 7 else z['inicio'][:2]
    libres = [(math.hypot(x0 + (u + .5) * PASO - ini[0], y0 + (v + .5) * PASO - ini[1]), v, u) for v in range(ny) for u in range(nx) if m[v][u]]
    if not libres:
        print('aquí no queda ningún suelo libre')
    visto = set()
    if libres:
        _, v, u = min(libres)
        cola = deque([(v, u, 0)])
        visto.add((v, u, 0))
        print('parte de', round(x0 + (u + .5) * PASO, 2), round(y0 + (v + .5) * PASO, 2), 'cota', round(m[v][u][0], 2))
        while cola:
            v, u, k = cola.popleft()
            for a, b in ((v, u + 1), (v, u - 1), (v + 1, u), (v - 1, u)):
                if 0 <= a < ny and 0 <= b < nx:
                    for r, h in enumerate(m[a][b]):
                        if (a, b, r) not in visto and abs(h - m[v][u][k]) <= ESCALON:
                            visto.add((a, b, r))
                            cola.append((a, b, r))
    llega = {(v, u) for v, u, _ in visto}
    for v in range(ny - 1, -1, -1 if ny <= 130 else -2):
        fila = ''.join('#' if (v, u) in llega else '.' if m[v][u] else marca[v, u] if marca[v, u] != ' ' else ',' if pisos[v][u] else ' ' for u in range(0, nx, 1 if nx <= 200 else 2))
        print('%7.1f %s' % (y0 + (v + .5) * PASO, fila))
    print('        x desde', x0, 'cada', PASO if nx <= 200 else 2 * PASO, 'm')
    for c, n in quita.most_common(20):
        print(letra[c], c, n, 'casillas')


if __name__ == '__main__':
    main()
