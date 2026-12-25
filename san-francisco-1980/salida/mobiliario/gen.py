"""Genera todo: texturas, mallas con sus tres niveles e instancias.json. python -X utf8 gen.py [--sin-texturas]"""
import json
import math
import os
import subprocess
import sys
from functools import partial
from pathlib import Path

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "tools"))
if "--sin-texturas" not in sys.argv:
    for _f in ("tex.py", "tex2.py"):
        subprocess.run([sys.executable, "-X", "utf8", str(AQUI / _f)], check=True)

import numpy as np
import geo
import objetos as ob
import extra as ex
from lib import Malla

CRUCES = {"TAYLOR": 0, "MASON": 146.5, "POWELL": 293.3, "STOCKTON": 440.6, "GRANT": 581.5, "KEARNY": 717.0}
NUM_CAL = {"TAYLOR": "1100", "MASON": "1000", "POWELL": "900", "STOCKTON": "700", "GRANT": "600", "KEARNY": "500"}
NUM_CRUCE = {"TAYLOR": "1000", "MASON": "800", "POWELL": "800", "STOCKTON": "600", "GRANT": "600", "KEARNY": "500"}

try:
    import cota
    _f = next(getattr(cota, n) for n in ("cota", "z", "altura", "suelo") if callable(getattr(cota, n, None)))
    float(_f(*geo.de_calle(10, 9.8)))
    suelo = lambda x, y: float(_f(x, y))
    FUENTE_COTA = "tools/cota.py"
except Exception as e:
    _t = geo.terreno()
    suelo = lambda x, y: float(_t(x, y)) + 0.15
    FUENTE_COTA = "geo.terreno() + 0,15 (sin tools/cota.py)"

ang_u = math.degrees(math.atan2(geo.eje_california()[1][1], geo.eje_california()[1][0]))
datos = json.loads((RAIZ / "datos" / "objetos.json").read_text(encoding="utf-8"))
lista = datos if isinstance(datos, list) else datos["objetos"]
mios = [o for o in lista if o.get("pieza") == "mobiliario" and not o["id"].startswith("RV-mob")]
inst = {}        # malla -> [[x, y, z, giro, escala]]
puestos = {}     # id -> malla
sin_poner = {}   # id -> motivo


with np.load(cota.FICHERO) as _f2:
    CALZ, X0, Y1, PASO = _f2["calzada"], float(_f2["x0"]), float(_f2["y1"]), float(_f2["paso"])


def en_calzada(s, t):
    x, y = geo.de_calle(s, t)
    return bool(CALZ[int((Y1 - float(y)) / PASO), int((float(x) - X0) / PASO)])


def bordillo(s, lado):
    """t del canto de la acera de California (lado +1 norte, -1 sur)."""
    for u in np.arange(6.0, 15.0, 0.05):
        if not en_calzada(s, lado * u):
            return float(lado * u)
    return 9.2 * lado


def a_la_acera(s, t, margen=0.35):
    """Si el punto cae en la calzada (o a menos de 15 cm del canto), lo lleva a la acera más próxima."""
    cerca = [(0.15 * math.cos(a), 0.15 * math.sin(a)) for a in np.arange(0, 6.28, 0.785)]
    libre = lambda a, b: not en_calzada(a, b) and not any(en_calzada(a + p, b + q) for p, q in cerca)
    if libre(s, t):
        return s, t
    for r in np.arange(0.1, 6.0, 0.1):
        for a in np.arange(0, 2 * math.pi, math.pi / 16):
            a_, b_ = s + r * math.cos(a), t + r * math.sin(a)
            if libre(a_, b_) and libre(a_ + (margen - 0.15) * math.cos(a), b_ + (margen - 0.15) * math.sin(a)):
                return float(a_), float(b_)
    return s, t


final = {}   # id -> (s, t) donde ha quedado de verdad


def pon(oid, malla, s, t, giro_rel, escala=1.0, dz=0.0, z=None, libre=False):
    """giro_rel: grados respecto al eje de la calle (0 = hacia el este, 90 = hacia la acera norte)."""
    if oid and z is None and not libre and not oid.startswith("PS-") and oid not in EN_SU_SITIO:
        s, t = a_la_acera(s, t)
    if oid:
        final[oid] = (s, t)
    x, y = map(float, geo.de_calle(s, t))
    zz = suelo(x, y) if z is None else z
    medio = {"periodico_chronicle": .24, "periodico_examiner": .24, "maceton": .34, "buzon": .28, "papelera": .25, "hidrante": .17}.get(malla)
    if z is None and medio:  # en cuesta, el canto más bajo de la base toca el suelo
        esq = [(x + a, y + b) for a in (-medio, medio) for b in (-medio, medio)]
        zz = min([suelo(a, b) for a, b in esq if not en_calzada(*map(float, geo.a_calle(a, b)))] or [zz]) + 0.01
    inst.setdefault(malla, []).append([round(x, 3), round(y, 3), round(zz + dz, 3), round((ang_u + giro_rel) % 360, 2), escala])
    if oid:
        puestos[oid] = malla


