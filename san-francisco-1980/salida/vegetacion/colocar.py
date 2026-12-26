"""python -X utf8 colocar.py : planta cada árbol, seto y mata de 1980 y escribe instancias.json (y las dudas).

Sitios y copas: aéreas de 1981 (invierno) y 1982 (con hoja), la cenital de 1987 como comprobación, y las fotos a pie de
1974-1983. Los arriates de la plaza salen de salida/plaza/arriates.json; los macetones, de mobiliario y mark_stanford.
"""
import json
import math
import os
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "salida" / "suelo" / "_lib"))
import shapely  # noqa: E402
from shapely.geometry import LineString, Point, Polygon  # noqa: E402
sys.path.insert(0, str(RAIZ / "tools"))
sys.path.insert(0, str(AQUI))
import cota  # noqa: E402
import geo  # noqa: E402
import suelos  # noqa: E402


def leer(f, si_no=None):
    f = RAIZ / f
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else si_no


META = leer("salida/vegetacion/_trabajo/meta.json")
objetos = leer("datos/objetos.json")
objetos = objetos if isinstance(objetos, list) else objetos["objetos"]
POR_ID = {o["id"]: o for o in objetos}
_, U, _, _ = geo.eje_california()
ANG = math.degrees(math.atan2(U[1], U[0]))              # rumbo de la calle en el plano
HUELLAS = shapely.union_all([Polygon(p[0]).buffer(0) for _, g in geo.capa("edificios") for p in geo.anillos(g)])

inst, ficha, avisos, sobre = {}, {}, [], Counter()
plantados = []                                          # (modelo, x, y, radio, id)


def en_suelo(x, y):
    z = float(cota.cota(x, y))
    h = suelos.cota_de_pieza(x, y, z)
    if h:
        sobre[h[1]] += 1
        return h[0]
    return z


def pon(m, s, t, esc=1.0, ref="", z=None, giro=None, xy=None, var=.04, hundir=0.0):
    """Planta el modelo en (s, t) de calle. La pequeña variación de tamaño evita que dos iguales se noten."""
    x, y = xy if xy else (float(v) for v in geo.de_calle(s, t))
    r = random.Random(f"{m}{x:.1f}{y:.1f}{ref}")
    e = esc * (1 + r.uniform(-var, var))
    z = en_suelo(x, y) if z is None else z
    g = r.uniform(0, 360) if giro is None else giro
    inst.setdefault(m, []).append([round(x, 3), round(y, 3), round(z - hundir, 3), round(g % 360, 1), round(e, 3)])
    if xy is None and s > -5 and not (608 < s < 649 and t < -11) and HUELLAS.contains(Point(x, y)):      # la plaza es la azotea de un garaje
        avisos.append(f"{m} {ref} (s {s:.1f}, t {t:.1f}) cae dentro de un edificio")
    plantados.append((m, x, y, META[m]["radio"] * e, ref))
    if ref in POR_ID:
        ficha[ref] = [m, round(e, 3), round(z, 3)]


def en(i):
    o = POR_ID[i]
    return (o["s"], o["t"], (o.get("ancho_m") or 5) / 2)


def seto(m, puntos, ref, esc=1.0, paso=.98):
    """Módulos de 1 m a lo largo de una línea del plano."""
    for (x1, y1), (x2, y2) in zip(puntos, puntos[1:]):
        d = math.hypot(x2 - x1, y2 - y1)
        if d < .2:
            continue
        n = max(1, round(d / paso))
        g = math.degrees(math.atan2(y2 - y1, x2 - x1))
        for k in range(n):
            f = (k + .5) / n
            vuelta = random.Random(f"{ref}{x1:.1f}{k}").choice((0, 180))
            pon(m, 0, 0, esc, ref, giro=g + vuelta, xy=(x1 + (x2 - x1) * f, y1 + (y2 - y1) * f), var=.02)


