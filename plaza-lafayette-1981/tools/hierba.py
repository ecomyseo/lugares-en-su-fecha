"""Mapa de la hierba en relieve (briznas alrededor del jugador): web/datos/hierba.json y hierba.bin. Lo lee motor-web/src/materiales/hierba.js.

    python -X utf8 tools/hierba.py

Sale del plano de tipos (datos/suelo/tipos.npz) y de la cota del terreno (tools/cota.py).
"""
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from cota import cota  # noqa: E402

R = Path(__file__).resolve().parents[1]
WEB = R / 'web/datos'
CP = Path('D:/dev/central-park-1981/salida/cesped')          # las cuatro matas, hechas para Central Park
PASO_D, PASO_C = .5, 1.0


def main():
    d = np.load(R / 'datos/suelo/tipos.npz')
    n = [str(x) for x in d['nombres']]
    x0, y1, res = float(d['x0']), float(d['y1']), float(d['res'])
    f = int(round(PASO_D / res))
    v = d['t'] == n.index('cesped')
    alto, ancho = v.shape[0] // f, v.shape[1] // f
    # una celda lleva hierba solo si todo lo que cae en ella es césped
    dens = v[:alto * f, :ancho * f].reshape(alto, f, ancho, f).all((1, 3)).astype(np.float32)
    dens = np.where(dens > 0, cv2.blur(dens, (5, 5)), 0)
    nx, ny = int(ancho * PASO_D / PASO_C), int(alto * PASO_D / PASO_C)
    X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * PASO_C, y1 - (np.arange(ny) + .5) * PASO_C)
    z = np.round(cota(X.ravel(), Y.ravel()).reshape(X.shape) * 100).astype('<i2')
    dens = np.round(np.clip(dens, 0, 1) * 255).astype(np.uint8)
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / 'hierba.bin').write_bytes(z.tobytes() + dens.tobytes())
    (WEB / 'hierba.json').write_text(json.dumps({'zonas': [{
        'x0': x0, 'y1': y1, 'alto': .55, 'cota': {'n': nx, 'm': ny, 'paso': PASO_C, 'de': 0},
        'dens': {'n': dens.shape[1], 'm': dens.shape[0], 'paso': PASO_D, 'de': z.nbytes}}]}), encoding='utf-8')
    s = R / 'salida/cesped'
    s.mkdir(exist_ok=True)
    for q in CP.glob('mata_*.glb'):
        shutil.copy(q, s / q.name)
    shutil.copy(CP / 'instancias.json', s / 'instancias.json')
    (s / 'materiales.json').write_text(json.dumps({'cesped_brizna': {'tipo': 'hierba', 'segada': True, 'tinte': [0.86, 1.18, 0.8]}}), encoding='utf-8')
    print(f'hierba: {int((dens > 12).sum() * PASO_D ** 2)} m², {(z.nbytes + dens.nbytes) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
