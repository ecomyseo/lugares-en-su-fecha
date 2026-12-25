"""Toda la pieza «vehiculos» de una vez.

    blender -b -t 3 -P extraer.py          (solo si cambian los coches de Central Park)
    python -X utf8 gen.py

Escribe texturas, materiales.json, las mallas (aparcados por tramo en coordenadas del mundo, ya inclinados; tranvías y móviles sueltos),
instancias.json, datos/trafico.json y datos/dudas/vehiculos.json. Semilla fija.
"""
import json
import math
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "tools"))
import cota  # noqa: E402
import geo  # noqa: E402
import suelo_real  # noqa: E402
import texturas  # noqa: E402
import tranvia  # noqa: E402
import suelo_fijo  # noqa: E402,F401
from malla import Malla, lin  # noqa: E402

CP = Path("D:/dev/central-park-1981/salida/vehiculos")
CP_MATS = json.loads((CP / "materiales.json").read_text(encoding="utf-8"))
MEZCLA = {"coche_diplomat": 9, "coche_fairmont": 10, "coche_cutlass": 10, "coche_newyorker": 5, "coche_matador": 6, "coche_monaco": 7, "coche_ranchera": 6,
          "coche_madera": 5, "coche_datsun": 6, "coche_escarabajo": 7, "coche_elcamino": 2, "furgon_volkswagen": 3, "furgon_chevy": 4, "camioneta_gmc": 2.5, "camion_reparto": 0.7}
TONOS = [(0.085, 0.040, 0.018), (0.38, 0.29, 0.14), (0.018, 0.032, 0.095), (0.13, 0.012, 0.012), (0.028, 0.072, 0.040), (0.33, 0.34, 0.35), (0.55, 0.53, 0.45), (0.075, 0.14, 0.22),
         (0.016, 0.016, 0.018), (0.19, 0.20, 0.21), (0.24, 0.095, 0.022), (0.30, 0.025, 0.015), (0.16, 0.19, 0.10), (0.46, 0.34, 0.07), (0.12, 0.085, 0.055), (0.60, 0.60, 0.57)]
AMARILLO_TAXI = lin("#e3a81a")
# tramos de bordillo con coches: (nombre, s0, s1, lado (+1 norte), ocupación, probado)
TRAMOS = [("taylor_mason_n", 14, 133, 1, .55, False), ("taylor_mason_s", 14, 133, -1, .55, False),
          ("mason_powell_n", 160, 279, 1, .97, True), ("mason_powell_s", 160, 279, -1, .90, True),
          ("powell_stockton_n", 309, 427, 1, .85, True), ("powell_stockton_s", 309, 427, -1, .85, True),
          ("stockton_grant_n", 456, 567, 1, .88, True), ("stockton_grant_s", 456, 567, -1, .88, True),
          ("grant_kearny_n", 596, 704, 1, .80, True), ("grant_kearny_s", 596, 704, -1, .80, True)]
rng = random.Random(1980)


def cj(x, y):
    return float(cota.cota_calzada(x, y))


def rgb_json(c):
    return [round(float(v), 4) for v in c]


