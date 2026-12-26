"""Lo común de la pieza «barrio» (huellas, vecindad, estilo de cada casa, tiendas, azoteas y reparto de pruebas). Lo usa gen.py; no se ejecuta solo."""
import argparse
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, "D:/dev/boston-1981/blender")
sys.path.insert(0, "D:/dev/boston-1981/tools")
sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
from azotea_clara import interior
from rotulos import atlas  # noqa: E402

AQUI = Path(__file__).parent
if not hasattr(geo, "area"):                                      # kit.py la pide y tools/geo.py no la trae
    geo.area = lambda p: .5 * float(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))
CALLES_TIENDAS = ("hanover", "salem", "prince", "north st", "richmond", "parmenter", "fleet", "cross")

# huellas recortadas a petición de otra pieza: id -> vértices que sustituyen al primero
RECORTES = {438: [(-124.31, -192.52), (-128.82, -202.53), (-131.77, -201.06)]}             # Hull 44, la casa estrecha, la modela Clio

EXCLUIDOS = {1316}                                                  # pabellón de 27 North Sq: en 1979 había hierba (foto BPL 4q77ft38d, aviso de Clio)

# (ranura, color): ladrillos del barrio, del rojo quemado al pintado
LADRILLOS = [("c_ladrillo_rojo", "#a8503d"), ("c_ladrillo_rojo", "#b9644c"), ("c_ladrillo_rojo", "#924639"), ("c_ladrillo_klinker", "#813f30"), ("c_ladrillo_klinker", "#964f3d"),
             ("c_ladrillo_pardo", "#9e7157"), ("c_ladrillo_pardo", "#8b5e48"), ("c_ladrillo_crema", "#e7c595"), ("c_ladrillo_crema", "#d4a06d"), ("c_ladrillo_rojo", "#c27557"),
             ("c_ladrillo_pintado", "#e8e8d4"), ("c_ladrillo_rojo", "#a34e3c"), ("c_ladrillo_rojo", "#9f5747"), ("c_ladrillo_pardo", "#ad846a")]
PESOS = [15, 12, 9, 7, 9, 8, 6, 7, 6, 7, 6, 3, 5, 3]                 # casas crema y claras: 18 %
BLANCA = "#dedbd2"                                                   # cubierta blanca probada en foto
PIEDRAS = [("c_granito", "#a9a7a1"), ("c_granito_claro", "#c4c1b8"), ("c_piedra", "#cdc3ad"), ("c_arenisca", "#8a5f4a"), ("c_piedra", "#d9d3c4")]
CARPINTERIAS = ["#e8e2d4", "#dcd6c6", "#23352b", "#5a1f1c", "#2b2b2b", "#e8e2d4", "#7b8b86", "#efece3"]
PUERTAS = ["#4a3222", "#23352b", "#5a1f1c", "#2b2b2e", "#6b4a2c", "#1f2f45"]
TOLDOS = ["#23402f", "#7c1f1c", "#14243f", "#2f2f31", "#8a5a1d", "#1f5a3a", "#5d1b2a"]
GENERICOS = ["SALUMERIA ITALIANA", "PANIFICIO · BAKERY", "CAFFÈ ESPRESSO", "MERCATO · GROCERY", "MACELLERIA · MEATS", "PASTICCERIA", "BARBER SHOP", "PIZZERIA", "TRATTORIA", "FRUIT & PRODUCE",
             "PHARMACY", "SHOE REPAIR", "VARIETY STORE", "FISH MARKET", "LIQUORS", "HARDWARE", "FLORIST", "SOCIAL CLUB", "TRAVEL · VIAGGI", "DRY CLEANERS", "RISTORANTE", "GELATERIA", "CHEESE SHOP", "REAL ESTATE"]


# ------------------------------------------------------------------ geometría de vecindad

