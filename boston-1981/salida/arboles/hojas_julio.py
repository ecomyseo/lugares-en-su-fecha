"""Atlas de ramillos en verde de julio a partir de los de Central Park (que son de octubre).

    python -X utf8 salida/arboles/hojas_julio.py     -> tex/hojas.png, tex/hojas2.png (las normales no cambian)
"""
from pathlib import Path

import numpy as np
from PIL import Image

TEX = Path(__file__).parent / "tex"
CP = Path("D:/dev/central-park-1981/salida/arboles/tex")     # solo lectura

# (tono en grados, saturación, valor) del verde de cada celda que se usa; el resto, VERDE
VERDE = (96, .62, .38)
TONOS = {
    (0, 6): (86, .58, .42),     # plátano
    (0, 7): (90, .60, .40),     # tilo de hoja pequeña
    (0, 10): (74, .48, .55),    # sauce llorón
    (1, 1): (102, .58, .36),    # fresno blanco
    (1, 2): (86, .60, .43),     # ailanto
    (1, 9): (105, .34, .48),    # tilo plateado
    (1, 11): (108, .62, .31),   # arce real
    (1, 13): (76, .66, .50),    # gleditsia
    (1, 15): (100, .60, .34),   # cerezo y ciruelo
}

for k, nombre in enumerate(("hojas.png", "hojas2.png")):
    im = Image.open(CP / nombre).convert("RGBA")
    alfa = im.getchannel("A")
    hsv = np.array(im.convert("RGB").convert("HSV")).astype(np.float32)
    a = np.array(alfa)
    h_, w_ = a.shape
    for c in range(16):
        if (k, c) == (0, 14):            # la aguja de pino ya es verde
            continue
        y, x = c // 4 * h_ // 4, c % 4 * w_ // 4
        sub = hsv[y:y + h_ // 4, x:x + w_ // 4]
        hoja = (a[y:y + h_ // 4, x:x + w_ // 4] > 40) & (sub[..., 2] > 60) & (sub[..., 1] > 40)
        if not hoja.any():
            continue
        th, ts, tv = TONOS.get((k, c), VERDE)
        h, s, v = (sub[..., i][hoja] for i in range(3))
        hm = np.median(h)
        sub[..., 0][hoja] = np.clip(th * 255 / 360 + .25 * (((h - hm + 128) % 256) - 128), 0, 255)
        sub[..., 1][hoja] = np.clip(s * ts * 255 / max(s.mean(), 1), 0, 255)
        sub[..., 2][hoja] = np.clip(v * tv * 255 / max(v.mean(), 1), 0, 255)
    out = Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB")
    out.putalpha(alfa)
    out.save(TEX / nombre)
    print(nombre, out.size)
