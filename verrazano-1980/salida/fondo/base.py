"""Geometría, terreno, costa y escritura de .glb de la pieza Fondo (la usan gen.py y hitos.py)."""
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, "D:/dev/verrazano-1980/tools")
import geo  # noqa: E402

AQUI = Path(__file__).resolve().parent
TEX = AQUI / "tex"
PBR = geo.DL / "pbr"
DAT = geo.DL / "fondo"
rng = np.random.default_rng(1980)

T1 = np.array([-369.9, -264.3])                              # torre de Brooklyn
D = np.array([0.91651272, 0.40000555])
NL = np.array([-D[1], D[0]])
PEAJE = np.array([-2455.0, -1008.0])
PUENTE = T1 - D * 650                                        # centro del vano: desde donde se mira
RECT = (-1200.0, -2700.0, 2700.0, 2700.0)                    # lo de dentro es de las piezas Suelo y Entorno


def ll(lat, lon):
    x, y = geo.a_local(lon, lat)
    return np.array([float(x), float(y)])


def xy(geom):
    """Geometría de Overpass (lista de {lat, lon}) a metros locales."""
    x, y = geo.a_local(np.array([q["lon"] for q in geom]), np.array([q["lat"] for q in geom]))
    return np.column_stack([x, y])


def lin(r, g, b):
    return tuple((np.array([r, g, b]) / 255.0) ** 2.2)


def datos(nombre):
    f = DAT / f"{nombre}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


# ------------------------------------------------------------------ terreno y costa
L, PT, PM = 20000.0, 16.0, 10.0                              # medio lado, paso del relieve y de la máscara


def _relieve():
    a = np.array(Image.open(DAT / "terreno_horizonte.tif"), np.float32)
    a = np.where(np.isfinite(a) & (np.abs(a) < 500), a, 0.0)
    a = np.maximum(a, 0.0)
    # el relieve descargado lleva la estatua y los edificios de Liberty y Ellis como si fueran suelo: las dos islas son llanas
    X, Y = np.meshgrid(-L + (np.arange(a.shape[1]) + 0.5) * PT, L - (np.arange(a.shape[0]) + 0.5) * PT)
    for x, y, r in ((-985.4, 8680.5, 300.0), (*ll(40.6994, -74.0396), 450.0)):
        a[np.hypot(X - x, Y - y) < r] = np.minimum(a[np.hypot(X - x, Y - y) < r], 2.5)
    return a


ALT = _relieve()


def _tierra():
    """Máscara de tierra a partir de la línea de costa de OSM (la tierra queda a la izquierda del trazado)."""
    n = int(2 * L / PM)
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    votos = []
    for e in datos("costa"):
        if "geometry" not in e:
            continue
        q = xy(e["geometry"])
        d.line([((x + L) / PM, (L - y) / PM) for x, y in q], fill=1, width=1)
        for a, b in zip(q[:-1], q[1:]):
            v = b - a
            largo = np.hypot(*v)
            if largo > 4:
                izq = np.array([-v[1], v[0]]) / largo
                m = (a + b) / 2
                votos.append((m + izq * 14, 1))
                votos.append((m - izq * 14, -1))
    barrera = np.asarray(im) > 0
    et, k = ndimage.label(~barrera)
    p = np.array([v[0] for v in votos])
    s = np.array([v[1] for v in votos])
    i, j = ((L - p[:, 1]) / PM).astype(int), ((p[:, 0] + L) / PM).astype(int)
    ok = (i >= 0) & (i < n) & (j >= 0) & (j < n)
    suma = np.bincount(et[i[ok], j[ok]], weights=s[ok], minlength=k + 1)
    suma[0] = 0
    tierra = suma[et] > 0
    tierra |= barrera & ndimage.binary_dilation(tierra)
    return tierra


TIERRA = _tierra()
SDF = (ndimage.distance_transform_edt(TIERRA) - ndimage.distance_transform_edt(~TIERRA)).astype(np.float32) * PM
SDF -= np.sign(SDF) * PM / 2


