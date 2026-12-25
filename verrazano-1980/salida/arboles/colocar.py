"""python colocar.py : junta las vistas del lod2 en tex/lejos.png y coloca los árboles -> instancias.json.

Ningún tronco en calzada, acera de paseo, senda, aparcamiento, pista, agua ni edificio (máscara de salida/suelo/altura.npz
más los anillos de datos/edificios1980.json); las copas se encogen donde pasa el tablero del puente. Los árboles del parque
(marca «fijo») van en el punto exacto de la foto de 1980, con ancho y alto por separado (octavo número de la instancia).
Informe en _trabajo/colocacion.json.
"""
import json
import math
import random
import struct
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from matplotlib.path import Path as Contorno
from PIL import Image
from scipy import ndimage

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent.parent / "tools"))
import geo
from arboles_parque import ZONA
from suelo_altura import altura

meta = json.loads((AQUI / "_trabajo/meta.json").read_text())

# ---------------------------------------------------------------- atlas del lod2
atlas = np.zeros((2048, 2048, 4), np.uint8)
for nombre, m in meta.items():
    for i in range(3):
        a = np.array(Image.open(AQUI / "_trabajo" / f"{nombre}_{i}.png").convert("RGBA").resize((256, 256), Image.LANCZOS))
        op = a[..., 3] > 110
        _, (ii, jj) = ndimage.distance_transform_edt(~op, return_indices=True)
        a[..., :3] = np.clip(a[ii, jj, :3] * np.array((1.34, 1.32, 1.25)), 0, 255)   # las vistas traen sombra propia
        a[:2, :, 3] = a[:, :1, 3] = a[:, -1:, 3] = 0
        k = m["celda"] + i
        atlas[(k // 8) * 256:(k // 8 + 1) * 256, (k % 8) * 256:(k % 8 + 1) * 256] = a
Image.fromarray(atlas, "RGBA").save(AQUI / "tex/lejos.png")

# ---------------------------------------------------------------- máscaras
with np.load(AQUI.parent / "suelo/altura.npz") as f:
    tipo, nombres, x0, y1, paso = f["tipo"], [str(n) for n in f["nombres"]], float(f["x0"]), float(f["y1"]), float(f["paso"])
N = tipo.shape[0]
malo = np.isin(tipo, [nombres.index(n) for n in ("agua", "calzada", "bordillo", "aparcamiento", "senda", "edificio", "pista", "paseo",
                                                 "escollera")])
edif = np.zeros((N, N), np.uint8)
for e in json.loads((geo.RAIZ / "datos/edificios1980.json").read_text(encoding="utf-8")):
    an = e.get("anillos") or [e.get("anillo") or e.get("puntos")]
    a = np.asarray(an[0], float)
    cv2.fillPoly(edif, [np.round(np.column_stack([(a[:, 0] - x0) / paso, (y1 - a[:, 1]) / paso])).astype(np.int32)], 1)
malo |= edif > 0
# solar vacío de 1980 (observado1980.md): la máscara del suelo aún marca las casas de hoy; manda el catastro de 1980
SOLAR = np.array([(-170, 190), (-137, 222), (-21, 139), (-86, 59)], float)
solar = np.zeros((N, N), np.uint8)
cv2.fillPoly(solar, [np.round(np.column_stack([(SOLAR[:, 0] - x0) / paso, (y1 - SOLAR[:, 1]) / paso])).astype(np.int32)], 1)
solar_suelo = (solar > 0) & (edif == 0) & np.isin(tipo, [nombres.index(n) for n in ("cesped", "tierra", "edificio", "aparcamiento")])
malo &= ~solar_suelo
libre_d = ndimage.distance_transform_edt(~malo) * paso
edif_d = ndimage.distance_transform_edt((edif == 0) & ((tipo != nombres.index("edificio")) | solar_suelo)) * paso


def celda(x, y):
    return int(np.clip((y1 - y) / paso, 0, N - 1)), int(np.clip((x - x0) / paso, 0, N - 1))


def suelo_de(x, y):
    return nombres[tipo[celda(x, y)]]


def colocar(x, y, margen, radio_busca=6.0):
    """Devuelve el sitio libre más próximo a (x, y) con `margen` metros alrededor, o None."""
    i, j = celda(x, y)
    if libre_d[i, j] >= margen:
        return x, y
    r = int(radio_busca / paso)
    sub = libre_d[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1]
    ii, jj = np.nonzero(sub >= margen + 0.1)
    if not len(ii):
        return None
    ii, jj = ii + max(0, i - r), jj + max(0, j - r)
    k = np.argmin((ii - i) ** 2 + (jj - j) ** 2)
    nx, ny = x0 + (jj[k] + .5) * paso, y1 - (ii[k] + .5) * paso
    return (float(nx), float(ny)) if math.hypot(nx - x, ny - y) <= radio_busca else None


# ---------------------------------------------------------------- tablero del puente: cota inferior por metro
def triangulos_glb(fichero):
    b = fichero.read_bytes()
    lj = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + lj])
    bin0 = 20 + lj + 8

    def acc(k):
        a = j["accessors"][k]
        v = j["bufferViews"][a["bufferView"]]
        t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
        c = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        paso_b = v.get("byteStride", 0)
        ini = bin0 + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        if paso_b and paso_b != c * np.dtype(t).itemsize:
            r = np.frombuffer(b, np.uint8, (a["count"] - 1) * paso_b + c * np.dtype(t).itemsize, ini)
            return np.stack([np.frombuffer(r[i * paso_b:i * paso_b + c * np.dtype(t).itemsize].tobytes(), t) for i in range(a["count"])])
        return np.frombuffer(b, t, a["count"] * c, ini).reshape(-1, c)

    for nodo in j["nodes"]:
        if "mesh" not in nodo:
            continue
        o = np.array(nodo.get("translation", (0, 0, 0)))
        for p in j["meshes"][nodo["mesh"]]["primitives"]:
            v = acc(p["attributes"]["POSITION"]) + o
            v = np.column_stack([v[:, 0], -v[:, 2], v[:, 1]])
            yield v[acc(p["indices"]).ravel().astype(int)].reshape(-1, 3, 3)


