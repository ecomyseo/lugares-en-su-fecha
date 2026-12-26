"""Planta cenital de lo construido al lado de la ortofoto del 23/01/1995, a la misma escala y con la misma rejilla de 50 m.

    python -X utf8 tools/planta.py todo                      pinta el parque entero (2 px/m) y lo guarda en datos/revision/planta.npz
    python -X utf8 tools/planta.py lamina x0 x1 y0 y1 salida.png [px/m=4]      juego | aérea | diferencias
    python -X utf8 tools/planta.py cuadros                   mide cada cuadro de 50 m y pone al día datos/revision/cuadros.json

La aérea es infrarroja en falso color (la vegetación viva sale roja). Las diferencias comparan verde contra firme/agua:
rojo = el juego tiene verde y la aérea no; azul = la aérea tiene verde y el juego no.
"""
import json
import math
import struct
import sys
from pathlib import Path

import cv2
import numpy as np
from numba import njit

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
from lamina import base as aerea  # noqa: E402
import copa  # noqa: E402

REV = R / 'datos/revision'
D = np.load(R / 'datos/suelo/tipos.npz')
X0, Y1 = float(D['x0']), float(D['y1'])
Y0, X1 = Y1 - D['t'].shape[0] * float(D['res']), X0 + D['t'].shape[1] * float(D['res'])
E = 2.0
TIPOS = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
ANCHO = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
SOL = np.array([-.69, -.35, .63])


def glb(f):
    """(vértices en ejes del juego, color por vértice o None, triángulos, material) de cada primitiva."""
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
        return q / float(np.iinfo(t).max) if norma and t.kind != 'f' else q

    sal = []
    for m in j['meshes']:
        for p in m['primitives']:
            at = p['attributes']
            v = acc(at['POSITION']).astype(float)
            c = acc(at['COLOR_0'], True)[:, :3].astype(float) if 'COLOR_0' in at else None
            ix = acc(p['indices']).ravel().astype(np.int64) if 'indices' in p else np.arange(len(v))
            sal.append((np.stack([v[:, 0], -v[:, 2], v[:, 1]], -1), c, ix.reshape(-1, 3), j['materials'][p['material']]['name'] if 'material' in p else ''))
    return sal


@njit(cache=True)
def pinta(X, Y, Z, C, k, im, zb, cl):
    h, w = zb.shape
    for i in range(X.shape[0]):
        x0, x1, x2 = X[i]
        y0, y1, y2 = Y[i]
        a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(a) < 1e-9:
            continue
        for v in range(max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1) + 1):
            for u in range(max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1) + 1):
                px, py = u + .5, v + .5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / a
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / a
                if l1 < 0 or l2 < 0 or l1 + l2 > 1:
                    continue
                z = Z[i, 0] + l1 * (Z[i, 1] - Z[i, 0]) + l2 * (Z[i, 2] - Z[i, 0])
                if z > zb[v, u]:
                    zb[v, u] = z
                    cl[v, u] = k
                    im[v, u, 0], im[v, u, 1], im[v, u, 2] = C[i]


def color(pieza, mats, comun, nombre, guardado={}):
    if (pieza, nombre) in guardado:
        return guardado[pieza, nombre]
    m = mats.get(nombre) or comun.get(nombre) or {}
    c = m.get('media') or m.get('color')
    if isinstance(c, str) and c.startswith('#'):
        c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    elif isinstance(c, str):
        f = next((q for q in (R / 'salida' / pieza / c, R / 'salida/comun' / c, R / 'salida' / c) if q.exists()), None)
        c = [.5, .5, .5]
        if f:
            a = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
            a = cv2.resize(a, (32, 32), interpolation=cv2.INTER_AREA).astype(float) / 255
            a = a if a.ndim == 3 else np.repeat(a[..., None], 3, 2)
            p = a[..., 3:] + 1e-4 if a.shape[2] == 4 else np.ones((32, 32, 1))
            c = list(((a[..., :3] * p).sum((0, 1)) / p.sum((0, 1)))[::-1])
    c = list(c)[:3] if isinstance(c, (list, tuple)) else [.5, .5, .5]
    c = [v / 255 for v in c] if max(c) > 1.5 else c
    t = m.get('tinte')
    c = [a * b for a, b in zip(c, t)] if isinstance(t, (list, tuple)) else c
    guardado[pieza, nombre] = np.array(c, float)
    return guardado[pieza, nombre]