def cruce(s):
    return min(CRUCES, key=lambda c: abs(CRUCES[c] - s))


def hacia_calzada(t):
    return -90 if t > 0 else 90


# ---- cambios de la vuelta de arreglo del 24/12 (fotos en NOTAS.md)
MOVER = {"CA-FAR-001": (237.0, 10.2), "CA-FAR-003": (256.0, -9.8), "CA-FAR-025": (567.0, 8.8), "IG-SM129": (586.3, 11.7),
         "CA-SEM-021": (708.6, 9.0), "CA-SEM-023": (708.7, -9.8), "CA-SEN-006": (225.0, 9.7), "CA-SEN-005": (234.0, 10.4),
         "CA-FAR-004": (302.0, 10.0), "CA-FAR-022": (450.5, 8.9), "CA-FAR-005": (285.0, 9.8), "CA-PQM-052": (461.3, -9.75), "CA-BUZ-002": (279.4, 10.0),
         "SG-032": (577.15, -11.2), "SG-039": (577.3, -13.0),
         "SG-031": (576.2, 10.4), "SG-038": (577.1, 9.4), "CA-PER-005": (575.1, 11.4), "CA-PER-006": (574.4, 11.4), "CA-BUZ-003": (586.1, -14.6), "SA-030": (63.0, -9.8)}
EN_SU_SITIO = {"SG-032", "SG-039"}  # la esquina SO de Grant no tiene acera junto a California: van en la de Grant
# id -> malla compuesta que lo sustituye
FUNDIDOS = {"SG-040": "esq_grant_ne", "SG-041": "esq_grant_se", "CA-PLA-010": "esq_grant_se", "CA-SEM-005": "esq_mason",
            "CA-FAR-013": "esq_mason", "CA-PLA-003": "esq_mason", "CA-SEN-005": "senales_norte", "CA-SEN-006": "senales_norte"}
QUITAR = {"CA-FAR-026": "z3-028: en la vista de 1982 desde Grant no está; la del sur va en s 540"}
for i in ("CA-PQM-033", "CA-PQM-032", "CA-PQM-072", "CA-PQM-030", "CA-PQM-011"):
    QUITAR[i] = "z2-013: en la HAER de 1981 no hay parquímetros de s 215 a 285 en la acera norte"
for o in mios:
    if o["id"] in MOVER:
        o["s"], o["t"] = MOVER[o["id"]]
    if o["id"] in FUNDIDOS:
        puestos[o["id"]] = FUNDIDOS[o["id"]]
    if o["id"] in QUITAR:
        sin_poner[o["id"]] = QUITAR[o["id"]]
mios_todos, mios = mios, [o for o in mios if o["id"] not in FUNDIDOS and o["id"] not in QUITAR]

# ---- semáforos primero: las placas y señales se montan en su poste
postes = []  # (s, t)
# PS-022 se separa 0,7 m de la garita (su baranda se lo tragaba) y lleva semáforo, caja y placa POWELL como en la foto de 1981
for o in mios:
    if o["id"] == "PS-022":
        o["s"], o["t"] = 299.6, -9.2
        postes.append((299.6, -9.2))
        pon(None, "adorno_powell", 299.6, -9.2, 180)
for o in mios:
    if o["tipo"] != "semaforo" or o["id"] == "PS-021":
        continue
    s, t = o["s"], o["t"]
    c = cruce(s)
    sx = 1 if s > CRUCES[c] else -1
    sy = 1 if t > 0 else -1
    giro = {(1, 1): 180, (-1, 1): 270, (-1, -1): 0, (1, -1): 90}[(sx, sy)]
    # NE y SO: la cabeza A es la de California (verde); NO y SE: la A es la de la transversal (roja)
    var = "a" if sx == sy else "b"
    alto = "_alto" if o.get("alto_m", 4.2) >= 5.5 else ""
    pon(o["id"], f"semaforo{alto}_{var}", s, t, giro)
    postes.append(final[o["id"]])