tablero = np.full((1600, 1600), 1e9, np.float32)
pj = AQUI.parent / "puente/instancias.json"
if pj.exists():
    tris = []
    for n, lst in json.loads(pj.read_text())["instancias"].items():
        fich = AQUI.parent / f"puente/{n}_lod1.glb"
        if not fich.exists():
            fich = AQUI.parent / f"puente/{n}.glb"
        for x, y, z, g, e in lst:
            if abs(x) > 900 or abs(y) > 900 or not fich.exists():
                continue
            c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
            for t in triangulos_glb(fich):
                w = np.stack([x + e * (c * t[..., 0] - s * t[..., 1]), y + e * (s * t[..., 0] + c * t[..., 1]), z + e * t[..., 2]], -1)
                ok = (np.abs(w[..., :2]) < 795).all((1, 2))
                tris.append(w[ok])
    if tris:
        t = np.concatenate(tris)
        cen = t.mean(1)
        t = t[cen[:, 2] > altura(cen[:, 0], cen[:, 1]) + 2.5]
        t = t[np.argsort(-t[..., 2].min(1))]
        for q in t:
            cv2.fillConvexPoly(tablero, np.round(np.column_stack([q[:, 0] + 800, 800 - q[:, 1]])).astype(np.int32), float(q[:, 2].min()))


def techo(x, y, radio):
    i, j, r = int(800 - y), int(x + 800), int(math.ceil(radio))
    return float(tablero[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1].min(initial=1e9))


# ---------------------------------------------------------------- árboles
def modelo(esp, alto):
    g = esp.split()[0]
    if g == "Platanus":
        return "platano_g" if alto >= 15 else "platano_m" if alto >= 10.5 else "platano_p"
    if esp.startswith("Acer saccharinum") or g in ("Zelkova", "Celtis"):
        return "arce_plateado"
    return {"Acer": "arce_noruego", "Ulmus": "olmo", "Quercus": "roble_pantanos", "Tilia": "tilo", "Ostrya": "tilo", "Robinia": "acacia",
            "Gleditsia": "acacia", "Styphnolobium": "acacia", "Ailanthus": "acacia", "Fraxinus": "acacia", "Ginkgo": "ginkgo",
            "Pyrus": "peral", "Prunus": "peral", "Crataegus": "peral", "Cornus": "peral", "Morus": "peral"}.get(g, "arce_noruego")


