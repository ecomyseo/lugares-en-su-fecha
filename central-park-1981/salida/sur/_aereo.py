"""python -X utf8 _aereo.py foto salida.jpg nombre:semilado ... : recortes de ortofoto con huellas OSM y rejilla de 10 m."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, r"D:/dev/central-park-1981/tools")
import geo  # noqa: E402

H = json.loads(Path(__file__).with_name("_huellas.json").read_text(encoding="utf-8"))
F = geo.Foto(sys.argv[1])
hojas = []
for arg in sys.argv[3:]:
    n, r = arg.split(":")
    r = float(r)
    cx, cy = H[n]["c"]
    im = F.recorte(cx - r, cy - r, cx + r, cy + r, 700).convert("RGB")
    d = ImageDraw.Draw(im)
    k = 700 / (2 * r)

    def q(x, y):
        return ((x - cx + r) * k, (cy + r - y) * k)

    for e in H[n]["el"]:
        if "building" in e["t"] or e["t"].get("leisure") in ("playground", "ice_rink"):
            d.line([q(*p) for p in e["p"]], fill=(255, 220, 0) if "building" in e["t"] else (0, 255, 255), width=1)
    for v in range(int(-r // 20) * 20, int(r) + 1, 20):
        d.text((q(cx + v, cy)[0], 2), f"{v:+d}", fill=(255, 0, 0))
        d.text((2, q(cx, cy + v)[1]), f"{v:+d}", fill=(255, 0, 0))
        d.line([q(cx + v, cy + r), (q(cx + v, cy)[0], 14)], fill=(255, 0, 0))
        d.line([q(cx - r, cy + v), (14, q(cx, cy + v)[1])], fill=(255, 0, 0))
    d.text((300, 686), n, fill=(255, 255, 0))
    hojas.append(im)
W = Image.new("RGB", (700 * min(2, len(hojas)), 700 * ((len(hojas) + 1) // 2)))
for i, im in enumerate(hojas):
    W.paste(im, ((i % 2) * 700, (i // 2) * 700))
W.save(sys.argv[2], quality=88)
