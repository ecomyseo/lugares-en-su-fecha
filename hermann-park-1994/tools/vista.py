"""Recorte de una ortofoto (por defecto la de 17/02/1983) en metros locales, con rejilla de 50 m."""
from pathlib import Path

import cv2
import numpy as np

B = Path(__file__).resolve().parents[1] / 'datos/base'


def c(x0, x1, y0, y1, e, n='orto_1983'):
    a = cv2.imread(str(B / f'{n}.png'))
    M = np.float32([[1 / e, 0, x0 + 1068 - .5 + .5 / e], [0, 1 / e, 600 - y1 - .5 + .5 / e]])
    v = cv2.warpAffine(a, M, (int((x1 - x0) * e), int((y1 - y0) * e)), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    for x in range((int(x0) // 50 + 1) * 50, int(x1), 50):
        cv2.line(v, (int((x - x0) * e), 0), (int((x - x0) * e), v.shape[0]), (0, 200, 200), 1)
        cv2.putText(v, str(x), (int((x - x0) * e) + 2, 12), 0, .35, (255, 255, 255), 1)
    for y in range((int(y0) // 50 + 1) * 50, int(y1), 50):
        cv2.line(v, (0, int((y1 - y) * e)), (v.shape[1], int((y1 - y) * e)), (0, 200, 200), 1)
        cv2.putText(v, str(y), (2, int((y1 - y) * e) - 2), 0, .35, (255, 255, 255), 1)
    return v