# monumentos y piezas del parque: sin troncos encima (x, y, radio)
HITOS = [(-16.6, 52.8, 9.0), (-42.7, 69.7, 6.0), (2.6, 39.5, 4.0), (-5.6, 71.4, 2.5), (-9, 46, 4.0)]
rng = random.Random(1980)
todos = json.loads((geo.RAIZ / "datos/arboles1980.json").read_text(encoding="utf-8"))
parque80 = [a for a in todos if a.get("fijo")]            # los del parque, leídos uno a uno en la foto de 1980 (tools/arboles_parque.py)
datos = [a for a in todos if not a.get("fijo")]           # los «retirado» también pasan, para gastar los mismos números al azar, y se tiran al final
inst = {n: [] for n in meta}
inst["hojarasca"] = []
movidos, quitados, encogidos = [], [], 0
colocados = []
zona80, intrusos80 = Contorno(ZONA), []
retirados = set()                                         # puestos en `colocados` de los árboles retirados
sobran = set()                                            # (malla, posición en su lista) de lo que sale de un árbol retirado
for a in datos:
    x, y, alto = a["x"], a["y"], a["alto_m"]
    n = modelo(a["especie"], alto)
    if a["tipo"] == "ladera" and rng.random() < 0.12:
        n = "pino_negro"
    esc = max(.5, min(1.35, alto / meta[n]["alto"]))
    margen = max(.35, meta[n]["tronco"] * esc + .2)
    sitio = colocar(x, y, margen) or colocar(x, y, .2, 10.0)
    if sitio is None:
        quitados.append((x, y, a["tipo"], "sin sitio"))
        continue
    for hx, hy, hr in HITOS:
        d = math.hypot(sitio[0] - hx, sitio[1] - hy)
        if d < hr:
            sitio = None
            break
    if sitio is None:
        quitados.append((x, y, a["tipo"], "monumento"))
        continue
    if math.hypot(sitio[0] - x, sitio[1] - y) > .05:
        movidos.append(math.hypot(sitio[0] - x, sitio[1] - y))
    x, y = sitio
    i, j = celda(x, y)
    # copa que no atraviese fachadas en exceso
    d_e = float(edif_d[i, j])
    tope = max(2.2, d_e * 1.8) / meta[n]["radio"]
    if tope < esc:
        esc = max(tope, esc * .65)
        encogidos += 1
    z = float(altura(x, y))
    t = techo(x, y, meta[n]["radio"] * esc * .8)
    if t < z + meta[n]["alto"] * esc:
        e2 = (t - z - .4) / meta[n]["alto"]
        if e2 < .35:
            quitados.append((x, y, a["tipo"], "bajo el puente"))
            continue
        esc = e2
        encogidos += 1
    fuera80 = a.get("retirado") or zona80.contains_point((x, y))       # uno de calle desplazado hasta el parque sería un árbol de más
    if fuera80:
        sobran.add((n, len(inst[n])))
    inst[n].append([round(x, 2), round(y, 2), round(z - .06, 2), round(rng.uniform(0, 360), 1), round(esc, 3)])
    colocados.append((x, y, a["tipo"], n, esc))
    if fuera80:
        retirados.add(len(colocados) - 1)
        if not a.get("retirado"):
            intrusos80.append((a["tipo"], a["especie"], round(x, 1), round(y, 1)))

# sotobosque de las laderas (la maleza se ve en la foto de 1996; posiciones de arbustos sin censo)
for x, y, t, n, esc in colocados:
    if t != "ladera":
        continue
    for _ in range(2):
        a, d = rng.uniform(0, 6.283), rng.uniform(1.2, 3.8)
        p = (x + d * math.cos(a), y + d * math.sin(a))
        i, j = celda(*p)
        if libre_d[i, j] > 1.0 and abs(p[0]) < 750 and abs(p[1]) < 750:
            inst["arbusto"].append([round(p[0], 2), round(p[1], 2), round(float(altura(*p)) - .08, 2), round(rng.uniform(0, 360), 1),
                                    round(rng.uniform(.45, 1.0), 2)])
npr = np.random.default_rng(1027)


