"""Comprobación de la entrega de mobiliario. python -X utf8 comprobar.py"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "tools"))
import geo
import cota

inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
res = json.loads((AQUI / "resumen.json").read_text(encoding="utf-8"))
datos = json.loads((RAIZ / "datos" / "objetos.json").read_text(encoding="utf-8"))
mios = [o for o in (datos if isinstance(datos, list) else datos["objetos"]) if o.get("pieza") == "mobiliario"]
fallos = []


def leer(ruta):
    b = ruta.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    bin_ = b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(bin_, t, a["count"] * k, v["byteOffset"]).reshape(a["count"], k)
    for p in j["meshes"][0]["primitives"]:
        at = p["attributes"]
        yield (j["materials"][p["material"]]["name"], acc(at["POSITION"]), acc(at["NORMAL"]), acc(at["TEXCOORD_0"]), acc(at["COLOR_0"]),
               acc(p["indices"]).reshape(-1, 3))


if res["cota"] != "tools/cota.py":
    fallos.append("generado sin la cota definitiva (suelo_final.npz se estaba escribiendo): repetir gen.py")
faltan = [o["id"] for o in mios if o.get("en_1980") == "si" and o["id"] not in res["puestos"] and not o["id"].startswith("RV-mob")]
if faltan:
    fallos.append(f"objetos en_1980=si sin poner: {faltan}")
tot = [0, 0, 0]
minimos = {}
for malla, meta in inst["mallas"].items():
    for L in range(3):
        f = AQUI / (malla + ("" if not L else f"_lod{L}") + ".glb")
        n_tri = deg = mal = 0
        bajo = []
        for mat, P, N, UV, C, T in leer(f):
            if mat not in mats:
                fallos.append(f"{f.name}: material desconocido {mat}")
            if not (np.isfinite(P).all() and np.isfinite(N).all() and np.isfinite(UV).all()):
                fallos.append(f"{f.name}: valores no finitos")
            if np.abs(UV).max() > 64:
                fallos.append(f"{f.name}: UV disparatadas {np.abs(UV).max():.1f}")
            a, b, c = P[T[:, 0]].astype(float), P[T[:, 1]].astype(float), P[T[:, 2]].astype(float)
            fn = np.cross(b - a, c - a)
            area = np.linalg.norm(fn, axis=1)
            deg += int((area < 1e-9).sum())
            nm = N[T].mean(1)
            d = (fn * nm).sum(1) / np.maximum(area * np.linalg.norm(nm, axis=1), 1e-12)
            mal += int((d < -0.2).sum())
            n_tri += len(T)
            bajo.append(P[:, [0, 2, 1]] * (1, -1, 1))  # a ejes del juego (x, y, z)
        V = np.concatenate(bajo)
        if L == 0:
            minimos[malla] = V
        if deg:
            fallos.append(f"{f.name}: {deg} triángulos degenerados")
        if mal > n_tri * 0.005:
            fallos.append(f"{f.name}: {mal}/{n_tri} triángulos con la normal del revés")
        tot[L] += n_tri * len(inst["instancias"].get(malla, []))
# nada flota: el punto más bajo de cada apoyo no queda más de 3 cm por encima del suelo
colgados = {"adorno_powell", "semaforo_garita", "periodico_cubierta", "garita_detalles", "rombo_750", "placas_farolas", "pegatinas_farola", "hierbas_pie",
            "banco_plaza"}  # el banco va sobre la losa de la plaza (30 m), no sobre el terreno
for malla, lista in inst["instancias"].items():
    if malla in colgados or malla in {p[0] for p in res.get("partes", [])} or (malla.startswith("placa_") and not malla.endswith("_poste")) or malla == "senal_no_izq":
        continue
    V = minimos[malla]
    pie = V[V[:, 2] < V[:, 2].min() + 0.012]
    for x, y, z, g, e in lista:
        c, s = np.cos(np.radians(g)), np.sin(np.radians(g))
        X = x + e * (c * pie[:, 0] - s * pie[:, 1])
        Y = y + e * (s * pie[:, 0] + c * pie[:, 1])
        hueco = float(np.max(z + e * pie[:, 2] - cota.cota(X, Y)))
        centro = z - float(cota.cota(x, y))
        sobre_losa = malla in ("papelera",) and abs(z - 30.0) < 0.01
        hundible = malla.startswith(("periodico_", "maceton", "buzon", "hidrante", "papelera"))  # en cuesta se meten un poco
        if not sobre_losa and (hueco > 0.03 or centro > 0.03 or centro < (-0.15 if hundible else -0.03)):
            fallos.append(f"{malla} en {geo.a_calle(x, y)[0]:.1f},{geo.a_calle(x, y)[1]:.1f}: flota {hueco:.3f} m, apoyo {centro:+.3f} m")


# ---------------------------------------------------------------- que nada pise la calzada, se hunda ni se solape
def huella(malla, x, y, g, e):
    """Caja (s0, s1, t0, t1) de lo que hay a menos de 1,6 m del suelo."""
    V = minimos[malla]
    V = V[V[:, 2] * e < 1.6]
    c, s = np.cos(np.radians(g)), np.sin(np.radians(g))
    S, T = geo.a_calle(x + e * (c * V[:, 0] - s * V[:, 1]), y + e * (s * V[:, 0] + c * V[:, 1]))
    return [float(S.min()), float(S.max()), float(T.min()), float(T.max())]


with np.load(cota.FICHERO) as f:
    CALZ, X0, Y1, PASO = f["calzada"], float(f["x0"]), float(f["y1"]), float(f["paso"])
partes = res.get("partes", [])
compuestas = {p[0] for p in partes}
cajas = [(f"{p[0]}/{p[1]}", p[0], p[5]) for p in partes if p[5]]
for g, nom, s, t, hueco, caja in partes:
    if hueco > 0.03:
        fallos.append(f"{g}/{nom} en {s},{t}: flota {hueco:.3f} m")
sueltas = {"pegatinas_farola", "hierbas_pie", "garita_detalles", "adorno_powell", "semaforo_garita", "periodico_cubierta", "senal_no_izq"} | compuestas
for malla, lista in inst["instancias"].items():
    if malla in sueltas or (malla.startswith("placa_") and not malla.endswith("_poste")):
        continue
    for x, y, z, g, e in lista:
        s, t = (round(float(v), 2) for v in geo.a_calle(x, y))
        cajas.append((f"{malla} {s},{t}", malla, huella(malla, x, y, g, e) if malla != "baranda_750" else [485, 503, 11.7, 11.9]))
        if malla not in ("garita", "banco_plaza", "farola_plana_larga") and not malla.startswith("farola_dragon") and CALZ[int((Y1 - y) / PASO), int((x - X0) / PASO)]:
            fallos.append(f"{malla} en {s},{t}: en la calzada")


def pisa(a, b, m=0.02):
    return a[0] < b[1] - m and b[0] < a[1] - m and a[2] < b[3] - m and b[2] < a[3] - m


# entre sí (no cuentan las piezas pensadas para ir juntas)
JUNTAS = ({"farola_plana_larga", "garita"}, {"garita", "semaforo"}, {"periodico", "periodico"}, {"baranda_750", "bolardo"}, {"senal_no_izq", "semaforo"})
for i, (na, ga, a) in enumerate(cajas):
    for nb, gb, b in cajas[i + 1:]:
        if pisa(a, b) and not any(any(ga.startswith(u) for u in j) and any(gb.startswith(v) for v in j) for j in JUNTAS):
            fallos.append(f"se solapan: {na} y {nb}")
# con árboles, coches y fachadas
otros = []
for pieza, radio in (("vegetacion", (0.25, 0.25)), ("vehiculos", (2.4, 0.95))):
    d = json.loads((RAIZ / "salida" / pieza / "instancias.json").read_text(encoding="utf-8"))
    for m, v in d["instancias"].items():
        if pieza == "vegetacion" and not any(k in m for k in ("platano", "frondoso", "arbol", "pino", "cedro", "ficus")):
            continue
        for x, y, *_ in v:
            s, t = geo.a_calle(x, y)
            otros.append((f"{pieza}:{m} {float(s):.1f},{float(t):.1f}", [s - radio[0], s + radio[0], t - radio[1], t + radio[1]]))
for na, ga, a in cajas:
    for nb, b in otros:
        if pisa(a, b, 0.05):
            fallos.append(f"se solapan: {na} y {nb}")
polis = []
for p, g in geo.capa("edificios"):
    for poli in geo.anillos(g):
        q = np.column_stack(geo.a_calle(poli[0][:, 0], poli[0][:, 1]))
        polis.append((q.min(0), q.max(0), q))
for na, ga, a in cajas:
    esq = [(u, v) for u in (a[0] + 0.05, a[1] - 0.05) for v in (a[2] + 0.05, a[3] - 0.05)]
    # la losa de la plaza, el patio del Mark y el chaflán SO de Grant están dentro de una huella
    if ga not in ("garita", "banco_plaza", "entrada_mark", "papelera", "farola_dragon") and any(lo[0] < u < hi[0] and lo[1] < v < hi[1] and geo.dentro(q, u, v) for u, v in esq for lo, hi, q in polis):
        fallos.append(f"dentro de un edificio: {na}")
print("triángulos instanciados por nivel:", tot,"nivel1/0 = %.2f, nivel2/0 = %.3f" % (tot[1] / tot[0], tot[2] / tot[0]))
from PIL import Image
mb = 0
for f in (AQUI / "tex").glob("*.png"):
    w, h = Image.open(f).size
    if w & (w - 1) or h & (h - 1) or max(w, h) > 2048:
        fallos.append(f"textura {f.name} {w}x{h}")
    mb += w * h * 4 / 3 / 1e6  # BC7/BC5 con sus niveles, 1 byte por punto
print("texturas propias en la gráfica: %.1f MB" % mb)
print("mallas:", len(inst["mallas"]), "instancias:", sum(map(len, inst["instancias"].values())))
print("sin fallos" if not fallos else "FALLOS %d:\n  " % len(fallos) + "\n  ".join(fallos[:200]))