def limpia(p):
    """Huella antihoraria sin puntos repetidos ni casi en línea."""
    p = np.asarray(p, float)[:, :2]
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    if geo_area(p) < 0:
        p = p[::-1]
    cambia = True
    while cambia and len(p) > 3:
        cambia = False
        a, c = np.roll(p, 1, 0), np.roll(p, -1, 0)
        u = c - a
        d = np.abs(u[:, 0] * (p - a)[:, 1] - u[:, 1] * (p - a)[:, 0]) / np.maximum(np.hypot(*u.T), 1e-6)
        i = int(np.argmin(d))
        if d[i] < .25 or np.hypot(*(p[i] - a[i])) < .35:
            p = np.delete(p, i, 0)
            cambia = True
    return p


def geo_area(p):
    x, y = p[:, 0], p[:, 1]
    return .5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def dentro(p, P):
    """¿Qué puntos P (k,2) caen en el polígono p?"""
    x, y = P[:, 0:1], P[:, 1:2]
    a, b = p, np.roll(p, -1, 0)
    cruza = (a[:, 1] > y) != (b[:, 1] > y)
    xi = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1])
    return ((cruza & (x < xi)).sum(1) % 2).astype(bool)


class Vecinos:
    def __init__(self, edificios):
        self.E = edificios
        self.cj = np.array([[*e["pl"].min(0), *e["pl"].max(0)] for e in edificios])

    def altura(self, P, yo):
        """Cota de cubierta del edificio (distinto de yo) que ocupa cada punto; -inf si está libre."""
        h = np.full(len(P), -np.inf)
        lo, hi = P.min(0), P.max(0)
        for i in np.nonzero((self.cj[:, 0] <= hi[0]) & (self.cj[:, 2] >= lo[0]) & (self.cj[:, 1] <= hi[1]) & (self.cj[:, 3] >= lo[1]))[0]:
            if i != yo:
                e = self.E[i]
                h[dentro(e["pl"], P)] = np.maximum(h[dentro(e["pl"], P)], e["z"] + e["alto"])
        return h


def lados(e, i, V):
    """[(Marco, largo, tipo, tapado_hasta_b)]: tipo «calle», «patio» o «medianera»."""
    out = []
    p = e["pl"]
    for a, b in zip(p, np.roll(p, -1, 0)):
        L = float(np.hypot(*(b - a)))
        if L < .05:
            continue
        u = (b - a) / L
        n = np.array([u[1], -u[0]])
        t = np.array([.2, .5, .8])
        Q = a + u * (t * L)[:, None]
        cerca = V.altura(Q + n * .7, i)
        tapado = float(np.median(cerca))
        if np.isfinite(tapado):
            out.append((Marco.entre(a, b, e["z"]), L, "medianera", tapado - e["z"]))
            continue
        libre = 14.0
        for d in (2.5, 4.5, 6.5):
            if np.isfinite(V.altura(Q + n * d, i)).sum() >= 2:
                libre = d
                break
        out.append((Marco.entre(a, b, e["z"]), L, "calle" if libre > 5 and L > 2.6 else "patio", 0.0))
    if not any(x[2] == "calle" for x in out):                        # interior de manzana: el lado libre más largo hace de frente
        libres = [k for k, x in enumerate(out) if x[2] == "patio"]
        if libres:
            k = max(libres, key=lambda k: out[k][1])
            out[k] = (*out[k][:2], "calle", 0.0)
    return out


# ------------------------------------------------------------------ estilo

def estilo(e, prueba, usados):
    r = np.random.default_rng(zlib.crc32(str(e["id"]).encode()))
    w = np.array(PESOS, float)
    for k in usados:
        w[k] *= .08                                                   # que la casa de al lado no salga igual
    k = int(r.choice(len(LADRILLOS), p=w / w.sum()))
    s = dict(k=k, azar=r, ladrillo=LADRILLOS[k], piedra=PIEDRAS[r.integers(len(PIEDRAS))], carp=CARPINTERIAS[r.integers(len(CARPINTERIAS))], puerta=PUERTAS[r.integers(len(PUERTAS))],
             hueco=str(r.choice(["granito", "arco", "tapa", "sardinel", "recercado"], p=[.36, .22, .16, .16, .10])), paneles=[(1, 1), (1, 1), (2, 1), (3, 2), (2, 2)][r.integers(5)],
             cornisa=str(r.choice(["metal", "ladrillo", "albardilla"], p=[.45, .35, .20])), color_cornisa=str(r.choice(["#3f4a40", "#d8d0bf", "#5b3b32", "#4a4d50", "#8a9a86", "#2f2a27"])),
             paso=float(r.uniform(1.75, 2.35)), ancho=float(r.uniform(.92, 1.12)), imposta=bool(r.random() < .45), mirador=str(r.choice(["no", "cobre", "madera", "ladrillo"], p=[.82, .07, .06, .05])),
             incendios=bool(r.random() < .72), toldo=TOLDOS[r.integers(len(TOLDOS))])
    for c in ("color", "hueco", "cornisa", "mirador", "incendios", "imposta", "aires", "paneles"):
        if c in prueba:
            if c == "color":
                s["ladrillo"] = (s["ladrillo"][0], prueba[c])
            else:
                s[c] = prueba[c]
    return s


