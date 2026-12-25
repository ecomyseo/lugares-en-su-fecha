"""python -X utf8 colocar.py   pone la gente quieta (instancias.json), los pasajeros (pasajeros.json) y las rutas de los que andan (rutas.json).
Lee mallas.json (hacer.py) y las demás piezas, para no atravesar nada. Comprueba al final y deja comprobacion.txt."""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "D:/dev/san-francisco-1980/tools")
import cota  # noqa: E402
import geo  # noqa: E402

AQUI = Path(__file__).parent
SAL = AQUI.parent
CELDA = .1
S0, S1, T0, T1 = -146.0, 806.0, -110.0, 114.0

MALLAS = json.loads((AQUI / "mallas.json").read_text(encoding="utf-8"))
O = np.array(geo.de_calle(0, 0), float)
US = np.array(geo.de_calle(1, 0), float) - O
US /= np.linalg.norm(US)
UT = np.array(geo.de_calle(0, 1), float) - O
UT /= np.linalg.norm(UT)


def xy(s, t):
    return np.array(geo.de_calle(s, t), float)


def rumbo(ds, dt):
    """Giro en grados (mundo) de quien mira hacia (ds, dt) del sistema de calle."""
    v = US * ds + UT * dt
    return math.degrees(math.atan2(v[1], v[0]))


# ---------------------------------------------------------------- obstáculos: lo que las demás piezas ponen entre 0,2 y 1,8 m

