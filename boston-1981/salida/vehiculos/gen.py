"""Coches aparcados de 1981 o anteriores, apoyados en las cuatro ruedas y con matrícula de Massachusetts.

    python -X utf8 salida/vehiculos/gen.py        (después de mobiliario: deja libres los hidrantes)

Los modelos se copian de D:/dev/verrazano-1980/salida/vehiculos (créditos en CREDITOS.md). La altura de cada rueda sale de los GLB de
salida/suelo: si el suelo cambia, hay que repetirlo. Todo se monta en _trabajo y se cambia de golpe al final; termina comprobando que ninguna
rueda quede a más de 2 cm del suelo y se para si falla.
"""
import json
import math
import os
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "calle_1981"))
from calle import CALLES, SAL, VIA, VISTAS, ZONA, choca_casa, cota, cruces, lee, rumbo  # noqa: E402
from suelo_real import RODADA, suelo  # noqa: E402

ORIGEN = Path("D:/dev/verrazano-1980/salida/vehiculos")
TMP = AQUI / "_trabajo"
shutil.rmtree(TMP, ignore_errors=True)
(TMP / "tex").mkdir(parents=True)
# modelo: (peso, medio largo, medio ancho): la mezcla de una calle de 1981
MODELOS = {"coche_diplomat": (10, 2.47, .94), "coche_fairmont": (10, 2.5, .92), "coche_cutlass": (10, 2.62, .99), "coche_monaco": (8, 2.75, 1.05),
           "coche_newyorker": (5, 2.85, 1.08), "coche_matador": (7, 2.72, 1.0), "coche_ranchera": (8, 2.51, .93), "coche_madera": (5, 2.49, .92),
           "coche_corolla": (8, 2.1, .96), "coche_datsun": (6, 2.08, .75), "coche_escarabajo": (7, 2.03, .78), "coche_elcamino": (3, 2.56, .96),
           "camioneta_gmc": (3, 2.7, 1.14), "furgon_chevy": (4, 2.47, 1.18), "furgon_volkswagen": (2, 2.23, .99), "taxi_checker": (2, 2.57, 1.03)}
ALTOS = ("furgon_chevy", "furgon_volkswagen", "camioneta_gmc")
COLORES = [(.016, .016, .018), (.6, .6, .57), (.55, .53, .45), (.38, .29, .14), (.12, .085, .055), (.13, .012, .012), (.3, .025, .015),
           (.018, .032, .095), (.075, .14, .22), (.028, .072, .04), (.16, .19, .1), (.19, .2, .21), (.33, .34, .35), (.46, .34, .07), (.085, .04, .018), (.24, .095, .022)]
TOPE = .16                                             # pendiente máxima en la que se deja un coche
TIPOS = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}
ANCHOS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
azar = np.random.default_rng(19810704)

ficha = lee(ORIGEN / "instancias.json")
mats_o = lee(ORIGEN / "materiales.json")
nombres = [n for n in MODELOS if n in ficha["mallas"] and (ORIGEN / f"{n}.glb").exists()]
assert len(nombres) == 16


# ------------------------------------------------------------ GLB
def lee_glb(f):
    """[(material, {atributo: array}, índices)]"""
    b = Path(f).read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    bin_ = b[28 + n:]
    assert all(set(x) <= {"mesh", "name"} for x in g["nodes"]), (f, "nodo con transformación")

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t, k = TIPOS[a["componentType"]], ANCHOS[a["type"]]
        assert v.get("byteStride") in (None, k * t().itemsize)
        return np.frombuffer(bin_, t, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k).copy()

    out = []
    for m in g["meshes"]:
        for p in m["primitives"]:
            out.append((g["materials"][p["material"]]["name"], {k: acc(i) for k, i in p["attributes"].items()}, acc(p["indices"]).ravel().astype(np.uint32)))
    return out


