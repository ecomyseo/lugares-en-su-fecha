"""datos/suelo/altura.npz (suelo andable en NAVD88) a partir del modelo de terreno USGS 3DEP de 1 m.

    python -X utf8 tools/suelo_plano.py

El puerto sale plano en 3DEP (-1,63 m): ahí se guarda el fondo (-4) y la lámina va en -0,09 (datos/suelo/aguas.json).
Los muelles sobre pilotes (OSM man_made=pier) se levantan a su tarima. El terreno es el de hoy: la forma del barrio no ha cambiado,
salvo lo que pasó bajo la Central Artery, que hoy está soterrada.
"""
import json
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage as nd

import geo

R = Path(__file__).resolve().parents[1]
B = R / 'datos/base'
X0, Y1, RES, W, H = -800.0, 950.0, 1.0, 1600, 2000
NIVEL, FONDO, TARIMA = -0.09, -4.0, 2.6


def pix(puntos):
    return np.array([[(x - X0) / RES * 16 - 8, (Y1 - y) / RES * 16 - 8] for x, y in puntos], np.int32)


def muelles():
    m = np.zeros((H, W), np.uint8)
    for e in json.loads((B / 'osm_hoy.json').read_text(encoding='utf-8'))['elements']:
        t = e.get('tags', {})
        if t.get('man_made') == 'pier' and t.get('floating') != 'yes' and e['type'] == 'way' and 'geometry' in e:
            p = pix([geo.a_local(g['lat'], g['lon']) for g in e['geometry']])
            if t.get('area') == 'yes' or e['geometry'][0] == e['geometry'][-1]:
                cv2.fillPoly(m, [p], 1, shift=4)
            else:
                cv2.polylines(m, [p], False, 1, int(float(t.get('width', 3)) / RES), shift=4)
    return m > 0


def main():
    z = cv2.imread(str(B / 'terreno_3dep.tif'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    mar = z < -1.5
    mar = nd.binary_opening(mar, iterations=1)
    # solo es puerto lo grande: las bocas de túnel de hoy no son agua y se rellenan como los demás hoyos
    et, n = nd.label(mar)
    areas = np.bincount(et.ravel())
    mar = mar & (areas[et] > 20000)
    # huecos de tierra (rampas y bocas de túnel de hoy) rellenos desde alrededor
    hoyo = (z < 0.6) & ~mar
    if hoyo.any():
        i = nd.distance_transform_edt(hoyo, return_distances=False, return_indices=True)
        z = np.where(hoyo, z[i[0], i[1]], z)
    # bocas de túnel de hoy que aún hunden el terreno: se cosen desde sus bordes
    boca = np.zeros(z.shape, np.uint8)
    for x0, x1, y0, y1 in ((40, 150, -665, -590), (-300, -260, -550, -510)):
        boca[int(Y1 - y1):int(Y1 - y0), int(x0 - X0):int(x1 - X0)] = 1
    z = cv2.inpaint(z, boca & ~mar.astype(np.uint8), 5, cv2.INPAINT_NS)
    z = cv2.GaussianBlur(z, (0, 0), 0.8)
    s = z.copy()
    s[mar] = FONDO
    tarima = muelles() & mar
    s[tarima] = TARIMA
    # la tierra se prolonga 2,5 m bajo el agua: si no, la interpolación hunde el canto de la orilla y sale dentado
    hondo = s <= FONDO
    d, i = nd.distance_transform_edt(hondo, return_indices=True)
    orla = hondo & (d <= 2.5)
    s[orla] = s[i[0][orla], i[1][orla]]
    (R / 'datos/suelo').mkdir(parents=True, exist_ok=True)
    np.savez_compressed(R / 'datos/suelo/altura.npz', z=s.astype(np.float32), x0=X0, y1=Y1, res=RES)
    np.savez_compressed(R / 'datos/suelo/mascaras.npz', mar=mar & ~tarima, tarima=tarima)
    (R / 'datos/suelo/aguas.json').write_text(json.dumps({'puerto': {'nivel': NIVEL}}), encoding='utf-8')
    print('agua', int(mar.sum()), 'm2; tarimas', int(tarima.sum()), 'm2; hoyos rellenos', int(hoyo.sum()))


if __name__ == '__main__':
    main()
