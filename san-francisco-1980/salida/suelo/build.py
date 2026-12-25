"""Construye las mallas del suelo (GLB escritos a mano, sin imágenes), instancias.json y materiales.json."""
import json
import os
import struct
import sys
from collections import defaultdict

from comun_suelo import *  # noqa: F403
import cota  # noqa: E402
import detalles  # noqa: E402

SEDE = AQUI
R = np.random.default_rng(1980)
OBJ = json.load(open(geo.RAIZ / "datos" / "objetos.json", encoding="utf-8"))
OBJ = OBJ if isinstance(OBJ, list) else OBJ["objetos"]
MIOS = [o for o in OBJ if o.get("pieza") == "suelo"]
PUESTOS = set()


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ---------------------------------------------------------------- acumulador de triángulos por trozo y ranura
TROZO = 60.0
acum = [defaultdict(list) for _ in range(3)]


def emite(nivel, ranura, P, UV, C, mira=None):
    """P (n,3,3) en (s, t, z) antihorario; UV (n,3,2); C (n,3,3) lineal. `mira`: hacia dónde debe apuntar la normal (s,t,z)."""
    P = np.asarray(P, float)
    if not len(P):
        return
    UV, C = np.asarray(UV, float), np.asarray(C, float)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ok = np.linalg.norm(n, axis=1) > 4e-4
    P, UV, C, n = P[ok], UV[ok], C[ok], n[ok]
    m = np.array([0, 0, 1.0]) if mira is None else np.asarray(mira, float)
    mal = (n * (m if m.ndim == 1 else m[ok])).sum(1) < 0
    for A in (P, UV, C):
        A[mal] = A[mal][:, [0, 2, 1]]
    k = np.floor((P[:, :, 0].mean(1) + 140) / TROZO).astype(int)
    for i in np.unique(k):
        q = k == i
        acum[nivel][(int(i), ranura)].append((P[q], UV[q], C[q]))


# ---------------------------------------------------------------- rejilla y triangulación
def lineas_rejilla(paso):
    s = np.arange(-140, 800 + paso / 2, paso)
    pt = 1.25 if paso == 2.0 else paso
    t = np.arange(-105, 108.75 + pt / 2, pt)
    if paso == 2.0:
        t = np.unique(np.concatenate([t[(t < -10) | (t > 10)], np.arange(-10, 10.001, .625)]))
    return s, t


def trocea(g, paso):
    """Polígono (st) -> triángulos (n,3,2) cortados por la rejilla."""
    if g.is_empty:
        return np.zeros((0, 3, 2))
    gs, gt = lineas_rejilla(paso)
    out = []
    partes = [g] if g.geom_type == "Polygon" else [p for p in shapely.get_parts(g) if p.geom_type in ("Polygon", "MultiPolygon")]
    for p in partes:
        for q in shapely.get_parts(p):
            x0, y0, x1, y1 = q.bounds
            i0, i1 = max(np.searchsorted(gs, x0, "right") - 1, 0), min(np.searchsorted(gs, x1), len(gs) - 1)
            j0, j1 = max(np.searchsorted(gt, y0, "right") - 1, 0), min(np.searchsorted(gt, y1), len(gt) - 1)
            if i1 <= i0 or j1 <= j0:
                continue
            I, J = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1))
            I, J = I.ravel(), J.ravel()
            cajas = shapely.box(gs[I], gt[J], gs[I + 1], gt[J + 1])
            shapely.prepare(q)
            entero = shapely.contains(q, cajas)
            for i, j in zip(I[entero], J[entero]):
                a, b, c, d = (gs[i], gt[j]), (gs[i + 1], gt[j]), (gs[i + 1], gt[j + 1]), (gs[i], gt[j + 1])
                out.append((a, b, c))
                out.append((a, c, d))
            resto = cajas[~entero]
            resto = resto[shapely.intersects(q, resto)]
            for pieza in shapely.intersection(resto, q):
                for r in shapely.get_parts(pieza):
                    if r.geom_type != "Polygon" or r.area < 1e-5:
                        continue
                    for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(r)):
                        out.append(tuple(tri.exterior.coords[:3]))
    return np.array(out, float).reshape(-1, 3, 2)


def alt(fn, p):
    x, y = geo.de_calle(p[..., 0], p[..., 1])
    return fn(x.ravel(), y.ravel()).reshape(x.shape)


