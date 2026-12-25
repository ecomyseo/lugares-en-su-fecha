"""Entorno (1980): el Brooklyn vecino, del borde del suelo jugable (760 m) al borde del suelo de fondo.
    python -I salida/entorno/gen.py
Antes: python -I descargar.py. Escribe tex/, los .glb, instancias.json y materiales.json de salida/entorno."""
import json
import math
import struct
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, "D:/dev/verrazano-1980/tools")
import geo  # noqa: E402

AQUI = Path(__file__).resolve().parent
TEX = AQUI / "tex"
TRAB = AQUI / "_trabajo"
SAL = AQUI.parent
DAT = geo.DL / "entorno"
BLENDER = "D:/dev/blender/blender-4.2.3-windows-x64/blender.exe"
rng = np.random.default_rng(1980)
DENTRO = 760.0
X0, Y0, X1, Y1 = -1200.0, -2700.0, 2700.0, 2700.0          # el mismo rectángulo que ocupaba el suelo de fondo
PIE = geo.PIE
T1 = np.array([-369.9, -264.3])


def cheb(x, y):
    return np.maximum(np.abs(x), np.abs(y))


def caida(x, y):
    """Curvatura de la Tierra, entrando poco a poco para no hacer escalón en 760 m."""
    w = np.clip((cheb(x, y) - 760) / 840, 0, 1)
    return 0.87 * (x * x + y * y) / (2 * 6371000.0) * w * w * (3 - 2 * w)


# ====================================================================== terreno
_dem = np.asarray(Image.open(DAT / "terreno.tif"), np.float32)
_dem = np.where(np.abs(_dem) > 180, -1.6, _dem)
_dem = ndimage.gaussian_filter(ndimage.median_filter(_dem, 3), 0.8)
DX0, DY1, DPASO = -1300.0, 2800.0, 2.0
with np.load(SAL / "suelo/_trabajo/trabajo.npz") as f:
    _S = f["S"].astype(np.float32)                           # terreno del suelo jugable, 0,5 m


def dem(x, y):
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    return ndimage.map_coordinates(_dem, [(DY1 - y) / DPASO - 0.5, (x - DX0) / DPASO - 0.5], order=1, mode="nearest")


def alt_s(x, y):
    return ndimage.map_coordinates(_S, [(DENTRO - y) / 0.5 - 0.5, (x + DENTRO) / 0.5 - 0.5], order=1, mode="nearest")


_t = np.arange(-DENTRO, DENTRO + 1, 2.0)
_borde = np.concatenate([np.column_stack([_t, np.full_like(_t, s * DENTRO)]) for s in (-1, 1)] +
                        [np.column_stack([np.full_like(_t, s * DENTRO), _t]) for s in (-1, 1)])
_dz = alt_s(_borde[:, 0], _borde[:, 1]) - dem(_borde[:, 0], _borde[:, 1])
_arbol_borde = cKDTree(_borde)