# ------------------------------------------------------------------ una casa

def huecos_fila(L, n, b, w, h, **k):
    p = L / n
    return [Hueco(p * (i + .5), b, min(w, p - .35), h, **k) for i in range(n)]


def puerta_rombos(m, f, a, b0):
    """Puerta doble blanca con un rombo negro en cada hoja (North Square, foto de 1975)."""
    h = Hueco(a, b0 + .32, 1.3, 2.6, prof=.20)
    m.puerta(f, h, hojas=2, color="#e8e6de", slot="c_pintura", paneles=(), tirador=None)
    for x in (a - .31, a + .31):
        m.cuad([f.p([x - .14, x, x + .14, x], [h.b + 1.7, h.b + 1.52, h.b + 1.7, h.b + 1.88], -h.prof + .005)], "c_pintura", "#151515", marco=f)
    m.escalones(f, a - .75, a + .75, b0 - .02, b0 + .32, .28, "c_granito", "#9b9892")
    return h


def rotulo(m, f, a0, a1, b0, b1, fila, filas, c):
    uv = np.array([[[0, (fila + 1) / filas], [1, (fila + 1) / filas], [1, fila / filas], [0, fila / filas]]], float)
    m.plano(f, a0, a1, b0, b1, c, "barrio_rotulos", None, UV=uv)


def luna(m, f, h, marco, r, puerta=False):
    """Escaparate o puerta de tienda con fondo opaco: sin cristal que refleje, con género o visillo detrás."""
    a0, a1, b0, b1, z = h.a - h.w / 2, h.a + h.w / 2, h.b, h.b + h.h, -h.prof - .05
    pie = .9 if puerta else .55
    m.plano(f, a0, a1, b0, b1, z, "c_pintura", "#171a1b")
    m.plano(f, a0, a1, b0, b0 + pie, z + .06, "c_pintura", marco if puerta else str(r.choice(["#3d4a44", "#2b2b2b", "#6b3a30", "#d5cfc0"])))
    for x0, x1, y0, y1 in ((a0, a0 + .06, b0, b1), (a1 - .06, a1, b0, b1), (a0, a1, b1 - .08, b1), (a0, a1, b0 + pie, b0 + pie + .06), (a0, a1, b1 - .6, b1 - .54)):
        m.caja(f, x0, x1, y0, y1, z, z + .09, "c_pintura", marco)
    with m.en(0):
        if puerta:
            m.plano(f, a0 + .12, a1 - .12, b0 + 1.0, b1 - .7, z + .02, "c_lona", "#b9b2a0")        # visillo
        elif r.random() < .5:
            m.plano(f, a0 + .1, a1 - .1, b1 - 1.15, b1 - .62, z + .02, "c_lona", str(r.choice(["#cfc8b4", "#a89c86", "#8d9a8a"])))
        else:
            for b in (b0 + pie + .12, b0 + pie + .6):                                                # baldas con género
                m.plano(f, a0 + .1, a1 - .1, b - .04, b, z + .03, "c_madera", "#5a4330")
                x = a0 + .16
                while x < a1 - .34:
                    w = float(r.uniform(.1, .26))
                    m.caja(f, x, x + w, b, b + float(r.uniform(.1, .34)), z, z + .07, "c_pintura", str(r.choice(["#6b3a30", "#8a7448", "#4d5a41", "#a49d8c", "#5f4330", "#42505a"])))
                    x += w + float(r.uniform(.04, .16))


