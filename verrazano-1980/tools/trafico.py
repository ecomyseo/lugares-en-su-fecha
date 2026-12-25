"""Red de tráfico del juego: carriles seguidos, enlazados entre sí, con cruces regulados por fases.

    python tools/trafico.py [--dibujo salida.jpg]      -> datos/unreal/trafico.json

Junta las calles (ejes oficiales), las autopistas a ras de suelo (tools/ejes.py, ya centradas en su calzada) y los tableros del
puente (salida/puente/trafico.json). Cada carril acaba donde empieza otro (`sig`) o en el borde del mapa (`sale`): ningún coche
aparece ni desaparece a la vista, ni da la vuelta en el sitio. En los cruces cada entrada lleva una fase; las que se cortan no
tienen verde a la vez."""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
import geo  # noqa: E402
from ejes import autopistas, normales, remuestrear  # noqa: E402
from suelo_altura import altura  # noqa: E402

RAIZ = geo.RAIZ
LIM = 748.0
#         metros entre coches, velocidad (m/s), peso al elegir en un cruce
CALLES = {"4 AVE": (62, 11.6, 10), "FORT HAMILTON PKWY": (75, 11.6, 9), "92 ST": (62, 11.0, 9), "3 AVE": (75, 11.0, 7), "5 AVE": (80, 10.5, 7),
          "SHORE RD": (110, 11.6, 6), "MARINE AVE": (130, 10.5, 4), "DAHLGREN PL": (110, 10.5, 3), "GATLING PL": (110, 10.5, 3),
          "RIDGE BLVD": (150, 10.0, 3), "BATTERY AVE": (220, 9.5, 1.5), "POLY PL": (220, 9.5, 1.5), "GELSTON AVE": (280, 8.5, 1),
          "93 ST": (280, 8.5, 1), "94 ST": (280, 8.5, 1), "95 ST": (260, 8.5, 1), "96 ST": (280, 8.5, 1), "97 ST": (280, 8.5, 1),
          "99 ST": (280, 8.5, 1), "100 ST": (300, 8.5, 0.8), "101 ST": (300, 8.5, 0.8)}
# ramales de la Belt con la 4.ª Avenida: se enlazan por un lado como calles y por el otro como incorporaciones
RAMAL = {"BELT PARKWAY WB EN 4 AVE": (150, 13.0, 3), "BELT PARKWAY EB EN 4 AVE": (150, 12.0, 3), "BELT PARKWAY EXIT 2 WB": (120, 13.0, 3), "BELT PARKWAY EXIT 2 EB": (130, 11.0, 3)}
CALLES.update(RAMAL)
SIN = ("46868313", "46868317")                 # tableros de esos ramales: su cota la toman los carriles de arriba
MUERTAS = ("38100096", "46858894")             # salida y entrada de Fort Hamilton Parkway: dan a calles sin tráfico en la red
AUTOPISTA = {"BELT PKWY": (52, 23.0), "GOWANUS EXPY": (48, 21.5), "BELT PARKWAY EXIT 3 WB": (75, 15.5), "GOWANUS EXPRESSWAY EXIT 16 EB": (70, 15.5)}


def largo(q):
    return float(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1).sum())


