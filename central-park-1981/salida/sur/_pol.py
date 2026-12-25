import json
from pathlib import Path

import numpy as np

from _osm import geo

H = json.loads(Path(__file__).with_name("_huellas.json").read_text(encoding="utf-8"))
IDS = {265347588: "dairy", 265347597: "ajedrez", 585788256: "carrusel", 265347582: "arsenal", 362647331: "tav1", 265347579: "tav2",
       265347586: "hecksh", 265347593: "ninos", 265347590: "wm1"}
vistos = set()
for n, v in H.items():
    for e in v["el"]:
        if e["id"] and int(e["id"]) in IDS and e["id"] not in vistos:
            vistos.add(e["id"])
            p = np.array(e["p"])
            d = np.diff(p, axis=0)
            L = np.hypot(*d.T)
            ang = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 90
            a = float(np.degrees(np.angle(np.sum(L * np.exp(4j * np.radians(ang))))) / 4 % 90)
            if a > 45:
                a -= 90
            c = (p.max(0) + p.min(0)) / 2
            r = np.radians(-a)
            q = (p - c) @ np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]])
            z = [float(geo_z) for geo_z in []]
            print(IDS[int(e["id"])], "c=(%.1f,%.1f) ang=%.1f" % (c[0], c[1], a))
            print("   ", " ".join("(%.1f,%.1f)" % tuple(x) for x in q[:: 1 if len(q) < 45 else 2]))
import suelo
for n, v in H.items():
    x, y = v["c"]
    xs = x + np.array([-15, 0, 15])
    print(n, np.round(suelo.altura(xs, np.full(3, y)), 1), [suelo.NOMBRES[t] if t < 20 else t for t in suelo.tipo(xs, np.full(3, y))])
