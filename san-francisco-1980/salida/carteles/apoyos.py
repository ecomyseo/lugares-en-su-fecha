"""python -X utf8 salida/carteles/apoyos.py : cada rótulo contra la geometría real de las piezas vecinas.

«suelto» = ningún vértice del rótulo a menos de 0,4 m de una malla vecina; «tapado» = más de la mitad de sus caras grandes
tienen un muro a menos de 0,5 m por delante.
"""
import json
import struct
import sys

import numpy as np

import gen
from gen import RAIZ, geo

VECINAS = ("suelo", "mobiliario", "fairmont", "mark_stanford", "masonic", "catedral", "mansion", "parque", "powell_stockton",
           "stockton_grant", "old_st_marys", "plaza", "kearny", "fondo")


def leer_glb(f):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    bin_ = b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        tipo = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        paso = v.get("byteStride", 0)
        if paso and paso != k * tipo().itemsize:
            d = np.frombuffer(bin_, np.uint8, paso * a["count"], ini).reshape(a["count"], paso)[:, :k * tipo().itemsize]
            return np.frombuffer(d.tobytes(), tipo).reshape(a["count"], k)
        return np.frombuffer(bin_, tipo, a["count"] * k, ini).reshape(a["count"], k)

    tris = []

    def nodo(i, M):
        nd = j["nodes"][i]
        L = np.eye(4)
        if "matrix" in nd:
            L = np.array(nd["matrix"], float).reshape(4, 4).T
        else:
            if "scale" in nd:
                L[:3, :3] = np.diag(nd["scale"])
            if "rotation" in nd:
                x, y, z, w = nd["rotation"]
                R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
                L[:3, :3] = R @ L[:3, :3]
            if "translation" in nd:
                L[:3, 3] = nd["translation"]
        M = M @ L
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                V = acc(p["attributes"]["POSITION"]).astype(float)
                V = V @ M[:3, :3].T + M[:3, 3]
                I = acc(p["indices"]).ravel() if "indices" in p else np.arange(len(V))
                tris.append(V[I].reshape(-1, 3, 3))
        for h in nd.get("children", []):
            nodo(h, M)
    for i in j["scenes"][j.get("scene", 0)]["nodes"]:
        nodo(i, np.eye(4))
    if not tris:
        return np.zeros((0, 3, 3))
    T = np.concatenate(tris)
    return np.stack([T[..., 0], -T[..., 2], T[..., 1]], -1)     # de Y arriba a ejes del juego


def vecinas(cajas):
    """Triángulos de las piezas vecinas que caen cerca de alguna de las cajas."""
    lo = np.array([c[0] for c in cajas]) - 1.5
    hi = np.array([c[1] for c in cajas]) + 1.5
    todo, de = [], []
    for pieza in VECINAS:
        d = RAIZ / "salida" / pieza
        if not (d / "instancias.json").exists():
            continue
        inst = json.loads((d / "instancias.json").read_text(encoding="utf-8"))["instancias"]
        for nombre, lista in inst.items():
            f = d / f"{nombre}.glb"
            if not f.exists() or not lista:
                continue
            base = leer_glb(f)
            if not len(base):
                continue
            for x, y, z, giro, esc in lista:
                a = np.radians(giro)
                R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
                T = (base * esc) @ R.T + (x, y, z)
                tl, th = T.min(1), T.max(1)
                cerca = np.zeros(len(T), bool)
                for c0, c1 in zip(lo, hi):
                    cerca |= np.all((th >= c0) & (tl <= c1), 1)
                if cerca.any():
                    todo.append(T[cerca])
                    de += [pieza] * int(cerca.sum())
    return (np.concatenate(todo) if todo else np.zeros((0, 3, 3))), np.array(de)


