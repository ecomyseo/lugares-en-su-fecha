"""Mapa de la hierba en relieve (briznas alrededor del jugador): web/datos/hierba.json y hierba.bin. Lo lee motor-web/src/materiales/hierba.js.

    python -X utf8 tools/hierba.py

Sale del plano de tipos (datos/suelo/tipos.npz) y de la altura del terreno; no hay hierba bajo edificios ni bajo lo construido.
"""
import json
import shutil
from pathlib import Path

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
WEB = R / 'web/datos'
CP = Path('D:/dev/central-park-1981/salida/cesped')          # las cuatro matas, hechas para Central Park
# cuánta hierba lleva cada suelo: en el pinar el vídeo de 1989 enseña hojarasca parda y hierba rala
CUANTA = {'cesped': 1.0, 'pradera': 1.0, 'bosque': .22}
PASO_D, PASO_C = .5, 1.0


def main():
    d = np.load(R / 'datos/suelo/tipos.npz')
    n = [str(x) for x in d['nombres']]
    tabla = np.zeros(len(n), np.float32)
    for k, v in CUANTA.items():
        tabla[n.index(k)] = v
    x0, y1, res = float(d['x0']), float(d['y1']), float(d['res'])
    f = int(round(PASO_D / res))
    t = tabla[d['t']]
    # una celda lleva hierba solo si todo lo que cae en ella es hierba
    alto, ancho = t.shape[0] // f, t.shape[1] // f
    b = t[:alto * f, :ancho * f].reshape(alto, f, ancho, f)
    dens = np.where(b.min((1, 3)) > 0, b.mean((1, 3)), 0)
    dens = np.where(dens > 0, cv2.blur(dens.astype(np.float32), (5, 5)), 0)
    quita = np.zeros(dens.shape, np.uint8)
    P = lambda q: np.round(np.c_[(np.asarray(q, float)[:, 0] - x0) / PASO_D, (y1 - np.asarray(q, float)[:, 1]) / PASO_D]).astype(np.int32)
    ed = json.loads((R / 'salida/entorno/edificios.json').read_text(encoding='utf-8'))
    for h in ed['nombrados'] + ed['resto'] + json.loads((R / 'datos/suelo/obras_1995.json').read_text(encoding='utf-8'))['huellas']:
        cv2.fillPoly(quita, [P(h['p'])], 1)
    dens[quita > 0] = 0
    a = np.load(R / 'datos/suelo/altura.npz')
    g = int(round(PASO_C / float(a['res'])))
    z = a['z'][:a['z'].shape[0] // g * g, :a['z'].shape[1] // g * g]
    z = z.reshape(z.shape[0] // g, g, z.shape[1] // g, g).mean((1, 3))
    cota = np.round(z * 100).astype('<i2')
    dens = np.round(np.clip(dens, 0, 1) * 255).astype(np.uint8)
    assert (float(a['x0']), float(a['y1'])) == (x0, y1)
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / 'hierba.bin').write_bytes(cota.tobytes() + dens.tobytes())
    (WEB / 'hierba.json').write_text(json.dumps({'zonas': [{
        'x0': x0, 'y1': y1, 'alto': .55, 'cota': {'n': cota.shape[1], 'm': cota.shape[0], 'paso': PASO_C, 'de': 0},
        'dens': {'n': dens.shape[1], 'm': dens.shape[0], 'paso': PASO_D, 'de': cota.nbytes}}]}), encoding='utf-8')
    # la pieza con las matas, con el verde del césped de aquí
    s = R / 'salida/cesped'
    s.mkdir(exist_ok=True)
    for q in CP.glob('mata_*.glb'):
        shutil.copy(q, s / q.name)
    shutil.copy(CP / 'instancias.json', s / 'instancias.json')
    (s / 'materiales.json').write_text(json.dumps({'cesped_brizna': {'tipo': 'hierba', 'segada': True, 'tinte': [0.86, 1.18, 0.8]}}), encoding='utf-8')
    print(f'hierba: {int((dens > 12).sum() * PASO_D ** 2)} m², {(cota.nbytes + dens.nbytes) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
