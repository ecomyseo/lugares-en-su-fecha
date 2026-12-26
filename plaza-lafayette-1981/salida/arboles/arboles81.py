"""python -X utf8 salida/arboles/arboles81.py [nombre ...]   : un modelo por árbol (nivel 0, 1 y 2), instancias, materiales y datos
python -X utf8 salida/arboles/arboles81.py lista                : solo elige los árboles y escribe _trabajo/lista.json

Lafayette Square en 1981, árbol a árbol. Sitio y copa salen de la nube láser y de los troncos calcados de fotos de la versión de
Unreal (D:/dev/plaza-lafayette, solo lectura); la especie, del inventario municipal y de los calcos; que estuvieran en 1981, de la
aérea USGS de 1978. La hoja y la corteza son las del atlas del motor web (tex/arboles.png).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree

AQUI = Path(__file__).parent
R = AQUI.parents[1]
VIEJO = Path("D:/dev/plaza-lafayette/datos")
TRA = AQUI / "_trabajo"
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(R / "tools"))
import arboles80 as base  # noqa: E402
from arboles80 import Malla, cielo, glb, limpia, matiz, unit  # noqa: E402
from cota import cota  # noqa: E402
import hoy  # noqa: E402
import troncos  # noqa: E402

Z = np.array((0.0, 0.0, 1.0))
JOVENES = ("Pear", "Holly", "Yaupon", "Crape", "Myrtle", "Elm", "Ilex", "Sweet Bay", "Magnolia Bay")
PLAZA = (-75, 66, -72, 68)          # x0, x1, y0, y1 de la plaza
CORTE78 = 148                       # más oscuro que esto en la aérea de 1978: copa (o sombra)
DESFASE78 = (0, -6)                 # la aérea cae unos 6 m al sur de las huellas de los edificios (_trabajo/registro.py)


# ------------------------------------------------------------------ pruebas
class Aerea:
    def __init__(self):
        self.a = np.array(Image.open(R / "referencia/aerea_1978.jpg").convert("L"), float)
        self.res = 1200 / self.a.shape[1]

    def __call__(self, x, y):
        x, y = np.asarray(x) + DESFASE78[0], np.asarray(y) + DESFASE78[1]
        j = np.clip(((np.asarray(x) + 600) / self.res).astype(int), 0, self.a.shape[1] - 1)
        i = np.clip(((600 - np.asarray(y)) / self.res).astype(int), 0, self.a.shape[0] - 1)
        return self.a[i, j]


def edificios():
    d = json.loads((R / "datos/edificios.json").read_text(encoding="utf-8"))
    return d if isinstance(d, list) else d["edificios"]


def dentro(p, x, y):
    c = False
    for a, b in zip(p, p[1:] + p[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]):
            c = not c
    return c


def en_edificio(x, y, ed):
    return any(dentro(e["p"], x, y) for e in ed)


def esfera(rng, cx, cy, r, z0, z1, n):
    u = unit(rng.normal(size=(n, 3))) * rng.uniform(.55, 1, (n, 1)) ** .4
    return np.stack([cx + u[:, 0] * r, cy + u[:, 1] * r, (z0 + z1) / 2 + u[:, 2] * (z1 - z0) / 2], -1)


def arco1968(x, y):
    """El roble de la derecha de la foto de 1968: tronco recto y una rama que sale en arco hacia el oeste."""
    d = np.array((-.848, .53, 0))
    q = lambda lado, z, r: [*(np.array((x, y, z)) + d * lado), r]          # noqa: E731
    return {"foto": "1968", "n": "arco", "especie": "roble", "tronco": [q(0, -.1, .45), q(0, 1.2, .37), q(-.15, 2.8, .33), q(-.3, 4.8, .29)],
            "ramas": [[q(0, 2.4, .2), q(1.2, 3.1, .18), q(2.6, 3.2, .14), q(3.9, 2.8, .10), q(5.0, 3.0, .05)],
                      [q(-.3, 4.6, .24), q(-1.6, 6.2, .19), q(-2.2, 8.6, .12)], [q(-.2, 4.4, .24), q(1.4, 6.4, .18), q(2.0, 9.0, .11)]]}


def elegir():
    """-> (árboles que van, descartados). Cada árbol: base (x, y) del tronco y copa (puntos: x, y en el mundo, z sobre el suelo)."""
    L = json.loads((VIEJO / "arboles_lidar.json").read_text(encoding="utf-8"))
    inv = json.loads((VIEJO / "arboles_ciudad.json").read_text(encoding="utf-8"))
    ae, ed, rng = Aerea(), edificios(), np.random.default_rng(1981)
    usados, van, no = set(), [], []
    b14, b15 = np.array(L[14]["base"]), np.array(L[15]["base"])
    L[14]["puntos"] = L[14]["puntos"] + (np.array(L[15]["puntos"], float) + (*(b15 - b14), 0)).tolist()
    L[15]["puntos"] = []
    del_plano = troncos.repartir(L)
    # primero los calcados de foto: su tronco es el que manda
    orden = sorted(range(len(L)), key=lambda i: (not L[i].get("calco"), -len(L[i]["puntos"])))
    # el inventario adulto se reparte entre las copas, por cercanía; sicómoros y magnolias primero
    pares = sorted((0 if ("Platanus" in t["botanico"] or "Magnolia grandiflora" in t["botanico"]) else 1,
                    math.hypot(t["x"] - L[i]["base"][0], t["y"] - L[i]["base"][1]), i, k)
                   for k, t in enumerate(inv) if any(s in t["botanico"] for s in ("Platanus", "Magnolia grandiflora", "Quercus virginiana"))
                   for i in orden if len(L[i]["puntos"]) >= 60 and not (L[i].get("calco") or {}).get("especie") == "roble_copa")
    suyo, cogidos = {}, set()
    for rango, d, i, k in pares:
        if d < (9 if rango == 0 else 7) and i not in suyo and k not in cogidos:
            suyo[i] = (d, k)
            cogidos.add(k)
    for i in orden:
        a = L[i]
        if len(a["puntos"]) < 60:
            continue
        bx, by = a["base"]
        P = np.array(a["puntos"], float) + (bx, by, 0)
        plaza = PLAZA[0] < bx < PLAZA[1] and PLAZA[2] < by < PLAZA[3]
        if not (abs(bx) < 140 and abs(by) < 140):
            continue
        calco = a.get("calco")
        radio = float(np.percentile(np.hypot(P[:, 0] - P[:, 0].mean(), P[:, 1] - P[:, 1].mean()), 92))
        alto = float(np.percentile(P[:, 2], 99))
        cerca = sorted((math.hypot(t["x"] - bx, t["y"] - by), k) for k, t in enumerate(inv) if k not in usados)
        d, k = suyo.get(i) or (cerca[0] if cerca else (99, -1))
        if i not in suyo and k in cogidos:
            d, k = 99, -1
        t = inv[k] if (i in suyo or d < 5) else None
        claro = t is not None and ("Platanus" in t["botanico"] or "Magnolia grandiflora" in t["botanico"])
        ficha = {"lidar": i, "x": round(bx, 2), "y": round(by, 2), "alto_laser": round(alto, 1), "radio_laser": round(radio, 1)}
        joven = t is not None and any(s in t["nombre"] + t["botanico"] for s in JOVENES)
        if calco and calco["especie"] == "roble_copa":
            no.append({**ficha, "motivo": "árbol joven del claro central calcado de foto de hoy; en 1978 ese sitio está claro"})
            continue
        if joven and not calco and (radio < 7.5 or d < 2.5):
            no.append({**ficha, "motivo": f"el inventario da {t['nombre']}: plantación reciente"})
            continue
        frac = float((ae(P[:, 0], P[:, 1]) < CORTE78).mean())
        claro = claro and frac >= .2
        pl = del_plano.get(i)
        if pl:                                   # hay tronco medido bajo la copa: es un árbol con ficha, no una mancha
            claro, joven = frac >= .005 or claro, False
        if not calco and not pl and not t and frac < .005:
            no.append({**ficha, "motivo": "0 % en oscuro en la aérea de 1978 y sin ficha"})
            continue
        if plaza:
            viejo = radio >= 5.5 and not joven and i != 22            # sigue ahí hoy y ya era grande: se copia (el sicómoro 22, claro en 1978, no)
            if not claro and not viejo and (radio < 3.2 or (frac < (.25 if calco else .40))):
                no.append({**ficha, "motivo": f"en 1978 cae en claro ({frac:.0%} oscuro) o es pequeño"})
                continue
        elif radio < 5 or alto < 9 or frac < .5 or en_edificio(bx, by, ed):
            no.append({**ficha, "motivo": "de las manzanas de alrededor: copa pequeña, sin mancha en 1978 o sobre edificio"})
            continue
        if calco:
            sp = {"platano": "sicomoro"}.get(calco["especie"], calco["especie"])
            base_, regla = np.array((bx, by)), "calco"
        elif pl:
            sp = troncos.ADULTOS[pl["especie"]]
            base_, regla = np.array((pl["x"], pl["y"])), "plano " + pl["id"]
        else:
            n = t["botanico"] if t else ""
            sp = "magnolia" if "Magnolia grandiflora" in n else "sicomoro" if "Platanus" in n else "roble"
            base_, regla = P[:, :2].mean(0), "laser"
        if t:
            usados.add(k)
        # porte de 1981: la copa de hoy, recogida según lo que enseña 1978
        f = 1.0
        van.append({**ficha, "tronco": base_.tolist(), "especie": sp, "frac78": round(frac, 2), "f": f, "plaza": plaza, "P": P,
                    "calco": calco, "inventario": pl["especie"] if pl else t and t["botanico"], "regla": regla})
    # manchas de 1978 que hoy no tienen árbol
    x, y = np.meshgrid(np.arange(-62, 58, 1.0), np.arange(-52, 56, 1.0))
    oscuro = ae(x, y) < 134
    todo = np.concatenate([v["P"][:, :2] for v in van if v["plaza"]])
    oscuro &= cKDTree(todo).query(np.stack([x, y], -1))[0] > 2.0
    oscuro &= np.hypot(x, y) > 10
    oscuro = ndimage.binary_opening(oscuro, np.ones((3, 3)))
    eti, n = ndimage.label(oscuro)
    manchas = sorted(((int((eti == k).sum()), k) for k in range(1, n + 1)), reverse=True)
    for area, k in manchas[:7]:
        if area < 25:
            break
        cx, cy = float(x[eti == k].mean()), float(y[eti == k].mean())
        if troncos.holgura(cx, cy) < troncos.MARGEN:
            no.append({"lidar": None, "x": round(cx, 2), "y": round(cy, 2), "motivo": "mancha de 1978 sobre calzada o senda: sombra"})
            continue
        r = float(np.clip(math.sqrt(area / math.pi) * 1.1, 3.2, 5.0))
        P = esfera(rng, cx, cy, r, 3.2, 5.0 + r * 1.3, 900)
        van.append({"lidar": None, "x": round(cx, 2), "y": round(cy, 2), "alto_laser": 0, "radio_laser": 0, "tronco": [cx, cy],
                    "especie": "roble", "frac78": 1.0, "f": 1.0, "plaza": True, "P": P, "calco": None, "inventario": None, "solo78": True, "regla": "mancha 1978"})
    for sp, cx, cy, r, z0, z1, calco in (("roble", 36.1, -11.8, 5.5, 4.0, 12.5, arco1968(36.1, -11.8)),):
        P = esfera(rng, cx, cy, r, z0, z1, 1100)
        van.append({"lidar": None, "x": cx, "y": cy, "alto_laser": 0, "radio_laser": 0, "tronco": [cx, cy], "especie": sp, "frac78": .3,
                    "f": 1.0, "plaza": True, "P": P, "calco": calco, "inventario": None, "solo68": True, "regla": "foto 1968"})
    for copia in (hoy.hebert(), hoy.magnolia(), hoy.roble_maestri_oeste(), hoy.roble_maestri_este()):
        especie = copia["calco"]["especie"]
        x, y = copia["tronco"]
        v = min((v for v in van if v["especie"] == especie and v["plaza"]), key=lambda v: math.hypot(v["tronco"][0] - x, v["tronco"][1] - y))
        assert math.hypot(v["tronco"][0] - x, v["tronco"][1] - y) < 7, (copia["calco"]["n"], v["tronco"])
        v.update(copia, x=x, y=y, copiado=copia["calco"]["foto"], regla="captura")
    for v in van:                                              # ningún pie en calzada, vía, senda ni edificio
        x, y = v["tronco"]
        nx, ny = troncos.sacar(x, y)
        if (nx, ny) != (float(x), float(y)):
            v["movido"] = round(math.hypot(nx - x, ny - y), 2)
            v["tronco"], v["x"], v["y"] = [nx, ny], nx, ny
    cuenta = {}
    for v in sorted(van, key=lambda v: (not v["plaza"], -v["y"], v["x"])):
        cuenta[v["especie"]] = cuenta.get(v["especie"], 0) + 1
        v["nombre"] = f"{v['especie']}_{cuenta[v['especie']]:02d}"
    return van, no


# ------------------------------------------------------------------ esqueleto
def quiebra(pts, rng, amp, paso=.45):
    """Curva de Catmull-Rom por los puntos, remuestreada, con los codos y torceduras del roble."""
    p = np.array(pts, float)
    if len(p) < 2:
        return p
    q = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        n = max(2, int(np.linalg.norm(c - b) / paso) + 1)
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.concatenate(out + [p[-1:]])
    if amp and len(out) > 3:
        ruido = ndimage.gaussian_filter1d(rng.normal(0, 1, (len(out), 3)), 1.1, axis=0) * amp * 1.8
        ruido *= np.sin(np.linspace(0, np.pi, len(out)))[:, None] ** .5
        out = out + ruido
    return out


def grupos(Q, k, semilla):
    k = max(1, min(k, len(Q)))
    if k == 1:
        return Q.mean(0)[None], np.zeros(len(Q), int)
    c, e = kmeans2(Q, k, minit="++", seed=semilla, iter=12)
    usados = np.unique(e)
    remapa = {u: i for i, u in enumerate(usados)}
    return c[usados], np.array([remapa[i] for i in e])


def esqueleto(v, rng, semilla):
    """-> (ramas [(puntos, radios, orden)], centros de los manojos de hoja, radio de cada manojo). Todo relativo al pie."""
    sp = v["especie"]
    P = v["P"] - (*v["tronco"], 0)
    c = P[:, :2].mean(0)
    eje = c * .5
    P = P.copy()
    P[:, :2] = eje + (P[:, :2] - eje) * v["f"]
    P[:, 2] *= .5 + .5 * v["f"]
    radio = float(np.percentile(np.hypot(*(P[:, :2] - c).T), 92))
    alto = float(np.percentile(P[:, 2], 99))
    # el láser ve sobre todo la parte de arriba: se rellena el vientre de la copa
    bajo = {"roble": max(3.9, min(4.6, alto * .22)), "magnolia": 1.7, "sicomoro": 4.0}[sp]
    Q = P[rng.integers(0, len(P), 2600)]
    medida = v.get("bajo")
    hondo = rng.uniform(0, 1, len(Q)) ** 1.3 * {"roble": .34, "magnolia": .75, "sicomoro": .50}[sp] * alto
    hondo[::2] *= .25
    if sp == "roble":
        borde = np.hypot(*(Q[:, :2] - c).T) > .68 * radio
        hondo = np.where(borde, rng.uniform(0, .45, len(Q)) * alto, rng.uniform(0, 2.0, len(Q)))
    if medida:
        hondo, bajo = hondo * 0, medida
    Q = Q - Z * hondo[:, None]
    Q[:, 2] = np.maximum(Q[:, 2], bajo + rng.uniform(0, 1.2, len(Q)))
    if sp == "magnolia" and not medida:                        # copa cerrada hasta casi el suelo, en huso
        h = rng.uniform(0, 1, 1600)
        a = rng.uniform(0, 2 * np.pi, 1600)
        r = radio * np.interp(h, (0, .12, .4, .7, 1), (.55, .9, 1, .72, .1)) * rng.uniform(.55, 1, 1600)
        Q = np.concatenate([Q, np.stack([c[0] * .5 + r * np.cos(a), c[1] * .5 + r * np.sin(a), 1.7 + h * (alto - 1.7)], -1)])
    nman = int(np.clip(radio ** 2 * {"roble": 4.6, "magnolia": 5.0, "sicomoro": 6.0}[sp], 130, 460) * v.get("rala", 1.0))
    man, _ = grupos(Q, nman, semilla)
    man = man + rng.normal(0, .15, man.shape)
    man[:, 2] = np.maximum(man[:, 2], bajo)
    if sp == "roble" and not medida:
        rad_ = man[:, :2] - c
        lejos_ = np.linalg.norm(rad_, axis=1)
        sale = np.nonzero((lejos_ > .72 * radio) & (rng.random(len(man)) < .3))[0]
        for j in sale:
            man[j, :2] += rad_[j] / max(lejos_[j], 1e-3) * rng.uniform(.9, 2.0)
    N = len(man)
    rt = float(np.clip({"roble": .09 + .050 * radio, "magnolia": .08 + .040 * radio, "sicomoro": .10 + .048 * radio}[sp], .2, .68))
    calco = v["calco"]
    ramas = []                                                  # [puntos, radios, orden]
    nodos, rnod = [], []

    def mete(pts, rads, orden):
        ramas.append((pts, rads, orden))
        if orden < 3:
            d = 0 if orden else len(pts) * 2 // 3
            nodos.extend(pts[d:])
            rnod.extend(rads[d:])

    def grosor(w, tope, minimo=.022):
        return np.clip(rt * .92 * (np.asarray(w, float) / N) ** .46, minimo, tope)

    pendientes = np.arange(N)
    if calco and calco["foto"] == "c45" and calco["n"] == "E":
        calco = c45(calco)
    if calco:
        rel = lambda p: np.array(p, float)[:, :3] - (*v["tronco"], 0)          # noqa: E731
        tr = rel(calco["tronco"])
        rr = np.maximum(np.array(calco["tronco"], float)[:, 3], .08)
        rt = float(np.clip(np.median(rr), .2, .75))
        tr = np.concatenate([[tr[0] - Z * .3], tr])
        rr = np.concatenate([[rr[0] * 1.25], rr])
        t2 = quiebra(tr, rng, .02, .35)
        mete(t2, np.interp(np.linspace(0, 1, len(t2)), np.linspace(0, 1, len(rr)), rr), 0)
        cruz = t2[-1]
        for rama in calco["ramas"]:
            p = rel(rama)
            r = np.maximum(np.array(rama, float)[:, 3], .03)
            p = np.concatenate([[t2[np.argmin(np.linalg.norm(t2 - (p[0] - Z * .8), axis=1))]], p])
            r = np.concatenate([[min(r[0] * 1.25, rr[-1] * .9)], r])
            q = quiebra(p, rng, .06 if sp == "roble" else .025)
            mete(q, np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(r)), r), 1)
        lejos = cKDTree(np.array(nodos)).query(man)[0] > (3.0 if sp == "roble" else 4.0)
        pendientes = np.nonzero(lejos)[0]
    else:
        hc = {"roble": rng.uniform(1.6, 2.5), "magnolia": 1.5, "sicomoro": min(5.0, alto * .3)}[sp]
        inclina = c * (.22 if sp == "roble" else .05) + rng.normal(0, .18 if sp == "roble" else .05, 2)
        cruz = np.array((inclina[0], inclina[1], hc))
        t2 = quiebra([(0, 0, -.35), (0, 0, .35), cruz * (.5, .5, .6) + (*rng.normal(0, .1, 2), 0), cruz], rng, .03, .35)
        rr = np.interp(t2[:, 2], (-.35, .1, .7, hc), (rt * 1.75, rt * 1.3, rt, rt * .95))
        mete(t2, rr, 0)

    if len(pendientes) > 3 and sp == "roble":
        # brazos maestros: bajos, casi horizontales, gruesos y con codos; suben al final
        M = man[pendientes]
        d = M[:, :2] - cruz[:2]
        k = int(np.clip(round(radio * .8) + 2, 6, 9))
        k = max(1, min(k, len(M) // 4))
        _, e = grupos(np.concatenate([unit(d) * radio, M[:, 2:] * .35], 1), k, semilla + 3)
        for g in range(e.max() + 1):
            mios = pendientes[e == g]
            G = man[mios]
            lejos = np.hypot(*(G[:, :2] - cruz[:2]).T)
            fin = (G * (lejos ** 2)[:, None]).sum(0) / max((lejos ** 2).sum(), 1e-6)
            h = fin - cruz
            lado = unit(np.array((-h[1], h[0], 0))) * rng.uniform(-.16, .16) * np.linalg.norm(h[:2])
            z1 = cruz[2] + rng.uniform(.5, 1.5)
            z2 = min(fin[2] - .5, cruz[2] + rng.uniform(.9, max(1.0, (fin[2] - cruz[2]) * .55)))
            p1 = np.array((*(cruz[:2] + h[:2] * .30 + lado[:2]), z1))
            p2 = np.array((*(cruz[:2] + h[:2] * .66 - lado[:2] * .7), z2))
            arranque = t2[max(0, len(t2) - 1 - int(rng.integers(0, 4)))]
            limbo = quiebra([arranque - Z * .25, p1, p2, fin], rng, .17)
            ramas_de(limbo, mios, man, N, mete, grosor, rng, semilla + g, rt * .78, .16)
    elif len(pendientes):
        # guía central (magnolia, sicómoro) y ramas alternas
        fin = np.array((c[0] * .5, c[1] * .5, alto - 1.0))
        guia = quiebra([cruz - Z * .3, cruz + (fin - cruz) * .5 + (*rng.normal(0, .25, 2), 0), fin], rng, .05 if sp == "magnolia" else .09)
        ramas_de(guia, pendientes, man, N, mete, grosor, rng, semilla, rt * .9, .08, caida=1.6 if sp == "magnolia" else 2.8)

    # ningún manojo sin su ramilla: del nodo más cercano a su centro
    A, Ar = np.array(nodos), np.array(rnod)
    arbol_ = cKDTree(A)
    _, ix = arbol_.query(man, k=min(6, len(A)))
    inicio = man.copy()
    for j, m in enumerate(man):
        cand = ix[j]
        coste = np.linalg.norm(A[cand] - m, axis=1) + np.maximum(A[cand][:, 2] - m[2], 0) * .8
        i = cand[np.argmin(coste)]
        q = A[i]
        d = np.linalg.norm(m - q)
        medio = (q + m) / 2 + rng.normal(0, .10 + d * .08, 3) + Z * d * .06
        s = quiebra([q, medio, m], rng, .06, .5)
        r0 = min(Ar[i] * .7, .025 + .016 * d)
        ramas.append((s, np.linspace(r0, .008, len(s)), 3))
        inicio[j] = s[len(s) // 2] if d > 1.6 else q
    if sp == "roble":                                           # ramillas peladas que se ven negras contra el cielo
        alto_de = np.nonzero((A[:, 2] > 2.8) & (Ar < rt * .45))[0]
        for i in []:
            u = unit(rng.normal(size=3) * (1, 1, .5) + (0, 0, -.15))
            largo = rng.uniform(.7, 1.6)
            s = quiebra([A[i], A[i] + u * largo * .5 + rng.normal(0, .18, 3), A[i] + u * largo + rng.normal(0, .25, 3)], rng, .07, .4)
            ramas.append((s, np.linspace(min(.045, float(Ar[i])), .007, len(s)), 3))
    if sp == "roble":                                           # raíces que se funden con el suelo
        for k in range(7):
            a = 2 * math.pi * k / 7 + rng.uniform(-.3, .3)
            u = np.array((math.cos(a), math.sin(a), 0))
            s = quiebra([u * rt * .5 + Z * .65, u * rt * 1.35 + Z * .16, u * (rt * 2.2 + rng.uniform(.2, .8)) - Z * .08], rng, .04, .3)
            ramas.append((s, np.linspace(rt * .42, .03, len(s)), 1))
    finas = [P for P, _, orden in ramas if orden == 2 and len(P) > 3]
    return ramas, man, dict(medida=medida, finas=finas, inicio=inicio, radio=radio, alto=alto, c=c, rt=rt, bajo=bajo)


def c45(calco):
    """El roble grande de la foto c45: se abre a poca altura, brazo derecho muy inclinado y uno bajo y horizontal a la izquierda."""
    b = np.array((36.33, -33.77, 0))
    der = np.array((-.78, .63, 0))
    q = lambda lado, z, r: [*(b + der * lado + (0, 0, z)), r]           # noqa: E731
    return {**calco, "tronco": [q(0, -.1, .95), q(0, .6, .72), q(0, 1.7, .66), q(-.05, 2.6, .70)],
            "ramas": [[q(.3, 2.9, .55), q(1.9, 4.3, .48), q(3.6, 5.4, .40), q(5.2, 7.2, .30), q(6.8, 9.6, .16)],
                      [q(-.4, 2.8, .34), q(-2.6, 3.5, .29), q(-5.2, 3.8, .24), q(-7.8, 4.4, .17), q(-9.8, 5.9, .09)],
                      [q(-.2, 3.0, .50), q(-.8, 5.2, .42), q(-.4, 7.6, .32), q(-1.4, 10.4, .22), q(-2.2, 13.5, .10)]] + calco["ramas"][2:5]}


def ramas_de(limbo, mios, man, N, mete, grosor, rng, semilla, tope, amp, caida=0.6):
    """Un brazo y sus ramas secundarias, cada una hasta su grupo de manojos."""
    G = man[mios]
    cen, e = grupos(G, max(1, len(G) // 9), semilla + 11)
    hasta = np.zeros(len(limbo))
    salidas = []
    for g, fin in enumerate(cen):
        d = np.linalg.norm(limbo - fin, axis=1) + np.maximum(limbo[:, 2] - fin[2] + caida, 0) * 1.6
        d[:len(limbo) // 6] += 2.0
        i = int(np.argmin(d))
        w = int((e == g).sum())
        hasta[:i + 1] += w
        salidas.append((i, fin, w))
    r = grosor(np.maximum(hasta, 1.5), tope, .04)
    mete(limbo, r, 1)
    for i, fin, w in salidas:
        q = limbo[i]
        d = np.linalg.norm(fin - q)
        if d < .5:
            continue
        lat = unit(np.cross(fin - q, Z) + 1e-6) * rng.uniform(-.22, .22) * d
        p1 = q + (fin - q) * .35 + lat + Z * d * rng.uniform(.02, .14)
        p2 = q + (fin - q) * .7 - lat * .6 + Z * d * rng.uniform(-.02, .10)
        s = quiebra([q, p1, p2, fin], rng, amp, .45)
        r0 = min(r[i] * .8, float(grosor(w, tope, .03)) * 1.15)
        mete(s, np.linspace(r0, .022, len(s)), 2)


# ------------------------------------------------------------------ malla
HOJA = {"roble": dict(celdas=[12, 13, 14, 12], tam=.58, tinte=(.94, .97, .90), rc=1.02, chato=.62, corteza=2, piel=(.96, .93, .89)),
        "magnolia": dict(celdas=[6], tam=.95, tinte=(.92, .95, .88), rc=.88, chato=.8, corteza=1, piel=(.80, .78, .74)),
        "sicomoro": dict(celdas=[0, 1, 2, 3], tam=.78, tinte=(.82, .90, .92), rc=.98, chato=.75, corteza=0, piel=(.82, .82, .78))}


def modelo(v, presupuesto):
    """-> [malla nivel 0, 1, 2] en ejes del mundo, con el origen en el pie del tronco."""
    nombre = v["nombre"]
    semilla = int.from_bytes(nombre.encode(), "little") % 2 ** 31
    rng = np.random.default_rng(semilla)
    ramas, man, inf = esqueleto(v, rng, semilla)
    h = HOJA[v["especie"]]
    radios = h["rc"] * rng.uniform(.65, 1.25, len(man))

    # hojas: primero se cuenta la madera y con lo que queda, ramillos
    def madera(m, nivel, oc_de):
        for P, Rr, orden in ramas:
            if nivel == 1 and orden >= 3 and (orden == 4 or rng.random() < .4):
                continue
            if nivel == 2 and orden > 1:
                continue
            paso = {0: 1, 1: 2, 2: 4}[nivel]
            if orden == 3:
                paso = max(paso, (len(P) - 1) // (2 if nivel == 0 else 1))
            ix = np.unique(np.r_[np.arange(0, len(P), max(1, paso)), len(P) - 1])
            Ps, Rs = P[ix], Rr[ix]
            rm = Rs.max()
            lados = 18 if (orden == 0 and nivel == 0) else 12 if rm > .22 else 8 if rm > .11 else 6 if rm > .06 else 4 if rm > .025 else 3
            if nivel:
                lados = max(3, lados // (2 if nivel == 1 else 3))
            i0 = len(m.g)
            tira = h["corteza"] if v["especie"] != "sicomoro" or orden > 0 or Ps[:, 2].max() > 1.6 else 2
            m.tubo(Ps, Rs, lados, tira, periodo=1.6 if rm > .1 else 1.0)
            V, Nn, UV, C, T = m.g[i0]
            if orden <= 1 and nivel == 0:                       # corteza abultada: nada de tubos lisos
                amp = {"roble": .10, "magnolia": .04, "sicomoro": .035}[v["especie"]]
                f = (np.sin(V[:, 0] * 9.1 + V[:, 2] * 3.7) + np.sin(V[:, 1] * 7.3 - V[:, 2] * 5.3) + np.sin((V[:, 0] - V[:, 1]) * 15 + V[:, 2] * 2)) / 3
                rad = np.interp(np.arange(len(V)) // (len(V) // max(1, len(V) // (lados + 1))) if False else V[:, 2], np.sort(Ps[:, 2]), Rs[np.argsort(Ps[:, 2])])
                V = V + Nn * (f * amp * rad)[:, None]
                if orden == 0:                                  # contrafuertes de la raíz
                    a = np.arctan2(Nn[:, 1], Nn[:, 0])
                    pie = np.clip(1 - np.maximum(V[:, 2], 0) / .8, 0, 1) ** 2
                    V = V + Nn * (pie * rad * .38 * np.maximum(np.sin(a * 5 + semilla % 7), 0))[:, None]
            C = C.copy()
            C[:, :3] = oc_de(V)[:, None] * np.array(h["piel"]) * (1.0 if orden < 2 else .75 if orden == 2 else .65)
            if v["especie"] == "roble" and orden == 1:
                verde = np.clip((Nn[:, 2] - .25) * 2, 0, 1) * np.clip(np.sin(V[:, 0] * 2.1 + V[:, 1] * 1.7) + np.sin(V[:, 1] * 3.3 - V[:, 2] * 2.9) + .6, 0, 1)
                C[:, :3] *= 1 - verde[:, None] * (1 - np.array((.55, .92, .38)))
            m.g[i0] = (V, Nn, UV, C, T)

    zs = np.array((0, inf["bajo"], inf["alto"]))

    def oc_de(V):
        return np.interp(V[:, 2], zs, (1.0, .62, .80))

    out = []
    tmad = None
    for nivel in (0, 1, 2):
        m = Malla()
        madera(m, nivel, oc_de)
        tw = sum(len(g[4]) for g in m.g)
        if nivel == 0:
            total = int(np.clip((presupuesto - tw) // 4, 2200, 17000))
        elif nivel == 1:
            total = int(np.clip((presupuesto * .2 - tw) // 2, 2200, 6500))
        else:
            total = int(np.clip((1500 - tw) // 2, 420, 720))
        if nivel == 0:
            n = total
            k = rng.choice(len(man), n, p=radios ** 2 / (radios ** 2).sum())
            k[:len(man) * 8] = np.repeat(np.arange(len(man)), 8)
            t = rng.uniform(.62, 1.15, n)[:, None]                  # a lo largo de la ramilla, no en bola
            eje_ = inf["inicio"][k] + (man[k] - inf["inicio"][k]) * t
            p = eje_ + rng.normal(0, .30, (n, 3)) * (1, 1, h["chato"])
            if v["especie"] == "magnolia":
                t = rng.uniform(.88, 1.08, n)[:, None]
                eje_ = inf["inicio"][k] + (man[k] - inf["inicio"][k]) * t
                p = eje_ + rng.normal(0, .17, (n, 3))
            if v["especie"] != "magnolia":                    # ninguna hoja por debajo de 3,5 m
                p[:, 2] = np.maximum(p[:, 2], (inf["medida"] or 3.75) + rng.uniform(0, .6, n))
            parte = {"sicomoro": .35, "roble": .10, "magnolia": .15}[v["especie"]]
            if inf["finas"] and not inf["medida"]:
                pts = np.concatenate([P[int(len(P) * .3):] for P in inf["finas"]])
                pts = pts[pts[:, 2] > 3.6]
                s = np.nonzero((rng.random(n) < parte) & (np.arange(n) >= len(man) * 8))[0]
                if len(pts) and len(s):
                    q_ = pts[rng.integers(0, len(pts), len(s))]
                    cae = rng.uniform(0, 1.8 if v["especie"] == "sicomoro" else .5, len(s))
                    p[s] = q_ + rng.normal(0, .32, (len(s), 3)) - Z * cae[:, None]
                    p[s, 2] = np.maximum(p[s, 2], 3.6 + rng.uniform(0, .5, len(s)))
                    eje_[s] = q_
            fuera = unit(p - eje_)
            eje = unit(fuera * .6 + rng.normal(0, .7, (n, 3)))
            cara = unit(fuera * .2 + Z * .15 + rng.normal(0, .8, (n, 3)))
            tam = h["tam"] * rng.uniform(.75, 1.15, n)
            celda = rng.choice(h["celdas"], n)
            centro = .6 * (man[k] - Z * radios[k][:, None] * .5) + .4 * np.array((inf["c"][0], inf["c"][1], (inf["bajo"] + inf["alto"]) / 2))
            areas = tam ** 2 * .5
            ao = cielo(p + fuera * .05, fuera, p, areas)
            color = matiz(.30 + .70 * np.clip(ao / np.percentile(ao, 92), 0, 1), rng, n, h["tinte"], .22, .65)
            if v["especie"] == "magnolia":                       # el envés pardo que asoma
                e = rng.random(n) < .12
                color[e] = np.clip(color[e] * (1.15, .80, .55), 0, 1)
            extra = desnudas(ramas, p, inf["medida"] or (1.7 if v["especie"] == "magnolia" else 3.4), rng)
            if len(extra):
                ne = len(extra)
                p = np.concatenate([p, extra])
                eje = np.concatenate([eje, unit(rng.normal(size=(ne, 3)))])
                cara = np.concatenate([cara, unit(rng.normal(size=(ne, 3)) + (0, 0, .2))])
                tam = np.concatenate([tam, h["tam"] * rng.uniform(.75, 1.1, ne)])
                celda = np.concatenate([celda, rng.choice(h["celdas"], ne)])
                j_ = rng.integers(0, n, ne)
                centro = np.concatenate([centro, centro[j_]])
                color = np.concatenate([color, color[j_]])
                n += ne
            pie = p - eje * tam[:, None] * .55
            m.cartas(pie, eje, cara, tam, celda, centro, color, ala=rng.uniform(.08, .22, n), caida=rng.uniform(.02, .16, n))
            datos = (p, pie, eje, cara, tam, celda, centro, color)
            if v["especie"] == "roble":
                lomo = [(P[k_], Rr[k_]) for P, Rr, orden in ramas if orden == 1 for k_ in range(len(P)) if Rr[k_] > .09 and P[k_][2] > 2.0]
                if lomo:
                    s = rng.integers(0, len(lomo), 220)
                    q_ = np.array([lomo[k_][0] + Z * lomo[k_][1] * .8 for k_ in s]) + rng.normal(0, .07, (220, 3))
                    ej = unit(rng.normal(size=(220, 3)) * (1, 1, .4) + (0, 0, .7))
                    m.cartas(q_, ej, unit(rng.normal(size=(220, 3))), rng.uniform(.14, .24, 220), rng.choice([13, 14], 220), q_ - Z,
                             np.tile(np.array((.62, .85, .40)), (220, 1)) * rng.uniform(.7, 1.0, (220, 1)), ala=.15, caida=.05)
        else:
            p, pie, eje, cara, tam, celda, centro, color = datos
            q = rng.permutation(len(p))[:min(total, len(p))]
            e = math.sqrt(len(p) / len(q)) * (.92 if nivel == 1 else .80)
            m.cartas(p[q] - eje[q] * (tam[q] * e)[:, None] * .5, eje[q], cara[q], tam[q] * e, celda[q], centro[q], color[q] * (.96 if nivel == 1 else .90), plano=True, caida=.08)
        out.append(limpia(m.junta()))
    return out


def desnudas(ramas, hojas, bajo, rng):
    """Manojos de hoja a lo largo de cualquier rama fina (menos de 13 cm de radio) que se quede a más de 70 cm de toda hoja."""
    hay = cKDTree(hojas)
    out = []
    for P, Rr, orden in ramas:
        if orden > 3 or len(P) < 2:
            continue
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        t = np.arange(0, l[-1] + .35, .35).clip(0, l[-1])
        q = np.stack([np.interp(t, l, P[:, k]) for k in range(3)], -1)
        r = np.interp(t, l, Rr)
        solas = q[(r < .13) & (q[:, 2] > bajo) & (hay.query(q)[0] > .7)]
        for s in solas:
            out.extend(s + rng.normal(0, .28, (9, 3)))
    return np.array(out).reshape(-1, 3)


def presupuesto(v):
    if v.get("rala"):
        return 18000.0 if v["especie"] == "roble" else 32000.0
    b = float(np.clip(v["radio_1981"] ** 2 * (1300 if v["especie"] == "sicomoro" else 900), 40000, 80000))
    return b if v["plaza"] else min(b, 34000)


def radio_de(v):
    P = v["P"]
    return float(np.percentile(np.hypot(P[:, 0] - P[:, 0].mean(), P[:, 1] - P[:, 1].mean()), 92)) * v["f"]


def main(args):
    van, no = elegir()
    for v in van:
        v["radio_1981"] = radio_de(v)
    print("van", len(van), "de la plaza", sum(v["plaza"] for v in van), "| fuera", len(no))
    TRA.mkdir(exist_ok=True)
    (TRA / "lista.json").write_text(json.dumps([{k: v[k] for k in ("nombre", "tronco", "especie", "frac78", "f", "plaza", "radio_1981", "lidar")} for v in van], indent=0), encoding="utf-8")
    if args[:1] == ["lista"]:
        for v in van:
            print(v["nombre"], v["lidar"], v["tronco"], v["frac78"], round(v["radio_1981"], 1), "calco" if v["calco"] else "", "plaza" if v["plaza"] else "")
        return
    fichas, inst, mallas, tri = [], {}, {}, np.zeros(3, int)
    previo = {}
    nuevo = TRA / "nuevo"
    nuevo.mkdir(exist_ok=True)
    for f_ in nuevo.glob("*.glb"):
        f_.unlink()
    for v in van:
        n = v["nombre"]
        if True:
            ms = modelo(v, presupuesto(v))
            for k, m in enumerate(ms):
                glb(nuevo / (n + (f"_lod{k}" if k else "") + ".glb"), m, "veg_hoja")
            P = ms[0][0]
            hoja = P[ms[0][3][:, 3] > .5]
            q = hoja[:, :2].mean(0)
            previo[n] = dict(tri=[len(m[4]) for m in ms], alto=round(float(np.percentile(hoja[:, 2], 99.5)), 1),
                             radio=round(float(np.percentile(np.hypot(*(hoja[:, :2] - q).T), 95)), 1))
            print(n, previo[n], flush=True)
        med = previo[n]
        tri += med["tri"]
        x, y = v["tronco"]
        z = round(float(cota(x, y)) - .03, 2)
        mallas[n] = {"lods": 3, "colision": "caja", "sombra": True, "distancia_max": 0, "pantallas": [1.0, 0.3, 0.1]}
        inst[n] = [[round(x, 2), round(y, 2), z, 0.0, 1.0]]
        especie = {"roble": "Quercus virginiana", "magnolia": "Magnolia grandiflora", "sicomoro": "Platanus occidentalis"}[v["especie"]]
        pr = []
        if v.get("copiado"):
            pr.append(f"copiado de como está hoy, medido en la captura del usuario {v['copiado']}.png")
        if v.get("solo68"):
            pr.append("foto de 1968 (fuera de 1976-1991) junto a la estatua de Franklin, con la cámara de datos/investigacion/camara_1968.json; la aérea de 1978 solo lo confirma a medias; porte estimado")
        elif v.get("solo78"):
            pr.append("mancha oscura en la aérea USGS de 1978 donde hoy no hay árbol; especie, porte y que sea árbol y no sombra, supuestos")
        else:
            pr.append(f"copa de la nube láser de hoy (árbol {v['lidar']} de arboles_lidar.json); {v['frac78']:.0%} de ella cae en oscuro en la aérea de 1978")
            if v["calco"]:
                pr.append(f"tronco y ramas maestras calcados de la foto {v['calco']['foto']} (2026: vale para la forma)")
            if v["inventario"]:
                pr.append(f"inventario municipal de hoy: {v['inventario']}")
            elif not v["calco"]:
                pr.append("sin ficha de inventario: especie por el porte, supuesta")
            pr.append("porte: el de hoy (árbol que ya era grande)" if v["frac78"] >= .4 else "porte: el de hoy; en 1978 el sitio se ve claro, supuesto")
        pr.append(f"tronco: {v['regla']}" + (f", apartado {v['movido']} m de calzada, senda o edificio" if v.get("movido") else ""))
        fichas.append({"nombre": n, "tronco": v["regla"].split()[0], "x": round(x, 2), "y": round(y, 2), "z": z, "especie": especie, "alto": med["alto"], "radio": med["radio"],
                       "plaza": bool(v["plaza"]), "supuesto": bool(v.get("solo68") or v.get("solo78") or not v["plaza"] or v["frac78"] < .55 or not (v["inventario"] or v["calco"])),
                       "prueba": "; ".join(pr)})
    malos = [(a_["nombre"], a_["x"], a_["y"]) for a_ in fichas if troncos.holgura(a_["x"], a_["y"]) < troncos.MARGEN]
    if malos:
        raise SystemExit(f"ERROR: troncos en calzada, vía, senda o edificio: {malos}")
    for f_ in AQUI.glob("*.glb"):
        f_.unlink()
    for f_ in nuevo.glob("*.glb"):
        f_.replace(AQUI / f_.name)
    if (nuevo / "arboles.png").exists():
        (nuevo / "arboles.png").replace(AQUI / "tex/arboles.png")
    (TRA / "meta81.json").write_text(json.dumps(previo), encoding="utf-8")
    (AQUI / "instancias.json").write_text(json.dumps({"mallas": mallas, "instancias": inst}), encoding="utf-8")
    mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
    (AQUI / "materiales.json").write_text(json.dumps({"veg_hoja": {**mats["veg_hoja"], "transluz": .45, "chispa": .45, "variacion": .08, "rugosidad": .6}}, indent=1), encoding="utf-8")
    (R / "datos/arboles_1981.json").write_text(json.dumps({"arboles": fichas, "descartados": no}, ensure_ascii=False, indent=1), encoding="utf-8")
    plaza = sum(previo[v["nombre"]]["tri"][0] for v in van if v["plaza"])
    cuenta = {}
    for a_ in fichas:
        cuenta[a_["tronco"]] = cuenta.get(a_["tronco"], 0) + 1
    print("troncos por regla", cuenta, "| apartados", sum(bool(v.get("movido")) for v in van))
    print("triángulos por nivel", tri.tolist(), "| de cerca en la plaza", plaza)


if __name__ == "__main__":
    main(sys.argv[1:])
