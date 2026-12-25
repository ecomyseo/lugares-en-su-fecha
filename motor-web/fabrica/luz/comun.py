"""Lo común al cielo y a las sondas: zona, centro, sol y luz.json."""
import json
import math
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent


def leer(f):
    return json.loads(Path(f).read_text(encoding="utf-8-sig"))


def zona(nombre=None):
    z = leer(nombre or AQUI / "zona.json")
    z["web"], z["salida"] = Path(z["web"]), Path(z["salida"])
    z["datos"], z["trabajo"] = z["web"] / "datos", AQUI / "_trabajo" / z["nombre"]
    (z["datos"] / "luz").mkdir(parents=True, exist_ok=True)
    z["trabajo"].mkdir(parents=True, exist_ok=True)
    mundo = z["datos"] / "mundo.json"
    mundo = mundo if mundo.exists() else z["web"] / "zona.json"
    if mundo.exists():                        # las rejillas van relativas al centro que usa la fábrica
        z["centro"] = leer(mundo)["centro"]
    return z


def hacia_sol(z):
    a, h = math.radians(z["sol"]["azimut"]), math.radians(z["sol"]["altura"])
    return np.array([math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)])


def escribir_luz(z, rejillas=None):
    """luz.json: el sol sale de cielo.json (lo deja cielo.py) y las rejillas, en coordenadas del juego, del horneado."""
    c = leer(z["trabajo"] / "cielo.json")
    f = z["datos"] / "luz" / "luz.json"
    if rejillas is None:
        g = z["trabajo"] / "rejillas.json"
        rejillas = leer(g) if g.exists() else []
    d = {"sol": {"dir": [round(float(v), 6) for v in hacia_sol(z)], "color": c["sol"]},
         "exposicion": z["exposicion"],
         "niebla": {"color": c["niebla"], "densidad": z["niebla_densidad"], "altura": z["niebla_altura"]},
         "cielo": {"f": "luz/cielo.hdr"},
         "rejillas": [{**r, "origen": r["origen"] if z.get("marco") else [round(r["origen"][i] - z["centro"][i], 4) for i in range(3)]} for r in rejillas]}
    if z.get("marco"):                        # rejillas en ejes de calle: (s, t, altura sobre el suelo)
        d["marco"] = z["marco"]
    f.write_text(json.dumps(d, indent=1), encoding="utf-8")


def al_mundo(z, P):
    """De los ejes de las rejillas a los del juego. Con marco, P es (s, t, altura) y el suelo sale de perfil.bin; sin él, ya está."""
    m = z.get("marco")
    if not m:
        return P
    f = m["perfil"]
    ns, nt = f["n"]
    a = np.fromfile(z["datos"] / f["f"], "<f4").reshape(nt, ns)
    u = np.clip((P[:, 0] - f["origen"][0]) / f["paso"], 0, ns - 1.001)
    v = np.clip((P[:, 1] - f["origen"][1]) / f["paso"], 0, nt - 1.001)
    i, j = u.astype(int), v.astype(int)
    fu, fv = u - i, v - j
    suelo = (a[j, i] * (1 - fu) + a[j, i + 1] * fu) * (1 - fv) + (a[j + 1, i] * (1 - fu) + a[j + 1, i + 1] * fu) * fv
    x = P[:, 0] * m["cos"] - P[:, 1] * m["sen"] + m["origen"][0] + z["centro"][0]
    y = P[:, 0] * m["sen"] + P[:, 1] * m["cos"] + m["origen"][1] + z["centro"][1]
    return np.stack([x, y, P[:, 2] + suelo + z["centro"][2]], -1)


def guardar_rejilla(z, r, ab):
    """ab: (nz, ny, nx, 3 canales, 4) con (a, bx, by, bz)."""
    np.ascontiguousarray(np.moveaxis(ab, 3, 0)).astype("<f2").tofile(z["datos"] / r["f"])


def leer_rejilla(z, r):
    nx, ny, nz = r["n"]
    return np.moveaxis(np.fromfile(z["datos"] / r["f"], "<f2").reshape(3, nz, ny, nx, 4), 0, 3).astype(np.float32)