# ------------------------------------------------------------------ Taylor y Huntington Park
for k in range(10):                                     # desmochados de la acera oeste de Huntington (s 6,8)
    pon("pl_desmochado", 6.8, 13.6 + 9.01 * k, 1.0, "Taylor", var=.1)
for n in range(1, 28):
    i = f"AH-{n:02d}"
    s, t, R = en(i)
    m = "hunt_p" if R < 2.7 else "hunt_m" if R < 3.55 else "hunt_g"
    pon(m, s, t, R / META[m]["radio"], i, var=0)
for s in (11.2, 21.1, 31.2, 40.9, 51.5):                # aéreas de 1982 y 1984, ante el parque
    pon(["pl_joven_a", "pl_joven_b", "pl_joven_c"][round(s) % 3], s, 10.8, .95, "acera del parque")
SETOS_P = leer("salida/parque/setos.json", {})
for n in range(18, 26):
    i = f"PQ-0{n}"
    _l = SETOS_P.get(i)                                 # trazado de 1981 leído por la pieza parque; si falta, el del plano
    seto("seto_a", [tuple(float(v) for v in geo.de_calle(*q)) for q in _l] if _l else POR_ID[i]["linea"], i)

# ------------------------------------------------------------------ catedral y casa diocesana
pon("frondoso_c", *en("AT-01")[:2], 1.05, "AT-01")
pon("plaza_m", *en("AT-02")[:2], .84, "AT-02")
pon("arbolillo", *en("AT-03")[:2], .95, "AT-03")
pon("plaza_m", *en("AT-04")[:2], .84, "AT-04")
pon("plaza_m", *en("AT-05")[:2], 1.07, "AT-05")
pon("palmera", -40, 93, 1.0, "catedral")
pon("palmera", -32, 93, .93, "catedral")
# plátanos podados de la acera de California ante la catedral: copas redondas en la diapositiva de septiembre de 1970 (sfm005-00525) y podados en HABS CA-2352-A de 1993. Deducido por continuidad.
for k in range(10):
    pon("pl_desmochado", -124.0 + 9.01 * k, 10.0, 1.0, "costado de la catedral", var=.1)

# ------------------------------------------------------------------ mansión Flood
pon("plaza_g", *en("AM-01")[:2], .95, "AM-01")
for k, s in enumerate((85, 96, 107, 117)):
    pon(["pl_joven_b", "pl_joven_a", "pl_joven_c", "pl_joven_b"][k], s, 10.3, .86, "acera de la mansión")
    pon("tapiz", s, 10.3, .9, "pie de plátano", giro=ANG)
pon("cedro", 107, 22.5, 1.0, "mansión")
pon("laurel", 89.5, 20.5, 1.0, "mansión")
pon("laurel", 93.5, 22.5, .9, "mansión")
for s, t in ((111, 29.5), (114.5, 29.8), (118, 29.5), (121, 30.5), (131.5, 31), (131.5, 36), (131.7, 41), (131.8, 47), (131.8, 53)):
    pon("mata_g", s, t, .78, "mansión", var=.12)
pon("claro_fino", 131.5, 44, .7, "mansión")

# ------------------------------------------------------------------ Fairmont
fair = sorted([o for o in objetos if o.get("pieza") == "vegetacion" and (o["id"] == "FM-084" or (o["id"].startswith("CA-ARB") and 160 < o["s"] < 290))],
              key=lambda o: o["s"])
for k, o in enumerate(fair):
    pon(["pl_joven_a", "pl_joven_c", "pl_joven_b"][k % 3], o["s"], o["t"], [.92, .86, .95, .82, .9][k % 5], o["id"])
    pon("tapiz", o["s"], o["t"], 1.0, "pie de plátano", giro=ANG)
