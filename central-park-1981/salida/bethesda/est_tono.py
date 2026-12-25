"""Paso 4c (python): el tono horneado (piedra, yeso o bronce del original) pasa a bronce con pátina de 1981 -> tex/est_<n>.png"""
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import est_lista

AQUI = Path(__file__).parent
rng = np.random.default_rng(1981)


def ruido(n, k):
    return np.asarray(Image.fromarray((rng.random((k, k)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), float) / 255


for nombre in est_lista.FUENTES:
    im = Image.open(est_lista.TMP / f"{nombre}_col.png").convert("L")
    L = np.asarray(im, float)
    usado = L > 3
    if usado.mean() < 0.05:         # escaneo sin textura: el tono sale del relieve horneado
        nz = np.asarray(Image.open(AQUI / "tex" / f"est_{nombre}_n.png").convert("RGB"), float)
        L = 90 + (nz[..., 1] - 128) * 0.9 + (ruido(L.shape[0], 90) - 0.5) * 60
        im = Image.fromarray(np.clip(L, 4, 255).astype(np.uint8))
        usado = L > 3
    lo, hi = np.percentile(L[usado], [3, 97])
    t = np.clip((L - lo) / max(1.0, hi - lo), 0, 1)
    # detalle local: aristas claras (rozadas) y huecos oscuros
    d = L - np.asarray(im.filter(ImageFilter.GaussianBlur(7)), float)
    t = np.clip(t * 0.55 + 0.2 + d / 60, 0, 1)[..., None]
    calido = nombre in ("alicia", "andersen")          # bronce pardo, pulido por las manos de los niños
    oscuro, claro = (np.array((34, 26, 19.)), np.array((118, 86, 54.))) if calido else (np.array((30, 31, 27.)), np.array((84, 82, 66.)))
    rgb = oscuro + (claro - oscuro) * t
    n = L.shape[0]
    m = np.clip((ruido(n, 24) * 0.6 + ruido(n, 160) * 0.4 - (0.62 if calido else 0.48)) * 4, 0, 1)[..., None]
    verde = np.array((84, 112, 96.)) * (0.7 + 0.5 * t)
    rgb = rgb * (1 - m * 0.75) + verde * m * 0.75
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(AQUI / "tex" / f"est_{nombre}.png")
    print(nombre)