def sobre_malla(fn, p, nivel):
    """Cota en los puntos p (…,2) interpolada entre las esquinas de la rejilla, como los triángulos de la calzada."""
    gs, gt = lineas_rejilla((2.0, 4.0, 10.0)[nivel])
    s, t = p[..., 0], p[..., 1]
    i = np.clip(np.searchsorted(gs, s, "right") - 1, 0, len(gs) - 2)
    j = np.clip(np.searchsorted(gt, t, "right") - 1, 0, len(gt) - 2)
    u, v = (s - gs[i]) / (gs[i + 1] - gs[i]), (t - gt[j]) / (gt[j + 1] - gt[j])
    esq = [np.stack([gs[i + a], gt[j + b]], -1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    za, zb, zc, zd = (alt(fn, e) for e in esq)
    return np.where(u >= v, za + u * (zb - za) + v * (zc - zb), za + v * (zd - za) + u * (zc - zd))


PEGADOS = ("suelo_pintura", "suelo_junta", "suelo_parche")


def superficie(nivel, ranura, g, fn, lado, color, dz=0.0, paso=None):
    T = trocea(g, paso or (2.0, 4.0, 10.0)[nivel])
    if not len(T):
        return
    z = (np.maximum(sobre_malla(fn, T, nivel), alt(fn, T)) if ranura in PEGADOS else alt(fn, T)) + dz
    P = np.dstack([T, z])
    UV = np.stack([T[..., 0], -T[..., 1]], -1) / lado
    C = color(T) if callable(color) else np.broadcast_to(color, P.shape)
    emite(nivel, ranura, P, UV, C)


# ---------------------------------------------------------------- color de la calzada: aceite, roderas, manchas
def valor(p, escala, semilla):
    """Ruido de valor continuo, -1..1."""
    g = np.random.default_rng(semilla).uniform(-1, 1, (256, 256))
    q = p / escala
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    i %= 256
    j = (i + 1) % 256
    a = g[i[..., 0], i[..., 1]] * (1 - f[..., 0]) + g[j[..., 0], i[..., 1]] * f[..., 0]
    b = g[i[..., 0], j[..., 1]] * (1 - f[..., 0]) + g[j[..., 0], j[..., 1]] * f[..., 0]
    return a * (1 - f[..., 1]) + b * f[..., 1]


def color_calzada(T):
    s, t = T[..., 0], T[..., 1]
    k = 1.0 + valor(T, 11, 1) * .07 + valor(T, 3.1, 2) * .06 + valor(T, 27, 4) * .06
    return np.repeat(k[..., None], 3, -1)


def color_liso(rgb, amp=.06, esc=7.0, semilla=5):
    base = np.asarray(rgb, float)

    def f(T):
        return base * (1 + valor(T, esc, semilla) * amp + valor(T, 1.9, semilla + 1) * amp * .5)[..., None]
    return f


# ---------------------------------------------------------------- tiras a lo largo (raíles, ranura, pintura)
def muestras(a, b, paso, eje):
    g = lineas_rejilla(paso)[eje]
    return np.concatenate([[a], g[(g > a + 1e-6) & (g < b - 1e-6)], [b]])


def cinta(nivel, ranura, eje, u0, u1, v0, v1, z0, z1, fn, lado, color, huecos=(), mira=None, paso=None, umet=None):
    """Franja de u0 a u1 (eje 0: a lo largo de s; eje 1: a lo largo de t) entre los desplazamientos v0 y v1,
    con alturas z0 y z1 sobre la superficie fn (que se toma en ref = media de v0 y v1 salvo que se indique)."""
    u = muestras(u0, u1, paso or (2.0, 4.0, 10.0)[nivel], eje)
    for h0, h1 in huecos:
        u = np.unique(np.concatenate([u, np.clip([h0, h1], u0, u1)]))
    a, b = u[:-1], u[1:]
    medio = (a + b) / 2
    q = np.ones(len(a), bool)
    for h0, h1 in huecos:
        q &= ~((medio > h0) & (medio < h1))
    a, b = a[q], b[q]
    if not len(a):
        return
    ref = (v0 + v1) / 2 if umet is None else umet

    def pts(uu, v, dz):
        p = np.stack([uu, np.full(len(uu), v)] if eje == 0 else [np.full(len(uu), v), uu], -1)
        base = np.stack([uu, np.full(len(uu), ref)] if eje == 0 else [np.full(len(uu), ref), uu], -1)
        z = alt(fn, p) if dz[1] else alt(fn, base)
        if ranura in PEGADOS:
            z = np.maximum(z, sobre_malla(fn, p, nivel))
        return np.column_stack([p, z + dz[0]]), np.column_stack([uu / lado, np.full(len(uu), -v / lado)])
    sigue = mira is None and abs(z0 - z1) < 1e-9     # plana: cada canto sigue su propia cota
    A, ua = pts(a, v0, (z0, sigue))
    B, ub = pts(b, v0, (z0, sigue))
    C_, uc = pts(b, v1, (z1, sigue))
    D, ud = pts(a, v1, (z1, sigue))
    P = np.concatenate([np.stack([A, B, C_], 1), np.stack([A, C_, D], 1)])
    UV = np.concatenate([np.stack([ua, ub, uc], 1), np.stack([ua, uc, ud], 1)])
    C = np.broadcast_to(color, P.shape)
    if ranura == "suelo_pintura":
        s_, t_ = P[..., 0], np.abs(P[..., 1])
        gasto = .12 * valor(P[..., :2], 2.3, 31) + .10 * valor(P[..., :2], .9, 32) - .06
        gasto -= .28 * (np.exp(-((t_ - 3.55) / .4) ** 2) + np.exp(-((t_ - 5.35) / .4) ** 2))
        C = C * np.clip(1 + gasto, .45, 1.1)[..., None]
    emite(nivel, ranura, P, UV, C, mira)


# ---------------------------------------------------------------- piezas
man, edif, parc = manzanas()
man = man.simplify(.025)
MARGEN = BANDA
calzada = MARGEN.difference(man)

# ---- vías
VIA_C = [1.55, -1.55]
RAIL_W, SLOT_W = 0.066, 0.058
# perfiles (desplazamiento, cota) respecto al centro de cada hierro
P_RAIL = [(-.066, 0), (-.026, .0008), (-.012, .001), (.000, -.004), (.008, -.034), (.040, -.034), (.047, -.003), (.066, 0)]
R_RAIL = ["suelo_rail_m", "suelo_rail", "suelo_rail_o", "suelo_ranura", "suelo_hierro_o", "suelo_rail_o", "suelo_rail_m"]
P_SLOT = [(-.058, 0), (-.021, .0008), (-.0125, .001), (-.0115, -.012), (-.0115, -.09), (.0115, -.09), (.0115, -.012), (.0125, .001), (.021, .0008), (.058, 0)]
R_SLOT = ["suelo_rail_m", "suelo_rail_b", "suelo_rail_o", "suelo_ranura", "suelo_ranura", "suelo_ranura", "suelo_rail_o", "suelo_rail_b", "suelo_rail_m"]
MATE = np.array((.24, .19, .15))
COL = {"suelo_rail": np.array((.82, .80, .76)), "suelo_rail_b": np.array((.48, .44, .39)), "suelo_rail_m": MATE, "suelo_rail_o": np.array((.13, .10, .08)),
       "suelo_hierro_o": np.full(3, .06), "suelo_ranura": np.ones(3)}
REAL = {k: "suelo_rail" for k in ("suelo_rail_b", "suelo_rail_m", "suelo_rail_o", "suelo_hierro_o")}
POWELL = sorted(float(np.mean(geo.a_calle(*np.array(o["linea"]).T)[0])) for o in MIOS if o["id"].startswith("PS-0") and o["tipo"] == "via_tranvia")


def centros_via():
    for c in VIA_C:
        yield c - .533, "rail", -1
        yield c, "ranura", 0
        yield c + .533, "rail", 1


FRANJAS_CAL = [box(-140, v - (.066 if k == "rail" else .058), 800, v + (.066 if k == "rail" else .058)) for v, k, _ in centros_via()]
# Powell: carril A, ranura, carril B de cada vía
FRANJAS_POW = []
for s in POWELL:
    cerca = [x for x in POWELL if abs(x - s) < 1.5]
    k = "ranura" if len(cerca) == 3 and s == sorted(cerca)[1] else "rail"
    FRANJAS_POW.append((s, k))
union_franjas = unary_union(FRANJAS_CAL + [box(s - (.066 if k == "rail" else .058), -104, s + (.066 if k == "rail" else .058), 108) for s, k in FRANJAS_POW])


def perfil(nivel, eje, centro, tipo, espejo, u0, u1, huecos):
    prof, ran = (P_RAIL, R_RAIL) if tipo == "rail" else (P_SLOT, R_SLOT)
    if espejo > 0:
        prof = [(-a, z) for a, z in prof][::-1]
        ran = ran[::-1]
    # en (s,t) la mira es la normal del tramo del perfil
    for (a, za), (b, zb), r in zip(prof[:-1], prof[1:], ran):
        nv, nz = -(zb - za), (b - a)
        mira = (0, nv, nz) if eje == 0 else (nv, 0, nz)
        cinta(nivel, REAL.get(r, r), eje, u0, u1, centro + a, centro + b, za, zb, cota.cota_calzada, .5, COL[r], huecos, mira=mira, umet=centro)


def vias():
    for nivel in range(3):
        for v, k, lado_ in centros_via():
            if nivel == 0:
                # la vía de Powell cruza: sus ranuras cortan los carriles de California
                huecos = [(s - .012, s + .012) for s, kk in FRANJAS_POW if kk == "ranura"]
                perfil(0, 0, v, k, lado_, -140, 800, huecos)
                for h0, h1 in huecos:                       # fondo del cruce
                    cinta(0, "suelo_ranura", 0, h0, h1, v - .06, v + .06, -.004, -.004, cota.cota_calzada, .5, COL["suelo_ranura"])
            elif nivel == 1:
                w = .06 if k == "rail" else .045
                cinta(1, "suelo_rail" if k == "rail" else "suelo_ranura", 0, -140, 800, v - w, v + w, .006, .006, cota.cota_calzada, .5, MATE * 1.3 if k == "rail" else np.ones(3))
            elif k == "ranura":
                cinta(2, "suelo_ranura", 0, -140, 800, v - .09, v + .09, .012, .012, cota.cota_calzada, .5, np.ones(3))
        for s, k in FRANJAS_POW:
            w = .066 if k == "rail" else .058
            cal = [(c - .6, c + .6) for c in VIA_C]
            if nivel == 0:
                esp = 0 if k == "ranura" else (-1 if s < np.mean([x for x in POWELL if abs(x - s) < 1.5]) else 1)
                perfil(0, 1, s, k, esp, -104, 108, cal)
                for h0, h1 in cal:                          # sobre las vías de California solo pasa el brillo del acero
                    for c in [(h0 + h1) / 2]:
                        cortes = [h0] + [x for d in (-.533, 0, .533) for x in (c + d - .066, c + d + .066)] + [h1]
                        for a, b in zip(cortes[::2], cortes[1::2]):
                            cinta(0, "suelo_rail" if k == "rail" else "suelo_ranura", 1, a, b, s - w, s + w, .002, .002, cota.cota_calzada, .5, MATE * 1.4 if k == "rail" else np.ones(3))
            elif k == "rail" or nivel == 1:
                cinta(nivel, "suelo_rail" if k == "rail" else "suelo_ranura", 1, -104, 108, s - w, s + w, .007, .007, cota.cota_calzada, .5, MATE * 1.3 if k == "rail" else np.ones(3))
    for o in MIOS:
        if o["tipo"] == "via_tranvia":
            PUESTOS.add(o["id"])


# entre carriles el pavimento es otro: más claro y en losas (Porter 1979)
ENTREVIA = unary_union([box(-140, c - .467, 800, c + .467).difference(box(-140, c - .058, 800, c + .058)) for c in VIA_C]).difference(union_franjas)

# ---- calzada, bordillos, aceras, solares
otros = []
for k, v in json.load(open(geo.RAIZ / "datos" / "terrenos.json", encoding="utf-8")).items():
    if k != "suelo":
        otros += [Polygon(st(np.array(a))) for a in v]
otros = unary_union(otros)
_f = geo.RAIZ / "datos" / "revision" / "frente_escalera.json"          # lo escribe «plaza»: esquina de acera ante la escalera de California
FRENTE = Polygon(json.load(open(_f, encoding="utf-8"))["st"]) if _f.exists() else Polygon()
otros = otros.difference(FRENTE)
casas = edif.buffer(-.45)
ejes_int = []
for p, g in geo.capa("ejes"):
    for l in geo.lineas(g):
        a = st(l)
        if a[:, 0].max() > -140 and a[:, 0].min() < 800 and np.abs(a[:, 1]).min() < 108:
            ejes_int.append(LineString(a))
ejes_int = unary_union(ejes_int)

interior = man.buffer(-.16, join_style=2)
dentro_banda = interior.intersection(BANDA)
callejon = ejes_int.intersection(man.buffer(-6)).buffer(2.6, cap_style=2).intersection(dentro_banda)
libre_parc = parc
acera = dentro_banda.difference(libre_parc).difference(callejon).difference(otros)
solar = dentro_banda.intersection(parc).difference(casas).difference(otros).difference(callejon)
sol = [q for q in shapely.get_parts(solar) if q.geom_type == "Polygon" and q.area > .5]
# asfalto solo donde hay aparcamiento a la vista (plano): el de Powell con California y el del interior de Stockton-Grant;
# el resto de huecos sin edificio, hormigón
APARCAMIENTOS = unary_union([box(300, -48, 321, -12.6), box(468, 26, 500, 66)])
aparc = unary_union(sol).intersection(APARCAMIENTOS)
patios = unary_union(sol).difference(APARCAMIENTOS)
# el retranqueo entre la acera y la fachada se pisa igual: las mismas losas hasta la pared (era una franja lisa que parecía arena)
tira = patios.intersection(acera.buffer(4.5, join_style=2))
patios = patios.difference(tira).difference(FRENTE)
tira = unary_union([tira, FRENTE.intersection(dentro_banda)])
acera = unary_union([acera.buffer(.01, join_style=2), tira.buffer(.01, join_style=2)]).buffer(-.01, join_style=2).intersection(dentro_banda)
alcorques = []
LISTA_ALC = geo.RAIZ / "datos" / "revision" / "alcorques.json"      # [{s, t, lado_m}], lo escribe la sesión principal con los árboles
if LISTA_ALC.exists():
    hoyos = [(a["s"], a["t"], a.get("lado_m", 1.2), a.get("que", "")) for a in json.load(open(LISTA_ALC, encoding="utf-8"))]
else:
    hoyos = [(o["s"], o["t"], 1.2, "") for o in OBJ if o.get("pieza") == "vegetacion" and o.get("tipo") == "arbol" and o.get("en_1980") != "no"
             and o.get("t") is not None and 8.8 < abs(o["t"]) < 13]
hondos, gruesos = [], []
for s_, t_, lado_m, que in hoyos:
    q = box(s_ - lado_m / 2, t_ - lado_m / 2, s_ + lado_m / 2, t_ + lado_m / 2).intersection(acera)
    if q.area > .3:
        alcorques.append(q)
        if "Fairmont" in que:
            hondos.append(q)
        elif "hierbas" in que:
            gruesos.append(q)
alcorques = unary_union(alcorques) if alcorques else Polygon()
hondos, gruesos = unary_union(hondos), unary_union(gruesos)
acera = acera.difference(alcorques)
franja = man.difference(interior).intersection(BANDA).difference(otros)


def suelos():
    detalles.panos(None, acera, cota.cota_acera, emite)
    for n in range(3):
        g = calzada.difference(union_franjas) if n == 0 else calzada
        g = g.difference(ENTREVIA)
        superficie(n, "suelo_calzada", g, cota.cota_calzada, 3.0, color_calzada)
        superficie(n, "suelo_entrevia", ENTREVIA.intersection(calzada), cota.cota_calzada, 2.2, color_liso((.96, .93, .9), .1, 2.6, 41))
        if n:
            superficie(n, "suelo_acera", acera, cota.cota_acera, 4.8, color_liso((1, 1, 1), .07))
        superficie(n, "suelo_calzada", callejon.difference(otros), cota.cota_acera, 3.0, color_liso((.92, .9, .88), .12))
        superficie(n, "suelo_calzada", aparc, cota.cota_acera, 3.0, color_liso((1.05, 1.04, 1.02), .16, 4.0))
        superficie(n, "suelo_patio", patios, cota.cota_acera, 2.5, color_liso(lin((200, 196, 190)) * 1.5, .15, 3.0))
        superficie(n, "suelo_patio", alcorques.difference(hondos), cota.cota_acera, 2.5, color_liso(lin((96, 74, 54)), .35, .45))
        superficie(n, "suelo_patio", hondos, cota.cota_acera, 2.5, color_liso(lin((66, 50, 38)), .3, .4), dz=-.04)
    for q in shapely.get_parts(hondos):                     # tierra hundida 4 cm: la pared del hoyo
        p = np.array(shapely.segmentize(shapely.geometry.polygon.orient(q, 1.0), 1.0).exterior.coords)
        z = alt(cota.cota_acera, p)
        a, b = np.column_stack([p[:-1], z[:-1]]), np.column_stack([p[1:], z[1:]])
        baja = np.array([0, 0, .04])
        P = np.concatenate([np.stack([a, b, b - baja], 1), np.stack([a, b - baja, a - baja], 1)])
        d = p[1:] - p[:-1]
        mira = np.column_stack([-d[:, 1], d[:, 0], np.zeros(len(d))])
        emite(0, "suelo_patio", P, P[:, :, [0, 2]] / 2.5, np.broadcast_to(lin((96, 90, 80)), P.shape), np.concatenate([mira, mira]))
    # el cerco del alcorque: un canto de hormigón hundido
    superficie(0, "suelo_patio", alcorques.buffer(.05, join_style=2).difference(alcorques).intersection(man), cota.cota_acera, 2.5, lin((120, 116, 108)), dz=.004)


# (s0, s1, t0, t1) de los tramos pintados de rojo: z1-011 (Mason), z3-014 y z4-009 (Grant)
ROJOS = [(131.0, 141.5, 8.0, 17.5),                        # esquina noroeste de California con Mason (sfm005-00851)
         (569.0, 578.8, 7.0, 15.0), (584.0, 591.0, 7.0, 15.0),   # esquinas norte de Grant y boca de incendio
         (584.0, 589.0, -11.5, -8.0),                      # tramo corto del sudeste (Porter 1979)
         (496.8, 498.2, 7.5, 9.5), (501.8, 503.2, 7.5, 9.5)]     # a los lados del vado del solar 750


def bordillos():
    """Canto de granito/hormigón: cara vertical, chaflán gastado y losa de 16 cm. Rojo donde lo enseñan las fotos."""
    rojo_mult = lin((152, 54, 43)) / lin((140, 137, 130))
    for n in range(2):
        paso = (1.0, 6.0)[n]
        for q in shapely.get_parts(man):
            q = shapely.geometry.polygon.orient(q, 1.0)          # así el interior queda siempre a la izquierda
            anillos = [q.exterior] + list(q.interiors)
            for k_an, an in enumerate(anillos):
                p = np.array(shapely.segmentize(an, paso).coords)     # conserva los vértices del canto: sin rendijas en las esquinas
                p = p[np.concatenate([[True], np.linalg.norm(np.diff(p, axis=0), axis=1) > .005])]
                p[-1] = p[0]
                d = np.diff(p, axis=0)
                d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
                v = d + np.roll(d, 1, 0)
                v = np.vstack([v, v[:1]])
                v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
                nor = np.column_stack([-v[:, 1], v[:, 0]])
                z0 = alt(cota.cota_calzada, p) - .03
                z1 = alt(cota.cota_acera, p + nor * .05)
                acum_l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
                secc = [(0.0, z0, 0, .62), (.0, z1 - .022, .15, .8), (.022, z1 + .001, .18, 1.3), (.165, alt(cota.cota_acera, p + nor * .165) + .001, .33, 1.0)]
                base = lin((168, 165, 158)) * 1.55
                tono_ = 1 + valor(np.column_stack([acum_l, acum_l * 0]) , 3.0, 9) * .14
                for i in range(3):
                    a0, za, va, ca = secc[i]
                    b0, zb, vb, cb = secc[i + 1]
                    A = np.column_stack([p + nor * a0, za])
                    B = np.column_stack([p + nor * b0, zb])
                    P = np.concatenate([np.stack([A[:-1], A[1:], B[1:]], 1), np.stack([A[:-1], B[1:], B[:-1]], 1)])
                    ua = np.column_stack([acum_l / 2.5, np.full(len(p), va / 2.5)])
                    ub = np.column_stack([acum_l / 2.5, np.full(len(p), vb / 2.5)])
                    UV = np.concatenate([np.stack([ua[:-1], ua[1:], ub[1:]], 1), np.stack([ua[:-1], ub[1:], ub[:-1]], 1)])
                    Ca = base * (tono_ * ca)[:, None]
                    Cb = base * (tono_ * cb)[:, None]
                    # roces de neumático en la cara y pintura roja comida en el canto y arriba
                    roce = valor(np.column_stack([acum_l, acum_l * 0 + i * 7.0]), .8, 12)
                    if i == 0:
                        Ca = Ca * (1 - np.clip(roce - .15, 0, 1) * .5)[:, None]
                        Cb = Cb * (1 - np.clip(roce - .15, 0, 1) * .5)[:, None]
                    rojo = np.zeros(len(p), bool)
                    for s0, s1, t0, t1 in ROJOS:
                        rojo |= (p[:, 0] > s0) & (p[:, 0] < s1) & (p[:, 1] > t0) & (p[:, 1] < t1)
                    gastado = np.clip(.12 + .5 * valor(np.column_stack([acum_l, acum_l * 0 + i * 3.0]), .7, 13), 0, .6)[:, None]
                    m_ = rojo_mult[None, :] * (1 - gastado) + gastado
                    Ca = np.where(rojo[:, None], Ca / (ca if i == 2 else max(ca, .9)) * m_, Ca)
                    Cb = np.where(rojo[:, None], Cb / (cb if cb < 1.2 else 1.3) * m_, Cb)
                    C = np.concatenate([np.stack([Ca[:-1], Ca[1:], Cb[1:]], 1), np.stack([Ca[:-1], Cb[1:], Cb[:-1]], 1)])
                    hacia = np.column_stack([-nor[:-1] * (1.0 if i < 2 else 0.0), np.full(len(p) - 1, [0.0, 1.0, 1.0][i])])
                    mira = np.concatenate([hacia, hacia])
                    dentro_b = (P[:, :, 0].mean(1) > -140) & (P[:, :, 0].mean(1) < 800) & (P[:, :, 1].mean(1) > -104) & (P[:, :, 1].mean(1) < 108)
                    emite(n, "suelo_bordillo", P[dentro_b], UV[dentro_b], C[dentro_b], mira[dentro_b])


# ---- pintura
def recorta_u(eje, v, u0, u1, ancho):
    """Tramos de la franja que caen sobre la calzada."""
    l = LineString([(u0, v), (u1, v)] if eje == 0 else [(v, u0), (v, u1)])
    out = []
    for g in shapely.get_parts(l.intersection(calzada)):
        if g.geom_type == "LineString" and g.length > .3:
            c = np.array(g.coords)[:, eje]
            out.append((c.min(), c.max()))
    return out


def raya(eje, v, u0, u1, ancho, color, trazo=None, z=.006):
    for a, b in recorta_u(eje, v, u0, u1, ancho):
        tramos = [(a, b)] if trazo is None else [(x, min(x + trazo[0], b)) for x in np.arange(a, b, sum(trazo))]
        for x, y in tramos:
            for n in range(3):
                if y - x > .05:
                    cinta(n, "suelo_pintura", eje, x, y, v - ancho / 2, v + ancho / 2, z + .004 * n, z + .004 * n, cota.cota_calzada, 2.0, color)


BLANCO, AMARILLO = lin((206, 203, 194)), lin((196, 152, 34))


def pintar():
    for o in MIOS:
        i = o["id"]
        if i.startswith(("CA-PIN", "CA-PAS")):
            a = np.column_stack(geo.a_calle(*np.array(o["linea"]).T))
            eje = 0 if np.ptp(a[:, 0]) > np.ptp(a[:, 1]) else 1
            u0, u1 = a[:, eje].min(), a[:, eje].max()
            v = float(a[:, 1 - eje].mean())
            if i.startswith("CA-PIN"):
                amar = "central" in o["nombre"]
                raya(eje, v, u0, u1, .11, AMARILLO if amar else BLANCO, (2, 4) if "discontinua" in o["nombre"] else None)
            else:
                raya(eje, v - 1.5, u0, u1, .3, BLANCO, z=.007)
                raya(eje, v + 1.5, u0, u1, .3, BLANCO, z=.007)
            PUESTOS.add(i)
        elif i.startswith("CA-MAR"):
            s, t = geo.a_calle(o["x"], o["y"])
            c = 1.55 if t > 0 else -1.55
            if abs(float(s) - 299) < 3:
                galones(297.0, c)                             # ante la garita de Powell no es una barra: dos galones (z3-016)
            else:
                raya(1, float(s), c - .72, c + .72, .28, AMARILLO, z=.008)
            PUESTOS.add(i)
    marcas_fotografiadas()
    # z2-024 (HAER 1981): flecha blanca de 3 m en el carril de Powell que sube hacia el norte
    pintura_libre(Polygon([(294.58, -10.0), (294.82, -10.0), (294.82, -8.0), (295.15, -8.0), (294.7, -7.0), (294.25, -8.0), (294.58, -8.0)]), BLANCO)


def pintura_libre(geom, color, z=.0085, niveles=(0, 1)):
    g = geom.intersection(calzada)
    if geom.area > 0:
        g = g.difference(union_franjas)
    for n in niveles:
        superficie(n, "suelo_pintura", g, cota.cota_calzada, 2.0, color, dz=z + .004 * n)


def galones(s, c):
    """Dos flechas amarillas que apuntan en el sentido de la marcha (vía norte: hacia el oeste)."""
    sentido = -1 if c > 0 else 1
    for k in range(2):
        a = s + k * 1.05 * -sentido
        pico = [(a, c - .72), (a + sentido * .75, c), (a, c + .72), (a - sentido * .36, c + .72), (a + sentido * .39, c), (a - sentido * .36, c - .72)]
        pintura_libre(Polygon(pico).buffer(0), lin((217, 165, 20)))


def marcas_fotografiadas():
    amar = lin((210, 162, 28))
    # z4-012 y z3-031 (Porter 1979): barra a través de la vía norte al este de Grant y dos equis, una a cada lado de la ranura
    pintura_libre(box(590.0, 1.55 - .9, 590.2, 1.55 + .9), amar)
    for t in (1.55 - .3, 1.55 + .3):
        for d in (-1, 1):
            pintura_libre(LineString([(589.35, t - .2 * d), (589.85, t + .2 * d)]).buffer(.045, cap_style=2), amar)
    # z4-019: raya diagonal y arco del giro en la mitad sureste del cruce de Grant
    pintura_libre(LineString([(586.4, -2.4), (581.6, -9.4)]).buffer(.075, cap_style=2), BLANCO)
    arco = [(590.0 + 6.6 * np.cos(a), -13.4 + 6.6 * np.sin(a)) for a in np.linspace(np.pi * .5, np.pi * .93, 18)]
    pintura_libre(LineString(arco).buffer(.075, cap_style=2), BLANCO)
    for s in (479.4, 480.6):                                  # z3-032: dos rayas cortas junto al bordillo sur
        pintura_libre(box(s, -9.15, s + .12, -8.55), BLANCO)


# ---- tapas
ATLAS = {"reg": (0, 0, .25, .5), "rej": (.25, 0, .5, .5), "chapa": (0, .5, .5, 1), "pge": (.5, 0, .75, .5), "tel": (.75, 0, 1, .5),
         "sfwd": (.5, .5, .75, 1), "horm": (.75, .5, 1, 1)}
REDONDAS = ("reg", "pge", "tel", "sfwd")


def tapa(s, t, ancho_s, ancho_t, clase, giro=0.0, dz=.006, fn=cota.cota_calzada, col=1.0, niveles=(0, 1)):
    u0, v0, u1, v1 = ATLAS[clase]
    c, sn = np.cos(giro), np.sin(giro)
    def m(a, b):
        return (s + a * c - b * sn, t + a * sn + b * c)
    if clase in REDONDAS:
        r = ancho_s / 2
        borde = [(np.cos(x), np.sin(x)) for x in np.linspace(0, 2 * np.pi, 21)]
        pts = [[(0, 0), a, b] for a, b in zip(borde[:-1], borde[1:])]
        P = np.array([[m(a * r, b * r) for a, b in tr] for tr in pts])
        UV = np.array([[(u0 + (u1 - u0) * (.5 + a * .49), v0 + (v1 - v0) * (.5 - b * .49)) for a, b in tr] for tr in pts])
    else:
        nx = max(int(round(ancho_s / 1.0)), 1)
        ny = max(int(round(ancho_t / 1.0)), 1)
        P, UV = [], []
        for i in range(nx):
            for j in range(ny):
                q = [(i / nx, j / ny), ((i + 1) / nx, j / ny), ((i + 1) / nx, (j + 1) / ny), (i / nx, (j + 1) / ny)]
                for tr in ((0, 1, 2), (0, 2, 3)):
                    P.append([m((q[k][0] - .5) * ancho_s, (q[k][1] - .5) * ancho_t) for k in tr])
                    UV.append([(u0 + (u1 - u0) * q[k][0], v1 - (v1 - v0) * q[k][1]) for k in tr])
        P, UV = np.array(P), np.array(UV)
    z = alt(fn, P) + dz
    P3 = np.dstack([P, z])
    for n in niveles:
        emite(n, "suelo_hierro", P3 + [0, 0, .004 * n], UV, np.full(P3.shape, col))


def tapas():
    for o in MIOS:
        if o["tipo"] != "tapa":
            continue
        i = o["id"]
        if o.get("linea"):
            a = np.column_stack(geo.a_calle(*np.array(o["linea"]).T))
            c = 1.55 if a[:, 1].mean() > 0 else -1.55
            for s in np.arange(a[:, 0].min() + 2, a[:, 0].max() - 1, 4.57):
                if min(abs(s - p) for p in (293.0,)) < 4:
                    continue
                tapa(s, c + .25 * np.sign(c), .5, .33, "chapa", niveles=(0,), col=1.25)
        else:
            s, t = (float(v) for v in geo.a_calle(o["x"], o["y"]))
            if i.startswith("CA-DEP"):
                c = 1.55 if t > 0 else -1.55
                tapa(s, c + .265 * np.sign(c), 2.5, .38, "chapa", col=1.15)
            elif i.startswith("CA-REJ"):
                t2 = np.sign(t) * (9.33 - .27)
                for l in recorta_u(1, s, t - 2.0, t + 2.0, .1):
                    t2 = l[1] - .27 if t > 0 else l[0] + .27
                tapa(s, t2, .9, .45, "rej", dz=.007)
            else:
                tapa(s, t, .9, .9, "reg", dz=.007)
        PUESTOS.add(i)


def menudencias():
    """Registros de calzada y tapas de contador de acera: sin prueba de su posición (datos/dudas)."""
    for s in np.arange(-120, 790, 23.0):
        t = float(R.choice([-7.0, -4.6, 0.0, 4.6, 7.0]))
        s2 = float(s + R.uniform(-6, 6))
        if calzada.contains(Point(s2, t)) and abs(s2 - 584) > 11:
            tapa(s2, t, .68, .68, str(R.choice(["reg", "reg", "pge", "tel", "sfwd"])), giro=R.uniform(0, 6), niveles=(0, 1))
    for s2, t, d, clase in ((588.0, 5.0, .75, "reg"), (585.0, -4.0, .25, "sfwd"), (583.0, -2.0, .25, "sfwd"), (581.5, 18.0, .75, "reg")):
        tapa(s2, t, d, d, clase, dz=.007)                     # z4-031 y z4-035 (Porter y la toma de 1979 desde Grant)
    tapa(468.0, -10.8, .6, .6, "reg", dz=.005, fn=cota.cota_acera)          # z3-032 (Welsh)
    for s in np.arange(-130, 790, 7.5):                       # registros de compañía y arquetas de hormigón en las aceras
        for lado_ in (-1, 1):
            s2, t = float(s + R.uniform(-3, 3)), float(lado_ * R.uniform(9.7, 11.8))
            clase = str(R.choice(["pge", "tel", "sfwd", "horm", "horm"]))
            d = {"pge": .6, "tel": .7, "sfwd": .28, "horm": .55}[clase] * float(R.uniform(.85, 1.1))
            if R.random() < .6 and acera.contains(box(s2 - d / 2, t - d / 2, s2 + d / 2, t + d / 2)):
                tapa(s2, t, d, d if clase != "horm" else d * .7, clase, dz=.0045, fn=cota.cota_acera, niveles=(0,), col=.95)
    for q in shapely.get_parts(parc):
        x0, y0, x1, y1 = q.bounds
        if not (9 < min(abs(y0), abs(y1)) < 16):
            continue
        s = x0 + R.uniform(1, max(x1 - x0 - 1, 1.1))
        t = 10.35 if y0 > 0 else -10.35
        if acera.contains(box(s - .3, t - .2, s + .3, t + .2)):
            tapa(float(s), t, .5, .3, "chapa", dz=.004, fn=cota.cota_acera, niveles=(0,), col=.9)


def juntas():
    """Juntas transversales de la losa reflejadas en el asfalto, selladas con betún (cada 4,6 m, a tramos)."""
    libre = calzada.difference(union_franjas.buffer(.02)).difference(ENTREVIA)
    n = 0
    for s in np.arange(-135, 795, 4.6):
        for a, b in ((-9.3, -3.1), (3.1, 9.3)):
            if R.random() < .35 or min(abs(s - c) for c in (0, 146.5, 293.3, 440.6, 581.5, 717)) < 8:
                continue
            pts = [(float(s + R.uniform(-.09, .09)), float(t)) for t in np.linspace(a, b - R.uniform(0, 1.5), 5)]
            q = LineString(pts).buffer(.011, cap_style=2).intersection(libre)
            superficie(0, "suelo_junta", q, cota.cota_calzada, 1.0, np.full(3, float(R.uniform(.8, 1.3))), dz=.003)
            n += 1
    return n


def vados():
    PUESTOS.update(("PZ-108", "SA-032"))  # rebaje en cota.py; aquí las dos juntas laterales
    for s, t, ancho in cota.VADOS:
        lado_ = np.sign(t)
        t0, t1 = sorted((float(lado_ * 12.9), float(t + lado_ * .2)))
        for d in (-ancho / 2, ancho / 2):
            q = box(s + d - .012, t0, s + d + .012, t1).intersection(acera)
            superficie(0, "suelo_patio", q, cota.cota_acera, 2.5, lin((80, 78, 74)), dz=.004)


def parches():
    """Parches y zanjas de compañía sobre el asfalto (el dibujo no está probado)."""
    hechos = []
    for _ in range(420):
        s = R.uniform(-135, 795)
        t = R.uniform(-8.6, 8.6)
        r = R.random()
        if r < .45:
            w, h = R.uniform(1, 3.5), R.uniform(.6, 1.6)
        elif r < .8:
            w, h = R.uniform(.45, .9), R.uniform(2.5, 8)          # zanja de acometida, de lado a lado
        else:
            w, h = R.uniform(5, 16), R.uniform(.5, .9)            # zanja a lo largo
        if R.random() < .2:
            s = R.choice([0, 146.5, 293.3, 440.6, 581.5, 717]) + R.uniform(-5, 5)
            t = R.uniform(-90, 90)
            w, h = h, w
        q = box(s - w / 2, t - h / 2, s + w / 2, t + h / 2)
        q = q.intersection(calzada).difference(union_franjas.buffer(.12)).difference(ENTREVIA)
        if q.area < .4 or any(q.intersects(x) for x in hechos):
            continue
        hechos.append(q)
        k = float(R.choice([.72, .8, .86, 1.18, 1.28]))
        superficie(0, "suelo_parche", q, cota.cota_calzada, 2.0, color_liso((k, k, k), .08, 1.5, int(R.integers(20, 90))), dz=.004)
        superficie(1, "suelo_parche", q, cota.cota_calzada, 2.0, np.full(3, k), dz=.008)
        if len(hechos) >= 190:
            break
    libre = calzada.difference(union_franjas.buffer(.03)).difference(ENTREVIA)
    detalles.juntas_entrevia(superficie, ENTREVIA.intersection(calzada))
    print("grietas", detalles.grietas(superficie, libre, acera, alcorques, hechos))
    return len(hechos)


# ---------------------------------------------------------------- GLB
TOPE = {"suelo_calzada": 1.35, "suelo_parche": 1.35, "suelo_bordillo": 1.35, "suelo_acera": 1.2}


def glb(ruta, prims):
    buf = bytearray()
    vistas, acc, primitivas, mats = [], [], [], []

    def mete(a, comp, tipo, norm=False, minmax=False):
        while len(buf) % 4:
            buf.append(0)
        vistas.append({"buffer": 0, "byteOffset": len(buf), "byteLength": a.nbytes, "target": 34963 if tipo == "SCALAR" else 34962})
        buf.extend(a.tobytes())
        d = {"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
        if norm:
            d["normalized"] = True
        if minmax:
            d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        acc.append(d)
        return len(acc) - 1

    for ranura, P, UV, C in prims:
        st_ = P.reshape(-1, 3)
        x, y = geo.de_calle(st_[:, 0], st_[:, 1])
        pos = np.column_stack([x, st_[:, 2], -y]).astype(np.float32)
        tri = pos.reshape(-1, 3, 3).astype(float)
        fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        col = np.concatenate([np.clip(C.reshape(-1, 3) / TOPE.get(ranura, 1.0), 0, 1), np.ones((len(pos), 1))], 1).astype(np.float32)
        uv = UV.reshape(-1, 2).astype(np.float32)
        # vértices compartidos: normal media por posición en las superficies, plana en lo que tiene aristas
        fnv = np.repeat(fn, 3, 0)
        clave = np.column_stack([np.round(pos * 500), np.round(uv * 2000), np.round(col[:, :3] * 255),
                                 np.round(fnv / np.maximum(np.linalg.norm(fnv, axis=1, keepdims=True), 1e-12) * 2)])
        _, primero, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True)
        nor = np.zeros((len(primero), 3))
        np.add.at(nor, inv.ravel(), fnv)
        nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-12)
        atr = {"POSITION": mete(pos[primero], 5126, "VEC3", minmax=True), "NORMAL": mete(nor.astype(np.float32), 5126, "VEC3"),
               "TEXCOORD_0": mete(uv[primero], 5126, "VEC2"), "COLOR_0": mete(col[primero], 5126, "VEC4")}
        ind = mete(inv.ravel().astype(np.uint32), 5125, "SCALAR")
        mats.append({"name": ranura, "pbrMetallicRoughness": {}})
        primitivas.append({"attributes": atr, "indices": ind, "material": len(mats) - 1})
    while len(buf) % 4:
        buf.append(0)
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": ruta.stem}],
         "meshes": [{"primitives": primitivas}], "materials": mats, "accessors": acc, "bufferViews": vistas, "buffers": [{"byteLength": len(buf)}]}
    js = json.dumps(j).encode()
    js += b" " * (-len(js) % 4)
    tmp = ruta.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(buf)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))
    os.replace(tmp, ruta)