def recorte(q, a, b):
    """Polilínea entre las distancias a y b desde el principio."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))])
    t = np.concatenate([[a], s[(s > a + 0.3) & (s < b - 0.3)], [b]])
    return np.column_stack([np.interp(t, s, q[:, k]) for k in range(q.shape[1])])


def dir_ini(q, d=4.0):
    k = min(len(q) - 1, max(1, int(np.searchsorted(np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1)), d)) + 1))
    v = q[k, :2] - q[0, :2]
    return v / max(np.linalg.norm(v), 1e-6)


def dir_fin(q, d=4.0):
    return -dir_ini(q[::-1], d)


def curva(a, da, b, db, paso=1.6):
    """Unión suave entre dos carriles (Bézier cúbica), con la altura en pendiente continua."""
    d = np.linalg.norm(b[:2] - a[:2])
    cos = float(np.clip(da @ db, -1, 1))
    k = d * (0.36 + 0.20 * (1 - cos) / 2)
    p = [a[:2], a[:2] + da * k, b[:2] - db * k, b[:2]]
    n = max(3, int(d / paso))
    t = np.linspace(0, 1, n + 1)[:, None]
    xy = (1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t ** 2 * p[2] + t ** 3 * p[3]
    f = t[:, 0] ** 2 * (3 - 2 * t[:, 0])
    return np.column_stack([xy, a[2] + (b[2] - a[2]) * f])


class Red:
    def __init__(self):
        self.c = []
        self.paso = []                     # ejes de los tableros que pisan los ramales de la 4.ª Avenida (para la cota)

    def nuevo(self, p, v, sep, nombre, clase, **x):
        self.c.append({"p": np.asarray(p, float), "v": float(v), "sep": float(sep), "n": nombre, "clase": clase, "sig": [], "cruce": -1, "fase": 0, **x})
        return len(self.c) - 1

    def unir(self, i, j, peso=1.0, v=None, clase="enlace", nombre=""):
        """Enlace entre el final de i y el principio de j; si ya se tocan, directo."""
        a, b = self.c[i], self.c[j]
        pa, pb = a["p"][-1], b["p"][0]
        if np.linalg.norm(pa - pb) < 0.6:
            a["sig"].append([j, peso])
            return None
        q = curva(pa, dir_fin(a["p"]), pb, dir_ini(b["p"]))
        k = self.nuevo(q, v or min(a["v"], b["v"]), 1e6, nombre or b["n"], clase)
        a["sig"].append([k, peso])
        self.c[k]["sig"].append([j, 1.0])
        return k


# ====================================================================== autopistas y puente
def autopista(red):
    """Carriles de las calzadas a ras de suelo y de los tableros; se enlazan por posición, cota y rumbo."""
    ids = []
    for v in autopistas():
        if v["nombre"] not in AUTOPISTA and not v["nombre"].startswith(("VERRAZZANO BR UPPER EN 92", "VERRAZZANO BR LOWERDECK")):
            continue
        sep, vel = AUTOPISTA.get(v["nombre"], (60, 20.0))
        if v["carriles"] == 1:
            continue                                                   # la entrada desde la 92 y el carril central reversible, posterior: sin coches
        q = remuestrear(v["puntos"], 6.0)
        q = q[(np.abs(q) < LIM + 8).all(1)]
        if len(q) < 4:
            continue
        n = normales(q)
        for c in range(v["carriles"]):
            r = q - n * (c - (v["carriles"] - 1) / 2) * v["ancho_carril"]          # c = 0 es el de la izquierda
            z = altura(r[:, 0], r[:, 1], bajo=True) + 0.02
            ids.append(red.nuevo(np.column_stack([r, z]), vel, sep, v["nombre"], "suelo", via=v["nombre"] + str(round(q[0, 0])), k=c))
    alto = []
    for c in json.loads((RAIZ / "salida/puente/trafico.json").read_text(encoding="utf-8"))["carriles"]:
        p = np.array(c["puntos"], float)
        if len(p) < 2 or largo(p) < 2:
            continue
        b = c["id"].rsplit("_", 1)
        if any(x in c["id"] for x in SIN):
            red.paso.append(remuestrear3(p, 1.0))
            continue
        if any(x in c["id"] for x in MUERTAS):
            continue
        puente = c["id"].startswith("puente")
        alto.append(red.nuevo(p, c["velocidad_kmh"] / 3.6 + 1.5, 46 if puente else 55, c["id"], "tablero", via=b[0], k=int(b[1]) - 1))
    # lo que a ras de suelo repite un tablero (mismo sitio y misma cota) se recorta
    P = np.vstack([remuestrear3(red.c[i]["p"], 3.0) for i in alto])
    arb = cKDTree(P[:, :2])
    sueltos = []
    for i in ids:
        q = red.c[i]["p"]
        rep = np.zeros(len(q), bool)
        for k, p in enumerate(q):
            for j in arb.query_ball_point(p[:2], 3.6):
                if abs(P[j, 2] - p[2]) < 1.6:
                    rep[k] = True
                    break
            # al pie de un estribo el terreno oficial cae en rampa bajo el tablero: tampoco es calzada
            if not rep[k]:
                pie = max(q[max(k - 3, 0), 2], q[min(k + 3, len(q) - 1), 2]) - 1.4
                rep[k] = p[2] < pie and any(0 < P[j, 2] - p[2] < 14 for j in arb.query_ball_point(p[:2], 2.6))
        libre = np.flatnonzero(~rep)
        tr = [m for m in np.split(libre, np.flatnonzero(np.diff(libre) > 1) + 1) if len(m) >= 4]
        c = red.c[i]
        if not tr:
            c["muerto"] = True
            continue
        c["p"] = q[tr[0][0]:tr[0][-1] + 1]
        sueltos.append(i)
        for n_, m in enumerate(tr[1:]):
            sueltos.append(red.nuevo(q[m[0]:m[-1] + 1], c["v"], c["sep"], c["n"], c["clase"], via=c["via"] + f"_{n_}", k=c["k"]))
    todos = sueltos + alto
    enlazar(red, todos)
    return todos


def remuestrear3(q, paso):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))])
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / paso)) + 1))
    return np.column_stack([np.interp(t, s, q[:, k]) for k in range(3)])


def borde(p):
    return np.abs(p[:2]).max() > 715


def enlazar(red, ids):
    """Cada final con el principio que mejor le sigue; los que sobran se incorporan a un carril vecino o salen de él."""
    fin = {i: (red.c[i]["p"][-1], dir_fin(red.c[i]["p"], 10)) for i in ids if not borde(red.c[i]["p"][-1])}
    ini = {i: (red.c[i]["p"][0], dir_ini(red.c[i]["p"], 10)) for i in ids if not borde(red.c[i]["p"][0])}
    pares = []
    for i, (p, d) in fin.items():
        for j, (q, e) in ini.items():
            if i == j or red.c[i].get("via") == red.c[j].get("via"):
                continue
            v = q - p
            al, la = float(v[:2] @ d), float(d[0] * v[1] - d[1] * v[0])
            if -9 < al < 60 and abs(la) < max(2.6, 0.10 * al + 2.4) and abs(v[2]) < 0.9 + 0.06 * max(al, 0) and d @ e > 0.90:
                pares.append((abs(la) * 3 + abs(al) * 0.25 + abs(v[2]) * 4 + (1 - d @ e) * 60, i, j))
    pares.sort()
    con_i, con_j = set(), set()
    for c, i, j in pares:
        if i in con_i or j in con_j:
            continue
        con_i.add(i)
        con_j.add(j)
        a, b = red.c[i]["p"], red.c[j]["p"]
        v = b[0] - a[-1]
        al = float(v[:2] @ fin[i][1])
        if al < 8:                                         # se solapan o casi: hueco de 12 m para que la unión sea suave
            quita = (12 - al) / 2
            if largo(a) > quita + 12:
                red.c[i]["p"] = recorte(a, 0, largo(a) - quita)
            if largo(b) > quita + 12:
                red.c[j]["p"] = recorte(b, quita, largo(b))
        red.unir(i, j)
    return [i for i in fin if i not in con_i], [j for j in ini if j not in con_j]


def cortado(red, i, s):
    """Parte el carril i a s metros del principio; devuelve el índice del segundo trozo (que se queda con los enlaces de salida)."""
    c = red.c[i]
    p, l = c["p"], largo(c["p"])
    resto = {k: v for k, v in c.items() if k not in ("p", "v", "sep", "n", "clase", "sig")}
    j = red.nuevo(recorte(p, s, l), c["v"], c["sep"], c["n"], c["clase"], **{k: v for k, v in resto.items() if k not in ("cruce", "fase")})
    red.c[j]["sig"], red.c[j]["cruce"], red.c[j]["fase"] = c["sig"], c["cruce"], c["fase"]
    c["p"], c["sig"], c["cruce"], c["fase"] = recorte(p, 0, s), [[j, 1.0]], -1, 0
    return j


def despegar(red, i, alfinal, vivos):
    """Quita del extremo del carril lo que va encima de otro (los ejes oficiales de los ramales acaban en el eje de la autopista)."""
    p = red.c[i]["p"]
    q = remuestrear3(p, 2.0)
    q = q[::-1] if alfinal else q
    otros = [remuestrear3(red.c[j]["p"], 2.0) for j in vivos if j != i and red.c[j].get("via") != red.c[i].get("via")]
    O = np.vstack(otros)
    arb = cKDTree(O[:, :2])
    k = 0
    while k < min(len(q) - 8, 60):
        if not any(abs(O[j, 2] - q[k, 2]) < 2.2 for j in arb.query_ball_point(q[k, :2], 3.1 if alfinal else 2.0)):
            break
        k += 1
    if k:
        l = largo(p)
        red.c[i]["p"] = recorte(p, 0, l - 2.0 * k) if alfinal else recorte(p, 2.0 * k, l)


def incorporar(red, ids):
    """Los carriles que se quedan sin continuación se meten en el de al lado, y los que nacen de la nada salen de él: el vecino se parte ahí."""
    vivos = [i for i in ids if not red.c[i].get("muerto")]
    con = {j for c in red.c for j, _ in c["sig"]}
    faltan = [(i, True) for i in vivos if not red.c[i]["sig"] and not borde(red.c[i]["p"][-1])]
    faltan += [(i, False) for i in vivos if i not in con and not borde(red.c[i]["p"][0])]
    sin = []
    while faltan:
        i, alfinal = faltan.pop(0)
        despegar(red, i, alfinal, vivos)
        c = red.c[i]
        l = largo(c["p"])
        if l > 45 and (alfinal or c["n"] not in RAMAL):            # el eje oficial quiebra en los últimos metros para ir a dar al nudo
            c["p"] = recorte(c["p"], 0, l - 11) if alfinal else recorte(c["p"], 11, l)
        p, d = (c["p"][-1], dir_fin(c["p"], 10)) if alfinal else (c["p"][0], -dir_ini(c["p"], 10))
        mejor = None
        for j in vivos:
            if j == i or red.c[j]["clase"] in ("giro", "enlace"):
                continue
            q = remuestrear3(red.c[j]["p"], 2.0)
            if len(q) < 14 or np.abs(q[:, :2] - p[:2]).max(1).min() > 60:
                continue
            v = q - p
            al, la = v[:, :2] @ d, d[0] * v[:, 1] - d[1] * v[:, 0]
            t = np.gradient(q[:, :2], axis=0)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
            cos = (t @ d) * (1 if alfinal else -1)
            s = np.arange(len(q)) * largo(red.c[j]["p"]) / (len(q) - 1)
            ok = (al > 16) & (al < 80) & (np.abs(la) < 3.6 + (0.10 if alfinal else 0.45) * al) & (np.abs(v[:, 2]) < 0.8 + 0.06 * al)
            ok &= (cos > (0.88 if alfinal else 0.70)) & (s > 12) & (s < s[-1] - 12)
            for k in np.flatnonzero(ok):
                nota = abs(abs(la[k]) - 0.07 * al[k]) * 0.6 + abs(la[k]) + abs(al[k] - 38) * 0.10 + abs(v[k, 2]) * 2
                if mejor is None or nota < mejor[0]:
                    mejor = (nota, j, float(s[k]))
        if mejor is None:
            sin.append((i, alfinal))
            continue
        _, j, s = mejor
        b = cortado(red, j, s)
        vivos.append(b)
        faltan = [(b if q == j and f else q, f) for q, f in faltan]          # el final suelto del vecino se va con su segundo trozo
        if alfinal:
            red.unir(i, b, 1.0)
        else:
            red.c[j]["sig"][0][1] = 0.7
            red.unir(j, i, 0.3)
    return sin


# ====================================================================== calles
def calles(red):
    """Ejes oficiales -> tramos entre cruces -> carriles por sentido, giros y fases."""
    seg = []
    for p, g in geo.capa("ejes"):
        if p.get("full_street_name") not in CALLES or p.get("rw_type") not in (("9", "3") if p["full_street_name"] in RAMAL else ("1",)):
            continue
        for l in geo.lineas(g):
            if np.abs(l).max(1).min() > LIM - 5:
                continue
            seg.append((p, np.asarray(l, float)))
    centrado = {}
    for v in autopistas():                                   # los ramales, por su calzada y no por el eje oficial
        if v["nombre"] in RAMAL:
            centrado.setdefault(v["nombre"], []).append(remuestrear(v["puntos"], 1.0))
    centrado = {k: np.vstack(v) for k, v in centrado.items()}
    paso = np.vstack(red.paso) if red.paso else np.zeros((1, 3)) + 1e6
    paso_a = cKDTree(paso[:, :2])
    todas = []                                               # todas las calles públicas, para saber lo ancho que es cada cruce
    for p, g in geo.capa("ejes"):
        if p.get("rw_type") == "1":
            todas += [(p, np.asarray(l, float)) for l in geo.lineas(g)]
    ext = np.vstack([[l[0], l[-1]] for _, l in seg])
    arb = cKDTree(ext)
    nodo = -np.ones(len(ext), int)
    centros = []
    for k in range(len(ext)):
        if nodo[k] < 0:
            v = arb.query_ball_point(ext[k], 1.5)
            nodo[v] = len(centros)
            centros.append(ext[v].mean(0))
    centros = np.array(centros)
    te = np.vstack([[l[0], l[-1]] for _, l in todas])
    ta = np.array([float(p.get("streetwidth") or 30) * geo.PIE for p, _ in todas]).repeat(2)
    tn = np.array([str(p.get("full_street_name")) for p, _ in todas]).repeat(2)
    tarb = cKDTree(te)
    en = defaultdict(list)                                   # nodo -> [(tramo, extremo)]
    for k in range(len(seg)):
        en[nodo[2 * k]].append((k, 0))
        en[nodo[2 * k + 1]].append((k, 1))

    # cadenas de tramos entre cruces de verdad (tres o más bocas con tráfico)
    usado, cadenas = set(), []
    clave = lambda k: (seg[k][0]["full_street_name"], seg[k][0].get("trafdir"))
    cruce = {n for n, v in en.items() if len(v) != 2 or clave(v[0][0])[0] != clave(v[1][0])[0]}

    def anda(k, lado):
        """Sigue desde el extremo `lado` del tramo k hasta un cruce. Devuelve [(tramo, alrevés)] y el nodo final."""
        out = []
        while True:
            n = nodo[2 * k + lado]
            if n in cruce:
                return out, n
            o = [x for x in en[n] if x[0] != k]
            if not o or o[0][0] in usado:
                return out, n
            k, e = o[0]
            usado.add(k)
            out.append((k, e == 1))
            lado = 1 - e

    for k in range(len(seg)):
        if k in usado:
            continue
        usado.add(k)
        der, n1 = anda(k, 1)
        izq, n0 = anda(k, 0)
        lista = [(a, not b) for a, b in izq[::-1]] + [(k, False)] + der
        q = [(seg[a][1][::-1] if b else seg[a][1]) for a, b in lista]
        q = np.vstack([q[0]] + [x[1:] for x in q[1:]])
        p = seg[k][0]
        ft = {"FT": (1, 0), "TF": (0, 1)}.get(p.get("trafdir"), (1, 1))
        ancho = max(float(seg[a][0].get("streetwidth") or 30) for a, _ in lista) * geo.PIE
        cadenas.append({"q": q, "n": (n0, n1), "nombre": p["full_street_name"], "ft": ft, "ancho": ancho})

    def retiro(n, nombre):
        """Distancia del centro del cruce a la línea de detención de quien llega por `nombre`."""
        i = tarb.query_ball_point(centros[n], 2.0)
        otros = [ta[j] for j in i if tn[j] != nombre]
        return max(otros) / 2 + 4.6 if otros else 0.0

    bocas = defaultdict(lambda: {"ent": [], "sal": []})
    ramales = []
    for n_cad, c in enumerate(cadenas):
        nombre, (sep, vel, peso) = c["nombre"], CALLES[c["nombre"]]
        doble = sum(c["ft"]) == 2
        if nombre in RAMAL:
            por, des = 1, [0.0]
        elif doble:
            por = 2 if c["ancho"] >= 17.5 else 1
            medio = c["ancho"] / 2 - (2.5 if c["ancho"] > 10 else 0.4)          # media calzada sin los aparcados
            des = [(i + 0.5) * medio / por for i in range(por)] if por == 2 else [max(1.6, min(medio * 0.55, 2.6))]
        else:
            por = 2 if c["ancho"] >= 11.5 else 1
            des = [-1.7, 1.7] if por == 2 else [0.0]
        for sentido, vale in ((1, c["ft"][0]), (-1, c["ft"][1])):
            if not vale:
                continue
            q = c["q"][::sentido]
            na, nb = c["n"][::sentido]
            q = remuestrear(q, 4.0)
            m = (np.abs(q) < LIM).all(1)
            tr = np.split(np.flatnonzero(m), np.flatnonzero(np.diff(np.flatnonzero(m)) > 1) + 1)
            tr = max(tr, key=len)
            if len(tr) < 3:
                continue
            fa, fb = tr[0] == 0, tr[-1] == len(q) - 1
            q = q[tr[0]:tr[-1] + 1]
            L = largo(q)
            a = retiro(na, nombre) * 0.86 if fa and na in cruce else 0.0
            b = retiro(nb, nombre) if fb and nb in cruce else 0.0
            if L < a + b + 4:                                  # manzana corta: se reparte
                f = max(0.0, L - 4) / max(a + b, 1e-3)
                a, b = a * f, b * f
            q = remuestrear(recorte(q, a, L - b), 4.0)
            nrm = normales(q)
            ids = []
            for i, d in enumerate(des):
                r = q - nrm * d
                if nombre in centrado:
                    dd, k = cKDTree(centrado[nombre]).query(r)
                    m = dd < 4.0
                    mov = np.where(m[:, None], centrado[nombre][k] - r, 0.0)
                    r = r + np.column_stack([np.convolve(np.pad(mov[:, e], 3, mode="edge"), np.ones(7) / 7, mode="valid") for e in (0, 1)])
                z = altura(r[:, 0], r[:, 1]) + 0.02
                if nombre in RAMAL:                            # sobre la Belt mandan los tableros
                    dd, k = paso_a.query(r)
                    z = np.where(dd < 3.5, paso[k, 2] + 0.02, z)
                z = np.convolve(np.pad(z, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
                ids.append(red.nuevo(np.column_stack([r, z]), vel, sep, nombre, "calle", peso=peso, via=f"{nombre}{n_cad}"))
                if nombre in RAMAL:
                    ramales.append(ids[-1])
            if fa and na in cruce:
                bocas[na]["sal"].append(ids)
            if fb and nb in cruce:
                bocas[nb]["ent"].append(ids)
    return centros, bocas, ramales


def giros(red, centros, bocas):
    """Giros en cada cruce y reparto en fases sin trayectorias que se corten."""
    cruces = []
    for n, b in bocas.items():
        entradas = []
        for ent in b["ent"]:
            de = dir_fin(red.c[ent[0]]["p"], 8)
            op = []
            for sal in b["sal"]:
                ds = dir_ini(red.c[sal[0]]["p"], 8)
                ang = math.degrees(math.atan2(de[0] * ds[1] - de[1] * ds[0], de @ ds))
                pa, pb = red.c[ent[0]]["p"][-1], red.c[sal[0]]["p"][0]
                if abs(ang) > 140 or np.linalg.norm(pa - pb) > 75:
                    continue
                op.append((ang, sal))
            if not op:
                continue
            recto = [o for o in op if abs(o[0]) < 38]
            mismo = [o for o in recto if red.c[o[1][0]]["n"] == red.c[ent[0]]["n"]]
            recto = mismo or recto
            frente = any(abs(math.degrees(math.atan2(de[0] * d2[1] - de[1] * d2[0], de @ d2))) > 142 for d2 in
                         (dir_fin(red.c[e2[0]]["p"], 8) for e2 in b["ent"] if e2 is not ent))
            hechos = []
            for ang, sal in op:
                es_recto = any(o[1] is sal for o in recto)
                giro = abs(ang) >= 38
                if not giro and not es_recto:
                    continue
                if ang >= 38 and recto and frente:
                    continue                                   # a la izquierda con tráfico de frente: no
                peso = red.c[sal[0]]["peso"] * (1.0 if es_recto else 0.10 if ang < 0 else 0.07)
                if es_recto:
                    par = [(ent[i], sal[min(i, len(sal) - 1)]) for i in range(len(ent))]
                    if len(sal) > len(ent):
                        par += [(ent[-1], sal[-1])]
                elif ang < 0:
                    par = [(ent[-1], sal[-1])]
                else:
                    par = [(ent[0], sal[0])]
                for i, j in par:
                    d = np.linalg.norm(red.c[i]["p"][-1] - red.c[j]["p"][0])
                    v = min(red.c[i]["v"], red.c[j]["v"]) if not giro else max(4.5, min(7.0, d * 0.38))
                    k = red.unir(i, j, peso, v, "giro")
                    if k is not None:
                        hechos.append(k)
            if hechos:
                entradas.append((ent, hechos))
        if len(entradas) < 2:
            continue

        def cortan(a, b_):
            for i in a:
                p = red.c[i]["p"][:, :2]
                for j in b_:
                    q = red.c[j]["p"][:, :2]
                    if np.linalg.norm(p[:, None] - q[None], axis=2).min() < 2.7:
                        return True
            return False

        fases = []
        for ent, hechos in entradas:
            for f in fases:
                if not any(cortan(hechos, h2) for _, h2 in f):
                    f.append((ent, hechos))
                    break
            else:
                fases.append([(ent, hechos)])
        if len(fases) < 2:
            continue
        idx = len(cruces)
        for k, f in enumerate(fases):
            for ent, hechos in f:
                for i in ent:
                    red.c[i]["cruce"], red.c[i]["fase"] = idx, k
                for i in hechos:
                    red.c[i]["dentro"] = [idx, k]
        cruces.append({"c": [round(float(x), 1) for x in centros[n]], "fases": len(fases)})
    return cruces


# ====================================================================== limpieza y salida
def podar(red):
    """Fuera los carriles que no llevan a ninguna salida o a los que no se llega: allí los coches se quedarían o saldrían de la nada."""
    C = red.c
    for i, c in enumerate(C):
        c["entra"] = bool(borde(c["p"][0])) and c["clase"] not in ("giro", "enlace")
        c["sale"] = bool(borde(c["p"][-1])) and c["clase"] not in ("giro", "enlace") and not c["sig"]
        c["vivo"] = not c.get("muerto")
    cambia = True
    while cambia:
        cambia = False
        llega = {j for c in C if c["vivo"] for j, _ in c["sig"]}
        for i, c in enumerate(C):
            if not c["vivo"]:
                continue
            c["sig"] = [[j, w] for j, w in c["sig"] if C[j]["vivo"]]
            if (not c["sig"] and not c["sale"]) or (i not in llega and not c["entra"]):
                c["vivo"] = False
                cambia = True
    nuevo = {}
    out = []
    for i, c in enumerate(C):
        if c["vivo"]:
            nuevo[i] = len(out)
            out.append(c)
    for c in out:
        t = sum(w for _, w in c["sig"]) or 1
        c["sig"] = [[nuevo[j], round(w / t, 3)] for j, w in c["sig"]]
    return out


def escribir(C, cruces):
    usados = sorted({c["cruce"] for c in C if c["cruce"] >= 0})
    # un cruce que se ha quedado con una sola fase viva no regula nada
    vivas = {k: sorted({c["fase"] for c in C if c["cruce"] == k}) for k in usados}
    mapa = {k: n for n, k in enumerate(k for k in usados if len(vivas[k]) > 1)}
    # la Belt es un paseo: ni camiones ni autobuses, tampoco en lo que solo lleva a ella
    tur = [c["n"].startswith("BELT") for c in C]
    while True:
        mas = [i for i, c in enumerate(C) if not tur[i] and c["sig"] and all(tur[s[0]] for s in c["sig"])]
        if not mas:
            break
        for i in mas:
            tur[i] = True
    car = []
    for i, c in enumerate(C):
        d = {"p": [round(float(v), 2) for q in c["p"] for v in q], "v": round(c["v"], 2), "sep": round(min(c["sep"], 99999), 1), "sig": [x for s in c["sig"] for x in s],
             "entra": c["entra"], "sale": c["sale"]}
        if tur[i]:
            d["tur"] = True
        if c["cruce"] in mapa:
            d["cruce"], d["fase"] = mapa[c["cruce"]], vivas[c["cruce"]].index(c["fase"])
        if "dentro" in c and c["dentro"][0] in mapa and c["dentro"][1] in vivas[c["dentro"][0]]:
            d["dentro"] = mapa[c["dentro"][0]]
        car.append(d)
    cr = [{"c": cruces[k]["c"], "fases": len(vivas[k])} for k in mapa]
    (RAIZ / "datos/unreal/trafico.json").write_text(json.dumps({"carriles": car, "cruces": cr}, separators=(",", ":")), encoding="utf-8")
    return car, cr


def despejar(C):
    """Los coches aparcados que pisan un carril de paso se quitan (salida/vehiculos/instancias.json)."""
    f = RAIZ / "salida/vehiculos/instancias.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    info = json.loads((RAIZ / "salida/vehiculos/piezas.json").read_text(encoding="utf-8"))
    Q = np.vstack([remuestrear3(c["p"], 1.0) for c in C])
    arb = cKDTree(Q[:, :2])
    quita = 0
    for k, l in d["instancias"].items():
        if k not in info:
            continue
        queda, color = [], []
        for x, tono in zip(l, d["colores"][k], strict=True):
            a = math.radians(x[3])
            q = Q[arb.query_ball_point((x[0], x[1]), info[k]["largo"] / 2 + 2)] - [x[0], x[1], x[2]]
            u, w = np.abs(q[:, 0] * math.cos(a) + q[:, 1] * math.sin(a)), np.abs(-q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a))
            if ((np.abs(q[:, 2]) < 3) & (u < info[k]["largo"] / 2 + 0.3) & (w < info[k]["ancho"] / 2 + 1.05)).any():
                quita += 1
            else:
                queda.append(x)
                color.append(tono)
        d["instancias"][k], d["colores"][k] = queda, color
    if quita:
        f.write_text(json.dumps(d), encoding="utf-8")
    print("aparcados quitados por estorbar a un carril:", quita)


def red_completa():
    red = Red()
    altas = autopista(red)
    centros, bocas, ramales = calles(red)
    cruces = giros(red, centros, bocas)
    red.sin_enlace = incorporar(red, altas + ramales)
    return red, cruces


def dibujar(red, C, fichero, caja=(-760, -760, 760, 760), px=2000):
    import cv2
    x0, y0, x1, y1 = caja
    e = px / (x1 - x0)
    im = np.array(geo.Foto("foto1996").recorte(x0, y0, x1, y1, px).convert("RGB"))[..., ::-1] // 2 + 20
    f = lambda q: np.round(np.column_stack([(q[:, 0] - x0) * e, (y1 - q[:, 1]) * e]) * 8).astype(np.int32)
    for c in red.c:
        if not c.get("vivo", True):
            cv2.polylines(im, [f(c["p"])], False, (90, 90, 255), 1, cv2.LINE_AA, 3)
    for c in C:
        col = {"calle": (80, 255, 80), "giro": (255, 200, 60), "enlace": (0, 220, 255), "suelo": (255, 120, 255), "tablero": (255, 255, 255)}[c["clase"]]
        cv2.polylines(im, [f(c["p"])], False, col, 1, cv2.LINE_AA, 3)
        a = f(c["p"])
        if c["entra"]:
            cv2.circle(im, tuple(int(v) for v in a[0]), 5 * 8, (0, 255, 0), -1, cv2.LINE_AA, 3)
        if c["sale"]:
            cv2.circle(im, tuple(int(v) for v in a[-1]), 5 * 8, (0, 0, 255), -1, cv2.LINE_AA, 3)
    cv2.imwrite(fichero, im, [1, 90])


def construir(dibujo=None):
    red, cruces = red_completa()
    C = podar(red)
    car, cr = escribir(C, cruces)
    despejar(C)
    km = sum(largo(c["p"]) for c in C) / 1000
    pide = sum(largo(c["p"]) / c["sep"] for c in C)
    print(f"tráfico: {len(car)} carriles ({km:.1f} km), {len(cr)} cruces regulados, {sum(c['entra'] for c in C)} entradas, "
          f"{sum(c['sale'] for c in C)} salidas, {pide:.0f} coches; descartados {sum(1 for c in red.c if not c['vivo'])}")
    if dibujo:
        dibujar(red, C, dibujo)
    return red, C


if __name__ == "__main__":
    construir(next((sys.argv[k + 1] for k, a in enumerate(sys.argv) if a == "--dibujo"), None))
