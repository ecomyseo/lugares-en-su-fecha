"""Terreno y arbolado de alrededor del parque, hasta donde llega la aérea de 1995: python -X utf8 tools/suelo_lejos.py -> salida/lejos/

El parque acaba en x -500..1010, y -1660..420; los edificios de alrededor (salida/entorno) quedaban sin suelo. Aquí van una malla gruesa
(cota del lidar de 2001; hierba o firme según la ortofoto) y los árboles del censo que caen fuera, con los modelos de salida/arboles.
Se ve siempre de lejos: no se pisa.
"""
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import map_coordinates

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
sys.path.insert(0, str(R / 'blender'))
from cota import cota  # noqa: E402
from kit import escribir_glb  # noqa: E402
from lamina import base  # noqa: E402

SAL = R / 'salida/lejos'
OX, OY = -1068.0, 600.0                             # esquina noroeste de la aérea y del lidar (1 m por píxel)
D = np.load(R / 'datos/suelo/tipos.npz')
X0, Y1 = float(D['x0']), float(D['y1'])
X1, Y0 = X0 + D['t'].shape[1] * float(D['res']), Y1 - D['t'].shape[0] * float(D['res'])
P, CELDA = 10.0, 400.0


def altura():
    z = cv2.imread(str(R / 'datos/base/terreno.tif'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    malo = ~np.isfinite(z) | (z < -40) | (z > 60)
    w = cv2.GaussianBlur((~malo).astype(np.float32), (0, 0), 12)
    lleno = cv2.GaussianBlur(np.where(malo, 0, z), (0, 0), 12) / np.maximum(w, 1e-3)
    z = cv2.GaussianBlur(np.where(malo, np.where(w > 1e-3, lleno, 12.0), z), (0, 0), 3)

    def f(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        q = map_coordinates(z, [OY - y.ravel() - .5, x.ravel() - OX - .5], order=1, mode='nearest').reshape(x.shape)
        # en el borde del parque, la cota del parque; a 40 m, la del lidar
        cx, cy = np.clip(x, X0 + .3, X1 - .3), np.clip(y, Y0 + .3, Y1 - .3)
        u = np.clip(np.hypot(x - cx, y - cy) / 40, 0, 1)
        return cota(cx, cy) * (1 - u) + q * u - .06
    return f


def main():
    SAL.mkdir(exist_ok=True)
    for f in SAL.glob('*.glb'):
        f.unlink()
    (SAL / 'tex').mkdir(exist_ok=True)
    z = altura()
    xs = np.unique(np.r_[np.arange(OX, X0, P), X0, np.arange(X0, X1, P), X1, np.arange(X1, OX + 2517, P)])
    ys = np.unique(np.r_[np.arange(OY - 2439, Y0, P), Y0, np.arange(Y0, Y1, P), Y1, np.arange(Y1, OY, P), OY])
    orto = base(OX, OX + 2517, OY - 2439, OY, 1)
    a = cv2.GaussianBlur(orto, (0, 0), 2.5).astype(np.float32)
    v, luz = (a[..., 2] - a[..., 1]) / (a[..., 2] + a[..., 1] + 1), a.mean(2)
    firme = ((v < -.05) & (luz > 104)).astype(np.uint8)
    firme = cv2.medianBlur(firme, 7)
    gx, gy = np.meshgrid((xs[:-1] + xs[1:]) / 2, (ys[:-1] + ys[1:]) / 2)
    fuera = (gx < X0) | (gx > X1) | (gy < Y0) | (gy > Y1)
    duro = firme[np.clip((OY - gy).astype(int), 0, 2438), np.clip((gx - OX).astype(int), 0, 2516)] > 0
    VX, VY = np.meshgrid(xs, ys)
    VZ = z(VX, VY)
    N = np.dstack([-np.gradient(VZ, xs, axis=1), -np.gradient(VZ, ys, axis=0), np.ones_like(VZ)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    V = np.dstack([VX, VY, VZ])
    r = np.random.default_rng(1995)
    mancha = cv2.resize(r.random((len(ys) // 6 + 2, len(xs) // 6 + 2), np.float32), (len(xs), len(ys)), interpolation=cv2.INTER_CUBIC)
    mallas, inst = {}, {}
    n = 0
    for cx in np.arange(OX, OX + 2517, CELDA):
        for cy in np.arange(OY - 2439, OY, CELDA):
            m = fuera & (gx >= cx) & (gx < cx + CELDA) & (gy >= cy) & (gy < cy + CELDA)
            if not m.any():
                continue
            c = np.array([cx + CELDA / 2, cy + CELDA / 2, 0])
            pr = {}
            for ranura, sel, tinte, rep in (('suelo_cesped', m & ~duro, (.46, .92, .43), 3.0), ('suelo_asfalto', m & duro, (1.15, 1.13, 1.08), 4.0)):
                i, j = np.nonzero(sel)
                if not len(i):
                    continue
                q = np.stack([np.stack([i, j], 1), np.stack([i, j + 1], 1), np.stack([i + 1, j + 1], 1), np.stack([i, j], 1), np.stack([i + 1, j + 1], 1), np.stack([i + 1, j], 1)], 1).reshape(-1, 2)
                p = V[q[:, 0], q[:, 1]]
                col = np.array(tinte) * (.86 + .28 * mancha[q[:, 0], q[:, 1]])[:, None]
                pr[ranura] = ((p - c), N[q[:, 0], q[:, 1]], p[:, :2] / rep, np.clip(col, 0, 1.6))
                n += len(p) // 3
            nom = f'terreno_lejos_{int((cx - OX) / CELDA)}_{int((cy - OY + 2439) / CELDA)}'
            for s in ('', '_lod1', '_lod2'):
                escribir_glb(SAL / f'{nom}{s}.glb', pr)
            mallas[nom] = {'lods': 3, 'colision': 'ninguna', 'sombra': False, 'distancia_max': 0, 'pantallas': [1.0, .25, .08]}
            inst[nom] = [[float(c[0]), float(c[1]), 0.0, 0.0, 1.0]]
    # ---- árboles de fuera
    arb = np.asarray(json.loads((R / 'datos/arboles_1995.json').read_text(encoding='utf-8'))['arboles'], float)
    b = (arb[:, 0] < X0) | (arb[:, 0] > X1) | (arb[:, 1] < Y0) | (arb[:, 1] > Y1)
    arb = arb[b & (arb[:, 2] > 5)]
    ed = json.loads((R / 'salida/entorno/edificios.json').read_text(encoding='utf-8'))
    hue = np.zeros((2439, 2517), np.uint8)

    def anillos(o):
        if isinstance(o, dict):
            if isinstance(o.get('p'), list) and o['p'] and isinstance(o['p'][0], list) and not isinstance(o['p'][0][0], list):
                yield o['p']
            for w in o.values():
                yield from anillos(w)
        elif isinstance(o, list):
            for w in o:
                yield from anillos(w)
    ne = 0
    for q in anillos(ed):
        q = np.asarray(q, float)
        cv2.fillPoly(hue, [np.c_[q[:, 0] - OX, OY - q[:, 1]].astype(np.int32)], 1)
        ne += 1
    hue = cv2.dilate(hue, np.ones((5, 5), np.uint8))                                            # y a 2 m de los muros
    dentro = hue[np.clip((OY - arb[:, 1]).astype(int), 0, 2438), np.clip((arb[:, 0] - OX).astype(int), 0, 2516)] > 0
    arb = arb[~dentro]
    meta = json.loads((R / 'salida/arboles/_trabajo/meta.json').read_text(encoding='utf-8'))
    za = z(arb[:, 0], arb[:, 1])
    cop = {}
    for (x, y, h, rad, nd, lz), zz in zip(arb, za):
        fam = ['vivo_a', 'vivo_b'] if h < 14 and nd > -.02 else ['taeda_a', 'taeda_b'] if h > 14 and lz < 78 else ['nigra_b', 'olmo_a']
        m = min(fam, key=lambda q: abs(np.log(h / meta[q]['alto'])) + r.random() * .2)
        cop.setdefault(m, []).append([round(float(x), 1), round(float(y), 1), round(float(zz), 2), round(float(r.uniform(0, 360)), 1), round(float(np.clip(h / meta[m]['alto'], .6, 1.35)), 3)])
    (R / 'datos/arboles_lejos.json').write_text(json.dumps(cop), encoding='utf-8')          # los planta salida/arboles/colocar.py
    ms = json.loads((R / 'salida/suelo/materiales.json').read_text(encoding='utf-8'))
    mt = {k: ms[k] for k in ('suelo_cesped', 'suelo_asfalto')}
    for v_ in mt.values():
        for c_ in ('a', 'b'):
            for x in ('', '_n', '_r'):
                o = R / f'salida/suelo/tex/{v_[c_]}{x}.png'
                if o.exists():
                    shutil.copy(o, SAL / 'tex' / o.name)
    (SAL / 'materiales.json').write_text(json.dumps(mt, ensure_ascii=False, indent=1), encoding='utf-8')
    (SAL / 'instancias.json').write_text(json.dumps({'mallas': mallas, 'instancias': inst}, ensure_ascii=False, indent=1), encoding='utf-8')
    (SAL / 'ESTADO.txt').write_text('v1\n', encoding='utf-8')
    print(len(mallas), 'mallas,', n, 'triángulos;', sum(map(len, cop.values())), 'árboles fuera del parque;', ne, 'huellas')


if __name__ == '__main__':
    main()
