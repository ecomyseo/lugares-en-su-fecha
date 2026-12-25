"""python -X utf8 tools/foto_2022.py

Aérea de hoy para la tecla O: NAIP de 2022 (USDA y Texas Geographic Information Office, dominio público), 4 bandas a 0,6 m.
Descarga autorizada por el usuario el 25/12/2026. Misma malla que las demás ortofotos: x0 -1068, y1 600.
Escribe datos/base/orto_2022.png (color natural), orto_2022_ir.png (infrarrojo) y su ficha en transformaciones.json.
"""
import io
import json
from pathlib import Path

import numpy as np
import requests
from PIL import Image

import geo

B = geo.BASE
URL = 'https://imagery.geographic.texas.gov/server/rest/services/NAIP/NAIP22_NCCIR_60cm/ImageServer/exportImage'
X0, Y1, ANCHO, ALTO, RES = -1068.0, 600.0, 2517.0, 2439.0, .5
W, H = int(ANCHO / RES), int(ALTO / RES)
S = requests.Session()
S.headers['User-Agent'] = 'map-research/1.0'
color, ir = np.zeros((H, W, 3), 'u1'), np.zeros((H, W), 'u1')
N = 1700
peso = 0
for i in range(0, H, N):
    for j in range(0, W, N):
        h, w = min(N, H - i), min(N, W - j)
        caja = [X0 + j * RES, Y1 - (i + h) * RES, X0 + (j + w) * RES, Y1 - i * RES]
        sr = json.dumps({'wkt': geo.WKT_ESRI})
        for bandas, sitio in (('0,1,2', color), ('3', ir)):
            r = S.get(URL, params={'bbox': ','.join(map(str, caja)), 'bboxSR': sr, 'imageSR': sr, 'size': f'{w},{h}', 'format': 'png', 'bandIds': bandas, 'interpolation': 'RSP_BilinearInterpolation', 'f': 'image'}, timeout=90)
            r.raise_for_status()
            assert r.headers['Content-Type'].startswith('image'), r.text[:300]
            peso += len(r.content)
            a = np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB' if bandas != '3' else 'L'))
            sitio[i:i + h, j:j + w] = a
        print(i, j, round(peso / 1e6, 1), 'MB', flush=True)
Image.fromarray(color).save(B / 'orto_2022.png')
Image.fromarray(ir).save(B / 'orto_2022_ir.png')
f = B / 'transformaciones.json'
t = json.loads(f.read_text(encoding='utf-8'))
t['orto_2022'] = {'x0': X0, 'y1': Y1, 'res': RES, 'ancho': W, 'alto': H, 'bandas': 'color natural; infrarrojo aparte en orto_2022_ir.png', 'hoja': 'NAIP 2022, vuelos de mayo a septiembre de 2022', 'servicio': URL.rsplit('/', 1)[0]}
f.write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding='utf-8')
print('medias', color.mean((0, 1)).round(1), ir.mean().round(1))