def _muestra_rejilla(a, x, y, paso):
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    return ndimage.map_coordinates(a, [(L - y) / paso - 0.5, (x + L) / paso - 0.5], order=1, mode="nearest")


def sdf(x, y):
    return _muestra_rejilla(SDF, x, y, PM)


def suelo(x, y):
    """Altitud del suelo (mínimo 1,6 m en tierra: muelles y escolleras)."""
    return np.maximum(_muestra_rejilla(ALT, x, y, PT), 1.6)


def h1(x, y):
    return float(suelo(x, y)[0])


def en_tierra(x, y):
    return float(sdf(x, y)[0]) > 0


# ------------------------------------------------------------------ geometría
MALLAS = defaultdict(lambda: defaultdict(lambda: ([], [], [])))      # "malla@lod" -> material -> (pos, uv, color)


def tri(malla, mat, p, uv, col=(1, 1, 1)):
    P, U, C = MALLAS[malla][mat]
    P.extend(p)
    U.extend(uv)
    C.extend([col] * 3)


def quad(malla, mat, p, uv, col=(1, 1, 1)):
    tri(malla, mat, (p[0], p[1], p[2]), (uv[0], uv[1], uv[2]), col)
    tri(malla, mat, (p[0], p[2], p[3]), (uv[0], uv[2], uv[3]), col)


def banda(b, h):
    """v del atlas para la altura h (0..12 m) dentro de la banda de fachada b."""
    return (b * 256 + 254 - h / 12.0 * 252) / 2048.0


def uvt(cas, s, t):
    """Casillas de la banda 7 del atlas: 0 alquitrán, 1 pizarra, 2 teja, 3 hormigón, 4 blanco (se tiñe)."""
    if cas >= 4:
        return (0.55 + 0.4 * s, (1800 + 240 * t) / 2048.0)
    return ((cas * 256 + 8 + 240 * s) / 2048.0, (1800 + 240 * t) / 2048.0)


LISO4 = [uvt(4, 0, 1), uvt(4, 1, 1), uvt(4, 1, 0), uvt(4, 0, 0)]


def muro(m, a, b, z0, z1, band, col, u0=0.0, tramo=12.0):
    """Pared de a a b (antihorario visto desde arriba = cara hacia fuera)."""
    largo = float(np.hypot(b[0] - a[0], b[1] - a[1]))
    ua, ub = u0 / 48.0, (u0 + largo) / 48.0
    z = z0
    while z < z1 - 0.05:
        zz = min(z + tramo, z1)
        vh = (zz - z) * 12.0 / tramo if tramo != 12.0 else zz - z
        vh = min(12.0, vh)
        quad(m, "ciudad", [(a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], zz), (a[0], a[1], zz)],
             [(ua, banda(band, 0)), (ub, banda(band, 0)), (ub, banda(band, vh)), (ua, banda(band, vh))], col)
        z = zz
    return u0 + largo


def area2(p):
    x, y = p[:, 0], p[:, 1]
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def orejas(p):
    idx = list(range(len(p)))
    out = []
    cruz = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guard = 0
    while len(idx) > 3 and guard < 500:
        guard += 1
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


def simplifica(p, tol):
    p = list(p)
    if len(p) > 1 and np.allclose(p[0], p[-1]):
        p = p[:-1]
    while len(p) > 4:
        d = []
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            base = np.hypot(*(c - a)) + 1e-9
            d.append(abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / base)
        k = int(np.argmin(d))
        if d[k] > tol:
            break
        p.pop(k)
    p = np.array(p)
    return p if area2(p) > 0 else p[::-1]


def prisma(m, p, z0, z1, band, col=(1, 1, 1), tejado=0, coltej=(1, 1, 1), tramo=12.0):
    u = 0.0
    for i in range(len(p)):
        u = muro(m, p[i], p[(i + 1) % len(p)], z0, z1, band, col, u, tramo)
    lo, t = p.min(0), np.ptp(p, axis=0) + 1e-6
    for tr in orejas(p):
        tri(m, "ciudad", [(p[i][0], p[i][1], z1) for i in tr], [uvt(tejado, *((p[i] - lo) / t)) for i in tr], coltej)


