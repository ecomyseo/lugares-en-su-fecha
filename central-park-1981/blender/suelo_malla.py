"""Suelo, paso 2 (Blender): celdas de 200 m trianguladas siguiendo los contornos del plano, bordillos, escaleras, pintura, agua y
los módulos de muro. Lee salida/suelo/altura.npz y _trabajo/planas.json; escribe los .glb, instancias.json y materiales.json.

    blender.exe -b -t 2 -P blender/suelo_malla.py [-- --celdas=3,2;3,3]
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.geometry import delaunay_2d_cdt
from mathutils.kdtree import KDTree

SAL = Path("D:/dev/central-park-1981/salida/suelo")
D = np.load(SAL / "altura.npz")
S, TIPO = D["S"], D["tipo"]
P = json.loads((SAL / "_trabajo/planas.json").read_text(encoding="utf-8"))
A0, A1, B0, B1, R = -1150.0, 1180.0, -520.0, 520.0, 0.25
GIRO = math.radians(28.9)
U = np.array([math.sin(GIRO), math.cos(GIRO)])
W = np.array([U[1], -U[0]])
ALTO, ANCHO = TIPO.shape
CELDA = 200.0
NI, NJ = int(math.ceil((A1 - A0) / CELDA)), int(math.ceil((B1 - B0) / CELDA))
(AGUA, CALZADA, ACERA_HEX, BORDILLO, CESPED, TIERRA, SENDA, HERRADURA, ADOQUIN, ROCA, EDIFICIO, PISTA, LOSA, ESCALERA, ARENA,
 HORMIGON, MURO, BOSQUE, PRADERA) = range(19)
UNIR = np.arange(19, dtype=np.uint8)
UNIR[[EDIFICIO, PISTA, MURO]] = HORMIGON
T = UNIR[TIPO]
# carril de recreo de las avenidas (tools/carril_bici.py): mismo firme que la calzada, pintado en el material
BICI = 19
B = np.load(SAL / "_trabajo/bici.npz")
T = np.where((B["carril"] > 0) & (T == CALZADA), np.uint8(BICI), T)
BAJOS = (AGUA, CALZADA, ADOQUIN, BICI)
# tipo -> (malla, ranura, metros por repetición de la textura en u y en v)
DE_TIPO = {
    AGUA: ("verde", "suelo_tierra", 3.0, 3.0), CALZADA: ("firme", "suelo_asfalto", 4.0, 4.0),
    BICI: ("firme", "suelo_carril", 4.0, 4.0),
    ACERA_HEX: ("firme", "suelo_hex", 2.437, 2.462), BORDILLO: ("obra", "suelo_granito", 1.3, 1.3),
    CESPED: ("verde", "suelo_cesped", 3.0, 3.0), TIERRA: ("verde", "suelo_tierra", 3.0, 3.0), SENDA: ("firme", "suelo_senda", 3.5, 3.5),
    HERRADURA: ("roca", "suelo_herradura", 3.0, 3.0), ADOQUIN: ("obra", "suelo_adoquin", 1.7, 1.7), ROCA: ("roca", "suelo_roca", 4.2, 4.2),
    LOSA: ("obra", "suelo_losa", 3.2, 3.2), ESCALERA: ("obra", "suelo_granito", 1.3, 1.3), ARENA: ("roca", "suelo_arena", 2.5, 2.5),
    HORMIGON: ("firme", "suelo_hormigon", 3.0, 3.0), BOSQUE: ("verde", "suelo_bosque", 3.0, 3.0), PRADERA: ("verde", "suelo_pradera", 2.5, 2.5)}
SUELOS = {  # ranura: (a, b, escala_a, escala_b, parte_b, grietas, hojas, losas, brillo)
    "suelo_cesped": ("cesped_a", "cesped_b", 1.0, 0.8, 0.34, 0.0, 0.7, 0, 0.15),
    "suelo_pradera": ("pradera_a", "pradera_b", 1.0, 0.9, 0.3, 0.0, 0.25, 0, 0.18),
    "suelo_tierra": ("tierra_a", "tierra_b", 1.0, 0.85, 0.42, 0.0, 0.7, 0, 0.15),
    "suelo_bosque": ("bosque_a", "bosque_b", 1.0, 0.9, 0.3, 0.0, 1.0, 0, 0.15),
    "suelo_asfalto": ("asfalto_a", "asfalto_b", 1.0, 0.8, 0.3, 0.8, 0.4, 0, 0.3),
    "suelo_carril": ("asfalto_a", "asfalto_b", 1.0, 0.8, 0.3, 0.8, 0.5, 0, 0.36),
    "suelo_senda": ("senda_a", "senda_b", 1.0, 0.8, 0.32, 1.0, 0.8, 0, 0.28),
    "suelo_hormigon": ("hormigon_a", "hormigon_b", 1.0, 0.8, 0.4, 0.35, 0.4, 0, 0.25),
    "suelo_roca": ("roca_a", "roca_b", 1.0, 0.77, 0.36, 0.0, 0.25, 0, 0.35),
    "suelo_herradura": ("herradura_a", "herradura_b", 1.0, 1.1, 0.35, 0.0, 0.5, 0, 0.12),
    "suelo_arena": ("arena_a", "tierra_a", 1.0, 0.9, 0.2, 0.0, 0.3, 0, 0.12)}
OPACOS = {"suelo_hex": ("hex", "tex/hex_r.png"), "suelo_granito": ("granito", 0.7), "suelo_adoquin": ("adoquin", "tex/adoquin_r.png"),
          "suelo_losa": ("losa", "tex/losa_r.png"), "suelo_sillar": ("sillar", 0.88), "suelo_pintura": ("pintura", 0.6),
          "suelo_pintura_am": ("pintura_am", 0.6)}
SOLO = None
for a in sys.argv:
    if a.startswith("--celdas="):
        SOLO = {tuple(int(v) for v in c.split(",")) for c in a.split("=")[1].split(";")}


def bilineal(a, b):
    """Cota base (sin el alza del bordillo) en coordenadas de cuadrícula."""
    h, w = S.shape
    f = np.clip((A1 - a) / (2 * R) - 0.5, 0, h - 1.001)
    c = np.clip((b - B0) / (2 * R) - 0.5, 0, w - 1.001)
    i, j = f.astype(int), c.astype(int)
    f, c = f - i, c - j
    return S[i, j] * (1 - f) * (1 - c) + S[i, j + 1] * (1 - f) * c + S[i + 1, j] * f * (1 - c) + S[i + 1, j + 1] * f * c


def muestra(a, b):
    i = np.clip(((A1 - a) / R).astype(int), 0, ALTO - 1)
    j = np.clip(((b - B0) / R).astype(int), 0, ANCHO - 1)
    return T[i, j]


def mundo(a, b):
    return a * U[0] + b * W[0], a * U[1] + b * W[1]


# borde exacto del carril: los vértices del contorno se llevan a él, que el ráster de 25 cm hace dientes
GUIA = np.vstack([np.column_stack([np.interp(np.arange(0, len(g) - 1, 0.1), np.arange(len(g)), g[:, k]) for k in (0, 1)])
                  for g in np.split(B["guias"], np.cumsum(B["largos"])[:-1])])
GUIA = np.column_stack([GUIA @ U, GUIA @ W])                                  # en (a, b)
ARBOL = KDTree(len(GUIA))
for _k, _p in enumerate(GUIA):
    ARBOL.insert((_p[0], _p[1], 0.0), _k)
ARBOL.balance()


def al_carril(pa, pb):
    c, _, d = ARBOL.find((pa, pb, 0.0))
    return (c[0], c[1]) if d < 0.5 else (pa, pb)


# ------------------------------------------------------------------ contornos de una celda
def cadenas(sub, eps):
    """Bordes entre tipos distintos de la ventana `sub` -> polilíneas simplificadas en coordenadas de esquina de píxel."""
    h, w = sub.shape
    w1 = w + 1
    i, j = np.nonzero(sub[:, 1:] != sub[:, :-1])
    k, l = np.nonzero(sub[1:, :] != sub[:-1, :])
    e0 = np.concatenate([i * w1 + j + 1, (k + 1) * w1 + l])
    e1 = np.concatenate([(i + 1) * w1 + j + 1, (k + 1) * w1 + l + 1])
    ady = {}
    for a, b in zip(e0.tolist(), e1.tolist()):
        ady.setdefault(a, []).append(b)
        ady.setdefault(b, []).append(a)
    visto, salida = set(), []

    def andar(ini, sig):
        ch = [ini, sig]
        visto.add((min(ini, sig), max(ini, sig)))
        while len(ady[ch[-1]]) == 2 and ch[-1] != ini:
            a0, a1 = ady[ch[-1]]
            s = a1 if a0 == ch[-2] else a0
            k_ = (min(ch[-1], s), max(ch[-1], s))
            if k_ in visto:
                break
            visto.add(k_)
            ch.append(s)
        return ch

    for nudos in (True, False):
        for v, vs in ady.items():
            if nudos and len(vs) == 2:
                continue
            for s in vs:
                if (min(v, s), max(v, s)) not in visto:
                    salida.append(andar(v, s))
    out = []
    for ch in salida:
        q = np.array([(c % w1, c // w1) for c in ch], float)
        if len(ch) > 3 and ch[0] == ch[-1]:
            m = len(q) // 2
            out.append(np.vstack([rdp(q[:m + 1], eps), rdp(q[m:], eps)[1:]]))
        else:
            out.append(rdp(q, eps))
    return out


def rdp(q, eps):
    queda = np.zeros(len(q), bool)
    queda[[0, -1]] = True
    pila = [(0, len(q) - 1)]
    while pila:
        a, b = pila.pop()
        if b - a < 2:
            continue
        d = q[b] - q[a]
        n = math.hypot(*d)
        r = q[a + 1:b] - q[a]
        dist = np.abs(r[:, 0] * d[1] - r[:, 1] * d[0]) / n if n else np.hypot(r[:, 0], r[:, 1])
        k = int(dist.argmax())
        if dist[k] > eps:
            m = a + 1 + k
            queda[m] = True
            pila += [(a, m), (m, b)]
    return q[queda]


def triangular(i, j, nivel):
    """Vértices (a, b), triángulos antihorarios vistos desde arriba y tipo de cada uno."""
    eps, paso_borde, paso_int, max_seg = ((1.5, 1.6, 3.6, 5.0), (7.0, 6.25, 11.0, 20.0), (16.0, 12.5, 28.0, 60.0))[nivel]
    ai1 = A1 - i * CELDA
    bj0 = B0 + j * CELDA
    ai0, bj1 = max(ai1 - CELDA, A0), min(bj0 + CELDA, B1)
    f0, f1 = int(round((A1 - ai1) / R)), int(round((A1 - ai0) / R))
    c0, c1 = int(round((bj0 - B0) / R)), int(round((bj1 - B0) / R))
    sub = T[f0:f1, c0:c1]
    pts, aristas = [], []
    margen = 0.35 if nivel == 0 else paso_borde * 0.3
    salto = (1, 4, 10)[nivel]                        # de lejos, contornos de un raster mas grueso
    for q in cadenas(sub[::salto, ::salto], eps if nivel == 0 else 1.6):
        if nivel and np.ptp(q, axis=0).max() < 5:
            continue
        a = ai1 - q[:, 1] * R * salto
        b = bj0 + q[:, 0] * R * salto
        nuevo = [(a[0], b[0])]
        for k in range(1, len(a)):
            n = max(1, int(math.hypot(a[k] - a[k - 1], b[k] - b[k - 1]) / max_seg + 0.999))
            nuevo += [(a[k - 1] + (a[k] - a[k - 1]) * t / n, b[k - 1] + (b[k] - b[k - 1]) * t / n) for t in range(1, n + 1)]
        ids = []
        for pa, pb in nuevo:
            if nivel == 0:
                pa, pb = al_carril(pa, pb)
            # junto al borde de la celda el vértice se lleva al punto de borde más cercano: las celdas vecinas casan
            if pa > ai1 - margen or pa < ai0 + margen:
                pa = ai1 if pa > (ai0 + ai1) / 2 else ai0
                pb = bj0 + round((pb - bj0) / paso_borde) * paso_borde
            elif pb < bj0 + margen or pb > bj1 - margen:
                pb = bj0 if pb < (bj0 + bj1) / 2 else bj1
                pa = ai1 - round((ai1 - pa) / paso_borde) * paso_borde
            ids.append(len(pts))
            pts.append((min(max(pa, ai0), ai1), min(max(pb, bj0), bj1)))
        aristas += [(x, y) for x, y in zip(ids, ids[1:])]
    na = int(round((ai1 - ai0) / paso_borde))
    nb = int(round((bj1 - bj0) / paso_borde))
    for k in range(na + 1):
        a = max(ai1 - k * paso_borde, ai0)
        pts += [(a, bj0), (a, bj1)]
    for k in range(1, nb):
        b = min(bj0 + k * paso_borde, bj1)
        pts += [(ai0, b), (ai1, b)]
    rng = np.random.default_rng(1000 * i + j)

    def rejilla(paso):
        ga = np.arange(ai0 + paso * 0.6, ai1 - paso * 0.4, paso)
        gb = np.arange(bj0 + paso * 0.6, bj1 - paso * 0.4, paso)
        A, B = np.meshgrid(ga, gb, indexing="ij")
        A = A + rng.uniform(-0.2, 0.2, A.shape) * paso
        B = B + rng.uniform(-0.2, 0.2, B.shape) * paso
        return A.ravel(), B.ravel()

    a, b = rejilla(paso_int)
    pts += list(zip(a.tolist(), b.tolist()))
    if nivel == 0:
        for paso, tipos in ((0.6, (ROCA,)), (1.7, (AGUA, TIERRA))):
            a, b = rejilla(paso)
            ok = np.isin(muestra(a, b), tipos)
            if tipos == (AGUA, TIERRA):              # solo la orilla necesita detalle
                z = bilineal(a, b)
                za = np.abs(bilineal(a + 1.0, b) - z) + np.abs(bilineal(a, b + 1.0) - z)
                ok &= za > 0.14
            pts += list(zip(a[ok].tolist(), b[ok].tolist()))
    res = delaunay_2d_cdt([Vector((float(b), float(a))) for a, b in pts], aristas, [], 0, 0.02)     # (x, y) = (b, a)
    V = np.array([(v.y, v.x) for v in res[0]])
    F = np.array([f for f in res[2] if len(f) == 3])
    muros = set()
    for (x, y), orig in zip(res[1], res[4]):
        if orig:
            muros.add((min(x, y), max(x, y)))
    Pt = V[F]
    area = (Pt[:, 1, 1] - Pt[:, 0, 1]) * (Pt[:, 2, 0] - Pt[:, 0, 0]) - (Pt[:, 1, 0] - Pt[:, 0, 0]) * (Pt[:, 2, 1] - Pt[:, 0, 1])
    F, Pt, area = F[np.abs(area) > 1e-4], Pt[np.abs(area) > 1e-4], area[np.abs(area) > 1e-4]
    F[area < 0] = F[area < 0][:, ::-1]
    Pt = V[F]
    return V, F, clasificar(V, F, muros), (ai0, ai1, bj0, bj1)


def clasificar(V, F, muros):
    """Tipo de cada triángulo: los holgados miran el ráster; las astillas de los contornos heredan sin cruzar ningún contorno."""
    Pt = V[F]
    lados = np.linalg.norm(Pt - np.roll(Pt, -1, axis=1), axis=2)
    area = np.abs((Pt[:, 1, 0] - Pt[:, 0, 0]) * (Pt[:, 2, 1] - Pt[:, 0, 1]) - (Pt[:, 1, 1] - Pt[:, 0, 1]) * (Pt[:, 2, 0] - Pt[:, 0, 0]))
    inradio = area / np.maximum(lados.sum(1), 1e-9)
    c = Pt.mean(1)
    m = np.stack([c] + [c * 0.5 + Pt[:, k] * 0.5 for k in range(3)], 1)
    t4 = muestra(m[..., 0], m[..., 1])
    iguales = (t4 == t4[:, :1]).sum(1)
    firme = ((inradio > 0.12) & (iguales == 4)) | ((inradio > 0.3) & (iguales >= 2))
    tipo = np.where(firme, t4[:, 0], -1).astype(int)
    vec = [[] for _ in range(len(F))]
    de = {}
    for k, (x, y, z) in enumerate(F.tolist()):
        for e in ((x, y), (y, z), (z, x)):
            e = (min(e), max(e))
            o = de.setdefault(e, k)
            if o != k and e not in muros:
                vec[k].append(o)
                vec[o].append(k)
    cola = [k for k in range(len(F)) if firme[k]]
    n = 0
    while n < len(cola):
        k = cola[n]
        n += 1
        for o in vec[k]:
            if tipo[o] < 0:
                tipo[o] = tipo[k]
                cola.append(o)
    tipo = np.where(tipo < 0, t4[:, 0], tipo)
    return tipo


# ------------------------------------------------------------------ Blender
def material(nombre):
    if nombre in bpy.data.materials:
        return bpy.data.materials[nombre]
    return bpy.data.materials.new(nombre)


def objeto(nombre, verts, caras, uvs, cols, ranuras, mats, normales=None):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    for r in ranuras:
        me.materials.append(material(r))
    me.polygons.foreach_set("material_index", np.array(mats, np.int32))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    rgba = np.ones((len(cols), 4), np.float32)
    rgba[:, :3] = np.clip(np.asarray(cols, np.float32), 0, 1)
    ca.data.foreach_set("color", rgba.ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if normales is not None:
        me.normals_split_custom_set(normales)
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    return ob


def exportar(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(SAL / f"{ob.name}.glb"), use_selection=True, export_yup=True, export_image_format="NONE",
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_normals=True,
                              export_materials="EXPORT", export_apply=False)
    me = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


class Malla:
    def __init__(self):
        self.v, self.f, self.uv, self.c, self.m, self.n, self.r, self.idx = [], [], [], [], [], [], [], {}

    def cara(self, pts, uvs, ranura, cols, nors):
        f = []
        for p, n in zip(pts, nors):
            k = (round(p[0] * 300), round(p[1] * 300), round(p[2] * 300))
            if k not in self.idx:
                self.idx[k] = len(self.v)
                self.v.append(p)
            f.append(self.idx[k])
        if len(set(f)) < len(f):
            return
        if ranura not in self.r:
            self.r.append(ranura)
        self.f.append(f)
        self.uv += uvs
        self.c += cols
        self.n += nors
        self.m.append(self.r.index(ranura))


def manchas(x, y, escala, sem):
    return np.array([noise.noise(Vector((float(p) / escala, float(q) / escala, sem))) for p, q in zip(x, y)])


def relieve_roca(x, y, z):
    """Esquisto: bancos buzando con cantos vivos, diaclasas hundidas, lomo pulido y estrías glaciares de NNO a SSE."""
    out = np.zeros(len(x))
    ca, sa = math.cos(math.radians(125)), math.sin(math.radians(125))
    for k, (px, py, pz) in enumerate(zip(x, y, z)):
        t = px * ca + py * sa                      # a lo largo de la estría
        s = -px * sa + py * ca
        warp = noise.noise(Vector((t / 9, s / 4, 3.1)))
        laja = (s * 0.55 + warp * 1.3 + 0.35 * noise.noise(Vector((t / 2.5, s / 1.7, 8.0)))) / 1.15
        frac = laja - math.floor(laja)
        alto = 0.25 + 0.55 * abs(noise.noise(Vector((math.floor(laja) * 7.3, t / 14, 1.0))))
        escalon = (min(frac * 5.0, 1.0) - frac - 0.4) * alto               # pared corta y lomo tendido
        bulto = noise.fractal(Vector((t / 8.0, s / 3.0, pz / 3.0)), 1.0, 2.1, 4) * 0.28
        v = noise.voronoi(Vector((t / 4.5 + warp, s / 2.0, pz / 3.0)))[0]
        grieta = -0.32 * max(0.0, 1.0 - (v[1] - v[0]) / 0.14)
        estria = math.sin(s * 8.0 + warp * 4) * 0.012
        out[k] = escalon + bulto + grieta + estria
    return out


def celda(i, j, nivel):
    V, F, tipo, (ai0, ai1, bj0, bj1) = triangular(i, j, nivel)
    a, b = V[:, 0], V[:, 1]
    x, y = mundo(a, b)
    z = bilineal(a, b)
    nv = len(V)
    bajo_t = np.isin(tipo, BAJOS)
    # relieve de la roca solo en vértices rodeados de roca (así no se abren rendijas)
    fuera_r = np.zeros(nv, bool)
    np.logical_or.at(fuera_r, F[tipo != ROCA].ravel(), True)
    en_r = np.zeros(nv, bool)
    np.logical_or.at(en_r, F[tipo == ROCA].ravel(), True)
    dz = np.zeros(nv)
    borde_c = (a <= ai0 + 0.01) | (a >= ai1 - 0.01) | (b <= bj0 + 0.01) | (b >= bj1 - 0.01)
    ids = np.flatnonzero(en_r & ~fuera_r & ~borde_c)
    if nivel < 2 and len(ids):
        dz[ids] = relieve_roca(x[ids], y[ids], z[ids])
    # microrrelieve de la tierra y el césped (charcos secos, montículos)
    blando = np.zeros(nv, bool)
    np.logical_or.at(blando, F[np.isin(tipo, (CESPED, TIERRA, BOSQUE, HERRADURA))].ravel(), True)
    duro = np.zeros(nv, bool)
    np.logical_or.at(duro, F[~np.isin(tipo, (CESPED, TIERRA, BOSQUE, HERRADURA))].ravel(), True)
    ids = np.flatnonzero(blando & ~duro & ~borde_c)
    if nivel == 0 and len(ids):
        dz[ids] = manchas(x[ids], y[ids], 2.3, 7.7) * 0.035
    z3 = z + dz
    # normales: del terreno liso, o de la geometría en la roca
    g = 0.6
    za = (bilineal(a + g, b) - bilineal(a - g, b)) / (2 * g)
    zb = (bilineal(a, b + g) - bilineal(a, b - g)) / (2 * g)
    N = np.column_stack([-(za * U[0] + zb * W[0]), -(za * U[1] + zb * W[1]), np.ones(nv)])
    N /= np.linalg.norm(N, axis=1)[:, None]
    p3 = np.column_stack([x, y, z3])
    nr = np.cross(p3[F[:, 1]] - p3[F[:, 0]], p3[F[:, 2]] - p3[F[:, 0]])
    acc = np.zeros((nv, 3))
    for k in range(3):
        np.add.at(acc, F[tipo == ROCA, k], nr[tipo == ROCA])
    con = np.linalg.norm(acc, axis=1) > 1e-9
    N_r = N.copy()
    N_r[con] = acc[con] / np.linalg.norm(acc[con], axis=1)[:, None]
    # color de vértice: variación a tres escalas
    m1, m2 = manchas(x, y, 17.0, 1.3), manchas(x, y, 4.3, 5.9)
    luz = np.clip(0.88 + 0.22 * m1 + 0.14 * m2, 0.66, 1.0)
    base = np.repeat(luz[:, None], 3, 1)
    seco = np.clip(manchas(x, y, 31.0, 9.1) * 1.8, 0, 1)[:, None]
    verde = base * (1 - seco * (1 - np.array([1.0, 0.91, 0.72])))
    roca_c = base * (0.9 + 0.1 * np.clip(dz * 5, -1, 1))[:, None]
    musgo = np.clip(manchas(x, y, 3.0, 4.4) * 2.2 - 0.2 - dz * 4, 0, 1)[:, None]
    roca_c = roca_c * (1 - musgo * (1 - np.array([0.74, 0.82, 0.52])))
    mallas = {}
    org = np.array([*mundo(ai0 + CELDA / 2, bj0 + CELDA / 2), 0.0])
    off = np.where(bajo_t, 0.0, 0.15)
    for k in range(len(F)):
        t = int(tipo[k])
        grupo, ranura, su, sv = DE_TIPO[t]
        m = mallas.setdefault(grupo, Malla())
        ids = F[k]
        pts = [(x[v] - org[0], y[v] - org[1], z3[v] + off[k] - (0.1 if t == ESCALERA else 0)) for v in ids]
        if t == ROCA and abs(nr[k][2]) < 0.6 * np.linalg.norm(nr[k]):          # pared: proyección de frente, sin estirar
            eje = 0 if abs(nr[k][1]) > abs(nr[k][0]) else 1
            uv = [(((x[v], y[v])[eje]) / su, (z3[v]) / sv) for v in ids]
        else:
            uv = [(b[v] / su, a[v] / sv) for v in ids]
        col = verde if t in (CESPED, BOSQUE) else roca_c if t == ROCA else base
        normales = [tuple(N[v]) for v in ids]
        if t == ROCA:                                                          # cantos vivos donde la cara se quiebra
            plana = nr[k] / max(np.linalg.norm(nr[k]), 1e-9)
            normales = [tuple(N_r[v]) if float(N_r[v] @ plana) > 0.9 else tuple(plana) for v in ids]
        m.cara(pts, uv, ranura, [col[v] for v in ids], normales)
    # canto de los bordillos
    if nivel == 0:
        dirig = {}
        for k in range(len(F)):
            for e in range(3):
                dirig[(int(F[k][e]), int(F[k][(e + 1) % 3]))] = k
        m = mallas.setdefault("obra", Malla())
        for (p, q), k in dirig.items():
            o = dirig.get((q, p))
            if o is None or off[k] <= off[o] or tipo[o] == AGUA:
                continue
            pa = (x[p] - org[0], y[p] - org[1], z3[p])
            pb = (x[q] - org[0], y[q] - org[1], z3[q])
            largo = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
            if largo < 1e-3:
                continue
            n = ((pb[1] - pa[1]) / largo, -(pb[0] - pa[0]) / largo, 0.0)
            u0 = (b[p] + a[p]) / 1.3
            u1 = u0 + largo / 1.3
            quad = [pa, pb, (pb[0], pb[1], pb[2] + 0.15), (pa[0], pa[1], pa[2] + 0.15)]
            c = [tuple(base[p] * 0.72)] * 2 + [tuple(base[p] * 0.95)] * 2
            # la arista p->q recorre la cara alta en sentido antihorario: la pared mira hacia fuera de ella
            m.cara(quad, [(u0, 0), (u1, 0), (u1, 0.12), (u0, 0.12)], "suelo_granito", c, [n] * 4)
    # faldón de los niveles lejanos
    if nivel > 0:
        m = mallas.setdefault("verde", Malla())
        orden = np.flatnonzero(borde_c)
        for lado in (a <= ai0 + 0.01, a >= ai1 - 0.01, b <= bj0 + 0.01, b >= bj1 - 0.01):
            l = [v for v in orden if lado[v]]
            l.sort(key=lambda v: a[v] + b[v])
            for p, q in zip(l, l[1:]):
                pa = (x[p] - org[0], y[p] - org[1], z3[p] + 0.15)
                pb = (x[q] - org[0], y[q] - org[1], z3[q] + 0.15)
                baja = [(pb[0], pb[1], pb[2] - 1.0), (pa[0], pa[1], pa[2] - 1.0)]
                quad = [pa, pb, *baja]
                fuera = (pb[1] - pa[1]) * -(pa[0] + pb[0]) + (pb[0] - pa[0]) * (pa[1] + pb[1])      # que mire hacia fuera de la celda
                if fuera < 0:
                    quad = quad[::-1]
                for quad in (quad,):
                    m.cara(quad, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], "suelo_tierra", [(0.6, 0.6, 0.6)] * 4, [(0, 0, 1)] * 4)
    hechos = []
    for grupo, m in mallas.items():
        if not m.f:
            continue
        nombre = f"suelo_{grupo}_{i:02d}_{j:02d}"
        suf = "" if nivel == 0 else f"_lod{nivel}"
        ob = objeto(nombre + suf, m.v, m.f, m.uv, m.c, m.r, m.m, m.n)
        exportar(ob)
        hechos.append((nombre, org, len(m.f)))
    return hechos


# ------------------------------------------------------------------ escaleras y pintura
def alt(x, y):
    """Superficie (con el alza del bordillo) en coordenadas del mundo."""
    a, b = x * U[0] + y * U[1], x * W[0] + y * W[1]
    return bilineal(a, b) + np.where(np.isin(muestra(a, b), BAJOS), 0.0, 0.15)


def celda_de(x, y):
    a, b = x * U[0] + y * U[1], x * W[0] + y * W[1]
    return int((A1 - a) // CELDA), int((b - B0) // CELDA)


def escaleras(mallas):
    for e in P["escaleras"]:
        q = np.array(e["p"])
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        if d[-1] < 0.8:
            continue
        s = np.arange(0, d[-1] + 0.001, 0.12)
        x, y = np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])
        z = alt(x, y)
        if np.ptp(z) < 0.25:
            continue
        if z[0] > z[-1]:
            x, y, z = x[::-1], y[::-1], z[::-1]
        zm = np.maximum.accumulate(z)
        nivel = np.ceil((zm - zm[0]) / 0.15) * 0.15 + zm[0] + 0.01
        cortes = [0] + list(np.flatnonzero(np.diff(nivel) > 0.01) + 1) + [len(s) - 1]
        w = e["ancho"] / 2
        ij = celda_de(x[len(x) // 2], y[len(y) // 2])
        if not (0 <= ij[0] < NI and 0 <= ij[1] < NJ):
            continue
        m = mallas.setdefault(ij, Malla())
        org = np.array([*mundo(A1 - ij[0] * CELDA - CELDA / 2, B0 + ij[1] * CELDA + CELDA / 2), 0.0])
        ant = zm[0]
        for c0, c1 in zip(cortes, cortes[1:]):
            if c1 <= c0:
                continue
            p0, p1 = np.array([x[c0], y[c0]]) - org[:2], np.array([x[c1], y[c1]]) - org[:2]
            t = p1 - p0
            t = t / max(np.linalg.norm(t), 1e-6)
            n = np.array([-t[1], t[0]]) * w
            h = float(nivel[c0])
            L = float(np.linalg.norm(p1 - p0))
            esq = [p0 + n, p0 - n, p1 - n, p1 + n]
            tono = 0.82 + 0.18 * ((c0 * 7919) % 13) / 13
            m.cara([(*esq[0], h), (*esq[1], h), (*esq[2], h), (*esq[3], h)], [(0, 0), (2 * w / 1.3, 0), (2 * w / 1.3, L / 1.3), (0, L / 1.3)],
                   "suelo_granito", [(tono,) * 3] * 4, [(0, 0, 1)] * 4)
            # contrahuella con su vuelo de 3 cm y los costados
            v = p0 - t * 0.0
            m.cara([(*(v - n), ant - 0.02), (*(v + n), ant - 0.02), (*(v + n), h), (*(v - n), h)],
                   [(0, 0), (2 * w / 1.3, 0), (2 * w / 1.3, 0.12), (0, 0.12)], "suelo_granito", [(tono * 0.55,) * 3] * 2 + [(tono * 0.8,) * 3] * 2,
                   [(-t[0], -t[1], 0)] * 4)
            for lado, (u_, v_) in ((1, (esq[3], esq[0])), (-1, (esq[1], esq[2]))):
                m.cara([(*u_, h - 0.6), (*v_, h - 0.6), (*v_, h), (*u_, h)], [(0, 0), (L / 1.3, 0), (L / 1.3, 0.45), (0, 0.45)],
                       "suelo_granito", [(tono * 0.6,) * 3] * 4, [(*(n / w * lado), 0)] * 4)
            ant = h


def pintura(mallas):
    rng = np.random.default_rng(5)
    for x0, y0, x1, y1, ancho, color in P["lineas"]:
        p0, p1 = np.array([x0, y0]), np.array([x1, y1])
        t = p1 - p0
        L = np.linalg.norm(t)
        if L < 0.05:
            continue
        t /= L
        n = np.array([-t[1], t[0]]) * ancho / 2
        ij = celda_de(x0, y0)
        if not (0 <= ij[0] < NI and 0 <= ij[1] < NJ):
            continue
        m = mallas.setdefault(ij, Malla())
        org = np.array([*mundo(A1 - ij[0] * CELDA - CELDA / 2, B0 + ij[1] * CELDA + CELDA / 2), 0.0])
        esq = [p0 - n, p1 - n, p1 + n, p0 + n]
        zs = alt(np.array([p[0] for p in esq]), np.array([p[1] for p in esq])) + 0.008
        k = 0.7 + 0.3 * rng.random()
        u = (x0 + y0) % 7
        m.cara([(p[0] - org[0], p[1] - org[1], float(z)) for p, z in zip(esq, zs)], [(u, 0), (u + L, 0), (u + L, ancho), (u, ancho)],
               "suelo_pintura" if color == "blanca" else "suelo_pintura_am", [(k,) * 3] * 4, [(0, 0, 1)] * 4)
    for esq in B["blancas"]:                                                 # doble raya, rombos y bicicletas del carril
        ij = celda_de(*esq.mean(0))
        if not (0 <= ij[0] < NI and 0 <= ij[1] < NJ):
            continue
        m = mallas.setdefault(ij, Malla())
        org = np.array([*mundo(A1 - ij[0] * CELDA - CELDA / 2, B0 + ij[1] * CELDA + CELDA / 2), 0.0])
        if (esq[1, 0] - esq[0, 0]) * (esq[2, 1] - esq[0, 1]) - (esq[1, 1] - esq[0, 1]) * (esq[2, 0] - esq[0, 0]) < 0:
            esq = esq[::-1]
        zs = alt(esq[:, 0], esq[:, 1]) + 0.012
        k = 0.72 + 0.24 * rng.random()
        m.cara([(p[0] - org[0], p[1] - org[1], float(z)) for p, z in zip(esq, zs)], [tuple(p - np.floor(esq[0] / 7) * 7) for p in esq],
               "suelo_pintura", [(k,) * 3] * 4, [(0, 0, 1)] * 4)


# ------------------------------------------------------------------ muros: módulos de 3 m de sillares uno a uno
def piedra(bm, x0, x1, y0, y1, z0, z1, rng, bisel=0.022, rugo=0.012):
    """Sillar con aristas matadas y caras desiguales."""
    ret = bmesh.ops.create_cube(bm, size=1.0)
    vs = ret["verts"]
    for v in vs:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
        v.co += Vector(rng.uniform(-rugo, rugo, 3))
    aristas = list({e for v in vs for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=aristas, offset=bisel * rng.uniform(0.7, 1.5), segments=1, affect="EDGES", profile=0.6)


def modulo(nombre, fn, detalle):
    """Crea la malla `nombre` con niveles. fn(añadir, rng) describe los sillares: (x0, x1, y0, y1, z0, z1, tono)."""
    piezas = []
    rng = np.random.default_rng(len(nombre) * 97)
    fn(lambda *p: piezas.append(p), rng)
    for nivel in range(3):
        v, f, uvs, cols = [], [], [], []
        if nivel < 2:
            for x0, x1, y0, y1, z0, z1, tono in piezas:
                bm = bmesh.new()
                piedra(bm, x0, x1, y0, y1, z0, z1, np.random.default_rng(int(abs(x0 * 977 + z0 * 131 + y0 * 57)) + 3),
                       bisel=0.022 if nivel == 0 else 0.001, rugo=0.012 if detalle else 0.004)
                if nivel == 1:
                    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
                bm.normal_update()
                base = len(v)
                bm.verts.index_update()
                v += [tuple(q.co) for q in bm.verts]
                du, dv = rng.random(), rng.random()
                for cara in bm.faces:
                    f.append([base + q.index for q in cara.verts])
                    n = cara.normal
                    eje = max(range(3), key=lambda k: abs(n[k]))
                    i0, i1 = [k for k in range(3) if k != eje]
                    uvs += [(q.co[i0] / 0.9 + du, q.co[i1] / 0.9 + dv) for q in cara.verts]
                    # más oscuro abajo (salpicaduras) y en las caras que miran al suelo
                    cols += [tuple(min(1.0, c * (0.45 + 0.55 * min(1.0, (q.co.z + 0.12) / 0.5)) * (0.86 + 0.28 * noise.noise(q.co * 2.3))) for c in tono) for q in cara.verts]
                bm.free()
        else:
            x0, x1 = min(p[0] for p in piezas), max(p[1] for p in piezas)
            y0, y1 = min(p[2] for p in piezas), max(p[3] for p in piezas)
            z0, z1 = min(p[4] for p in piezas), max(p[5] for p in piezas)
            v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
            f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3]]
            tono = piezas[len(piezas) // 2][6]
            uvs = [(u, w) for cara in f for u, w in ((0, 0), (3, 0), (3, 1), (0, 1))]
            cols = [tuple(c * 0.85 for c in tono)] * len(uvs)
        ob = objeto(nombre + ("" if nivel == 0 else f"_lod{nivel}"), v, f, uvs, cols, ["suelo_sillar"], [0] * len(f))
        ob.data.polygons.foreach_set("use_smooth", np.zeros(len(f), bool))
        exportar(ob)


def tono_piedra(rng):
    """Gneis gris, arenisca parda y piedra rojiza del muro del parque."""
    base = np.array([(0.50, 0.47, 0.43), (0.55, 0.45, 0.34), (0.40, 0.38, 0.37), (0.50, 0.38, 0.31)][rng.choice(4, p=[0.38, 0.32, 0.2, 0.1])])
    return tuple(np.clip(base * rng.uniform(0.62, 0.98), 0, 1))


def hiladas(anadir, rng, z0, alturas, y0, y1, largo_min=0.28, largo_max=0.75):
    z = z0
    for h in alturas:
        x = -1.5
        while x < 1.5 - 0.01:
            l = rng.uniform(largo_min, largo_max)
            if 1.5 - (x + l) < largo_min * 0.8:
                l = 1.5 - x
            sale = rng.uniform(-0.018, 0.025)
            anadir(x + 0.007, x + l - 0.007, y0 - sale, y1 + sale, z + 0.006, z + h - 0.006, tono_piedra(rng))
            x += l
        z += h


def mu_perimetro(anadir, rng):
    hiladas(anadir, rng, -0.12, [0.40, 0.31, 0.30], -0.2, 0.2)
    x = -1.5                                                    # albardilla de arenisca, lomo alto
    while x < 1.49:
        l = 1.0
        anadir(x + 0.004, x + l - 0.004, -0.27, 0.27, 0.90, 1.01, (0.40, 0.33, 0.26))
        anadir(x + 0.004, x + l - 0.004, -0.18, 0.18, 1.01, 1.09, (0.36, 0.31, 0.26))
        x += l


def mu_cuerpo(anadir, rng):
    hiladas(anadir, rng, 0.0, [0.36, 0.30, 0.34], -0.22, 0.22, 0.35, 0.9)


def mu_albardilla(anadir, rng):
    hiladas(anadir, rng, -0.02, [0.24], -0.2, 0.2, 0.35, 0.8)
    for x in (-1.5, -0.5, 0.5):
        anadir(x + 0.004, x + 0.996, -0.3, 0.3, 0.22, 0.36, (0.48, 0.44, 0.38))


def mu_pilar(anadir, rng):
    for k, h in enumerate((0.34, 0.32, 0.32, 0.30)):
        z = -0.1 + sum((0.34, 0.32, 0.32, 0.30)[:k])
        anadir(-0.36, 0.36, -0.36, 0.36, z, z + h - 0.01, tono_piedra(rng))
    anadir(-0.45, 0.45, -0.45, 0.45, 1.18, 1.34, (0.52, 0.43, 0.33))
    anadir(-0.33, 0.33, -0.33, 0.33, 1.34, 1.45, (0.52, 0.43, 0.33))


def bloques():
    """Cuatro bloques de esquisto tajados por planos (diaclasas) y alargados según la foliación."""
    for n in range(4):
        rng = np.random.default_rng(300 + n)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
        planos = [(Vector(rng.standard_normal(3)).normalized(), rng.uniform(0.5, 0.82)) for _ in range(11)]
        for v in bm.verts:
            p = v.co.copy()
            for nn, d in planos:
                s = p.dot(nn) - d
                if s > 0:
                    p -= nn * s
            p *= 1 + 0.13 * noise.fractal(p * 2.3 + Vector((n * 7.0, 0, 0)), 0.9, 2.1, 4)
            v.co = Vector((p.x * 1.35, p.y * 0.85, p.z * 0.72))
        bm.normal_update()
        for nivel in range(3):
            if nivel:
                bmesh.ops.unsubdivide(bm, verts=bm.verts, iterations=2)
                bm.normal_update()
            bm.verts.index_update()
            v = [tuple(q.co) for q in bm.verts]
            f = [[q.index for q in c.verts] for c in bm.faces]
            uvs, cols = [], []
            for c in bm.faces:
                eje = max(range(3), key=lambda k: abs(c.normal[k]))
                i0, i1 = [k for k in range(3) if k != eje]
                uvs += [(q.co[i0] / 2.4 + n * 0.21, q.co[i1] / 2.4) for q in c.verts]
                cols += [(min(1.0, 0.75 + 0.3 * max(q.co.z, -0.3)),) * 3 for q in c.verts]
            ob = objeto(f"suelo_bloque_{n}" + ("" if nivel == 0 else f"_lod{nivel}"), v, f, uvs, cols, ["suelo_roca"], [0] * len(f))
            ob.data.polygons.foreach_set("use_smooth", np.zeros(len(f), bool))
            exportar(ob)
        bm.free()


# ------------------------------------------------------------------ agua
def agua():
    out = []
    for lam in P["agua"]:
        if not lam["anillos"]:
            continue
        pts, aristas = [], []
        todo = np.array([p for an in lam["anillos"] for p in an])
        org = np.array([*np.round(todo.mean(0)), 0.0])
        for an in lam["anillos"]:
            n0 = len(pts)
            pts += [Vector((p[0] - org[0], p[1] - org[1])) for p in an]
            aristas += [(n0 + k, n0 + (k + 1) % len(an)) for k in range(len(an))]
        res = delaunay_2d_cdt(pts, aristas, [], 0, 0.02)
        V = res[0]

        def dentro(p):                                          # par/impar sobre todos los anillos: islas fuera
            c = False
            for u, v in aristas:
                a_, b_ = pts[u], pts[v]
                if (a_.y > p.y) != (b_.y > p.y) and p.x < a_.x + (p.y - a_.y) / (b_.y - a_.y) * (b_.x - a_.x):
                    c = not c
            return c

        f = []
        for t in res[2]:
            c = (V[t[0]] + V[t[1]] + V[t[2]]) / 3
            if dentro(c):
                u, v = V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]
                f.append(list(t) if u.x * v.y - u.y * v.x > 0 else list(t)[::-1])
        verts = [(q.x, q.y, lam["z"]) for q in V]
        uvs = [((V[k].x + org[0]) / 6, (V[k].y + org[1]) / 6) for t in f for k in t]
        nombre = "suelo_agua_" + lam["nombre"]
        ob = objeto(nombre, verts, f, uvs, [(1, 1, 1)] * len(uvs), ["suelo_agua"], [0] * len(f), [(0, 0, 1)] * len(uvs))
        exportar(ob)
        out.append((nombre, org))
    return out


# ------------------------------------------------------------------ todo
bpy.ops.wm.read_factory_settings(use_empty=True)
inst = {"mallas": {}, "instancias": {}}


def anota(nombre, sitios, lods=3, colision="compleja", sombra=True, distancia=0, pantallas=(1.0, 0.25, 0.08)):
    inst["mallas"][nombre] = {"lods": lods, "colision": colision, "sombra": sombra, "distancia_max": distancia, "pantallas": list(pantallas)[:lods]}
    inst["instancias"][nombre] = [[round(float(v), 3) for v in s] for s in sitios]


total = [0, 0, 0]
for i in range(NI):
    for j in range(NJ):
        if SOLO and (i, j) not in SOLO:
            continue
        for nivel in (0, 1, 2):
            hechos = celda(i, j, nivel)
            total[nivel] += sum(n for _, _, n in hechos)
            if nivel == 0:
                for nombre, org, _ in hechos:
                    anota(nombre, [[org[0], org[1], 0, 0, 1]], colision="compleja")
            else:                                               # un grupo que desaparece de lejos queda con menos niveles
                for nombre in list(inst["mallas"]):
                    if nombre.endswith(f"_{i:02d}_{j:02d}") and not (SAL / f"{nombre}_lod{nivel}.glb").exists():
                        inst["mallas"][nombre]["lods"] = min(inst["mallas"][nombre]["lods"], nivel)
        print("celda", i, j, "caras", total, flush=True)

for nombre, fn in (("suelo_escaleras", escaleras), ("suelo_marcas", pintura)):
    mallas = {}
    fn(mallas)
    for (i, j), m in mallas.items():
        nom = f"{nombre}_{i:02d}_{j:02d}"
        ob = objeto(nom, m.v, m.f, m.uv, m.c, m.r, m.m, m.n)
        exportar(ob)
        org = mundo(A1 - i * CELDA - CELDA / 2, B0 + j * CELDA + CELDA / 2)
        anota(nom, [[org[0], org[1], 0, 0, 1]], lods=1, colision="compleja" if nombre == "suelo_escaleras" else "ninguna",
              sombra=nombre == "suelo_escaleras", distancia=0 if nombre == "suelo_escaleras" else 350)

for nombre, org in agua():
    anota(nombre, [[org[0], org[1], 0, 0, 1]], lods=1, colision="ninguna", sombra=False)

modulo("suelo_muro_perim", mu_perimetro, True)
modulo("suelo_muro_cuerpo", mu_cuerpo, True)
modulo("suelo_muro_albardilla", mu_albardilla, True)
modulo("suelo_muro_pilar", mu_pilar, True)
NOM = {"perimetro": "suelo_muro_perim", "cuerpo": "suelo_muro_cuerpo", "albardilla": "suelo_muro_albardilla"}
sitios = {}
for m in P["muros"]:
    tipo_m, x, y, z, g, largo = m[:6]
    sitios.setdefault(NOM[tipo_m], []).append([x, y, z, g, min(max(largo, 0.8), 1.2)])
for p in P["pilares"]:
    sitios.setdefault("suelo_muro_pilar", []).append(p)
for nombre, s in sitios.items():
    anota(nombre, s, colision="caja", distancia=0, pantallas=(1.0, 0.12, 0.035))

bloques()
for n in range(4):
    anota(f"suelo_bloque_{n}", [[x, y, z, g, e] for k, x, y, z, g, e in P["bloques"] if k == n], pantallas=(1.0, 0.08, 0.02))
(SAL / "instancias.json").write_text(json.dumps(inst), encoding="utf-8")
mats = {}
for ran, (a, b, ea, eb, me, grietas, hojas, losas, brillo) in SUELOS.items():
    mats[ran] = {"tipo": "suelo", "a": a, "b": b, "ea": ea, "eb": eb, "me": me, "grietas": grietas, "hojas": hojas, "hojarasca": 0.0,
                 "macro": 0.6, "losas": losas, "fuerza": 1.0, "Brillo": brillo, "color": f"tex/{a}.png", "normal": f"tex/{a}_n.png",
                 "rugosidad": f"tex/{a}_r.png", "color_vertice": True}
for ran, (tex, rug) in OPACOS.items():
    mats[ran] = {"tipo": "opaco", "color": f"tex/{tex}.png", "normal": f"tex/{'granito' if tex.startswith('pintura') else tex}_n.png",
                 "rugosidad": rug, "color_vertice": True}
mats["suelo_carril"]["pinta"] = 1.0
mats["suelo_agua"] = {"tipo": "agua"}
(SAL / "materiales.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")
print("TERMINADO caras por nivel", total, "módulos de muro", {k: len(v) for k, v in sitios.items()})