def tienda(m, f, a0, a1, b_calle, alto_bajo, s, nombre, atl, con_toldo):
    """Escaparate con su puerta, banda y rótulo entre a0 y a1."""
    r = s["azar"]
    L = a1 - a0
    zb = b_calle
    hu_p = Hueco(a0 + .65, zb + .05, .95, 2.55, prof=.35)
    hu_e = Hueco((a0 + 1.35 + a1 - .18) / 2, zb, max(.8, a1 - .18 - (a0 + 1.35)), 2.75, prof=.16)
    marco = str(r.choice(["#3a3632", "#23352b", "#5a1f1c", "#1f2f45", "#d8d0bf", "#4a3222"]))
    st, col = s["piedra"]
    m.muro(f, a0, a1, zb - 1.2, zb + alto_bajo, [hu_p, hu_e], "c_pintura", marco)
    luna(m, f, hu_p, marco, r, puerta=True)
    luna(m, f, hu_e, marco, r)
    fila, filas = atl.get(nombre, 0), len(atl)
    alto = min(.62, alto_bajo - 3.0)
    ancho = min(L - .3, alto * 8)
    y = zb + 2.9 + (alto_bajo - 2.9 - alto) / 2
    with m.en(0, 1):
        m.caja(f, a0 + .12, a1 - .12, y - .06, y + alto + .06, 0, .07, "c_pintura", marco)
        if nombre:                                                    # sin foto de la casa, rótulo liso
            rotulo(m, f, (a0 + a1 - ancho) / 2, (a0 + a1 + ancho) / 2, y, y + alto, fila, filas, .074)
    if con_toldo:
        m.toldo(f, a0 + .2, a1 - .2, zb + 2.88, float(r.uniform(.8, 1.2)), float(r.uniform(.45, .7)), color=s["toldo"])


def azotea(m, e, s, peto):
    r, p, z = s["azar"], e["pl"], e["z"] + e["alto"] - peto
    T = triangular(p)
    tono = s.get("cubierta") or "#56534f"
    caras = np.column_stack([p, np.full(len(p), z)])[T]
    if tono == BLANCA:
        m.tri(interior(caras), "c_estuco", tono)
    else:
        m.tri(caras, "c_piedra", tono)
    m.peto(p, z, peto, s["ladrillo"][0], s["ladrillo"][1])
    # caseta, chimeneas, claraboya, antenas y tendederos, dentro de la huella
    lo, hi = p.min(0), p.max(0)
    Q = lo + r.random((60, 2)) * (hi - lo)
    Q = Q[dentro(p, Q)]
    Q = [q for q in Q if all(dentro(p, (q + d)[None])[0] for d in (np.array([1.6, 1.6]), np.array([-1.6, -1.6]), np.array([1.6, -1.6]), np.array([-1.6, 1.6])))]
    g = marcos_de(p, z)
    u = max(g, key=lambda x: x[1])[0].u

    def marco(q):
        return Marco((q[0], q[1], z), u)
    sitios = []
    for q in Q:
        if all(np.hypot(*(q - o)) > 2.6 for o in sitios):
            sitios.append(q)
    for j, q in enumerate(sitios[:6]):
        f = marco(q)
        if j == 0:                                                       # caseta de la escalera
            with m.en(0, 1, 2):
                m.caja(f, -1.1, 1.1, 0, 2.3, -.9, .9, s["ladrillo"][0], s["ladrillo"][1], sin=("abajo",))
            m.caja(f, -1.18, 1.18, 2.3, 2.4, -.98, .98, "c_cubierta", "#45413c", sin=())
            with m.en(0):
                m.caja(f, -.45, .45, 0, 2.0, .9, .93, "c_pintura", s["puerta"])
        elif j in (1, 2):                                                # chimeneas
            with m.en(0, 1):
                m.caja(f, -.35, .35, 0, 1.5, -.25, .25, "c_ladrillo_rojo", "#7d3f31", sin=("abajo",))
                m.caja(f, -.42, .42, 1.5, 1.62, -.32, .32, "c_piedra", "#aaa398", sin=())
            with m.en(0):
                for a in (-.18, .18):
                    m.caja(f, a - .09, a + .09, 1.62, 1.95, -.09, .09, "c_terracota", "#9a5a3c", sin=())
        elif j == 3:                                                     # antena de televisión
            with m.en(0):
                m.barras([f.p(0, 0, 0)], [f.p(0, 2.2, 0)], .035, "c_acero", "#8b8d8c")
                for b, a in ((2.2, .55), (1.95, .45), (1.7, .35)):
                    m.barras([f.p(-a, b, 0)], [f.p(a, b, 0)], .018, "c_acero", "#8b8d8c")
        elif j == 4 and r.random() < .5:                                 # tendedero
            with m.en(0):
                for a in (-1.2, 1.2):
                    m.barras([f.p(a, 0, 0)], [f.p(a, 1.8, 0)], .04, "c_hierro", "#33302d")
                m.barras([f.p(-1.2, 1.75, 0)], [f.p(1.2, 1.75, 0)], .008, "c_hierro", "#55504a")
                for a in np.arange(-1.0, .8, .55):
                    m.plano(f, a, a + .42, 1.75 - float(r.uniform(.4, .9)), 1.75, .01, "c_lona", str(r.choice(["#e9e6dc", "#c94b3f", "#5d7fae", "#e3d48a", "#f3f1ea"])))
                    m.plano(f, a, a + .42, 1.2, 1.75, -.01, "c_lona", "#dedbd2")
        else:                                                            # claraboya
            with m.en(0, 1):
                m.caja(f, -.6, .6, 0, .35, -.45, .45, "c_pintura_vieja", "#6b6a64", sin=("abajo",))