def escribe_glb(f, prims):
    bin_, vistas, accs, mats, pp = bytearray(), [], [], [], []

    def mete(a, tipo, comp, destino):
        while len(bin_) % 4:
            bin_.append(0)
        vistas.append(dict(buffer=0, byteOffset=len(bin_), byteLength=a.nbytes, target=destino))
        bin_.extend(a.tobytes())
        d = dict(bufferView=len(vistas) - 1, componentType=comp, count=len(a), type=tipo)
        if tipo == "VEC3":
            d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accs.append(d)
        return len(accs) - 1

    for material, atr, ind in prims:
        attrs = {k: mete(np.ascontiguousarray(v, np.float32), {2: "VEC2", 3: "VEC3", 4: "VEC4"}[v.shape[1]], 5126, 34962) for k, v in atr.items() if k in ("POSITION", "NORMAL", "TEXCOORD_0")}
        if material not in mats:
            mats.append(material)
        pp.append(dict(attributes=attrs, indices=mete(np.ascontiguousarray(ind, np.uint32), "SCALAR", 5125, 34963), material=mats.index(material)))
    while len(bin_) % 4:
        bin_.append(0)
    g = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)], meshes=[dict(primitives=pp)],
             materials=[dict(name=m) for m in mats], accessors=accs, bufferViews=vistas, buffers=[dict(byteLength=len(bin_))])
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    Path(f).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(bin_)) + struct.pack("<I4s", len(j), b"JSON") + j
                        + struct.pack("<I4s", len(bin_), b"BIN\0") + bytes(bin_))


def ruedas(n):
    """(delante, detrás, media vía) de los puntos que tocan el suelo, en metros del modelo."""
    P = np.concatenate([a["POSITION"] for m, a, _ in lee_glb(ORIGEN / f"{n}.glb")])
    bajo = P[P[:, 1] < .03]
    assert P[:, 1].min() > -.005
    return float(np.median(bajo[bajo[:, 0] > 0, 0])), float(np.median(bajo[bajo[:, 0] < 0, 0])), float(np.median(np.abs(bajo[:, 2])))


RUEDAS = {n: ruedas(n) for n in nombres}