# ---------------------------------------------------------------- texturas y materiales
def materiales():
    tex = AQUI / "tex"
    tex.mkdir(exist_ok=True)
    m = {"vehiculos_pintura": {"tipo": "opaco", "color": [1, 1, 1], "color_vertice": True, "rugosidad": 0.22},
         "vehiculos_madera": {"tipo": "opaco", "color": "tex/vehiculos_madera.png", "color_vertice": True, "rugosidad": 0.3},
         "vehiculos_hierro": {"tipo": "opaco", "color": [1, 1, 1], "color_vertice": True, "rugosidad": 0.45, "metal": 0.3},
         "vehiculos_laton": {"tipo": "opaco", "color": [1, 1, 1], "color_vertice": True, "rugosidad": 0.3, "metal": 1.0},
         "vehiculos_letras": {"tipo": "opaco", "color": "tex/vehiculos_letras.png", "color_vertice": True, "rugosidad": 0.34},
         "vehiculos_cristal": {"tipo": "cristal"},
         "vehiculos_luna": {"tipo": "luna", "color": [0.018, 0.024, 0.028], "rugosidad": 0.14}}
    for modelo in MEZCLA:
        npz = AQUI / "_trabajo" / f"{modelo}.npz"
        ranura = str(np.load(npz)["ranura"])
        d = CP_MATS[ranura]
        nuevo = {"tipo": "opaco", "rugosidad": 0.35}
        for clave, lado, sufijo in (("color", 1024, ""), ("normal", 512, "_n"), ("rugosidad", 512, "_r")):
            f = d.get(clave)
            if isinstance(f, str):
                destino = tex / f"vehiculos_{modelo}{sufijo}.png"
                if not destino.exists():
                    Image.open(CP / f).convert("RGB").resize((lado, lado), Image.LANCZOS).save(destino)
                nuevo[clave] = f"tex/{destino.name}"
            elif f is not None:
                nuevo[clave] = f
        m[f"vehiculos_{modelo}"] = nuevo
    (AQUI / "materiales.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    return m


# ---------------------------------------------------------------- coches
def ruedas(p):
    """Índices de triángulo de cada rueda (islas sueltas, bajas y a los lados)."""
    v = np.round(p.reshape(-1, 3) * 500).astype(np.int64)
    _, inv = np.unique(v, axis=0, return_inverse=True)
    t = inv.reshape(-1, 3)
    padre = np.arange(inv.max() + 1)
    while True:                                             # componentes conexas
        m = padre[t].min(1)
        nuevo = padre.copy()
        for k in range(3):
            np.minimum.at(nuevo, padre[t[:, k]], m)
        nuevo = nuevo[nuevo]
        if np.array_equal(nuevo, padre):
            break
        padre = nuevo
    isla = padre[t[:, 0]]
    ancho = np.abs(p[..., 1]).max()
    islas = []
    for i in np.unique(isla):
        ix = np.where(isla == i)[0]
        q = p[ix].reshape(-1, 3)
        lo, hi = q.min(0), q.max(0)
        islas.append((ix, lo, hi, (lo + hi) / 2))
    out = {}
    for delante in (False, True):
        for izq in (False, True):
            aqui = [v for v in islas if (v[3][0] > 0) == delante and (v[3][1] > 0) == izq and abs(v[3][0]) > 0.7 and abs(v[3][1]) > ancho * 0.45]
            # el neumático: redondo visto de lado, apoyado en el suelo
            aro = [v for v in aqui if v[1][2] < 0.07 and 0.42 < v[2][0] - v[1][0] < 0.95 and abs((v[2][0] - v[1][0]) - (v[2][2] - v[1][2])) < 0.09 and v[2][1] - v[1][1] < 0.55]
            if aro:
                a = max(aro, key=lambda v: v[2][0] - v[1][0])
                c, r = a[3], (a[2][0] - a[1][0]) / 2
            elif (delante, not izq) in out:                  # la simétrica de la del otro lado
                ix_, c0 = out[delante, not izq]
                c, r = c0 * np.array([1, -1, 1]), float(np.ptp(p[ix_][..., 0])) / 2
                aqui = [v for v in islas if (v[3][0] > 0) == delante and (v[3][1] > 0) == izq]
            else:
                continue
            partes = [v[0] for v in aqui if abs(v[3][1] - c[1]) < 0.3 and all(math.hypot(x - c[0], z - c[2]) < r * 1.06 for x in (v[1][0], v[2][0]) for z in (c[2],))
                      and v[2][2] < c[2] + r * 1.04 and v[2][0] - v[1][0] <= 2 * r * 1.04 and math.hypot(v[3][0] - c[0], v[3][2] - c[2]) < 0.12]
            if partes:
                out[delante, izq] = (np.concatenate(partes), c)
    return out


class Coche:
    def __init__(self, modelo):
        self.modelo = modelo
        d = np.load(AQUI / "_trabajo" / f"{modelo}.npz")
        self.niv = []
        for k in range(3):
            p, n, uv, g = d[f"p{k}"].astype(float), d[f"n{k}"].astype(float), d[f"uv{k}"].astype(float), d[f"g{k}"]
            uv = np.stack([uv[..., 0], 1 - uv[..., 1]], -1)
            ru = ruedas(p) if k < 2 else {}
            if k == 0:
                v0 = p.reshape(-1, 3)
                bajo = [v0[np.hypot(v0[:, 0] - c[0], v0[:, 1] - c[1]) < 0.2, 2] for _, c in ru.values()]
                suelo_propio = float(np.mean([b.min() for b in bajo if len(b)])) if len(ru) >= 2 else float(v0[:, 2].min())
            p = p - np.array([0, 0, suelo_propio])
            ru = {c: (ix, v - np.array([0, 0, suelo_propio])) for c, (ix, v) in ru.items()}
            self.niv.append((p, n, uv, g, ru))
        q = self.niv[0][0].reshape(-1, 3)
        self.lo, self.hi = q.min(0), q.max(0)
        self.largo, self.ancho = float(self.hi[0] - self.lo[0]), float(self.hi[1] - self.lo[1])
        ru = self.niv[0][4]
        self.batalla = float(np.mean([abs(c[0]) for _, c in ru.values()])) if len(ru) == 4 else self.largo * 0.30
        self.ejes = tuple(float(np.mean([c[0] for k_, (_, c) in ru.items() if k_[0] == d])) for d in (False, True)) if len(ru) >= 3 else (-self.batalla, self.batalla)
        self.via = float(np.mean([abs(c[1]) for _, c in ru.values()])) if len(ru) == 4 else self.ancho * 0.40
        c = q[(np.abs(q[:, 1]) < 0.22) & (q[:, 2] > 0.38) & (q[:, 2] < 0.72)]
        self.placa_x = (float(c[:, 0].max()), float(c[:, 0].min())) if len(c) else (float(self.hi[0]), float(self.lo[0]))

    def malla(self, k, tono, placa, C, giro_rueda=0.0, bajar=None, techo=None, polvo=0.3):
        """Malla en ejes locales. bajar: {(delante, izquierda): dz} para que cada rueda pise.
        techo: segundo color de pintura por encima de la cintura; polvo: cuánta suciedad de calle lleva la pintura."""
        p, n, uv, g, ru = self.niv[k]
        p, n = p.copy(), n.copy()
        for clave, (ix, c) in ru.items():
            if clave[0] and giro_rueda:
                a = math.radians(giro_rueda)
                r = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                p[ix] = (p[ix] - c) @ r.T + c
                n[ix] = n[ix] @ r.T
            if bajar:
                p[ix, :, 2] += bajar.get(clave, 0.0)
        m = Malla()
        blanco = np.ones((len(p), 3, 3))
        for cual, ranura in ((0, f"vehiculos_{self.modelo}"), (1, "vehiculos_pintura"), (2, "vehiculos_cristal" if k == 0 else "vehiculos_luna")):
            s = g == cual
            col = blanco[s] * (np.asarray(tono) * 1.1 if cual == 1 else 1.0)
            if cual == 1:
                q = p[s]
                if techo is not None:
                    col = col.copy()
                    col[q[..., 2].mean(1) > self.hi[2] * 0.74] = np.asarray(techo)
                # polvo de calle en los bajos y motas distintas en cada punto
                grano = 0.5 + 0.5 * np.sin(q[..., 0] * 7.3 + q[..., 1] * 11.9 + q[..., 2] * 5.1)
                f = (np.clip((0.85 - q[..., 2]) / 0.55, 0, 1) * polvo + 0.10 * polvo * grano)[..., None]
                col = col * (1 - f) + lin("#75654f") * f
            m.crudo(ranura, p[s], n[s], uv[s], col)
        if k < 2 and placa is not None:
            u0, v0, u1, v1 = C[f"placa_{placa}"]
            for x, d in ((self.placa_x[0] + 0.012, 1), (self.placa_x[1] - 0.012, -1)):
                q = [(x, -0.152 * d, 0.46), (x, 0.152 * d, 0.46), (x, 0.152 * d, 0.612), (x, -0.152 * d, 0.612)]
                m.quad("vehiculos_letras", q, "#ffffff", uv=[[u0, v1], [u1, v1], [u1, v0], [u0, v0]])
        return m


def capota(co):
    """Capota blanca de fibra sobre la caja de la camioneta, con sus ventanillas."""
    m = Malla()
    x0, x1, a = float(co.lo[0]) + 0.08, float(co.lo[0]) + co.largo * 0.42, co.ancho / 2 - 0.12
    z0, z1 = co.hi[2] * 0.62, co.hi[2] + 0.06
    m.caja("vehiculos_pintura", x0, x1, -a, a, z0, z1, "#e4e1d6", 0.1)
    for s in (-1, 1):
        q = [(x0 + 0.25, s * (a + 0.004), z1 - 0.42), (x1 - 0.2, s * (a + 0.004), z1 - 0.42), (x1 - 0.2, s * (a + 0.004), z1 - 0.13), (x0 + 0.25, s * (a + 0.004), z1 - 0.13)]
        m.quad("vehiculos_luna", q if s < 0 else q[::-1], "#202428")
    return m


def matriz(x, y, z, giro, cabeceo, alabeo):
    a, b, c = math.radians(giro), -cabeceo, alabeo
    rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    rx = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
    m = np.eye(4)
    m[:3, :3] = rz @ ry @ rx
    m[:3, 3] = x, y, z
    return m


def apoyo(x, y, giro, ejes, via, suelo):
    """Matriz que asienta el vehículo y corrección de cada rueda para que las cuatro pisen. ejes = (x trasero, x delantero) locales."""
    a = math.radians(giro)
    ca, sa = math.cos(a), math.sin(a)
    pos = {(i, j): (x + ejes[i] * ca - (1 if j else -1) * via * sa, y + ejes[i] * sa + (1 if j else -1) * via * ca) for i in (False, True) for j in (False, True)}
    z = {k: suelo(*p) for k, p in pos.items()}
    zf, zt = (z[True, True] + z[True, False]) / 2, (z[False, True] + z[False, False]) / 2
    zi, zd = (z[True, True] + z[False, True]) / 2, (z[True, False] + z[False, False]) / 2
    cab, ala = math.atan2(zf - zt, ejes[1] - ejes[0]), math.atan2(zi - zd, 2 * via)
    m = matriz(x, y, zt - ejes[0] * math.tan(cab), giro, cab, ala)
    dz = {}
    for (i, j), p in pos.items():
        eje = m[:3, :3] @ np.array([ejes[i], (1 if j else -1) * via, 0.0]) + m[:3, 3]
        dz[i, j] = float(suelo(eje[0], eje[1]) - eje[2])
    return m, dz, math.degrees(cab)


# ---------------------------------------------------------------- calle
ANGULO = math.degrees(math.atan2(*geo.eje_california()[1][::-1]))


def bordillo(s, lado, nominal):
    f = cota._malla("calzada")
    t = 3.5
    while t < 12 and f(*geo.de_calle(s, lado * (t + 0.1))) > 0.5:
        t += 0.1
    return t if abs(t - nominal) < 0.7 else nominal


def nominal(s, lado):
    return 9.3 if s < 293 else (8.3 if lado > 0 else 9.2)


def exclusiones():
    L = json.loads((RAIZ / "datos/objetos.json").read_text(encoding="utf-8"))
    L = L if isinstance(L, list) else L.get("objetos", list(L.values()))
    ex = []                                                 # (s0, s1, lado, motivo)
    for o in L:
        tipo, s, t = o.get("tipo"), o.get("s"), o.get("t")
        if s is None or t is None or abs(t) > 14 or o.get("en_1980") == "no":
            continue
        medio = {"hidrante": 3.8, "parada": 6.0, "toldo": 2.5, "marquesina": 2.5}.get(tipo)
        if medio:
            ex.append((s - medio, s + medio, 1 if t > 0 else -1, o["id"]))
    for s, t, w in cota.VADOS:
        ex.append((s - w / 2 - 1.2, s + w / 2 + 1.2, 1 if t > 0 else -1, "vado"))
    for s, w in ((365.2, 9), (606.8, 8), (320.7, 7)):
        ex += [(s - w / 2, s + w / 2, l, "callejón") for l in (1, -1)]
    return ex, L


def plano(x, y, d=2.5):
    z = lambda a, b: float(cota.cota(x + a, y + b))
    return (z(d, 0) - z(-d, 0)) / (2 * d), (z(0, d) - z(0, -d)) / (2 * d)


def reparto(ex, obj):
    """Lista de puestos: dict(modelo, s, t, giro, tono, placa, lote, id)."""
    puestos = []
    cubo = lambda: rng.choices(list(MEZCLA), list(MEZCLA.values()))[0]
    ultimo = []

    def nuevo(lote, modelo, s, t, giro, ident=None, rueda=0.0, z=None):
        puestos.append(dict(lote=lote, modelo=modelo, s=s, t=t, giro=giro, tono=rng.choice(TONOS), placa=rng.randrange(10), id=ident, rueda=rueda, z=z))

    fijos = sorted((o for o in obj if o.get("pieza") == "vehiculos" and o["nombre"].startswith("Coche aparcado")), key=lambda o: o["s"])
    modelos_fijos = ["coche_ranchera", "coche_fairmont", "coche_diplomat", "coche_madera", "coche_cutlass", "coche_monaco"]      # HAER: sedanes y un familiar con baca
    for o, m in zip(fijos, modelos_fijos):
        lado = 1 if o["t"] > 0 else -1
        nuevo("mason_powell_n", m, o["s"], lado * (bordillo(o["s"], lado, nominal(o["s"], lado)) - COCHES[m].ancho / 2 - 0.12), ANGULO + 180, o["id"], 20.0)
    # acera norte de Grant hacia abajo, en el orden de la foto del 3-08-1979 (z4-025), y las dos camionetas hacia Kearny (z4-033); morro al oeste
    for lote, m, s, color in (("grant_kearny_n", "camioneta_gmc", 622.0, "#1b1c1e"), ("grant_kearny_n", "coche_fairmont", 629.4, "#4d6378"),
                              ("grant_kearny_n", "coche_diplomat", 636.2, "#232430"), ("grant_kearny_n", "coche_cutlass", 643.3, "#6c7850"),
                              ("grant_kearny_n", "coche_escarabajo", 649.6, "#d9c446"), ("grant_kearny_n", "coche_matador", 656.2, "#e2e0d6"),
                              ("grant_kearny_n", "camioneta_gmc", 689.0, "#c08a1e"), ("grant_kearny_n", "camioneta_gmc", 697.0, "#9a2a22")):
        t = bordillo(s, 1, nominal(s, 1)) - COCHES[m].ancho / 2 - 0.15
        nuevo(lote, m, s, t, ANGULO + 180, rueda=20.0)
        puestos[-1].update(tono=tuple(lin(color) / 1.1), capota=(s > 695))
    ocupado = [(p["s"] - COCHES[p["modelo"]].largo / 2 - 0.45, p["s"] + COCHES[p["modelo"]].largo / 2 + 0.45, 1) for p in puestos]
    for lote, s0, s1, lado, ocupa, probado in TRAMOS:
        s = s0 + rng.uniform(0, 1.0)
        while s < s1:
            m = cubo()
            while m in ultimo[-3:]:
                m = cubo()
            largo = COCHES[m].largo
            if s + largo > s1:
                break
            a, b = s, s + largo
            choca = [e for e in ex if e[2] == lado and e[0] < b and e[1] > a] + [e for e in ocupado if e[2] == lado and e[0] < b and e[1] > a]
            if choca:
                s = max(e[1] for e in choca) + 0.05
                continue
            if rng.random() > ocupa:
                s += rng.uniform(3, 6)
                continue
            sc = (a + b) / 2
            t = lado * (bordillo(sc, lado, nominal(sc, lado)) - COCHES[m].ancho / 2 - rng.uniform(0.10, 0.28))
            # norte: mira al oeste (cuesta arriba, ruedas hacia fuera); sur: mira al este (cuesta abajo, ruedas al bordillo)
            nuevo(lote, m, sc, t, ANGULO + (180 if lado > 0 else 0) + rng.gauss(0, 0.6), rueda=20.0 if lado > 0 else -20.0)
            ultimo.append(m)
            s = b + rng.uniform(0.45, 1.1)
    # solares con filas medidas en la aérea de 1981
    obs = json.loads((RAIZ / "datos/observado1981.json").read_text(encoding="utf-8"))
    turismos = [m for m in MEZCLA if m != "camion_reparto"]
    for k, (ident, s, t0, t1, paso, prob) in enumerate(obs["filas_coches"]):
        n = int(abs(t1 - t0) / abs(paso)) + 1
        giro = ANGULO + (0 if k % 2 else 180)
        for i in range(n):
            t = t0 + math.copysign(abs(paso) * i, t1 - t0)
            lote = f"solar_{ident}".replace("-", "")
            sc = s
            if ident == "PZ-135":                               # centrado en la plaza pintada de «plaza»
                t = -91.5 + 1.3 + 2.6 * round((t + 90.2) / 2.6)
                sc = 677.15 if s == 677.0 else s    # sin pisar el tope de rueda
            x, y = (float(v) for v in geo.de_calle(sc, t))
            # la obra que se ve (losa, solar o calle), no el terreno de `cota`
            if rng.random() < prob and suelo_real.asienta(lote, x, y, giro) is not None:
                nuevo(lote, rng.choices(turismos, [MEZCLA[m] for m in turismos])[0], sc + rng.gauss(0, 0.12), t, giro + rng.gauss(0, 1.2) + (180 if rng.random() < 0.3 else 0))
    # cubierta con coches del 1045: sobre la losa del garaje que construye «masonic» (s 74 a 105,7; t -19 a -56)
    for _, poli in obs["cubiertas_aparcamiento"]:
        ss, tt = [p[0] for p in poli], [p[1] for p in poli]
        for s in (min(ss) + 4, (min(ss) + max(ss)) / 2 - 1.5, max(ss) - 4):
            for t in np.arange(-53.6, -21.0, 2.7):
                if abs(t + 30) < 2.2:                           # casetones de ventilación
                    continue
                if rng.random() < 0.6:
                    z = suelo_real.altura("cubierta_1045", *(float(v) for v in geo.de_calle(s, t)))
                    nuevo("cubierta_1045", rng.choices(turismos, [MEZCLA[m] for m in turismos])[0], float(s), float(t), ANGULO + rng.choice((0, 180)), z=z)
    return puestos


# ---------------------------------------------------------------- principal
def main():
    global COCHES
    trabajo = AQUI / "_trabajo"
    C = texturas.atlas()
    mats = materiales()
    COCHES = {m: Coche(m) for m in MEZCLA}
    ex, obj = exclusiones()
    puestos = reparto(ex, obj)
    # un solo tramo por malla y no más de ocho coches, para que los niveles de detalle se elijan cerca
    lotes, cuenta = {}, {}
    for p in sorted(puestos, key=lambda p: (p["lote"], p["s"], p["t"])):
        n = cuenta.get(p["lote"], 0)
        cuenta[p["lote"]] = n + 1
        lotes.setdefault(f"aparcados_{p['lote']}_{n // 8}".replace("-", ""), []).append(p)

    mallas, inst, objetos, tris = {}, {}, {}, {}

    def guardar(nombre, niveles, colision, puesta=True):
        for k, m in enumerate(niveles):
            m.guardar(AQUI / f"{nombre}{'' if k == 0 else f'_lod{k}'}.glb")
        mallas[nombre] = {"lods": len(niveles), "colision": colision, "sombra": True, "distancia_max": 0, "pantallas": [1.0, 0.25, 0.08]}
        if puesta:
            inst[nombre] = [[0, 0, 0, 0, 1]]
        tris[nombre] = [m.n_tris() for m in niveles]

    fichas = []
    for nombre, l in lotes.items():
        niveles = [Malla(), Malla(), Malla()]
        for p in l:
            co = COCHES[p["modelo"]]
            x, y = (float(v) for v in geo.de_calle(p["s"], p["t"]))
            if p["z"] is None:
                M, dz, cab = apoyo(x, y, p["giro"], co.ejes, co.via, lambda a, b: suelo_real.altura(p["lote"], a, b) if p["lote"].startswith("solar") else cj(a, b))
            else:
                M, dz, cab = matriz(x, y, p["z"], p["giro"], 0, 0), {}, 0.0
            for k in range(3):
                niveles[k].unir(co.malla(k, p["tono"], p["placa"] if k < 2 else None, C, p["rueda"], dz, polvo=0.12 + 0.06 * p["placa"]), M)
                if p.get("capota"):
                    niveles[k].unir(capota(co), M)
            fichas.append({"malla": nombre, "modelo": p["modelo"], "x": round(x, 2), "y": round(y, 2), "z": round(float(M[2, 3]), 3), "giro": round(p["giro"] % 360, 1), "cabeceo": round(cab, 1),
                           "s": round(p["s"], 1), "t": round(p["t"], 2), "ruedas": p["rueda"]})
            if p["id"]:
                objetos[p["id"]] = nombre
        guardar(nombre, niveles, "compleja")

    # tranvía n.º 49, parado donde lo pone el inventario, asentado sobre su vía
    def lejano(m, fino=False):
        """Niveles 1 y 2: se quitan hierros finos y, lejos, todo lo pequeño."""
        out = Malla()
        for r, (p, n, uv, c) in m.arrays().items():
            a = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
            s = a > (0.012 if fino else 0.0025)
            if r == "vehiculos_cristal":
                r, s = ("vehiculos_luna" if fino else r), a > 0
            out.crudo(r, p[s], n[s], uv[s], c[s])
        return out

    def niveles_tranvia(hacer):
        """Los tres niveles, construidos cada uno con su detalle; en el último no hay cristales."""
        out = []
        for n in (0, 1, 2):
            Malla.nivel = n
            m = hacer()
            if n == 2:
                m.partes.pop("vehiculos_cristal", None)
            out.append(m)
        Malla.nivel = 0
        return out

    def asentado(m, s, t, giro):
        """Gira y apoya el tranvía; lo que va bajo el bastidor sigue la vía rueda a rueda."""
        x, y = (float(v) for v in geo.de_calle(s, t))
        a = math.radians(giro)
        xs = np.linspace(-4.7, 4.7, 189)
        zs = np.array([cj(x + v * math.cos(a), y + v * math.sin(a)) for v in xs])
        zd, zt = np.interp(2.55, xs, zs), np.interp(-2.55, xs, zs)
        med, pend = (zd + zt) / 2, (zd - zt) / 5.1
        dif = zs - (med + pend * xs)
        M = matriz(x, y, med, giro, math.atan(pend), 0)
        out = Malla()
        for r, (p, n, uv, c) in m.arrays().items():
            p = p.copy()
            peso = np.clip((0.66 - p[..., 2]) / 0.30, 0, 1)
            p[..., 2] += np.interp(p[..., 0], xs, dif) * peso / math.cos(math.atan(pend))
            out.crudo(r, p @ M[:3, :3].T + M[:3, 3], n @ M[:3, :3].T, uv, c)
        return out

    t49 = niveles_tranvia(lambda: tranvia.california(C, 49, "jack"))
    guardar("tranvia_49_parado", [asentado(x, 305.0, 1.55, ANGULO + 180) for x in t49], "compleja")
    for i in ("CA-VEH-002", "RO-015", "RO-031", "RO-098"):
        objetos[i] = "tranvia_49_parado"

    # móviles, en ejes locales
    moviles = {}

    def movil(nombre, niveles, s, t, giro, ids=()):
        guardar(nombre, niveles, "caja", puesta=False)
        x, y = (float(v) for v in geo.de_calle(s, t))
        moviles[nombre] = [[round(x, 3), round(y, 3), round(cj(x, y), 3), round(giro % 360, 2), 1]]
        for i in ids:
            objetos[i] = nombre

    for nombre, m, s, t, giro, ids in (
            ("tranvia_57", lambda: tranvia.california(C, 57, None, "macys"), 150.0, -1.55, ANGULO, ["RO-027"]),
            ("tranvia_60", lambda: tranvia.california(C, 60, "dewars"), 520.0, 1.55, ANGULO + 180, ["RO-029"]),
            # por la derecha: el que sube al norte va por la vía del este
            ("tranvia_powell_11", lambda: tranvia.powell(C, 11, "ruta_mason", "tab_mason", "dewars"), 294.8, -25.0, ANGULO + 90, ["RO-038", "RO-039", "RO-040"]),
            ("tranvia_powell_506", lambda: tranvia.powell(C, 506, "ruta_hyde", "tab_hyde", None), 291.6, 30.0, ANGULO - 90, [])):
        movil(nombre, niveles_tranvia(m), s, t, giro, ids)

    def rotulo(m, nombre, x0, x1, y, z0, z1):
        for s in (1, -1):
            tranvia.letrero(m, C, nombre, tranvia.lado_q(s, x0, x1, y, z0, z1))

    # taxi de Yellow Cab: berlina amarilla con piloto y letrero en las puertas delanteras
    fa = COCHES["coche_fairmont"]
    taxi = [fa.malla(k, AMARILLO_TAXI, 1 if k < 2 else None, C) for k in range(3)]
    for k in (0, 1):
        techo = fa.niv[0][0].reshape(-1, 3)
        zt = techo[np.abs(techo[:, 0] + 0.1) < 0.4][:, 2].max()
        taxi[k].caja("vehiculos_pintura", -0.22, 0.02, -0.27, 0.27, zt - 0.01, zt + 0.15, "#f0ead2", 0.03)
        for x, d in ((0.022, 1), (-0.222, -1)):
            q = [(x, -0.25 * d, zt + 0.02), (x, 0.25 * d, zt + 0.02), (x, 0.25 * d, zt + 0.14), (x, -0.25 * d, zt + 0.14)]
            u0, v0, u1, v1 = C["piloto"]
            taxi[k].quad("vehiculos_letras", q, "#ffffff", uv=[[u0, v1], [u1, v1], [u1, v0], [u0, v0]])
        puerta = techo[(np.abs(techo[:, 0] - 0.35) < 0.25) & (techo[:, 2] > 0.55) & (techo[:, 2] < 0.75)]
        yl = float(np.abs(puerta[:, 1]).max()) if len(puerta) else fa.ancho / 2 - 0.05
        rotulo(taxi[k], "yellow", 0.05, 0.70, yl + 0.008, 0.55, 0.78)
    movil("movil_taxi", taxi, 595.0, 3.97, ANGULO + 180, ["RO-097"])

    cam = COCHES["camion_reparto"]
    exa = [cam.malla(k, TONOS[6], 3 if k < 2 else None, C) for k in range(3)]
    q = cam.niv[0][0].reshape(-1, 3)
    caja = q[q[:, 2] > cam.hi[2] * 0.6]
    for k in range(3):
        rotulo(exa[k], "examiner", float(np.percentile(caja[:, 0], 2)) + 0.25, float(np.percentile(caja[:, 0], 2)) + 2.6, float(np.abs(caja[:, 1]).max()) + 0.012, 1.45, 2.14)
    movil("movil_examiner", exa, 265.0, -4.6, ANGULO, ["RO-035"])
    movil("movil_ranchera", [COCHES["coche_ranchera"].malla(k, TONOS[14], 4 if k < 2 else None, C) for k in range(3)], 80.0, 4.9, ANGULO + 180)
    movil("movil_camioneta", [COCHES["camioneta_gmc"].malla(k, lin("#d9d7cf"), 5 if k < 2 else None, C) for k in range(3)], 390.0, 4.6, ANGULO + 180)

    # los demás que circulan (tools/trafico_coches.py): furgón y cupé de la foto de Kearny de 1979, y los modelos corrientes de la época
    for nombre, modelo, color, placa, s, t, giro in (("movil_furgon", "furgon_chevy", "#dcdad2", 6, 300.0, -4.7, ANGULO),
                                                     ("movil_cupe_azul", "coche_cutlass", "#5f8fae", 7, 480.0, -4.7, ANGULO),
                                                     ("movil_escarabajo", "coche_escarabajo", "#b4401f", 8, 200.0, 4.7, ANGULO + 180),
                                                     ("movil_datsun", "coche_datsun", "#c9b27a", 9, 120.0, 4.7, ANGULO + 180)):
        movil(nombre, [COCHES[modelo].malla(k, lin(color) / 1.1, placa if k < 2 else None, C) for k in range(3)], s, t, giro)

    # el taxi granate de techo azulado y luminoso blanco con el número 79 (foto de Tim Welsh, mayo de 1983; z3-033)
    mo = COCHES["coche_monaco"]
    t79 = [mo.malla(k, lin("#8c2432") / 1.1, 2 if k < 2 else None, C, techo=lin("#6f95a0"), polvo=0.2) for k in range(3)]
    zt = float(mo.niv[0][0].reshape(-1, 3)[:, 2].max())
    for k in (0, 1):
        t79[k].caja("vehiculos_pintura", -0.22, 0.02, -0.27, 0.27, zt - 0.02, zt + 0.14, "#eeece4", 0.03)
        u0, v0, u1, v1 = C["piloto79"]
        for x, d in ((0.022, 1), (-0.222, -1)):
            q = [(x, -0.25 * d, zt + 0.01), (x, 0.25 * d, zt + 0.01), (x, 0.25 * d, zt + 0.13), (x, -0.25 * d, zt + 0.13)]
            t79[k].quad("vehiculos_letras", q, "#ffffff", uv=[[u0, v1], [u1, v1], [u1, v0], [u0, v0]])
    movil("movil_taxi_79", t79, 500.0, -4.7, ANGULO)

    for r in mats:
        assert r.startswith("vehiculos_")
    datos = {"mallas": mallas, "instancias": inst, "moviles": moviles, "objetos": objetos}
    tmp = AQUI / "instancias.tmp"
    tmp.write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, AQUI / "instancias.json")
    (trabajo / "puestos.json").write_text(json.dumps(fichas, separators=(",", ":")), encoding="utf-8")
    (trabajo / "tris.json").write_text(json.dumps(tris), encoding="utf-8")
    trafico()
    for f in AQUI.glob("*.glb"):                             # mallas de versiones anteriores
        if f.stem.split("_lod")[0] not in mallas:
            f.unlink()
    total = [sum(v[k] for v in tris.values()) for k in range(3)]
    print("aparcados", len(fichas), "| mallas", len(mallas), "| triángulos por nivel", total)
    print("tranvías", {n: v for n, v in tris.items() if n.startswith("tranvia")})