def fijar_cota():
    """La cota publicada (`a` de suelo_final.npz) es exactamente la malla que se pisa; zc y zs quedan como estaban."""
    with np.load(cota.FICHERO) as f:
        d = {k: f[k] for k in f.files}
    a = d["a"].copy()
    x0, y1, paso = float(d["x0"]), float(d["y1"]), float(d["paso"])
    for (_, ranura), l in acum[0].items():
        if ranura not in ("suelo_calzada", "suelo_entrevia", "suelo_acera", "suelo_patio", "suelo_bordillo"):
            continue
        P = np.concatenate([x[0] for x in l])
        x, y = geo.de_calle(P[..., 0], P[..., 1])
        col, fil = (x - x0) / paso - .5, (y1 - y) / paso - .5
        for c, f, z in zip(col, fil, P[..., 2]):
            den = (f[1] - f[2]) * (c[0] - c[2]) + (c[2] - c[1]) * (f[0] - f[2])
            if abs(den) < 1e-6:
                continue
            C, F = np.meshgrid(np.arange(int(np.ceil(c.min())), int(c.max()) + 1), np.arange(int(np.ceil(f.min())), int(f.max()) + 1))
            u = ((f[1] - f[2]) * (C - c[2]) + (c[2] - c[1]) * (F - f[2])) / den
            v = ((f[2] - f[0]) * (C - c[2]) + (c[0] - c[2]) * (F - f[2])) / den
            q = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001)
            a[F[q], C[q]] = u[q] * z[0] + v[q] * z[1] + (1 - u[q] - v[q]) * z[2]
    d["a"] = a
    np.savez_compressed(cota.FICHERO, **d)