def H(x, y):
    """Terreno (sin bordillo) en metros locales, casado con el suelo jugable en el borde."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    z = dem(x, y)
    cerca = cheb(x, y) < DENTRO + 45
    if cerca.any():
        d, i = _arbol_borde.query(np.column_stack([x[cerca], y[cerca]]))
        z[cerca] += _dz[i] * np.clip(1 - d / 40.0, 0, 1)
    return z


# ====================================================================== datos
def cargar(nombre):
    return json.loads((DAT / f"{nombre}.geojson").read_text(encoding="utf-8"))["features"]


def poligonos(nombre):
    for f in cargar(nombre):
        if f["geometry"]:
            for poli in geo.anillos(f["geometry"]):
                yield f["properties"], poli


OSM = []
for e in json.loads((DAT / "osm.json").read_text(encoding="utf-8"))["elements"]:
    g = e.get("geometry")
    if g and len(g) > 1:
        x, y = geo.a_local(np.array([q["lon"] for q in g]), np.array([q["lat"] for q in g]))
        OSM.append((e.get("tags", {}), np.column_stack([x, y])))
EJES = []
for f in cargar("ejes"):
    p, g = f["properties"], f["geometry"]
    if g:
        ancho = float(p.get("streetwidth") or 30) * PIE
        for l in geo.lineas(g):
            EJES.append((str(p.get("rw_type")), max(ancho, 5.0), (p.get("stname_label") or "").upper(), np.asarray(l)[:, :2]))

# ====================================================================== mapa de clases a 1 m
(AGUA, CALZADA, ACERA, CESPED, TIERRA, HORMIGON, APARC, SENDA, CALLE9, GREEN, ARENA, PISTA, PASEO, CARRIL) = range(14)
W, Hh = int(X1 - X0), int(Y1 - Y0)


def px(p):
    return np.round(np.column_stack([(p[:, 0] - X0) * 8, (Y1 - p[:, 1]) * 8])).astype(np.int32)


def llena(im, poli, v):
    cv2.fillPoly(im, [px(a) for a in poli], v, cv2.LINE_8, 3)


def traza(im, p, ancho, v):
    cv2.polylines(im, [px(p)], False, v, max(int(round(ancho)), 1), cv2.LINE_8, 3)


def clases():
    gx, gy = np.meshgrid(X0 + 0.5 + np.arange(W), Y1 - 0.5 - np.arange(Hh))
    z = H(gx.ravel(), gy.ravel()).reshape(gx.shape)
    tierra = z > 0.35
    et, n = ndimage.label(tierra)
    tam = ndimage.sum(tierra, et, np.arange(n + 1))
    tierra &= tam[et] > 1500
    T = np.where(tierra, CESPED, AGUA).astype(np.uint8)
    for t, q in OSM:
        cerrado = len(q) > 3 and np.allclose(q[0], q[-1])
        golf = t.get("golf")
        if golf and cerrado:
            llena(T, [q], {"fairway": CALLE9, "green": GREEN, "tee": GREEN, "bunker": ARENA}.get(golf, CALLE9))
        elif t.get("leisure") == "pitch" and cerrado:
            llena(T, [q], PISTA if t.get("sport") in ("tennis", "basketball", "handball") else CALLE9)
            if t.get("sport") in ("baseball", "softball"):
                campo, cuadro = np.zeros_like(T), np.zeros_like(T)
                llena(campo, [q], 1)
                casa_ = q[np.argmax(np.hypot(*(q - q[:-1].mean(0)).T))]
                cv2.circle(cuadro, tuple(int(v) for v in px(casa_[None])[0]), 26 * 8, 1, -1, cv2.LINE_8, 3)
                T[(campo > 0) & (cuadro > 0)] = TIERRA
        elif t.get("leisure") == "playground" and cerrado:
            llena(T, [q], HORMIGON)
        elif t.get("railway") in ("rail", "subway") and not t.get("tunnel"):
            traza(T, q, 5, TIERRA)
    for _, poli in poligonos("aparcamientos"):
        llena(T, poli, APARC)
    calz = np.zeros_like(T)
    for _, poli in poligonos("calzada"):
        llena(calz, poli, 1)
    rapida = np.zeros_like(T)
    for tipo, ancho, _, p in EJES:
        if tipo in ("2", "9"):
            traza(rapida, p, 36, 1)
    acera = (cv2.dilate(calz, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0) & (calz == 0) & (rapida == 0) & (T != AGUA)
    T[acera] = ACERA
    for t, q in OSM:
        h = t.get("highway")
        if h in ("footway", "path", "cycleway", "pedestrian", "steps") and t.get("footway") not in ("sidewalk", "crossing") and not t.get("bridge"):
            senda = np.zeros_like(T)
            traza(senda, q, 3, 1)
            T[(senda > 0) & (T != AGUA) & (calz == 0)] = SENDA
    T[calz > 0] = CALZADA
    for p, poli in poligonos("medianas"):
        llena(T, poli, HORMIGON)
    paseo(T)
    return T


LINEAS = []


def lineas_de_orilla(T):
    """La línea del agua de los dos tramos de paseo, del borde del suelo jugable hacia fuera, con la normal tierra adentro."""
    if LINEAS:
        return LINEAS
    tierra = T != AGUA

    def suaviza(v, union):
        """Alisa la línea de la costa; el arranque es el de la pieza suelo y se despega de él poco a poco."""
        v = ndimage.gaussian_filter1d(ndimage.median_filter(v, 15), 6)
        n = len(union)
        v[n:] += (union[-1] - v[n]) * np.clip(1 - np.arange(len(v) - n) / 80.0, 0, 1)
        v[:n] = union
        return v

    with np.load(SAL / "suelo/_trabajo/paseo.npz") as f:
        C = f["C"]
    # noroeste: primer píxel de tierra de cada fila, hasta el final del rectángulo
    ys = np.arange(758.0, 2650.0, 2.0)
    xs = np.array([X0 + 0.5 + np.argmax(tierra[int(Y1 - y)]) for y in ys])
    c = C[(C[:, 0] < -450) & (C[:, 1] > 700)]
    c = c[np.argsort(c[:, 1])]
    xs = suaviza(xs, np.interp(ys[ys <= c[-1, 1]], c[:, 1], c[:, 0]))
    no = np.column_stack([xs, ys])
    # sureste: último píxel de tierra de cada columna, hasta Bay Parkway
    xs = np.arange(760.0, 2650.0, 2.0)
    ys = np.array([Y1 - 0.5 - (Hh - 1 - np.argmax(tierra[::-1, int(x - X0)])) for x in xs])
    c = C[C[:, 0] > 700]
    c = c[np.argsort(c[:, 0])]
    ys = suaviza(ys, np.interp(xs[xs <= c[-1, 0]], c[:, 0], c[:, 1]))
    se = np.column_stack([xs, ys])
    LINEAS.extend((no, se))
    return LINEAS


def franja(p, a, b, lado):
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-6)
    n = np.column_stack([-d[:, 1], d[:, 0]]) * lado
    return p + n * a, p + n * b


T_RAYA = 0.46 + 0.44 * (5.2 - 0.46)          # paseo estrecho del sureste: el carril es el lado de tierra adentro


def paseo(T):
    no, se = lineas_de_orilla(T)
    for p, lado in ((no, -1), (se, 1)):
        ia, ib = franja(p, -12.0, 0.0, lado)
        for k in range(len(p) - 1):
            cv2.fillConvexPoly(T, px(np.array([ia[k], ia[k + 1], ib[k + 1], ib[k]])), AGUA, cv2.LINE_8, 3)
    for p, lado, bandas in ((no, -1, ((0.0, 5.8, PASEO), (5.8, 7.7, HORMIGON), (7.7, 11.4, CARRIL), (11.4, 14.0, CESPED))),
                            (se, 1, ((0.0, T_RAYA, PASEO), (T_RAYA, 5.2, CARRIL), (5.2, 7.5, CESPED)))):
        for a, b, clase in bandas:
            ia, ib = franja(p, a, b, lado)
            for k in range(len(p) - 1):
                cv2.fillConvexPoly(T, px(np.array([ia[k], ia[k + 1], ib[k + 1], ib[k]])), clase, cv2.LINE_8, 3)


# ====================================================================== salida glb
def escribe_glb(ruta, partes):
    """partes: {material: (pos, uv_gltf, color)} en metros con z arriba y origen ya restado."""
    bin_, vistas, accs, prims, mats = bytearray(), [], [], [], []

    def acc(a, tipo):
        vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": a.nbytes, "target": 34962})
        bin_.extend(a.tobytes())
        d = {"bufferView": len(vistas) - 1, "componentType": 5126, "count": len(a), "type": tipo}
        if tipo == "VEC3":
            d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accs.append(d)
        return len(accs) - 1

    total = 0
    for mat, (P, U, C) in partes.items():
        p = np.asarray(P, np.float64).reshape(-1, 3)
        p = np.column_stack([p[:, 0], p[:, 2], -p[:, 1]]).astype(np.float32)
        t = p.reshape(-1, 3, 3)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        largo = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.where(largo > 1e-9, n / np.maximum(largo, 1e-9), (0, 1, 0))
        n = np.repeat(n, 3, axis=0).astype(np.float32)
        col = np.ones((len(p), 4), np.float32)
        col[:, :3] = np.clip(np.asarray(C, np.float32).reshape(-1, 3), 0, 4)
        mats.append({"name": mat, "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.85}})
        prims.append({"attributes": {"POSITION": acc(p, "VEC3"), "NORMAL": acc(n, "VEC3"),
                                     "TEXCOORD_0": acc(np.asarray(U, np.float32).reshape(-1, 2), "VEC2"), "COLOR_0": acc(col, "VEC4")},
                      "material": len(mats) - 1})
        total += len(p) // 3
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": ruta.stem}],
         "meshes": [{"name": ruta.stem, "primitives": prims}], "materials": mats, "accessors": accs, "bufferViews": vistas,
         "buffers": [{"byteLength": len(bin_)}]}
    s = json.dumps(j).encode()
    s += b" " * (-len(s) % 4)
    ruta.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(s) + len(bin_)) + struct.pack("<II", len(s), 0x4E4F534A) + s
                     + struct.pack("<II", len(bin_), 0x004E4942) + bytes(bin_))
    return total


class Capa:
    """Geometría repartida en celdas, con un juego por nivel de detalle."""

    def __init__(self, nombre):
        self.nombre = nombre
        self.d = [defaultdict(lambda: defaultdict(lambda: ([], [], []))) for _ in range(3)]

    @staticmethod
    def celda(x, y):
        lado = 200.0 if max(abs(x), abs(y)) < 1200 else 400.0
        return int(lado), math.floor(x / lado), math.floor(y / lado)

    def tri(self, lod, c, mat, p, uv, col):
        P, U, C = self.d[lod][c][mat]
        P.extend(p)
        U.extend(uv)
        C.extend(col if len(col) == 3 and hasattr(col[0], "__len__") else [col] * 3)

    def quad(self, lod, c, mat, p, uv, col):
        self.tri(lod, c, mat, (p[0], p[1], p[2]), (uv[0], uv[1], uv[2]), col)
        self.tri(lod, c, mat, (p[0], p[2], p[3]), (uv[0], uv[2], uv[3]), col)

    def escribe(self, inst, sombra_hasta=1300):
        tot = [0, 0, 0]
        for c in sorted(self.d[0]):
            lado, i, j = c
            o = ((i + 0.5) * lado, (j + 0.5) * lado)
            m = f"ent_{self.nombre}_{lado}_{i}_{j}".replace("-", "m")
            lods = 0
            for lod in range(3):
                partes = self.d[lod].get(c)
                if not partes:
                    break
                for P, U, C in partes.values():
                    q = np.asarray(P, np.float64).reshape(-1, 3)
                    q[:, 2] -= caida(q[:, 0], q[:, 1])
                    q[:, 0] -= o[0]
                    q[:, 1] -= o[1]
                    P[:] = q.tolist()
                tot[lod] += escribe_glb(AQUI / (m + ("" if lod == 0 else f"_lod{lod}") + ".glb"), partes)
                lods += 1
            inst["mallas"][m] = {"lods": lods, "colision": "ninguna", "sombra": max(abs(o[0]), abs(o[1])) < sombra_hasta, "distancia_max": 0,
                                 "pantallas": [1.0, 0.22, 0.08][:lods]}
            inst["instancias"][m] = [[o[0], o[1], 0, 0, 1]]
        return tot


# ====================================================================== suelo
RUIDO = ndimage.zoom(rng.random((140, 105)).astype(np.float32), 8, order=3)          # manchas de ~40 m


def tinte(x, y):
    i = np.clip(((Y1 - y) / Hh * RUIDO.shape[0]).astype(int), 0, RUIDO.shape[0] - 1)
    j = np.clip(((x - X0) / W * RUIDO.shape[1]).astype(int), 0, RUIDO.shape[1] - 1)
    return 0.9 + 0.2 * RUIDO[i, j]


#            ranura, escala de uv, color
DE_CLASE = {CALZADA: ("ent_asfalto", 4.0, (0.82, 0.82, 0.83)), ACERA: ("ent_hormigon", 6.0, (0.95, 0.95, 0.95)),
            CESPED: ("ent_cesped", 4.0, (0.95, 0.95, 0.9)), TIERRA: ("ent_cesped", 4.0, (1.35, 0.8, 0.62)),
            HORMIGON: ("ent_hormigon", 6.0, (0.68, 0.68, 0.67)), APARC: ("ent_asfalto", 4.0, (0.92, 0.91, 0.9)),
            SENDA: ("ent_asfalto", 4.0, (1.0, 0.95, 0.88)), CALLE9: ("ent_cesped", 4.0, (1.05, 1.12, 0.85)),
            GREEN: ("ent_cesped", 4.0, (0.85, 1.18, 0.85)), ARENA: ("ent_hormigon", 6.0, (1.0, 0.9, 0.66)),
            PISTA: ("ent_asfalto", 4.0, (0.85, 1.05, 0.9)), PASEO: ("ent_asfalto", 4.0, (0.82, 0.82, 0.83)),
            CARRIL: ("ent_carril", 4.0, (0.82, 0.82, 0.83))}


def puntos_suelo():
    """Vértices del borde del suelo jugable: se meten tal cual para que no quede raja."""
    pts = []
    for f in (SAL / "suelo").glob("suelo_?_?.glb"):
        i, j = int(f.stem[-3]), int(f.stem[-1])
        o = json.loads((SAL / "suelo/instancias.json").read_text())["instancias"][f.stem][0]
        b = f.read_bytes()
        n = struct.unpack("<I", b[12:16])[0]
        g, bin_ = json.loads(b[20:20 + n]), b[28 + n:]
        for m in g["meshes"]:
            for p in m["primitives"]:
                a = g["accessors"][p["attributes"]["POSITION"]]
                v = g["bufferViews"][a["bufferView"]]
                q = np.frombuffer(bin_, np.float32, a["count"] * 3, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 3)
                xy = np.column_stack([q[:, 0] + o[0], -q[:, 2] + o[1]])
                m_ = np.abs(cheb(xy[:, 0], xy[:, 1]) - DENTRO) < 0.02
                pts.append(np.column_stack([xy, q[:, 1]])[m_])
    return np.unique(np.round(np.concatenate(pts), 2), axis=0)          # x, y, z


def restricciones(T, eps, paso_cerca, paso_lejos, borde):
    V, A = [], []
    n = 0

    def cadena(p, cerrar=False):
        nonlocal n
        if len(p) < 2:
            return
        V.extend(p)
        A.extend((n + k, n + k + 1) for k in range(len(p) - 1))
        if cerrar:
            A.append((n + len(p) - 1, n))
        n += len(p)

    for grupo in ([AGUA], [CALZADA], [ACERA], [SENDA], [TIERRA], [APARC, PISTA], [PASEO], [CARRIL], [CALLE9], [GREEN, ARENA], [HORMIGON]):
        m = np.isin(T, grupo).astype(np.uint8)
        cs, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        for c in cs:
            if len(c) < 8:
                continue
            a = cv2.approxPolyDP(c, eps, True)[:, 0].astype(float)
            if len(a) >= 3:
                cadena(np.column_stack([X0 + 0.5 + a[:, 0], Y1 - 0.5 - a[:, 1]]).tolist(), True)
    # líneas de celda, iguales en los tres niveles: sin rendijas entre mallas
    for x in np.arange(-1200, 2701, 200.0):
        ys = np.arange(Y0, Y1 + 1, 20.0)
        if abs(x) <= 1200 or x % 400 == 0:
            ys = ys if abs(x) <= 1200 else ys[np.abs(ys) >= 0]
            cadena([(float(x), float(y)) for y in ys])
    for y in np.arange(Y0, Y1 + 1, 200.0):
        if abs(y) <= 1200 or y % 400 == 0:
            cadena([(float(x), float(y)) for x in np.arange(X0, X1 + 1, 20.0)])
    for s in (-DENTRO, DENTRO):
        for k in (0, 1):
            linea = np.unique(borde[np.abs(borde[:, 1 - k] - s) < 0.02], axis=0)
            cadena(linea[np.argsort(linea[:, k])].tolist())
    for paso, lo, hi in ((paso_cerca, 760, 1400), (paso_lejos, 1400, 1e9)):
        gx, gy = np.meshgrid(np.arange(X0, X1 + 1, paso), np.arange(Y0, Y1 + 1, paso))
        d = cheb(gx, gy)
        m = (d > lo) & (d <= hi)
        V.extend(np.column_stack([gx[m], gy[m]]).tolist())
        n += int(m.sum())
    return np.array(V, float), np.array(A, np.int32)


def suelo(T):
    xyz = puntos_suelo()
    borde = np.unique(xyz[:, :2], axis=0)
    cotas, arbol = xyz[:, 2], cKDTree(xyz[:, :2])
    ent = {}
    for lod, (eps, p1, p2) in enumerate(((1.5, 18.0, 34.0), (2.5, 28.0, 56.0), (5.0, 56.0, 112.0))):
        ent[f"v{lod}"], ent[f"a{lod}"] = restricciones(T, eps, p1, p2, borde)
    np.savez(TRAB / "cdt_ent.npz", **ent)
    subprocess.run([BLENDER, "-b", "-t", "3", "-P", str(AQUI / "cdt.py"), "--", str(TRAB / "cdt_ent.npz"), str(TRAB / "cdt_sal.npz")],
                   check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    R = np.load(TRAB / "cdt_sal.npz")
    capa = Capa("suelo")
    for lod in range(3):
        V, F = R[f"v{lod}"], R[f"f{lod}"]
        P = V[F]
        c = P.mean(1)
        a2 = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0])
        F = np.where(a2[:, None] < 0, F[:, ::-1], F)
        ok = (np.abs(a2) > 1e-3) & (cheb(c[:, 0], c[:, 1]) > DENTRO) & (c[:, 0] > X0) & (c[:, 0] < X1) & (np.abs(c[:, 1]) < Y1)
        cl = T[np.clip((Y1 - c[:, 1]).astype(int), 0, Hh - 1), np.clip((c[:, 0] - X0).astype(int), 0, W - 1)]
        ok &= cl != AGUA
        F, cl, c = F[ok], cl[ok], c[ok]
        z = H(V[:, 0], V[:, 1])
        en_borde = np.abs(cheb(V[:, 0], V[:, 1]) - DENTRO) < 0.03
        z[en_borde] = alt_s(V[en_borde, 0], V[en_borde, 1])
        z = np.maximum(z, 0.25)
        tin = tinte(V[:, 0], V[:, 1])
        off = np.where(np.isin(cl, (CALZADA, APARC, PASEO, CARRIL)), 0.0, 0.15)
        uso = {}
        for k in range(len(F)):
            ran, esc, mod = DE_CLASE[int(cl[k])]
            ids = F[k]
            q = [(V[i, 0], V[i, 1], z[i] + off[k]) for i in ids]
            for e in range(3):
                if en_borde[ids[e]]:
                    vec = arbol.query_ball_point(V[ids[e]], 0.03)
                    if vec:
                        q[e] = (q[e][0], q[e][1], min(cotas[vec], key=lambda c_: abs(c_ - q[e][2])))
            cel = Capa.celda(c[k, 0], c[k, 1])
            capa.tri(lod, cel, ran, q, [(V[i, 0] / esc, 1 - V[i, 1] / esc) for i in ids], [tuple(np.minimum(tin[i] * np.array(mod), 1.6)) for i in ids])
            for e in range(3):                               # faldón del borde
                if en_borde[ids[e]] and en_borde[ids[(e + 1) % 3]]:
                    a, b = q[e], q[(e + 1) % 3]
                    cara = [a, b, (b[0], b[1], b[2] - 1.0), (a[0], a[1], a[2] - 1.0)]
                    uv = [(0, 1), (1, 1), (1, 0.8), (0, 0.8)]
                    capa.quad(lod, cel, ran, cara, uv, (0.7, 0.7, 0.68))
                    capa.quad(lod, cel, ran, [cara[1], cara[0], cara[3], cara[2]], uv, (0.7, 0.7, 0.68))
            if lod == 0:
                for e in range(3):
                    uso[(int(ids[e]), int(ids[(e + 1) % 3]))] = k
        for (a, b), k in uso.items():                        # caras de bordillo
            o = uso.get((b, a))
            if o is None or off[k] <= off[o] or max(abs(V[a, 0]), abs(V[a, 1])) > 1400:
                continue
            u0 = (V[a, 0] + V[a, 1]) / 6.0
            u1 = u0 + float(np.hypot(*(V[b] - V[a]))) / 6.0
            capa.quad(0, Capa.celda(c[k, 0], c[k, 1]), "ent_hormigon",
                      [(V[a, 0], V[a, 1], z[a]), (V[b, 0], V[b, 1], z[b]), (V[b, 0], V[b, 1], z[b] + 0.15), (V[a, 0], V[a, 1], z[a] + 0.15)],
                      [(u0, 0.98), (u1, 0.98), (u1, 0.955), (u0, 0.955)], (0.7, 0.7, 0.68))
    return capa


# ====================================================================== orilla: escollera, murete, muelles
def costas(T):
    m = (T == AGUA).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    for c in cs:
        if len(c) < 60:
            continue
        a = cv2.approxPolyDP(c, 1.5, True)[:, 0]
        p = np.column_stack([X0 + 0.5 + a[:, 0], Y1 - 0.5 - a[:, 1]]).astype(float)
        yield np.vstack([p, p[:1]]), m


def orilla(T, capa, inst):
    rocas, barandas = defaultdict(list), []
    for p, m in costas(T):
        for a, b in zip(p[:-1], p[1:]):
            d = b - a
            lg = float(np.hypot(*d))
            if lg < 0.5:
                continue
            u = d / lg
            nn = np.array([-u[1], u[0]])
            medio = (a + b) / 2
            sonda = medio + nn * 3
            si, sj = int(Y1 - sonda[1]), int(sonda[0] - X0)
            if not (0 <= si < Hh and 0 <= sj < W) or cheb(*medio) <= DENTRO + 1:
                continue
            if not m[si, sj]:
                nn = -nn                                     # nn mira al agua
            cel = Capa.celda(*medio)
            trozos = max(int(lg / 12), 1)
            for k in range(trozos):
                q0, q1 = a + d * k / trozos, a + d * (k + 1) / trozos
                if cheb(*q0) <= DENTRO or cheb(*q1) <= DENTRO:
                    continue
                z0, z1 = np.maximum(H([q0[0], q1[0]], [q0[1], q1[1]]), 0.6) + 0.15
                e0, e1 = q0 + nn * 4.5, q1 + nn * 4.5
                m0, m1 = q0 + nn * 2.0, q1 + nn * 2.0
                zm0, zm1 = z0 * 0.55 + rng.uniform(-0.25, 0.3), z1 * 0.55 + rng.uniform(-0.25, 0.3)
                s0 = (q0[0] + q0[1]) / 4
                s1 = s0 + lg / trozos / 4
                col = tuple(np.array((0.75, 0.73, 0.68)) * rng.uniform(0.85, 1.1))
                for lod in range(3):
                    for pa, pb, va, vb in (((*q0, z0), (*q1, z1), 0.0, 0.0), ((*m0, zm0), (*m1, zm1), 0.8, 0.8)):
                        pass
                    arriba = [(*m0, zm0), (*m1, zm1), (*q1, z1), (*q0, z0)]
                    abajo = [(*e0, -1.0), (*e1, -1.0), (*m1, zm1), (*m0, zm0)]
                    for cara in (arriba, abajo):
                        if np.cross(np.subtract(cara[1], cara[0]), np.subtract(cara[2], cara[0]))[2] < 0:
                            cara = [cara[1], cara[0], cara[3], cara[2]]
                        capa.quad(lod, cel, "ent_roca", cara, [(s0, 0.6), (s1, 0.6), (s1, 0.0), (s0, 0.0)], col)
            # piedras sueltas y barandilla, solo cerca del borde del mapa
            if cheb(*medio) < 1150:
                for s in np.arange(0.5, lg, 1.9):
                    for fila in (1.2, 3.2):
                        q = a + u * (s + rng.uniform(-.5, .5)) + nn * (fila + rng.uniform(-.6, .6))
                        if cheb(*q) > DENTRO + 1:
                            zq = max(float(H(*q)[0]), 0.6) * (0.5 if fila < 2 else 0.15)
                            rocas[int(rng.integers(5))].append([q[0], q[1], zq - 0.1, rng.uniform(0, 360), rng.uniform(0.8, 1.6)])
    return rocas, barandas


def murete(T, capa, barandas):
    """Murete del paseo con su barandilla de hierro, como el del suelo jugable."""
    for p, lado in zip(lineas_de_orilla(T), (-1, 1)):
        p = a_lo_largo(p, 2.4)
        p = p[(cheb(p[:, 0], p[:, 1]) > DENTRO) & (cheb(p[:, 0], p[:, 1]) < 2400)]
        ia, ib = franja(p, -0.05, 0.46, lado)
        z = np.maximum(H(p[:, 0], p[:, 1]), 0.35) + 0.28
        for i in range(len(p) - 1):
            cel = Capa.celda(*p[i])
            coron = [(*ia[i], z[i]), (*ia[i + 1], z[i + 1]), (*ib[i + 1], z[i + 1]), (*ib[i], z[i])]
            if np.cross(np.subtract(coron[1], coron[0]), np.subtract(coron[2], coron[0]))[2] < 0:
                coron = coron[::-1]
            for lod in range(3):
                capa.quad(lod, cel, "ent_hormigon", coron, [(v[0] / 6, v[1] / 6) for v in coron], (0.8, 0.8, 0.78))
                for q, za, zb in ((ib, -0.4, 0.0), (ia, -1.6, 0.0)):
                    cara = [(*q[i], z[i] + za), (*q[i + 1], z[i + 1] + za), (*q[i + 1], z[i + 1] + zb), (*q[i], z[i] + zb)]
                    uv = [(0, 1), (0.4, 1), (0.4, 0.7), (0, 0.7)]
                    capa.quad(lod, cel, "ent_hormigon", cara, uv, (0.62, 0.62, 0.6))
                    capa.quad(lod, cel, "ent_hormigon", [cara[1], cara[0], cara[3], cara[2]], uv, (0.62, 0.62, 0.6))
            if cheb(*p[i]) < 1500:
                d = p[i + 1] - p[i]
                m = (ia[i] + ia[i + 1] + ib[i] + ib[i + 1]) / 4
                barandas.append([m[0], m[1], (z[i] + z[i + 1]) / 2, math.degrees(math.atan2(d[1], d[0])), 1.0])


def muelle_69(capa):
    """El viejo muelle del transbordador de la calle 69: solo se conoce su sitio; tablero recto sobre pilotes de madera."""
    a, b = (np.array(geo.a_local(lon, lat), float) for lon, lat in ((-74.03678, 40.63910), (-74.03873, 40.63970)))
    u = (b - a) / np.linalg.norm(b - a)
    largo = float(np.linalg.norm(b - a))
    e = esquinas((a + b) / 2, u, largo, 18.0)
    cel = Capa.celda(*((a + b) / 2))
    for lod in range(3):
        capa.quad(lod, cel, "ent_hormigon", [(*v, 2.6) for v in e], [(v[0] / 6, v[1] / 6) for v in e], (0.55, 0.52, 0.48))
        for i in range(4):
            p0, p1 = e[i], e[(i + 1) % 4]
            capa.quad(lod, cel, "ent_hormigon", [(*p0, 1.3), (*p1, 1.3), (*p1, 2.6), (*p0, 2.6)],
                      [(0, 1), (np.hypot(*(p1 - p0)) / 6, 1), (np.hypot(*(p1 - p0)) / 6, 0.8), (0, 0.8)], (0.3, 0.24, 0.18))
    for s_ in np.arange(4.0, largo, 8.0):
        for lado in (-8.0, 0.0, 8.0):
            o = a + u * s_ + np.array((-u[1], u[0])) * lado
            q = esquinas(o, u, 0.6, 0.6)
            for i in range(4):
                for lod in range(2):
                    capa.quad(lod, cel, "ent_hormigon", [(*q[i], -0.8), (*q[(i + 1) % 4], -0.8), (*q[(i + 1) % 4], 1.3), (*q[i], 1.3)],
                              [(0, 1), (.1, 1), (.1, .7), (0, .7)], (0.16, 0.12, 0.09))


def muelles(capa):
    n = 0
    lista = [q for t, q in OSM if t.get("man_made") in ("pier", "breakwater")]
    for q in lista:
        c = q.mean(0)
        if cheb(*c) <= DENTRO + 20 or not (X0 - 400 < c[0] < X1 and Y0 < c[1] < Y1 + 150):
            continue
        cel = Capa.celda(*c)
        if len(q) > 3 and np.allclose(q[0], q[-1]):
            a = q[:-1]
            if np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]) < 0:
                a = a[::-1]
        else:
            d = np.gradient(q, axis=0)
            d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-6)
            nn = np.column_stack([-d[:, 1], d[:, 0]]) * 4.0
            a = np.vstack([q - nn, (q + nn)[::-1]])
        for lod in range(3):
            for tr in orejas(a):
                capa.tri(lod, cel, "ent_hormigon", [(*a[i], 2.4) for i in tr], [(a[i, 0] / 6, 1 - a[i, 1] / 6) for i in tr], (0.6, 0.6, 0.58))
            for i in range(len(a)):
                p0, p1 = a[i], a[(i + 1) % len(a)]
                u = np.hypot(*(p1 - p0)) / 6
                capa.quad(lod, cel, "ent_hormigon", [(*p0, 1.2), (*p1, 1.2), (*p1, 2.4), (*p0, 2.4)], [(0, 1), (u, 1), (u, .8), (0, .8)], (0.5, 0.48, 0.44))
        for i in range(len(a)):                              # pilotes
            p0, p1 = a[i], a[(i + 1) % len(a)]
            for s in np.arange(1, np.hypot(*(p1 - p0)), 5.0):
                o = p0 + (p1 - p0) * s / max(np.hypot(*(p1 - p0)), 1e-6)
                for dx, dy in ((0.25, 0), (-0.12, 0.22), (-0.12, -0.22)):
                    capa.quad(0, cel, "ent_hormigon", [(o[0] - dy, o[1] + dx, -0.5), (o[0] + dy, o[1] - dx, -0.5), (o[0] + dy, o[1] - dx, 1.3),
                                                       (o[0] - dy, o[1] + dx, 1.3)], [(0, 1), (.1, 1), (.1, .7), (0, .7)], (0.16, 0.12, 0.09))
        n += 1
    return n


def orejas(p):
    idx = list(range(len(p)))
    out = []

    def cruz(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(idx) > 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = p[i], p[j], p[l]
            if cruz(a, b, c) <= 1e-9:
                continue
            if any(cruz(a, b, p[q]) >= 0 and cruz(b, c, p[q]) >= 0 and cruz(c, a, p[q]) >= 0 for q in idx if q not in (i, j, l)):
                continue
            out.append((i, j, l))
            idx.pop(k)
            break
        else:
            break
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


# ====================================================================== edificios
def v_tira(k, f):
    """v del atlas de 16 tiras de edificios (imagen: la tira 0 arriba)."""
    return (k + 1 - 0.03125 - f * 0.9375) / 16.0


# atlas de fachada propio: 8 estilos, cada uno con planta baja (puertas) y planta alta
LEJOS_K = (0, 2, 3, 4, 1, 8, 10, 6)


def texturas():
    TEX.mkdir(exist_ok=True)
    src = np.asarray(Image.open(SAL / "edificios/tex/lejos.png").convert("RGB"))
    filas = []
    for e, k in enumerate(LEJOS_K):
        alta = src[k * 128:(k + 1) * 128].copy()
        baja = alta.copy()
        for b in range(1, 8, 2):                             # un portal cada 4 m en la planta baja
            x = b * 256 + 70
            baja[20:128, x + 8:x + 108] = baja[20:128, x - 58:x + 42]
            puerta = [(92, 50, 34), (52, 36, 28), (40, 60, 50), (205, 200, 188)][(b + e) % 4]
            baja[30:128, x + 26:x + 90] = (200, 194, 180)
            baja[36:128, x + 31:x + 85] = puerta
            baja[44:68, x + 40:x + 76] = (48, 56, 66)
            baja[118:128, x + 14:x + 102] = (140, 136, 128)
        baja[112:128] = (baja[112:128] * 0.72).astype(np.uint8)          # zócalo
        filas += [alta, baja]
    Image.fromarray(np.vstack(filas)).save(TEX / "ent_fachada.png", optimize=True)
    Image.open(SAL / "edificios/tex/exterior.png").convert("RGB").save(TEX / "ent_tejado.png", optimize=True)


def muro(capa, lod, cel, a, b, z0, zg, plantas, fh, est, col):
    """Pared de a a b: planta baja y primera en un paño; las demás repiten la planta alta."""
    largo = math.hypot(b[0] - a[0], b[1] - a[1])
    u = max(1, round(largo / 2.0)) / 8.0
    arriba, abajo = est * 256 / 2048.0, (est + 1) * 256 / 2048.0
    medio = arriba + 128 / 2048.0
    e = 2 / 2048.0
    if plantas < 2:
        tramos = [(z0, zg + plantas * fh, abajo - e, medio + e)]
    else:
        tramos = [(z0, zg + 2 * fh, abajo - e, arriba + e)]
        if plantas > 2:
            n = plantas - 2
            if lod:
                tramos.append((zg + 2 * fh, zg + plantas * fh, medio - e, arriba + e))
            else:
                for k in range(n):
                    tramos.append((zg + (2 + k) * fh, zg + (3 + k) * fh, medio - e, arriba + e))
    for za, zb, va, vb in tramos:
        capa.quad(lod, cel, "ent_fachada", [(a[0], a[1], za), (b[0], b[1], za), (b[0], b[1], zb), (a[0], a[1], zb)],
                  [(0, va), (u, va), (u, vb), (0, vb)], col)


def liso(capa, lod, cel, p, k, col, o):
    """Triángulo o cuadrado con una tira del atlas de tejados."""
    uv = [((q[0] - o[0]) / 16, v_tira(k, ((q[1] - o[1]) % 16) / 16)) for q in p]
    if len(p) == 3:
        capa.tri(lod, cel, "ent_tejado", p, uv, col)
    else:
        capa.quad(lod, cel, "ent_tejado", p, uv, col)


def rect_min(p):
    (cx, cy), (w, h), ang = cv2.minAreaRect(p.astype(np.float32))
    a = math.radians(ang)
    if h > w:
        w, h, a = h, w, a + math.pi / 2
    return np.array((cx, cy)), np.array((math.cos(a), math.sin(a))), w, h


def esquinas(c, t, largo, ancho):
    s = np.array((-t[1], t[0]))
    return [c - t * largo / 2 - s * ancho / 2, c + t * largo / 2 - s * ancho / 2, c + t * largo / 2 + s * ancho / 2, c - t * largo / 2 + s * ancho / 2]


def simplifica(p, tol):
    a = cv2.approxPolyDP(p.astype(np.float32), tol, True)[:, 0].astype(float)
    if len(a) < 3:
        c, t, w, h = rect_min(p)
        a = np.array(esquinas(c, t, w, h))
    if np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]) < 0:
        a = a[::-1]
    return a


def casa(capa, cel, p, zg, zmin, alto, est, col, tipo_tej, detalle, o):
    """detalle: 2 cerca del borde del mapa, 1 media distancia, 0 lejos."""
    plantas = max(1, min(int(round(alto / 3.1)), 14))
    fh = alto / plantas
    area = abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) / 2
    c, t, w, h = rect_min(p)
    q = np.array(esquinas(c, t, w, h))
    f = math.sqrt(area / max(w * h, 1.0))
    r = np.array(esquinas(c, t, w * f, h * f))
    llano = area / max(w * h, 1.0) > 0.8
    top = zg + alto
    inclinada = llano and h < 10.5 and alto < 9.5 and w < 24 and tipo_tej < 0.45
    gris = (0.75, 0.75, 0.76)
    k_plano = [8, 8, 9, 10, 8][int(tipo_tej * 4.99)]
    for lod in range(3):
        if lod == 0:
            pl = simplifica(p, [3.0, 1.6, 0.7][detalle])
            if detalle < 2:
                pl = r if llano else simplifica(p, 3.0)
            elif llano and len(pl) > 4:
                pl = r
        elif lod == 1:
            pl = r if llano else simplifica(p, 3.0)
        else:
            if area < 70:
                continue
            pl = r
        if inclinada:
            pl = r
        for i in range(len(pl)):
            corto = lod == 2 or (detalle == 0 and plantas < 5)        # de lejos, un paño por pared
            muro(capa, lod, cel, pl[i], pl[(i + 1) % len(pl)], zmin, zg, min(plantas, 2) if corto else plantas, alto / min(plantas, 2) if corto else fh, est, col)
        if inclinada:
            sube = h * f * 0.28
            al = 0.35 if lod == 0 and detalle else 0.0
            a, b, cc, d = esquinas(c, t, w * f + al * 2, h * f + al * 2)
            m0, m1 = (a + d) / 2, (b + cc) / 2
            R0, R1 = (*m0, top + sube), (*m1, top + sube)
            A, B, C, D = [(*v, top - al * 0.5) for v in (a, b, cc, d)]
            k = [11, 14, 15, 12, 13][int(tipo_tej * 11) % 5]
            liso(capa, lod, cel, [A, B, R1, R0], k, (1, 1, 1), o)
            liso(capa, lod, cel, [C, D, R0, R1], k, (1, 1, 1), o)
            aa, bb, c2, dd = [(*v, top) for v in r]
            h0, h1_ = (*(r[0] + r[3]) / 2, top + sube), (*(r[1] + r[2]) / 2, top + sube)
            for tri_ in ((bb, c2, h1_), (dd, aa, h0)):
                capa.tri(lod, cel, "ent_fachada", tri_, [(0.02, est / 8 + 0.01), (0.08, est / 8 + 0.01), (0.05, est / 8 + 0.002)], col)
        else:
            for tr in orejas(pl):
                liso(capa, lod, cel, [(*pl[i], top) for i in tr], k_plano, gris, o)
            if lod == 0 and detalle:                         # antepecho: cornisa al frente y remate
                alt_p = 0.55
                for i in range(len(pl)):
                    a, b = pl[i], pl[(i + 1) % len(pl)]
                    cornisa = [(*a, top), (*b, top), (*b, top + alt_p), (*a, top + alt_p)]
                    k = 0 if detalle < 2 else 6
                    liso_u = [(0, v_tira(k, 0.1)), (math.dist(a, b) / 16, v_tira(k, 0.1)), (math.dist(a, b) / 16, v_tira(k, 0.4)), (0, v_tira(k, 0.4))]
                    tono = (0.62, 0.55, 0.48) if tipo_tej > 0.6 else (0.9, 0.87, 0.8)
                    capa.quad(0, cel, "ent_tejado", cornisa, liso_u, tono)
                    capa.quad(0, cel, "ent_tejado", [cornisa[1], cornisa[0], cornisa[3], cornisa[2]], liso_u, gris)
        if lod == 0 and detalle == 2 and alto > 5:                # chimeneas y casetas de escalera
            for _ in range(1 if area < 160 else 2):
                m = c + t * rng.uniform(-0.3, 0.3) * w + np.array((-t[1], t[0])) * rng.uniform(-0.25, 0.25) * h
                lado = 0.7 if inclinada or area < 250 else 3.0
                zb = top + (h * f * 0.14 if inclinada else 0)
                e = esquinas(m, t, lado, lado * 0.8)
                alto_c = 1.6 if lado < 1 else 2.6
                for i in range(4):
                    a, b = e[i], e[(i + 1) % 4]
                    liso(capa, 0, cel, [(*a, zb), (*b, zb), (*b, zb + alto_c), (*a, zb + alto_c)], 3, (0.8, 0.7, 0.65), o)
                liso(capa, 0, cel, [(*v, zb + alto_c) for v in e], 8, (0.5, 0.5, 0.5), o)


def edificios(ocupado):
    capa = Capa("casas")
    propios = json.loads((geo.RAIZ / "datos/edificios1980.json").read_text(encoding="utf-8"))
    ya = [np.mean(e["puntos"], 0) for e in propios]
    ya += [np.mean(e["puntos"], 0) for e in json.loads((SAL / "edificios/_trabajo/previo.json").read_text()).get("extra", [])]
    ya = cKDTree(np.array(ya))
    n = omitidos = 0
    for pr, poli in poligonos("edificios"):
        p = poli[0][:-1] if np.allclose(poli[0][0], poli[0][-1]) else poli[0]
        c = p.mean(0)
        if len(p) < 3 or cheb(*c) <= DENTRO or not (X0 < c[0] < X1 and Y0 < c[1] < Y1):
            continue
        cv2.fillPoly(ocupado, [px(p)], 1, cv2.LINE_8, 3)
        if ya.query(c)[0] < 6:
            continue
        area = abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) / 2
        alto = float(pr.get("height_roof") or 26) * PIE
        anio = float(pr.get("construction_year") or 0)
        if anio > 1980:
            if area > 600:                                   # obra grande posterior: en 1980 no estaba
                omitidos += 1
                continue
            alto = min(alto, 6.5)                            # solar de vivienda rehecho: la casa baja que había
        d = cheb(*c)
        if area < (30 if d < 1100 else 55 if d < 1700 else 65):
            continue
        alto = max(2.8, min(alto, 60.0))
        z = H(p[:, 0], p[:, 1])
        zg, zmin = max(float(np.median(z)), 0.6), float(z.min()) - 0.5
        r = rng.random()
        if area < 55:                                        # garajes
            alto, est = min(alto, 3.2), int(rng.integers(0, 8))
        elif alto > 13:                                      # bloques de ladrillo de Shore Road
            est = int(rng.choice([0, 1, 2, 3, 4], p=[0.3, 0.2, 0.2, 0.2, 0.1]))
        else:
            est = int(rng.choice(8, p=[0.25, 0.14, 0.13, 0.1, 0.12, 0.1, 0.07, 0.09]))
        k = rng.uniform(0.82, 1.15)
        col = (k * rng.uniform(0.97, 1.04), k, k * rng.uniform(0.95, 1.03))
        if anio and anio < 1981 and alto > 13 and r < 0.25:
            est, col = 7, (k * 1.1, k * 1.05, k * 0.95)
        detalle = 2 if d < 880 else 1 if d < 1150 else 0
        casa(capa, Capa.celda(*c), p, zg + 0.1, zmin, alto, est, col, rng.random(), detalle, (math.floor(c[0] / 200) * 200, math.floor(c[1] / 200) * 200))
        n += 1
    # E. J. Korvette de Bay Parkway: nave comercial junto a la autopista (cae fuera del rectángulo, en el horizonte)
    k = np.array(geo.a_local(-73.9990, 40.5988), float)
    casa(capa, Capa.celda(*k), np.array(esquinas(k, np.array((0.8, -0.6)), 130.0, 70.0)), float(max(H(*k)[0], 1.5)), 0.0, 11.0, 7, (1.15, 1.12, 1.05), 0.9, 1,
         tuple(k))
    print("edificios", n, "omitidos por posteriores", omitidos)
    return capa


# ====================================================================== pasos elevados, pintura
def a_lo_largo(p, paso):
    d = np.hypot(*np.diff(p, axis=0).T)
    s = np.concatenate([[0], np.cumsum(d)])
    t = np.arange(0, s[-1], paso)
    t = np.append(t, s[-1])
    return np.column_stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])])


def cinta(capa, lod, p, z, ancho, mat, col, desp=0.0, esc=4.0):
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-6)
    nn = np.column_stack([-d[:, 1], d[:, 0]])
    a, b = p + nn * (desp - ancho / 2), p + nn * (desp + ancho / 2)
    for i in range(len(p) - 1):
        m = (p[i] + p[i + 1]) / 2
        if cheb(*m) <= DENTRO + 0.5 or not (X0 < m[0] < X1 and abs(m[1]) < Y1):
            continue
        q = [(*a[i], z[i]), (*a[i + 1], z[i + 1]), (*b[i + 1], z[i + 1]), (*b[i], z[i])]
        if np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[2] < 0:
            q = q[::-1]
        capa.quad(lod, Capa.celda(*m), mat, q, [(v[0] / esc, 1 - v[1] / esc) for v in q], col)


def pasos(capa):
    """Puentes de calle y pasarelas sobre la Gowanus y la Belt: el terreno baja y la calzada no."""
    n = 0
    for tipo, ancho, nombre, p in EJES:
        if tipo != "3" or "VERRAZ" in nombre or cheb(*p.mean(0)) <= DENTRO:
            continue
        q = a_lo_largo(p, 8.0)
        if len(q) < 2:
            continue
        z0, z1 = H(*q[0])[0], H(*q[-1])[0]
        z = np.linspace(z0, z1, len(q))
        peatonal = "PED" in nombre or "PATH" in nombre
        ancho = 3.0 if peatonal else ancho + 5.0
        if peatonal:
            z = z + np.sin(np.linspace(0, math.pi, len(q))) * 5.0
        elif np.max(z - H(q[:, 0], q[:, 1])) < 1.5:
            z = z + np.sin(np.linspace(0, math.pi, len(q))) * 5.5 if "BELT" in nombre else z
        for lod in range(3):
            cinta(capa, lod, q, z + 0.05, ancho, "ent_asfalto", (0.85, 0.85, 0.85))
            for lado in (-1, 1):
                d = np.gradient(q, axis=0)
                d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-6)
                b = q + np.column_stack([-d[:, 1], d[:, 0]]) * lado * ancho / 2
                for i in range(len(q) - 1):
                    cel = Capa.celda(*b[i])
                    cara = [(*b[i], z[i] - 1.1), (*b[i + 1], z[i + 1] - 1.1), (*b[i + 1], z[i + 1] + 1.0), (*b[i], z[i] + 1.0)]
                    uv = [(0, 1), (1.3, 1), (1.3, .65), (0, .65)]
                    capa.quad(lod, cel, "ent_hormigon", cara, uv, (0.62, 0.62, 0.6))
                    capa.quad(lod, cel, "ent_hormigon", [cara[1], cara[0], cara[3], cara[2]], uv, (0.62, 0.62, 0.6))
        for i in range(1, len(q) - 1, 3):                    # pilas
            suelo_z = float(H(*q[i])[0])
            if z[i] - suelo_z > 2.5:
                e = esquinas(q[i], np.array((1.0, 0.0)), 1.1, 1.1)
                for k in range(4):
                    capa.quad(0, Capa.celda(*q[i]), "ent_hormigon", [(*e[k], suelo_z - 0.3), (*e[(k + 1) % 4], suelo_z - 0.3),
                              (*e[(k + 1) % 4], z[i] - 1), (*e[k], z[i] - 1)], [(0, 1), (.2, 1), (.2, .2), (0, .2)], (0.55, 0.55, 0.53))
        n += 1
    return n


def pintura(T):
    capa = Capa("pintura")
    blanco, amarillo = (0.55, 0.55, 0.52), (0.55, 0.36, 0.05)
    se = lineas_de_orilla(T)[1]
    se = se[cheb(se[:, 0], se[:, 1]) < 1700]
    cinta(capa, 0, se, np.maximum(H(se[:, 0], se[:, 1]), 0.25) + 0.02, 0.13, "ent_pintura", blanco, T_RAYA, 1.0)
    for tipo, ancho, nombre, p in EJES:
        if tipo not in ("1", "2", "9") or cheb(*p.mean(0)) > 1300 or "VERRAZ" in nombre:
            continue
        q = a_lo_largo(p, 6.0)
        if len(q) < 2:
            continue
        z = np.maximum(H(q[:, 0], q[:, 1]), 0.25) + 0.06

        def en_calzada(m):
            i, j = int(Y1 - m[1]), int(m[0] - X0)
            return 0 <= i < Hh and 0 <= j < W and T[i, j] == CALZADA

        lineas = []
        if tipo in ("2", "9"):
            medio = max(ancho, 7.0) / 2
            lineas = [(-medio + 0.5, blanco, False), (medio - 0.5, amarillo, False)]
            if ancho > 9:
                lineas += [(x, blanco, True) for x in np.arange(-medio + 3.9, medio - 3, 3.6)]
        elif ancho > 12.5:                                   # avenidas: doble raya amarilla
            lineas = [(-0.12, amarillo, False), (0.12, amarillo, False)]
        d = np.gradient(q, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-6)
        nn = np.column_stack([-d[:, 1], d[:, 0]])
        for desp, col, discontinua in lineas:
            for i in range(len(q) - 1):
                a, b = q[i], q[i + 1]
                if discontinua:
                    b = a + (b - a) * 0.5
                if not en_calzada((a + b) / 2 + nn[i] * desp):
                    continue
                cinta(capa, 0, np.array((a, b)), [z[i], z[i] + (z[i + 1] - z[i]) * (0.5 if discontinua else 1)], 0.13, "ent_pintura", col, desp, 1.0)
        if tipo == "1" and len(q) > 4 and cheb(*p.mean(0)) < 1100:          # pasos de peatones en las esquinas
            for i in (1, len(q) - 2):
                for s in (-0.0, 3.0):
                    m = q[i] + d[i] * (s if i > 1 else -s)
                    for k in np.arange(-ancho / 2 + 0.6, ancho / 2 - 0.5, 1.0):
                        a = m + nn[i] * k
                        if en_calzada(a):
                            cinta(capa, 0, np.array((a, a + nn[i] * 1.0)), [z[i], z[i]], 0.25, "ent_pintura", blanco, 0, 1.0)
    return capa


# ====================================================================== cosas repetidas
def copia_glb(origen, destino, nombres):
    b = origen.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    for m in g["materials"]:
        m["name"] = nombres.get(m["name"], m["name"])
    for k in ("meshes", "nodes"):
        for m in g[k]:
            m["name"] = destino.stem
    s = json.dumps(g).encode()
    s += b" " * (-len(s) % 4)
    resto = b[20 + n:]
    destino.write_bytes(struct.pack("<III", 0x46546C67, 2, 20 + len(s) + len(resto)) + struct.pack("<II", len(s), 0x4E4F534A) + s + resto)


ESPECIES = {"platano_m": 14.4, "arce_noruego": 13.3, "roble_pantanos": 16.8, "tilo": 13.6, "platano_g": 19.5, "acacia": 13.4, "arbusto": 2.2,
            "pino_negro": 11.2}
NOMBRES_ARB = {"arb_hoja": "ent_hoja", "arb_corteza": "ent_corteza", "arb_lejos": "ent_lejos"}


def arboles(T, ocupado, inst):
    pos = []                                                 # x, y, especie, altura
    lista = json.loads((DAT / "arboles1995.json").read_text(encoding="utf-8"))
    for r in lista:
        if r.get("x") and r.get("diameter"):
            x, y = geo.de_pies(float(r["x"]), float(r["y"]))
            s = r.get("spc_latin") or ""
            esp = ("platano_m" if s.startswith("PLATANUS") else "arce_noruego" if s.startswith("ACER") else "roble_pantanos" if s.startswith("QUERCUS")
                   else "tilo" if s.startswith("TILIA") else "acacia" if s.startswith(("GLEDITSIA", "ROBINIA", "SOPHORA")) else
                   "pino_negro" if s.startswith("PINUS") else "platano_m")
            dia = float(r["diameter"] or 6)
            if dia >= 3:                                     # quince años más joven que en el censo
                pos.append((float(x), float(y), esp, min(17.0, 4.5 + dia * 0.42)))
    calle = len(pos)

    def siembra(n, area_fn, especies, alturas, grupos=1, radio=0.0):
        hechos = intentos = 0
        while hechos < n and intentos < n * 30:
            intentos += 1
            c = area_fn()
            for _ in range(grupos):
                p = c + rng.normal(0, radio, 2) if radio else c
                i, j = int(Y1 - p[1]), int(p[0] - X0)
                if not (0 <= i < Hh and 0 <= j < W) or T[i, j] not in (CESPED, TIERRA) or ocupado[i * 1, j * 1]:
                    continue
                pos.append((float(p[0]), float(p[1]), especies[int(rng.integers(len(especies)))], rng.uniform(*alturas)))
                hechos += 1
        return hechos

    verdes = [p for _, p in poligonos("parques")]
    golf = [p for pr, p in poligonos("parques") if "Dyker Beach" in str(pr.get("park_name"))]
    for pr, poli in poligonos("parques"):
        a = poli[0]
        lo, hi = a.min(0), a.max(0)
        area = abs(np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1])) / 2
        nombre = str(pr.get("park_name"))
        im = np.zeros((int(hi[1] - lo[1]) + 2, int(hi[0] - lo[0]) + 2), np.uint8)
        cv2.fillPoly(im, [(a - lo).astype(np.int32)], 1)
        dentro_ = np.argwhere(im)
        if not len(dentro_):
            continue

        def al_azar():
            i, j = dentro_[rng.integers(len(dentro_))]
            return lo + np.array((j, i)) + rng.random(2)

        if "Shore" in nombre and a[:, 0].mean() < -250 and a[:, 1].mean() > 600:   # ladera arbolada de Shore Road
            siembra(int(area / 120), al_azar, ["roble_pantanos", "arce_noruego", "platano_m", "tilo", "acacia"], (8, 16), 3, 6.0)
        elif "Dyker" in nombre:                              # campo de golf: grupos entre calles
            siembra(int(area / 1700), al_azar, ["roble_pantanos", "arce_noruego", "pino_negro", "platano_g"], (9, 16), 6, 9.0)
        else:
            siembra(int(area / 330), al_azar, ["platano_m", "arce_noruego", "roble_pantanos", "tilo"], (7, 14), 2, 5.0)
    parque = len(pos) - calle

    def patio():
        return np.array((rng.uniform(X0, 2000), rng.uniform(-2000, 2500)))
    siembra(3500, patio, ["arce_noruego", "tilo", "acacia", "platano_m", "arbusto", "arbusto"], (5, 11))
    print("árboles: calle", calle, "parques", parque, "patios", len(pos) - calle - parque)

    cerca, lejos_ = defaultdict(list), defaultdict(list)
    for x, y, esp, alto in pos:
        d = max(abs(x), abs(y))
        if d <= DENTRO or not (X0 < x < X1 and abs(y) < Y1):
            continue
        i, j = int(Y1 - y), int(x - X0)
        if T[i, j] in (AGUA, CALZADA, APARC, PASEO, CARRIL, SENDA):
            continue
        z = max(float(H(x, y)[0]), 0.3) + 0.1
        fila = [x, y, z - float(caida(x, y)), rng.uniform(0, 360), alto / ESPECIES[esp]]
        (cerca if d < 815 else lejos_)[esp].append(fila)
    for esp in ESPECIES:
        for origen, destino in ((f"{esp}_lod1", f"ent_{esp}"), (f"{esp}_lod2", f"ent_{esp}_lod1"), (f"{esp}_lod2", f"ent_{esp}_lod2"),
                                (f"{esp}_lod2", f"ent_{esp}_lejos")):
            copia_glb(SAL / f"arboles/{origen}.glb", AQUI / f"{destino}.glb", NOMBRES_ARB)
        for nombre, grupo, lods, sombra in ((f"ent_{esp}", cerca[esp], 3, True), (f"ent_{esp}_lejos", lejos_[esp], 1, False)):
            if grupo:
                inst["mallas"][nombre] = {"lods": lods, "colision": "ninguna", "sombra": sombra, "distancia_max": 0}
                inst["instancias"][nombre] = grupo
    print("árboles cerca", sum(map(len, cerca.values())), "lejos", sum(map(len, lejos_.values())))
    return arboles_tris(cerca, lejos_)


def arboles_tris(cerca, lejos_):
    total = 0
    for esp, g in cerca.items():
        total += len(g) * tris(AQUI / f"ent_{esp}.glb")
    return total + 12 * sum(map(len, lejos_.values()))


def tris(f):
    b = f.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    return sum(g["accessors"][p.get("indices", p["attributes"]["POSITION"])]["count"] // 3 for m in g["meshes"] for p in m["primitives"])


def coche_malla():
    """Sedán de los setenta visto de lejos: cofre y maletero planos, techo corto, cristales y ruedas."""
    partes = {"ent_coche": ([], [], [])}

    def quad(p, col):
        P, U, C = partes["ent_coche"]
        for t in ((0, 1, 2), (0, 2, 3)):
            P.extend(p[i] for i in t)
            U.extend([(0.5, 0.5)] * 3)
            C.extend([col] * 3)

    def cuerpo(x0, x1, x2, x3, a0, a1, z0, z1, lado, techo):
        base = [(x0, -a0, z0), (x3, -a0, z0), (x3, a0, z0), (x0, a0, z0)]
        top = [(x1, -a1, z1), (x2, -a1, z1), (x2, a1, z1), (x1, a1, z1)]
        for i in range(4):
            j = (i + 1) % 4
            quad([base[i], base[j], top[j], top[i]], lado)
        quad(top, techo)

    cuerpo(-2.6, -2.55, 2.55, 2.6, 0.94, 0.92, 0.38, 0.92, (0.8, 0.8, 0.8), (0.85, 0.85, 0.85))
    cuerpo(-1.35, -0.8, 0.55, 1.05, 0.88, 0.74, 0.92, 1.42, (0.04, 0.05, 0.06), (0.8, 0.8, 0.8))
    for x in (-1.7, 1.6):
        for s in (-1, 1):
            quad([(x - 0.36, s * 0.95, 0.0), (x + 0.36, s * 0.95, 0.0), (x + 0.36, s * 0.95, 0.62), (x - 0.36, s * 0.95, 0.62)][::(1 if s < 0 else -1)],
                 (0.015, 0.015, 0.015))
    escribe_glb(AQUI / "ent_aparcado.glb", partes)


def coches(T, inst):
    coche_malla()
    filas, tonos = [], []
    paleta = [(0.55, 0.55, 0.52), (0.04, 0.07, 0.16), (0.22, 0.03, 0.02), (0.12, 0.08, 0.04), (0.33, 0.27, 0.14), (0.02, 0.02, 0.02), (0.07, 0.14, 0.09),
              (0.45, 0.30, 0.03), (0.18, 0.2, 0.22), (0.3, 0.42, 0.55)]
    for tipo, ancho, calle, p in EJES:
        if tipo != "1" or cheb(*p.mean(0)) > 1000 or any(k_ in calle for k_ in ("BELT", "PKWY", "PARKWAY", "EXPW", "EXPY")):
            continue
        q = a_lo_largo(p, 6.4)
        if len(q) < 5:
            continue
        d = np.gradient(q, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-6)
        for i in range(2, len(q) - 2):
            for lado in (-1, 1):
                m = q[i] + np.array((-d[i, 1], d[i, 0])) * lado * (ancho / 2 - 1.25)
                k, j = int(Y1 - m[1]), int(m[0] - X0)
                if rng.random() > 0.4 or cheb(*m) <= DENTRO + 3 or not (0 <= k < Hh and 0 <= j < W) or T[k, j] != CALZADA:
                    continue
                filas.append([m[0], m[1], float(H(*m)[0] - caida(*m)), math.degrees(math.atan2(d[i, 1], d[i, 0])) + (0 if lado < 0 else 180), 1.0])
                tonos.append(paleta[int(rng.integers(len(paleta)))])
    inst["mallas"]["ent_aparcado"] = {"lods": 1, "colision": "ninguna", "sombra": True, "distancia_max": 900}
    inst["instancias"]["ent_aparcado"] = filas
    inst.setdefault("colores", {})["ent_aparcado"] = tonos
    return len(filas) * tris(AQUI / "ent_aparcado.glb")


def repetidas(T, rocas, barandas, inst):
    total = 0
    for i in range(5):
        for origen, destino in ((f"roca_{i}_lod1", f"ent_roca_{i}"), (f"roca_{i}_lod2", f"ent_roca_{i}_lod1"), (f"roca_{i}_lod2", f"ent_roca_{i}_lod2")):
            copia_glb(SAL / f"suelo/{origen}.glb", AQUI / f"{destino}.glb", {"suelo_roca": "ent_roca"})
        g = [[x, y, z - float(caida(x, y)), a, e] for x, y, z, a, e in rocas[i]]
        inst["mallas"][f"ent_roca_{i}"] = {"lods": 3, "colision": "ninguna", "sombra": False, "distancia_max": 0}
        inst["instancias"][f"ent_roca_{i}"] = g
        total += len(g) * tris(AQUI / f"ent_roca_{i}.glb")
    for origen, destino in (("baranda_lod1", "ent_baranda"), ("baranda_lod2", "ent_baranda_lod1"), ("baranda_lod2", "ent_baranda_lod2")):
        copia_glb(SAL / f"suelo/{origen}.glb", AQUI / f"{destino}.glb", {"suelo_detalle": "ent_detalle", "suelo_baranda": "ent_baranda"})
    inst["mallas"]["ent_baranda"] = {"lods": 3, "colision": "ninguna", "sombra": False, "distancia_max": 1400}
    inst["instancias"]["ent_baranda"] = [[x, y, z - float(caida(x, y)), a, e] for x, y, z, a, e in barandas]
    total += len(barandas) * tris(AQUI / "ent_baranda.glb")
    # farolas de la autopista y de las avenidas
    for nombre, origen in (("ent_farola_autopista", "farola_autopista"), ("ent_farola", "farola")):
        for o, d in ((f"{origen}_lod1", nombre), (f"{origen}_lod2", nombre + "_lod1"), (f"{origen}_lod2", nombre + "_lod2")):
            copia_glb(SAL / f"calle/{o}.glb", AQUI / f"{d}.glb", {"calle_metal": "ent_metal"})
        g = []
        for tipo, ancho, calle, p in EJES:
            rapida = tipo in ("2", "9")
            if (rapida != ("autopista" in nombre)) or not (rapida or (tipo == "1" and ancho > 12.5)) or cheb(*p.mean(0)) > 1700 or "VERRAZ" in calle:
                continue
            q = a_lo_largo(p, 42.0 if rapida else 36.0)
            d = np.gradient(q, axis=0)
            d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-6)
            for i in range(len(q) - 1):
                m = q[i] + np.array((d[i, 1], -d[i, 0])) * (ancho / 2 + 1.0)
                k, j = int(Y1 - m[1]), int(m[0] - X0)
                if cheb(*m) <= DENTRO + 4 or not (0 <= k < Hh and 0 <= j < W) or T[k, j] in (AGUA, CALZADA):
                    continue
                g.append([m[0], m[1], float(H(*m)[0] + 0.1 - caida(*m)), math.degrees(math.atan2(d[i, 0], -d[i, 1])), 1.0])
        inst["mallas"][nombre] = {"lods": 3, "colision": "ninguna", "sombra": False, "distancia_max": 1500}
        inst["instancias"][nombre] = g
        total += len(g) * tris(AQUI / f"{nombre}.glb")
    print("rocas", sum(map(len, rocas.values())), "barandas", len(barandas), "coches: ver aparte")
    return total


def materiales():
    def suelo_de(nombre):
        d = json.loads((SAL / "suelo/materiales.json").read_text(encoding="utf-8"))[nombre]
        return {**d, "a": f"../../suelo/tex/{d['a']}", "b": f"../../suelo/tex/{d['b']}"}

    def de(pieza, nombre):
        d = json.loads((SAL / pieza / "materiales.json").read_text(encoding="utf-8"))[nombre]
        return {k: (f"../{pieza}/{v}" if isinstance(v, str) and v.startswith("tex/") else v) for k, v in d.items()}

    m = {"ent_asfalto": suelo_de("suelo_asfalto"), "ent_carril": suelo_de("suelo_carril"), "ent_hormigon": suelo_de("suelo_hormigon"), "ent_cesped": suelo_de("suelo_cesped"),
         "ent_roca": suelo_de("suelo_roca"), "ent_detalle": {"tipo": "suelo_detalle"}, "ent_baranda": de("suelo", "suelo_baranda"),
         "ent_fachada": {"tipo": "opaco", "color": "tex/ent_fachada.png", "rugosidad": 0.85, "color_vertice": True, "variacion": 0.3},
         "ent_tejado": {"tipo": "opaco", "color": "tex/ent_tejado.png", "rugosidad": 0.9, "color_vertice": True, "variacion": 0.3},
         "ent_pintura": {"tipo": "opaco", "color": [1, 1, 1], "rugosidad": 0.7, "color_vertice": True, "tono": False},
         "ent_coche": {"tipo": "opaco", "color": [1, 1, 1], "rugosidad": 0.3, "metal": 0.15, "color_vertice": True, "tono": True},
         "ent_hoja": de("arboles", "arb_hoja"), "ent_corteza": de("arboles", "arb_corteza"), "ent_lejos": de("arboles", "arb_lejos"),
         "ent_metal": de("calle", "calle_metal")}
    (AQUI / "materiales.json").write_text(json.dumps(m, indent=1), encoding="utf-8")


def main():
    TRAB.mkdir(exist_ok=True)
    for f in AQUI.glob("*.glb"):
        f.unlink()
    texturas()
    T = clases()
    Image.fromarray(T * 20).save(TRAB / "clases.png")
    np.save(TRAB / "clases.npy", T)
    inst = {"mallas": {}, "instancias": {}}
    ocupado = np.zeros(T.shape, np.uint8)
    casas = edificios(ocupado)
    tierra = suelo(T)
    rocas, barandas = orilla(T, tierra, inst)
    murete(T, tierra, barandas)
    muelle_69(tierra)
    print("muelles", muelles(tierra), "pasos elevados", pasos(tierra))
    t_suelo = tierra.escribe(inst)
    t_casas = casas.escribe(inst)
    t_pint = pintura(T)
    n_pint = t_pint.escribe(inst, 0)
    for m in inst["mallas"]:
        if m.startswith("ent_pintura"):
            inst["mallas"][m]["distancia_max"] = 900
    t_arb = arboles(T, ocupado, inst)
    t_rep = repetidas(T, rocas, barandas, inst) + coches(T, inst)
    materiales()
    (AQUI / "instancias.json").write_text(json.dumps(inst, separators=(",", ":"), default=lambda v: round(float(v), 3)))
    total = t_suelo[0] + t_casas[0] + n_pint[0] + t_arb + t_rep
    cifras = {"suelo": t_suelo, "casas": t_casas, "pintura": n_pint[0], "arboles_lod0": t_arb, "repetidas_lod0": t_rep, "total_lod0": total}
    (TRAB / "cifras.json").write_text(json.dumps(cifras))
    print(cifras, "mallas", len(inst["mallas"]))


if __name__ == "__main__":
    main()
