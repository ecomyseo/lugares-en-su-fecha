"""python -X utf8 tools/agujeros.py [paso_m]
Busca agujeros en las fachadas de California: barre cada acera en alzado (s a lo largo, z hacia arriba) desde el eje de la calle y apunta
  - «reves»: lo primero que hay es una cara vuelta del revés, que el motor no pinta, y detrás no hay otra a menos de 40 cm;
  - «hueco»: una mancha pequeña que se cuela más de 80 cm rodeada por un paño continuo.
Deja datos/revision/agujeros.json y un alzado por acera y tramo en datos/revision/agujeros/ (rojo, revés; amarillo, hueco)."""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from numba import njit
from PIL import Image
from scipy.ndimage import binary_dilation, find_objects, label

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "tools"))
import cota  # noqa: E402
import geo  # noqa: E402

PX = float(sys.argv[1]) if len(sys.argv) > 1 else .04
S0, S1, ALTO = -175.0, 800.0, 42.0
FUERA = {"vegetacion", "gente", "vehiculos", "plano", "provisional", "suelo", "comun", "fondo"}
TIPOS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
ANCHO = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def glb(f):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j, d = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t, k = np.dtype(TIPOS[a["componentType"]]), ANCHO[a["type"]]
        paso = v.get("byteStride", t.itemsize * k)
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        crudo = np.frombuffer(d, np.uint8, paso * (a["count"] - 1) + t.itemsize * k, ini)
        return crudo[np.arange(a["count"])[:, None] * paso + np.arange(t.itemsize * k)].copy().view(t).reshape(a["count"], k)

    for m in j["meshes"]:
        for p in m["primitives"]:
            v = acc(p["attributes"]["POSITION"]).astype(float)
            ix = acc(p["indices"]).ravel().astype(np.int64) if "indices" in p else np.arange(len(v))
            yield np.stack([v[:, 0], -v[:, 2], v[:, 1]], -1)[ix].reshape(-1, 3, 3), j["materials"][p["material"]]["name"] if "material" in p else ""


@njit(cache=False)
def pinta(T, doble, quien, dv, dr, ql, px, s0, w, h):
    """T: (n, 3, 3) en (s, hondo, alto). dv: primera cara que se pinta; dr: primera cara del revés; ql: de quién es."""
    for i in range(len(T)):
        ax, ad, az = T[i, 0]
        bx, bd, bz = T[i, 1]
        cx, cd, cz = T[i, 2]
        det = (bx - ax) * (cz - az) - (cx - ax) * (bz - az)
        if abs(det) < 1e-10:
            continue
        frente = det > 0 or doble
        x0 = max(0, int(math.floor((min(ax, bx, cx) - s0) / px)))
        x1 = min(w - 1, int(math.ceil((max(ax, bx, cx) - s0) / px)))
        z0 = max(0, int(math.floor(min(az, bz, cz) / px)))
        z1 = min(h - 1, int(math.ceil(max(az, bz, cz) / px)))
        for v in range(z0, z1 + 1):
            z = (v + .5) * px
            for u in range(x0, x1 + 1):
                x = s0 + (u + .5) * px
                k1 = ((x - ax) * (cz - az) - (cx - ax) * (z - az)) / det
                k2 = ((bx - ax) * (z - az) - (x - ax) * (bz - az)) / det
                if k1 < -1e-6 or k2 < -1e-6 or k1 + k2 > 1 + 1e-6:
                    continue
                d = ad + k1 * (bd - ad) + k2 * (cd - ad)
                if d < 0:
                    continue
                if frente:
                    if d < dv[v, u]:
                        dv[v, u] = d
                        ql[v, u] = quien
                elif d < dr[v, u, 0]:
                    dr[v, u, 0] = d
                    dr[v, u, 1] = quien