jard = leer("salida/fairmont/jardineras.json")
if jard:
    for q in jard if isinstance(jard, list) else jard.get("jardineras", []):
        pol = q.get("st") or q.get("poligono_st")
        if q.get("ya_modelado") or not pol:
            continue
        if len(pol) == 2:                                # hiedra pegada a una cara
            pon("hiedra", (pol[0][0] + pol[1][0]) / 2, pol[0][1], q["alto_m"] / 9.0, "hiedra del Fairmont", z=float(q["z_tierra"]), giro=ANG, var=0)
            continue
        if "seto recortado" in q.get("contenido", ""):   # seto por el borde y matas bajas dentro
            borde = Polygon(pol).buffer(-.45).exterior
            seto("seto_a", [tuple(float(v) for v in geo.de_calle(*p)) for p in borde.coords], q["id"], .72)
            b = Polygon(pol).buffer(-1.4)
            r = random.Random(q["id"])
            for _ in range(int(b.area / 3)):
                p = (r.uniform(b.bounds[0], b.bounds[2]), r.uniform(b.bounds[1], b.bounds[3]))
                if b.contains(Point(*p)):
                    pon(r.choice(("mata_p", "mata_m")), *p, r.uniform(.5, .75), "arriate del Fairmont")
            continue
        g, zt = Polygon(pol).buffer(0), q.get("z_tierra", q.get("z"))
        b = g.buffer(-.35)
        if b.is_empty or zt is None:
            continue
        r = random.Random(str(pol))
        s0, t0, s1, t1 = b.bounds
        ancho = min(s1 - s0, t1 - t0)
        s = s0 + .4
        while s < s1:
            for t in ([(t0 + t1) / 2] if ancho < 1.6 else np.arange(t0 + .5, t1, 1.5)):
                p = (s + r.uniform(-.2, .2), t + r.uniform(-.1, .1))
                if b.contains(Point(*p)):
                    pon(r.choice(("mata_m", "mata_m", "mata_g", "mata_p")), *p, r.uniform(.62, .95), "jardinera del Fairmont", z=float(zt), hundir=.05)
            s += r.uniform(.95, 1.35)
else:
    avisos.append("faltan las jardineras del Fairmont (salida/fairmont/jardineras.json)")

# ------------------------------------------------------------------ Mark Hopkins y Stanford Court
for q in leer("salida/mark_stanford/plantas.json", []):
    p, g, z = (q["x"], q["y"]), q.get("giro", 0), q["z"]
    if q["tipo"] == "bola_maceta":
        pon("bola_copa", 0, 0, q["alto"] / META["bola_copa"]["alto"], "Mark Hopkins", z=z, xy=p)
    elif q["tipo"] == "mata":
        m = "mata_g" if q["alto"] > 2.2 else "mata_m"
        pon(m, 0, 0, q["ancho"] / 2 / META[m]["radio"] * 1.1, "Mark Hopkins", z=z, xy=p)
    elif q["tipo"] == "seto":
        a = math.radians(g)
        n = round(q["largo"])
        for k in range(n):
            d = (k + .5) / n * q["largo"] - q["largo"] / 2
            pon("seto_c", 0, 0, q["alto"] / 3.6, "Mark Hopkins", z=z, xy=(p[0] + math.cos(a) * d, p[1] + math.sin(a) * d), giro=g + 180 * (k % 2), var=.01)
    elif q["tipo"] == "hiedra":                          # el paño mira a -Y; la fachada, al norte
        for k in range(max(1, round(q["largo"] / 1.5))):
            d = k * 1.45 - (q["largo"] - 1.5) / 2
            pon("hiedra", 0, 0, q["alto"] / 9.0 * (1, .8, .62)[k % 3], "Stanford Court", z=z, xy=(p[0] + U[0] * d, p[1] + U[1] * d), giro=ANG + 180, var=0)

