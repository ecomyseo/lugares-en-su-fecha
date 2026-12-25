"""Qué hay en la nube LiDAR alrededor de unos puntos del mapa.

Uso: python -I lidar_en.py <descargas> <plaza.json> x,y [x,y ...]
"""
import json
import sys

import laspy
import numpy as np
from pyproj import Transformer

D = json.load(open(sys.argv[2], encoding="utf-8"))
ox, oy = D["origen_utm"][:2]
las = laspy.read(sys.argv[1] + "/lidar2021.laz")
X, Y, Z, C = np.asarray(las.x), np.asarray(las.y), np.asarray(las.z), np.asarray(las.classification)
cerca = (np.abs(X - ox) < 100) & (np.abs(Y - oy) < 100)
X, Y, Z, C = X[cerca] - ox, Y[cerca] - oy, Z[cerca], C[cerca]
for arg in sys.argv[3:]:
    x, y = map(float, arg.split(","))
    m = (X - x) ** 2 + (Y - y) ** 2 < 25
    suelo = np.median(Z[m & (C == 2)]) if (m & (C == 2)).any() else np.percentile(Z[m], 2)
    alto = Z[m & (C != 7) & (C != 18)] - suelo
    alto = alto[alto > 2]
    print(f"({x}, {y}): {len(alto)} puntos a más de 2 m, máximo {alto.max() if len(alto) else 0:.1f} m")