# ---------------------------------------------------------------- tráfico
def trafico():
    def recorrido(puntos_st):
        s, t = np.array(puntos_st, float).T
        x, y = geo.de_calle(s, t)
        z = np.atleast_1d(cota.cota_calzada(x, y))
        return [[round(float(a), 2), round(float(b), 2), round(float(c), 3)] for a, b, c in zip(x, y, z)]

    cruces = [0.0, 146.5, 293.3, 440.6, 581.5, 717.0]
    out = {"version": 1, "nota": "p: puntos sobre el raíl o el carril [x, y, z]; s de paradas y campana, en metros recorridos desde el primer punto.", "tranvias": [], "coches": []}
    s0, s1 = -40.0, 760.0
    for malla, sentido, t, ini in (("tranvia_57", 1, -1.55, 150.0), ("tranvia_60", -1, 1.55, 520.0)):
        ss = np.arange(s0, s1 + 0.1, 2.0)[::sentido]
        a_lo_largo = lambda s: round(float(abs(s - ss[0])), 1)
        out["tranvias"].append({"malla": malla, "linea": "California", "sentido": "este" if sentido > 0 else "oeste", "vel_max": 4.17, "s_inicio": a_lo_largo(ini),
                                "p": recorrido([(s, t) for s in ss]), "paradas": [{"s": a_lo_largo(c - sentido * 11), "t": 14} for c in cruces[::sentido]],
                                "campana": [a_lo_largo(c - sentido * 16) for c in cruces[::sentido]]})
    out["tranvias"][1]["sustituye_al_arrancar"] = "nada; tranvia_49_parado está en s = 305 sobre esta vía: quitarlo o moverlo cuando circulen"
    for malla, s, sentido, ini, linea in (("tranvia_powell_11", 294.8, 1, -25.0, "Powell-Mason"), ("tranvia_powell_506", 291.6, -1, 30.0, "Powell-Hyde")):
        tt = np.arange(-70, 70.1, 2.0)[::sentido]
        out["tranvias"].append({"malla": malla, "linea": linea, "sentido": "norte" if sentido > 0 else "sur", "vel_max": 4.17, "s_inicio": round(float(abs(ini - tt[0])), 1),
                                "p": recorrido([(s, t) for t in tt]), "paradas": [{"s": round(float(abs(-sentido * 13 - tt[0])), 1), "t": 16}], "campana": [round(float(abs(-sentido * 17 - tt[0])), 1)]})
    for malla, sentido, t, ini, v in (("movil_examiner", 1, -4.7, 265.0, 8.0), ("movil_taxi", -1, 4.6, 595.0, 9.0), ("movil_ranchera", -1, 4.9, 80.0, 8.5), ("movil_camioneta", -1, 4.6, 390.0, 8.5), ("movil_taxi_79", 1, -4.7, 500.0, 8.0)):
        ss = np.arange(s0, s1 + 0.1, 4.0)[::sentido]
        out["coches"].append({"malla": malla, "vel_max": v, "s_inicio": round(float(abs(ini - ss[0])), 1), "p": recorrido([(s, t) for s in ss])})
    (RAIZ / "datos/trafico.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