# ------------------------------------------------------------------ acera norte, Powell a Grant (fotos de 1979-1983)
pon("pl_bola_a", 307.8, 9.5, 1.0, "CA-ARB-002")
pon("pl_bola_b", 315.2, 9.3, 1.0, "CA-ARB-052")
pon("cipres", 327.5, 15.5, .9, "AC-01")
# ojos-A-02: dos coníferas oscuras y estrechas junto al pórtico de Mason (foto de hacia 1970 y de 2008: fecha interpolada; especie sin prueba)
pon("cipres_estrecho", 168.0, 66.5, 1.05, "conífera norte del pórtico de Mason", var=0)
pon("cipres_estrecho", 168.0, 45.0, .90, "conífera sur del pórtico de Mason", var=0)
# ojos-B-03: matas al pie del University Club (The Streets of San Francisco, h. 1975), dejando libre la entrada de Powell (t 29-33)
for k, t_ in enumerate((15.8, 17.4, 19.1, 20.8, 22.4, 24.0, 25.7, 27.3, 34.2)):
    pon(("mata_p", "mata_m")[k % 2], 301.05, t_, (.72, .62, .78)[k % 3], "pie del University Club", var=.1)
for s_ in (304.6, 306.2):
    pon("mata_p", s_, 12.65, .68, "University Club, esquina de California", var=.1)
# ojos-B-02: cortina de hiedra junto a lo alto del rótulo KSFO (foto de 1971: la hiedra, menos probada que las ventanas)
for k, s_ in enumerate((267.2, 268.0)):
    pon("hiedra", s_, 14.12, (.44, .36)[k], "hiedra del anexo del Fairmont", z=(84.3, 85.0)[k], giro=ANG, var=0)
pon("pl_bola_a", 336.5, 10.0, 1.0, "casa baja")
pon("jardin", 339.5, 15.2, 1.0, "AC-02")
pon("fino", 345.5, 13.5, 1.0, "jardín")
pon("pl_fila_c", 357.0, 10.0, .8, "casa de miradores")
pon("pl_fila_c", 386.3, 10.2, .95, "840 California")
pon("pl_bola_b", 395.8, 10.3, 1.0, "AC-03")
pon("pl_fila_c", 404.6, 10.3, 1.0, "AC-04")
pon("pl_nudoso", 473.3, 10.2, 1.0, "AC-05")
for s in (515.5, 518.5, 521.5):
    pon("mata_p", s, 12.5, 1.0, "790 California")

# ------------------------------------------------------------------ acera sur, Powell a Quincy
pon("sur_bola", 300.8, -17.0, 1.04, "PS-028")
pon("sur_alto", 359.0, -10.0, .8, "PS-029")
pon("sur_alto", 451.3, -9.6, .97, "AC-06")
pon("sur_alto", 446.6, -16.3, 1.03, "AC-07")
pon("arbolillo", 560.0, -10.4, 1.0, "SG-048")
pon("laurel_maceta", 554.0, -10.4, 1.25, "SG-049", hundir=-.62)
pon("mata_m", 545.5, -11.0, .75, "SG-050")
for q in leer("salida/mobiliario/macetones.json", []):
    pon("laurel_maceta", 0, 0, 1.0, "macetón de Grant", z=q[2], xy=(q[0], q[1]), var=.08)

# ------------------------------------------------------------------ iglesia y fila de California hasta Kearny
pon("alamo", 597.5, 14.6, .78, "AC-08")
# foto en color de octubre de 1974 (sfm005-01301): árbol alto y estrecho de hoja menuda a la derecha de la torre y conífera cónica de unos 4 m junto a la portada
pon("alamo", 607.5, 14.0, .72, "jardín de la iglesia")
pon("cedro", 599.1, 16.5, .48, "conífera de la portada")
pon("pl_fila_c", 614.0, 13.2, .95, "AC-09")
pon("pl_fila_a", 618.4, 9.9, 1.0, "CA-ARB-073")
pon("pl_fila_b", 629.0, 10.0, 1.0, "CA-ARB-082")
pon("pl_fila_a", 644.5, 10.6, 1.0, "CA-ARB-016")
pon("pl_fila_b", 664.7, 10.5, .95, "CA-ARB-021")
pon("pl_fila_c", 668.5, 10.5, 1.05, "CA-ARB-045")
pon("claro_fino", 724.0, 10.0, 1.0, "esquina de Kearny")
for k, t in enumerate((-19.5, -18.4, -17.5, -16.4, -15.5)):
    pon("mata_m", 704.8 + .4 * (k % 2), t, .7, "jardinera de Kearny", var=.12)