# ------------------------------------------------------------------ todo

def reparte(mias, pruebas):
    """Cada prueba va a una sola casa: la mayor cuyo rango de números («52 56») la contiene; «* calle», una tienda por casa grande de esa calle."""
    out = {}
    area = lambda e: geo_area(e["pl"])
    for k, p in pruebas.items():
        if k.startswith("#"):                                         # casa vista en foto, por su id
            out.update({id(e): p for e in mias if str(e["id"]) == k[1:]})
            continue
        num, calle = k.split(" ", 1)
        de_calle = sorted((e for e in mias if str(e.get("calle") or "").lower() == calle and id(e) not in out), key=area, reverse=True)
        if num == "*":
            for e, t in zip(de_calle, p["tiendas"]):
                out[id(e)] = dict(p, tiendas=[t])
            continue
        for e in de_calle:
            n = [int(x) for x in str(e.get("numero") or "").split() if x.isdigit()]
            if n and min(n) <= int(num) <= max(n) and int(num) % 2 == n[0] % 2:
                out[id(e)] = p
                break
    return out


def manzanas(E):
    """Grupos de casas que se tocan."""
    padre = list(range(len(E)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    cj = np.array([[*e["pl"].min(0), *e["pl"].max(0)] for e in E])
    muestras = []
    for e in E:
        p = e["pl"]
        q = np.roll(p, -1, 0)
        muestras.append(np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) // 2)))[:, None] for a, b in zip(p, q)]))
    for i in range(len(E)):
        for j in np.nonzero((cj[i + 1:, 0] <= cj[i, 2] + 1.2) & (cj[i + 1:, 2] >= cj[i, 0] - 1.2) & (cj[i + 1:, 1] <= cj[i, 3] + 1.2) & (cj[i + 1:, 3] >= cj[i, 1] - 1.2))[0] + i + 1:
            if np.min(((muestras[i][:, None] - muestras[j][None]) ** 2).sum(-1)) < 1.6 ** 2:
                padre[raiz(i)] = raiz(j)
    G = {}
    for i in range(len(E)):
        G.setdefault(raiz(i), []).append(i)
    orden = sorted(G.values(), key=lambda g: (-np.mean([E[i]["pl"][:, 1].mean() for i in g]) // 60, np.mean([E[i]["pl"][:, 0].mean() for i in g])))
    return {f"m{n:03d}": g for n, g in enumerate(orden)}, {i: tuple(cj[i]) for i in range(len(E))}
