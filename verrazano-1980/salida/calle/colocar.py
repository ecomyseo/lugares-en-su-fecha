"""python colocar.py : mobiliario urbano -> instancias.json, nombres.json, porticos.json y trafico.json.
python colocar.py --comprobar : ningún poste en la calzada y ningún carril sobre un coche aparcado. Semilla fija."""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
sys.path.insert(0, str(AQUI.parent / "vehiculos"))
from colocar import CALZADA, EJES, HIDR, NOMBRES, bordillo, en_edificio  # noqa: E402
from ejes import autopistas  # noqa: E402
from geo import anillos, capa, lineas  # noqa: E402
from suelo_altura import altura, tipo  # noqa: E402

rng = random.Random(2710)
PIE = 0.3048
PROHIBIDO = [NOMBRES.index(n) for n in ("calzada", "bordillo", "agua", "edificio")]
EXCLUIR = ("ALLEY", "BELT", "GOWANUS", "VERRAZ", "PATH", "DRIVEWAY", "FERRY", "WALK", "GREENWAY")
AVENIDAS = ("3 AVE", "4 AVE", "5 AVE", "FORT HAMILTON PKWY", "MARINE AVE", "SHORE RD", "92 ST")
COMERCIALES = ("3 AVE", "5 AVE")

INST, OCUPADO = {}, []
MALLAS = {}


def poner(malla, x, y, z, giro, escala=1.0):
    INST.setdefault(malla, []).append([round(float(x), 3), round(float(y), 3), round(float(z), 3),
                                       round(math.degrees(giro) % 360, 2), round(escala, 4)])


def apto(p, sep=1.2):
    """Sitio de poste: fuera de calzada, bordillo, agua y casas, y separado de lo ya puesto."""
    if abs(p[0]) > 706 or abs(p[1]) > 706:
        return False
    q = p + np.array([(0, 0), (.2, 0), (-.2, 0), (0, .2), (0, -.2)])
    if np.isin(tipo(q[:, 0], q[:, 1]), PROHIBIDO).any() or en_edificio(q):
        return False
    return all(math.hypot(p[0] - a, p[1] - b) > sep for a, b in OCUPADO)


def plantar(malla, p, giro, sep=1.2, z=None):
    if not apto(p, sep):
        return False
    OCUPADO.append((float(p[0]), float(p[1])))
    poner(malla, p[0], p[1], float(altura(p[0], p[1])) if z is None else z, giro)
    return True


def en_acera(c, n, dist, sep=1.2):
    """Desde el eje en c hacia n: punto a `dist` metros más allá del bordillo."""
    b = bordillo(c, n)
    if b is None or b > 16:
        return None
    for extra in (0, 0.3, 0.6, 1.0):
        p = c + n * (b + dist + extra)
        if apto(p, sep):
            return p
    return None


def en_linea(L, t):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
    p = np.array([np.interp(t, s, L[:, 0]), np.interp(t, s, L[:, 1])])
    a = np.array([np.interp(t - 2, s, L[:, 0]), np.interp(t - 2, s, L[:, 1])])
    b = np.array([np.interp(t + 2, s, L[:, 0]), np.interp(t + 2, s, L[:, 1])])
    d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
    return p, d


def largo(L):
    return float(np.linalg.norm(np.diff(L, axis=0), axis=1).sum())


def calle_valida(p):
    n = str(p.get("full_street_name"))
    return p.get("rw_type") == "1" and not any(k in n for k in EXCLUIR)


def cruces():
    """Nudos donde se juntan calles de nombres distintos: (punto, {nombre: [(dir_saliente, semiancho, trafdir, sale)]})."""
    nudos = []
    for p, L, ancho in EJES.lista:
        if not calle_valida(p):
            continue
        for ext, sig, sale in ((0, 1, True), (-1, -2, False)):
            q = L[ext]
            v = L[sig] - q
            v = v / (np.linalg.norm(v) + 1e-9)
            for n in nudos:
                if np.linalg.norm(n[0] - q) < 6:
                    break
            else:
                n = (q.copy(), {})
                nudos.append(n)
            n[1].setdefault(p["full_street_name"], []).append((v, ancho / 2, p.get("trafdir"), sale))
    return [n for n in nudos if len(n[1]) >= 2 and np.abs(n[0]).max() < 700]


