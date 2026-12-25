"""Pieza «edificios».   python -X utf8 salida/edificios/gen.py
Antes: tex.py y bajar_altos.py. Después: blender.exe -b -t 2 -P salida/edificios/render.py
Escribe los .glb (LOD0, 1 y 2), instancias.json y materiales.json."""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import base  # noqa: E402
import fachadas  # noqa: E402
import fondo  # noqa: E402
import met as museo  # noqa: E402
import monumentos  # noqa: E402
from base import AQUI, AZOTEA, LOD, M, geo, glb, limpia, malla, plano, rect, uv_de, xy  # noqa: E402

T0 = time.time()
TERR = geo.Terreno()
U_MAX, V_MAX = 1075.0, 465.0        # el parque en coordenadas de obra
CELDA = 180.0

# ------------------------------------------------------------------ catastro
PLUTO = {p["bbl"].split(".")[0]: p for p in json.loads((geo.DL / "pluto.json").read_text(encoding="utf-8"))}


class Ed:
    def __init__(self, props, poli):
        self.id = props["doitt_id"]
        p = limpia(poli, 0.45)
        self.p = p
        self.c = p.mean(0)
        u, v = uv_de(p)
        self.caja = (float(u.min()), float(u.max()), float(v.min()), float(v.max()))
        self.h = float(props.get("height_roof") or 0) * 0.3048
        self.anio = int(props.get("construction_year") or 1920)
        pl = PLUTO.get(props.get("mappluto_bbl") or "", {})
        self.pisos = int(float(pl.get("numfloors") or 0)) or max(1, int(self.h / 3.4))
        self.clase = pl.get("bldgclass") or "D"
        self.zs = float(np.median(TERR(p[:, 0], p[:, 1])))
        self.sustituido = False


EDS = []
for props, g in geo.capa("edificios"):
    anillo = geo.anillos(g)[0][0]
    e = Ed(props, anillo)
    if len(e.p) < 3 or e.h < 3 or abs(base.area2(e.p)) < 40:
        continue
    EDS.append(e)
PORID = {e.id: e for e in EDS}

# derribado o levantado después de 1981
for e in EDS:
    if e.anio > 1981 and e.id != "120474":
        uc, vc = uv_de(e.c)
        e.sustituido = True
        r = base.azar(e.id)
        e.h = float(r.uniform(12, 24))
        e.pisos = int(e.h / 3.3)
        e.anio = 1915


def dentro_parque(e):
    u, v = uv_de(e.c)
    return abs(u) < U_MAX - 8 and abs(v) < V_MAX - 8


def distancia_parque(e):
    u0, u1, v0, v1 = e.caja
    du = max(u0 - U_MAX, -U_MAX - u1, 0)
    dv = max(v0 - V_MAX, -V_MAX - v1, 0)
    return float(np.hypot(du, dv))