def main():
    sal = R / "datos/revision/agujeros"
    sal.mkdir(parents=True, exist_ok=True)
    for f in sal.glob("*.jpg"):
        f.unlink()
    ss = np.arange(S0, S1, 1.0)
    w, h = int((S1 - S0) / PX), int(ALTO / PX)
    informe = []
    for lado, nom in ((1, "norte"), (-1, "sur")):
        suelo = np.array([float(cota.cota(*geo.de_calle(s, lado * 11.0))) for s in ss])
        dv = np.full((h, w), 1e6, np.float32)
        dr = np.full((h, w, 2), 1e6, np.float32)
        ql = np.full((h, w), -1, np.int32)
        nombres, total = [], 0
        for ficha in sorted((R / "salida").glob("*/instancias.json")):
            pieza = ficha.parent.name
            if pieza in FUERA:
                continue
            j = json.loads(ficha.read_text(encoding="utf-8"))
            mats = {}
            fm = ficha.parent / "materiales.json"
            if fm.exists():
                mats = json.loads(fm.read_text(encoding="utf-8"))
            for malla, lista in j.get("instancias", j).items():
                f = ficha.parent / f"{malla}.glb"
                if not lista or not f.exists():
                    continue
                for T, mat in glb(f):
                    tipo = (mats.get(mat) or {}).get("tipo", "opaco")
                    if tipo == "agua":
                        continue
                    nombres.append(f"{pieza}/{malla}|{mat}")
                    for q in lista:
                        x, y, z, g, e = q[:5]
                        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
                        V = T.reshape(-1, 3) * e
                        X, Y, Z = x + V[:, 0] * c - V[:, 1] * s, y + V[:, 0] * s + V[:, 1] * c, z + V[:, 2]
                        a, b = geo.a_calle(X, Y)
                        a, b = np.asarray(a), np.asarray(b)
                        # visto desde el eje: hacia el norte, el este queda a la derecha; hacia el sur, a la izquierda (se deja s creciente y se invierte el giro)
                        U = np.stack([a, b * lado - 7.0, Z - np.interp(a, ss, suelo) + 1.0], -1).reshape(-1, 3, 3)
                        ok = (U[:, :, 0].max(1) > S0) & (U[:, :, 0].min(1) < S1) & (U[:, :, 1].max(1) > 0) & (U[:, :, 1].min(1) < 60) & (U[:, :, 2].min(1) < ALTO)
                        U = U[ok]
                        if lado < 0:
                            U = U[:, [0, 2, 1]]
                        if len(U):
                            total += len(U)
                            pinta(U, tipo in ("recortado", "hoja", "vidrio"), len(nombres) - 1, dv, dr, ql, PX, S0, w, h)
        print(nom, len(nombres), "primitivas", total, "triángulos", flush=True)
        reves = (dv - dr[..., 0] > .4) & (dr[..., 0] < 45)
        # huecos: mancha que se cuela más de 80 cm respecto al paño que la rodea
        hueco = np.zeros_like(reves)
        prof = np.minimum(dv, 60.0)
        for paso in (0, 1):
            pass
        borde = np.zeros_like(reves)
        borde[:, 1:] |= np.abs(np.diff(prof, axis=1)) > .8
        borde[1:, :] |= np.abs(np.diff(prof, axis=0)) > .8
        la, n = label(~borde)
        for i, q in enumerate(find_objects(la), 1):
            alto, ancho = q[0].stop - q[0].start, q[1].stop - q[1].start
            if alto * PX > 1.2 or ancho * PX > 1.2 or q[0].start < 1.2 / PX:
                continue
            g = tuple(slice(max(0, k.start - 3), k.stop + 3) for k in q)
            m = la[g] == i
            an = binary_dilation(m, iterations=3) & ~binary_dilation(m, iterations=1)
            if not an.any():
                continue
            pa, yo = prof[g][an], float(np.median(prof[g][m]))
            med = float(np.median(pa))
            if yo - med > .8 and np.mean(np.abs(pa - med) < .12) > .9:
                hueco[g] |= m
        for clase, m in (("reves", reves), ("hueco", hueco)):
            gordo = binary_dilation(m, iterations=3)
            la, n = label(gordo)
            for i, q in enumerate(find_objects(la), 1):
                mm = (la[q] == i) & m[q]
                area = float(mm.sum()) * PX * PX
                if area < .004:
                    continue
                if clase == "reves":
                    quien = np.bincount(dr[q][..., 1][mm].astype(int)).argmax()
                    hondo = float(np.median(dr[q][..., 0][mm]))
                else:
                    an = binary_dilation(la[q] == i, iterations=2) & ~mm
                    v = ql[q][an]
                    v = v[v >= 0]
                    quien = np.bincount(v).argmax() if len(v) else 0
                    hondo = float(np.median(dv[q][mm]))
                informe.append({"acera": nom, "clase": clase, "s": round(S0 + (q[1].start + q[1].stop) / 2 * PX, 2), "alto": round((q[0].start + q[0].stop) / 2 * PX - 1, 2), "area": round(area, 4),
                                "t": round(lado * (hondo + 7), 2), "quien": nombres[quien]})
        # alzado para mirarlo
        paso = int(65 / PX)
        gris = np.clip(235 - (dv - 2) * 9, 25, 235)
        gris[dv > 1e5] = 0
        gy, gx = np.gradient(np.minimum(dv, 60))
        gris = np.clip(gris - np.clip(np.hypot(gx, gy) * 250, 0, 90), 0, 255).astype(np.uint8)
        im = np.stack([gris] * 3, -1)
        im[reves] = (255, 0, 0)
        im[binary_dilation(hueco, iterations=2)] = (255, 220, 0)
        for k in range(0, w, paso):
            Image.fromarray(im[::-1, k:k + paso]).save(sal / f"{nom}_{int(S0 + k * PX):04d}.jpg", quality=88)
    informe.sort(key=lambda e: -e["area"])
    (R / "datos/revision/agujeros.json").write_text(json.dumps(informe, ensure_ascii=False, indent=0), encoding="utf-8")
    suma = {}
    for e in informe:
        k = (e["clase"], e["quien"])
        a = suma.setdefault(k, [0, 0.0, e["acera"], e["s"], e["alto"]])
        a[0] += 1
        a[1] += e["area"]
    for k, a in sorted(suma.items(), key=lambda x: -x[1][1])[:60]:
        print(f"{k[0]:6} {a[0]:4} manchas {a[1]:8.2f} m2  {k[1]}  p. ej. acera {a[2]} s {a[3]} alto {a[4]}")


if __name__ == "__main__":
    main()