def media_calzada(node, d, semi):
    n = np.array((-d[1], d[0]))
    medidas = [b for s in (1, -1) if (b := bordillo(node + d * (semi + 9), n * s)) is not None and b < semi + 4]
    return max(medidas) if medidas else semi


def esquinas(lista_nombres):
    senalados = []
    for node, calles in cruces():
        orden = sorted(calles, key=lambda k: -max(c[1] for c in calles[k]))
        a, b = orden[0], orden[1]
        u, v = calles[a][0][0], calles[b][0][0]
        sen = abs(u[0] * v[1] - u[1] * v[0])
        if sen < 0.45:
            continue
        ha, hb = max(c[1] for c in calles[a]), max(c[1] for c in calles[b])
        wa, wb = media_calzada(node, u, ha), media_calzada(node, v, hb)

        def esquina(sa, sb, fuera):
            for extra in (0.0, 0.5, 1.0, 1.7, 2.5):
                p = node + u * sa * (wb + fuera + extra) / sen + v * sb * (wa + fuera + extra) / sen
                if apto(p, 0.8):
                    return p
            return None

        semaforo = a in AVENIDAS and (b in AVENIDAS or hb * 2 >= 7.0) and ha * 2 >= 11
        semaforo = semaforo and not any(np.linalg.norm(node - q) < 45 for q in senalados)
        if semaforo:
            senalados.append(node)
            for sa, sb in ((1, 1), (-1, -1), (1, -1), (-1, 1))[:4 if a in AVENIDAS and b in AVENIDAS else 2]:
                p = esquina(sa, sb, 0.55)
                if p is None:
                    continue
                f1, f2 = -sa * u, -sb * v                      # caras hacia el tráfico que llega (semáforo al otro lado)
                if f1[0] * f2[1] - f1[1] * f2[0] < 0:
                    f1 = f2
                plantar("semaforo", p, math.atan2(f1[1], f1[0]), 0.8)
        # rótulos con los dos nombres
        puestos = 0
        for sa, sb in ((1, -1), (-1, 1), (1, 1), (-1, -1)):
            p = esquina(sa, sb, 1.0)
            if p is None or not plantar("poste_rotulo", p, math.atan2(u[1], u[0]), 0.9):
                continue
            z = float(altura(p[0], p[1]))
            for k, (nombre, d) in enumerate(((a, u), (b, v))):
                poner(f"rot_{lista_nombres[nombre]}", p[0], p[1], z + 3.02 + 0.19 * k, math.atan2(d[1], d[0]))
                tf = calles[nombre][0][2]
                if tf in ("FT", "TF"):
                    _, _, _, sale = calles[nombre][0]
                    viaje = d if (tf == "FT") == sale else -d
                    poner("sentido_unico", p[0], p[1], z + 2.55 - 0.34 * k, math.atan2(viaje[1], viaje[0]))
            puestos += 1
            if puestos >= (2 if semaforo else 1):
                break
        if semaforo:
            continue
        # STOP en los accesos de la calle menor
        for d, semi, tf, sale in calles[b]:
            viaje = None if tf not in ("FT", "TF") else (d if (tf == "FT") == sale else -d)
            llega = -d
            if viaje is not None and np.dot(viaje, llega) < 0.5:
                continue
            der = np.array((llega[1], -llega[0]))
            p = en_acera(node + d * (wa / sen + 3.0), der, 0.55, 0.8)
            if p is not None:
                plantar("stop", p, math.atan2(d[1], d[0]), 0.8)


