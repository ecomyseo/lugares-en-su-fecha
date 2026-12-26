"""Lo pavimentado que se ve en la ortofoto de enero de 1995 (máscara a 0,5 m): claro y sin rojo de vegetación.

    python -X utf8 tools/firme_1995.py        -> datos/suelo/firme_1995.png (255 firme, 128 sombra dudosa)
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import geo

R = Path(__file__).resolve().parents[1]
E = 2                                       # píxeles por metro

im = cv2.imread(str(R / 'datos/base/orto_1995.png')).astype(np.float32)          # B = verde, G = rojo, R = infrarrojo
im = cv2.resize(im, None, fx=E, fy=E, interpolation=cv2.INTER_CUBIC)
im = cv2.GaussianBlur(im, (0, 0), .8)
v, r, n = im[..., 0], im[..., 1], im[..., 2]
luz = (v + r + n) / 3
# el velo de la película tiñe de verde azulado: el índice se mide respecto a un aparcamiento conocido (240, -520)
ref = im[int((600 + 520) * E) - 20:int((600 + 520) * E) + 20, int((240 + 1068) * E) - 20:int((240 + 1068) * E) + 20].reshape(-1, 3).mean(0)
rojo = (n / ref[2]) / np.maximum((r / ref[1] + v / ref[0]) / 2, .02)
print('aparcamiento de referencia', ref.round(1))
firme = (luz > 95) & (rojo < 1.13)
# el agua también es azulada y poco roja, pero oscura en infrarrojo
firme &= n / ref[2] > .62
m = firme.astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
k, eti, est, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
m[est[eti, 4] < 60] = 0
sombra = (luz < 62).astype(np.uint8)
s = np.where(m > 0, 255, np.where(sombra > 0, 128, 0)).astype(np.uint8)
(R / 'datos/suelo').mkdir(exist_ok=True)
cv2.imwrite(str(R / 'datos/suelo/firme_1995.png'), s)
print(s.shape, (m > 0).mean())
