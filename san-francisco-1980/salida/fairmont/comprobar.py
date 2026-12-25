"""Comprobaciones de la pieza «fairmont»: python -X utf8 salida/fairmont/comprobar.py
Objetos, apoyo en el suelo, cotas frente al láser, triángulos, ranuras y caras del revés (con todas las mallas juntas)."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from comun import *  # noqa: E402,F403
from kit import Arbol, comunes  # noqa: E402


def lee(f):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    bin_ = b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        paso = v.get("byteStride", 0)
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        if paso and paso != k * t().itemsize:
            return np.array([np.frombuffer(bin_, t, k, ini + paso * r) for r in range(a["count"])])
        return np.frombuffer(bin_, t, a["count"] * k, ini).reshape(-1, k)
    T, ranuras = [], []
    for m in j["meshes"]:
        for p in m["primitives"]:
            P = acc(p["attributes"]["POSITION"]).astype(float)
            P = np.column_stack([P[:, 0], -P[:, 2], P[:, 1]])          # de «y arriba» a los ejes del juego
            i = acc(p["indices"]).ravel() if "indices" in p else np.arange(len(P))
            T.append(P[i].reshape(-1, 3, 3))
            ranuras.append(j["materials"][p["material"]]["name"])
    return np.concatenate(T), ranuras


def main():
    inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
    mallas, tri, malas = {}, np.zeros(3, int), set()
    for nombre in inst["mallas"]:
        for n in range(3):
            T, ranuras = lee(AQUI / f"{nombre}{'' if not n else f'_lod{n}'}.glb")
            tri[n] += len(T)
            malas |= {r for r in ranuras if r not in comunes()}
            if not n:
                mallas[nombre] = T
    print("triángulos por nivel:", tri.tolist(), "| nivel 0 dentro de 220.000:", bool(tri[0] <= 220000))
    print("ranuras que no existen:", sorted(malas) or "ninguna")

    V = np.concatenate([T.reshape(-1, 3) for T in mallas.values()])
    S, Tt = geo.a_calle(V[:, 0], V[:, 1])
    print("apoyo (z más baja de lo construido frente a la acera; negativo = enterrado, no flota):")
    for nombre, s0, s1, t, dt in (("California", 171, 281, 14.2, -1.6), ("Mason", 169.5, 169.5, None, -.8)):
        peor = -9
        for k in range(40):
            if t is None:
                tt = 15 + k * 2.1
                cerca = (np.abs(S - 171) < 3) & (np.abs(Tt - tt) < 1.6)
                z = suelo(169.0, tt)
            else:
                s = s0 + (s1 - s0) * k / 39
                cerca = (np.abs(S - s) < 1.6) & (np.abs(Tt - t) < 2.0)
                z = suelo(s, t + dt)
            if cerca.any():
                peor = max(peor, float(V[cerca, 2].min() - z))
        print(f"   {nombre}: peor caso {peor:+.2f} m")

    f = np.load("D:/dev/san-francisco-1980/datos/base/tejados.npz")["z10"]

    def laser(s, t):
        return float(np.median(f[int((108 - t - .6) * 10):int((108 - t + .6) * 10), int((s + 85 - .6) * 10):int((s + 85 + .6) * 10)]))

    def alto(s0, s1, t0, t1, tope=1e9):
        m = (S > s0) & (S < s1) & (Tt > t0) & (Tt < t1) & (V[:, 2] < tope)
        return float(V[m, 2].max())
    print("cornisas y petos frente al láser (modelo / láser / diferencia):")
    for nombre, caja_, punto in (("cornisa sur", (190, 210, 13.5, 15.2), (200, 15.8)), ("cornisa Mason", (170, 171, 80, 99), (171, 90)),
                                 ("anexo KSFO", (245, 260, 14.5, 16), (252, 16)), ("ladrillo esquina", (270, 280, 14, 15), (275, 16)),
                                 ("torre", (265, 278, 76, 80), (272, 82))):
        a, b = alto(*caja_), laser(*punto)
        print(f"   {nombre}: {a:.2f} / {b:.2f} / {a - b:+.2f}")

    obj = json.loads(Path("D:/dev/san-francisco-1980/datos/objetos.json").read_text(encoding="utf-8"))
    obj = obj if isinstance(obj, list) else obj["objetos"]
    ajenos = {"FM-161": "carteles (toldo Canlis', RO-014)", "FM-162": "carteles (asta, RO-013)"}
    mios = {"FM-096": "california+mason+norte_este+cornisa", "FM-097": "portico", "FM-167": "cuerpo_powell", "FM-168": "pabellon", "FM-169": "torre",
            "FM-160": "basamento", "FM-170": "torre", "FM-157": "explanada"}
    si = [o["id"] for o in obj if o.get("pieza") == "fairmont" and o.get("en_1980") == "si"]
    print("objetos «si»:", len(si), "| sin poner:", [i for i in si if i not in mios and i not in ajenos] or "ninguno", "| de otra pieza:", [i for i in si if i in ajenos])

    A = Arbol(V.reshape(-1, 3, 3))
    lo, hi = V.min(0), V.max(0)
    r = np.random.default_rng(1)
    D = r.normal(size=(20000, 3))
    D[:, 2] = -np.abs(D[:, 2]) * .35
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    P = lo + r.random((20000, 3)) * (hi - lo)
    t, c = A.lanza(P - D * (np.linalg.norm(hi - lo) + 1), D, 1e4)
    print(f"caras del revés vistas desde fuera, todo junto: {np.mean(c < -1):.1%}")


if __name__ == "__main__":
    main()