def rect(c, ang, largo, ancho):
    e = np.array([np.cos(ang), np.sin(ang)]) * largo / 2
    f = np.array([-np.sin(ang), np.cos(ang)]) * ancho / 2
    c = np.asarray(c, float)
    return np.array([c - e - f, c + e - f, c + e + f, c - e + f])


def caja(m, c, ang, largo, ancho, z0, z1, col, band=None, tejado=4, coltej=None, tramo=12.0):
    p = rect(c, ang, largo, ancho)
    u = 0.0
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]
        if band is None:                                     # caja lisa teñida
            quad(m, "ciudad", [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], LISO4, col)
        else:
            u = muro(m, a, b, z0, z1, band, col, u, tramo)
    quad(m, "ciudad", [(*q, z1) for q in p], [uvt(tejado, 0, 0), uvt(tejado, 1, 0), uvt(tejado, 1, 1), uvt(tejado, 0, 1)],
         col if coltej is None else coltej)


def casa(m, c, ang, largo, ancho, z0, alto, band, col, tejado, coltej=(1, 1, 1), subida=2.2):
    """Casa a dos aguas: 4 paredes, 2 faldones y 2 hastiales."""
    p = rect(c, ang, largo, ancho)
    u = 0.0
    for i in range(4):
        u = muro(m, p[i], p[(i + 1) % 4], z0, z0 + alto, band, col, u)
    z = z0 + alto
    r0, r1 = (p[0] + p[3]) / 2, (p[1] + p[2]) / 2
    R0, R1 = (*r0, z + subida), (*r1, z + subida)
    A, B, C, E = [(*q, z) for q in p]
    q = [uvt(tejado, 0, 1), uvt(tejado, 1, 1), uvt(tejado, 1, 0), uvt(tejado, 0, 0)]
    quad(m, "ciudad", [A, B, R1, R0], q, coltej)
    quad(m, "ciudad", [C, E, R0, R1], q, coltej)
    for tr in ((B, C, R1), (E, A, R0)):
        tri(m, "ciudad", tr, [(0.1, banda(band, 0.5)), (0.3, banda(band, 0.5)), (0.2, banda(band, 2.5))], col)


def cilindro(m, c, r0, r1, z0, z1, col, lados=8, cas=4):
    a = np.linspace(0, 2 * np.pi, lados + 1)
    for i in range(lados):
        p = lambda r, k, z: (c[0] + r * np.cos(a[k]), c[1] + r * np.sin(a[k]), z)
        quad(m, "ciudad", [p(r0, i, z0), p(r0, i + 1, z0), p(r1, i + 1, z1), p(r1, i, z1)],
             [uvt(cas, 0, 1), uvt(cas, 1, 1), uvt(cas, 1, 0), uvt(cas, 0, 0)], col)
        if r1 > 0.05:
            tri(m, "ciudad", [(c[0], c[1], z1), p(r1, i, z1), p(r1, i + 1, z1)], [uvt(cas, 0.5, 0.5)] * 3, col)


OTONO = [(150, 86, 36), (118, 96, 40), (146, 62, 30), (178, 128, 38), (84, 88, 42), (120, 70, 36), (160, 104, 40), (96, 92, 46)]


ARBOLES = [[] for _ in OTONO]                               # instancias [x, y, z, giro, escala] de cada tipo de árbol
ANCHO_ARBOL = 14.0


def copa(x, y, z, ancho):
    """Un árbol: instancia de uno de los ocho tipos (uno por color de otoño)."""
    k = int(rng.integers(len(OTONO)))
    zc = float(curvar(np.array([[x, y, z]], float))[0, 2])
    ARBOLES[k].append([round(float(x), 1), round(float(y), 1), round(zc - 0.5, 2), int(rng.integers(360)), round(ancho / ANCHO_ARBOL, 2)])


