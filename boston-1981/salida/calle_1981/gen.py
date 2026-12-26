"""Lo que va por las calles además del mobiliario: postes y cables, tendederos en patios, tapas, rejillas y pintura de cruces.

    python -X utf8 salida/calle_1981/gen.py
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from calle import *  # noqa: E402,F403
from calle import _casas  # noqa: E402
from suelo_real import RODADA, suelo  # noqa: E402
from kit import Marco, Pieza  # noqa: E402

azar = np.random.default_rng(704)
CR = cruces()
pz = Pieza("calle_1981")
TROZO = 120.0
mallas = {}


def m_en(clase, x, y, **kw):
    k = (clase, int(x // TROZO), int(y // TROZO))
    if k not in mallas:
        mallas[k] = pz.malla(f"{clase}_{k[1] + 20}_{k[2] + 20}", colision="ninguna", **kw)
    return mallas[k]


def cable(m, a, b, flecha, grueso=.022, tramos=6, color="#15130f"):
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 1, tramos + 1)[:, None]
    P = a + (b - a) * t
    P[:, 2] -= flecha * 4 * t[:, 0] * (1 - t[:, 0])
    m.barras(P[:-1], P[1:], grueso, "c_negro", color, lados=3)
    return P


print("fase", flush=True)
# ------------------------------------------------------------ postes de madera y cables (Tileston Street; North Hudson Street)
postes = []
for c in CALLES:
    if c["nombre"] not in ("Tileston Street", "North Hudson Street"):
        continue
    anterior = None
    for p, u in a_lo_largo(c["L"], 24, 2.0, 1.0):
        s = bordillo(c, p, u, 1) or bordillo(c, p, u, -1)
        if not s:
            anterior = None
            continue
        x, y = s[:2]
        z = float(cota(x, y))
        nn = np.array([-u[1], u[0]])
        postes.append(fila(x, y, rumbo(nn)))
        if anterior and math.dist((x, y), anterior[:2]) < 40:
            m = m_en("cables", x, y, sombra=False)
            for d, h in ((-.55, 8.55), (0, 8.55), (.55, 8.55), (0, 6.6)):
                cable(m, (anterior[0] + anterior[3][0] * d, anterior[1] + anterior[3][1] * d, anterior[2] + h), (x + nn[0] * d, y + nn[1] * d, z + h), .25)
        anterior = (x, y, z, nn)
if postes:
    m = pz.malla("poste_madera", postes)
    m.torno((0, 0, 0), [(.17, 0), (.11, 8.9), (0, 8.95)], "c_madera", "#5a4a3a", n=9)
    m.barras((-.75, 0, 8.45), (.75, 0, 8.45), .11, "c_madera", "#4c3e30")
    with m.en(0):
        for d in (-.55, 0, .55):
            m.torno((d, 0, 8.5), [(.035, 0), (.045, .09), (0, .13)], "c_pintura", "#3f6b5c", n=8)

print("fase", flush=True)
# ------------------------------------------------------------ tendederos entre fachadas traseras y callejones (foto junto a Endicott Street, 1975)
via_y_acera = VIA.union(ACERA).buffer(.3)
ROPA = ("#e8e4d8", "#e8e4d8", "#d9d5ca", "#7d93b5", "#a4433b", "#d7b65a", "#5d7a64", "#c98f95", "#3d4a66", "#8a6f52")
usados = []
n_tend = 0
lados = []
for e, casa in zip(E, CASAS):
    P = np.array(e["p"], float)
    if not ZONA.intersects(casa) or len(P) < 3:
        continue
    area = .5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area < 0:
        P = P[::-1]
    for a, b in zip(P, np.roll(P, -1, axis=0)):
        if np.linalg.norm(b - a) > 3.5:
            lados.append((a, b, float(e.get("alto", 10)), casa))
for i in azar.permutation(len(lados)):
    a, b, alto, casa = lados[i]
    u = (b - a) / np.linalg.norm(b - a)
    fuera = np.array([u[1], -u[0]])
    p = a + (b - a) * float(azar.uniform(.25, .75))
    rayo = LineString([p + fuera * .15, p + fuera * 7.5])
    mejor = None
    for j in _casas.query(rayo, predicate="intersects"):
        otra = CASAS[j]
        if otra.equals(casa):
            continue
        d = Point(p).distance(rayo.intersection(otra))
        if mejor is None or d < mejor[0]:
            mejor = (d, float(E[j].get("alto", 10)))
    if not mejor or not 2.2 < mejor[0] < 7.5:
        continue
    q = p + fuera * mejor[0]
    med = (p + q) / 2
    if via_y_acera.intersects(Point(med)) or not ZONA.contains(Point(med)) or any(np.linalg.norm(med - o) < 6.5 for o in usados):
        continue
    tope = min(alto, mejor[1]) - 1.2
    if tope < 3.6 or azar.random() > .55:
        continue
    usados.append(med)
    m = m_en("tendederos", med[0], med[1], sombra=True, distancia_max=130)
    base = float(cota(*med))
    for _ in range(int(azar.integers(1, 3))):
        h = base + float(azar.uniform(3.2, tope))
        sep = u * float(azar.uniform(-1, 1))
        P = cable(m, (*(p + sep), h), (*(q + sep), h), .12, .012, 8, "#8d8a80")
        n_tend += 1
        largo = mejor[0]
        s = float(azar.uniform(.2, .6))
        while s < largo - .6:
            w, hh = float(azar.uniform(.3, .85)), float(azar.uniform(.35, 1.0))
            if azar.random() < .72:
                w = min(w, largo - s - .15)
                z0 = h - .12 * 4 * (s / largo) * (1 - s / largo)
                z1 = h - .12 * 4 * ((s + w) / largo) * (1 - (s + w) / largo)
                A, B = p + sep + fuera * s, p + sep + fuera * (s + w)
                col = ROPA[int(azar.integers(len(ROPA)))]
                vx, vy = u * float(azar.uniform(-.06, .06))
                V = [(A[0], A[1], z0), (B[0], B[1], z1), (B[0] + vx, B[1] + vy, z1 - hh), (A[0] + vx, A[1] + vy, z0 - hh)]
                for F in ([(0, 1, 2), (0, 2, 3)], [(0, 2, 1), (0, 3, 2)]):
                    m.malla_suelta(V, F, "c_lona", col, suave=0)
            s += w + float(azar.uniform(.04, .35))

print("fase", flush=True)
# ------------------------------------------------------------ tapas, registros y rejillas
redondas, placas, rejillas = [], [], []
for i, c in enumerate(CALLES):
    for p, u in a_lo_largo(c["L"], 31, float(azar.uniform(0, 14))):
        n = np.array([-u[1], u[0]])
        x, y = p + n * float(azar.uniform(-.25, .25)) * c["ancho"]
        if suelo(float(x), float(y))[0] in RODADA and ZONA.contains(Point(x, y)):
            redondas.append(fila(x, y, float(azar.uniform(0, 360)), suelo(float(x), float(y))[1] + .012))
    for p, u in a_lo_largo(c["L"], 17, float(azar.uniform(0, 10))):
        n = np.array([-u[1], u[0]]) * (1 if azar.random() < .5 else -1)
        x, y = p + n * (c["ancho"] / 2 + .9)
        if suelo(float(x), float(y))[0] in (2, 3) and not en_casa(x, y, .3):
            placas.append(fila(x, y, rumbo(u)))
for x, y, cs in CR:
    c = list(cs.values())[0]
    s = c["L"].project(Point(x, y))
    for ds in (-8.0, 8.0):
        if not 0 < s + ds < c["L"].length:
            continue
        p = np.array(c["L"].interpolate(s + ds).coords[0])
        q = np.array(c["L"].interpolate(s + ds + .5).coords[0])
        u = (q - p) / (np.linalg.norm(q - p) + 1e-9)
        n = np.array([-u[1], u[0]])
        gx, gy = p + n * (c["ancho"] / 2 - .25)
        if suelo(float(gx), float(gy))[0] in RODADA:
            rejillas.append(fila(gx, gy, rumbo(u), suelo(float(gx), float(gy))[1] + .01))
m = pz.malla("tapa_redonda", redondas, colision="ninguna", sombra=False, distancia_max=90)
m.torno((0, 0, -.02), [(.4, 0), (.39, .024), (.34, .027), (0, .027)], "c_hierro", "#3a3631", n=18, suave=0)
with m.en(0):
    for r in (.12, .24):
        m.torno((0, 0, .008), [(r + .015, 0), (r, .004), (r - .015, 0)], "c_hierro", "#27241f", n=16)
m = pz.malla("tapa_acera", placas, colision="ninguna", sombra=False, distancia_max=60)
f = Marco((-.3, 0, 0), (1, 0, 0))
m.caja(f, 0, .6, -.02, .006, -.2, .2, "c_hierro", "#46423b", sin="abajo")
m = pz.malla("rejilla", rejillas, colision="ninguna", sombra=False, distancia_max=80)
f = Marco((-.45, 0, 0), (1, 0, 0))
m.caja(f, 0, .9, -.03, .002, -.22, .22, "c_negro", "#0d0d0c", sin="abajo")
with m.en(0, 1):
    for k in range(10):
        m.caja(f, .03 + .087 * k, .065 + .087 * k, 0, .012, -.22, .22, "c_hierro", "#35312b", sin="abajo")

print("fase", flush=True)
# pasos de peatones en los dos huecos de Commercial hacia el campo y el barco (sitio supuesto)
for x, y in VISTAS:
    c = min((c for c in CALLES if c["nombre"] == "Commercial Street"), key=lambda c: c["L"].distance(Point(x, y)))
    s = c["L"].project(Point(x, y))
    p = np.array(c["L"].interpolate(s).coords[0])
    u = np.array(c["L"].interpolate(s + .5).coords[0]) - p
    u /= np.linalg.norm(u)
    n = np.array([-u[1], u[0]])
    t = np.arange(-c["ancho"] / 2 + .2, c["ancho"] / 2 - .19, .5)
    m = m_en("pintura", p[0], p[1], sombra=False, distancia_max=160)
    for ds in (-1.3, 1.3):
        for a, b in zip(t[:-1], t[1:]):
            Q = [p + n * a + u * (ds - .1), p + n * a + u * (ds + .1), p + n * b + u * (ds + .1), p + n * b + u * (ds - .1)]
            if all(en_via(*q) for q in Q):
                V = [(*q, (suelo(float(q[0]), float(q[1]))[1] or float(cota(*q)) - HUNDE) + .009) for q in Q]
                e1, e2 = Q[1] - Q[0], Q[3] - Q[0]
                F = [(0, 1, 2), (0, 2, 3)] if e1[0] * e2[1] - e1[1] * e2[0] > 0 else [(0, 2, 1), (0, 3, 2)]
                m.malla_suelta(V, F, "c_pintura", "#b9b7ac", suave=0)

# ------------------------------------------------------------ líneas blancas de paso (Hanover Street, ca. 1980; Cross y Commercial Street, 1975)
for x, y, cs in CR:
    nombres = set(cs)
    if not nombres & {"Hanover Street", "Commercial Street", "Cross Street", "North Washington Street"}:
        continue
    for c in cs.values():
        s = c["L"].project(Point(x, y))
        for ds in (-7.2, -5.0, 5.0, 7.2):
            if not 0 < s + ds < c["L"].length - .5:
                continue
            p = np.array(c["L"].interpolate(s + ds).coords[0])
            q = np.array(c["L"].interpolate(s + ds + .5).coords[0])
            u = (q - p) / (np.linalg.norm(q - p) + 1e-9)
            n = np.array([-u[1], u[0]])
            medio = c["ancho"] / 2 - .2
            t = np.arange(-medio, medio + .01, .5)
            if len(t) < 2:
                continue
            A, B = p + n * t[:, None] - u * .08, p + n * t[:, None] + u * .08
            ok = np.array([en_via(*a) and en_via(*b) for a, b in zip(A, B)])
            z = np.array([(suelo(float(a), float(b))[1] or float(cota(a, b)) - HUNDE) + .008 for a, b in zip(p[0] + n[0] * t, p[1] + n[1] * t)])
            m = m_en("pintura", p[0], p[1], sombra=False, distancia_max=160)
            for k in range(len(t) - 1):
                if ok[k] and ok[k + 1]:
                    V = [(*A[k], z[k]), (*B[k], z[k]), (*B[k + 1], z[k + 1]), (*A[k + 1], z[k + 1])]
                    m.malla_suelta(V, [(0, 1, 2), (0, 2, 3)], "c_pintura", "#b9b7ac", suave=0)

pz.mallas = [m for m in pz.mallas if m.nivel(0)]
vivas = {m.nombre for m in pz.mallas}
pz.info = {k: v for k, v in pz.info.items() if k in vivas}
pz.inst = {k: v for k, v in pz.inst.items() if k in vivas}
print("guardar", len(pz.mallas), flush=True)
pz.guardar(oclusion=False)
(AQUI / "ESTADO.txt").write_text("v1\n", encoding="utf-8")
print("postes", len(postes), "tendederos", n_tend, "tapas", len(redondas), "placas", len(placas), "rejillas", len(rejillas))
