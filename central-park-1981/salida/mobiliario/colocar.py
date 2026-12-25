"""python -X utf8 colocar.py : coloca el mobiliario (y la gente, si gente.json existe) sobre el suelo de 1981
y escribe instancias.json y materiales.json. Copia a esta carpeta lo que se aprovecha de la calle de Verrazano 1980.
Se puede repetir: la semilla es fija."""
import json
import math
import shutil
import struct
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import geo      # noqa: E402
import suelo    # noqa: E402

rng = np.random.default_rng(1981)
VERRA = Path("D:/dev/verrazano-1980/salida/calle")


# ------------------------------------------------------------------ lo de Verrazano (leer y copiar)
def renombrar_glb(origen, destino, prefijo="mob_"):
    d = origen.read_bytes()
    n = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20 + n])
    for m in j.get("materials", []):
        if not m["name"].startswith(prefijo):
            m["name"] = prefijo + m["name"]
    s = json.dumps(j, separators=(",", ":")).encode()
    s += b" " * (-len(s) % 4)
    resto = d[20 + n:]
    destino.write_bytes(d[:8] + struct.pack("<I", 20 + len(s) + len(resto)) + struct.pack("<I", len(s)) + d[16:20] + s + resto)


def copiar_calle():
    mats = json.loads((VERRA / "materiales.json").read_text(encoding="utf-8"))
    out = {}
    for pieza in ("semaforo", "buzon", "cabina", "hidrante"):
        for suf in ("", "_lod1", "_lod2"):
            renombrar_glb(VERRA / f"{pieza}{suf}.glb", AQUI / f"{pieza}{suf}.glb")
    for k, v in mats.items():
        v = dict(v)
        for c in ("color", "normal", "rugosidad"):
            if isinstance(v.get(c), str):
                nuevo = "tex/v_" + Path(v[c]).name
                shutil.copyfile(VERRA / v[c], AQUI / nuevo)
                v[c] = nuevo
        out["mob_" + k] = v
    return out


# ------------------------------------------------------------------ tipos de suelo
T = {n: i for i, n in enumerate(suelo.NOMBRES)}
PAVIMENTO = [T[n] for n in ("senda", "acera_hex", "losa", "hormigon", "adoquin")]
ANDAR = [T[n] for n in ("senda", "acera_hex", "losa", "hormigon")]
BLANDO = [T[n] for n in ("cesped", "tierra", "bosque", "pradera", "arena")]
VETADO = [T[n] for n in ("agua", "calzada", "edificio", "muro", "escalera", "bordillo")] + [255]


def tipos(p):
    p = np.atleast_2d(p)
    return suelo.tipo(p[:, 0], p[:, 1])


def alturas(p):
    p = np.atleast_2d(p)
    return np.atleast_1d(suelo.altura(p[:, 0], p[:, 1]))


def local(lat, lon):
    x, y = geo.a_local(lon, lat)
    return np.array([float(x), float(y)])


def en_zona(p, margen=0.0):
    a, b = suelo.ab(p[0], p[1])
    return abs(float(b)) < 468 + margen and -1085 - margen < float(a) < 1085 + margen


# sitios que ponen otras piezas (explanadas, monumentos): (lat, lon, radio en m)
AJENO = [(40.77268, -73.97103, 32), (40.77375, -73.97105, 45), (40.77432, -73.97083, 30), (40.76409, -73.97358, 15),
         (40.76807, -73.98190, 14), (40.76825, -73.98100, 9), (40.77964, -73.96540, 14), (40.77892, -73.96668, 7),
         (40.76481, -73.97306, 7), (40.77504, -73.96653, 6), (40.77125, -73.96639, 5), (40.77470, -73.97271, 9)]
AJENO = [(local(a, b), r) for a, b, r in AJENO]
ESTATUAS = [(40.76980, -73.97237), (40.77014, -73.97234), (40.77019, -73.97257), (40.77066, -73.97214),
            (40.77038, -73.97315), (40.77251, -73.97252), (40.77314, -73.96844), (40.76996, -73.97101), (40.77376, -73.97644)]
AJENO += [(local(a, b), 2.5) for a, b in ESTATUAS]


def ajeno(p):
    return any(math.hypot(p[0] - c[0], p[1] - c[1]) < r for c, r in AJENO)