# ------------------------------------------------------------------ St. Mary's Square: dentro de los arriates de 1956-1984
ARR = leer("salida/plaza/arriates.json")
ALTA = {q["id"]: q for q in ARR if q["clase"].startswith("alta")}      # jardineras altas de hormigón: ahí nacen los árboles grandes
BED = {q["id"]: (Polygon(q["poligono_st"]).buffer(0), q) for q in ARR if q["id"] not in ALTA}
TODO = shapely.union_all([g for g, _ in BED.values()])


def dentro(s, t, margen=.7, tope=3.2, donde=None):
    """El punto del arriate más cercano a (s, t), a `margen` metros del bordillo; None si queda a más de `tope`."""
    mejor = None
    for i, (g, _) in BED.items():
        if donde and i not in donde:
            continue
        b = g.buffer(-margen)
        if b.is_empty:
            b = g.centroid
        p = Point(s, t)
        q = p if b.contains(p) else shapely.shortest_line(b, p).interpolate(0)
        d = p.distance(q)
        if mejor is None or d < mejor[0]:
            mejor = (d, q.x, q.y, i)
    return mejor[1:] if mejor and mejor[0] <= tope else None


def arbol_plaza(m, s, t, esc, ref):
    caja = ALTA.get({"AP-15": "I"}.get(ref, ref))        # la copa de 1987 de AP-15 sale del cajón cuadrado I
    if caja:
        s, t = caja["arbol"]
        h = suelos.cota_de_pieza(*(float(v) for v in geo.de_calle(s, t)), caja["z_tierra"])      # la tierra del cajón no es plana del todo
        pon(m, s, t, esc, ref, z=h[0] if h else caja["z_tierra"], hundir=.025)
        return (s, t, ref)
    p = dentro(s, t)
    if not p:
        avisos.append(f"{ref} {m} (s {s}, t {t}) no tiene arriate a menos de 3,2 m")
        p = (s, t, "")
    pon(m, p[0], p[1], esc, ref)
    return p


AP = [("AP-04", "plaza_g", 1), ("AP-05", "plaza_g", .92), ("AP-06", "plaza_g", .92), ("AP-07", "plaza_g", .84), ("AP-08", "plaza_m", .95),
      ("AP-09", "plaza_xg", 1), ("AP-10", "plaza_xg", .93), ("AP-11", "plaza_g", .92), ("AP-12", "plaza_xg", .96), ("AP-13", "plaza_m", 1),
      ("AP-14", "jardin", .8), ("AP-15", "jardin", 1.05), ("AP-16", "jardin", .72), ("AP-17", "plaza_xg", .87)]
puestos_ap = []
arbol_plaza("pino", 625.5, -18.0, 1.0, "AP-02")          # el pino de la foto de 1979: es la copa que la aérea parte en AP-01, 02 y 03
arbol_plaza("claro", 618.6, -15.3, .85, "AP-01")
arbol_plaza("seco", 621.5, -17.6, 1.0, "AP-03")
for i, m, e in AP:
    s, t, _ = en(i)
    p = arbol_plaza(m, s, t, e, i)
    puestos_ap.append(p[:2])