def leer_glb(f):
    b = f.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    dat = b[20 + n + 8:]
    tipos = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        c = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        t = tipos[a["componentType"]]
        paso = v.get("byteStride") or c * np.dtype(t).itemsize
        ini = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        crudo = np.frombuffer(dat, np.uint8, (a["count"] - 1) * paso + c * np.dtype(t).itemsize, ini)
        idx = np.arange(a["count"])[:, None] * paso + np.arange(c * np.dtype(t).itemsize)
        return np.frombuffer(crudo[idx].tobytes(), t).reshape(a["count"], c)

    def local(nd):
        if "matrix" in nd:
            return np.array(nd["matrix"], float).reshape(4, 4).T
        M = np.eye(4)
        if "rotation" in nd:
            x, y, z, w = nd["rotation"]
            M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        M[:3, :3] *= nd.get("scale", [1, 1, 1])
        M[:3, 3] = nd.get("translation", [0, 0, 0])
        return M
    tris = []

    def baja(i, M):
        nd = j["nodes"][i]
        M = M @ local(nd)
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                P = acc(p["attributes"]["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]
                P = np.column_stack([P[:, 0], -P[:, 2], P[:, 1]])
                I = acc(p["indices"]).ravel().astype(int) if "indices" in p else np.arange(len(P))
                tris.append(P[I].reshape(-1, 3, 3))
        for h in nd.get("children", []):
            baja(h, M)
    for i in j["scenes"][j.get("scene", 0)]["nodes"]:
        baja(i, np.eye(4))
    return np.vstack(tris) if tris else np.zeros((0, 3, 3))


x_, y_ = zip(*[xy(s, t) for s in (S0, S1) for t in (T0, T1)])
X0, Y0 = min(x_) - 3, min(y_) - 3
NX, NY = int((max(x_) + 3 - X0) / CELDA), int((max(y_) + 3 - Y0) / CELDA)


# el suelo que se pisa: el de la plaza y el del parque donde los hay (la plaza va sobre un podio), y si no tools/cota.py
def alturas_piezas():
    Z = np.full((NY, NX), np.nan, np.float32)
    rng = np.random.default_rng(2)
    for f in (SAL / "plaza/losa.glb", SAL / "plaza/cespedes.glb", SAL / "parque/suelo_parque.glb"):
        if not f.exists():
            continue
        T = leer_glb(f)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        area = np.linalg.norm(n, axis=1) / 2
        T, area = T[n[:, 2] > 1.6 * area], area[n[:, 2] > 1.6 * area]
        k = np.repeat(np.arange(len(T)), np.minimum((area / .002).astype(int) + 4, 100000))
        r1, r2 = np.sqrt(rng.random(len(k))), rng.random(len(k))
        S = T[k, 0] * (1 - r1)[:, None] + T[k, 1] * (r1 * (1 - r2))[:, None] + T[k, 2] * (r1 * r2)[:, None]
        S = S[(S[:, 0] >= X0) & (S[:, 1] >= Y0) & (S[:, 0] < X0 + NX * CELDA) & (S[:, 1] < Y0 + NY * CELDA)]
        S = S[S[:, 2] - cota.cota(S[:, 0], S[:, 1]) < 20]
        o = np.argsort(S[:, 2])
        S = S[o]
        Z[((S[:, 1] - Y0) / CELDA).astype(int), ((S[:, 0] - X0) / CELDA).astype(int)] = S[:, 2]
    return Z


ALT = alturas_piezas()


def suelo(x, y):
    x, y = np.atleast_1d(x), np.atleast_1d(y)
    z = ALT[((y - Y0) / CELDA).astype(int), ((x - X0) / CELDA).astype(int)].astype(float)
    return np.where(np.isnan(z), cota.cota(x, y), z)


def z_de(p):
    return float(suelo(p[0], p[1])[0])


def obstaculos():
    fich = AQUI / "_obstaculos.npy"
    piezas = [p for p in sorted(SAL.iterdir()) if p.is_dir() and p.name not in ("gente", "suelo", "comun", "plano", "provisional", "fondo") and (p / "instancias.json").exists()]
    if fich.exists() and "--rehacer" not in sys.argv:
        return np.load(fich)
    G = np.zeros((NY, NX), bool)
    rng = np.random.default_rng(1)
    for p in piezas:
        inst = json.loads((p / "instancias.json").read_text(encoding="utf-8"))
        for nombre, lista in inst.get("instancias", {}).items():
            f = p / f"{nombre}.glb"
            if not f.exists() or not lista or nombre.startswith(("movil_", "tranvia_5", "tranvia_6", "tranvia_powell", "sprites", "fuente_agua")):
                continue
            tri = leer_glb(f)
            if not len(tri):
                continue
            for i in lista:
                x, y, z, g, e = (list(i) + [0, 1])[:5]
                c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
                T = tri * e @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + [x, y, z]
                a, b, d = T[:, 0], T[:, 1], T[:, 2]
                area = np.linalg.norm(np.cross(b - a, d - a), axis=1) / 2
                n = np.minimum(np.ceil(area / .004).astype(int) + 3, 6000)
                k = np.repeat(np.arange(len(T)), n)
                r1, r2 = np.sqrt(rng.random(len(k))), rng.random(len(k))
                S = a[k] * (1 - r1)[:, None] + b[k] * (r1 * (1 - r2))[:, None] + d[k] * (r1 * r2)[:, None]
                S = np.vstack([S, a, b, d])
                S = S[(S[:, 0] >= X0) & (S[:, 1] >= Y0) & (S[:, 0] < X0 + NX * CELDA) & (S[:, 1] < Y0 + NY * CELDA)]
                if not len(S):
                    continue
                h = S[:, 2] - suelo(S[:, 0], S[:, 1])
                S = S[(h > .22) & (h < 1.85)]
                G[((S[:, 1] - Y0) / CELDA).astype(int), ((S[:, 0] - X0) / CELDA).astype(int)] = True
        print("obstáculos:", p.name, flush=True)
    # dentro de los edificios no hay malla: las huellas oficiales
    from PIL import Image, ImageDraw
    im = Image.new("1", (NX, NY), 0)
    d = ImageDraw.Draw(im)
    for _, forma in geo.capa("edificios"):
        polis = geo.anillos(forma) if isinstance(forma, dict) else forma
        for poli in polis:
            a = poli[0]
            if a[:, 0].max() < X0 or a[:, 0].min() > X0 + NX * CELDA or a[:, 1].max() < Y0 or a[:, 1].min() > Y0 + NY * CELDA:
                continue
            d.polygon([((q[0] - X0) / CELDA, (q[1] - Y0) / CELDA) for q in a], fill=1)
    G |= np.array(im)
    np.save(fich, G)
    return G


OBST = obstaculos()
PUESTOS = []          # (x, y, radio)


def libre(p, radio=.3, calzada=False, otros=True):
    i, j = int((p[1] - Y0) / CELDA), int((p[0] - X0) / CELDA)
    r = int(math.ceil(radio / CELDA))
    if i < r or j < r or i >= NY - r or j >= NX - r:
        return False
    v = OBST[i - r:i + r + 1, j - r:j + r + 1]
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    if (v & (xx * xx + yy * yy <= r * r)).any():
        return False
    if not calzada and any(float(cota._malla("calzada")(p[0] + a, p[1] + b)) > .3 for a, b in ((0, 0), (.15, 0), (-.15, 0), (0, .15), (0, -.15))):
        return False
    return not otros or all(math.hypot(p[0] - q[0], p[1] - q[1]) > radio + q[2] for q in PUESTOS)


# ---------------------------------------------------------------- reparto

rng = np.random.default_rng(1980)
INST = {m: [] for m in MALLAS}
USO = {m: 0 for m in MALLAS}
ULTIMOS = []          # (x, y, persona) para que no salgan gemelos juntos
FALTAN = []


def elige(posturas, personas=None, p=None):
    c = [m for m, i in MALLAS.items() if i["postura"] in posturas and (personas is None or i["persona"] in personas)]
    if p is not None:
        cerca = {q[2] for q in ULTIMOS if math.hypot(q[0] - p[0], q[1] - p[1]) < 14}
        c = [m for m in c if MALLAS[m]["persona"] not in cerca] or c
    if not c:
        return None
    pers = {}
    for m, l in INST.items():
        pers[MALLAS[m]["persona"]] = pers.get(MALLAS[m]["persona"], 0) + len(l)
    pesos = np.array([1.0 / (1 + pers.get(MALLAS[m]["persona"], 0)) ** 2 for m in c])
    return c[rng.choice(len(c), p=pesos / pesos.sum())]


def pon(m, p, giro, z=None, escala=None):
    z = z_de(p) if z is None else z
    e = float(rng.uniform(.96, 1.035)) if escala is None else escala
    INST[m].append([round(float(p[0]), 3), round(float(p[1]), 3), round(z, 3), round(giro % 360, 1), round(e, 3)])
    PUESTOS.append((float(p[0]), float(p[1]), .28))
    ULTIMOS.append((float(p[0]), float(p[1]), MALLAS[m]["persona"]))


def busca(s, t, ds=2.5, dt=1.5, radio=.32, intentos=300):
    """Un sitio libre lo más cerca posible de (s, t)."""
    for k in range(intentos):
        f = min(1.0, .15 + k / 120)
        p = xy(s + rng.uniform(-ds, ds) * f, t + rng.uniform(-dt, dt) * f)
        if libre(p, radio):
            return p
    return None


NINOS = ["n_nina", "n_nino", "n_chino"]
CHINOS = ["c_chaqueta", "c_abuelo", "c_traje", "c_joven", "c_senora", "c_abuela", "c_oficinista", "n_chino", "o_chino"]
TURISTAS = ["h_chaleco", "h_anorak", "h_roja", "h_rayas", "h_coleta", "m_camiseta", "m_chaqueta", "m_gris", "n_nino", "n_nina", "h_celeste", "m_azul"]
OFICINA = ["h_gris", "o_marron", "o_chino", "o_calvo", "o_blanca", "m_traje", "m_ejecutiva", "m_lila", "c_traje", "c_oficinista"]
CALLE = [k for k in {i["persona"] for i in MALLAS.values()} if not k.startswith("u_")]
CALLE.sort()
DE_PIE = ("pie", "pie2", "espera", "mira")


def corro(s, t, n, personas=CALLE, ds=2.0, dt=1.2):
    """n personas hablando en corro."""
    c = busca(s, t, ds, dt, .75)
    if c is None:
        FALTAN.append(("corro", s, t))
        return
    base = rng.uniform(0, 360)
    for k in range(n):
        for _ in range(40):
            a = math.radians(base + 360 * k / n + rng.uniform(-18, 18))
            r = .42 + .08 * n + rng.uniform(-.06, .1)
            p = c + [r * math.cos(a), r * math.sin(a)]
            if libre(p, .27):
                m = elige(("habla", "habla2") if k == 0 else ("escucha", "escucha2", "pie", "pie2"), personas, p) or elige(DE_PIE, CALLE, p)
                pon(m, p, math.degrees(a) + 180 + rng.uniform(-10, 10))
                break


def sueltos(s, t, n, posturas, mira, personas=CALLE, ds=3.0, dt=1.4, disp=20):
    """n personas mirando hacia `mira` = (ds, dt) del sistema de calle."""
    for _ in range(n):
        p = busca(s, t, ds, dt)
        if p is None:
            FALTAN.append(("suelto", s, t))
            continue
        m = elige(posturas, personas, p) or elige(DE_PIE, CALLE, p)
        pon(m, p, rumbo(*mira) + rng.uniform(-disp, disp))


# --- esquina sureste de Grant (la de la foto de 1979): hombre de gris con gafas y mujer rubia, sudadera, caja...
pon_ = None
for persona, postura, s, t, mira in (("h_gris", "escucha", 589.3, -9.9, (-.3, 1)), ("m_rubia", "pie", 590.1, -10.0, (-1, .4)), ("h_sudadera", "pie", 588.6, -11.4, (.2, 1)),
                                     ("o_marron", "lee", 592.4, -10.2, (-1, .1)), ("u_repartidor", "pie", 594.3, -11.3, (-1, -.2)), ("c_oficinista", "espera", 588.0, -10.0, (-1, .2)),
                                     ("m_camiseta", "pie", 593.6, -10.4, (-.8, .6))):
    p = busca(s, t, 1.2, .9, .3)
    if p is not None:
        pon(f"{persona}_{postura}", p, rumbo(*mira) + rng.uniform(-8, 8))
def aqui(persona, postura, s, t, mira, calzada=False, ds=.9, dt=.45):
    for k in range(200):
        p = xy(s + rng.uniform(-ds, ds) * min(1, k / 60), t + rng.uniform(-dt, dt) * min(1, k / 60))
        if libre(p, .24, calzada=calzada):
            pon(f"{persona}_{postura}", p, rumbo(*mira) + rng.uniform(-9, 9))
            return
    FALTAN.append((persona, s, t))


# en el bordillo, a lo largo de la acera estrecha, y los que bajan a la calzada
aqui("c_abuela", "pie", 596.3, -9.9, (-.6, 1))
aqui("c_traje", "habla", 597.2, -10.0, (1, -.1))
aqui("c_abuelo", "pie", 598.0, -9.8, (-1, 0))
aqui("h_roja", "habla", 586.9, -13.2, (.1, -1))
aqui("m_chaqueta", "foto", 586.8, -15.0, (-1, .5))
aqui("c_senora", "mira", 586.8, -16.8, (1, 0))
aqui("h_vaquera", "habla", 586.0, -8.6, (-1, -.5), True)
aqui("m_azul", "pie2", 584.2, -10.3, (1, 0), True)
aqui("h_camisa", "pie2", 582.6, -9.6, (1, .1), True)
aqui("m_camiseta", "pie", 583.4, -10.9, (-1, 0), True)
# --- noroeste: turistas en corros, los niños hablando entre ellos y algunos sueltos, cada uno a lo suyo
aqui("n_nino", "pie2", 575.7, 9.9, (1, .15), ds=1.2, dt=.7)
aqui("n_chino", "pie", 576.6, 10.1, (-1, -.2), ds=1.2, dt=.7)
aqui("h_chaleco", "pie2", 576.2, 10.8, (-.1, -1), ds=1.4, dt=.6)
corro(574.2, 10.4, 3, TURISTAS, 1.6, .8)
corro(571.3, 10.8, 3, TURISTAS)
sueltos(578.2, 9.4, 1, ("foto",), (1, -.35), TURISTAS, 1.2, .6, 20)
for s_, t_, mira_ in ((573.0, 9.4, (.6, -1)), (575.8, 11.4, (1, .5)), (579.0, 10.6, (-.7, -.4)), (570.0, 9.6, (-.2, 1)), (577.6, 11.2, (-1, .2))):
    sueltos(s_, t_, 1, DE_PIE, mira_, TURISTAS + CALLE, 1.2, .7, 35)
# --- las otras dos esquinas
sueltos(591, 9.8, 4, DE_PIE, (-1, -.6))
corro(594, 10.6, 2, CHINOS)
for s_, t_, m_ in ((577.3, -13.0, (1, .4)), (577.6, -14.6, (.3, 1)), (576.8, -16.4, (1, 0)), (572.5, -9.9, (0, 1))):
    sueltos(s_, t_, 1, DE_PIE, m_, CALLE, 1.0, .8)
sueltos(575, -12, 1, ("lee",), (0, 1))
# --- museo de cera y escaparates del Sing Chong / Sing Fat
corro(566, 11.0, 3, TURISTAS)
sueltos(563, 11.6, 3, ("mira",), (0, 1), CALLE, 4, .8, 15)
sueltos(558, 10.2, 1, ("foto",), (.6, -1), TURISTAS)
sueltos(562, -12, 3, ("mira", "pie"), (0, -1), CHINOS, 6, .8, 15)
corro(550, -11.2, 2, CHINOS, 3)
corro(544, 10.8, 3, CHINOS, 3)
# --- Old St. Mary's
corro(601, 11.5, 3, CALLE, 3)
corro(612, 11.0, 2, TURISTAS, 3)
sueltos(606, 10.0, 2, ("foto",), (.1, 1), TURISTAS, 4)
sueltos(620, 11.0, 2, DE_PIE, (-1, -.3), CALLE, 4)
# --- cabinas
sueltos(600, -10.8, 3, ("espera", "pie", "mira"), (.15, -1), CALLE, 3, .8)
corro(605, -10.6, 2, CALLE, 2, .6)


# --- hoteles: porteros, botones y huéspedes
def fijo(persona, postura, s, t, mira):
    p = busca(s, t, 2.5, 1.2, .3)
    if p is None:
        FALTAN.append((persona, s, t))
        return
    pon(f"{persona}_{postura}", p, rumbo(*mira))


for s, t in ((206, 10.6), (232, 10.8)):
    fijo("u_portero", "pie", s, t, (0, -1))
    fijo("u_botones", "escucha" if s > 220 else "pie2", s + 3, t + .8, (-.5, -1))
corro(214, 11.2, 3, OFICINA + TURISTAS, 3)
sueltos(224, 10.5, 3, ("espera", "pie", "lee"), (0, -1), TURISTAS + OFICINA, 5)
for s, t in ((196, -11.0), (210, -10.8)):
    fijo("u_portero", "habla", s, t, (.2, 1))
fijo("u_botones", "pie2", 213, -11.5, (0, 1))
corro(202, -11.3, 3, OFICINA, 4)
sueltos(222, -10.8, 2, ("foto", "mira"), (-.4, 1), TURISTAS, 8)
# --- el policía en el cruce de Grant y otro en Powell
fijo("u_policia", "pie", 589.5, 9.2, (-.7, -1))
fijo("u_policia", "mira", 312, -10.0, (-1, .6))

# --- el resto de la calle: dos o tres por tramo de 20 m, menos en las cuestas fuertes
for s in np.arange(-132, 756, 20):
    if 560 <= s <= 630 or 190 <= s <= 240:
        continue
    cuesta = abs(float(cota.cota(*xy(s + 10, 11))) - float(cota.cota(*xy(s - 10, 11)))) / 20
    n = 1 if cuesta > .12 else int(rng.integers(2, 4))
    if s < 0 or s > 700:
        n = max(1, n - 1)
    pers = CHINOS * 3 + CALLE if 440 <= s <= 590 else OFICINA * 2 + CALLE if s > 620 else CALLE
    lado = 1 if rng.random() < .5 else -1
    for k in range(n):
        l = lado if k < 2 else -lado
        t = 11.0 if l > 0 else -11.3
        if k == 0 and n > 1 and rng.random() < .55:
            corro(s + rng.uniform(-8, 8), t, 2, pers, 4, 1.4)
        else:
            q = rng.random()
            postura = ("mira",) if q < .25 else ("lee",) if q < .32 else ("foto",) if q < .38 and s < 440 else ("pie", "pie2", "espera")
            mira = (0, l) if postura == ("mira",) else (rng.choice((-1, 1)), -.2 * l)
            sueltos(s + rng.uniform(-8, 8), t, 1, postura, mira, pers, 5, 1.6)


# ---------------------------------------------------------------- bancos (plaza St. Mary's y Huntington Park)

def bancos(pieza, nombre, ocupa):
    d = SAL / pieza
    lista = json.loads((d / "instancias.json").read_text(encoding="utf-8"))["instancias"].get(nombre, [])
    tri = leer_glb(d / f"{nombre}.glb").reshape(-1, 3)
    largo = 0 if np.ptp(tri[:, 0]) > np.ptp(tri[:, 1]) else 1
    corto = 1 - largo
    centro = (tri.max(0) + tri.min(0)) / 2
    alto = tri[tri[:, 2] - tri[:, 2].min() > .6]
    atras = math.copysign(1, alto[:, corto].mean() - centro[corto]) if len(alto) else 1
    frente = np.zeros(2)
    frente[corto] = -atras
    zs = tri[:, 2] - tri[:, 2].min()
    hist, e = np.histogram(zs[(zs > .3) & (zs < .55)], bins=25)
    asiento = float(e[hist.argmax() + 1]) if hist.sum() else .44
    indices = rng.permutation(len(lista))[:ocupa]
    for k, i in enumerate(indices):
        x, y, z, g, esc = (list(lista[i]) + [1])[:5]
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        R = np.array([[c, -s], [s, c]])
        dos = k % 3 == 0
        for lado in ((-.42, .42) if dos else (float(rng.uniform(-.3, .3)),)):
            loc = centro[:2].copy()
            loc[largo] += lado
            loc[corto] += -atras * .06
            p = np.array((x, y)) + R @ (loc * esc)
            f = R @ frente
            m = elige(("banco", "banco2", "banco3"), None, p)
            if m:
                pon(m, p, math.degrees(math.atan2(f[1], f[0])) + rng.uniform(-6, 6), z=float(z + tri[:, 2].min() * esc + asiento * esc - .43), escala=1.0)


n0 = sum(map(len, INST.values()))
bancos("plaza", "banco", 10)
bancos("parque", "banco_parque", 9)
print("en bancos:", sum(map(len, INST.values())) - n0)
# de pie en la plaza y en el parque
for s, t, n in ((630, -40, 3), (655, -62, 2), (685, -45, 3), (645, -78, 1)):
    corro(s, t, n, CALLE, 6, 6) if n > 1 else sueltos(s, t, 1, DE_PIE, (-1, 0), CALLE, 6, 6, 180)
for s, t, n in ((35, 52, 2), (24, 30, 3), (48, 70, 2), (35, 20, 1)):
    corro(s, t, n, CALLE, 6, 6) if n > 1 else sueltos(s, t, 1, ("foto",), (0, 1), TURISTAS, 6, 6, 180)

# ---------------------------------------------------------------- rutas de los que andan

def linea(s0, s1, t, ancho=2.2, paso=1.0):
    """Camino por la acera de s0 a s1 buscando hueco alrededor de t (programación dinámica sobre el desplazamiento)."""
    ss = np.arange(s0, s1 + 1e-6, paso)
    off = np.arange(-ancho, ancho + 1e-6, .25)
    coste = np.full((len(ss), len(off)), 1e9)
    de = np.zeros((len(ss), len(off)), int)
    for i, s in enumerate(ss):
        cruce = 576.5 < s < 588.5 or any(a < s < b for a, b in CALLES)
        for j, d in enumerate(off):
            p = xy(s, t + d)
            pen = 0 if libre(p, .27, calzada=cruce, otros=False) and all(math.hypot(p[0] - q[0], p[1] - q[1]) > .55 for q in PUESTOS) else 400
            pen += .02 * d * d
            if i == 0:
                coste[i, j] = pen
                continue
            a, b = max(0, j - 2), min(len(off), j + 3)
            c = coste[i - 1, a:b] + .15 * np.abs(off[a:b] - d)
            k = int(c.argmin())
            coste[i, j], de[i, j] = c[k] + pen, a + k
    j = int(coste[-1].argmin())
    pts, malos = [], []
    for i in range(len(ss) - 1, -1, -1):
        p = xy(ss[i], t + off[j])
        cruce = 576.5 < ss[i] < 588.5 or any(a < ss[i] < b for a, b in CALLES)
        malos.append(not libre(p, .22, calzada=cruce, otros=False))
        pts.append([round(float(p[0]), 3), round(float(p[1]), 3), round(float(cota.cota(p[0], p[1])), 3)])
        j = de[i, j]
    return pts[::-1], malos[::-1], ss


# tramos de s en que la acera cruza una calle (la máscara de calzada a 11 m del eje)
_ss = np.arange(-140, 760, .5)
_c = np.array([max(float(cota._malla("calzada")(*xy(s, 11))), float(cota._malla("calzada")(*xy(s, -11.3)))) for s in _ss]) > .5
CALLES = []
for s, c in zip(_ss, _c):
    if c and CALLES and s - CALLES[-1][1] < 1.01:
        CALLES[-1][1] = s
    elif c:
        CALLES.append([s - .25, s + .25])
CALLES = [(a - 1.0, b + 1.0) for a, b in CALLES if b - a > 3]
CALLES_S = [round((a + b) / 2, 1) for a, b in CALLES]
print("cruces a lo largo de s:", CALLES_S)

RUTAS = []
for t in (11.0, -11.3):
    pts, malos, ss = linea(-134, 756, t, 2.4)
    ini = 0
    # se corta donde no hay paso; los trozos de menos de 30 m no se usan
    for i in range(len(pts) + 1):
        if i == len(pts) or malos[i]:
            if i - ini >= 30:
                trozo = pts[ini:i]
                esperas = []
                for a, b in CALLES:
                    for borde, sent in ((a, 1), (b, -1)):
                        if ss[ini] + 1 < borde < ss[i - 1] - 1:
                            d = np.diff(np.array(trozo)[:, :2], axis=0)
                            m = float(np.concatenate([[0], np.cumsum(np.hypot(d[:, 0], d[:, 1]))])[int(round(borde - ss[ini]))])
                            esperas.append({"m": round(m, 2), "sentido": sent, "s": round((a + b) / 2, 1), "eje": "transversal"})
                RUTAS.append({"p": trozo, "esperas": esperas, "s0": float(ss[ini]), "s1": float(ss[i - 1])})
            ini = i + 1
print("rutas:", [(r["s0"], r["s1"]) for r in RUTAS])
(AQUI / "rutas.json").write_text(json.dumps(RUTAS), encoding="utf-8")

# ---------------------------------------------------------------- pasajeros, en ejes de cada coche (x delante, y izquierda, z desde el raíl)

SUELO, ESTRIBO = .70, .365
UNIF = ("u_",)


def pasajeros(tipo, semilla):
    r = np.random.default_rng(semilla)
    out, usados = [], set()

    def quien(posturas, personas=None):
        c = [m for m, i in MALLAS.items() if i["postura"] in posturas and (personas is None or i["persona"] in personas)
             and (personas is not None or not i["persona"].startswith(UNIF))]
        libres = [m for m in c if MALLAS[m]["persona"] not in usados] or c
        if not libres:
            return None
        m = libres[r.integers(len(libres))]
        usados.add(MALLAS[m]["persona"])
        return m

    def sube(m, x, y, z, g):
        if m:
            out.append([m, round(float(x), 3), round(float(y), 3), round(z, 3), g, round(float(r.uniform(.96, 1.02)), 3)])

    SENT = ("tsienta", "tsienta2", "banco", "banco2")
    if tipo == "california":
        sube(quien(("maquinista",), ["u_conductor"]), 3.30, 0, SUELO, 0)
        sube(quien(("cobrador",), ["u_cobrador"]), -3.35, .15, SUELO, 180)
        for s in (-1, 1):                       # cabina: de cara al pasillo
            for x in r.choice((-1.15, -.55, .1, .7, 1.2), 3, replace=False):
                sube(quien(SENT), x, s * .80, SUELO, -90 * s)
            for d in (-1, 1):                   # bancos abiertos, mirando a la calle
                for x in r.choice((2.05, 2.55, 3.0), int(r.integers(1, 3)), replace=False):
                    sube(quien(SENT), d * x, s * .25, SUELO, 90 * s)
        sitios = [(x, s) for x in (1.74, 2.42, 3.20) for s in (-1, 1)] + [(-x, s) for x in (1.74, 2.42, 3.20) for s in (-1, 1)]
    else:
        sube(quien(("maquinista",), ["u_conductor"]), 2.95, 0, SUELO, 0)
        sube(quien(("cobrador",), ["u_cobrador"]), -3.45, .1, SUELO, 180)
        for s in (-1, 1):
            for x in r.choice((-2.4, -1.75, -1.1, -.45), 3, replace=False):
                sube(quien(SENT), x, s * .80, SUELO, -90 * s)
            for x in r.choice((.75, 1.35, 1.95), 2, replace=False):
                sube(quien(SENT), x, s * .25, SUELO, 90 * s)
        sitios = [(x, s) for x in (.33, 1.05, 1.77, 2.49, 3.2, -3.08) for s in (-1, 1)]
    n = int(r.integers(5, 8))
    for k in r.permutation(len(sitios))[:n]:
        x, s = sitios[k]
        if k % 3 == 2:                          # de lado, una mano en la barra
            m = quien(("estribo_l",))
            sube(m, x - (.05 if s < 0 else -.05), s * 1.20, ESTRIBO, 0 if s < 0 else 180)
        else:
            sube(quien(("estribo",)), x, s * 1.20, ESTRIBO, -90 * s)
    return out


PAS = {t: pasajeros("powell" if "powell" in t else "california", 57 + i * 7)
       for i, t in enumerate(("tranvia_57", "tranvia_60", "tranvia_49_parado", "tranvia_powell_11", "tranvia_powell_506"))}


def escribe(nombre, obj):
    tmp = AQUI / (nombre + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=None, separators=(",", ":")), encoding="utf-8")
    tmp.replace(AQUI / nombre)


escribe("pasajeros.json", PAS)
escribe("instancias.json", {
    "mallas": {m: {"lods": 3, "colision": "caja" if INST[m] and not MALLAS[m]["postura"].startswith("banco") else "ninguna", "sombra": True,
                   "distancia_max": 0, "pantallas": [1.0, .06, .03]} for m in MALLAS},
    "instancias": {m: l for m, l in INST.items()}})

# ---------------------------------------------------------------- comprobación
L, malos, pies = [], [], []
todos = [(m, i) for m, l in INST.items() for i in l]
for m, (x, y, z, g, e) in todos:
    sentado = MALLAS[m]["postura"].startswith("banco")
    if not sentado and MALLAS[m]["postura"] != "anda":
        if not libre((x, y), .2, otros=False):
            malos.append((m, x, y))
        pies.append(abs(z - z_de((x, y))))
P = np.array([i[:2] for _, i in todos])
d = np.hypot(*(P[:, None] - P[None]).transpose(2, 0, 1))
np.fill_diagonal(d, 9)
L.append(f"personas quietas: {len(todos)} (en bancos: {sum(1 for m, _ in todos if MALLAS[m]['postura'].startswith('banco'))})")
L.append(f"de pie dentro de un obstáculo (20 cm de radio): {len(malos)} {malos[:5]}")
L.append(f"separación mínima entre dos: {d.min():.2f} m")
L.append(f"pies sobre el suelo (plaza, parque o tools/cota.py), desviación máxima: {max(pies) * 1000:.1f} mm")
for nombre, s0, s1, t0, t1 in (("esquina SE de Grant", 581, 600, -19, -7), ("esquina NO de Grant", 568, 578, 8, 14)):
    S, T = geo.a_calle(P[:, 0], P[:, 1])
    L.append(f"{nombre}: {int(((S >= s0) & (S <= s1) & (T >= t0) & (T <= t1)).sum())}")
L.append("pasajeros por coche: " + ", ".join(f"{k} {len(v)}" for k, v in PAS.items()))
L.append(f"sitios sin hueco: {len(FALTAN)} {FALTAN[:12]}")
(AQUI / "comprobacion.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