def dist_punto_tri(p, T):
    """Distancia mínima de un punto a muchos triángulos (Ericson)."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    ab, ac, ap = b - a, c - a, p - a
    n = np.cross(ab, ac)
    L = np.linalg.norm(n, axis=1)
    ok = L > 1e-9
    n = n[ok] / L[ok, None]
    a, b, c, ab, ac, ap = a[ok], b[ok], c[ok], ab[ok], ac[ok], ap[ok]
    d = (ap * n).sum(1)
    q = p - n * d[:, None]
    dentro = np.ones(len(a), bool)
    for u, v in ((a, b), (b, c), (c, a)):
        dentro &= (np.cross(v - u, q - u) * n).sum(1) >= 0
    best = np.where(dentro, np.abs(d), 1e9)
    for u, v in ((a, b), (b, c), (c, a)):
        e = v - u
        k = np.clip(((p - u) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
        best = np.minimum(best, np.linalg.norm(u + e * k[:, None] - p, axis=1))
    return best


def rayo(o, d, T, largo):
    a, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-9
    f = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - a
    u = f * (s * h).sum(1)
    q = np.cross(s, e1)
    v = f * (q @ d)
    t = f * (e2 * q).sum(1)
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < largo)
    return (float(t[hit].min()), int(np.where(hit)[0][np.argmin(t[hit])])) if hit.any() else (None, None)


def comprobar():
    marcas = []
    puesto0 = gen.puesto

    def puesto(i, zona, antes=False):
        m = puesto0(i, zona, antes)
        marcas.append((i, m, len(m.t), antes))
        return m
    gen.puesto = puesto
    for f in gen.TODOS:
        f()
    por_id = {}
    for k, (i, m, ini, antes) in enumerate(marcas):
        fin = next((x[2] for x in marcas[k + 1:] if x[1] is m), len(m.t))
        if i not in gen.DELEGADOS and fin > ini and not antes:
            por_id.setdefault(i, []).extend(m.t[ini:fin])
    cajas = {}
    for i, tt in por_id.items():
        P = np.concatenate([t[1] for t in tt])
        cajas[i] = (P.min(0), P.max(0))
    V, de = vecinas(list(cajas.values()))
    vl, vh = V.min(1), V.max(1)
    sueltos, tapados = [], []
    for i, tt in sorted(por_id.items()):
        c0, c1 = cajas[i]
        cerca = np.all((vh >= c0 - 1.5) & (vl <= c1 + 1.5), 1)
        T, D = V[cerca], de[cerca]
        P = np.unique(np.round(np.concatenate([t[1] for t in tt]), 2), axis=0)
        mejor, quien = 9.9, "-"
        for p in P[::max(1, len(P) // 250)]:
            if not len(T):
                break
            d = dist_punto_tri(p, T)
            if len(d) and d.min() < mejor:
                mejor, quien = float(d.min()), D[min(int(d.argmin()), len(D) - 1)]
        if mejor > .4:
            sueltos.append((i, round(mejor, 2), str(quien)))
        area = lambda t: np.linalg.norm(np.cross(t[1][1] - t[1][0], t[1][2] - t[1][0]))
        caras = sorted((t for t in tt if isinstance(t[0], tuple)), key=area, reverse=True)[:24]
        n_tapadas, a_que, dist = 0, "", 0
        for t in caras:
            o = t[1].mean(0)
            n = t[2].mean(0)
            n = n / np.linalg.norm(n)
            h, idx = rayo(o + n * .004, n, T, .5) if len(T) else (None, None)
            if h is not None and D[idx] != "suelo":
                n_tapadas, a_que, dist = n_tapadas + 1, str(D[idx]), round(h, 2)
        if caras and n_tapadas > len(caras) * .5:
            tapados.append((i, f"{n_tapadas}/{len(caras)}", a_que, dist))
    print("rótulos de 1980 comprobados", len(por_id))
    print("sueltos (id, m, pieza más próxima):", sueltos)
    print("tapados (id, caras, pieza, m):", tapados)


if __name__ == "__main__":
    comprobar()