def poste_cercano(s, t, d=3.0):
    if not postes:
        return None
    p = min(postes, key=lambda q: math.hypot(q[0] - s, q[1] - t))
    return p if math.hypot(p[0] - s, p[1] - t) <= d else None


# ---- placas de calle
def malla_placa(nombre, calles, poste):
    if nombre not in ob.MODELOS:
        ob.modelo(nombre, "caja" if poste else "ninguna", dist=160)(partial(ob.placas, calles=calles, poste=poste))
    return nombre


usados_placa = set()
for o in mios:
    if o["tipo"] != "senal" or "placa de calle" not in o["nombre"].lower():
        continue
    s, t = o["s"], o["t"]
    c = cruce(s)
    if "/" in o["nombre"]:
        calles = [("CALIFORNIA", NUM_CAL[c]), (c, NUM_CRUCE[c])]
    else:
        en_cal = " CALIFORNIA " in o["nombre"]
        calles = [("CALIFORNIA", NUM_CAL[c])] if en_cal else [(c, NUM_CRUCE[c])]
    p = poste_cercano(s, t)
    st = p or (s, t)
    clave = (round(st[0]), round(st[1]))
    z_extra = 0.62 if clave in usados_placa else 0.0  # segundo juego en el mismo poste, más arriba
    usados_placa.add(clave)
    nom = "placa_" + "_".join(x[0].lower() for x in calles) + ("" if p else "_poste")
    pon(o["id"], malla_placa(nom, calles, p is None), st[0], st[1], 0 if len(calles) == 1 and calles[0][0] == "CALIFORNIA" else 0, dz=z_extra)
    # la placa de la transversal va paralela al eje n: la malla de una sola calle transversal gira 90
    if len(calles) == 1 and calles[0][0] != "CALIFORNIA":
        inst[nom][-1][3] = round((ang_u + 90) % 360, 2)

# ---- resto
PQ = []
for o in mios:
    i, tipo, s, t, nom = o["id"], o["tipo"], o["s"], o["t"], o["nombre"]
    if i in puestos:
        continue
    d = o.get("descripcion", "")
    if tipo == "farola":
        if "dragon" in nom.lower() or "dragón" in nom.lower():
            pon(i, "farola_dragon", s, t, hacia_calzada(t) if abs(t) < 12 else 180, round(min(o.get("alto_m", 6.5), 6.5) / 6.54, 3))
        elif "Farol negro" in nom:
            pon(i, "farol_negro", s, t, 0)
        elif i == "PS-022":
            pon(i, "farola_plana_larga", s, t, hacia_calzada(t))
        elif i in ("PS-027", "PS-030"):
            pon(i, "farola_plana_gris", s, t, 180 if i == "PS-027" else hacia_calzada(t))
        elif i == "IG-TY056":
            pon(i, "farola_cobra_gris", s, t, 180)  # brazo sobre la calzada de Taylor
        elif i == "CA-FAR-001":
            pon(i, "farola_plana_fairmont", s, t, hacia_calzada(t))
        elif i == "SG-037":
            pon(i, "farola_cobra_gris", s, t, hacia_calzada(t))
        elif "cobra" in d:
            pon(i, "farola_cobra_gris", s, t, hacia_calzada(t))  # galvanizado claro (z3-006, Tim Welsh)
        else:
            pon(i, "farola_plana", s, t, hacia_calzada(t))
    elif tipo == "semaforo":  # PS-021, adosado al paño noroeste de la garita
        g = next(q for q in mios if q["id"] == "PS-019")
        a = math.radians(135)
        ap = 1.08 * math.cos(math.radians(22.5))
        xg, yg = map(float, geo.de_calle(g["s"], g["t"]))
        pon(i, "semaforo_garita", g["s"] + (ap - 0.04) * math.cos(a), g["t"] + (ap - 0.04) * math.sin(a), 135, z=suelo(xg, yg))
    elif tipo == "garita":
        pon(i, "garita", s, t, 0)
    elif tipo == "senal":
        low = nom.lower()
        p = poste_cercano(s, t, 2.5)
        if i in ("CA-SEN-001", "CA-SEN-002"):
            # mira al tráfico de California que llega al cruce
            g = 180 if t < 0 else 0
            if p:
                pon(i, "senal_no_izq", p[0] + (0.02 if g == 0 else -0.02), p[1], g, dz=0.55)
            else:
                pon(i, "senal_no_izq_poste", s, t, g)
        elif i == "PS-026":
            pon(i, "senal_no_izq_texto", s, t, 270)
        elif i == "CA-SEN-003":
            pon(i, "senal_park_here", s, t, 180)
        elif "peatones" in low:
            pon(i, "senal_peaton", s, t, 180 if t < 0 else 0)
        elif i == "CA-SEN-005":
            pon(i, "senal_aparcar", s, t, 180 if t < 0 else 0)
        elif i == "CA-SEN-006":
            pon(i, "bolardo", s, t, 0)
        elif i == "IG-TY058":
            pon(i, "senal_dos_horas", s, t, 180)
        elif i == "SG-044":
            pon(i, "senal_aparcar", s, t, 180 if t < 0 else 0)
        else:
            sin_poner[i] = "señal sin modelo: " + nom
    elif tipo == "parquimetro":
        if any(math.hypot(s - a, t - b) < 0.6 for a, b in PQ):
            sin_poner[i] = "coincide con otro parquímetro en el mismo punto del inventario"
            continue
        PQ.append((s, t))
        if abs(t) < 12:
            t = bordillo(s, 1 if t > 0 else -1) + (0.45 if t > 0 else -0.45)
        # la esfera (frente +x) mira a la acera; Pine igual
        acera = 90 if t > -20 and t > 0 else -90 if t > -20 else 90
        if t < -20:
            acera = -90 if t < -97 else 90
        k = len(PQ)
        pon(i, "parquimetro", s, t, acera + ((k * 37) % 7 - 3))  # todos grises (z3-019)
    elif tipo == "hidrante":
        pon(i, "hidrante", s, t, hacia_calzada(t), 1.0 if o.get("alto_m", 0.8) >= 0.8 else 0.93)
    elif tipo == "buzon":
        pon(i, "buzon", s, t, -hacia_calzada(t))
    elif tipo == "quiosco":
        pon(i, "periodico_examiner" if i.endswith(("3", "6")) else "periodico_chronicle", s, t, -hacia_calzada(t))
    elif tipo == "otro":
        pon(i, "alarma_casita", s, t, hacia_calzada(t))
    elif tipo == "papelera":
        pon(i, "papelera", s, t, 0, z=30.0 if i in ("PZ-100", "PZ-101") else None)  # las de la plaza, sobre su losa
    elif tipo == "parada":
        pon(i, "senal_parada", s, t, 180 if t < 0 else 0)
    elif tipo == "sirena":
        pon(i, "poste_bocinas", s, t, 90)  # caja a la acera sur, lejos de la calzada
        inst["poste_bocinas"][-1][3] = round((ang_u - 90) % 360, 2)
    else:
        sin_poner[i] = "tipo sin modelo: " + tipo

