"""Un solo inventario limpio para construir: datos/objetos.json.

Junta los ocho tramos de datos/inventario/ con los rótulos, aplica lo que corrigió la crítica (datos/investigacion/_critica.md), quita lo repetido y dice
qué pieza construye cada cosa. Los árboles son los mismos que dibuja el plano (salida/plano/arboles.json). Los inventarios de origen no se tocan.

    python -X utf8 tools/unificar.py            escribe datos/objetos.json y datos/descartados.json
"""
import json
import math
import sys
from collections import Counter

import cv2
import numpy as np

import geo

R = geo.RAIZ / "datos"
POSTERIORES = {"2018", "1751", "9061", "1471"}                       # edificios hechos después de 1981 (600 y 580 California de hoy, 720 Stockton, 401 Kearny)
GARAJE_PLAZA = "0290"

# id que se quita -> id que se queda (o motivo)
REPETIDOS = {
    "CA-GAR-001": "PS-019", "CA-MAS-001": "FM-162", "CA-TOL-001": "RO-014", "CA-SIR-001": "PZ-112", "FM-165": "CA-FAR-001", "PS-025": "CA-SEM-012",
    "CA-FAR-007": "SG-037", "SG-033": "IG-SM129", "CA-DRA-001": "SG-031", "CA-DRA-002": "IG-SM129", "CA-DRA-003": "SG-032", "CA-DRA-004": "SG-034",
    "CA-SEM-017": "SG-038", "CA-SEM-018": "SG-040", "CA-SEM-019": "SG-039", "CA-SEM-020": "SG-041",
    "SA-096": "serie CA-FAR", "SA-097": "serie CA-FAR", "SA-098": "serie CA-FAR", "SA-099": "serie CA-FAR", "SA-100": "serie CA-FAR",
    "SG-090": "CA-VIA", "SG-091": "CA-VIA", "SA-094": "CA-ACE", "SA-095": "CA-ACE", "FM-171": "CA-ACE", "CA-PAR-001": "de forma desconocida y en el eje de la vía",
}
PIEZAS = {                                                           # área del inventario -> pieza, si no manda otra regla
    "parque": "parque", "plaza": "plaza", "mansion": "mansion", "powell_stockton": "powell_stockton", "stockton_grant": "stockton_grant", "sur_alto": "sur_alto",
}
MOBILIARIO = {"farola", "semaforo", "hidrante", "buzon", "cabina", "parquimetro", "senal", "papelera", "quiosco", "sirena", "parada", "garita"}
VERDE = {"arbol", "arbusto"}


def leer(f):
    d = json.loads(f.read_text(encoding="utf-8"))
    return d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))


def puntos(o):
    p = o.get("poligono") or o.get("linea")
    return np.asarray(p, float)[:, :2] if p else np.array([[float(o["x"]), float(o["y"])]]) if o.get("x") is not None else None


PASO = .25                                                           # malla para medir solapes, en metros
ESQUINA = (-150.0, -115.0)
CUADROS = (3760, 940)                                                # s de -150 a 790, t de -115 a 120


