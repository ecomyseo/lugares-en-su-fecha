"""python colocar.py : coches aparcados -> instancias.json. python colocar.py --comprobar : solo comprueba el fichero.

Junto al bordillo (que se busca marchando desde el eje sobre la rejilla de tipos del suelo), en su sentido, lejos de
cruces, pasos, bocas de riego y entradas de garaje; en los aparcamientos, en batería. Semilla fija."""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Poli

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
from geo import DL, anillos, capa, lineas  # noqa: E402
from suelo_altura import _datos, altura, tipo  # noqa: E402

rng = random.Random(1980)
PIE = 0.3048
PIEZAS = json.loads((AQUI / "piezas.json").read_text(encoding="utf-8"))
NOMBRES = [str(n) for n in _datos()["nombres"]]
CALZADA, APARC = NOMBRES.index("calzada"), NOMBRES.index("aparcamiento")
MEZCLA = {"coche_diplomat": 11, "coche_fairmont": 14, "coche_cutlass": 11, "coche_newyorker": 8, "coche_matador": 8, "coche_monaco": 10, "coche_corolla": 7,
          "coche_ranchera": 7, "coche_madera": 6, "coche_datsun": 4, "coche_escarabajo": 5, "coche_elcamino": 1.5, "furgon_volkswagen": 1.2, "furgon_chevy": 4,
          "camioneta_gmc": 2, "camion_reparto": 0.7, "taxi_checker": 0.9, "vehic_patrulla": 0.3}
# cuánto se ve cada uno en marcha; en negativo, los que tenían prohibida la Belt (camiones, furgones con matrícula comercial y autobuses)
CIRCULA = {"coche_diplomat": 1.0, "coche_fairmont": 1.2, "coche_cutlass": 1.0, "coche_newyorker": 0.8, "coche_matador": 0.7, "coche_monaco": 0.9, "coche_corolla": 0.7,
           "coche_ranchera": 0.6, "coche_madera": 0.6, "coche_datsun": 0.4, "coche_escarabajo": 0.4, "coche_elcamino": 0.15, "furgon_volkswagen": 0.1, "furgon_chevy": -0.4,
           "camioneta_gmc": -0.2, "camion_reparto": -0.3, "taxi_checker": 0.15, "vehic_patrulla": 0.04, "autobus_gmc": -0.05, "autobus_grumman": -0.05}
# tonos apagados de finales de los setenta (lineal): marrón, beige, azul marino, granate, verde, plata, blanco roto...
TONOS = [(0.085, 0.040, 0.018), (0.38, 0.29, 0.14), (0.018, 0.032, 0.095), (0.13, 0.012, 0.012), (0.028, 0.072, 0.040),
         (0.33, 0.34, 0.35), (0.55, 0.53, 0.45), (0.075, 0.14, 0.22), (0.016, 0.016, 0.018), (0.19, 0.20, 0.21),
         (0.24, 0.095, 0.022), (0.30, 0.025, 0.015), (0.16, 0.19, 0.10), (0.46, 0.34, 0.07), (0.12, 0.085, 0.055),
         (0.55, 0.53, 0.45), (0.60, 0.60, 0.57), (0.075, 0.14, 0.22)]                       # blancos y azules, los que más
CON_TONO = set(MEZCLA) - {"taxi_checker", "vehic_patrulla", "camion_reparto"}
# observado1980.md: solar vacío y barracones donde hoy hay aparcamiento
SOLAR = Poli([(-170, 190), (-137, 222), (-21, 139), (-86, 59)])
BARRACONES = [(427, -183), (445, -198), (461, -213), (475, -228)]

EDIF = [Poli(np.array(e["puntos"], float)) for e in json.loads((RAIZ / "datos/edificios1980.json").read_text(encoding="utf-8"))]
ECAJA = np.array([[*p.vertices.min(0), *p.vertices.max(0)] for p in EDIF])
HIDR = np.array([np.ravel(np.column_stack(__import__("geo").a_local(g["coordinates"][0], g["coordinates"][1])))
                 for _, g in capa("hidrantes")])


