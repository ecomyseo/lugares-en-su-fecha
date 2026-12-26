"""Rejilla de obstáculos a 0,25 m, común a vehículos, mobiliario y gente (la usan sus gen.py y comprobar.py).

Capas: duro (geometría de las demás piezas entre 0,25 y 2,2 m sobre el suelo, y huellas de edificios), agua, tronco, via (tren con 1,6 m a cada lado), calzada (asfalto calcado de 1995).
"""
import json
import math
import struct
import sys
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "tools"))
from cota import cota  # noqa: E402
import geo  # noqa: E402
import suelo_1981  # noqa: E402

X0, X1, Y0, Y1, RES = -500.0, 1010.0, -1660.0, 420.0, 0.25
NX, NY = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
MIAS = ("vehiculos", "mobiliario", "gente")
# piezas que no son obstáculo (suelo) o que se tratan aparte
FUERA = ("suelo", "comun", "arboles")


def leer(p):
    return json.loads((RAIZ / p).read_text(encoding="utf-8"))


def px(q):
    q = np.asarray(q, float).reshape(-1, 2)
    return np.round(np.c_[(q[:, 0] - X0) / RES, (Y1 - q[:, 1]) / RES] * 16).astype(np.int32)


def llena(m, q):
    cv2.fillPoly(m, [px(q)], 1, 8, 4)


def linea(m, q, ancho):
    cv2.polylines(m, [px(q)], False, 1, max(1, int(round(ancho / RES))), 8, 4)


def glb(f):
    """Triángulos (n,3,3) en ejes del juego."""
    d = Path(f).read_bytes()
    n = struct.unpack_from("<I", d, 12)[0]
    j = json.loads(d[20:20 + n])
    b = d[28 + n:]
    tipos = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

    def acc(i, comp):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = np.dtype(tipos[a["componentType"]])
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        paso = v.get("byteStride", comp * t.itemsize)
        crudo = np.frombuffer(b, np.uint8, paso * (a["count"] - 1) + comp * t.itemsize, o)
        idx = np.arange(a["count"])[:, None] * paso + np.arange(comp * t.itemsize)
        return crudo[idx].tobytes(), t

    out = []
    for me in j["meshes"]:
        for p in me["primitives"]:
            raw, t = acc(p["attributes"]["POSITION"], 3)
            V = np.frombuffer(raw, t).reshape(-1, 3).astype(float)
            raw, t = acc(p["indices"], 1)
            I = np.frombuffer(raw, t).astype(int)
            out.append(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)[I].reshape(-1, 3, 3))
    return np.concatenate(out)


def _pieza(nombre, duro, agua):
    d = RAIZ / "salida" / nombre
    f = d / "instancias.json"
    if not f.exists():
        return
    j = json.loads(f.read_text(encoding="utf-8"))
    for malla, inst in j.get("instancias", {}).items():
        g = d / f"{malla}.glb"
        es_agua = "agua" in malla
        if not g.exists() or (nombre == "suelo" and not es_agua):
            continue
        T = glb(g)
        for x, y, z, giro, esc in inst:
            a = math.radians(giro)
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            P = T * esc @ R.T + [x, y, z]
            if es_agua:
                for t in px(P[..., :2]).reshape(-1, 3, 2):
                    cv2.fillConvexPoly(agua, t, 1, 8, 4)
                continue
            c = P.mean(1)
            s = cota(c[:, 0], c[:, 1])
            ok = (P[..., 2].max(1) > s + .25) & (P[..., 2].min(1) < s + 2.2)
            for t in px(P[ok][..., :2]).reshape(-1, 3, 2):
                cv2.fillConvexPoly(duro, t, 1, 8, 4)
                cv2.polylines(duro, [t], True, 1, 1, 8, 4)