def mallas_arbol():
    """Las ocho copas: redondeadas e irregulares, 20, 12 y 8 triángulos según el nivel."""
    for k, rgb in enumerate(OTONO):
        col = lin(*rgb)
        alto = ANCHO_ARBOL * rng.uniform(0.75, 1.05)
        u, v = rng.uniform(0, 0.6), rng.uniform(0, 0.6)
        uvs = [(u, v + 0.3), (u + 0.25, v + 0.3), (u + 0.12, v)]
        for lod, (lados, anillos) in enumerate(((5, ((0.22, 0.46), (0.70, 0.40))), (6, ((0.45, 0.5),)), (4, ((0.45, 0.5),)))):
            m = f"arbol_{k}@{lod}"
            fase = rng.uniform(0, np.pi)
            aros = []
            for n, (h, r) in enumerate(anillos):
                a = fase + n * np.pi / lados + np.arange(lados) * 2 * np.pi / lados
                rr = ANCHO_ARBOL * r * rng.uniform(0.82, 1.15, lados)
                zz = alto * (h + rng.uniform(-0.07, 0.07, lados))
                aros.append([(rr[i] * np.cos(a[i]), rr[i] * np.sin(a[i]), zz[i]) for i in range(lados)])
            cima, pie = (0.0, 0.0, alto), (0.0, 0.0, 0.0)
            oscuro, medio = tuple(c * 0.6 for c in col), tuple(c * 0.85 for c in col)
            for i in range(lados):
                q = (i + 1) % lados
                bajo, sup = aros[0], aros[-1]
                tri(m, "copa", (bajo[q], bajo[i], pie), uvs, oscuro)
                tri(m, "copa", (sup[i], sup[q], cima), uvs, col)
                if len(aros) == 2:
                    tri(m, "copa", (bajo[i], bajo[q], sup[i]), uvs, medio)
                    tri(m, "copa", (bajo[q], sup[q], sup[i]), uvs, medio)


# ------------------------------------------------------------------ salida
def curvar(p):
    """Curvatura de la Tierra (con refracción), entrando poco a poco como en la pieza Entorno."""
    d2 = p[:, 0] ** 2 + p[:, 1] ** 2
    w = np.clip((np.maximum(np.abs(p[:, 0]), np.abs(p[:, 1])) - 760) / 840, 0, 1)
    z = p[:, 2]
    p[:, 2] = np.where(z > 0.3, np.maximum(z - w * 0.87 * d2 / (2 * 6371000.0), 0.3), z)
    return p


def glb(ruta, partes, origen, curva=True):
    """partes: {material: (pos, uv, color)} en metros con z arriba; se escribe como export_yup, relativo a `origen`."""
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
        p = np.array(P, np.float64)
        if curva:
            p = curvar(p)
        p[:, 0] -= origen[0]
        p[:, 1] -= origen[1]
        p = np.column_stack([p[:, 0], p[:, 2], -p[:, 1]]).astype(np.float32)
        t = p.reshape(-1, 3, 3)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        largo = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.where(largo > 1e-9, n / np.maximum(largo, 1e-9), (0, 1, 0))
        n = np.repeat(n, 3, axis=0)
        if mat == "copa":                                    # luz suave y sin caras negras
            n = n * 0.55 + np.array([0, 0.7, 0])
            n /= np.linalg.norm(n, axis=1, keepdims=True)
        n = n.astype(np.float32)
        col = np.column_stack([np.clip(np.array(C, np.float32), 0, 4), np.ones(len(C), np.float32)])
        mats.append({"name": mat, "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.85}})
        prims.append({"attributes": {"POSITION": acc(p, "VEC3"), "NORMAL": acc(n, "VEC3"), "TEXCOORD_0": acc(np.array(U, np.float32), "VEC2"),
                                     "COLOR_0": acc(col, "VEC4")}, "material": len(mats) - 1})
        total += len(P) // 3
    nombre = ruta.stem
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": nombre}],
         "meshes": [{"name": nombre, "primitives": prims}], "materials": mats, "accessors": accs, "bufferViews": vistas,
         "buffers": [{"byteLength": len(bin_)}]}
    s = json.dumps(j).encode()
    s += b" " * (-len(s) % 4)
    ruta.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(s) + len(bin_)) + struct.pack("<II", len(s), 0x4E4F534A) + s
                     + struct.pack("<II", len(bin_), 0x004E4942) + bytes(bin_))
    return total