def todo():
    """Color (sRGB aproximado) y clase por píxel: 0 nada, 1 suelo verde, 2 suelo firme, 3 copa o mata, 4 agua, 5 obra."""
    W, H = round((X1 - X0) * E), round((Y1 - Y0) * E)
    im, zb, cl = np.full((H, W, 3), .1), np.full((H, W), -1e9), np.zeros((H, W), np.uint8)
    lee = lambda f: json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    comun = lee(R / 'salida/comun/materiales.json')
    for inst in sorted((R / 'salida').glob('*/instancias.json')):
        pieza = inst.parent.name
        if pieza == 'comun':
            continue
        mats, d = lee(inst.parent / 'materiales.json'), lee(inst)
        for malla, lista in d.get('instancias', {}).items():
            g = next((q for q in (inst.parent / f'{malla}{s}.glb' for s in ('_lod1', '')) if q.exists()), None)
            if not g:
                continue
            prims = glb(g)
            for q in lista:
                gi, e = math.radians(q[3] if len(q) > 3 else 0), q[4] if len(q) > 4 else 1
                ex, ey, ez = e if isinstance(e, list) else (e, e, e)
                co, se = math.cos(gi), math.sin(gi)
                for p, col, ix, mat in prims:
                    a = p * (ex, ey, ez)
                    T = np.stack([a[:, 0] * co - a[:, 1] * se + q[0], a[:, 0] * se + a[:, 1] * co + q[1], a[:, 2] + q[2]], -1)[ix]
                    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
                    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
                    n[n[:, 2] < 0] *= -1
                    b = color(pieza, mats, comun, mat)
                    C = (b if col is None else b * col[ix].mean(1)) * (.42 + .75 * np.clip(n @ SOL, 0, 1))[:, None]
                    if 'agua' in mat or 'agua' in malla or 'estanque' in malla and 'agua' in mat:
                        k = 4
                    elif pieza == 'arboles':
                        k = 3
                    elif pieza == 'suelo':
                        k = 1 if 'verde' in malla else 2
                    else:
                        k = 5
                    pinta((T[..., 0] - X0) * E, (Y1 - T[..., 1]) * E, T[..., 2].copy(), np.broadcast_to(C, (len(T), 3)).copy(), k, im, zb, cl)
        print(pieza, 'pintada', flush=True)
    # la copa de cada árbol, con su tamaño real (las hojas sueltas dejan la mitad de los píxeles sin pintar)
    disco = cv2.resize(copa.juego(), None, fx=E, fy=E, interpolation=cv2.INTER_NEAREST)
    a, b = min(H, disco.shape[0]), min(W, disco.shape[1])
    cl[:a, :b][(disco[:a, :b] > 0) & np.isin(cl[:a, :b], (1, 2))] = 3
    REV.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(REV / 'planta.npz', im=(np.clip(im, 0, 1) ** .9 * 255).astype(np.uint8), cl=cl, z=zb.astype(np.float32))


def verde_aereo(a):
    """Vegetación en la aérea infrarroja: el rojo (infrarrojo cercano) manda sobre el verde (rojo visible). a en BGR."""
    a = cv2.GaussianBlur(a, (0, 0), 1.0).astype(np.float32)
    return (a[..., 2] - a[..., 1]) / (a[..., 2] + a[..., 1] + 1)


def recorte(p, x0, x1, y0, y1, e, inter=cv2.INTER_NEAREST):
    M = np.float32([[E / e, 0, (x0 - X0) * E - .5 + .5 * E / e], [0, E / e, (Y1 - y1) * E - .5 + .5 * E / e]])
    return cv2.warpAffine(p, M, (int((x1 - x0) * e), int((y1 - y0) * e)), flags=inter | cv2.WARP_INVERSE_MAP)


def comparar(p, x0, x1, y0, y1, e):
    a = aerea(x0, x1, y0, y1, e)
    v = verde_aereo(a)
    cl = recorte(p['cl'], x0, x1, y0, y1, e)
    juego = np.isin(cl, (1, 3))
    luz = cv2.GaussianBlur(a, (0, 0), 1.0).mean(2)
    foto = ~((v < -.05) & (luz > 116)) & ~((v < -.2) & (luz > 62))          # ni firme o cubierta (claro y sin rojo) ni agua (azul)
    dif = np.zeros_like(a)
    dif[juego & foto] = (70, 90, 70)
    dif[~juego & ~foto] = (90, 90, 90)
    dif[juego & ~foto] = (60, 60, 230)
    dif[~juego & foto] = (230, 120, 40)
    dif[cl == 0] = 0
    return recorte(p['im'], x0, x1, y0, y1, e, cv2.INTER_AREA)[..., ::-1].copy(), a, dif