def materiales():
    def suelo(a, b, **kw):
        d = {"tipo": "suelo", "a": a, "b": b, "ea": 1.0, "eb": .8, "me": .3, "grietas": 0.0, "hojas": 0.0, "hojarasca": 0.0, "macro": .35,
             "losas": 0, "fuerza": 1.0, "pinta": 0.0, "color": f"tex/{a}.png", "normal": f"tex/{a}_n.png", "rugosidad": f"tex/{a}_r.png",
             "color_vertice": True}
        d.update(kw)
        return d

    def op(color, **kw):
        d = {"tipo": "opaco", "color": color, "rugosidad": .85, "color_vertice": True}
        d.update(kw)
        return d
    des = {"desgaste": "tex/suelo_desgaste.png", "desgaste_marco": detalles.marco()}
    m = {
        "suelo_calzada": suelo("suelo_asfalto_a", "suelo_asfalto_b", grietas=.55, me=.46, fuerza=1.15, macro=.6, tinte=[1.6, 1.46, 1.3], **des),
        "suelo_parche": suelo("suelo_asfalto_a", "suelo_asfalto_b", ea=1.0, me=.6, fuerza=.8, tinte=[1.6, 1.46, 1.3], **des),
        "suelo_entrevia": suelo("suelo_asfalto_a", "suelo_asfalto_b", ea=1.0, me=.25, grietas=.25, fuerza=.6, tinte=[2.27, 2.16, 2.0], **des),
        "suelo_calca": op("tex/suelo_calcas.png", tipo="recortado", rugosidad=.8),
        "suelo_acera": op("tex/suelo_acera.png", normal="tex/suelo_acera_n.png", rugosidad=.82),
        "suelo_patio": op("tex/suelo_hormigon.png", normal="tex/suelo_hormigon_n.png", rugosidad=.88),
        "suelo_bordillo": op("tex/suelo_hormigon.png", normal="tex/suelo_hormigon_n.png", rugosidad=.7),
        "suelo_pintura": op("tex/suelo_pintura.png", tipo="recortado", rugosidad=.6),
        "suelo_hierro": op("tex/suelo_hierro.png", normal="tex/suelo_hierro_n.png", rugosidad=.45, metal=.55),
        "suelo_rail": op("tex/suelo_acero.png", rugosidad=.62, metal=.45),
        "suelo_ranura": op([0.006, 0.0055, 0.005], rugosidad=.9),
        "suelo_junta": op([0.03, 0.029, 0.027], rugosidad=.6),
    }
    for k, v in TOPE.items():
        m[k]["tinte"] = [round(v * x, 3) for x in m[k].get("tinte", [1, 1, 1])]
    json.dump(m, open(SEDE / "materiales.json", "w", encoding="utf-8"), indent=1)


