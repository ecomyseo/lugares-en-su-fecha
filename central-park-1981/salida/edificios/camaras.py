"""Ajusta desde dónde se tomaron las fotos a partir de los remates que se reconocen en ellas.
    python -X utf8 salida/edificios/camaras.py -> salida/edificios/camaras.json
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "tools"))
sys.dont_write_bytecode = True
import geo  # noqa: E402

TERR = geo.Terreno()
# remate: (lat, lon, altura sobre el suelo)
R = {"citi": (40.75840, -73.97035, 279), "pierre": (40.76508, -73.97170, 158), "sherry": (40.76431, -73.97253, 171),
     "gm": (40.76370, -73.97238, 210), "chrysler": (40.75162, -73.97550, 319), "plaza": (40.76455, -73.97440, 84),
     "solow": (40.76390, -73.97505, 205), "gmizq": (40.76400, -73.97262, 210),
     "majestic_n": (40.77628, -73.97640, 108), "majestic_s": (40.77585, -73.97672, 108), "dakota": (40.77668, -73.97615, 48),
     "sanremo_s": (40.77775, -73.97535, 121), "carlyle": (40.77440, -73.96330, 122)}


def punto(n):
    lat, lon, h = R[n]
    x, y = geo.a_local(lon, lat)
    return np.array([float(x), float(y), float(TERR(x, y)[0]) + h])


FOTOS = {
    # nombre: (ancho, alto, {remate: (px, py)}, posición inicial (lat, lon), rumbo, f inicial)
    "F031": (1280, 849, {"citi": (178, 163), "pierre": (338, 241), "gm": (463, 148), "sherry": (512, 256), "chrysler": (771, 258),
                         "solow": (945, 168), "plaza": (852, 422)}, (40.7768, -73.9724), 184, 2900),
    "F048": (1280, 1941, {"sherry": (541, 190), "gm": (762, 66)}, (40.7662, -73.9738), 130, 1900),
    "F026": (1008, 673, {"majestic_s": (388, 295), "majestic_n": (450, 298)}, (40.7720, -73.9750), 320, 1100),
}


def proyecta(q, P, w, h):
    x, y, z, rumbo, cab, f = q
    r, c = np.radians(rumbo), np.radians(cab)
    fw = np.array([np.sin(r) * np.cos(c), np.cos(r) * np.cos(c), np.sin(c)])
    der = np.array([np.cos(r), -np.sin(r), 0])
    arr = np.cross(der, fw)
    d = P - np.array([x, y, z])
    k = f / np.maximum(d @ fw, 1.0)
    return np.column_stack([w / 2 + d @ der * k, h / 2 - d @ arr * k])


def ajusta():
    out = {}
    for n, (w, h, marcas, (lat, lon), rumbo, f) in FOTOS.items():
        x0, y0 = geo.a_local(lon, lat)
        x0, y0 = float(x0), float(y0)
        z0 = float(TERR(x0, y0)[0]) + 2.0
        P = np.array([punto(m) for m in marcas])
        O = np.array(list(marcas.values()), float)

        def res(q):
            e = (proyecta(q, P, w, h) - O).ravel()
            suelo = float(TERR(q[0], q[1])[0])
            previo = [(q[0] - x0) / 8.0, (q[1] - y0) / 8.0, (q[2] - suelo - 2.0) * 8, (q[5] - f) / (400.0 if n == "F031" else 25.0),
                      (q[3] - rumbo) / 3 if len(P) < 3 else 0, 0]
            return np.concatenate([e, previo])

        s = least_squares(res, [x0, y0, z0, rumbo, 5.0, f], loss="soft_l1", f_scale=15)
        err = np.abs(proyecta(s.x, P, w, h) - O).mean()
        x, y, z, rb, cab, ff = s.x
        lon_, lat_ = geo.a_grados(x, y)
        out[n] = {"x": x, "y": y, "z": z, "rumbo": rb % 360, "cabeceo": cab, "f": ff, "ancho": w, "alto": h, "error_px": err,
                  "lat": float(lat_), "lon": float(lon_)}
        print(n, {k: round(v, 5 if k in ("lat", "lon") else 1) for k, v in out[n].items()})
        print(np.round(proyecta(s.x, P, w, h)).astype(int).tolist())
    (AQUI / "camaras.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    ajusta()
