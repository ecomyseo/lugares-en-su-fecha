"""Lee los GLB exportados por la versión de Unreal (solo lectura) y los pasa a los ejes del juego (x este, y norte, z arriba)."""
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

VIEJO = Path("D:/dev/plaza-lafayette/datos/unreal")
TEXTURAS = Path("D:/dev/plaza-lafayette/datos/tex")


def lin_a_hex(c):
    c = np.clip(np.asarray(c, float)[:3], 0, 1)
    s = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    return "#" + "".join(f"{int(round(v * 255)):02x}" for v in s)


def media_tex(nombre):
    a = np.asarray(Image.open(TEXTURAS / f"{nombre}.png").convert("RGB").resize((64, 64)), float) / 255
    return "#" + "".join(f"{int(round(v * 255)):02x}" for v in a.reshape(-1, 3).mean(0))


def media_lineal(a):
    s = np.asarray(a, float) / 255
    s = np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
    return [round(float(v), 4) for v in s.reshape(-1, 3).mean(0)]


def lee(fichero):
    """[(malla, material, color del material o None, P (n,3,3), N (n,3,3), UV (n,3,2) o None)]"""
    b = Path(fichero).read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    dat = b[20 + n + 8:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        tipo = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        paso = v.get("byteStride", 0)
        ancho = np.dtype(tipo).itemsize * k
        if paso and paso != ancho:
            crudo = b"".join(dat[ini + q * paso:ini + q * paso + ancho] for q in range(a["count"]))
            return np.frombuffer(crudo, tipo).reshape(a["count"], k)
        return np.frombuffer(dat, tipo, a["count"] * k, ini).reshape(a["count"], k)

    def ejes(v):
        return np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]).astype(float)

    res = []
    for nodo in j["nodes"]:
        if "mesh" not in nodo:
            continue
        m = j["meshes"][nodo["mesh"]]
        for p in m["primitives"]:
            i = acc(p["indices"]).ravel().astype(np.int64)
            P = ejes(acc(p["attributes"]["POSITION"]))[i].reshape(-1, 3, 3)
            N = ejes(acc(p["attributes"]["NORMAL"]))[i].reshape(-1, 3, 3)
            uv = p["attributes"].get("TEXCOORD_0")
            UV = None if uv is None else acc(uv).astype(float)[i].reshape(-1, 3, 2)
            mat = j["materials"][p["material"]] if "material" in p else {"name": "?"}
            col = mat.get("pbrMetallicRoughness", {}).get("baseColorFactor")
            res.append((m.get("name", nodo.get("name")), mat["name"], col, P, N, UV))
    return res


def piezas(P, paso=200):
    """Número de pieza suelta (vértices soldados) de cada triángulo, de 0 en adelante."""
    q = np.round(P.reshape(-1, 3) * paso).astype(np.int64)
    _, v = np.unique(q, axis=0, return_inverse=True)
    T = v.ravel().reshape(-1, 3)
    nv = T.max() + 1
    i = np.concatenate([T[:, 0], T[:, 1]])
    k = np.concatenate([T[:, 1], T[:, 2]])
    _, et = connected_components(coo_matrix((np.ones(len(i)), (i, k)), (nv, nv)), directed=False)
    return np.unique(et[T[:, 0]], return_inverse=True)[1].ravel()


def cajas_de(P, et):
    """Caja (mínimo y máximo) de cada pieza suelta."""
    n = et.max() + 1
    lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
    for k in range(3):
        np.minimum.at(lo, et, P[:, k])
        np.maximum.at(hi, et, P[:, k])
    return lo, hi


def limpia_fachada(nombre, im):
    """Quita de las fotos pegadas lo de hoy: banderas, rótulo de 1994 y farolas del Tribunal."""
    if nombre != "fachada_corte_oeste":
        return im
    import cv2
    a = np.array(im.convert("RGB"))
    m = np.zeros(a.shape[:2], np.uint8)
    k = a.shape[1] / 2048

    def caja(x0, y0, x1, y1):
        m[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)] = 255
    for x0, y0, x1, y1 in ((215, 400, 340, 442), (665, 436, 1280, 480), (1895, 415, 2030, 448), (775, 500, 1180, 576)):
        caja(x0, y0, x1, y1)                                         # banderolas y rótulo «John Minor Wisdom»
    for x0, y0, x1, y1 in ((35, 440, 66, 705), (1408, 425, 1475, 705)):
        caja(x0, y0, x1, y1)                                         # farolas de hoy
    return Image.fromarray(cv2.inpaint(a, m, 5, cv2.INPAINT_TELEA))
