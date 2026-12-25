"""Cotas compartidas (datos/cotas.json) medidas en terreno.tif (3DEP, NAVD88, metros). python -X utf8 tools/medir_cotas.py"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import geo

T = geo.Terreno()
AG = [(p, geo.anillos(g)) for p, g in geo.capa("agua")]


def lamina(x, y):
    """Lámina oficial cuyo centro cae más cerca de (x, y): cota = percentil 20 del terreno en su contorno (dentro del vaso es plano)."""
    q = min((q for _, ps in AG for q in ps), key=lambda q: np.hypot(*(q[0].mean(0) - (x, y))))
    a = q[0]
    return round(float(np.percentile(T(a[:, 0], a[:, 1]), 20)), 2), [round(float(v), 1) for v in a.mean(0)]


def punto(lat, lon, radio=12, pct=50):
    x, y = geo.a_local(lon, lat)
    xs, ys = np.meshgrid(x + np.arange(-radio, radio + 1.0), y + np.arange(-radio, radio + 1.0))
    z = np.percentile(T(xs.ravel(), ys.ravel()), pct)
    return {"z": round(float(z), 2), "x": round(float(x), 1), "y": round(float(y), 1)}


def transversal(nombre):
    """Perfil del firme de una transversal: [x, y, z] cada 20 m, de oeste a este."""
    ls = [l for p, g in geo.capa("ejes") if p.get("full_street_name") == nombre for l in geo.lineas(g)]
    pts = np.vstack(ls)
    b = pts @ np.array([0.875, -0.483])
    pts, b = pts[np.argsort(b)], np.sort(b)
    t = np.arange(b[0], b[-1], 20.0)
    x, y = np.interp(t, b, pts[:, 0]), np.interp(t, b, pts[:, 1])
    return [[round(float(a), 1), round(float(c), 1), round(float(d), 2)] for a, c, d in zip(x, y, T(x, y))]


agua = {k: dict(zip(("z", "centro"), lamina(x, y))) for k, (x, y) in
        {"the_pond": (-254, -915), "the_lake": (-32, 244), "conservatory_water": (358, -35), "belvedere_lake": (286, 548),
         "reservoir": (721, 1281)}.items()}
c = {"_nota": "metros NAVD88 en coordenadas de tools/geo.py; medido en terreno.tif (3DEP actual). La z del terreno de puentes es la del suelo de debajo.",
     "agua": agua,
     **{f"agua_{k}": v["z"] for k, v in agua.items()},
     "bethesda_abajo": punto(40.77432, -73.97083, 18),          # explanada de la fuente
     "bethesda_arriba": punto(40.77345, -73.97125, 8, 70),      # calzada de la 72 sobre la arcada
     "vista_rock": punto(40.77932, -73.96889, 10, 98),
     "great_lawn": punto(40.78133, -73.96657, 40),
     "sheep_meadow": punto(40.77153, -73.97508, 60),
     "mall_sur": punto(40.77040, -73.97236, 8),
     "mall_norte": punto(40.77270, -73.97125, 8),
     "transversal_65": transversal("65 ST TRANSVERSE"),
     "transversal_79": transversal("79 ST TRANSVERSE")}
(geo.RAIZ / "datos/cotas.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
print({k: (v["z"] if isinstance(v, dict) and "z" in v else "...") for k, v in c.items() if k[0] != "_"}, {k: v["z"] for k, v in agua.items()})