def escribir():
    mallas, inst, tri = {}, {}, [0, 0, 0]
    trozos = sorted({k[0] for k in acum[0]})
    for t in trozos:
        nombre = f"suelo_c{t:02d}"
        for n in range(3):
            prims = []
            for (i, ranura), l in sorted(acum[n].items()):
                if i == t:
                    P, UV, C = (np.concatenate([x[k] for x in l]) for k in range(3))
                    tri[n] += len(P)
                    prims.append((ranura, P, UV, C))
            glb(SEDE / (nombre + ("" if n == 0 else f"_lod{n}") + ".glb"), prims)
        mallas[nombre] = {"lods": 3, "colision": "compleja", "sombra": False, "distancia_max": 0, "pantallas": [1.0, .25, .08]}
        inst[nombre] = [[0, 0, 0, 0, 1]]
    json.dump({"mallas": mallas, "instancias": inst}, open(SEDE / "instancias.json", "w", encoding="utf-8"))
    return tri, len(trozos)


if __name__ == "__main__":
    suelos(); print("suelos", flush=True)
    bordillos(); vias(); pintar(); tapas(); menudencias(); vados()
    hidrantes = [(o["s"], o["t"]) for o in OBJ if o.get("tipo") in ("hidrante", "boca_incendio") or "-HID-" in o["id"]]
    detalles.atlas(AQUI / "tex" / "suelo_calcas.png")
    detalles.desgaste(man, AQUI / "tex" / "suelo_desgaste.png")
    print("calcas", detalles.calcas(emite, man, calzada.difference(union_franjas), acera, alcorques, hidrantes, hondos, gruesos))
    print("parches", parches(), "juntas", juntas())
    fijar_cota()
    materiales()
    tri, n = escribir()
    faltan = [o["id"] for o in MIOS if o["id"] not in PUESTOS and o["tipo"] != "pavimento"]
    for o in MIOS:
        if o["id"].startswith(("CA-ACE", "CA-CAL")):
            PUESTOS.add(o["id"])
    faltan = [o["id"] for o in MIOS if o["id"] not in PUESTOS]
    json.dump({"triangulos": tri, "trozos": n, "puestos": sorted(PUESTOS), "faltan": faltan}, open(SEDE / "resumen.json", "w"))
    print("triángulos", tri, "trozos", n, "puestos", len(PUESTOS), "faltan", faltan)
    cuenta = defaultdict(int)
    for (i, r), l in acum[0].items():
        cuenta[r] += sum(len(x[0]) for x in l)
    print(dict(cuenta))