class Ejes:
    """Segmentos de eje (a, b, semiancho, nombre, clase)."""

    def __init__(self):
        a, b, h, nom, cl = [], [], [], [], []
        self.lista = []
        for p, g in capa("ejes"):
            rw = p.get("rw_type")
            if rw not in ("1", "8", "10"):
                continue
            for L in lineas(g):
                if np.abs(L).max(1).min() > 760:
                    continue
                ancho = float(p.get("streetwidth") or 24) * PIE
                self.lista.append((p, L, ancho))
                for i in range(len(L) - 1):
                    a.append(L[i]), b.append(L[i + 1]), h.append(ancho / 2), nom.append(p.get("full_street_name")), cl.append(rw)
        self.a, self.b, self.h = np.array(a), np.array(b), np.array(h)
        self.nom, self.cl = np.array(nom), np.array(cl)

    def dist(self, p):
        d = self.b - self.a
        t = np.clip(((p - self.a) * d).sum(1) / ((d * d).sum(1) + 1e-9), 0, 1)
        return np.linalg.norm(p - (self.a + d * t[:, None]), axis=1)


EJES = Ejes()


def contorno(x, y, giro, largo, ancho, m=3):
    """Puntos de control del rectángulo del coche (perímetro e interior)."""
    c, s = math.cos(giro), math.sin(giro)
    u = np.linspace(-largo / 2, largo / 2, 7)
    v = np.linspace(-ancho / 2, ancho / 2, m)
    U, V = (q.ravel() for q in np.meshgrid(u, v))
    return np.column_stack([x + U * c - V * s, y + U * s + V * c])


def en_edificio(pts):
    lo, hi = pts.min(0), pts.max(0)
    cerca = np.nonzero((ECAJA[:, 0] <= hi[0]) & (ECAJA[:, 2] >= lo[0]) & (ECAJA[:, 1] <= hi[1]) & (ECAJA[:, 3] >= lo[1]))[0]
    return any(EDIF[i].contains_points(pts).any() for i in cerca)