def azar_en(mascara, n):
    """n puntos al azar (con repetición de celda) dentro de una máscara de celdas."""
    ii, jj = np.nonzero(mascara)
    if not len(ii) or n <= 0:
        return np.zeros((0, 2))
    k = npr.integers(0, len(ii), n)
    return np.column_stack([x0 + (jj[k] + npr.random(n)) * paso, y1 - (ii[k] + npr.random(n)) * paso])


yy, xx = np.mgrid[0:N, 0:N]
zona = (np.abs(x0 + (xx + .5) * paso) < 707) & (np.abs(y1 - (yy + .5) * paso) < 707)
del xx, yy

# ---- solar: matorral en manchas, árboles sueltos y hierba alta
sol = solar_suelo & (libre_d > .7)
for p in azar_en(sol, 9):
    n = rng.choice(("acacia", "acacia", "arce_noruego", "olmo", "peral"))
    inst[n].append([round(float(p[0]), 2), round(float(p[1]), 2), round(float(altura(*p)) - .06, 2), round(rng.uniform(0, 360), 1),
                    round(rng.uniform(.42, .72), 3)])
for c in azar_en(sol, 30):
    for _ in range(rng.randint(2, 8)):
        p = c + npr.normal(0, 1.6, 2)
        if sol[celda(*p)]:
            inst["arbusto"].append([round(float(p[0]), 2), round(float(p[1]), 2), round(float(altura(*p)) - .1, 2),
                                    round(rng.uniform(0, 360), 1), round(rng.uniform(.4, 1.25), 2)])

# ---- hojarasca: corros al pie de los árboles y regueros en la cuneta, solo donde el suelo es llano
def llano_en(q, tol=.09):
    z = altura(q[:, 0], q[:, 1])
    return z if z.max() - z.min() <= tol else None


def hoja_suelo(nombre, p, g, e, ax, ay):
    u = np.array((math.cos(g), math.sin(g)))
    v = np.array((-u[1], u[0]))
    q = np.array([p, p + u * ax * e * .8 + v * ay * e * .8, p + u * ax * e * .8 - v * ay * e * .8,
                  p - u * ax * e * .8 + v * ay * e * .8, p - u * ax * e * .8 - v * ay * e * .8])
    z = llano_en(q)
    if z is None or nombres[tipo[celda(*p)]] in ("agua", "escollera") or edif[celda(*p)]:
        return
    inst.setdefault(nombre, []).append([round(float(p[0]), 2), round(float(p[1]), 2), round(float(z.max()) + .008, 3),
                                        round(math.degrees(g) % 360, 1), round(e, 2)])


for k, (x, y, t, n, esc) in enumerate(colocados):
    if t == "patio":
        continue
    for _ in range(5 if t == "parque" else 2):
        antes = len(inst["hojarasca"])
        a, d = rng.uniform(0, 6.283), rng.uniform(0, meta[n]["radio"] * esc * .75)
        hoja_suelo("hojarasca", np.array((x + d * math.cos(a), y + d * math.sin(a))), rng.uniform(0, 6.283), rng.uniform(.5, 1.0), 1, 1)
        if k in retirados and len(inst["hojarasca"]) > antes:
            sobran.add(("hojarasca", antes))

calz = tipo == nombres.index("calzada")
acera = np.isin(tipo, [nombres.index(n) for n in ("acera", "mediana", "paseo")])
cuneta = calz & ndimage.binary_dilation(acera, iterations=1) & zona
suave = ndimage.gaussian_filter(acera.astype(np.float32), 2.5)
gy, gx = np.gradient(suave)
arboles_xy = np.array([(a[0], a[1]) for a in colocados])
ii, jj = np.nonzero(cuneta)
pc = np.column_stack([x0 + (jj + .5) * paso, y1 - (ii + .5) * paso])
from scipy.spatial import cKDTree

cerca = cKDTree(arboles_xy).query(pc)[0]
peso = np.where(cerca < 7, 1.0, .08)
elegidos = npr.choice(len(pc), 3200, replace=False, p=peso / peso.sum())
usados = []
for k in elegidos:
    nx_, ny_ = gx[ii[k], jj[k]], -gy[ii[k], jj[k]]          # hacia la acera
    L = math.hypot(nx_, ny_)
    if L < 1e-4:
        continue
    g = math.atan2(ny_, nx_) + math.pi / 2 + rng.uniform(-.06, .06)
    p = pc[k] + np.array((nx_, ny_)) / L * rng.uniform(-.05, .1)
    hoja_suelo("hojarasca_bordillo", p, g, rng.uniform(.6, 1.15), 1.2, .28)

