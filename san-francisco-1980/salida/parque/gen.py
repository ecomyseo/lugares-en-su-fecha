"""Huntington Park, 1980. Rehace la pieza entera.

    nice -n 15 python -X utf8 gen.py            (esculpe solo si faltan las figuras)
    nice -n 15 python -X utf8 gen.py --esculpir (vuelve a esculpir)
"""
import sys
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, "D:/dev/san-francisco-1980/blender")
sys.path.insert(0, str(AQUI))
from kit import *  # noqa: E402,F403
import cota  # noqa: E402
import esculpir  # noqa: E402
import tex  # noqa: E402

faltan = [n for n in esculpir.FIGURAS if "--esculpir" in sys.argv or not (esculpir.OUT / f"{n}.npz").exists()]
if faltan:
    esculpir.main(faltan)

M_LOSETAS, M_CESPED, M_FIRME = tex.hacer()
NORTE = json.loads((RAIZ / "datos" / "revision" / "parque_1981.json").read_text(encoding="utf-8"))
OBJ = {o["id"]: o for o in json.loads((RAIZ / "datos" / "objetos.json").read_text(encoding="utf-8"))["objetos"] if o.get("pieza") == "parque"} \
    if isinstance(json.loads((RAIZ / "datos" / "objetos.json").read_text(encoding="utf-8")), dict) else \
    {o["id"]: o for o in json.loads((RAIZ / "datos" / "objetos.json").read_text(encoding="utf-8")) if o.get("pieza") == "parque"}

pz = Pieza("parque")
pz.material("parque_losetas", tipo="opaco", color="tex/parque_losetas.png", normal="tex/parque_losetas_n.png", color_vertice=True, lado_m=3.6, media=M_LOSETAS, rugosidad=.82, variacion=.3)
pz.material("parque_firme", tipo="opaco", color="tex/parque_firme.png", normal="tex/parque_firme_n.png", color_vertice=True, lado_m=2.0, media=M_FIRME, rugosidad=.9, variacion=.4)
pz.material("parque_cesped", tipo="suelo", a="cesped_a", b="cesped_b", ea=.53, eb=.42, me=.34, hojas=.2, macro=.6, Brillo=.15, color_vertice=True, lado_m=1.6, media=[.1355, .1161, .0322])
pz.material("parque_bronce", tipo="opaco", color=[1, 1, 1], color_vertice=True, lado_m=1, media=[1, 1, 1], rugosidad=.38, metal=.55)
pz.material("parque_agua", tipo="agua", color=[.035, .05, .038], lado_m=1, media=[1, 1, 1], rugosidad=.05)
pz.material("parque_chorro", tipo="vidrio", color=[.8, .86, .9], lado_m=1, media=[1, 1, 1], rugosidad=.08)

azar = np.random.default_rng(1980)
T_ = geo.terreno()


def ruido(P, esc, semilla=0):
    """Ruido de valor 3D de 0 a 1."""
    q = np.asarray(P, float) / esc
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263 + (i[..., 2] + dz) * 2147483647 + semilla * 1013) & 0xffffffff
                h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * (((h ^ (h >> 16)) & 0xffff) / 65535)
    return out


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], float)