def lamina(x0, x1, y0, y1, sal, e=4.0):
    p = np.load(REV / 'planta.npz')
    tres = comparar({k: p[k] for k in ('im', 'cl')}, x0, x1, y0, y1, e)
    for im in tres:
        for paso, c in ((50, (0, 230, 255)),):
            for x in range(math.ceil(x0 / paso) * paso, int(x1) + 1, paso):
                cv2.line(im, (int((x - x0) * e), 0), (int((x - x0) * e), im.shape[0]), c, 1)
                cv2.putText(im, str(x), (int((x - x0) * e) + 2, 11), 0, .38, (255, 255, 255), 1, cv2.LINE_AA)
            for y in range(math.ceil(y0 / paso) * paso, int(y1) + 1, paso):
                cv2.line(im, (0, int((y1 - y) * e)), (im.shape[1], int((y1 - y) * e)), c, 1)
                cv2.putText(im, str(y), (2, int((y1 - y) * e) - 3), 0, .38, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(sal, np.hstack([np.pad(i, ((0, 0), (0, 6), (0, 0))) for i in tres]))
    print(sal)


def cuadros():
    p = np.load(REV / 'planta.npz')
    p = {k: p[k] for k in ('im', 'cl')}
    f = REV / 'cuadros.json'
    hechos = json.loads(f.read_text(encoding='utf-8'))['cuadros'] if f.exists() else {}
    xs, ys = range(math.floor(X0 / 50) * 50, int(X1), 50), range(math.floor(Y0 / 50) * 50, int(Y1), 50)
    sal = {}
    # copa (tools/copa.py): la de las aéreas de 1983/1995 y la del juego, ahora y antes de esta revisión; en la caja de tipos de suelo
    ca, cj = np.load(REV / 'copa_aerea.npz')['copa'] > 0, copa.juego() > 0
    antes = copa.juego(json.loads((REV / 'arboles_base.json').read_text(encoding='utf-8'))['instancias']) > 0
    for x in xs:
        for y in ys:
            k = f'{x}_{y}'
            _, a, dif = comparar(p, x, x + 50, y, y + 50, 2.0)
            n = max(1, int((dif.sum(2) > 0).sum()))
            ant = hechos.get(k, {'estado': 'pendiente'})
            ant['sobra_verde'] = round(float((dif == (60, 60, 230)).all(2).sum() / n), 3)
            ant['falta_verde'] = round(float((dif == (230, 120, 40)).all(2).sum() / n), 3)
            q = np.s_[max(0, copa.Y1 - y - 50):max(0, copa.Y1 - y), max(0, x - copa.X0):max(0, x + 50 - copa.X0)]
            if ca[q].size:
                ant['copa_aerea'], ant['copa_juego'] = round(float(ca[q].mean()), 3), round(float(cj[q].mean()), 3)
                ant['copa_dif'] = round(float((ca[q] != cj[q]).mean()), 3)
                ant['copa_falta'], ant['copa_falta_antes'] = round(float((ca[q] & ~cj[q]).mean()), 3), round(float((ca[q] & ~antes[q]).mean()), 3)
            sal[k] = ant
    f.write_text(json.dumps({'lado_m': 50, 'clave': 'x_y de la esquina suroeste', 'aerea': 'ortofoto infrarroja del 23/01/1995 (1 m por píxel)', 'cuadros': sal}, ensure_ascii=False, indent=1), encoding='utf-8')
    peor = sorted(sal.items(), key=lambda q: -(q[1]['sobra_verde'] + q[1]['falta_verde']))
    print(len(sal), 'cuadros; media sobra', round(np.mean([q['sobra_verde'] for q in sal.values()]), 3), 'falta', round(np.mean([q['falta_verde'] for q in sal.values()]), 3))
    for k, q in peor[:45]:
        print(k, q['sobra_verde'], q['falta_verde'], q['estado'])
    print('cuadros con más de un 25 % de diferencia:', sum(q['sobra_verde'] + q['falta_verde'] > .25 for q in sal.values()))


if __name__ == '__main__':
    if sys.argv[1] == 'todo':
        todo()
    elif sys.argv[1] == 'cuadros':
        cuadros()
    else:
        lamina(*map(float, sys.argv[2:6]), sys.argv[6], float(sys.argv[7]) if len(sys.argv) > 7 else 4.0)