def construir():
    capas = {k: np.zeros((NY, NX), np.uint8) for k in ("duro", "agua", "tronco", "via", "calzada")}
    duro, agua, tronco, via, calzada = capas.values()
    for d in sorted((RAIZ / "salida").iterdir()):
        if d.is_dir() and d.name not in MIAS and d.name not in FUERA:
            _pieza(d.name, duro, agua)
    _pieza("suelo", duro, agua)
    for e in leer("datos/inventario.json")["elementos"]:
        if e["tipo"] in ("edificio", "museo", "cupula", "cono_de_vidrio", "pabellon", "gradas", "obra") and e.get("poligono_local") and e.get("estado_1981") != "no_existia":
            llena(duro, e["poligono_local"])
    h = RAIZ / "salida/zoo/huellas.json"
    if h.exists():
        def anillos(o):
            if isinstance(o, list) and len(o) > 2 and isinstance(o[0], list) and len(o[0]) >= 2 and isinstance(o[0][0], (int, float)):
                yield o
            elif isinstance(o, (list, dict)):
                for v in (o.values() if isinstance(o, dict) else o):
                    yield from anillos(v)
        for q in anillos(json.loads(h.read_text(encoding="utf-8"))):
            llena(duro, [p[:2] for p in q])
    for k, d in leer("datos/lago_1995.json")["elementos"].items():
        if d.get("cerrado"):
            llena(agua if "isla" not in k else np.zeros_like(agua), [geo.a_local(*p) for p in d["puntos"]])
    A = leer("salida/arboles/instancias.json")
    for malla, inst in A["instancias"].items():
        if malla.startswith(("mata", "seto")):
            continue
        for x, y, z, giro, esc in inst:
            cv2.circle(tronco, tuple(px([x, y])[0]), int(max(.25, .35 * esc) / RES * 16), 1, -1, 8, 4)
    for t in leer("datos/trafico.json")["trenes"]:
        linea(via, [p[:2] for p in t["puntos"]], 3.2)
    for t in leer("datos/tren_1994.json")["tramos"]:
        linea(via, [p[:2] for p in t["xy"]], 3.2)
    c = suelo_1981.calco_1981(leer("datos/suelo/calco_1995.json"))
    for z in suelo_1981.APARCAMIENTOS:
        llena(calzada, z["poligono"]) if z["clase"] == "asfalto" else None
    for l in c["lineas"]:
        if l["clase"] == "asfalto":
            linea(calzada, l["puntos"], l["ancho"])
    # el andén de la estación está alzado: ahí solo estorba lo que sube 0,25 m por encima de él
    zs = leer("salida/tren/recorrido.json")["puntos"][0][2] - .02
    T = glb(RAIZ / "salida/tren/estacion.glb")
    anden = np.zeros_like(duro)
    ok = (T[..., 2].max(1) > zs + .25) & (T[..., 2].min(1) < zs + 1.8)
    for t in px(T[ok][..., :2]).reshape(-1, 3, 2):
        cv2.fillConvexPoly(anden, t, 1, 8, 4)
        cv2.polylines(anden, [t], True, 1, 1, 8, 4)
    capas["anden"] = anden
    return capas


def rect(x, y, giro, largo, ancho):
    a = math.radians(giro)
    u, v = np.array([math.cos(a), math.sin(a)]) * largo / 2, np.array([-math.sin(a), math.cos(a)]) * ancho / 2
    c = np.array([x, y])
    return np.array([c + u + v, c - u + v, c - u - v, c + u - v])


def disco(x, y, r, n=10):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.c_[x + r * np.cos(t), y + r * np.sin(t)]


def choca(capas, poli, cuales):
    """Primera capa de `cuales` que pisa el polígono convexo, o None."""
    p = px(poli)
    lo = np.maximum(p.min(0) // 16 - 1, 0)
    hi = np.minimum(p.max(0) // 16 + 2, [NX, NY])
    if (hi <= lo).any():
        return "fuera"
    m = np.zeros((hi[1] - lo[1], hi[0] - lo[0]), np.uint8)
    cv2.fillConvexPoly(m, p - lo.astype(np.int32) * 16, 1, 8, 4)
    for c in cuales:
        if (capas[c][lo[1]:hi[1], lo[0]:hi[0]] & m).any():
            return c
    return None


def se_pisan(a, b):
    """Dos polígonos convexos (ejes separadores)."""
    for P in (a, b):
        for i in range(len(P)):
            e = P[(i + 1) % len(P)] - P[i]
            n = np.array([-e[1], e[0]])
            pa, pb = a @ n, b @ n
            if pa.max() < pb.min() or pb.max() < pa.min():
                return False
    return True


class Sitios:
    """Huellas ya ocupadas por las tres piezas."""

    def __init__(self):
        self.L = []

    def libre(self, poli):
        c, r = poli.mean(0), np.linalg.norm(poli - poli.mean(0), axis=1).max()
        return not any(np.hypot(*(c - c2)) < r + r2 and se_pisan(poli, p2) for p2, c2, r2 in self.L)

    def pon(self, poli):
        c = poli.mean(0)
        self.L.append((poli, c, np.linalg.norm(poli - c, axis=1).max()))

    def cargar(self, fichero):
        f = RAIZ / fichero
        if f.exists():
            for p in json.loads(f.read_text(encoding="utf-8")):
                self.pon(np.array(p["poli"]))


def busca(capas, sitios, x, y, hacer, cuales, radio=2.0, paso=.25):
    """Sitio libre más cercano a (x, y). hacer(x, y) -> polígono de la huella."""
    n = int(radio / paso)
    cand = sorted(((i * paso, j * paso) for i in range(-n, n + 1) for j in range(-n, n + 1)), key=lambda d: d[0] ** 2 + d[1] ** 2)
    for dx, dy in cand:
        if dx * dx + dy * dy > radio * radio:
            break
        p = hacer(x + dx, y + dy)
        if not choca(capas, p, cuales) and sitios.libre(p):
            return x + dx, y + dy, p
    return None