def a_lo_largo():
    for prop, L, ancho in EJES.lista:
        if not calle_valida(prop):
            continue
        nombre, total = prop["full_street_name"], largo(L)
        avenida = nombre in AVENIDAS
        # farolas, alternando acera
        lado, t = rng.choice((1, -1)), rng.uniform(6, 14)
        while t < total - 3:
            c, d = en_linea(L, t)
            n = np.array((d[1], -d[0])) * lado
            p = en_acera(c, n, 0.55)
            if p is not None:
                plantar("farola", p, math.atan2(-n[1], -n[0]), 6.0)
            t += rng.uniform(27, 33) if not avenida else rng.uniform(22, 26)
            lado = -lado
        # señales de aparcamiento
        if int(prop.get("number_park_lanes") or 0):
            for lado in (1, -1):
                t = rng.uniform(12, 40)
                while t < total - 8:
                    c, d = en_linea(L, t)
                    n = np.array((d[1], -d[0])) * lado
                    p = en_acera(c, n, 0.4)
                    if p is not None:
                        plantar("no_aparcar", p, math.atan2(d[1], d[0]) + math.pi / 2 * 0, 1.0)
                    t += rng.uniform(45, 70)
        if nombre in COMERCIALES:
            for lado in (1, -1):
                t = 14.0
                while t < total - 14:
                    c, d = en_linea(L, t)
                    n = np.array((d[1], -d[0])) * lado
                    p = en_acera(c, n, 0.45, 0.8)
                    if p is not None:
                        plantar("parquimetro", p, math.atan2(-n[1], -n[0]), 0.8)
                    t += 6.4
        # paradas, buzones, cabinas y papeleras de avenida
        if avenida and total > 50:
            for lado in (1, -1):
                for malla, prob, dist, t in (("parada_bus", 0.3, 0.5, rng.uniform(14, 22)),
                                             ("buzon", 0.4, 0.7, rng.uniform(10, total - 10)),
                                             ("cabina", 0.16 if nombre in COMERCIALES else 0.06, 1.3, rng.uniform(10, total - 10)),
                                             ("papelera", 0.8, 0.65, rng.choice((9.0, total - 9)))):
                    if rng.random() > prob:
                        continue
                    c, d = en_linea(L, t)
                    n = np.array((d[1], -d[0])) * lado
                    p = en_acera(c, n, dist)
                    if p is not None:
                        plantar(malla, p, math.atan2(-n[1], -n[0]), 1.0)


def bocas():
    for h in HIDR:
        if np.abs(h).max() > 705:
            continue
        for r in (0.0, 0.4, 0.8, 1.2, 1.8, 2.5):
            angs = np.linspace(0, 2 * math.pi, 9)[:-1] if r else [0]
            p = next((q for a in angs if apto(q := h + r * np.array((math.cos(a), math.sin(a))), 0.5)), None)
            if p is not None:
                plantar("hidrante", p, rng.uniform(-math.pi, math.pi), 0.5)
                break


def postes_callejon():
    """Postes de madera y cable aéreo en los callejones traseros (sin fuente de época: seguro=false)."""
    for prop, L, ancho in EJES.lista:
        if prop.get("rw_type") != "10" or largo(L) < 40:
            continue
        previo, t = None, 4.0
        while t < largo(L) - 3:
            c, d = en_linea(L, t)
            n = np.array((d[1], -d[0]))
            p = next((q for k in (ancho / 2 + 0.25, ancho / 2 + 0.8, ancho / 2 + 1.4) if apto(q := c + n * k, 2)), None)
            if p is not None and plantar("poste_madera", p, math.atan2(d[1], d[0]), 2):
                if previo is not None:
                    v = p - previo[0]
                    dist = float(np.linalg.norm(v))
                    z = float(altura(p[0], p[1]))
                    if dist < 45 and abs(z - previo[1]) < 1.0:
                        poner("cable", previo[0][0], previo[0][1], (z + previo[1]) / 2, math.atan2(v[1], v[0]), dist / 30)
                previo = (p, float(altura(p[0], p[1])))
            t += 30


