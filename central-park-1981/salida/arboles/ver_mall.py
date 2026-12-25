import json
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "D:/dev/central-park-1981/tools")
import geo

o = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))
N = o["nodos"]
x0, y0, x1, y1, px = -140, -540, 60, -190, 800
im = geo.Foto("foto2001").recorte(x0, y0, x1, y1, px).convert("RGB")
d = ImageDraw.Draw(im)
s = px / (x1 - x0)
for v in o["vias"]:
    if "highway" in v["tags"]:
        p = np.array([N[n] for n in v["nodos"] if n in N])
        x, y = geo.a_local(p[:, 0], p[:, 1])
        if x.max() > x0 and x.min() < x1 and y.max() > y0 and y.min() < y1:
            d.line([((a - x0) * s, (y1 - b) * s) for a, b in zip(x, y)], fill=(255, 0, 0) if v["tags"]["highway"] == "pedestrian" else (255, 255, 0), width=2)
            if v["tags"]["highway"] == "pedestrian":
                print(v["id"], v["tags"], [(round(float(a)), round(float(b))) for a, b in zip(x, y)])
im.save("_trabajo/mall2.jpg", quality=90)