# ------------------------------------------------------------ matrículas de Massachusetts
def hoja_placas():
    """4 x 8 matrículas en servicio en 1981: verde sobre blanco (desde 1977, MASSACHUSETTS arriba) y rojo sobre blanco (1972-78, abajo).
    Los números empiezan por 0, que ninguna de las dos series llegó a emitir: no hay ninguna matrícula real."""
    r = np.random.default_rng(1981)
    W, H = 512, 256
    hoja = Image.new("RGB", (W * 4, H * 8))
    F, f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 168), ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 40)
    letra = lambda s: "".join(s[int(r.integers(len(s)))] for _ in range(3))
    for k in range(32):
        verde = k % 3 != 2
        tinta = (20, 98, 58) if verde else (170, 30, 34)
        num = f"0{int(r.integers(10, 99))}"
        t = f"{num}·{letra('ZXQ')}" if verde else f"{num}·{int(r.integers(100, 999))}"
        im = Image.new("RGB", (W, H), (228, 230, 224))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, W - 9, H - 9), 24, outline=tinta, width=6)
        d.text((W / 2, 42 if verde else H - 42), "MASSACHUSETTS", font=f, fill=tinta, anchor="mm")
        T = Image.new("RGBA", (int(F.getlength(t)) + 12, 200), (0, 0, 0, 0))
        ImageDraw.Draw(T).text((6, 100), t, font=F, fill=tinta, anchor="lm")
        T = T.resize((min(T.width, W - 44), 160))
        im.paste(T, ((W - T.width) // 2, 70 if verde else 26), T)
        hoja.paste(im, (k % 4 * W, k // 4 * H))
    hoja.save(TMP / "tex/placas_ma.png")


def con_placas(prims, cual):
    """Quita los cuadros de matrícula del modelo (los marca TEXCOORD_2 = 0,1) y los repone con la hoja de Massachusetts."""
    fuera, placas = [], []
    for material, atr, ind in prims:
        tri = ind.reshape(-1, 3)
        es = np.zeros(len(tri), bool)
        if "TEXCOORD_2" in atr:
            u2 = atr["TEXCOORD_2"][tri]
            es = ((np.abs(u2[..., 0]) < .01) & (np.abs(u2[..., 1] - 1) < .01)).all(1)
        if es.any():
            v = tri[es].ravel()
            uv = (atr["TEXCOORD_0"][v] + [cual % 4, cual // 4]) / [4, 8]
            placas.append(("veh_placa_ma", dict(POSITION=atr["POSITION"][v], NORMAL=atr["NORMAL"][v], TEXCOORD_0=uv), np.arange(len(v))))
        usados, nuevo = np.unique(tri[~es].ravel(), return_inverse=True)
        fuera.append((material, {k: a[usados] for k, a in atr.items()}, nuevo))
    assert placas, "un modelo sin sitio para la matrícula"
    return fuera + placas


def giro_de(cabeceo, alabeo):
    """La matriz del motor (ejes del GLB): primero el alabeo (sobre x) y luego el cabeceo (sobre z). En grados."""
    a, b = math.radians(cabeceo), math.radians(alabeo)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
    Rx = np.array([[1.0, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    return Rz @ Rx


def reduce(prims, celda):
    """Junta los vértices que caen en la misma celda con la misma zona de textura y orientación; se queda el más bajo (las ruedas no suben)."""
    out = []
    for material, atr, ind in prims:
        P = atr["POSITION"]
        orden = np.argsort(P[:, 1], kind="stable")
        clave = np.concatenate([np.round(P / celda), np.round(atr["TEXCOORD_0"] * 96), np.round(atr["NORMAL"] * 1.5)], 1)[orden].astype(np.int64)
        _, primero, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True)
        rep = np.empty(len(P), np.int64)
        rep[orden] = inv.ravel()
        tri = rep[ind.reshape(-1, 3)]
        tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
        usados, nuevo = np.unique(tri.ravel(), return_inverse=True)
        out.append((material, {k: a[orden[primero[usados]]] for k, a in atr.items()}, nuevo.ravel()))
    return out


# ------------------------------------------------------------ apoyo
def apoyo(n, x, y, giro, capas):
    """(z, pendiente a lo largo, de través) si las cuatro ruedas tocan una de esas capas; None si no."""
    xf, xr, ht = RUEDAS[n]
    u = np.array([math.cos(math.radians(giro)), math.sin(math.radians(giro))])
    nn = np.array([-u[1], u[0]])
    A, Z = [], []
    for f in (xf, xr):
        for lado in (ht, -ht):
            q = np.array([x, y]) + u * f + nn * lado
            capa, z = suelo(float(q[0]), float(q[1]))
            if capa not in capas:
                return None
            A.append((1.0, f, lado))
            Z.append(z)
    c = np.linalg.lstsq(np.array(A), np.array(Z), rcond=None)[0]
    return float(c[0]), float(c[1]), float(c[2])


def error(n, x, y, z, giro, M):
    """Lo que más se separa del suelo una rueda, con el modelo ya inclinado."""
    xf, xr, ht = RUEDAS[n]
    g = math.radians(giro)
    peor = 0.0
    for f in (xf, xr):
        for lado in (ht, -ht):
            fx, alto, pz = M @ np.array([f, 0.0, -lado])
            fy = -pz
            zz = suelo(float(x + fx * math.cos(g) - fy * math.sin(g)), float(y + fx * math.sin(g) + fy * math.cos(g)))[1]
            peor = max(peor, 9.0 if zz is None else abs(z + alto - zz))
    return peor


indice = {}
inst = {}
puestos = 0


def cabe(g, x, y):
    return not any(o.intersects(g) for i in (-1, 0, 1) for j in (-1, 0, 1) for o in indice.get((int(x // 12) + i, int(y // 12) + j), ()))


def pon(n, x, y, giro, capas, color=None, aplana=False):
    """Coloca el coche inclinado como el plano de sus cuatro ruedas. aplana: en un solar irregular vale el mejor plano aunque alguna no toque."""
    global puestos
    x, y, giro = round(float(x), 2), round(float(y), 2), round(float(giro) % 360, 1)
    a = apoyo(n, x, y, giro, capas)
    if a is None:
        return False
    z, p, r = a
    if abs(p) > TOPE or abs(r) > TOPE:
        return False
    z = round(z, 3)
    cabeceo = round(math.degrees(math.atan(p)), 2)
    alabeo = round(math.degrees(math.atan(r / math.sqrt(1 + p * p))), 2)
    if not aplana and error(n, x, y, z, giro, giro_de(cabeceo, alabeo)) > .0095:
        return False
    _, ml, ma = MODELOS[n]
    u = np.array([math.cos(math.radians(giro)), math.sin(math.radians(giro))])
    nn = np.array([-u[1], u[0]])
    caja = Polygon([(x + u[0] * i * ml + nn[0] * j * ma, y + u[1] * i * ml + nn[1] * j * ma) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    if choca_casa(caja.buffer(.1)) or not cabe(caja.buffer(.15), x, y) or any(caja.distance(o) < m for o, m in LIBRES):
        return False
    inst.setdefault(n, []).append(([x, y, z, giro, 1.0, cabeceo, alabeo], color or list(COLORES[int(azar.integers(len(COLORES)))]), aplana))
    puestos += 1
    indice.setdefault((int(x // 12), int(y // 12)), []).append(caja)
    return True


# lo que tiene que quedar libre: inicio, lugar y vista de North Square, la puerta de la casa de Revere y los hidrantes
LIBRES = [(Point(p), 2.0) for p in ((88, -531), (89, -528), (84, -536))]
LIBRES.append((LineString([(91, -545), (77, -543)]), 1.6))
LIBRES += [(Point(i[0], i[1]), 1.5) for i in lee(SAL / "mobiliario/instancias.json")["instancias"]["hidrante_bos"]]
CR = cruces()
pesos = np.array([MODELOS[n][0] for n in nombres], float)
pesos /= pesos.sum()


def al_azar(antes=None):
    """Un modelo según la mezcla, distinto del que tiene al lado."""
    q = pesos.copy()
    if antes:
        q[nombres.index(antes)] = 0
    return nombres[int(azar.choice(len(nombres), p=q / q.sum()))]


# sedán blanco junto a la isleta de North Square (diapositiva de 1975)
isleta = any(pon("coche_monaco", 91.0 + dx, -520.0 + dy, 60.0 + dg, (0, 1, 2, 4, 5), [.6, .6, .57])
             for dx in (0, -.5, .5, -1) for dy in (0, -.5, .5) for dg in (0, 10, -10))
# aparcamientos llenos junto a Commercial y al garaje de Hertz (aérea de c. 1976, proyectada al suelo)
HERTZ = Polygon([(-233.1, -112.0), (-274.4, -158.6), (-231.6, -223.0), (-165.1, -177.5), (-227.4, -106.9)])
SOLARES = ([(-156, -45), (-167, -74), (-177, -84), (-191, -73), (-188, -50)], [(-171, -163), (-181, -185), (-211, -214), (-205, -168), (-194, -169), (-172, -159)])
en_solar = []
for poli in SOLARES:
    zona = Polygon(poli).difference(HERTZ.buffer(1)).difference(VIA.buffer(.6))
    u = np.array(poli[1], float) - np.array(poli[0], float)
    u /= np.linalg.norm(u)
    nn = np.array([-u[1], u[0]])
    antes = puestos
    previo = None
    if not zona.is_empty:
        o = np.array(zona.centroid.coords[0])
        for j in np.arange(-32, 33, 6.4):
            previo = None
            for i in np.arange(-40, 41, 2.7):
                x, y = o + u * j + nn * i
                n = al_azar(previo)
                if n in ALTOS or azar.random() < .08 or not zona.contains(Point(x, y).buffer(1.4)):
                    continue
                g0 = rumbo(u) + (180 if azar.random() < .5 else 0)
                if any(pon(n, x + dx, y + dy, g0 + dg, (0, 2, 4, 5, 6, 7), aplana=True) for dx in (0, .5, -.5) for dy in (0, .8, -.8) for dg in (0, 9, -9)):
                    previo = n
    en_solar.append(puestos - antes)

for c in sorted(CALLES, key=lambda c: -c["L"].length):
    ancho = c["ancho"]
    llena = c["nombre"] in ("Commercial Street", "Hanover Street", "Hull Street")   # fila continua (aérea de c. 1976; Hanover, años 80)
    if c["nombre"] == "Hull Street":                    # una sola fila, en el lado del cementerio (al nordeste)
        d = np.array(c["L"].coords[-1]) - np.array(c["L"].coords[0])
        lados = (1,) if d[0] - d[1] > 0 else (-1,)
    elif ancho < 4.2:
        lados = (1,)
    elif ancho < 7.4:
        lados = (-1,)                                   # calle estrecha: a un lado (fotos de Salem y Tileston)
    else:
        lados = (1, -1)
    for lado in lados:
        s = 3.0 + float(azar.uniform(0, 4))
        previo = None
        while s < c["L"].length - 2.5:
            n = al_azar(previo)
            _, ml, ma = MODELOS[n]
            s += ml
            if s > c["L"].length - 1:
                break
            p = np.array(c["L"].interpolate(s).coords[0])
            q = np.array(c["L"].interpolate(min(s + 1, c["L"].length)).coords[0]) - np.array(c["L"].interpolate(max(s - 1, 0)).coords[0])
            u = q / (np.linalg.norm(q) + 1e-9)
            normal = np.array([-u[1], u[0]]) * lado
            s += ml + float(azar.uniform(.4, .8) if llena else azar.uniform(.45, 1.5))
            if not llena and azar.random() < .1:        # huecos
                s += float(azar.uniform(2, 6))
                continue
            adelante = u if c["sentido_unico"] else np.array([normal[1], -normal[0]])   # el bordillo, a la derecha
            giro = rumbo(adelante) + float(azar.uniform(-1.2, 1.2))
            for mete in (0.0, .25, .5):
                x, y = (float(v) for v in p + normal * (ancho / 2 - ma - .18 - mete))
                if (not ZONA.contains(Point(x, y)) or float(cota(x, y)) < 1.0 or any(math.dist((x, y), (cx, cy)) < 7.5 + ml for cx, cy, _ in CR)
                        or any(math.dist((x, y), v) < 10 for v in VISTAS)                # huecos para ver el campo y el barco
                        or math.dist((x, y), (91, -520)) < 5 or math.dist((x, y), (99, -530)) < 9
                        or (n in ALTOS and math.dist((x, y), (86, -532)) < 14)):
                    break
                if pon(n, x, y, giro, RODADA):
                    previo = n
                    break

# ------------------------------------------------------------ cubierta del garaje de Commercial 600 (llena en la aérea de c. 1976)
# La cota y las plazas se leen de la malla que pinta salida/commercial: si esa pieza cambia, hay que repetir este guion.
def cubierta():
    prims = lee_glb(SAL / "commercial/hertz_600.glb")

    def planos(material):
        T = np.concatenate([a["POSITION"][i.reshape(-1, 3)] for m, a, i in prims if m == material]).astype(float)
        T = np.stack([T[..., 0], -T[..., 2], T[..., 1]], -1)            # a metros del juego
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        h = np.abs(n[:, 2]) > .99 * (np.linalg.norm(n, axis=1) + 1e-12)
        return T[h], np.linalg.norm(n[h], axis=1) / 2

    T, area = planos("c_cubierta")
    z = float(T[np.argmax(area), 0, 2])
    losa = unary_union([Polygon(t[:, :2]) for t in T[np.abs(T[:, :, 2] - z).max(1) < .05]]).buffer(.02).buffer(-.02)
    R, _ = planos("c_pintura")
    R = R[np.abs(R[:, :, 2] - z).max(1) < .1]
    rayas = {}
    for t in R:
        lados = [(np.linalg.norm(t[i, :2] - t[(i + 1) % 3, :2]), i) for i in range(3)]
        largo, i = max(lados)
        if largo < 4:
            continue
        medio = (t[i, :2] + t[(i + 1) % 3, :2]) / 2
        corto = min(lados)[0]
        v = max((t[(k + 1) % 3, :2] - t[k, :2] for k in range(3) if np.linalg.norm(t[(k + 1) % 3, :2] - t[k, :2]) > corto + .5), key=lambda e: -abs(np.linalg.norm(e) - 5.0))
        v = v / np.linalg.norm(v)
        rayas[tuple(np.round(medio, 1))] = (medio, v if v @ np.array([.75, .66]) > 0 else -v)
    plazas = []
    for a, v in rayas.values():
        u = np.array([v[1], -v[0]])
        for b, _ in rayas.values():
            if 2.4 < (b - a) @ u < 3.0 and abs((b - a) @ v) < .5:
                plazas.append(((a + b) / 2, v))
    return z, losa, plazas


z_cub, losa, plazas = cubierta()
POSTE = Point(-205.0, -168.0)
previo, en_cubierta = None, 0
for centro, v in sorted(plazas, key=lambda q: (round(float(q[0] @ q[1]) / 8), float(q[0] @ np.array([q[1][1], -q[1][0]])))):
    if azar.random() < .07:                              # algún hueco
        previo = None
        continue
    for intento in range(8):
        n = al_azar(previo)
        _, ml, ma = MODELOS[n]
        giro = round((rumbo(v) + (180 if azar.random() < .5 else 0) + float(azar.uniform(-2, 2))) % 360, 1)
        x, y = (round(float(q), 2) for q in centro + v * float(azar.uniform(-.15, .15)))
        a = np.array([math.cos(math.radians(giro)), math.sin(math.radians(giro))])
        nn = np.array([-a[1], a[0]])
        caja = Polygon([(x + a[0] * i * ml + nn[0] * j * ma, y + a[1] * i * ml + nn[1] * j * ma) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
        if losa.buffer(-.3).contains(caja) and caja.distance(POSTE) > .7 and cabe(caja.buffer(.08), x, y):
            inst.setdefault(n, []).append(([x, y, round(z_cub, 3), giro, 1.0, 0.0, 0.0], list(COLORES[int(azar.integers(len(COLORES)))]), "cubierta"))
            indice.setdefault((int(x // 12), int(y // 12)), []).append(caja)
            previo, en_cubierta = n, en_cubierta + 1
            break
print("cubierta a", round(z_cub, 3), "plazas", len(plazas), "coches", en_cubierta)
assert en_cubierta > 20

# ------------------------------------------------------------ mallas: una por modelo
CELDAS = {"coche_corolla": .035, "coche_cutlass": .022, "coche_newyorker": .018, "furgon_volkswagen": .018}
hoja_placas()
base = {}
mallas, instancias, colores = {}, {}, {}
for k, n in enumerate(sorted(inst)):
    for suf in ("", "_lod1"):
        f = ORIGEN / f"{n}{suf}.glb"
        if not f.exists():
            continue
        base[(n, suf)] = lee_glb(f)
        prims = con_placas(base[(n, suf)], k * 2 % 32)
        if n in CELDAS:
            prims = reduce(prims, CELDAS[n])
        escribe_glb(TMP / f"{n}{suf}.glb", prims)
    mallas[n] = {a: b for a, b in ficha["mallas"][n].items() if a not in ("circula", "trafico")}
    instancias[n] = [i for i, _, _ in inst[n]]
    colores[n] = [[.75, .42, .02] if n == "taxi_checker" else c for _, c, _ in inst[n]]
mats = {"veh_placa_ma": dict(tipo="opaco", color="tex/placas_ma.png", rugosidad=.45, metal=0.0, lado_m=1.0)}
for prims in base.values():
    for material, _, _ in prims or ():
        if material in mats_o:
            mats[material] = mats_o[material]
for ficha_m in list(mats.values()):
    for v in ficha_m.values():
        if isinstance(v, str) and v.startswith("tex/") and not (TMP / v).exists():
            with Image.open(ORIGEN / v) as im:           # a la mitad (la rugosidad y la máscara de pintura, a la cuarta parte)
                lado = 512 if v.endswith(("_r.png", "_p.png")) else 1024
                im.resize((lado, lado * im.height // im.width), Image.LANCZOS).save(TMP / v, optimize=True)

# ------------------------------------------------------------ comprobación: ninguna rueda a más de 1 cm
peor, peor_solar, aplanados, malas = 0.0, 0.0, 0, []
for n, lista in inst.items():
    for i, _, aplana in lista:
        if aplana == "cubierta":
            assert abs(i[2] - z_cub) < .01
            continue
        e = error(n, i[0], i[1], i[2], i[3], giro_de(i[5], i[6]))
        if aplana:
            peor_solar = max(peor_solar, e)
            aplanados += 1
        else:
            peor = max(peor, e)
            if e > .01:
                malas.append((n, i, round(e, 3)))
assert not malas, f"{len(malas)} coches con una rueda a más de 1 cm: {malas[:5]}"
assert sum(f.stat().st_size for f in TMP.rglob("*") if f.is_file()) < 40e6 - 1e5, ("pesa demasiado", sum(f.stat().st_size for f in TMP.rglob("*") if f.is_file()))

(TMP / "instancias.json").write_text(json.dumps(dict(mallas=mallas, instancias=instancias, colores=colores), ensure_ascii=False), encoding="utf-8")
(TMP / "materiales.json").write_text(json.dumps(mats, ensure_ascii=False, indent=1), encoding="utf-8")
shutil.copy2(ORIGEN / "CREDITOS.md", TMP / "CREDITOS.md")
nuevos = {f.relative_to(TMP).as_posix() for f in TMP.rglob("*") if f.is_file()}
(AQUI / "tex").mkdir(exist_ok=True)
for v in sorted(nuevos, key=lambda v: v.endswith(".json")):
    os.replace(TMP / v, AQUI / v)
for f in [*AQUI.glob("*.glb"), *(AQUI / "tex").iterdir()]:
    if f.relative_to(AQUI).as_posix() not in nuevos:
        f.unlink()
shutil.rmtree(TMP)
(AQUI / "ESTADO.txt").write_text("v5\n", encoding="utf-8")

print("isleta", isleta, "solares", en_solar, "peor rueda en calle", round(peor, 4), "en solar", round(peor_solar, 3), "aplanados", aplanados, "mallas", len(mallas))
print("coches", sum(map(len, instancias.values())), dict(sorted(((k, len(v)) for k, v in instancias.items()), key=lambda a: -a[1])))
print("MB", round(sum(f.stat().st_size for f in AQUI.rglob("*") if f.is_file() and "__pycache__" not in f.parts) / 1e6, 1))