# ---- hierba cercana: césped del parque, bordes de senda, laderas y solar
cesped = (tipo == nombres.index("cesped")) & (libre_d > .25) & zona
parque = np.zeros((N, N), np.uint8)
for prop, g in geo.capa("parques"):
    for an in geo.anillos(g):
        e = an[0]
        if len(e) > 100 and abs(e[:, 0].min() + 92) < 4 and abs(e[:, 1].max() - 105) < 4:
            cv2.fillPoly(parque, [np.round(np.column_stack([(e[:, 0] - x0) / paso, (y1 - e[:, 1]) / paso])).astype(np.int32)], 1)
assert parque.any(), "falta el contorno del parque"
dura = np.isin(tipo, [nombres.index(n) for n in ("senda", "paseo", "acera", "hormigon", "pista")])
d_dura = ndimage.distance_transform_edt(~dura) * paso
d_senda = ndimage.distance_transform_edt(~np.isin(tipo, [nombres.index(n) for n in ("senda", "paseo")])) * paso
ladera = np.zeros((N, N), bool)
for x, y, t, n, esc in colocados:
    if t == "ladera":
        i, j = celda(x, y)
        ladera[max(0, i - 8):i + 9, max(0, j - 8):j + 9] = True
HITOS_H = [(-16.6, 52.0, 8.0), (-42.7, 69.7, 3.0), (2.6, 39.5, 1.5)]
for mascara, n, mezcla in (
        # el prado segado no lleva matas: lo cubre el césped del motor (VHierba) y sueltas se veían como manchas
        (cesped & (parque > 0) & (d_dura < .45), 2600, (.8, .2, 0)),        # orillas sin recortar
        (cesped & (d_senda < .6) & (parque == 0), 2600, (.6, .4, 0)),       # junto a las sendas
        (cesped & ladera, 5000, (.1, .4, .5)),                              # laderas
        (solar_suelo & (libre_d > .25), 5800, (0, .2, .8))):              # solar
    pts = azar_en(mascara, int(n))
    cual = npr.choice(3, len(pts), p=mezcla)
    zs = altura(pts[:, 0], pts[:, 1]) if len(pts) else []
    for p, k, z in zip(pts, cual, zs):
        if any(math.hypot(p[0] - a, p[1] - b) < r for a, b, r in HITOS_H):
            continue
        inst.setdefault(("hierba_a", "hierba_b", "hierba_c")[k], []).append(
            [round(float(p[0]), 2), round(float(p[1]), 2), round(float(z), 3), round(float(npr.uniform(0, 360)), 1),
             round(float(npr.uniform(.7, 1.3) * (1.45 if solar_suelo[celda(*p)] else 1.0)), 2)])

# ---- el parque de 1980: cada árbol en su sitio, con el alto y la copa medidos en la foto
for n, v in inst.items():
    fuera = {k for m, k in sobran if m == n}
    if fuera:
        inst[n] = [p for k, p in enumerate(v) if k not in fuera]
MODELOS80 = {"Platanus": ("platano_g", "platano_alto", "platano_m", "platano_p"), "Acer": ("arce_noruego", "arce_alto", "arce_joven"),
             "Quercus": ("roble_pantanos", "roble_joven"), "Tilia": ("tilo",), "Crataegus": ("peral",), "Ailanthus": ("acacia",),
             "Conifera": ("abeto",),
             "arbusto": ("arbusto",)}
