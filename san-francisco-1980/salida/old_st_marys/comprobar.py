"""Comprueba que ningún muro ni tejado tapa las esferas del reloj.   python -X utf8 salida/old_st_marys/comprobar.py

Lanza rayos desde puntos de la calle (a la altura de los ojos) al centro y a ocho puntos del borde de cada esfera,
contra las mallas exportadas de la pieza (y las que se den como argumentos: rutas de GLB sin instanciar).
Sale con código 1 si algo se cruza. La esfera norte solo se ve desde lejos en Grant: se informa, no hace fallar.
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
sys.path.insert(0, "D:/dev/san-francisco-1980/salida/old_st_marys")
import cota  # noqa: E402
import geo  # noqa: E402
import gen  # noqa: E402

AQUI = Path(__file__).resolve().parent


def triangulos(ruta):
    """GLB escrito por kit.py -> (n, 3, 3) en ejes del juego."""
    b = Path(ruta).read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    dat = b[20 + n + 8:]

    def lee(i, tipo, col):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        return np.frombuffer(dat, tipo, a["count"] * col, v["byteOffset"]).reshape(a["count"], col)
    T = []
    for p in j["meshes"][0]["primitives"]:
        P = lee(p["attributes"]["POSITION"], np.float32, 3).astype(float)
        P = np.column_stack([P[:, 0], -P[:, 2], P[:, 1]])
        T.append(P[lee(p["indices"], np.uint32, 1).reshape(-1, 3)])
    return np.concatenate(T)


def primer_cruce(o, d, a, e1, e2):
    """Möller-Trumbore: parámetro (0..1 sobre d) del primer triángulo cruzado, o 1."""
    p = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, p)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - a
    u = np.einsum("ij,ij->i", s, p) * inv
    q = np.cross(s, e1)
    v = (q @ d) * inv
    t = np.einsum("ij,ij->i", q, e2) * inv
    ok &= (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-4) & (t < 1)
    return float(t[ok].min()) if ok.any() else 1.0


def ojo(s, t):
    x, y = map(float, geo.de_calle(s, t))
    return np.array([x, y, float(cota.cota(x, y)) + 1.65])


# cara del reloj -> (marco de la torre, mitad del ancho, puestos de la calle (s, t), obligatoria)
CARAS = {
    "sur": ((597.9, 17.9, "sur"), 3.4, [(601, -8), (585, -8), (610, -9), (575, -10), (590, 9)], True),
    "oeste": ((597.9, 25.0, "oeste"), 3.55, [(583, -8), (575, -10), (560, -8), (582, 10), (587, 6)], True),
    "este": ((604.7, 17.9, "este"), 3.55, [(660, -8), (660, -10), (645, -8), (630, -9)], True),
    "norte": ((604.7, 25.0, "norte"), 3.4, [(588, 110), (586, 130)], False),
}


def main():
    T = np.concatenate([triangulos(r) for r in [AQUI / "old_torre.glb", AQUI / "old_iglesia.glb", AQUI / "old_casa_parroquial.glb", *sys.argv[1:]]])
    a, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    fallos = 0
    for nombre, (mk, am, puestos, obligada) in CARAS.items():
        f = gen.marco(*mk)
        r = gen.R_RELOJ * .86
        blancos = [(am, gen.B_RELOJ)] + [(am + r * math.cos(k * math.pi / 4), gen.B_RELOJ + r * math.sin(k * math.pi / 4)) for k in range(8)]
        for s, t in puestos:
            o = ojo(s, t)
            tapados = 0
            for u, v in blancos:
                p = f.p(u, v, .24)                 # justo delante de la esfera y sus agujas
                if primer_cruce(o, p - o, a, e1, e2) < 1.0:
                    tapados += 1
            print("reloj %-5s desde s %3d t %4d: %d de %d puntos tapados" % (nombre, s, t, tapados, len(blancos)))
            if tapados and obligada:
                fallos += 1
    if fallos:
        print("FALLO: %d puestos con la esfera tapada" % fallos)
        return 1
    print("BIEN: los relojes sur, oeste y este se ven enteros")
    return 0


if __name__ == "__main__":
    sys.exit(main())