# ------------------------------------------------------------------ rejilla de lo ya puesto
class Rejilla:
    def __init__(self, paso=4.0):
        self.paso, self.g = paso, {}

    def poner(self, p, r):
        self.g.setdefault((int(p[0] // self.paso), int(p[1] // self.paso)), []).append((p[0], p[1], r))

    def libre(self, p, r):
        i, j = int(p[0] // self.paso), int(p[1] // self.paso)
        for a in (i - 1, i, i + 1):
            for b in (j - 1, j, j + 1):
                for x, y, s in self.g.get((a, b), ()):
                    if (p[0] - x) ** 2 + (p[1] - y) ** 2 < (r + s) ** 2:
                        return False
        return True


OCUPA = Rejilla()
troncos = json.loads((AQUI.parent / "arboles" / "instancias.json").read_text(encoding="utf-8"))["instancias"]
for nombre, lista in troncos.items():
    if any(k in nombre for k in ("hierba", "hoja", "junco", "enea", "flor", "mata")):
        continue
    r = 0.45 if "arbusto" not in nombre and "seto" not in nombre else 0.6
    for i in lista:
        OCUPA.poner((i[0], i[1]), r)

INST, NOTA = {}, {}


def poner(malla, x, y, z, giro, escala=1.0):
    INST.setdefault(malla, []).append([round(float(x), 3), round(float(y), 3), round(float(z), 3),
                                       round(math.degrees(giro) % 360, 2), round(float(escala), 3)])


def huella(p, giro, hx, hy):
    """Nueve puntos de la base (hx hacia el frente, hy a lo largo)."""
    c, s = math.cos(giro), math.sin(giro)
    q = [(i * hx, j * hy) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    return np.array([(p[0] + a * c - b * s, p[1] + a * s + b * c) for a, b in q])


# base de cada malla: (medio fondo, medio largo, radio de reserva, suelos admitidos, desnivel máximo)
NO_VETADO = [i for i in range(len(suelo.NOMBRES)) if i not in VETADO]
BASE = {
    "banco": (0.31, 1.15, 0.7, NO_VETADO, 0.14), "farola": (0.22, 0.22, 0.4, NO_VETADO, 0.2),
    "farola_avenida": (0.2, 0.2, 0.4, NO_VETADO, 0.2), "fuente_beber": (0.3, 0.3, 0.5, NO_VETADO, 0.12),
    "bidon": (0.29, 0.29, 0.32, NO_VETADO, 0.1), "cesta": (0.29, 0.29, 0.32, NO_VETADO, 0.1),
    "semaforo": (0.17, 0.17, 0.4, NO_VETADO, 0.2), "buzon": (0.28, 0.28, 0.45, NO_VETADO, 0.1),
    "cabina": (0.4, 0.4, 0.6, NO_VETADO, 0.1), "hidrante": (0.18, 0.18, 0.3, NO_VETADO, 0.15),
    "quiosco": (0.65, 1.3, 1.6, NO_VETADO, 0.12), "carrito": (0.45, 0.8, 1.2, NO_VETADO, 0.12),
    "caseta": (0.9, 1.0, 1.5, NO_VETADO, 0.15), "bici": (0.85, 0.2, 0.6, NO_VETADO, 0.12),
    "coche_caballos": (0.8, 1.6, 1.9, NO_VETADO + [T["calzada"], T["adoquin"]], 0.2),
}


def base_de(malla):
    if malla.startswith("banco"):
        return BASE["banco"]
    if malla.startswith("farola") and malla != "farola_avenida":
        return BASE["farola"]
    if malla.startswith("senal") or malla.startswith("rotulo"):
        return (0.2, 0.35, 0.4, NO_VETADO, 0.15)
    return BASE.get(malla, (0.2, 0.2, 0.3, NO_VETADO, 0.15))


def en_medio(p):
    """Con pavimento por los ocho lados a 1,8 m: estorbaría el paso."""
    a = np.linspace(0, 2 * math.pi, 8, endpoint=False)
    q = np.vstack([p, np.asarray(p) + 1.5 * np.column_stack([np.cos(a), np.sin(a)])])
    return bool(np.isin(tipos(q), ANDAR).all())


def plantar(malla, p, giro, blando=False, sep=True, ajenos=True, escala=1.0):
    """Pone una pieza de pie si la base cae en suelo admitido, sin desnivel ni choques. Devuelve True si la pone."""
    hx, hy, r, suelos, desn = base_de(malla)
    if not en_zona(p, 25) or (ajenos and ajeno(p)):
        return False
    q = huella(p, giro, hx, hy)
    t = tipos(q)
    if not np.isin(t, suelos).all() or (blando and not np.isin(t, BLANDO).all()):
        return False
    z = alturas(q)
    if z.max() - z.min() > desn:
        return False
    if en_medio(p) and not malla.startswith("coche"):
        return False
    puntos = [p]
    if hy > 0.6:                                      # las piezas largas reservan tres círculos
        c, s = math.cos(giro), math.sin(giro)
        puntos = [np.array((p[0] - k * s, p[1] + k * c)) for k in (-hy * 0.65, 0, hy * 0.65)]
        r = max(hx, hy * 0.35) + 0.05
    if sep and not all(OCUPA.libre(a, r) for a in puntos):
        return False
    for a in puntos:
        OCUPA.poner(a, r)
    poner(malla, p[0], p[1], float(z.min()) + 0.3 * float(np.median(z) - z.min()), giro, escala)
    return True


# ------------------------------------------------------------------ OSM
OSM = json.loads((geo.DL / "osm.json").read_text(encoding="utf-8"))


def via_xy(v):
    q = np.array([OSM["nodos"][n] for n in v["nodos"] if n in OSM["nodos"]], float)
    if len(q) < 2:
        return None
    x, y = geo.a_local(q[:, 0], q[:, 1])
    return np.column_stack([x, y])


def remuestrear(L, paso):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    if d[-1] < paso:
        return
    for s in np.arange(paso / 2, d[-1], paso):
        i = min(np.searchsorted(d, s, "right") - 1, len(L) - 2)
        t = L[i + 1] - L[i]
        t = t / (np.linalg.norm(t) + 1e-9)
        yield s, L[i] + t * (s - d[i]), t


def borde(p, n, suelos, maximo=18.0, paso=0.25):
    """Distancia desde p hacia n hasta salir de `suelos`; None si no se sale antes de `maximo`."""
    ds = np.arange(0, maximo, paso)
    fuera = ~np.isin(tipos(p + n * ds[:, None]), suelos)
    if not fuera.any():
        return None
    return float(ds[fuera.argmax()])


PUNTOS = []
for e in OSM["puntos"]:
    PUNTOS.append((local(e["lat"], e["lon"]), e["tags"]))


def puntos_de(clave, valor):
    return [p for p, t in PUNTOS if t.get(clave) == valor and en_zona(p, 25)]


CALZADAS_PARQUE, SENDAS, AVENIDAS = [], [], []
NOMBRES_CALZADA = ("East Drive", "West Drive", "Center Drive", "Terrace Drive", "Transverse")
for v in OSM["vias"]:
    t, n = v["tags"], v["tags"].get("name", "")
    h = t.get("highway")
    if not h or t.get("tunnel") == "yes" or t.get("indoor") == "yes":
        continue
    L = via_xy(v)
    if L is None or not any(en_zona(p, 40) for p in L):
        continue
    if any(k in n for k in NOMBRES_CALZADA):
        CALZADAS_PARQUE.append((n, L))
    elif n in ("5th Avenue", "Central Park West", "Central Park South", "West 59th Street"):
        AVENIDAS.append((n, L))
    elif h in ("footway", "path", "pedestrian") and t.get("footway") not in ("crossing", "sidewalk") and not t.get("bridge"):
        SENDAS.append((n, L))

# ------------------------------------------------------------------ bancos
VAR_BANCO = ["banco", "banco_viejo", "banco_pintado", "banco_pintado2", "banco_roto", "banco_roto2",
             "banco_hierro", "banco_hierro_viejo", "banco_mundial"]
P_BANCO = [0.34, 0.2, 0.09, 0.07, 0.07, 0.04, 0.12, 0.06, 0.01]
P_MALL = [0.42, 0.24, 0.12, 0.09, 0.08, 0.05, 0.0, 0.0, 0.0]
BANCOS = []      # (p, giro, malla) para sentar gente
LARGO_BANCO = 2.45


def banco(p, giro, probs=P_BANCO, **kw):
    malla = str(rng.choice(VAR_BANCO, p=np.array(probs) / sum(probs)))
    if plantar(malla, p, giro, **kw):
        BANCOS.append((np.array(p, float), giro, malla))
        return True
    return False


def banco_al_borde(p, n, suelos=PAVIMENTO, **kw):
    """Desde el paseo en p hacia n: banco justo fuera del pavimento, mirando al paseo."""
    d = borde(p, n, suelos)
    if d is None or d < 0.6:
        return False
    for extra in (0.36, 0.6):
        q = p + n * (d + extra)
        if np.isin(tipos(huella(q, math.atan2(-n[1], -n[0]), 0.3, 1.15)), BLANDO + PAVIMENTO).all():
            if banco(q, math.atan2(-n[1], -n[0]), **kw):
                return True
    return False


def mall():
    a, b = local(40.76975, -73.97268), local(40.77250, -73.97125)
    for s, p, t in remuestrear(np.array([a, b]), LARGO_BANCO + 0.03):
        if int(s / LARGO_BANCO) % 11 == 10:           # paso cada diez bancos
            continue
        for lado in (1, -1):
            n = np.array((-t[1], t[0])) * lado
            banco_al_borde(p, n, probs=P_MALL)


def estanque(nombre, paso, hasta, probs=P_BANCO):
    """Bancos alrededor de un estanque, en el lado de fuera del paseo, mirando al agua."""
    for v in OSM["vias"]:
        if v["tags"].get("name") != nombre or v["tags"].get("natural") != "water":
            continue
        L = via_xy(v)
        c = L.mean(axis=0)
        for s, p, t in remuestrear(L, paso):
            n = np.array((-t[1], t[0]))
            if np.dot(n, p - c) < 0:
                n = -n
            ds = np.arange(0.5, hasta, 0.25)
            anda = np.isin(tipos(p + n * ds[:, None]), ANDAR)
            if not anda.any():
                continue
            i = anda.argmax()
            fin = (~anda[i:]).argmax()
            if fin == 0:
                continue
            q = p + n * (ds[i + fin] - 0.4)
            banco(q, math.atan2(-n[1], -n[0]), probs)


def perimetro():
    """En las aceras de hexágonos, de espaldas a la tapia del parque y mirando a la calle."""
    for lado in (1, -1):                               # +1 Quinta Avenida, -1 Central Park West
        for a in np.arange(-1070, 1070, LARGO_BANCO + 0.05):
            if (a // 42) % 4 == 3:
                continue
            bs = np.arange(480, 390, -0.25) * lado
            x, y = suelo.xy(np.full(bs.shape, a), bs)
            t = suelo.tipo(x, y)
            hex_ = t == T["acera_hex"]
            if not hex_.any():
                continue
            i = hex_.argmax()
            j = i + (~hex_[i:]).argmax()
            if j - i < 12:                             # acera de menos de 3 m
                continue
            b = bs[j - 1] + 0.42 * lado
            p = np.array(suelo.xy(a, b), float)
            n = suelo.W * lado
            banco(p, math.atan2(n[1], n[0]))
    for b in np.arange(-440, 440, LARGO_BANCO + 0.05):    # calle 59
        if (b // 38) % 3 == 2:
            continue
        a_ = np.arange(-1100, -1000, 0.25)
        x, y = suelo.xy(a_, np.full(a_.shape, b))
        hex_ = suelo.tipo(x, y) == T["acera_hex"]
        if not hex_.any():
            continue
        i = hex_.argmax()
        j = i + (~hex_[i:]).argmax()
        if j - i < 12:
            continue
        p = np.array(suelo.xy(a_[j - 1] - 0.42, b), float)
        banco(p, math.atan2(-suelo.U[1], -suelo.U[0]))


def bancos_osm():
    for p in puntos_de("amenity", "bench"):
        for r, k in ((0, 0), (1.2, 8), (2.4, 12)):
            hecho = False
            for i in range(k or 1):
                q = p + r * np.array((math.cos(i * 6.283 / (k or 1)), math.sin(i * 6.283 / (k or 1))))
                if not np.isin(tipos(q), BLANDO + PAVIMENTO)[0]:
                    continue
                # mira hacia el pavimento más cercano
                mejor = None
                for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                    n = np.array((math.cos(a), math.sin(a)))
                    anda = np.isin(tipos(q + n * np.arange(0.4, 6, 0.25)[:, None]), ANDAR)
                    if anda.any() and (mejor is None or anda.argmax() < mejor[0]):
                        mejor = (anda.argmax(), a)
                if mejor and banco(q, mejor[1]):
                    hecho = True
                    break
            if hecho:
                break


def bancos_sendas():
    for nombre, L in SENDAS:
        siguiente = float(rng.uniform(5, 30))
        lado = 1
        for s, p, t in remuestrear(L, 1.0):
            if s < siguiente or not np.isin(tipos(p), ANDAR)[0]:
                continue
            n = np.array((-t[1], t[0])) * lado
            lado = -lado
            grupo = int(rng.integers(1, 6))
            for k in range(grupo):
                banco_al_borde(p + t * k * (LARGO_BANCO + 0.08), n)
            siguiente = s + grupo * LARGO_BANCO + float(rng.uniform(16, 46))


# ------------------------------------------------------------------ farolas
FAROLAS = Rejilla(20.0)


def farola_en(p, sep=11.0, giro=None):
    malla = "farola_rota" if rng.random() < 0.16 else "farola"
    if not FAROLAS.libre(p, sep / 2):
        return False
    if plantar(malla, p, float(rng.uniform(0, 6.28)) if giro is None else giro):
        FAROLAS.poner(p, sep / 2)
        return True
    return False


def farolas_parque():
    for p in puntos_de("highway", "street_lamp"):
        for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (0, 2)):
            if farola_en(p + d, 8):
                break
    for nombre, L in SENDAS:
        lado = 1
        for s, p, t in remuestrear(L, 27.0):
            if not np.isin(tipos(p), ANDAR)[0]:
                continue
            n = np.array((-t[1], t[0])) * lado
            lado = -lado
            d = borde(p, n, PAVIMENTO, 12)
            if d is None:
                continue
            for extra in (0.5, 0.9, 1.4):
                if farola_en(p + n * (d + extra), 17):
                    break


def farolas_calzada():
    for lista, paso, ambos in ((CALZADAS_PARQUE, 36.0, False), (AVENIDAS, 34.0, True)):
        for nombre, L in lista:
            lado = 1
            for s, p, t in remuestrear(L, paso):
                if not np.isin(tipos(p), [T["calzada"], T["adoquin"]])[0]:
                    continue
                for l in ((1, -1) if ambos else (lado,)):
                    n = np.array((-t[1], t[0])) * l
                    d = borde(p, n, [T["calzada"], T["adoquin"]], 20)
                    if d is None:
                        continue
                    q = p + n * (d + 0.7)
                    if FAROLAS.libre(q, 9) and plantar("farola_avenida", q, math.atan2(-n[1], -n[0])):
                        FAROLAS.poner(q, 9)
                lado = -lado


# ------------------------------------------------------------------ vallas
def modulo_valla(malla, p, t, largo, suelos=BLANDO, desn=0.2, libre=True):
    """Tramo de valla a lo largo de t (eje y de la malla), centrado en p."""
    giro = math.atan2(t[1], t[0]) - math.pi / 2
    n = np.array((-t[1], t[0])) * 0.3
    q = np.array([p + t * k * largo / 2 + n * j for k in (-1, -0.5, 0, 0.5, 1) for j in (-1, 0, 1)])
    if not en_zona(p) or ajeno(p) or not np.isin(tipos(q), suelos).all():
        return False
    z = alturas(q[1::3])
    if z.max() - z.min() > desn or (libre and not OCUPA.libre(p, 0.15)):
        return False
    for k in np.arange(-largo / 2 + 0.3, largo / 2, 0.6):
        OCUPA.poner(p + t * k, 0.12)
    poner(malla, p[0], p[1], float(z.min()) + min(0.06, float(z.max() - z.min()) / 3), giro)
    return True


def cadena(malla, L, largo, desplaza=0.0, fuera_de=None, tramo=None, **kw):
    n_puestos = 0
    for s, p, t in remuestrear(L, largo):
        if tramo and not tramo(s):
            continue
        if desplaza:
            n = np.array((-t[1], t[0]))
            if fuera_de is not None and np.dot(n, p - fuera_de) < 0:
                n = -n
            p = p + n * desplaza
        n_puestos += modulo_valla(malla, p, t, largo, **kw)
    return n_puestos


def sheep_meadow():
    for v in OSM["vias"]:
        if v["tags"].get("name") != "Sheep Meadow":
            continue
        L = via_xy(v)
        c = L.mean(axis=0)
        cadena("valla_malla", L, 3.0, -0.7, c, suelos=BLANDO + [T["roca"]], desn=0.45, libre=False)
        carteles = 0
        for s, p, t in remuestrear(L, 170.0):
            n = np.array((-t[1], t[0]))
            if np.dot(n, p - c) < 0:
                n = -n
            if plantar("cartel_ogg", p - n * 0.95, math.atan2(n[1], n[0]), sep=False):
                carteles += 1
        NOTA["carteles_ogg"] = carteles


def barandillas_drive():
    for nombre, L in CALZADAS_PARQUE:
        if "Transverse" in nombre:
            continue
        for lado in (1, -1):
            for s, p, t in remuestrear(L, 2.4):
                if math.sin(s / 37.0 + lado * 2 + len(L)) < 0.0:
                    continue
                n = np.array((-t[1], t[0])) * lado
                d = borde(p, n, [T["calzada"], T["adoquin"]], 16)
                if d is None or d < 1:
                    continue
                modulo_valla("barandilla_madera", p + n * (d + 0.55), t, 2.4, desn=0.3)


def aros_mall():
    a, b = local(40.76975, -73.97268), local(40.77250, -73.97125)
    for s, p, t in remuestrear(np.array([a, b]), 0.6):
        for lado in (1, -1):
            n = np.array((-t[1], t[0])) * lado
            if int(s / 0.6) % 4 == 0:
                d0 = borde(p, n, PAVIMENTO)
                aros_mall.d[lado] = d0
            d = aros_mall.d.get(lado)
            if d is not None and d > 0.6:
                modulo_valla("aro", p + n * (d + 1.15), t, 0.6, desn=0.12)


aros_mall.d = {}


def orilla(nombre, malla, largo, desplaza, tramo, suelos=BLANDO):
    for v in OSM["vias"]:
        if v["tags"].get("name") == nombre and v["tags"].get("natural") == "water":
            L = via_xy(v)
            return cadena(malla, L, largo, desplaza, L.mean(axis=0), tramo, suelos=suelos, desn=0.3)
    return 0


def great_lawn_nieve():
    for v in OSM["vias"]:
        if v["tags"].get("name") == "The Great Lawn":
            cadena("valla_nieve", via_xy(v), 2.0, 0.0, tramo=lambda s: (s // 55) % 3 == 0, desn=0.2)


# ------------------------------------------------------------------ carril de recreo: señales de bicicleta (1979-1980)
def senales_bici():
    a72 = float(suelo.ab(*local(40.77560, -73.97270))[0]) - 60
    hechas = Rejilla(60.0)
    for nombre, L in CALZADAS_PARQUE:
        if nombre not in ("East Drive", "West Drive"):
            continue
        for s, p, t in remuestrear(L, 12.0):
            if float(suelo.ab(*p)[0]) < a72 or not hechas.libre(p, 70):
                continue
            avance = t if float(np.dot(t, suelo.U)) > 0 else -t          # hacia el norte
            if nombre == "West Drive":
                avance = -avance
            izq = np.array((-avance[1], avance[0]))                     # el carril es el izquierdo
            d = borde(p, izq, [T["calzada"], T["adoquin"]], 16)
            if d is None or d < 1:
                continue
            q = p + izq * (d + 0.6)
            if plantar("senal_bici", q, math.atan2(-avance[1], -avance[0])):   # mira a quien llega
                hechas.poner(p, 70)


# ------------------------------------------------------------------ lo demás
def acera_cerca(p, suelos=("acera_hex",), rmin=1.0, rmax=22.0):
    """Punto de acera más próximo a p con medio metro de margen."""
    ids = [T[s] for s in suelos]
    for r in np.arange(rmin, rmax, 0.5):
        a = np.linspace(0, 2 * math.pi, int(12 + r * 5), endpoint=False)
        q = p + r * np.column_stack([np.cos(a), np.sin(a)])
        ok = np.isin(tipos(q), ids)
        for i in np.flatnonzero(ok):
            if np.isin(tipos(huella(q[i], 0, 0.6, 0.6)), ids).all():
                return q[i]
    return None


def junto(p, malla, rmax=8.0, blando=False, hacia=ANDAR, **kw):
    """Pone la malla cerca de p, mirando al pavimento."""
    for r in np.arange(0, rmax, 0.6):
        for a in np.linspace(0, 6.283, int(1 + r * 5), endpoint=False):
            q = p + r * np.array((math.cos(a), math.sin(a)))
            mejor = None
            for g in np.linspace(0, 2 * math.pi, 12, endpoint=False):
                n = np.array((math.cos(g), math.sin(g)))
                anda = np.isin(tipos(q + n * np.arange(0.4, 7, 0.3)[:, None]), hacia)
                if anda.any() and (mejor is None or anda.argmax() < mejor[0]):
                    mejor = (anda.argmax(), g)
            if mejor and plantar(malla, q, mejor[1], blando=blando, **kw):
                return True
    return False


def senales_calle():
    for p in puntos_de("highway", "traffic_signals"):
        q = acera_cerca(p, rmin=2)
        if q is not None:
            d = p - q
            plantar("semaforo", q, math.atan2(d[1], d[0]) - math.pi / 4)
    calles = {}
    for v in OSM["vias"]:
        n = v["tags"].get("name")
        if n and v["tags"].get("highway"):
            calles.setdefault(n, set()).update(v["nodos"])
    for malla, a, b in (("rotulo_59_5", "5th Avenue", "West 59th Street"), ("rotulo_cps", "5th Avenue", "Central Park South"),
                        ("rotulo_72w", "Central Park West", "West 72nd Street"), ("rotulo_72e", "5th Avenue", "East 72nd Street"),
                        ("rotulo_81w", "Central Park West", "West 81st Street"), ("rotulo_79e", "5th Avenue", "East 79th Street"),
                        ("rotulo_65w", "Central Park West", "West 65th Street")):
        comunes = [n for n in calles.get(a, set()) & calles.get(b, set()) if n in OSM["nodos"]]
        if not comunes:
            NOTA.setdefault("rotulos_sin_cruce", []).append(malla)
            continue
        lon, lat = OSM["nodos"][comunes[0]]
        c0, giro, puesto = local(lat, lon), math.atan2(suelo.U[1], suelo.U[0]), False
        for r in np.arange(6, 45, 1.0):
            for g in np.linspace(0, 6.283, int(r * 4), endpoint=False):
                q = c0 + r * np.array((math.cos(g), math.sin(g)))
                if tipos(q)[0] == T["acera_hex"] and plantar(malla, q, giro, ajenos=False):
                    puesto = True
                    break
            if puesto:
                break
        if not puesto:
            NOTA.setdefault("rotulos_sin_sitio", []).append((malla, [round(float(v)) for v in c0]))
    for p in puntos_de("emergency", "fire_hydrant"):
        q = acera_cerca(p, rmin=0)
        if q is not None:
            plantar("hidrante", q, float(rng.uniform(0, 6.28)))
    bocas, cont = Rejilla(70.0), 0
    for nombre, L in AVENIDAS:                          # bocas, buzones y cabinas de la acera del parque
        for s, p, t in remuestrear(L, 9.0):
            if not bocas.libre(p, 30):
                continue
            n = np.array((-t[1], t[0]))
            if float(np.dot(n, p)) > 0:                     # hacia el parque (el origen está en su centro)
                n = -n
            d = borde(p, n, [T["calzada"], T["adoquin"]], 20)
            if d is None:
                continue
            giro = math.atan2(-n[1], -n[0])
            q = p + n * (d + 0.75)
            if np.isin(tipos(q), [T["acera_hex"]])[0]:
                bocas.poner(p, 30)
                cont += 1
                plantar("hidrante", q, giro)
                if cont % 3 == 0:
                    plantar("buzon", q + t * 7 + n * 0.3, giro)
                if cont % 4 == 1:
                    plantar("cabina", q - t * 9 + n * 0.5, giro)


def fuentes_y_papeleras():
    n_f = 0
    for p in puntos_de("amenity", "drinking_water"):
        n_f += junto(p, "fuente_beber", 6)
    for p in puntos_de("amenity", "waste_basket"):
        junto(p, "bidon" if rng.random() < 0.6 else "cesta", 4)
    for p, giro, malla in BANCOS:
        if rng.random() < 0.13:
            c, s = math.cos(giro), math.sin(giro)
            lado = 1.55 if rng.random() < 0.5 else -1.55
            q = p + np.array((-s, c)) * lado
            plantar("bidon" if rng.random() < 0.65 else "cesta", q, float(rng.uniform(0, 6.28)))
    NOTA["fuentes"] = n_f


ENTRADAS = [(40.76445, -73.97335), (40.76495, -73.97295), (40.76640, -73.97555), (40.76795, -73.98140), (40.77565, -73.97615),
            (40.77445, -73.96770), (40.77920, -73.96370), (40.78130, -73.97150), (40.77210, -73.97910), (40.76940, -73.97090),
            (40.77250, -73.96560), (40.78310, -73.96010)]


def puestos():
    for k, (la, lo) in enumerate(ENTRADAS):
        p = local(la, lo)
        junto(p, "senal_parks", 14, ajenos=False)
        junto(p + (6, 4), "bidon", 10)
        if k % 2 == 0:
            junto(p + (-5, 3), "carrito", 14, ajenos=False)
    for la, lo in ((40.77395, -73.96700), (40.77240, -73.97140), (40.78000, -73.96380), (40.77060, -73.97240)):
        junto(local(la, lo), "carrito", 14)
    for la, lo in ((40.76450, -73.97300), (40.76660, -73.97640), (40.77880, -73.96350)):
        q = acera_cerca(local(la, lo), rmin=0, rmax=40)
        if q is not None:
            junto(q, "quiosco", 12, hacia=[T["acera_hex"], T["calzada"]], ajenos=False)
    for la, lo in ((40.77540, -73.97560), (40.77440, -73.96780), (40.76900, -73.97500)):
        junto(local(la, lo), "caseta", 15)
    for la, lo in ((40.77330, -73.97660), (40.78080, -73.96990), (40.77560, -73.96620)):
        junto(local(la, lo), "senal_parrillas", 15)
    kerbs, hechas = local(40.77412, -73.96668), 0
    for k in range(60):
        if hechas >= 6:
            break
        q = kerbs + np.array((suelo.U[0], suelo.U[1])) * ((k % 12) - 6) * 2.6 + suelo.W * (-(k // 12) * 2.0)
        if np.isin(tipos(huella(q, 0, 0.3, 0.3)), NO_VETADO).all() and OCUPA.libre(q, 1.0):
            OCUPA.poner(q, 0.5)
            poner("sombrilla_cafe", q[0], q[1], float(alturas(q)[0]), float(rng.uniform(0, 6.28)))
            hechas += 1
    pond = local(40.76610, -73.97400)
    junto(pond, "cartel_pond", 40)
    junto(local(40.76760, -73.97420), "cartel_obras", 30)


def coches_caballos():
    """Fila junto al bordillo del parque en la calle 59 y en Grand Army Plaza (F036, F070)."""
    hechos = 0
    for nombre, L in AVENIDAS:
        if nombre not in ("Central Park South", "West 59th Street"):
            continue
        for s, p, t in remuestrear(L, 6.2):
            if hechos >= 9:
                break
            a, b = suelo.ab(*p)
            if not (200 < float(b) < 420):
                continue
            n = np.array((-t[1], t[0]))
            if float(np.dot(n, suelo.U)) < 0:
                n = -n                                  # hacia el parque
            d = borde(p, n, [T["calzada"], T["adoquin"]], 20)
            if d is None:
                continue
            este = suelo.W if float(np.dot(t, suelo.W)) else suelo.W
            avance = -t if float(np.dot(t, este)) > 0 else t       # circulan hacia el oeste
            q = p + n * (d - 1.25)
            if plantar("coche_caballos", q, math.atan2(avance[1], avance[0]), ajenos=False):
                hechos += 1
                c = q + avance * 2.75                   # el caballo, entre las varas
                poner("caballo", c[0], c[1], float(alturas(c)[0]), math.atan2(avance[1], avance[0]) + float(rng.uniform(-0.04, 0.04)))
                if hechos % 3:                          # cochero esperando en el pescante
                    k = q + avance * 0.62
                    z = INST["coche_caballos"][-1][2] + 1.44 - 0.47
                    poner("gente_16" if hechos % 2 else "gente_22", k[0], k[1], z, math.atan2(avance[1], avance[0]))
    NOTA["coches"] = hechos


def bicis():
    n = 0
    for i in rng.permutation(len(BANCOS)):
        if n >= 45:
            break
        p, giro, _ = BANCOS[i]
        c, s = math.cos(giro), math.sin(giro)
        q = p + np.array((-s, c)) * 2.3 + np.array((c, s)) * 0.1
        n += plantar("bici", q, giro + math.pi / 2 + float(rng.uniform(-0.3, 0.3)), blando=True)
    NOTA["bicis"] = n


def restos():
    """Papeles, latas, anillas y hojas: junto a los bancos y sueltos en sendas y hierba."""
    sucios = ["s_periodico", "s_papel_bola", "s_vaso", "s_anillas", "s_colillas", "lata"]

    def plano(malla, p, giro, escala=1.0):
        r = 0.55 * escala if malla.startswith("s_hojas") else 0.2
        q = huella(p, giro, r, r)
        if not en_zona(p) or ajeno(p) or not np.isin(tipos(q), BLANDO + PAVIMENTO).all():
            return
        z = alturas(q)
        if z.max() - z.min() > 0.035:
            return
        poner(malla, p[0], p[1], float(np.median(z)) + (0.033 if malla == "lata" else 0.0), giro, escala)

    for p, giro, _ in BANCOS:
        c, s = math.cos(giro), math.sin(giro)
        for _ in range(int(rng.integers(0, 3))):
            q = p + np.array((c, s)) * rng.uniform(-0.7, 1.1) + np.array((-s, c)) * rng.uniform(-1.3, 1.3)
            plano(str(rng.choice(sucios, p=[0.1, 0.2, 0.15, 0.2, 0.25, 0.1])), q, float(rng.uniform(0, 6.28)))
    for nombre, L in SENDAS:
        for s, p, t in remuestrear(L, 3.2):
            n = np.array((-t[1], t[0]))
            q = p + n * rng.uniform(-2.2, 2.2)
            if rng.random() < 0.5:
                plano("s_hojas%d" % rng.integers(2), q, float(rng.uniform(0, 6.28)), float(rng.uniform(0.7, 1.4)))
            if rng.random() < 0.05:
                plano(str(rng.choice(sucios)), p + n * rng.uniform(-1.8, 1.8), float(rng.uniform(0, 6.28)))


def pintadas():
    """Firmas en las dos caras de la tapia del parque y de los muros de las transversales (módulos de 3 m de la pieza suelo)."""
    muros = json.loads((AQUI.parent / "suelo" / "_trabajo" / "planas.json").read_text(encoding="utf-8"))["muros"]
    puestas = Rejilla(8.0)
    n = 0
    for i in rng.permutation(len(muros)):
        m = muros[i]
        if n >= 220:
            break
        tipo, x, y, z, g = m[:5]
        if tipo == "perimetro":
            grueso, alto = 0.228, 0.47
        elif tipo == "cuerpo" and (len(m) > 6 and m[6] > 0.8):
            grueso, alto = 0.245, 0.5
        else:
            continue
        p = np.array((x, y))
        if not en_zona(p) or ajeno(p) or not puestas.libre(p, 3.5):
            continue
        a = math.radians(g)
        for lado in rng.permutation([1, -1]):
            nor = np.array((-math.sin(a), math.cos(a))) * lado
            if tipos(p + nor * 0.8)[0] in (T["edificio"], T["agua"], 255):
                continue
            if abs(float(alturas(p + nor * 0.5)[0]) - z) > 0.35:          # pie del muro a la vista
                continue
            q = p + nor * grueso
            poner("pintada%d" % rng.choice((1, 3, 4, 6, 7, 9, 10, 11)), q[0], q[1], z + alto, math.atan2(nor[1], nor[0]),
                  float(rng.uniform(0.55, 0.85)))
            puestas.poner(p, 3.5)
            n += 1
            break
    NOTA["pintadas"] = n


# ------------------------------------------------------------------ escritura
def escribir(mats_calle):
    mallas = {}
    for m in sorted(INST):
        lods = 1 + sum((AQUI / f"{m}_lod{i}.glb").exists() for i in (1, 2))
        assert (AQUI / f"{m}.glb").exists(), m
        plano = m.startswith("s_") or m.startswith("pintada") or m == "lata"
        col = "ninguna" if plano else ("compleja" if m.startswith(("banco", "coche", "quiosco", "caseta", "valla", "barandilla")) else "caja")
        if m.startswith("gente"):
            col = "caja"
        dmax = 45 if plano and not m.startswith("pintada") else (260 if m.startswith(("aro", "cesta", "gente")) else 0)
        mallas[m] = {"lods": lods, "colision": col, "sombra": not plano, "distancia_max": dmax,
                     "pantallas": [1.0, 0.12, 0.04][:lods]}
    mats = {}
    for f in ("materiales_mob.json", "materiales_gente.json", "materiales_extra.json"):
        if (AQUI / f).exists():
            mats.update(json.loads((AQUI / f).read_text(encoding="utf-8")))
    mats.update(mats_calle)
    (AQUI / "materiales.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")
    nota = ("Posiciones deducidas del suelo de 1981 (salida/suelo) y de las sendas de OSM; salvo lo que dice NOTAS.md, "
            "el sitio exacto de cada pieza no tiene fuente.")
    (AQUI / "instancias.json").write_text(json.dumps({"seguro": False, "nota": nota, "mallas": mallas, "instancias": INST},
                                                     separators=(",", ":")), encoding="utf-8")
    print({k: len(v) for k, v in sorted(INST.items())})
    print("total", sum(len(v) for v in INST.values()), NOTA)


def main():
    mats_calle = copiar_calle()
    sheep_meadow()
    senales_calle()
    senales_bici()
    coches_caballos()
    puestos()
    mall()
    estanque("Conservatory Water", LARGO_BANCO + 0.15, 14)
    bancos_osm()
    perimetro()
    bancos_sendas()
    farolas_parque()
    farolas_calzada()
    fuentes_y_papeleras()
    aros_mall()
    barandillas_drive()
    orilla("The Pond", "barandilla_tubo", 2.0, 1.4, lambda s: (s // 40) % 3 != 2)
    orilla("The Lake", "valla_nieve", 2.0, 1.6, lambda s: (s // 45) % 9 == 0)
    great_lawn_nieve()
    bicis()
    restos()
    pintadas()
    if (AQUI / "gente_colocar.py").exists():
        import gente_colocar
        gente_colocar.colocar(sys.modules[__name__])
    escribir(mats_calle)


if __name__ == "__main__":
    sys.modules.setdefault("colocar", sys.modules[__name__])
    main()
