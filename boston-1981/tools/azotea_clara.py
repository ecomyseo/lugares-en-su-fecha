"""Subdivisión de superficies planas para medir la sombra también lejos del pretil."""
import numpy as np


def interior(caras):
    # Se conservan el perímetro, la cota, las normales y la orientación de cada triángulo.
    for _ in range(3):
        a, b, c = caras.transpose(1, 0, 2)
        ab, bc, ca = (a + b) * .5, (b + c) * .5, (c + a) * .5
        caras = np.concatenate([np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return caras