# tejadillo sobre los expendedores de Powell
a = [o for o in mios if o["id"] in ("CA-PER-002", "CA-PER-003")]
if len(a) == 2:
    s = sum(o["s"] for o in a) / 2
    pon(None, "periodico_cubierta", s, a[0]["t"], 90)

exec(compile((AQUI / "colocar_extra.py").read_text(encoding="utf-8"), "colocar_extra.py", "exec"))

# ---- mallas
info, tris = {}, {}
for nombre, meta in ob.MODELOS.items():
    if nombre not in inst and nombre != "poste_sirena_stl10":
        continue
    tris[nombre] = []
    for L in range(3):
        m = Malla()
        if nombre.startswith("placa_") or nombre in ("semaforo_garita", "garita_detalles"):
            m.sucio = False
        meta["f"](m, L)
        m.glb(AQUI / (nombre + ("" if L == 0 else f"_lod{L}") + ".glb"))
        tris[nombre].append(m.triangulos())
    info[nombre] = {"lods": 3, **{k: meta[k] for k in ("colision", "sombra", "distancia_max", "pantallas")}}
tmp = AQUI / "instancias.tmp"
tmp.write_text(json.dumps({"mallas": info, "instancias": inst}, ensure_ascii=False, indent=1), encoding="utf-8")
os.replace(tmp, AQUI / "instancias.json")
(AQUI / "resumen.json").write_text(json.dumps({"cota": FUENTE_COTA, "triangulos": tris, "puestos": puestos, "sin_poner": sin_poner, "partes": PARTES}, ensure_ascii=False, indent=1), encoding="utf-8")
print("cota:", FUENTE_COTA)
for k, v in tris.items():
    print(f"  {k:28s} {v}  x{len(inst.get(k, []))}")
print("objetos", len(mios_todos), "puestos", len(puestos), "sin poner", len(sin_poner), sorted(sin_poner))
print("tri lod0 total instanciado", sum(tris[k][0] * len(v) for k, v in inst.items()))