def mascara(polis):
    """Huellas en metros locales -> casillas ocupadas de la malla de la calle (índices ordenados)."""
    q = []
    for p in polis:
        p = np.asarray(p, float)
        s, t = geo.a_calle(p[:, 0], p[:, 1])
        q.append(np.column_stack([(s - ESQUINA[0]) / PASO, (t - ESQUINA[1]) / PASO]))
    a = np.floor(np.concatenate(q).min(0)).astype(int) - 1
    b = np.ceil(np.concatenate(q).max(0)).astype(int) + 2
    m = np.zeros((b - a)[::-1], np.uint8)
    for p in q:
        cv2.fillPoly(m, [np.round((p - a) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
    f, c = np.nonzero(m)
    f, c = f + a[1], c + a[0]
    ok = (f >= 0) & (f < CUADROS[1]) & (c >= 0) & (c < CUADROS[0])
    return np.sort(f[ok].astype(np.int64) * CUADROS[0] + c[ok])


def superficie(p):
    return abs(geo.area(np.asarray(p, float)))


def pieza_de(o):
    """Quién lo construye."""
    i, a, k = o["id"], o["_area"], o["tipo"]
    s, t = o["s"], o["t"]
    if a == "rotulos":
        return "vehiculos" if k == "vehiculo" else "fondo" if s > 760 else "carteles"
    if k in VERDE:
        return "vegetacion"
    if k == "vehiculo":
        return "vehiculos"
    if k == "rotulo" or (k == "marquesina" and "anlis" in o["nombre"]):
        return "carteles"
    en_calle = abs(t) < 13.2 and -20 < s < 740
    if k in MOBILIARIO and not i.startswith(("MF-", "PQ-", "PZ-0", "IG-SM10", "IG-AP", "FM-15", "SA-034", "SA-035")):
        return "mobiliario"
    if k in ("via_tranvia", "tapa") or (k in ("pavimento", "rampa", "camino") and (a == "calle" or en_calle)):
        return "suelo"
    if a == "iglesias":
        return "masonic" if i.startswith("IG-MA") else "old_st_marys" if i.startswith(("IG-SM", "IG-RE")) else "catedral"
    if a == "mansion":
        return "fairmont" if i.startswith("FM-") else "mansion"
    if a == "sur_alto":
        n = int("".join(c for c in i if c.isdigit()) or 0)
        return "mark_stanford" if s > 146 or i in ("SA-006", "SA-007") or 33 <= n <= 93 else "masonic"
    if a == "plaza":
        return "kearny" if i in ("PZ-127", "PZ-128", "PZ-132", "PZ-133", "PZ-134") else "plaza"
    if a == "powell_stockton":
        return "powell_stockton"
    if a == "stockton_grant":
        return "plaza" if i in ("SG-012", "SG-013", "SG-014") else "stockton_grant"
    return PIEZAS.get(a, "mobiliario")


def main():
    obs = json.loads((R / "observado1981.json").read_text(encoding="utf-8"))
    todos, fuera = {}, []
    for f in sorted((R / "inventario").glob("*.json")):
        for o in leer(f):
            o["_area"] = f.stem
            todos[o["id"]] = o

    def quitar(i, por):
        o = todos.pop(i, None)
        if o:
            fuera.append({"id": i, "tipo": o["tipo"], "nombre": o.get("nombre"), "por": por})

    for i, por in REPETIDOS.items():
        quitar(i, por)
    for i in obs["excluir"]:
        quitar(i, "no sale en la foto aérea de 1981")
    for o in [o for o in todos.values() if o["_area"] == "rotulos" and o.get("repite_a")]:       # el rótulo revisado manda sobre el del tramo
        for i in ([o["repite_a"]] if isinstance(o["repite_a"], str) else o["repite_a"]):
            if i in todos and todos[i]["tipo"] not in ("edificio", "garita", "farola", "semaforo", "mastil"):
                quitar(i, o["id"])

    # ---- correcciones de sitio y de forma
    capa = {}
    for p, g in geo.capa("edificios"):
        polis = [a[0][:-1] if np.allclose(a[0][0], a[0][-1]) else a[0] for a in geo.anillos(g) if len(a[0]) > 3]
        s, t = geo.a_calle(*np.concatenate(polis).T) if polis else (np.array([1e9]), np.array([0.0]))
        if s.max() > -149 and s.min() < 789 and t.max() > -114 and t.min() < 119:
            capa[str(p.get("sf16_bldgid"))] = polis
    if "SA-005" in todos:                                             # The Morsehead: su polígono caía a 270 m
        q = max(capa["201006.0006767"], key=superficie)
        todos["SA-005"]["poligono"] = [[round(float(x), 2), round(float(y), 2)] for x, y in q]
    if "PZ-133" in todos:                                             # Pacific Mutual: recortado a su parcela
        p = puntos(todos["PZ-133"])
        s, t = geo.a_calle(p[:, 0], p[:, 1])
        x, y = geo.de_calle(np.maximum(s, 672.0), np.minimum(t, 60.0))
        todos["PZ-133"]["poligono"] = [[round(float(a), 2), round(float(b), 2)] for a, b in zip(x, y)]
    if "PZ-126" in todos:
        todos["PZ-126"].update(tipo="otro", subtipo="podio", descripcion="PODIO BAJO RASANTE, no un edificio: la cubierta es el suelo de la plaza. Solo se levantan las caras que quedan a la vista hacia Kearny, "
                               "Quincy y Pine. " + str(todos["PZ-126"].get("descripcion", "")))
    if "PZ-112" in todos:                                             # el «palo con altavoces»: en la acera, junto a la entrada
        x, y = geo.de_calle(612.5, -10.2)
        todos["PZ-112"].update(x=round(float(x), 2), y=round(float(y), 2), en_1980="si", nota="Lo pide el usuario por su nombre: «en la entrada el palo con altavoces». Va con sus bocinas a la vista.")
    for o in todos.values():
        if o["tipo"] == "parquimetro" and o.get("x") is not None:      # estaban justo dentro de la calzada
            s, t = (float(v) for v in geo.a_calle(o["x"], o["y"]))
            if 7.5 < abs(t) < 9.75:
                x, y = geo.de_calle(s, math.copysign(9.75, t))
                o["x"], o["y"] = round(float(x), 2), round(float(y), 2)

    for o in todos.values():
        p = puntos(o)
        if p is None:
            o["s"], o["t"] = -999.0, -999.0
            continue
        s, t = geo.a_calle(p[:, 0], p[:, 1])
        o["s"], o["t"] = round(float(s.mean()), 2), round(float(t.mean()), 2)

    # ---- lo de California manda en la calzada; lo del tramo, fuera de ella
    for i, o in list(todos.items()):
        if o["_area"] in ("powell_stockton", "stockton_grant", "sur_alto", "mansion") and o["tipo"] in ("via_tranvia", "pavimento", "tapa") and abs(o["t"]) < 13.2:
            p = puntos(o)
            s, t = geo.a_calle(p[:, 0], p[:, 1])
            if np.ptp(t) < 25:                                       # las vías de Powell cruzan y se quedan
                quitar(i, "calzada y aceras de «calle»")
    ord_ = {"calle": 1}
    for k, d in (("parquimetro", 3.5), ("senal", 2.5), ("semaforo", 3.0), ("farola", 3.0), ("hidrante", 4.0), ("mastil", 1.5), ("quiosco", .1)):
        L = sorted((o for o in todos.values() if o["tipo"] == k and o.get("x") is not None),
                   key=lambda o: ((ord_.get(o["_area"], 0) if k != "parquimetro" else 1 - ord_.get(o["_area"], 0)), not o.get("seguro"), o["id"]))
        quedan = []
        for o in L:
            rep = next((q for q in quedan if q["_area"] != o["_area"] and math.hypot(o["x"] - q["x"], o["y"] - q["y"]) < d), None)
            if rep:
                quitar(o["id"], rep["id"])
            else:
                quedan.append(o)

    # ---- árboles: los del plano enviado
    plano = json.loads((geo.RAIZ / "salida" / "plano" / "arboles.json").read_text(encoding="utf-8"))
    inv = [o for o in todos.values() if o["tipo"] == "arbol" and o.get("x") is not None]
    usados, arboles = set(), []
    for n, a in enumerate(plano):
        c = sorted((math.hypot(o["x"] - a["x"], o["y"] - a["y"]), o["id"]) for o in inv if o["id"] not in usados)
        m = todos[c[0][1]] if c and (c[0][0] < 3.2 or c[0][1] == a["id"]) else None
        if m:
            usados.add(m["id"])
        o = {"id": a["id"] or f"AM-{n:03d}", "tipo": "arbol", "nombre": m["nombre"] if m else "Árbol leído en la foto aérea de 1981", "x": round(a["x"], 2), "y": round(a["y"], 2), "copa_radio": round(a["r"], 2),
             "alto_m": m.get("alto_m") if m else None, "ancho_m": round(2 * a["r"], 2), "descripcion": m.get("descripcion", "") if m else "", "en_1980": "si", "seguro": bool(a["id"]),
             "posicion_de": "foto aérea 1981" if (a["id"] or "").startswith(("AH", "AP", "AC", "AT")) or not a["id"] else m.get("posicion_de") if m else None,
             "fuentes": m.get("fuentes", []) if m else [], "de": m["id"] if m else None, "_area": "arboles", "especie_segura": bool(m and m.get("seguro"))}
        s, t = geo.a_calle(o["x"], o["y"])
        o["s"], o["t"] = round(float(s), 2), round(float(t), 2)
        arboles.append(o)
    for o in inv:
        quitar(o["id"], "sustituido por el árbol del plano" if o["id"] in usados else "no sale en la foto aérea de 1981 ni en una foto a pie de la época")
    todos.update({o["id"]: o for o in arboles})

    # ---- edificios: huella oficial y altura; y los que nadie describió
    ed = [o for o in todos.values() if o["tipo"] == "edificio"]
    formas = {o["id"]: mascara([puntos(o)]) for o in ed}
    cubierto = {}
    for i, ps in capa.items():
        u = mascara(ps)
        if not len(u):
            continue
        for o in ed:
            corte = len(np.intersect1d(u, formas[o["id"]], assume_unique=True))
            if corte > .35 * len(u) or corte > .5 * max(1, len(formas[o["id"]])):
                o.setdefault("huellas", []).append(i)
                cubierto[i] = cubierto.get(i, 0) + corte / len(u)
    lista = {b["id"]: b for b in leer(R / "lista_base.json")}
    n = 0
    for i, ps in capa.items():
        if i[-4:] in POSTERIORES or i[-4:] == GARAJE_PLAZA or cubierto.get(i, 0) > .5 or i.endswith("3525"):
            continue
        q = max(ps, key=superficie)
        c = np.asarray(q)
        s, t = geo.a_calle(c[:, 0], c[:, 1])
        if s.max() < -140 or s.min() > 765 or t.max() < -104 or t.min() > 108 or superficie(q) < 12:
            continue
        b = lista.get(i, {})
        anos = [int(a) for a in b.get("anos", []) if str(a).isdigit() and int(a) > 1800]
        if anos and min(anos) > 1981:
            fuera.append({"id": i, "tipo": "edificio", "nombre": ", ".join(b.get("direcciones", []))[:80], "por": f"obra de {min(anos)}"})
            continue
        n += 1
        o = {"id": f"RE-{i[-7:].lstrip('0')}", "tipo": "edificio", "nombre": (b.get("direcciones") or ["sin dirección"])[0], "poligono": [[round(float(x), 2), round(float(y), 2)] for x, y in c], "huellas": [i],
             "alto_m": b.get("alto_mediano"), "ano": min(anos) if anos else None, "plantas": b.get("plantas"), "uso": b.get("uso"), "descripcion": "Sin foto de cerca: volumen con su cubierta medida.", "en_1980": "si",
             "seguro": bool(anos), "posicion_de": "catastro", "fuentes": [], "_area": "resto", "s": round(float(s.mean()), 2), "t": round(float(t.mean()), 2)}
        todos[o["id"]] = o
    for i, nombre, _, alto, q in obs["desaparecidos"]:
        c = np.asarray(q, float)
        s, t = geo.a_calle(c[:, 0], c[:, 1])
        todos[i] = {"id": i, "tipo": "edificio", "nombre": nombre, "poligono": q, "alto_m": alto, "descripcion": "Edificio antiguo que en 1981 seguía en pie y ya no existe: contorno leído en la foto aérea.", "en_1980": "si",
                    "seguro": True, "posicion_de": "foto aérea 1981", "fuentes": [], "_area": "resto", "s": round(float(s.mean()), 2), "t": round(float(t.mean()), 2)}

    ter = geo.terreno()
    for o in todos.values():
        p = puntos(o)
        if p is not None:
            z = ter(p[:, 0], p[:, 1])
            o["z"] = round(float(np.mean(z)), 2)
            if o["tipo"] == "edificio":
                o["z_min"], o["z_max"] = round(float(np.min(z)), 2), round(float(np.max(z)), 2)
                s, t = geo.a_calle(p[:, 0], p[:, 1])
                o["s_t"] = [round(float(v), 1) for v in (s.min(), s.max(), t.min(), t.max())]
        o["pieza"] = "fondo" if o["_area"] == "resto" and not o["id"].startswith("KE-") else "kearny" if o["_area"] == "resto" else pieza_de(o)
        o["area"] = o.pop("_area")

    L = sorted(todos.values(), key=lambda o: (o["pieza"], o["tipo"], o["id"]))
    (R / "objetos.json").write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    (R / "descartados.json").write_text(json.dumps(fuera, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(L), "objetos;", len(fuera), "descartados")
    for z, c in sorted(Counter(o["pieza"] for o in L).items()):
        print(f"  {z:16s} {c:4d}  ", dict(Counter(o["tipo"] for o in L if o["pieza"] == z).most_common(14)))


if __name__ == "__main__":
    sys.exit(main())
