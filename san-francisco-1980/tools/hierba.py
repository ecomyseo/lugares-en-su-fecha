"""Mapa de la hierba en relieve (briznas alrededor del jugador): web/datos/hierba.json y hierba.bin. Lo lee motor-web/src/materiales/hierba.js.

    python -X utf8 tools/hierba.py

Sale del propio césped modelado (materiales «*_cesped» de parque, plaza y mansión): cada zona, su altura y su contorno.
"""
import json
import math
import re
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R / 'salida/vegetacion'), str(R / 'tools')]
import suelos  # noqa: E402

WEB = R / 'web/datos'
CP = Path('D:/dev/central-park-1981/salida/cesped')
ZONAS = {'parque': .55, 'plaza': .55, 'mansion': .5, 'fairmont': .5}          # alto de la hierba: segada, y más corta en la mansión
PASO = .25


def triangulos(pieza):
    d = json.loads((R / 'salida' / pieza / 'instancias.json').read_text(encoding='utf-8'))
    out = []
    for malla, lista in d.get('instancias', {}).items():
        g = R / 'salida' / pieza / f'{malla}.glb'
        if not g.exists():
            continue
        base = suelos.leer_glb(g, re.compile('_cesped'))
        if not len(base):
            continue
        for x, y, z, giro, esc in lista:
            a = math.radians(giro)
            r = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            t = (base * esc) @ r.T + np.array([x, y, z])
            nz = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            lon = np.linalg.norm(nz, axis=1)
            out.append(t[(lon > .02) & (np.abs(nz[:, 2]) > .7 * lon)])        # sin briznas sueltas ni cantos
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def main():
    zonas, trozos, de = [], [], 0
    for pieza, alto in ZONAS.items():
        t = triangulos(pieza)
        if not len(t):
            print(pieza, 'sin césped')
            continue
        x0, y1 = math.floor(t[..., 0].min()) - 1, math.ceil(t[..., 1].max()) + 1
        n, m = int((math.ceil(t[..., 0].max()) + 1 - x0) / PASO), int((y1 - math.floor(t[..., 1].min()) + 1) / PASO)
        n, m = n + n % 2, m + m % 2
        z, hay = np.zeros((m, n), np.float32), np.zeros((m, n), np.uint8)
        for q in t:
            p = np.c_[(q[:, 0] - x0) / PASO, (y1 - q[:, 1]) / PASO]
            i0, j0 = np.maximum(np.floor(p.min(0)).astype(int), 0)
            i1, j1 = np.minimum(np.ceil(p.max(0)).astype(int) + 1, (n, m))
            I, J = np.meshgrid(np.arange(i0, i1) + .5, np.arange(j0, j1) + .5)
            (ax, ay), (bx, by), (cx, cy) = p
            det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(det) < 1e-9:
                continue
            u = ((by - cy) * (I - cx) + (cx - bx) * (J - cy)) / det
            v = ((cy - ay) * (I - cx) + (ax - cx) * (J - cy)) / det
            en = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
            h = u * q[0, 2] + v * q[1, 2] + (1 - u - v) * q[2, 2]
            Z, H = z[j0:j1, i0:i1], hay[j0:j1, i0:i1]
            sube = en & ((H == 0) | (h > Z))
            Z[sube] = h[sube]
            H[sube] = 1
        # la altura se prolonga por fuera del borde: las matas de la orilla la leen
        lleno, zz = hay.copy(), z.copy()
        for _ in range(8):
            w = cv2.blur(lleno.astype(np.float32), (3, 3))
            s = cv2.blur(zz * lleno, (3, 3))
            nuevo = (lleno == 0) & (w > 0)
            zz[nuevo] = s[nuevo] / w[nuevo]
            lleno[nuevo] = 1
        zz[lleno == 0] = z[hay > 0].mean()
        cota, dens = np.round(zz * 100).astype('<i2'), (hay * 255).astype(np.uint8)
        g = {'n': n, 'm': m, 'paso': PASO}
        zonas.append({'x0': x0, 'y1': y1, 'alto': alto, 'cota': {**g, 'de': de}, 'dens': {**g, 'de': de + cota.nbytes}})
        trozos += [cota.tobytes(), dens.tobytes()]
        de += cota.nbytes + dens.nbytes                                     # n y m pares: la cota siguiente empieza en par
        print(f'{pieza}: {hay.sum() * PASO ** 2:.0f} m² de hierba, cota {z[hay > 0].min():.2f} a {z[hay > 0].max():.2f}')
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / 'hierba.bin').write_bytes(b''.join(trozos))
    (WEB / 'hierba.json').write_text(json.dumps({'zonas': zonas}), encoding='utf-8')
    s = R / 'salida/cesped'
    s.mkdir(exist_ok=True)
    for q in CP.glob('mata_*.glb'):
        shutil.copy(q, s / q.name)
    shutil.copy(CP / 'instancias.json', s / 'instancias.json')
    (s / 'materiales.json').write_text(json.dumps({'cesped_brizna': {'tipo': 'hierba', 'segada': True, 'tinte': [0.86, 1.18, 0.8]}}), encoding='utf-8')


if __name__ == '__main__':
    main()