# Chopos lombardos de Quincy, la fila que Royston conservó: detrás del muro bajo, cerrada y más alta que las casas de Grant, con rama desde
# abajo (fotos de h. 1956, 1959 y octubre de 1974; en la aérea de 1987 la banda sigue continua y en la de 1993 dan sombras en punta)
for k in range(19):
    t = -27.0 - 2.9 * k
    if -50.9 < t < -49.1:
        continue
    pon("chopo", 610.52 + .12 * (-1) ** k, t, 1.36, "chopos de Quincy", var=.09)
    puestos_ap.append((610.5, t))
pon("mata_g", 612.35, -55.9, 1.05, "arbusto oscuro al sur de la estatua (1974)")
pon("mata_g", 612.45, -48.6, .72, "arbusto claro al norte de la estatua (1974)")
for t in (-32.5, -41.0, -58.0, -68.5, -77.0):           # copas interiores de la banda (aéreas de 1981 y 1984); especie sin determinar
    p = dentro(616.2, t, .6, 1.6, ("C", "D"))
    if p and min(math.dist(p[:2], q) for q in puestos_ap) > 3.0:
        pon("plaza_m", p[0], p[1], .88, "banda de Quincy", var=.1)

rng = random.Random("matas de la plaza")
for i, (g, q) in BED.items():                           # arbustos bajos solo en la tierra; el césped se deja limpio
    if q["clase"] == "cesped":
        continue
    b = g.buffer(-.55)
    if b.is_empty:
        b = g.buffer(-.2)
    if b.is_empty:
        continue
    s0, t0, s1, t1 = b.bounds
    n = max(1, int(b.area / 5.5))
    puestas, vueltas = [], 0
    while len(puestas) < min(n, 26) and vueltas < 400:
        vueltas += 1
        p = (rng.uniform(s0, s1), rng.uniform(t0, t1))
        if b.contains(Point(*p)) and all(math.dist(p, u) > 1.35 for u in puestas):
            puestas.append(p)
            pon(rng.choice(("mata_m", "mata_p", "mata_p", "mata_m")), *p, rng.uniform(.5, .8), f"arriate {i}")
    # hiedra por el suelo, al tresbolillo y montada una sobre otra; la especie no está probada
    b = g.buffer(-.42)
    s0, t0, s1, t1 = b.bounds if not b.is_empty else (0, 0, 0, 0)
    for f in range(int((t1 - t0) / .95) + 1):
        for k in range(int((s1 - s0) / 1.08) + 1):
            p = (s0 + (k + .5 * (f % 2)) * 1.08 + rng.uniform(-.14, .14), t0 + f * .95 + rng.uniform(-.12, .12))
            if b.contains(Point(*p)):
                x_, y_ = (float(v) for v in geo.de_calle(*p))
                h_ = suelos.cota_de_pieza(x_, y_, q["z_tierra"])       # con la tierra del arriate de guía: junto a la escalera el terreno queda 1,3 m más abajo
                pon("hiedra_suelo", *p, rng.uniform(.95, 1.3), f"cubresuelo {i}", z=h_[0] if h_ else q["z_tierra"], giro=rng.uniform(0, 360))

# ------------------------------------------------------------------ comprobaciones de sitio
CALZADA = LineString([geo.de_calle(-20, 0), geo.de_calle(735, 0)]).buffer(7.6, cap_style=2)
FINOS = ("hiedra_suelo", "tapiz", "seto_a", "seto_b", "seto_c", "hiedra", "mata_p", "mata_m", "mata_g", "bola_copa", "laurel_maceta")
arb = [p for p in plantados if p[0] not in FINOS]
for m, x, y, r, ref in arb:
    if CALZADA.contains(Point(x, y)):
        avisos.append(f"{m} {ref} en la calzada")
for a in range(len(arb)):
    for b in range(a + 1, len(arb)):
        d = math.dist(arb[a][1:3], arb[b][1:3])
        if d < 1.6:
            avisos.append(f"{arb[a][0]} {arb[a][4]} y {arb[b][0]} {arb[b][4]} a {d:.1f} m")