# índice para medianeras
REJ = {}
for e in EDS:
    lo, hi = e.p.min(0), e.p.max(0)
    for i in range(int(lo[0] // 40), int(hi[0] // 40) + 1):
        for j in range(int(lo[1] // 40), int(hi[1] // 40) + 1):
            REJ.setdefault((i, j), []).append(e)


def dentro(p, x, y):
    r = False
    j = len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]:
            r = not r
        j = i
    return r


def vecino(x, y, yo):
    for o in REJ.get((int(x // 40), int(y // 40)), ()):
        # los solares que se modelan a mano no cuentan como vecinos (si no, sus propias paredes desaparecen)
        if o.id in ("120474", "996565", "950631", "92836", "1022883"):
            continue
        if o.id != yo and dentro(o.p, x, y):
            return o.zs + o.h
    return None


fachadas.VECINO[0] = vecino

# ------------------------------------------------------------------ monumentos: qué solar es cada uno
MON = {}
USADOS = set()
for nombre, lat, lon, fun, lado, rotulo in monumentos.MONUMENTOS:
    x, y = geo.a_local(lon, lat)
    x, y = float(x), float(y)
    cand = [e for e in EDS if dentro(e.p, x, y)]
    if not cand:
        cand = sorted((e for e in EDS if e.h > 25), key=lambda e: np.linalg.norm(e.c - (x, y)))[:1]
    e = max(cand, key=lambda e: e.h)
    if e.id in USADOS:
        print("AVISO solar repetido", nombre)
        continue
    USADOS.add(e.id)
    MON[nombre] = (e, fun, lado, rotulo)
MET_ID = "120474"
AMNH_ID = "996565"
GM_ID, SOLOW_ID = "385142", "848000"

# Coliseum y los solares que hoy ocupan sus sucesores
COLISEUM = PORID.get("950631")


def frente_de(e):
    """Vector hacia el parque."""
    u, v = uv_de(e.c)
    fu = -np.sign(u) if abs(u) > U_MAX else 0.0
    fv = -np.sign(v) if abs(v) > V_MAX else 0.0
    f = xy(fu, fv)
    n = np.linalg.norm(f)
    return f / n if n else xy(1, 0)


def contexto(e, cerca):
    return {"zs": e.zs, "rng": base.azar(e.id), "frente": frente_de(e), "cerca": cerca, "yo": e.id}


def lado_de(e):
    u, v = uv_de(e.c)
    if u < -U_MAX:
        return "S"
    return "O" if v < 0 else "Q"


def corriente(e, cerca):
    ctx = contexto(e, cerca)
    rng = ctx["rng"]
    lado = lado_de(e)
    est = fachadas.estilo_para(rng, e.anio, e.pisos, e.h, lado == "Q", e.clase)
    top = e.zs + e.h
    z0 = e.zs - 1.2
    alto = e.h > 45 and e.anio < 1946
    if alto:                                     # retranqueos de entreguerras
        h1 = e.zs + e.h * float(rng.uniform(0.72, 0.84))
        fachadas.bloque(e.p, z0, h1, est, ctx, planta_baja=True)
        p = base.encoge(e.p, 3.0)
        if abs(base.area2(p)) < 0.4 * abs(base.area2(e.p)) or base.area2(p) <= 0:
            p = e.p * 0.82 + e.c * 0.18
        fachadas.bloque(p, h1, top, est, ctx)
        fachadas.azotea_cosas(p, top, est, rng, n_dep=1 + int(rng.random() < 0.4), casetones=1)
    else:
        fachadas.bloque(e.p, z0, top, est, ctx, planta_baja=e.h > 9)
        if e.h > 17 and abs(base.area2(e.p)) > 140:
            fachadas.azotea_cosas(e.p, top, est, rng, n_dep=int(rng.random() < (0.75 if e.anio < 1950 else 0.25)), casetones=1)
    if cerca and LOD[0] == 0 and e.h > 18 and distancia_parque(e) < 40:
        mejor = None
        for a, b in fachadas.bordes(e.p):
            mu = base.Muro(a, b)
            if mu.L > 9 and mu.n[:2] @ ctx["frente"] > 0.8 and (mejor is None or mu.L > mejor.L):
                mejor = mu
        if mejor is not None and rng.random() < 0.8:
            col = [(46, 70, 52), (96, 30, 30), (34, 42, 74), (40, 40, 40)][rng.integers(4)]
            fachadas.toldo(mejor, mejor.L / 2, e.zs, color=col)


def gm(e):
    """General Motors (1968): pilares verticales de mármol blanco y franjas de vidrio oscuro, sin interrupción."""
    ctx = contexto(e, False)
    u0, u1, v0, v1 = e.caja
    zs = e.zs
    marmol = fachadas.P_(base.PIEDRA, (232, 228, 216))
    p = rect(u0, u1, v0 + 6, v1 - 6)
    for a, b in fachadas.bordes(p):
        mu = base.Muro(a, b)
        n = max(2, int(mu.L / 3.1))
        paso = mu.L / n
        for i in range(n if LOD[0] < 2 else 0):
            x0 = i * paso
            z = zs + 7
            while z < zs + 204:
                zb = min(zs + 204, z + 3.9)
                base.quad("ed_ventana", [mu.P(x0 + 0.6, z, 0), mu.P(x0 + paso - 0.6, z, 0), mu.P(x0 + paso - 0.6, zb, 0), mu.P(x0 + 0.6, zb, 0)],
                          base.uv_ven(4, i % 8))
                z = zb
            mu.caja(x0 - 0.6, x0 + 0.6, zs - 1, zs + 210, -0.25, 0.45, marmol, caras="flr")
        if LOD[0] == 2:
            mu.pano(base.LISO, 0, mu.L, zs - 1, zs + 210, fachadas.T(base.LISO, (180, 178, 174)), zref=zs)
        mu.pz(base.PIEDRA, 0, mu.L, zs + 204, zs + 210, marmol, d=0.05)
        mu.pz(base.PIEDRA, 0, mu.L, zs - 1, zs + 7, marmol, d=0.02)
    plano(p, zs + 210, AZOTEA, fachadas.P_(AZOTEA, (90, 88, 84)))


def solow(e):
    """Solow (1974): laterales de travertino y frente negro que se abre en curva al pie."""
    u0, u1, v0, v1 = e.caja
    zs = e.zs
    trav = fachadas.P_(base.PIEDRA, (206, 196, 176))
    perfil = [(0, 11.0), (8, 7.6), (18, 4.8), (30, 2.6), (44, 1.0), (60, 0.0), (205, 0.0)]
    uc = (u0 + u1) / 2
    medio = 15.0
    va, vb = v0 + 3, v1 - 3
    for lado in (-1, 1):
        for (h0, d0), (h1, d1) in zip(perfil, perfil[1:]):
            tramos = max(1, int((h1 - h0) / 3.7))
            for k in range(tramos):
                za, zb = zs + h0 + (h1 - h0) * k / tramos, zs + h0 + (h1 - h0) * (k + 1) / tramos
                da, db = d0 + (d1 - d0) * k / tramos, d0 + (d1 - d0) * (k + 1) / tramos
                nv = 24 if LOD[0] < 2 else 1
                for j in range(nv):
                    a, b = va + (vb - va) * j / nv, va + (vb - va) * (j + 1) / nv
                    q = [(*xy(uc + lado * (medio + da), a), za), (*xy(uc + lado * (medio + da), b), za), (*xy(uc + lado * (medio + db), b), zb),
                         (*xy(uc + lado * (medio + db), a), zb)]
                    n = np.append(base.EU * lado, 0.1)
                    base.quad("ed_ventana", [np.array(x) for x in q], base.uv_ven(5, j % 8), n=n)
                for v in (va, vb):      # canto de travertino
                    s = -1 if v == va else 1
                    q = [(*xy(uc, v), za), (*xy(uc + lado * (medio + da), v), za), (*xy(uc + lado * (medio + db), v), zb), (*xy(uc, v), zb)]
                    base.quad("ed_piezas", [np.array(x) for x in q], [(0, base.v_pz(0, 0)), (1, base.v_pz(0, 0)), (1, base.v_pz(0, 1)), (0, base.v_pz(0, 1))],
                              trav, n=np.append(base.EV * s, 0))
    for a, b in fachadas.bordes(rect(uc - medio - 0.2, uc + medio + 0.2, va - 0.2, vb + 0.2)):
        mu = base.Muro(a, b)
        mu.pz(base.PIEDRA, 0, mu.L, zs + 196, zs + 206, trav, d=0.05)
        mu.caja(-0.3, 1.6, zs + 40, zs + 206, -0.1, 0.35, trav, caras="flr")
    plano(rect(uc - medio, uc + medio, va, vb), zs + 205, AZOTEA, fachadas.P_(AZOTEA, (60, 60, 60)))


# ------------------------------------------------------------------ reparto en mallas
def celda(c):
    return int(np.floor(c[0] / CELDA)), int(np.floor(c[1] / CELDA))


ORIGEN = {}
TAREAS = {}


def tarea(nombre, origen, f):
    ORIGEN[nombre] = origen
    TAREAS.setdefault(nombre, []).append(f)


n_cerca = n_medio = n_lejos = 0
cubiertos = {}
for e in EDS:
    d = distancia_parque(e)
    if e.id in (MET_ID,) or (e.id != AMNH_ID and dentro_parque(e)):
        continue
    cubiertos.setdefault((int(e.c[0] // 100), int(e.c[1] // 100)), []).append(e.c)
    nombre_mon = next((n for n, m in MON.items() if m[0].id == e.id), None)
    if nombre_mon or e.id in (AMNH_ID, GM_ID, SOLOW_ID) or e is COLISEUM:
        continue
    i, j = celda(e.c)
    origen = ((i + 0.5) * CELDA, (j + 0.5) * CELDA, 0.0)
    if d < 45:
        tarea(f"ed_frente_{i}_{j}", origen, lambda e=e: corriente(e, True))
        n_cerca += 1
    elif d < 150 or (d < 330 and e.h > 24):
        tarea(f"ed_fila_{i}_{j}", origen, lambda e=e: corriente(e, False))
        n_medio += 1
    else:
        s = fondo.sector_de(e.c)
        tarea(f"ed_barrio_{s}", (0.0, 0.0, 0.0), lambda e=e: fondo.prisma(limpia(e.p, 1.5), e.zs - 1.5, e.zs + e.h, fachadas.estilo_para(
            base.azar(e.id), e.anio, e.pisos, e.h, False, e.clase).lejos, desfase=float(e.c[0]) % 48))
        n_lejos += 1


def monumento(nombre):
    e, fun, lado, rotulo = MON[nombre]
    ctx = contexto(e, True)
    ctx["frente"] = xy(*{"S": (1, 0), "O": (0, 1), "Q": (0, -1)}[lado])
    if nombre == "century":                      # el solar del Century ocupa la manzana entera
        caja = (-829.0, -763.0, -505.0, -440.0)
    else:
        caja = e.caja
    f = monumentos.F(caja, lado, ctx)
    fun(f)
    if rotulo is not None and LOD[0] == 0:
        mu = f.frente(0.0)
        fachadas.toldo(mu, mu.L * 0.5, e.zs, rotulo, largo=4.5, color=[(26, 46, 34), (34, 30, 56), (70, 22, 22), (26, 46, 34)][rotulo % 4])


for n, (e, fun, lado, rot) in MON.items():
    tarea(f"ed_mon_{n}", (float(e.c[0]), float(e.c[1]), 0.0), lambda n=n: monumento(n))

# Gulf+Western, Coliseum y el solar del Mayflower (15 CPW hoy)
def especial(nombre, caja, fun, lado):
    zs = float(TERR(*xy((caja[0] + caja[1]) / 2, (caja[2] + caja[3]) / 2))[0])
    c = xy((caja[0] + caja[1]) / 2, (caja[2] + caja[3]) / 2)
    ctx = {"zs": zs, "rng": base.azar(nombre), "frente": xy(*{"S": (1, 0), "O": (0, 1), "Q": (0, -1)}[lado]), "cerca": True, "yo": nombre}
    tarea(f"ed_mon_{nombre}", (float(c[0]), float(c[1]), 0.0), lambda: fun(monumentos.F(caja, lado, ctx)))


gw = PORID.get("92836")
especial("gulfwestern", gw.caja if gw else (-976, -928, -459, -431), monumentos.gulf_western, "O")
especial("coliseum", (-1140.0, -1012.0, -578.0, -440.0), monumentos.coliseum, "O")
especial("mayflower", (-907.0, -846.0, -500.0, -440.0), monumentos.mayflower, "O")
# los dos solares de hoy del 15 CPW y del Coliseum ya no van como edificios corrientes
for clave in list(TAREAS):
    pass
tarea("ed_mon_gm", (float(PORID[GM_ID].c[0]), float(PORID[GM_ID].c[1]), 0.0), lambda: gm(PORID[GM_ID]))
tarea("ed_mon_solow", (float(PORID[SOLOW_ID].c[0]), float(PORID[SOLOW_ID].c[1]), 0.0), lambda: solow(PORID[SOLOW_ID]))
amnh = PORID[AMNH_ID]
especial("historia_natural", (430.0, 620.0, -672.0, -456.0), monumentos.natural_history, "O")
met_c = xy(797, 320)
tarea("ed_mon_met", (float(met_c[0]), float(met_c[1]), 0.0), lambda: museo.met(float(TERR(*xy(797, 420))[0]), base.azar("met")))

# hitos del sur, obras y torres oficiales
for n, f in (("chrysler", fondo.chrysler), ("empire", fondo.empire), ("wtc", fondo.wtc), ("citicorp", fondo.citicorp), ("panam", fondo.panam),
             ("rockefeller", fondo.rockefeller), ("obras", fondo.obras)):
    tarea(f"ed_hito_{n}", (0.0, 0.0, 0.0), f)


def ya_puesto(x, y):
    return abs(x) < 1390 and abs(y) < 1390


llenos = {}
for sector, p, z, h, fila, i in fondo.torres(ya_puesto):
    c = p.mean(0)
    llenos.setdefault((int(c[0] // 100), int(c[1] // 100)), []).append(c)

    def torre(p=p, z=z, h=h, fila=fila, i=i):
        if h > 90:
            r = base.azar(i)
            fondo.prisma(p, z - 2, z + h * 0.86, fila)
            fondo.prisma(p * 0.8 + p.mean(0) * 0.2, z + h * 0.86, z + h, fila)
        else:
            fondo.prisma(p, z - 2, z + h, fila)

    tarea(f"ed_torres_{sector}", (0.0, 0.0, 0.0), torre)
for h in fondo.HITOS:
    c = np.array(fondo.q(h[0], h[1]))
    llenos.setdefault((int(c[0] // 100), int(c[1] // 100)), []).append(c)
for sector, p, z, h, fila, i in fondo.manzanas(ya_puesto, llenos):
    tarea(f"ed_manzanas_{sector}", (0.0, 0.0, 0.0), lambda p=p, z=z, h=h, fila=fila: fondo.prisma(p, z - 2, z + h, fila))
tarea("ed_norte", (0.0, 0.0, 0.0), fondo.norte)
tarea("ed_suelo_fondo", (0.0, 0.0, 0.0), lambda: (
    fondo.rejilla_suelo(-6000, 6000, -6000, 6000, 100.0, lambda u, v: abs(u) < 1500 and abs(v) < 900),
    fondo.rejilla_suelo(-1800, 1800, -1800, 1800, 30.0, lambda u, v: not (abs(u) < 1500 and abs(v) < 900) or (abs(u) < 1110 and abs(v) < 500))))

print("edificios cerca", n_cerca, "segunda fila", n_medio, "barrio", n_lejos, "monumentos", len(MON), f"{time.time() - T0:.0f} s", flush=True)

# ------------------------------------------------------------------ escritura
solo = sys.argv[1:]
inst = {"mallas": {}, "instancias": {}}
totales = [0, 0, 0]
for nombre, fs in TAREAS.items():
    lejano = nombre.startswith(("ed_barrio", "ed_hito", "ed_torres", "ed_manzanas", "ed_norte", "ed_suelo"))
    niveles = 1 if lejano else 3
    origen = ORIGEN[nombre]
    for lod in range(niveles):
        LOD[0] = lod if not lejano else (0 if nombre.startswith(("ed_hito", "ed_norte")) else 1)
        base.MALLAS.clear()
        M.actual = malla(nombre)
        for f in fs:
            f()
        t = glb(AQUI / (f"{nombre}.glb" if lod == 0 else f"{nombre}_lod{lod}.glb"), M.actual, origen)
        totales[lod] += t
        if lod == 0 and t > 90000:
            print("  grande", nombre, t)
    inst["mallas"][nombre] = {"lods": niveles, "colision": "compleja" if nombre.startswith(("ed_frente", "ed_mon")) else "ninguna",
                              "sombra": not nombre.startswith(("ed_manzanas", "ed_suelo", "ed_norte", "ed_torres")), "distancia_max": 0,
                              "pantallas": [1.0, 0.25, 0.08][:niveles]}
    inst["instancias"][nombre] = [[round(float(origen[0]), 2), round(float(origen[1]), 2), round(float(origen[2]), 2), 0.0, 1.0]]

(AQUI / "instancias.json").write_text(json.dumps(inst), encoding="utf-8")
mat = {
    "ed_muro": {"tipo": "opaco", "color": "tex/muro.png", "normal": "tex/muro_n.png", "rugosidad": 0.88, "metal": 0.0, "variacion": 0.12, "color_vertice": True},
    "ed_piezas": {"tipo": "opaco", "color": "tex/piezas.png", "normal": "tex/piezas_n.png", "rugosidad": "tex/piezas_r.png", "metal": 0.0, "color_vertice": True},
    "ed_ventana": {"tipo": "ventana", "color": "tex/ventanas.png", "rugosidad": "tex/ventanas_r.png", "metal": 0.0},
    "ed_lejos": {"tipo": "ventana", "color": "tex/lejos.png", "rugosidad": "tex/lejos_r.png", "metal": 0.0},
    "ed_rotulo": {"tipo": "opaco", "color": "tex/rotulos.png", "rugosidad": 0.6},
    "ed_letrero": {"tipo": "recortado", "color": "tex/letrero.png", "rugosidad": 0.5},
    "ed_arbol": {"tipo": "hoja", "color": "tex/arboles.png", "rugosidad": 0.9, "color_vertice": True, "variacion": 0.25},
    "ed_agua": {"tipo": "agua", "color": [0.03, 0.045, 0.05], "rugosidad": 0.08},
    "ed_suelo": {"tipo": "opaco", "color": "tex/suelo.png", "rugosidad": 0.92, "color_vertice": True},
}
(AQUI / "materiales.json").write_text(json.dumps(mat, indent=1), encoding="utf-8")
print("mallas", len(TAREAS), "triángulos por LOD", totales, f"{time.time() - T0:.0f} s")