def solapan(a, b):
    """Separación de ejes entre dos rectángulos orientados (x, y, giro, largo, ancho)."""
    def esq(r):
        x, y, g, lo, an = r
        c, s = math.cos(g), math.sin(g)
        return np.array([(x + i * lo / 2 * c - j * an / 2 * s, y + i * lo / 2 * s + j * an / 2 * c)
                         for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    A, B = esq(a), esq(b)
    for g in (a[2], a[2] + math.pi / 2, b[2], b[2] + math.pi / 2):
        e = np.array((math.cos(g), math.sin(g)))
        p, q = A @ e, B @ e
        if p.max() < q.min() or q.max() < p.min():
            return False
    return True


class Sitios:
    def __init__(self):
        self.celdas, self.todos = {}, []
        for r in json.loads((AQUI.parent / "puente/pilares.json").read_text(encoding="utf-8")):      # los pilares de los accesos ocupan sitio
            self.celdas.setdefault((int(r[0] // 15), int(r[1] // 15)), []).append(tuple(r))

    def libre(self, r):
        i, j = int(r[0] // 15), int(r[1] // 15)
        return not any(solapan(r, o) for di in (-1, 0, 1) for dj in (-1, 0, 1) for o in self.celdas.get((i + di, j + dj), []))

    def poner(self, nombre, r):
        self.celdas.setdefault((int(r[0] // 15), int(r[1] // 15)), []).append(r)
        self.todos.append((nombre, r))


def valido(x, y, giro, largo, ancho, tipos):
    if abs(x) > 705 or abs(y) > 705:
        return False
    pts = contorno(x, y, giro, largo + 0.1, ancho + 0.1)
    q = np.vstack([pts, contorno(x, y, giro, largo, ancho)])
    if not np.isin(tipo(q[:, 0], q[:, 1]), tipos).all():
        return False
    if SOLAR.contains_point((x, y)) or en_edificio(pts):
        return False
    return float(np.ptp(altura(pts[:, 0], pts[:, 1]))) < 0.75


def elegir():
    n = list(MEZCLA)
    return rng.choices(n, [MEZCLA[k] for k in n])[0]


def bordillo(p, n):
    """Distancia del eje al borde de la calzada en la dirección n."""
    d = np.arange(0, 22, 0.2)
    q = p[None, :] + d[:, None] * n[None, :]
    es = tipo(q[:, 0], q[:, 1]) == CALZADA
    if not es[:30].any():
        return None
    k = int(np.argmax(es))
    fuera = np.nonzero(~es[k:])[0]
    return None if not len(fuera) else float(d[k + fuera[0]])


def calles(sitios, lleno):
    for prop, L, ancho in EJES.lista:
        if prop.get("rw_type") != "1" or str(prop.get("full_street_name")).startswith("VERRAZ"):
            continue
        carriles = int(prop.get("number_park_lanes") or 0)
        nombre = prop.get("full_street_name")
        if carriles == 0 or "GOWANUS" in nombre or "BELT" in nombre:
            continue
        lados = [1, -1] if carriles >= 2 else [1]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
        otras = (EJES.cl == "1") & (EJES.nom != nombre)
        garajes = EJES.cl != "1"
        for lado in lados:
            t = rng.uniform(0.3, 3.0)
            while t < s[-1]:
                modelo = elegir()
                largo, an = PIEZAS[modelo]["largo"], PIEZAS[modelo]["ancho"]
                tc = t + largo / 2
                if tc + largo / 2 > s[-1]:
                    break
                p = np.array([np.interp(tc, s, L[:, 0]), np.interp(tc, s, L[:, 1])])
                p0 = np.array([np.interp(tc - 2.5, s, L[:, 0]), np.interp(tc - 2.5, s, L[:, 1])])
                p1 = np.array([np.interp(tc + 2.5, s, L[:, 0]), np.interp(tc + 2.5, s, L[:, 1])])
                d = (p1 - p0) / (np.linalg.norm(p1 - p0) + 1e-9)
                nder = np.array((d[1], -d[0])) * lado
                b = bordillo(p, nder)
                if b is None or b > ancho / 2 + 4.5 or b < 2.6:
                    t += 1.0
                    continue
                sentido = {"FT": 1, "TF": -1}.get(prop.get("trafdir"), lado)
                giro = math.atan2(d[1] * sentido, d[0] * sentido) + rng.gauss(0, 0.012)
                c = p + nder * (b - an / 2 - rng.uniform(0.18, 0.32))
                hueco = rng.uniform(0.55, 1.3)
                dist = EJES.dist(c)
                if (dist[otras] < EJES.h[otras] + largo / 2 + 3.6).any() or (dist[garajes] < EJES.h[garajes] + largo / 2 + 0.6).any():
                    t += 1.0
                    continue
                if np.linalg.norm(HIDR - c, axis=1).min() < largo / 2 + 2.2:
                    t += 1.0
                    continue
                r = (float(c[0]), float(c[1]), giro, largo, an)
                if not valido(r[0], r[1], giro, largo, an, [CALZADA]) or not sitios.libre(r):
                    t += 0.8
                    continue
                if rng.random() < lleno:
                    sitios.poner(modelo, r)
                t = tc + largo / 2 + hueco


def aparcamientos(sitios, lleno):
    for _, g in capa("aparcamientos"):
        for poli in anillos(g):
            r = poli[0]
            if np.abs(r.mean(0)).max() > 720:
                continue
            seg = np.diff(r, axis=0)
            largo_seg = np.linalg.norm(seg, axis=1)
            # dirección dominante: la que más longitud de borde alinea (módulo 90 grados)
            ang = np.arctan2(seg[:, 1], seg[:, 0])
            a0 = float(np.angle((largo_seg ** 2 * np.exp(4j * ang)).sum())) / 4
            mejor = []
            for a in (a0, a0 + math.pi / 2):
                u, v = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
                ru, rv = r @ u, r @ v
                hallados = []
                for fase in (2.8, 3.6):
                    fila, vv, k = [], rv.min() + fase, 0
                    while vv < rv.max():
                        uu = ru.min() + 1.6
                        while uu < ru.max():
                            x, y = u * uu + v * vv
                            giro = a + math.pi / 2 + (0 if k % 2 == 0 else math.pi)
                            if valido(x, y, giro, 5.2, 2.05, [APARC]):
                                fila.append((float(x), float(y), giro))
                            uu += 2.75
                        vv += 5.7 if k % 2 == 0 else 12.0
                        k += 1
                    if len(fila) > len(hallados):
                        hallados = fila
                if len(hallados) > len(mejor):
                    mejor = hallados
            for x, y, giro in mejor:
                if any(math.hypot(x - bx, y - by) < 24 for bx, by in BARRACONES) or rng.random() > lleno:
                    continue
                modelo = elegir()
                if modelo == "camion_reparto":
                    modelo = "coche_diplomat"
                largo, an = PIEZAS[modelo]["largo"], PIEZAS[modelo]["ancho"]
                if largo > 5.65:
                    modelo, largo, an = "coche_fairmont", PIEZAS["coche_fairmont"]["largo"], PIEZAS["coche_fairmont"]["ancho"]
                g2 = giro + (math.pi if rng.random() < 0.25 else 0) + rng.gauss(0, 0.025)
                rc = (x + rng.gauss(0, 0.08), y + rng.gauss(0, 0.08), g2, largo, an)
                if valido(*rc, [APARC]) and sitios.libre(rc):
                    sitios.poner(modelo, rc)


def apoyo(x, y, g, largo, ancho):
    """Cota y giros (grados) para que las cuatro ruedas pisen: cabeceo con el morro arriba, alabeo con la izquierda arriba."""
    c, s, b, v = math.cos(g), math.sin(g), largo * 0.29, ancho * 0.40
    z = lambda i, j: float(altura(x + i * b * c - j * v * s, y + i * b * s + j * v * c))
    medio, zf, zt = z(0, 0), z(1, 0), z(-1, 0)
    lados = ((z(0, 1) - medio) / v, (medio - z(0, -1)) / v)          # junto al bordillo, la muestra de fuera puede caer en la acera
    return (zf + zt) / 2, math.degrees(math.atan2(zf - zt, 2 * b)), math.degrees(math.atan(min(lados, key=abs)))


def escribir(sitios):
    mallas = {}
    for n, d in PIEZAS.items():
        mallas[n] = {"lods": d.get("lods", 3), "colision": "caja", "sombra": True, "distancia_max": 0, "circula": n in CIRCULA, "trafico": CIRCULA.get(n, 0)}
        mallas[n].update({k: d[k] for k in ("partes", "pantallas") if k in d})
    inst, col = {n: [] for n in PIEZAS}, {n: [] for n in PIEZAS}
    for modelo, (x, y, g, largo, ancho) in sitios.todos:
        q = contorno(round(x, 3), round(y, 3), math.radians(round(math.degrees(g) % 360, 2)), largo, ancho)
        if not np.isin(tipo(q[:, 0], q[:, 1]), [CALZADA, APARC]).all():          # el redondeo lo ha subido a la acera
            continue
        z, cab, ala = apoyo(x, y, g, largo, ancho)
        inst[modelo].append([round(x, 3), round(y, 3), round(z, 3), round(math.degrees(g) % 360, 2), 1.0, round(cab, 2), round(ala, 2)])
        col[modelo].append(list(rng.choice(TONOS)) if modelo in CON_TONO else [1, 1, 1])
    (AQUI / "instancias.json").write_text(json.dumps({"mallas": mallas, "instancias": inst, "colores": col},
                                                     separators=(",", ":")), encoding="utf-8")


def comprobar():
    """Ningún coche pisa acera, edificio, paso (margen de cruce) ni otro coche."""
    d = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
    s, mal = Sitios(), {"suelo": 0, "edificio": 0, "coche": 0, "cruce": 0}
    total = 0
    for n, lista in d["instancias"].items():
        for x, y, _, g, *_ in lista:
            total += 1
            r = (x, y, math.radians(g), PIEZAS[n]["largo"], PIEZAS[n]["ancho"])
            pts = contorno(*r)
            t = tipo(pts[:, 0], pts[:, 1])
            mal["suelo"] += not np.isin(t, [CALZADA, APARC]).all()
            mal["edificio"] += bool(en_edificio(pts))
            mal["coche"] += not s.libre(r)
            if not (t == APARC).all():
                dist = EJES.dist(np.array((x, y)))
                i = int(np.argmin(np.where(EJES.cl == "1", dist, 1e9)))
                otras = (EJES.cl == "1") & (EJES.nom != EJES.nom[i])
                mal["cruce"] += bool((dist[otras] < EJES.h[otras] + 3.0).any())
            s.poner(n, r)
    print("coches", total, "fallos", mal)
    return not any(mal.values())


if __name__ == "__main__":
    if "--comprobar" not in sys.argv:
        s = Sitios()
        calles(s, 0.64)
        n = len(s.todos)
        aparcamientos(s, 0.31)
        print("en la calle", n, "en aparcamientos", len(s.todos) - n)
        escribir(s)
    sys.exit(0 if comprobar() else 1)