azar80 = random.Random(1981)
puestos80, corridos80, perdidos80 = [], {}, []
for a in parque80:
    ancho = {n: a["copa_m"] / (1.8 * meta[n]["radio"]) for n in MODELOS80[a["especie"].split()[0]]}
    largo = {n: a["alto_m"] / meta[n]["alto"] for n in ancho}
    n = min(ancho, key=lambda m: abs(math.log(ancho[m] / largo[m])) + .8 * abs(math.log(largo[m])))        # el modelo que menos hay que deformar y encoger
    ez = largo[n]
    exy = min(max(ancho[n], .55 * ez), 1.35 * ez)
    x, y = a["x"], a["y"]
    hueco = meta[n]["tronco"] * exy + .15
    sitio = colocar(x, y, hueco, 2.5)
    if sitio is None and suelo_de(x, y) in ("senda", "acera", "paseo"):
        sitio = x, y                                       # en 1980 estaba ahí mismo: junto al bordillo, en mitad del paseo ancho de hoy
    sitio = sitio or colocar(x, y, hueco, 7.0)
    if sitio and techo(*sitio, meta[n]["radio"] * exy * .8) - altura(*sitio) - .4 < .7 * a["alto_m"]:
        cerca80 = [(math.hypot(i, j), x + i, y + j) for i in np.arange(-6, 6.1, .5) for j in np.arange(-6, 6.1, .5)]
        sitio = next(((u, v) for d, u, v in sorted(cerca80) if d <= 6 and libre_d[celda(u, v)] >= hueco
                      and techo(u, v, meta[n]["radio"] * exy * .8) - altura(u, v) - .4 >= .7 * a["alto_m"]), sitio)      # sin tablero encima
    if sitio is None:
        perdidos80.append(a["id"])
        continue
    x, y = map(float, sitio)
    if math.hypot(x - a["x"], y - a["y"]) > .05:
        corridos80[a["id"]] = round(math.hypot(x - a["x"], y - a["y"]), 1)
    z = float(altura(x, y))
    tope = techo(x, y, meta[n]["radio"] * exy * .8) - z - .4
    if tope < meta[n]["alto"] * ez:
        corridos80[a["id"]] = f"bajado a {tope:.1f} m por el puente"
        ez = tope / meta[n]["alto"]
    inst[n].append([round(x, 2), round(y, 2), round(z - .06, 2), round(azar80.uniform(0, 360), 1), round(exy, 3), 0, 0, round(ez, 3)])
    puestos80.append((a["id"], x, y, n))
    for _ in range(0 if n in ("arbusto", "abeto") else 5 if a["alto_m"] >= 8 else 2):
        g, d = azar80.uniform(0, 6.283), azar80.uniform(0, meta[n]["radio"] * exy * .75)
        hoja_suelo("hojarasca", np.array((x + d * math.cos(g), y + d * math.sin(g))), azar80.uniform(0, 6.283), azar80.uniform(.5, 1.0), 1, 1)

mallas = {n: {"lods": 3, "colision": "ninguna", "sombra": True, "distancia_max": 0} for n in meta if inst[n]}
mallas["arbusto"]["distancia_max"] = 350
for n, lejos in (("hojarasca", 70), ("hojarasca_bordillo", 70), ("hierba_a", 45), ("hierba_b", 45), ("hierba_c", 45)):
    mallas[n] = {"lods": 1, "colision": "ninguna", "sombra": False, "distancia_max": lejos}
(AQUI / "instancias.json").write_text(json.dumps({"mallas": mallas, "instancias": {n: inst[n] for n in mallas}},
                                                 separators=(",", ":")))

# comprobación: ningún tronco en suelo prohibido
SUELO = ("hojarasca", "hojarasca_bordillo", "hierba_a", "hierba_b", "hierba_c", "arbusto")
fallos = [(n, p) for n in mallas if n not in SUELO for p in inst[n]
          if malo[celda(p[0], p[1])] and not (len(p) > 7 and suelo_de(p[0], p[1]) in ("senda", "acera", "paseo"))]
informe = {"datos": len(datos) - sum(bool(a.get("retirado")) for a in datos) + len(parque80), "puestos": len(colocados) - len(retirados) + len(puestos80),
           "parque_1980": {"pedidos": len(parque80), "puestos": len(puestos80), "corridos_m": corridos80, "sin_sitio": perdidos80, "de_calle_que_caian_en_el_parque": intrusos80},
           "movidos": len(movidos),
           "movido_medio_m": round(float(np.mean(movidos)), 2) if movidos else 0, "encogidos": encogidos,
           "quitados": Counter(q[3] for q in quitados), "lista_quitados": [list(q) for q in quitados],
           "por_modelo": {n: len(v) for n, v in inst.items()}, "troncos_en_suelo_prohibido": len(fallos)}
(AQUI / "_trabajo/colocacion.json").write_text(json.dumps(informe, indent=1))
print({k: v for k, v in informe.items() if k != "lista_quitados"})
