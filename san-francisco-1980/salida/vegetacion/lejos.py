"""python -X utf8 lejos.py : junta las vistas de _trabajo/ en tex/lejos.png (8 x 8 celdas de 256) para el nivel 2."""
import re
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

AQUI = Path(__file__).parent
gen = (AQUI / "gen.py").read_text(encoding="utf-8")
orden = re.findall(r'^    "(\w+)": dict\(porte=', gen, re.M)
atlas = Image.new("RGBA", (2048, 2048))
for k, nombre in enumerate(orden):
    for i in range(3):
        cel = k * 3 + i
        a = np.array(Image.open(AQUI / "_trabajo" / f"{nombre}_{i}.png").convert("RGBA"))
        op = a[..., 3] > 40
        idx = ndimage.distance_transform_edt(~op, return_distances=False, return_indices=True)
        a[..., :3] = a[idx[0], idx[1], :3]
        atlas.paste(Image.fromarray(a), ((cel % 8) * 256, (cel // 8) * 256))
atlas.save(AQUI / "_trabajo" / "lejos.png")
(AQUI / "_trabajo" / "lejos.png").replace(AQUI / "tex" / "lejos.png")
print("lejos.png", len(orden), "árboles")
