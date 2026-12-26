"""Escribe datos/suelo/cota.npz a partir del modelo del terreno USGS 3DEP (1200 x 1200 celdas de 1 m, ±600 m).

Uso: python -I terreno.py <dem.tif>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

Z0 = 3.109307342953166
z = np.array(Image.open(sys.argv[1]), dtype=np.float64) - Z0
z = ndimage.gaussian_filter(z, 0.8)        # quita el grano del láser sin borrar el montículo ni las rasantes
salida = Path(__file__).resolve().parents[1] / 'datos' / 'suelo'
salida.mkdir(parents=True, exist_ok=True)
np.savez_compressed(salida / 'cota.npz', z=z.astype(np.float32), x0=-600.0, y1=600.0, res=1.0)
print('cota.npz', z.shape, round(float(z.min()), 2), round(float(z.max()), 2))