mallas = {}
BAJOS = ("hiedra_suelo", "tapiz", "mata_p", "mata_m", "seco", "bola_copa", "laurel_maceta")
for m in inst:
    lods = sum((AQUI / f"{m}{s}.glb").exists() for s in ("", "_lod1", "_lod2"))
    mallas[m] = {"lods": lods, "colision": "caja" if m.startswith("seto") else "ninguna", "sombra": m not in ("hiedra", "tapiz", "hiedra_suelo"),
                 "distancia_max": 120 if m in BAJOS else 0, "pantallas": [1.0, .25, .08]}

pedidos = [o["id"] for o in objetos if o.get("pieza") == "vegetacion" and o.get("en_1980") == "si"]
sin_poner = [i for i in pedidos if i not in ficha]


def escribir(f, datos):
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, f)


escribir(AQUI / "instancias.json", {"mallas": mallas, "instancias": inst})
escribir(AQUI / "_trabajo" / "puestos.json", {"puestos": sorted(ficha), "sin_poner": sin_poner, "ficha": ficha, "avisos": avisos})
D = lambda q, p, h: {"que": q, "por_que": p, "que_haria_falta": h}  # noqa: E731
escribir(RAIZ / "datos" / "dudas" / "vegetacion.json", [
    D("Especie de los árboles de Huntington Park (AH-*)", "Acacia de madera negra (Acacia melanoxylon): ejemplares viejos documentados hoy en el parque y copas iguales en 1960 y 1974; ninguna fuente de 1980 la nombra.", "Inventario de arbolado de Recreación y Parques."),
    D("Especies de St. Mary's Square", "El pino y el árbol claro se ven en 1979, pero no se distingue la especie exacta; los chopos de Quincy constan en 1959 y en los textos sobre el proyecto de Royston; el resto son frondosas sin determinar.", "Plano de plantación de Royston (Bancroft/Environmental Design Archives) o informe de arbolado."),
    D("Árbol alto delante de Old St. Mary's (AC-08)", "En agosto de 1979 es alto, de hoja menuda y clara; puede ser un plátano sin podar.", "Foto cercana de 1979 a 1982."),
    D("Los cinco árboles de la acera ante Huntington Park", "Se ven con hoja en la aérea de 1982 y en la de 1984, y no en la de invierno de 1981; se han puesto como plátanos jóvenes, iguales a los de la mansión.", "Foto a pie de esa acera."),
    D("Fila doble de St. Mary's Square a lo largo de Quincy", "En 1981, 1984 y 1987 es una banda continua de copas: el número de troncos y su separación (5,4 m) son deducidos.", "Foto a pie de la plaza desde Quincy."),
    D("Arbustos de los arriates de la plaza", "Las fotos de 1979 enseñan planta baja junto a la escalera; en el resto, su sitio es a criterio.", "Foto de época a pie dentro de la plaza."),
    D("Alturas de los árboles que solo constan en la aérea", "La aérea da el ancho de copa, no la altura; se deduce del tipo de árbol.", "Foto oblicua o a pie de 1980."),
    D("Arbustos de la mansión Flood por el lado de Mason y del jardín", "Se ven masas oscuras en las aéreas de 1981 y 1982 y en fotos posteriores; la especie es supuesta.", "Foto de 1979 a 1982 desde Mason."),
    D("Enredadera del Stanford Court", "En la HAER de 1981 se ve en el borde derecho; ancho y altura son deducidos.", "Foto de esa fachada de 1979 a 1982."),
    D("Arbustos IG-AP051, IG-CH029 e IG-CH030", "Solo constan en fotos de 1993 o actuales. No se han puesto.", "Foto de 1979 a 1982 que los enseñe."),
])
print("mallas", len(inst), "plantas", sum(map(len, inst.values())), "sin poner", sin_poner)
print({m: len(v) for m, v in inst.items()})
print("suelo de otra pieza:", dict(sobre))
for a in avisos:
    print("  AVISO", a)