def encadenar(tramos):
    """Une polilíneas (puntos, clave) cuando una empieza donde acaba otra con la misma clave."""
    out = []
    pendientes = list(tramos)
    while pendientes:
        L, k = pendientes.pop()
        cambiado = True
        while cambiado:
            cambiado = False
            for i, (M, q) in enumerate(pendientes):
                if q != k:
                    continue
                if np.linalg.norm(L[-1] - M[0]) < 3:
                    L = np.vstack([L, M[1:]])
                elif np.linalg.norm(M[-1] - L[0]) < 3:
                    L = np.vstack([M, L[1:]])
                else:
                    continue
                pendientes.pop(i)
                cambiado = True
                break
        out.append((L, k))
    return out


def puente_puntos():
    d = json.loads((RAIZ / "salida/puente/trafico.json").read_text(encoding="utf-8"))
    return np.array([q for c in d["carriles"] for q in c["puntos"]], float)


def trafico():
    tramos = []
    for p, g in capa("ejes"):
        n = str(p.get("full_street_name"))
        if not (n in AVENIDAS and p.get("rw_type") == "1"):
            continue
        for L in lineas(g):
            if np.abs(L).max(1).min() > 760:
                continue
            tf, num = p.get("trafdir"), max(1, int(p.get("number_travel_lanes") or 1))
            ancho = float(p.get("streetwidth") or 30) * PIE
            for sentido in ([1] if tf == "FT" else [-1] if tf == "TF" else [1, -1]):
                carriles = num if tf in ("FT", "TF") else max(1, num // 2)
                tramos.append((L[::sentido], (n, carriles, tf in ("FT", "TF"), round(ancho), 0)))
    for v in autopistas():                       # las que van a ras de suelo, con el eje ya centrado en su calzada
        if v["nombre"] in ("BELT PKWY", "GOWANUS EXPY"):
            tramos.append((v["puntos"], (v["nombre"], v["carriles"], True, 0, v["ancho_carril"] if v["clase"] == "2" else 3.4)))
    alto = puente_puntos()
    out, k = [], 0
    for L, (nombre, carriles, unico, ancho, autopista) in encadenar(tramos):
        if largo(L) < 40:
            continue
        w = autopista if autopista else min(3.3, max(2.8, (ancho - 4.6) / (carriles if unico else 2 * carriles)))
        s = np.arange(0, largo(L), 12.0)
        pts = [en_linea(L, t) for t in np.append(s, largo(L))]
        for i in range(carriles):
            off = (i - (carriles - 1) / 2) * w if unico else (i + 0.5) * w
            q = np.array([c + np.array((d[1], -d[0])) * off for c, d in pts])
            q = q[(np.abs(q) <= 760).all(1)]
            if len(q) < 4:
                continue
            # lo que ya lleva la pieza del puente (accesos elevados) no se repite
            if nombre == "GOWANUS EXPY":
                lejos = np.array([np.linalg.norm(alto[:, :2] - c, axis=1).min() > 9 for c in q])
                if lejos.mean() < 0.7:
                    continue
                q = q[lejos]
            z = altura(q[:, 0], q[:, 1], bajo=bool(autopista))      # por debajo de los pasos, no por encima
            k += 1
            out.append({"id": f"calle_{nombre.replace(' ', '_')}_{k}", "nivel": "calle", "sentido": nombre,
                        "velocidad_kmh": 80 if autopista else 40,
                        "puntos": [[round(float(a), 2), round(float(b), 2), round(float(c) + 0.02, 2)] for (a, b), c in zip(q, z)]})
    (AQUI / "trafico.json").write_text(json.dumps({"unidades": "metros locales (geo.py), z de rodadura", "carriles": out},
                                                  separators=(",", ":")), encoding="utf-8")
    return out


def autopista_farolas(carriles):
    for c in carriles:
        if "BELT" not in c["id"] and "GOWANUS" not in c["id"]:
            continue
        L = np.array(c["puntos"])[:, :2]
        t = rng.uniform(5, 30)
        while t < largo(L) - 5:
            p, d = en_linea(L, t)
            n = np.array((d[1], -d[0]))
            q = en_acera(p, n, 0.9, 20.0)
            if q is not None:
                plantar("farola_autopista", q, math.atan2(-n[1], -n[0]), 20.0)
            t += 46


def paseo_farolas():
    """Las nueve farolas de fundición sobre el pretil del paseo, al sur del puente (sombras en foto2001; suelo_plano.py las mide)."""
    with np.load(AQUI.parent / "suelo/_trabajo/paseo.npz") as f:
        C, v, arco, sitios = f["C"], f["v"], f["arco"], f["farolas"]
    for s in sitios:
        c, n = (np.array([np.interp(s, arco, m[:, i]) for i in (0, 1)]) for m in (C, v))
        p = c - n * 0.46
        if np.abs(p).max() < 700:
            poner("farola_paseo", p[0], p[1], float(altura(*(c + n * 1.0))) + 1.07, math.atan2(n[1], n[0]))


def porticos(carriles):
    alto = puente_puntos()
    centros = []
    for p, g in capa("varios"):
        if p.get("descriptio") != "Sign_Gantry":
            continue
        for poli in anillos(g):
            r = poli[0]
            c = (r.max(0) + r.min(0)) / 2
            if np.abs(c).max() > 700:
                continue
            _, vec = np.linalg.eigh(np.cov((r - r.mean(0)).T))
            e = vec[:, 1]
            proy = (r - c) @ e
            centros.append((c, e, float(np.ptp(proy))))
    for extra in ((140, -494), (289, -592)):
        if not any(np.linalg.norm(c - extra) < 30 for c, _, _ in centros):
            centros.append((np.array(extra, float), None, 20.0))
    todos = np.vstack([np.array(c["puntos"]) for c in carriles] + [alto])
    datos = []
    for i, (c, e, luz) in enumerate(centros):
        d2 = np.linalg.norm(todos[:, :2] - c, axis=1)
        j = int(np.argmin(d2))
        # rumbo del carril más próximo
        mejor = None
        for cr in carriles + json.loads((RAIZ / "salida/puente/trafico.json").read_text(encoding="utf-8"))["carriles"]:
            q = np.array(cr["puntos"])[:, :2]
            k = int(np.argmin(np.linalg.norm(q - c, axis=1)))
            dk = float(np.linalg.norm(q[k] - c))
            if mejor is None or dk < mejor[0]:
                v = q[min(k + 1, len(q) - 1)] - q[max(k - 1, 0)]
                mejor = (dk, v / (np.linalg.norm(v) + 1e-9))
        viaje = mejor[1]
        if e is None or abs(np.dot(e, viaje)) > 0.6:
            e = np.array((-viaje[1], viaje[0]))
        luz = min(max(luz, 12.0), 30.0)
        normal = np.array((-e[1], e[0]))
        if np.dot(normal, viaje) > 0:
            normal, e = -normal, -e
        if NOMBRES[int(tipo(c[0], c[1]))] == "agua":           # los del tablero sobre el estrecho los lleva la pieza del puente
            continue
        suelo = float(altura(c[0], c[1]))
        elevado = bool(d2[j] < 12 and todos[j, 2] > suelo + 2.5)
        medios = [luz / 2, luz / 2]
        if not elevado:                                    # los pies salen de la calzada
            for s, sg in enumerate((1, -1)):
                k = medios[s]
                while k < luz / 2 + 14 and int(tipo(*(c + e * sg * k))) in PROHIBIDO:
                    k += 0.5
                medios[s] = k + 0.4
        z = float(todos[j, 2]) if elevado else suelo
        nombre = f"portico_{i}"
        datos.append({"nombre": nombre, "a": round(medios[0], 2), "b": round(medios[1], 2), "panel": i % 4,
                      "elevado": elevado})
        giro = math.atan2(normal[1], normal[0])
        poner(nombre, c[0], c[1], z, giro)
    (AQUI / "porticos.json").write_text(json.dumps(datos, indent=1), encoding="utf-8")


def nombres():
    vistos = sorted({p["full_street_name"] for p, L, a in EJES.lista if calle_valida(p)})
    out = {n: n.replace(" ", "_") for n in vistos}
    (AQUI / "nombres.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def escribir():
    colision = {"hidrante": "caja", "buzon": "caja", "cabina": "caja", "papelera": "caja", "parquimetro": "caja",
                "cable": "ninguna", "sentido_unico": "ninguna"}
    mallas = {}
    for m in INST:
        col = "ninguna" if m.startswith("rot_") else colision.get(m, "compleja")
        lejos = 250 if m.startswith("rot_") or m in ("sentido_unico", "no_aparcar", "parquimetro", "papelera") else 0
        mallas[m] = {"lods": 3, "colision": col, "sombra": m != "cable", "distancia_max": lejos}
    (AQUI / "instancias.json").write_text(json.dumps({"seguro": False, "nota": "posiciones deducidas de ejes, bordillos e hidrantes; rótulos de salida, parquímetros, buzones, cabinas, paradas y postes de callejón sin fuente de 1980. Orden: vehiculos/colocar.py, colocar.py, texturas.py, gen.py", "mallas": mallas, "instancias": INST}, separators=(",", ":")),
                                          encoding="utf-8")


def despejar_carriles(carriles):
    """Quita los aparcados que un carril atravesaría (se corre después de vehiculos/colocar.py)."""
    f = AQUI.parent / "vehiculos/instancias.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    pts = []
    for c in carriles:
        L = np.array(c["puntos"])[:, :2]
        pts += [en_linea(L, t)[0] for t in np.arange(0, largo(L), 1.0)]
    pts = np.array(pts)
    for n, lista in d["instancias"].items():
        vale = [np.linalg.norm(pts - i[:2], axis=1).min() >= 1.75 for i in lista]
        d["instancias"][n] = [i for i, v in zip(lista, vale) if v]
        d["colores"][n] = [c for c, v in zip(d["colores"][n], vale) if v]
    f.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")


def comprobar():
    d = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))["instancias"]
    elevados = {p["nombre"] for p in json.loads((AQUI / "porticos.json").read_text(encoding="utf-8")) if p["elevado"]}
    mal = {}
    for m, lista in d.items():
        if m.startswith(("rot_", "portico_")) or m in ("cable", "sentido_unico"):
            continue
        for x, y, *_ in lista:
            if int(tipo(x, y)) == CALZADA:
                mal[m] = mal.get(m, 0) + 1
    for p in json.loads((AQUI / "porticos.json").read_text(encoding="utf-8")):
        if p["nombre"] in elevados:
            continue
        x, y, _, g, _ = d[p["nombre"]][0]
        g = math.radians(g)
        e = np.array((math.sin(g), -math.cos(g)))
        for k in (p["a"], -p["b"]):
            if int(tipo(*(np.array((x, y)) + e * k))) == CALZADA:
                mal[p["nombre"]] = mal.get(p["nombre"], 0) + 1
    coches = json.loads((AQUI.parent / "vehiculos/instancias.json").read_text(encoding="utf-8"))["instancias"]
    pos = np.array([i[:2] for v in coches.values() for i in v])
    carriles = json.loads((AQUI / "trafico.json").read_text(encoding="utf-8"))["carriles"]
    roces = 0
    for c in carriles:
        L = np.array(c["puntos"])[:, :2]
        for t in np.arange(0, largo(L), 3.0):
            roces += bool(np.linalg.norm(pos - en_linea(L, t)[0], axis=1).min() < 1.7)
    print({m: len(v) for m, v in d.items() if not m.startswith("rot_")}, "rótulos",
          sum(len(v) for m, v in d.items() if m.startswith("rot_")))
    print("postes en calzada:", mal or 0, "| carriles", len(carriles), "puntos de carril sobre un aparcado:", roces)
    return not mal


if __name__ == "__main__":
    if "--comprobar" not in sys.argv:
        noms = nombres()
        esquinas(noms)
        a_lo_largo()
        bocas()
        postes_callejon()
        carriles = trafico()
        autopista_farolas(carriles)
        paseo_farolas()
        porticos(carriles)
        despejar_carriles(carriles)
        escribir()
    sys.exit(0 if comprobar() else 1)