def mezcla(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def lin(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def tinta(m, slot, c):
    t = lin(np.clip(c, 0, 1)) / np.maximum(m.ficha(slot).get("media", [1, 1, 1]), 1e-3)
    return np.clip(t, 0, 1)


def normales(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.zeros_like(V)
    for k in range(3):
        np.add.at(a, F[:, k], n)
    return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-12)


def malla_c(m, V, F, slot, colores, N=None):
    """Malla con color por vértice."""
    F = np.asarray(F, int)
    N = normales(V, F) if N is None else N
    m.tri(V[F], slot, N=N[F], C=tinta(m, slot, colores)[F])


def rejilla_uv(m, P, slot, colfn, cerrar_u=True, dentro=False):
    """Superficie paramétrica P (nv, nu, 3): nv de abajo arriba, nu en sentido antihorario visto desde arriba."""
    nv, nu = P.shape[:2]
    V = P.reshape(-1, 3)
    F = []
    for i in range(nv - 1):
        for j in range(nu if cerrar_u else nu - 1):
            a, b = i * nu + j, i * nu + (j + 1) % nu
            F += [(a, b, b + nu), (a, b + nu, a + nu)]
    F = np.array(F)
    if dentro:
        F = F[:, ::-1]
    malla_c(m, V, F, slot, colfn(V))


# ------------------------------------------------------------ colores

def bronce(V, N, base="#3d453f", verde="#5f7c69", claro="#767f70"):
    a = ruido(V * [1, 1, .28], .055, 2) * .6 + ruido(V, .17, 3) * .4
    c = mezcla(np.broadcast_to(rgb(base), V.shape), rgb(verde), (a - .50) * 4.5)
    c = mezcla(c, rgb(claro), np.clip(N[:, 2], 0, 1) * (ruido(V, .09, 5) - .35) * 1.8)
    return c * (.9 + .2 * ruido(V, .018, 7))[:, None]


def rosa(V):
    a = ruido(V, .16, 11) * .65 + ruido(V, .05, 12) * .35
    c = mezcla(np.broadcast_to(rgb("#c4a398"), V.shape), rgb("#a5928c"), (a - .52) * 5)
    c = mezcla(c, rgb("#d9c3b6"), (ruido(V, .11, 13) - .55) * 5)
    v = np.abs(ruido(V + ruido(V, .2, 14)[:, None] * .25, .13, 15) - .5)
    return mezcla(c, rgb("#e8e1d8"), (.035 - v) * 40)


def blanco(V, z0=None):
    c = mezcla(np.broadcast_to(rgb("#d8d3c6"), V.shape), rgb("#b3aea4"), (ruido(V, .12, 21) - .5) * 3)
    v = np.abs(ruido(V + ruido(V, .3, 22)[:, None] * .3, .17, 23) - .5)
    c = mezcla(c, rgb("#8f8d88"), (.02 - v) * 40)
    if z0 is not None:
        h = V[:, 2] - z0
        c = mezcla(c, rgb("#8d8354"), (.55 - h) * 4 * (ruido(V, .07, 24) - .2))       # verdín junto al agua
    return c


# ------------------------------------------------------------ polígono del parque y alturas

POLI = np.array(json.loads((RAIZ / "datos" / "terrenos.json").read_text(encoding="utf-8"))["parque"][0], float)
if geo.area(POLI) < 0:
    POLI = POLI[::-1]


def lado_de(a, b):
    s, t = geo.a_calle(*((a + b) / 2))
    return "california" if t < 20 else "sacramento" if t > 90 else "taylor" if s < 20 else "cushman"


LADOS = [(POLI[i], POLI[(i + 1) % len(POLI)], lado_de(POLI[i], POLI[(i + 1) % len(POLI)])) for i in range(len(POLI))]
ALTO_MURO = {"california": .8, "taylor": .9, "sacramento": .8, "cushman": .22}


def suave_t(x, y):
    return sum(T_(x + dx, y + dy) for dx, dy in ((0, 0), (.8, 0), (-.8, 0), (0, .8), (0, -.8))) / 5


def zg(x, y):
    """Suelo del parque."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    P = np.stack([x, y], -1)
    T = suave_t(x, y)
    z = T.copy()
    for a, b, lado in LADOS:
        ab = b - a
        t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        q = a + t[:, None] * ab
        d = np.linalg.norm(P - q, axis=1)
        e = cota.cota(q[:, 0], q[:, 1])
        g0 = np.minimum(e + ALTO_MURO[lado] - .07, T)
        w = np.clip((d - .45) / 2.4, 0, 1)
        w = w * w * (3 - 2 * w)
        z = np.minimum(z, g0 + (T - g0) * w)
    return z


def z1(x, y):
    return float(zg(x, y)[0])


def zmax(x, y, r):
    """El punto más alto del suelo en un círculo: para que la hierba no asome por el fondo de los pilones."""
    a, q = np.linspace(0, 2 * math.pi, 48), np.linspace(0, r, 8)[:, None]
    return float(zg((x + np.cos(a) * q).ravel(), (y + np.sin(a) * q).ravel()).max())


# ------------------------------------------------------------ escaleras (PQ-033, 034, 035)

def corta_borde(p0, p1):
    """Punto donde la recta p0 -> p1 (de fuera a dentro) cruza el borde del parque."""
    d = p1 - p0
    mejor = None
    for a, b, lado in LADOS:
        e = b - a
        den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-9:
            continue
        t = ((a[0] - p0[0]) * e[1] - (a[1] - p0[1]) * e[0]) / den
        u = ((a[0] - p0[0]) * d[1] - (a[1] - p0[1]) * d[0]) / den
        if -.05 <= u <= 1.05 and -.6 <= t <= 1.6 and (mejor is None or abs(t) < abs(mejor[0])):
            mejor = (t, lado)
    return p0 + d * mejor[0], mejor[1]


ESC = []
for oid, n, ancho, huella in (("PQ-033", 13, 3.5, .33), ("PQ-034", 10, 4.0, .31), ("PQ-035", 10, 3.5, .31)):
    p0, p1 = np.array(OBJ[oid]["linea"], float)
    base, lado = corta_borde(p0, p1)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    largo = n * huella
    arriba = base + d * (largo + .1)
    z0 = float(cota.cota(*(base - d * .1)))
    alto = z1(*arriba) - z0
    ESC.append(dict(id=oid, base=base, d=d, n=n, ancho=ancho, huella=huella, largo=largo, z0=z0, alto=alto, lado=lado, arriba=arriba))


# ------------------------------------------------------------ suelo: césped, caminos, bordillos

CENTRO = np.array([-262.2, 17.7])
CAMINOS = [(np.array(OBJ[i]["linea"], float), OBJ[i]["ancho_m"]) for i in ("PQ-005", "PQ-006", "PQ-008")]
CAMINOS += [(np.array([e["arriba"] + e["d"] * 1.6, e["base"] + e["d"] * e["largo"] * .9]), e["ancho"]) for e in ESC]


PASEO = np.array(OBJ["PQ-004"]["linea"], float)
ANCHO_PASEO = OBJ["PQ-004"]["ancho_m"]
# explanada parda de 1981: la lectura de la aérea (subida 0,7 m al norte para cerrar con el paseo) y el cuello que la une al círculo
EXPLANADA = np.array([(p, q if q < 87.5 else 88.7) for p, q in NORTE["explanada_norte"]], float)
CUELLO = np.array([(22.8, 55.0), (22.8, 57.9), (24.2, 61.9), (27.7, 65.8), (31, 69.5), (34.5, 66.6), (41, 65.8), (43.5, 62.5), (45.7, 57.8), (45.7, 55.0)], float)
ISLA_C = np.array(NORTE["isla_oval"]["centro"], float)
ISLA_R = np.array(NORTE["isla_oval"]["semiejes"], float)


def sdf_lineas(P, lineas):
    d = np.full(len(P), 1e3)
    for L, w in lineas:
        for a, b in zip(L[:-1], L[1:]):
            ab = b - a
            t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
            d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * ab, axis=1) - w / 2)
    return d


def sdf_poli(Q, V):
    """Distancia con signo a un polígono (negativa dentro)."""
    d = np.full(len(Q), 1e9)
    dentro = np.zeros(len(Q), bool)
    for a, b in zip(V, np.roll(V, -1, 0)):
        ab = b - a
        t = np.clip(((Q - a) @ ab) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.linalg.norm(Q - a - t[:, None] * ab, axis=1))
        if abs(ab[1]) > 1e-9:
            corta = ((a[1] > Q[:, 1]) != (b[1] > Q[:, 1])) & (Q[:, 0] < a[0] + (Q[:, 1] - a[1]) * ab[0] / ab[1])
            dentro ^= corta
    return np.where(dentro, -d, d)


def sdf_losetas(P):
    """Plaza de la fuente y sus caminos radiales, con el losetado de colores."""
    return np.minimum(np.linalg.norm(P - CENTRO, axis=1) - 10.0, sdf_lineas(P, CAMINOS))


def sdf_paseo(P):
    return sdf_lineas(P, [(PASEO, ANCHO_PASEO)])


def sdf_explanada(P):
    Q = np.stack(geo.a_calle(P[:, 0], P[:, 1]), -1)
    d = np.minimum(sdf_poli(Q, EXPLANADA), sdf_poli(Q, CUELLO))
    isla = (np.linalg.norm((Q - ISLA_C) / ISLA_R, axis=1) - 1) * ISLA_R.min()
    return np.maximum(d, -isla)


def sdf_caminos(P):
    return np.minimum(np.minimum(sdf_losetas(P), sdf_paseo(P)), sdf_explanada(P))


def sdf_huecos(P):
    """Negativo dentro del hueco de cada escalera."""
    d = np.full(len(P), 1e3)
    for e in ESC:
        q = P - e["base"]
        u = q @ e["d"]
        v = q @ np.array([-e["d"][1], e["d"][0]])
        d = np.minimum(d, np.maximum(np.maximum(-1.5 - u, u - e["largo"]), np.abs(v) - e["ancho"] / 2 - .2))
    return d


def parte(T, sdf):
    """Triángulos (n,3,2) partidos por sdf = 0 -> (dentro, fuera, segmentos del corte)."""
    D = sdf(T.reshape(-1, 2)).reshape(-1, 3)
    D = np.where(np.abs(D) < 1e-7, 1e-7, D)
    neg = D < 0
    k = neg.sum(1)
    dentro, fuera, seg = [T[k == 3]], [T[k == 0]], []
    for i in np.nonzero((k == 1) | (k == 2))[0]:
        solo = int(np.nonzero(neg[i] if k[i] == 1 else ~neg[i])[0][0])
        o = [solo, (solo + 1) % 3, (solo + 2) % 3]
        A, B, C = T[i][o]
        a, b, c = D[i][o]
        AB = A + (B - A) * (a / (a - b))
        AC = A + (C - A) * (a / (a - c))
        punta = np.array([[A, AB, AC]])
        resto = np.array([[AB, B, C], [AB, C, AC]])
        if k[i] == 1:
            dentro.append(punta)
            fuera.append(resto)
            seg.append((AB, AC))
        else:
            dentro.append(resto)
            fuera.append(punta)
            seg.append((AC, AB))
    return np.concatenate(dentro), np.concatenate(fuera), seg


def cadenas(seg):
    k = lambda p: (round(float(p[0]), 4), round(float(p[1]), 4))
    sig, pts = {}, {}
    for a, b in seg:
        if k(a) == k(b):
            continue
        sig[k(a)] = k(b)
        pts[k(a)], pts[k(b)] = a, b
    ant = {v: u for u, v in sig.items()}
    vistos, out = set(), []
    for ini in [p for p in sig if p not in ant] + list(sig):
        if ini in vistos or ini not in sig:
            continue
        L, p = [pts[ini]], ini
        while p in sig and p not in vistos:
            vistos.add(p)
            p = sig[p]
            L.append(pts[p])
        out.append(np.array(L))
    return out


def adelgaza(L, paso=.45):
    out = [L[0]]
    for p in L[1:-1]:
        if np.linalg.norm(p - out[-1]) >= paso:
            out.append(p)
    out.append(L[-1])
    return np.array(out)


def suelo():
    m = pz.malla("suelo_parque")
    lo, hi = POLI.min(0) - 1, POLI.max(0) + 1
    paso = .9
    xs, ys = np.arange(lo[0], hi[0] + paso, paso), np.arange(lo[1], hi[1] + paso, paso)
    X, Y = np.meshgrid(xs, ys)
    G = np.stack([X, Y], -1)
    a, b, c, d = G[:-1, :-1], G[:-1, 1:], G[1:, 1:], G[1:, :-1]
    T = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 2), np.stack([a, c, d], 2).reshape(-1, 3, 2)])
    for p, q, _ in LADOS:
        n = np.array([(q - p)[1], -(q - p)[0]]) / np.linalg.norm(q - p)      # hacia fuera
        T, _, _ = parte(T, lambda P, n=n, p=p: (P - p) @ n + .05)
    _, T, _ = parte(T, sdf_huecos)
    cam, hierba, seg = parte(T, sdf_caminos)
    eu = geo.eje_california()[1]
    giro = np.array([eu, [-eu[1], eu[0]]])
    lose, resto, _ = parte(cam, sdf_losetas)
    paseo, tierra, _ = parte(resto, sdf_paseo)
    for tris, slot, dz, tono in ((lose, "parque_losetas", 0.0, None), (paseo, "parque_firme", 0.0, "#bdb5a4"),
                                 (tierra, "parque_firme", -.004, "#a08a72"), (hierba, "parque_cesped", .035, None)):
        if not len(tris):
            continue
        P2 = tris.reshape(-1, 2)
        z = zg(P2[:, 0], P2[:, 1]) + dz
        V = np.column_stack([P2, z])
        gx = (zg(P2[:, 0] + .2, P2[:, 1]) - zg(P2[:, 0] - .2, P2[:, 1])) / .4
        gy = (zg(P2[:, 0], P2[:, 1] + .2) - zg(P2[:, 0], P2[:, 1] - .2)) / .4
        N = np.column_stack([-gx, -gy, np.ones(len(z))])
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        if slot == "parque_cesped":
            seco = ruido(V, 2.3, 31) * .6 + ruido(V, .7, 32) * .4
            col = mezcla(np.broadcast_to(rgb("#52692f"), V.shape), rgb("#7d7244"), (seco - .58) * 6)
            col = mezcla(col, rgb("#455c27"), (.45 - seco) * 4)
            col = mezcla(col, rgb("#7d6c50"), (ruido(V, .9, 33) - .72) * 8)        # calvas
        elif slot == "parque_firme":
            col = mezcla(np.broadcast_to(rgb(tono), V.shape), rgb("#b9a68b"), (ruido(V, 2.6, 41) - .55) * 3)     # claros pisados
            col = mezcla(col, rgb("#857360"), (ruido(V, 1.4, 43) - .62) * 4)                                      # humedad y suciedad
            if tono == "#bdb5a4":
                col = mezcla(np.broadcast_to(rgb(tono), V.shape), rgb("#999285"), (ruido(V, 1.9, 44) - .56) * 3)
            col = col * (.94 + .12 * ruido(V, .45, 42))[:, None]
        else:
            f = .93 + .12 * ruido(V, 3.0, 41) - .12 * np.clip(ruido(V, .8, 42) - .6, 0, 1)
        if slot == "parque_cesped":
            isla = np.linalg.norm((np.stack(geo.a_calle(P2[:, 0], P2[:, 1]), -1) - ISLA_C) / ISLA_R, axis=1) < 1.05
            gasto = mezcla(col, rgb("#9c8864"), (ruido(V, 1.1, 34) - .32) * 3.5)                                     # la isla, gastada
            col = np.where(isla[:, None], gasto, col)
        uv = (P2 - CENTRO) @ giro.T / m.ficha(slot)["lado_m"]
        C = np.clip(np.repeat((f * .97)[:, None], 3, 1), 0, 1) if slot == "parque_losetas" else tinta(m, slot, col)
        F = np.arange(len(V)).reshape(-1, 3)
        cr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 2]
        F[cr < 0] = F[cr < 0][:, ::-1]
        m.tri(V[F], slot, N=N[F], UV=np.column_stack([uv[:, 0], -uv[:, 1]])[F], C=C[F])
    # bordillos de hormigón entre césped y camino
    for L in cadenas(seg):
        if len(L) < 3 or geo.largo(L) < .8:
            continue
        L = adelgaza(L, .7)
        z = zg(L[:, 0], L[:, 1])
        Q = np.column_stack([L, z])
        for i in range(0, len(Q) - 1, 6):
            tramo = Q[i:i + 7]
            col = varia("#9a978f", .08, azar)
            with m.en(0, 1):
                m.barrido(tramo, (0, 0, 1), [(.07, -.05), (.07, .065), (.055, .085), (-.055, .085), (-.07, .065), (-.07, -.05)], "c_hormigon", col, tapas=False)
    # matas de hierba junto a los bordillos, para que el canto no sea una raya
    n = 0
    with m.en(0):
        for L in cadenas(seg):
            for p, q in zip(L[:-1], L[1:]):
                lg = np.linalg.norm(q - p)
                k = 0                                      # las matas del canto las pone ahora la hierba en relieve (tools/hierba.py)
                for _ in range(k):
                    c0 = p + (q - p) * azar.random()
                    nl = np.array([-(q - p)[1], (q - p)[0]]) / max(lg, 1e-6)
                    c0 = c0 + nl * (.10 + .08 * azar.random()) * (1 if sdf_caminos((c0 + nl * .15)[None])[0] > 0 else -1)
                    if sdf_caminos(c0[None])[0] < .06:
                        continue
                    z = z1(*c0) + .035
                    for j in range(3):
                        a = azar.random() * 6.283
                        u = np.array([math.cos(a), math.sin(a), 0]) * .018
                        P = np.array([c0[0], c0[1], z])
                        h = .04 + .055 * azar.random()
                        tri = np.array([P - u, P + u, P + [math.sin(a) * .03, -math.cos(a) * .03, h]])
                        col = tinta(m, "parque_cesped", rgb(varia("#6d8c3e", .15, azar)))
                        N = np.tile([0, 0, 1.0], (2, 3, 1))
                        m.tri(np.array([tri, tri[[1, 0, 2]]]), "parque_cesped", N=N, UV=np.tile([[0, 0], [.02, 0], [0, .05]], (2, 1, 1)), C=np.tile(col, (2, 3, 1)))
                    n += 1
    return n


# ------------------------------------------------------------ muros de contención (PQ-028 a 032)

def muros():
    m = pz.malla("muros_parque")
    huecos = [(e["base"], e["ancho"] / 2 + .45) for e in ESC]
    cush, _ = corta_borde(np.array(OBJ["PQ-006"]["linea"][-1], float), np.array(OBJ["PQ-006"]["linea"][-2], float))
    huecos.append((cush, 2.0))
    for a, b, lado in LADOS:
        lg = np.linalg.norm(b - a)
        d = (b - a) / lg
        fuera = np.array([d[1], -d[0]])
        cortes = [(0, lg)]
        for p, r in huecos:
            u = (p - a) @ d
            if abs((p - a) @ fuera) < 1.6 and -r < u < lg + r:
                cortes = [t for x0, x1 in cortes for t in ((x0, min(x1, u - r)), (max(x0, u + r), x1)) if t[1] - t[0] > .3]
        h = ALTO_MURO[lado]
        col = "#a39e93"
        for x0, x1 in cortes:
            n = max(1, round((x1 - x0) / 2.4))
            e = np.linspace(x0, x1, n + 1)
            for i in range(n):
                k = max(2, round((e[i + 1] - e[i]) / .8) + 1)
                u = np.linspace(e[i], e[i + 1], k)
                P = a + d * u[:, None]
                z = cota.cota(P[:, 0], P[:, 1])
                Q = np.column_stack([P, z])
                jun = .012
                Q[0, :2] += d * jun / 2
                Q[-1, :2] -= d * jun / 2
                cuerpo = [(0, -1.5), (0, h - .12), (-.012, h - .12), (-.45, h - .12), (-.45, -.4)]
                m.barrido(Q, (0, 0, 1), cuerpo, "c_hormigon", varia(col, .06, azar), suave=10)
                alb = [(-.01, h - .12), (.05, h - .12), (.05, h - .025), (.025, h), (-.45, h), (-.49, h - .025), (-.49, h - .12), (-.44, h - .12)]
                m.barrido(Q, (0, 0, 1), alb, "c_hormigon", varia("#b3aea2", .05, azar), suave=25)
                if lado != "cushman":
                    with m.en(0):
                        # zócalo sucio y chorretones bajo la albardilla
                        m.barrido(Q, (0, 0, 1), [(.004, -.2), (.004, .10 + .06 * azar.random())], "c_hormigon", "#6f6a5f", tapas=False)
                        for _ in range(int(azar.integers(1, 4))):
                            uu = azar.uniform(e[i] + .1, e[i + 1] - .1)
                            p = a + d * uu
                            f = Marco((p[0], p[1], float(cota.cota(*p))), d)
                            w, l = azar.uniform(.02, .07), azar.uniform(.15, h * .7)
                            m.cuad([f.p([-w, -w * .3, w * .3, w], [h - .12, h - .12 - l, h - .12 - l, h - .12], .003)], "c_hormigon", "#7d786c", marco=f)
        for x0, x1 in cortes:
            for u in (x0, x1):
                if .4 < u < lg - .4:                                    # machón a los lados de cada entrada
                    p = a + d * u - fuera * .22
                    f = Marco((p[0], p[1], float(cota.cota(*(a + d * u)))), d)
                    m.caja(f, -.3, .3, -1.0, h + .12, -.28, .28, "c_hormigon", "#a8a398", sin=("abajo",), bisel=.012)
                    m.caja(f, -.35, .35, h + .12, h + .22, -.33, .33, "c_hormigon", "#b3aea2", sin=(), bisel=.025)


def escaleras():
    m = pz.malla("escaleras_parque")
    for e in ESC:
        d3 = np.array([e["d"][0], e["d"][1], 0])
        n = -d3
        f = Marco((e["base"][0], e["base"][1], e["z0"]), np.cross([0, 0, 1], n)[:2])
        w, L, H, k = e["ancho"] / 2, e["largo"], e["alto"], e["n"]
        t, hu = H / k, e["huella"]
        for i in range(k):
            y0 = i * t
            c1 = -hu * i
            m.caja(f, -w, w, -1.0 if i == 0 else y0 - .02, y0 + t - .045, -L - .3, c1, "c_hormigon", varia("#a8a49a", .05, azar), sin=("atras", "abajo", "lados"))
            m.caja(f, -w, w, y0 + t - .045, y0 + t, -L - .3 if i == k - 1 else c1 - hu - .02, c1 + .022, "c_hormigon", varia("#9b978e", .06, azar), sin=("atras", "abajo", "lados"), bisel=.01)
            with m.en(0):                                            # canto gastado y sucio
                m.plano(f, -w, w, y0 + .002, y0 + .03 + .02 * azar.random(), c1 + .002, "c_hormigon", "#7f7b70")
        for s in (-1, 1):                                            # zancas macizas inclinadas
            a0, a1 = sorted((s * w, s * (w + .4)))
            per = [(.35, -1.2), (.35, .32), (0.0, .42), (-L + hu, H + .34), (-L - .45, H + .34), (-L - .45, -1.2)]
            X0 = f.p(a0, [p[1] for p in per], [p[0] for p in per])
            X1 = f.p(a1, [p[1] for p in per], [p[0] for p in per])
            col = "#b3aea2"
            T = triangular(np.array(per))
            for X, q in ((X0, -f.u), (X1, f.u)):
                nn = np.cross(X[T][:, 1] - X[T][:, 0], X[T][:, 2] - X[T][:, 0]).sum(0)
                m.tri(X[T] if nn @ q > 0 else X[T][:, ::-1], "c_hormigon", col, marco=f)
            cen = (X0.mean(0) + X1.mean(0)) / 2
            for i in range(len(per)):
                j = (i + 1) % len(per)
                Q = np.array([X0[i], X0[j], X1[j], X1[i]])
                nn = np.cross(Q[1] - Q[0], Q[2] - Q[0])
                m.cuad([Q if nn @ (Q.mean(0) - cen) > 0 else Q[::-1]], "c_hormigon", col, marco=f)


# ------------------------------------------------------------ Fuente de las Tortugas (PQ-039 y 040)

def npz(n):
    d = np.load(esculpir.OUT / f"{n}.npz")
    return [(d[f"V{i}"], d[f"F{i}"]) for i in range(3)]


def pon(m, figura, mat, pos, slot, colfn, espejo=False, escala_=1.0):
    """Coloca una figura esculpida: mat = giro 3x3, pos = traslación."""
    for niv, (V, F) in enumerate(npz(figura)):
        V = V * escala_
        if espejo:
            V = V * [1, -1, 1]
            F = F[:, ::-1]
        W = V @ mat.T + pos
        N = normales(W, F)
        with m.en(niv):
            malla_c(m, W, F, slot, colfn(W, N), N)


def giro_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def bezier(p, n):
    t = np.linspace(0, 1, n)[:, None]
    a, b, c, d = [np.asarray(x, float) for x in p]
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d


def chorro(m, puntos, r=.007):
    with m.en(0, 1):
        m.barras(puntos[:-1], puntos[1:], r * 2, "parque_chorro", lados=5)


def disco(m, c, r, z, slot, color, n=32, anillos=3, rfn=None):
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    R = rfn(th) if rfn else np.full(n, r)
    V = [[c[0], c[1], z]]
    for k in range(1, anillos + 1):
        V += [[c[0] + math.cos(a) * rr * k / anillos, c[1] + math.sin(a) * rr * k / anillos, z] for a, rr in zip(th, R)]
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for k in range(anillos - 1):
        for j in range(n):
            a, b = 1 + k * n + j, 1 + k * n + (j + 1) % n
            F += [(a, a + n, b + n), (a, b + n, b)]
    V, F = np.array(V), np.array(F)
    col = np.ones(3) if color is None else m.tinte(slot, color)
    m.tri(V[F], slot, N=np.tile([0, 0, 1.0], (len(F), 3, 1)), UV=(V[F][..., :2] - c) * [1, -1], C=np.broadcast_to(col, (len(F), 3, 3)))


def marmol_palido(V):
    """Mármol blanco rosado de las conchas y la taza (diapositivas de 1964 y 1974): claro, con nubes grises y vetas blancas."""
    a = ruido(V, .17, 31) * .65 + ruido(V, .05, 32) * .35
    c = mezcla(np.broadcast_to(rgb("#d2c0b6"), V.shape), rgb("#a89d9a"), (a - .50) * 4.5)
    c = mezcla(c, rgb("#c49b88"), (ruido(V, .22, 33) - .58) * 4)
    v = np.abs(ruido(V + ruido(V, .2, 34)[:, None] * .3, .12, 35) - .5)
    return mezcla(c, rgb("#efeae3"), (.04 - v) * 35)


def marmol_salmon(V):
    """La concha rojiza de la foto en color de 1964."""
    a = ruido(V, .15, 41) * .65 + ruido(V, .05, 42) * .35
    c = mezcla(np.broadcast_to(rgb("#c58c76"), V.shape), rgb("#a2654f"), (a - .50) * 4.5)
    v = np.abs(ruido(V + ruido(V, .2, 43)[:, None] * .3, .12, 44) - .5)
    return mezcla(c, rgb("#e3cfc2"), (.035 - v) * 35)


def cerrin(V, z0):
    """Basamento: mármol blanco con el cerco pardo anaranjado que deja el agua."""
    h = V[:, 2] - z0
    return mezcla(blanco(V), rgb("#8a5c33"), (.60 - h) * 7 * (.35 + ruido(V, .09, 45)))


def palomas(m, C):
    """Palomas posadas en el borde de la taza alta (diapositiva de 1974)."""
    for ang, rumbo, gris in ((.55, 2.4, "#555a63"), (1.05, 4.1, "#8d9096"), (1.45, .7, "#d3d1cc"), (2.9, 1.2, "#4a4e57"), (4.6, 5.5, "#666a72")):
        base = C + [.745 * math.cos(ang), .745 * math.sin(ang), 2.857]
        d = np.array([math.cos(rumbo), math.sin(rumbo), 0.0])
        l = np.array([-d[1], d[0], 0.0])
        for centro, ejes, sube, color in (((0, .085), (.115, .065, .062), .35, gris), ((.092, .172), (.040, .034, .036), 0, "#3d434d"),
                                          ((-.14, .075), (.085, .038, .014), -.10, "#3a3e45"), ((.137, .166), (.022, .008, .008), 0, "#2a2826")):
            for n, niv in ((10, 0), (6, 1)):
                lon = np.linspace(0, 2 * math.pi, n, endpoint=False)
                lat = np.linspace(-math.pi / 2, math.pi / 2, max(4, n // 2 + 1))
                u = np.cos(lat)[:, None] * np.cos(lon)[None, :] * ejes[0]
                v = np.cos(lat)[:, None] * np.sin(lon)[None, :] * ejes[1]
                w = np.sin(lat)[:, None] * np.ones(n)[None, :] * ejes[2]
                P = base + d * (centro[0] + u)[..., None] + l * v[..., None]
                P[..., 2] += centro[1] + w + u * sube
                with m.en(niv):
                    rejilla_uv(m, P, "c_hormigon", lambda V, c=color: rgb(c) * (.85 + .3 * ruido(V, .02, 46))[:, None])
        for s in (-1, 1):
            pie = base + l * s * .025
            with m.en(0):
                m.barras([pie], [pie + [0, 0, .05]], .009, "c_hormigon", "#a4554c", 4)


def concha(m, mw, pos, z0, color=None):
    """Concha de mármol rosado veteado: taza gallonada con el labio vuelto y dos roleos detrás. Ejes: +x hacia fuera."""
    perfil = [(.20, .52), (.30, .53), (.52, .57), (.74, .65), (.92, .76), (1.0, .88), (.97, .97), (.87, 1.02), (.86, 1.045), (.99, 1.07), (1.08, 1.095), (1.07, 1.125), (.98, 1.135), (.90, 1.11), (.84, 1.05), (.66, .96), (.35, .90), (.04, .88)]
    fuera = 12
    for nu, niv in ((48, 0), (20, 1), (9, 2)):
        per = perfil if niv < 2 else perfil[::3] + [perfil[-1]]
        th = np.linspace(0, 2 * math.pi, nu, endpoint=False)
        P = []
        for k, (r, z) in enumerate(per):
            v = min(1, max(0, (z - .52) / .5))
            exterior = k <= (8 if niv < 2 else 3)
            gal = np.abs(np.sin(th * 4.5 + v * 2.6)) ** .6                       # gallones en espiral
            g = 1 + (.13 * (gal - .65) * math.sin(math.pi * min(.95, v * .9 + .05)) if exterior else 0)
            labio = 1 + .07 * np.cos(2 * th) * (1 if .98 < z else 0) + .035 * np.cos(6 * th) * (1 if z > 1.0 else 0)
            x = .50 * r * np.cos(th) * g * labio
            y = .70 * r * np.sin(th) * g * labio
            zz = z + (.045 * np.cos(th) ** 2 - .02) * (1 if z > 1.0 else 0) * np.ones(nu)
            P.append(np.column_stack([1.22 + x, y, zz]))
        W = np.array(P) @ mw.T + pos - [0, 0, .10]
        with m.en(niv):
            rejilla_uv(m, W, "c_marmol", color or marmol_palido)
    d = mw @ [1, 0, 0]
    lat = mw @ [0, 1, 0]
    disco(pz_agua, (pos[:2] + d[:2] * 1.22), 0, z0 + .955, "parque_agua", None, 24, 2,
          rfn=lambda t: 1 / np.sqrt((np.cos(t - math.atan2(d[1], d[0])) / .41) ** 2 + (np.sin(t - math.atan2(d[1], d[0])) / .58) ** 2))
    for s in (-1, 1):                                                        # roleos del arranque
        t = np.linspace(0, 1, 34)
        a = t * 3.6 * math.pi
        rr = .15 * (1 - .78 * t)
        L = np.column_stack([.84 + rr * np.cos(a) * .8, np.full(34, s * .42) + s * .10 * t, 1.11 + rr * np.sin(a) * .55 + .04 + .06 * t])
        W = L @ mw.T + pos - [0, 0, .10]
        with m.en(0, 1):
            _tubo(m, W, np.linspace(.06, .022, 34), "c_marmol", rosa, 9)
    # pie
    c = pos + d * 1.20
    m.torno(c, [(.30, .0), (.30, .08), (.26, .11), (.25, .13)], "c_marmol", "#d0c9ba", 20)
    m.torno(c, [(.25, .13), (.27, .22), (.23, .31), (.20, .37), (.27, .41), (.24, .46)], "c_marmol", "#a9867c", 20)
    del lat


def _tubo(m, L, radios, slot, colfn, lados=8):
    T = np.gradient(L, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    ref = np.array([0, 0, 1.0])
    P = []
    x = None
    for t in T:
        x = np.cross(ref, t) if x is None else x - t * (x @ t)
        if np.linalg.norm(x) < 1e-6:
            x = np.cross([1.0, 0, 0], t)
        x = x / np.linalg.norm(x)
        P.append((x, np.cross(t, x)))
    th = np.linspace(0, 2 * math.pi, lados, endpoint=False)
    G = np.array([[L[i] + radios[i] * (math.cos(a) * P[i][0] + math.sin(a) * P[i][1]) for a in th] for i in range(len(L))])
    rejilla_uv(m, G, slot, colfn)


def placa_voluta(m, mw, pos):
    """Cartela blanca bajo la cabeza de cada delfín: tabla curva de canto redondeado con nervios y roleo abajo."""
    for k, (y, rr) in enumerate(((0, .045), (-.085, .030), (.085, .030), (-.16, .040), (.16, .040))):
        alto = 1.13 if k == 0 else 1.10 - .02 * (k > 2)
        L = bezier([(.72, y * 1.5, .56), (1.20, y * 1.3, .62), (.86, y, .90), (1.10, y * .8, alto)], 18) @ mw.T + pos
        with m.en(0, 1):
            _tubo(m, L, np.linspace(rr * 1.4, rr, 18), "c_marmol", blanco, 8)
    f = Marco(pos, (mw @ [0, 1, 0])[:2])
    per = np.array([(-.24, .50), (.24, .50), (.17, .78), (.21, .98), (.13, 1.13), (0, 1.17), (-.13, 1.13), (-.21, .98), (-.17, .78)])
    T = triangular(per)
    for c in (.95,):
        m.tri(f.p(per[:, 0], per[:, 1], c)[T], "c_marmol", "#d4cec0", marco=f)
        i, j = np.arange(len(per)), np.roll(np.arange(len(per)), -1)
        Q = np.stack([f.p(per[i, 0], per[i, 1], .80), f.p(per[j, 0], per[j, 1], .80), f.p(per[j, 0], per[j, 1], c), f.p(per[i, 0], per[i, 1], c)], 1)
        m.cuad(Q, "c_marmol", "#cfc9bb", marco=f)


pz_agua = None


def fuente():
    global pz_agua
    o = OBJ["PQ-040"]
    giro = math.radians(o.get("giro") or 10)
    cx, cy = CENTRO
    z0 = zmax(cx, cy, 2.6) + .025
    C = np.array([cx, cy, z0])
    m = pz.malla("fuente_tortugas")
    pz_agua = pz.malla("fuente_agua", sombra=False, colision="ninguna")

    # pilón: cuadrado de esquinas muy redondas y lados abombados, unos 5,3 m
    def rp(th, a=2.62, n=2.9):
        u = th - giro
        return a / (np.abs(np.cos(u)) ** n + np.abs(np.sin(u)) ** n) ** (1 / n)
    for n, niv in ((96, (0,)), (48, (1,)), (20, (2,))):
        th = np.linspace(0, 2 * math.pi, n, endpoint=False)
        Q = np.column_stack([cx + rp(th) * np.cos(th), cy + rp(th) * np.sin(th), np.full(n, z0)])
        per = [(0, -.1), (0, .09), (-.035, .12), (-.035, .30), (.005, .34), (.045, .39), (.045, .45), (.01, .495), (-.06, .50), (-.29, .50), (-.345, .465), (-.355, .40), (-.33, .34), (-.33, -.05)]
        with m.en(*niv):
            m.barrido(Q, (0, 0, 1), per, "c_hormigon", "#9d978b", cerrado=True)
            if n == 96:
                m.barrido(Q, (0, 0, 1), [(.008, -.02), (.008, .075)], "c_hormigon", "#6d685c", cerrado=True)
                m.barrido(Q, (0, 0, 1), [(-.332, .42), (-.332, .02)], "c_hormigon", "#565a48", cerrado=True)    # verdín dentro
    disco(m, CENTRO, 0, z0 + .03, "c_hormigon", "#5c6258", 48, 2, rfn=lambda t: rp(t) - .30)
    disco(pz_agua, CENTRO, 0, z0 + .38, "parque_agua", None, 72, 4, rfn=lambda t: rp(t) - .34)

    # basamento blanco de planta lobulada, con molduras
    for n, niv in ((96, (0,)), (48, (1,)), (16, (2,))):
        th = np.linspace(0, 2 * math.pi, n, endpoint=False)
        lob = np.abs(np.cos(2 * (th - giro - math.pi / 4))) ** 2.5
        R = .78 + .62 * lob
        Q = np.column_stack([cx + R * np.cos(th), cy + R * np.sin(th), np.full(n, z0)])
        per = [(.04, 0), (.04, .26), (0, .29), (0, .40), (.035, .43), (.035, .47), (.01, .50), (-.06, .51), (-.12, .54), (-.14, .60), (-.10, .63), (-.20, .66)]
        with m.en(*niv):
            m.barrido(Q, (0, 0, 1), per, "c_marmol", "#d6d0c2", cerrado=True)
            m.barrido(Q, (0, 0, 1), [(.047, .16), (.047, .26)], "c_marmol", "#8a5c33", cerrado=True)    # cerco del agua a .38
        with m.en(*niv):
            Ri = R - .2
            P = np.stack([np.column_stack([cx + Ri * k * np.cos(th), cy + Ri * k * np.sin(th), np.full(n, z0 + h)]) for k, h in ((1.0, .66), (.75, .70), (.5, .78), (.36, .86))])
            rejilla_uv(m, P, "c_marmol", lambda V: cerrin(V, z0))
    # pedestal, jarrón, fuste y taza
    m.torno(C, [(.50, .66), (.50, .74), (.44, .78), (.38, .86), (.40, .90), (.30, .96), (.23, 1.06), (.21, 1.18), (.26, 1.22), (.22, 1.27)], "c_marmol", "#d8d3c6", 40)
    jarron = [(.22, 1.27), (.34, 1.34), (.43, 1.46), (.47, 1.60), (.46, 1.72), (.40, 1.83), (.29, 1.91), (.21, 1.95), (.20, 1.98), (.27, 2.01), (.27, 2.05), (.18, 2.08), (.145, 2.16), (.14, 2.24), (.17, 2.27), (.235, 2.30), (.235, 2.34), (.16, 2.37), (.14, 2.42)]
    for n, niv in ((40, 0), (20, 1), (10, 2)):
        with m.en(niv):
            th = np.linspace(0, 2 * math.pi, n, endpoint=False)
            P = np.stack([np.column_stack([cx + r * np.cos(th), cy + r * np.sin(th), np.full(n, z0 + z)]) for r, z in jarron])
            rejilla_uv(m, P, "c_marmol", blanco)
    taza = [(.14, 2.40), (.33, 2.45), (.55, 2.52), (.69, 2.61), (.755, 2.70), (.75, 2.735), (.785, 2.76), (.80, 2.80), (.775, 2.845), (.73, 2.86), (.68, 2.85), (.66, 2.82), (.40, 2.755), (.02, 2.73)]
    for n, niv in ((64, 0), (28, 1), (12, 2)):
        with m.en(niv):
            th = np.linspace(0, 2 * math.pi, n, endpoint=False)
            P = np.stack([np.column_stack([cx + r * np.cos(th), cy + r * np.sin(th), np.full(n, z0 + z)]) for r, z in taza])
            rejilla_uv(m, P, "c_marmol", marmol_palido)
    disco(pz_agua, CENTRO, .665, z0 + 2.815, "parque_agua", None, 32, 2)
    palomas(m, C)

    for k in range(4):
        a = giro + math.pi / 4 + k * math.pi / 2
        mw = giro_z(a)
        concha(m, mw, C, z0, marmol_salmon if k == 3 else marmol_palido)
        placa_voluta(m, mw, C)
        pon(m, "efebo", mw, C, "parque_bronce", bronce, espejo=bool(k % 2))
        pon(m, "delfin", mw, C, "parque_bronce", bronce, espejo=bool(k % 2))
        # cartela con volutas entre concha y concha
        b = a + math.pi / 4
        mb = giro_z(b)
        for s in (-1, 1):
            t = np.linspace(0, 1, 30)
            an = t * 3.4 * math.pi
            rr = .13 * (1 - .75 * t)
            L = np.column_stack([np.full(30, .80), s * (.17 - rr * np.cos(an)), .80 + rr * np.sin(an)]) @ mb.T + C
            with m.en(0):
                _tubo(m, L, np.linspace(.04, .018, 30), "c_marmol", blanco, 7)
        with m.en(0, 1):
            _tubo(m, bezier([(.72, 0, .52), (.98, 0, .66), (.70, 0, .86), (.64, 0, .98)], 16) @ mb.T + C, np.linspace(.10, .06, 16), "c_marmol", blanco, 9)
        # mascarón y su chorro
        d = mb @ [1.0, 0, 0]
        pon(m, "mascaron", mb, C + d * .765 + [0, 0, 2.645], "c_marmol", lambda V, N: rosa(V) * .25 + blanco(V) * .75)
        boca = C + d * .875 + [0, 0, 2.59]
        chorro(pz_agua, bezier([boca, boca + d * .25 + [0, 0, -.02], C + d * 1.45 + [0, 0, 1.6], C + d * 1.55 + [0, 0, .38]], 22), .006)
        d = mw @ [1.0, 0, 0]
        pico = C + d * 1.335 + [0, 0, 1.13]
        chorro(pz_agua, bezier([pico, pico + d * .09, pico + d * .15 + [0, 0, -.02], pico + d * .19 + [0, 0, -.08]], 8), .006)
        # rebose de la concha al pilón
        labio = C + d * 1.76 + [0, 0, .99]
        chorro(pz_agua, bezier([labio, labio + d * .07, labio + d * .09 + [0, 0, -.30], labio + d * .10 + [0, 0, -.61]], 10), .004)


# ------------------------------------------------------------ Dancing Sprites y su pila (PQ-041 y 042)

def pano(m, L, anchos, normal, pliegues, amp, color):
    """Paño o cinta: banda a lo largo de L con pliegues, por las dos caras y con grueso."""
    n, k = len(L), 11
    T = np.gradient(L, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    lat = np.cross(T, normal)
    lat /= np.linalg.norm(lat, axis=1, keepdims=True)
    fue = np.cross(lat, T)
    v = np.linspace(-.5, .5, k)
    i = np.linspace(0, 1, n)
    G = L[:, None] + lat[:, None] * (v[None, :] * anchos[:, None])[..., None] + fue[:, None] * (amp * np.sin(v[None, :] * pliegues * 6.283 + i[:, None] * 5) * (.3 + i[:, None]))[..., None]
    for d, dentro in ((.005, False), (-.005, True)):
        H = G + fue[:, None] * d
        rejilla_uv(m, H, "parque_bronce", lambda V: bronce(V, np.tile([0, 0, .4], (len(V), 1)), "#3f4a3c", "#637e66", "#77856f"), cerrar_u=False, dentro=dentro)


def sprites():
    o = OBJ["PQ-042"]
    cx, cy = o["x"], o["y"]
    z0 = zmax(cx, cy, 1.6) - .02
    C = np.array([cx, cy, z0])
    m = pz.malla("sprites")
    n = 72
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    Q = np.column_stack([cx + 1.75 * np.cos(th), cy + 1.75 * np.sin(th), np.full(n, z0)])
    m.barrido(Q, (0, 0, 1), [(0, -.1), (0, .40), (-.025, .45), (-.23, .45), (-.26, .42), (-.26, -.05)], "c_hormigon", "#8c877a", cerrado=True)
    disco(m, np.array([cx, cy]), 1.52, z0 + .08, "c_hormigon", "#837e70", 56, 4)
    m.torno(C, [(.70, .06), (.70, .60), (.68, .63), (.66, .645), (.0, .65)], "c_hormigon", "#a39c89", 56)
    with m.en(0):                                                    # el árido visto del plinto
        for _ in range(500):
            a, h = azar.random() * 6.283, azar.uniform(.1, .6)
            p = C + [.70 * math.cos(a), .70 * math.sin(a), h]
            f = Marco(p, (-math.sin(a), math.cos(a)))
            r = azar.uniform(.005, .012)
            col = varia(["#b8b09a", "#77705f", "#a68f74", "#cfc8b4"][azar.integers(4)], .08, azar)
            m.cuad([f.p([-r, 0, r, 0], [0, -r, 0, r], .0035)], "c_hormigon", col, marco=f)
    col = lambda V, N: bronce(V, N, "#3f4a3c", "#637e66", "#8b9783")
    m.torno(C, [(.60, .645), (.61, .66), (.60, .715), (.56, .73), (.30, .725), (.0, .73)], "parque_bronce", "#3f4a3c", 56)
    P = C + [0, 0, .72]
    pon(m, "tronco", np.eye(3), P, "parque_bronce", col)
    for k in range(3):
        pon(m, f"nino{k}", np.eye(3), P, "parque_bronce", col)
        a = k * 2 * math.pi / 3
        R = giro_z(a)
        w = lambda *p: R @ np.array(p, float) + P
        with m.en(0, 1):
            # paño ceñido a la cadera que vuela hacia atrás
            aro = np.array([w(.375 + .095 * math.cos(t), .11 * math.sin(t), .46 - .05 * math.sin(t * .5 + .6)) for t in np.linspace(.3, 5.4, 22)])
            pano(m, aro, np.linspace(.07, .12, 22), np.array([0, 0, 1.0]) if False else np.array([0, 0, 1.0]), 1.6, .012, col) if False else None
            fuera = R @ [1.0, 0, 0]
            vuelo = bezier([w(.44, -.08, .49), w(.62, -.16, .46), w(.56, .06, .30), w(.70, .17, .20 + .08 * k)], 24)
            pano(m, vuelo, np.linspace(.10, .22, 24) * (1 - np.linspace(0, 1, 24) ** 4 * .8), fuera, 1.8, .022, col)
            cinta = bezier([w(.24, -.32, .65), w(.34, -.30, .50), w(.10, -.22, .40), w(.04, -.08, .30)], 18)
            pano(m, cinta, np.linspace(.035, .09, 18), np.array([0, 0, 1.0]), 1.1, .015, col)


# ------------------------------------------------------------ juego de la isla oval (aéreas de 1981 y 1982)

def juego():
    """Lo azulado de la aérea: solo se sabe el color y el sitio; se pone una cúpula de trepar de tubo, lo más sobrio de la época."""
    x, y = (float(v) for v in geo.de_calle(*ISLA_C))
    z = z1(x, y) + .02
    m = pz.malla("juego_parque", instancias=[(x, y, z, 12, 1)], colision="caja")
    R, H = 1.6, 1.55
    azul = "#649cc4"
    niveles = [(0.0, 8, 0.0), (.52, 8, .5), (.86, 4, 0.0)]                       # fracción de altura (ángulo), nudos y desfase
    anillos = []
    for ang, n, des in niveles:
        a = (np.arange(n) + des) * 2 * math.pi / n
        anillos.append(np.column_stack([R * math.cos(ang) * np.cos(a), R * math.cos(ang) * np.sin(a), np.full(n, H * math.sin(ang))]))
    cima = np.array([0, 0, H])
    barras = []
    for L in anillos:
        barras += [(L[i], L[(i + 1) % len(L)]) for i in range(len(L))]
    b, c, d = anillos
    for i in range(8):
        barras += [(b[i], c[i]), (b[(i + 1) % 8], c[i])]
    for i in range(4):
        barras += [(c[2 * i], d[i]), (c[2 * i + 1], d[i]), (d[i], cima)]
    for p, q in barras:
        col = varia(azul, .1, azar) if azar.random() > .12 else "#7d6a55"       # pintura saltada y óxido
        with m.en(0, 1):
            m.barras([p], [q], .045, "c_pintura", col, 8)
        with m.en(2):
            m.barras([p], [q], .06, "c_pintura", azul, 4)
    with m.en(0):
        for p in np.vstack(anillos + [cima[None]]):
            m.torno(p - [0, 0, .045], [(.0, 0), (.042, .02), (.046, .06), (.0, .095)], "c_hierro", "#3d4a55", 8)
        for p in b:
            m.torno((p[0], p[1], -.03), [(.11, 0), (.10, .05), (.03, .06)], "c_hormigon", "#938d80", 10)


# ------------------------------------------------------------ bancos (PQ-050 a 092)

def banco():
    ids = [f"PQ-0{i}" for i in range(50, 93)]
    _, eu, _, _ = geo.eje_california()
    base = math.degrees(math.atan2(eu[1], eu[0]))
    inst = []
    for i in ids:
        o = OBJ[i]
        x, y, g = o["x"], o["y"], o["giro"]
        if int(i[3:]) >= 66:                                         # los del paseo miran al paseo; 0,3 m adentro, por delante del seto
            s_, t_ = (float(v) for v in geo.a_calle(x, y))
            mira = 0 if s_ < 16 else 180 if s_ > 52 else 90 if t_ < 30 else 270
            g = base + mira
            x, y = x + .3 * math.cos(math.radians(g)), y + .3 * math.sin(math.radians(g))
        inst.append((x, y, z1(x, y), g + float(azar.uniform(-1.2, 1.2)), 1.0))
    m = pz.malla("banco_parque", instancias=inst, colision="caja")
    f = Marco((0, 0, 0), (0, 1))                                     # a = largo, c = hacia delante
    verde, hierro = "#34553f", "#2a3a2f"
    listones = [(c - .042, c + .042, .425 - .010 * abs(c - .02) * 4, c) for c in (-.155, -.060, .035, .130, .222)]
    for c0, c1, b, c in listones:
        with m.en(0, 1):
            m.caja(f, -1.0, 1.0, b - .030, b, c0, c1, "c_pintura", varia(verde, .09, azar), sin=(), bisel=.007)
    for b0, b1, c in ((.515, .605, -.230), (.635, .725, -.258), (.755, .850, -.288)):
        with m.en(0, 1):
            m.caja(f, -1.0, 1.0, b0, b1, c - .030, c, "c_pintura", varia(verde, .09, azar), sin=(), bisel=.008)
    with m.en(2):
        m.caja(f, -1.0, 1.0, .39, .43, -.20, .26, "c_pintura", verde, sin=())
        m.caja(f, -1.0, 1.0, .52, .85, -.30, -.25, "c_pintura", verde, sin=())
    for a in (-.90, 0, .90):
        def barra(pts, g=.028, lados=6):
            P = f.p(a, [p[1] for p in pts], [p[0] for p in pts])
            m.barras(P[:-1], P[1:], g, "c_hierro", hierro, lados)
        with m.en(0):
            barra([(.245, 0), (.232, .20), (.215, .385)])
            barra([(-.33, 0), (-.245, .18), (-.215, .385), (-.232, .52), (-.262, .68), (-.305, .86)], .032)
            barra([(.235, .388), (.0, .375), (-.215, .388)], .026)
            barra([(.225, .17), (.0, .235), (-.245, .17)], .018)
            for c in (.245, -.33):
                m.caja(f, a - .035, a + .035, 0, .012, c - .03, c + .03, "c_hierro", hierro, sin=("abajo",))
            for c0, c1, b, c in listones:                             # tornillos
                m.caja(f, a - .008, a + .008, b, b + .004, c - .008, c + .008, "c_hierro", "#5b5f55", sin=("abajo",))
            for b, c in ((.56, -.230), (.68, -.258), (.80, -.288)):
                m.caja(f, a - .008, a + .008, b - .008, b + .008, c, c + .004, "c_hierro", "#5b5f55")
        with m.en(1):
            barra([(.245, 0), (.215, .39)], .032, 4)
            barra([(-.33, 0), (-.215, .39), (-.305, .86)], .034, 4)
    for a in (-.985, .985):                                           # brazos de fundición en los extremos
        pts = bezier([(-.228, .57, 0), (-.05, .66, 0), (.20, .66, 0), (.27, .56, 0)], 10)
        pts = np.vstack([pts, bezier([(.27, .56, 0), (.31, .50, 0), (.22, .47, 0), (.235, .385, 0)], 8)[1:]])
        P = f.p(a, pts[:, 1], pts[:, 0])
        with m.en(0):
            m.barras(P[:-1], P[1:], .034, "c_hierro", hierro, 8)
        with m.en(1, 2):
            m.caja(f, a - .02, a + .02, .39, .63, .18, .24, "c_hierro", hierro, sin=())


# ------------------------------------------------------------ farolas (PQ-093 y 102) y mástil (PQ-045)

def farola():
    o = OBJ["PQ-093"]
    faroles = [OBJ[f"PQ-{n:03d}"] for n in (93, 94, 95, 96, 97, 98, 99, 100, 101)]
    m = pz.malla("farola_bellota", instancias=[(q["x"], q["y"], z1(q["x"], q["y"]), float(azar.uniform(0, 360)), 1) for q in faroles], colision="caja")
    f = Marco((0, 0, 0), (1, 0, 0))
    negro = "#1f2b26"
    base = [(.20, 0), (.20, .08), (.17, .12), (.17, .42), (.19, .45), (.13, .52), (.10, .72), (.12, .76), (.085, .80)]
    with m.en(0, 1):
        m.torno((0, 0, 0), base, "c_hierro", negro, 20)
    m._estriado(f, np.zeros(3), .80, 3.55, np.linspace(.082, .058, 9), np.linspace(0, 1, 9), 12, "c_hierro", negro, (0, 360)) if False else None
    with m.en(0):
        m._estriado(f, np.zeros(3), .80, 3.55, np.linspace(.082, .058, 9), np.linspace(0, 1, 9), 12, "c_hierro", negro, (0, 360))
    with m.en(1, 2):
        m.torno((0, 0, 0), [(.082, .0), (.082, .8), (.058, 3.55)], "c_hierro", negro, 8)
    m.torno((0, 0, 0), [(.062, 3.55), (.085, 3.60), (.065, 3.66), (.055, 3.74), (.12, 3.80), (.13, 3.86), (.10, 3.88)], "c_hierro", negro, 16)
    m.torno((0, 0, 0), [(.10, 3.88), (.17, 3.95), (.205, 4.07), (.19, 4.18), (.14, 4.27), (.10, 4.31)], "c_pintura", "#e8dfc0", 16)
    m.torno((0, 0, 0), [(.20, 4.27), (.22, 4.30), (.17, 4.33), (.09, 4.39), (.045, 4.41), (.035, 4.45), (.055, 4.48), (.02, 4.52), (.0, 4.58)], "c_hierro", negro, 16)
    with m.en(0):
        for k in range(8):
            a = k * math.pi / 4
            L = np.array([[r * math.cos(a), r * math.sin(a), z] for r, z in ((.103, 3.88), (.173, 3.95), (.208, 4.07), (.193, 4.18), (.143, 4.275))])
            m.barras(L[:-1], L[1:], .010, "c_hierro", negro)
    o = OBJ["PQ-102"]
    z = float(cota.cota(o["x"], o["y"]))
    m = pz.malla("farola_cushman", instancias=[(o["x"], o["y"], z, 0, 1)], colision="caja")
    gris = "#8d9092"
    m.torno((0, 0, 0), [(.19, -.2), (.19, .06), (.14, .10), (.135, .5), (.125, .52), (.085, 8.3), (.06, 8.35), (.0, 8.36)], "c_acero", gris, 14)
    _, eu, nt, _ = geo.eje_california()
    d = np.array([-nt[0], -nt[1], 0])                                # el brazo, sobre California
    pts = bezier([(0, 0, 8.0), d * .5 + [0, 0, 9.0], d * 1.3 + [0, 0, 9.15], d * 2.1 + [0, 0, 8.95]], 14)
    m.barras(pts[:-1], pts[1:], .075, "c_acero", gris, 8)
    g = Marco(pts[-1], d[:2])
    m.caja(g, -.05, .62, -.10, .06, -.14, .14, "c_acero", "#9a9d9e", sin=(), bisel=.04)
    m.caja(g, .18, .55, -.15, -.10, -.10, .10, "c_pintura", "#d9d6c4", sin=("arriba",), bisel=.02)


def mastil():
    o = OBJ["PQ-045"]
    x, y = o["x"], o["y"]
    z = z1(x, y)
    m = pz.malla("mastil_parque", instancias=[(x, y, z, 0, 1)], colision="caja")
    m.torno((0, 0, 0), [(.35, -.1), (.35, .14), (.28, .20), (.16, .22)], "c_hormigon", "#a39e93", 24)
    m.torno((0, 0, 0), [(.14, .20), (.14, .55), (.11, .60), (.10, 4.0), (.085, 9.0), (.05, 14.8), (.035, 14.85)], "c_pintura", "#e9e7df", 16)
    m.torno((0, 0, 0), [(.03, 14.85), (.085, 14.90), (.11, 14.98), (.085, 15.07), (.0, 15.11)], "c_dorado", "#c9a24a", 16)
    with m.en(0):
        f = Marco((0, 0, 0), (1, 0, 0))
        m.caja(f, -.012, .012, 1.30, 1.34, .08, .17, "c_hierro", "#3a3c3a", sin=())
        m.caja(f, -.012, .012, 1.22, 1.42, .15, .17, "c_hierro", "#3a3c3a", sin=())
        m.barras([(0, -.17, 1.3), (.012, -.14, 1.35)], [(0, -.07, 14.75), (-.012, -.06, 14.75)], .006, "c_pintura", "#cfccc0")
        m.caja(f, -.02, .02, 14.72, 14.80, .04, .09, "c_hierro", "#3a3c3a", sin=())


# ------------------------------------------------------------ caseta del jardinero y aseos (PQ-043)

def caseta():
    o = OBJ["PQ-043"]
    P = np.array(o["poligono"], float)
    if geo.area(P) < 0:
        P = P[::-1]
    cen = P.mean(0)
    z = float(min(zg(P[:, 0], P[:, 1])))
    m = pz.malla("caseta_parque")
    crema, marco_c = "#cdbd96", "#e3dcc8"
    lados = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        f = Marco.entre(a, b, z)
        lados.append((f, float(np.linalg.norm(b - a))))
    sur = max(range(len(lados)), key=lambda i: -lados[i][0].n[1] * lados[i][1])
    nor = max(range(len(lados)), key=lambda i: lados[i][0].n[1] * lados[i][1])
    for i, (f, w) in enumerate(lados):
        H = []
        if i == sur:
            H = [Hueco(w * .30, 1.45, .62, .66, prof=.14), Hueco(w * .70, 1.45, .62, .66, prof=.14)]
        if i == nor:
            H = [Hueco(w * .32, .12, .95, 2.15, prof=.12), Hueco(w * .72, 1.55, .55, .55, prof=.12)]
        m.muro(f, 0, w, -1.2, 3.0, H, "c_estuco", crema)
        for h in H:
            if h.h > 1.5:
                m.puerta(f, h, 1, "#4d4a3c", "c_pintura", tirador="c_bronce")
                m.recercado(f, h, .09, .03, slot="c_pintura", color=marco_c)
                m.caja(f, h.a - .65, h.a + .65, -.1, .12, 0, .35, "c_hormigon", "#9b978e", bisel=.01)
            else:
                m.ventana(f, h, "fija", "#d8d0ba", paneles=(2, 2), cortina=("nada", 0), vidrio="c_ventana")
                m.recercado(f, h, .09, .035, slot="c_pintura", color=marco_c, cerrado=True)
                m.alfeizar(f, h, "c_hormigon", "#c4bba4")
                with m.en(0):
                    m.cuad([f.p([h.a - .34, h.a - .2, h.a + .22, h.a + .36], [h.b - .09, h.b - .7, h.b - .55, h.b - .09], .002)], "c_estuco", "#b9a983", marco=f)
        # zócalo, pilastras de las esquinas y alero moldurado
        if i != nor:
            m.caja(f, 0, w, -.6, .42, 0, .035, "c_estuco", "#b7a783", sin=("atras", "lados"), bisel=.008)
        else:
            d = H[0]
            m.caja(f, 0, d.a - .48, -.6, .42, 0, .035, "c_estuco", "#b7a783", sin=("atras",))
            m.caja(f, d.a + .48, w, -.6, .42, 0, .035, "c_estuco", "#b7a783", sin=("atras",))
        with m.en(0):
            m.plano(f, 0, w, -.3, .16, .037, "c_estuco", "#8f8467")
        if w > 1.5:
            m.caja(f, .0, .22, .42, 2.82, 0, .03, "c_estuco", "#d4c5a0", sin=("atras",))
            m.caja(f, w - .22, w, .42, 2.82, 0, .03, "c_estuco", "#d4c5a0", sin=("atras",))
        m.moldura(f, -.02, w + .02, 2.80, CORNISA, .26, .24, "c_pintura", "#d8cfb4")
    m.bajante(lados[nor][0], lados[nor][1] - .12, .1, 2.85, color="#8f8a70")
    # cubierta de teja árabe a cuatro aguas
    ax = np.array(geo.eje_california()[1])
    r0, r1 = cen - ax * 1.35, cen + ax * 1.35
    ale = cen + (P - cen) * 1.13
    zA, zC = z + 3.04, z + 5.15
    Z = lambda p, h: np.array([p[0], p[1], h])
    n = len(ale)
    cual = [r0 if (p - cen) @ ax < 0 else r1 for p in ale]
    caras = []
    for i in range(n):
        a, b = ale[i], ale[(i + 1) % n]
        ka, kb = cual[i], cual[(i + 1) % n]
        if np.allclose(ka, kb):
            caras.append([Z(a, zA), Z(b, zA), Z(ka, zC)])
        else:
            caras.append([Z(a, zA), Z(b, zA), Z(kb, zC), Z(ka, zC)])
    for c in caras:
        for k in range(1, len(c) - 1):
            t = np.array([c[0], c[k], c[k + 1]])
            m.tri(t, "c_teja", "#a4503a", marco=Marco((c[0][0], c[0][1], 0), (c[1] - c[0])[:2]))
        # canales de teja: cobijas a lo largo de la pendiente
        A, B = c[0], c[1]
        ud = B - A
        lg = np.linalg.norm(ud)
        ud = ud / lg
        nn = np.cross(c[1] - c[0], c[2] - c[0])
        nn /= np.linalg.norm(nn)
        s = np.cross(nn, ud)                                          # pendiente arriba
        X = np.array([(q - A) @ ud for q in c])
        Y = np.array([(q - A) @ s for q in c])
        with m.en(0, 1):
            for x in np.arange(.12, lg - .05, .24):
                ys = []
                for k in range(len(c)):
                    x0, x1, y0, y1 = X[k], X[(k + 1) % len(c)], Y[k], Y[(k + 1) % len(c)]
                    if (x0 - x) * (x1 - x) < 0:
                        ys.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
                if len(ys) < 2 or max(ys) - min(ys) < .25:
                    continue
                p0 = A + ud * x + s * min(ys) + nn * .025
                p1 = A + ud * x + s * max(ys) + nn * .025
                m.barras([p0], [p1], .11, "c_teja", varia("#a4503a", .16, azar), 6)
    for i in range(n):
        a = ale[i]
        m.barras([Z(a, zA + .05)], [Z(cual[i], zC + .05)], .17, "c_teja", "#97472f", 8)
        b = ale[(i + 1) % n]
        m.cuad([[Z(a, zA - .07), Z(b, zA - .07), Z(b, zA), Z(a, zA)]], "c_pintura", "#cabf9f")
    m.barras([Z(r0, zC + .06)], [Z(r1, zC + .06)], .20, "c_teja", "#97472f", 8)
    T = triangular(ale)
    V = np.column_stack([ale, np.full(n, zA - .07)])
    m.tri(V[T][:, ::-1], "c_pintura", "#b9ae92")


def hojas():
    """Hojas secas sueltas sobre la explanada: solo se ven de cerca (nivel 0)."""
    r = np.random.default_rng(906)
    m = pz.malla("hojas_secas", sombra=False, colision="ninguna")
    P = r.uniform(POLI.min(0), POLI.max(0), (14000, 2))
    d = sdf_explanada(P)
    orilla = r.random(len(P)) < np.where(d > -1.2, .9, .22)          # se amontonan junto a los bordillos
    P = P[(d < -.12) & orilla][:750]
    z = zg(P[:, 0], P[:, 1])
    with m.en(0):
        for (x, y), h in zip(P, z):
            a, largo = r.random() * 6.283, r.uniform(.035, .07)
            u = np.array([math.cos(a), math.sin(a), 0]) * largo
            v = np.array([-math.sin(a), math.cos(a), 0]) * largo * r.uniform(.45, .8)
            c = np.array([x, y, h + .012])
            Q = np.array([c - u, c - v, c + u + [0, 0, r.uniform(0, .02)], c + v])
            m.tri(np.array([Q[[0, 1, 2]], Q[[0, 2, 3]]]), "c_hormigon", varia(["#8a6a3a", "#9c8146", "#6f5433", "#7d7a45"][r.integers(4)], .12, r))


# ------------------------------------------------------------ todo

t_matas = suelo()
muros()
escaleras()
fuente()
sprites()
juego()
hojas()
banco()
farola()
mastil()
caseta()
avisos = pz.guardar(rayos=28, dist=1.6, fuerza=.85, suelo=False)

# setos para la pieza de vegetación, en (s, t). PQ-023 y 024 bordean ahora las cuñas de césped del norte.
SETOS = {f"PQ-0{n}": [[round(float(v), 1) for v in geo.a_calle(*p)] for p in OBJ[f"PQ-0{n}"]["linea"]] for n in range(18, 26)}
SETOS["PQ-023"] = [[23.3, 58.3], [24.6, 61.6], [28.0, 65.6], [30.8, 68.9]]
SETOS["PQ-024"] = [[41.3, 66.3], [44.0, 62.8], [46.1, 58.3]]
(AQUI / "setos.json").write_text(json.dumps(SETOS, ensure_ascii=False, indent=1), encoding="utf-8")

PUESTOS = {"PQ-028": "muros_parque", "PQ-029": "muros_parque", "PQ-030": "muros_parque", "PQ-031": "muros_parque", "PQ-032": "muros_parque",
           "PQ-033": "escaleras_parque", "PQ-034": "escaleras_parque", "PQ-035": "escaleras_parque"}
_json = AQUI / "resumen.json"
_json.write_text(json.dumps({"escaleras": [{k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in e.items()} for e in ESC], "matas": t_matas, "avisos": avisos}, ensure_ascii=False, indent=1), encoding="utf-8")
