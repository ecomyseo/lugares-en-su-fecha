"""Suelo, paso 2 (Blender): triangulación con restricciones, bordillos, marcas, vallas, muros, rocas, puente y agua.
    blender -b -P blender/suelo_malla.py
Lee salida/suelo/trabajo.npz y escribe los .glb, instancias.json y materiales.json de salida/suelo."""
import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).parent))
from suelo_tipos import clasificar, comprobar  # noqa: E402

SAL = Path(os.environ.get("SUELO_SAL", "D:/dev/verrazano-1980/salida/suelo"))
D = np.load(SAL / "_trabajo/trabajo.npz")
L, R = 760.0, 0.25
TIPO = D["tipo"]
N = TIPO.shape[0]
S = D["S"]
M = S.shape[0]
CERCA = np.unpackbits(D["cerca"], count=N * N).reshape(N, N).astype(bool)
ANG = D["angulo"]
TINTE = D["tinte"]
rng = np.random.default_rng(1980)
(AGUA, CALZADA, ACERA, BORD, CESPED, TIERRA, HORMIGON, APARC, SENDA, MEDIANA, ROCA, EDIFICIO, PISTA, PASEO) = range(14)

RANURAS = ["suelo_asfalto", "suelo_hormigon", "suelo_cesped", "suelo_tierra", "suelo_roca", "suelo_detalle", "suelo_valla",
           "suelo_agua", "suelo_baranda", "suelo_via", "suelo_carril", "suelo_hex"]
ASF, HOR, CES, TIE, ROC, DET, VAL, AGU, BAR, VIA, CAR, HEX = range(12)
# sendas del parque con el borde liso (tools/sendas.py) y de baldosa hexagonal
SENDAS = json.loads((Path(__file__).resolve().parent.parent / "datos/sendas_parque.json").read_text(encoding="utf-8"))
ZONA = D["zona"]
CLARO = np.unpackbits(D["claro"], count=N * N).reshape(N, N).astype(bool)
RELIEVE = D["relieve"].astype(np.float32)
ZONA_DE = np.array([0, 1, 2, 2, 3, 4, 2, 1, 5, 2, 6, 2, 2, 7])
ESCALA = {ASF: 4.0, HOR: 6.0, CES: 4.0, TIE: 4.0, ROC: 4.0, CAR: 4.0}
#        ranura, modificador de color (lineal) por tipo
DE_TIPO = {AGUA: (ROC, (0.35, 0.36, 0.33)), CALZADA: (ASF, (0.82, 0.82, 0.83)), ACERA: (HOR, (0.95, 0.95, 0.95)),
           CESPED: (CES, (0.95, 0.95, 0.9)), TIERRA: (TIE, (0.95, 0.95, 0.95)), HORMIGON: (HOR, (0.68, 0.68, 0.67)),
           APARC: (ASF, (0.92, 0.91, 0.9)), SENDA: (ASF, (1.0, 0.95, 0.88)), MEDIANA: (HOR, (0.8, 0.8, 0.78)),
           ROCA: (ROC, (0.8, 0.8, 0.8)), EDIFICIO: (HOR, (0.55, 0.55, 0.54)), PISTA: (ASF, (0.52, 0.88, 0.66)),
           PASEO: (ASF, (1.0, 0.93, 0.82))}


def celda_r(x, y, m, paso):
    return np.clip(((L - y) / paso).astype(int), 0, m - 1), np.clip(((x + L) / paso).astype(int), 0, m - 1)


def alt_s(x, y):
    c = np.clip((np.asarray(x) + L) / 0.5 - 0.5, 0, M - 1.001)
    f = np.clip((L - np.asarray(y)) / 0.5 - 0.5, 0, M - 1.001)
    i, j = f.astype(int), c.astype(int)
    a, b = f - i, c - j
    return S[i, j] * (1 - a) * (1 - b) + S[i, j + 1] * (1 - a) * b + S[i + 1, j] * a * (1 - b) + S[i + 1, j + 1] * a * b


def pendiente(x, y):
    """dz/dx y dz/dy del relieve suavizado."""
    c = np.clip((np.asarray(x) + L) / 0.5 - 0.5, 0, M - 1.001)
    f = np.clip((L - np.asarray(y)) / 0.5 - 0.5, 0, M - 1.001)
    i, j = f.astype(int), c.astype(int)
    a, b = (f - i)[..., None], (c - j)[..., None]
    return RELIEVE[i, j] * (1 - a) * (1 - b) + RELIEVE[i, j + 1] * (1 - a) * b + RELIEVE[i + 1, j] * a * (1 - b) + RELIEVE[i + 1, j + 1] * a * b


_p = np.load(SAL / "_trabajo/paseo.npz")
MURETE, FIRME = (_p["C"] - _p["v"] * 0.95)[::5], (_p["C"] + _p["v"] * 0.6)[::5]      # el borde del paseo (el mismo de suelo_plano) y el firme de al lado


def ejes_via():
    ini = 0
    for n, k in zip(D["ejes_largos"], D["ejes_carriles"]):
        q = D["ejes_losa"][ini:ini + n].astype(float)
        ini += n
        yield q, int(k)


EJES = []
for _q, _k in ejes_via():
    _d = np.gradient(_q, axis=0)
    _d /= np.maximum(np.linalg.norm(_d, axis=1, keepdims=True), 1e-6)
    EJES.append((_q, _d, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_q, axis=0), axis=1))]), _k))
EJE_P = np.vstack([e[0] for e in EJES])
EJE_I = np.concatenate([np.full(len(e[0]), i) for i, e in enumerate(EJES)])


def uv_via(centro, pts):
    """Coordenadas a lo largo y de través de la calzada más próxima, en losas: la v entera cae en las rayas de carril."""
    i = int(EJE_I[int(np.argmin(((EJE_P - centro) ** 2).sum(1)))])
    q, d, s, k = EJES[i]
    out = []
    for p in pts:
        j = int(np.argmin(((q - p[:2]) ** 2).sum(1)))
        r = p[:2] - q[j]
        out.append(((s[j] + float(r @ d[j])) / 6.0, (float(-d[j][1] * r[0] + d[j][0] * r[1]) + k * 1.8) / 6.0))
    return out


def tinte_en(p):
    i, j = celda_r(p[:, 0], p[:, 1], TINTE.shape[0], 2 * L / TINTE.shape[0])
    return TINTE[i, j]


class Malla:
    """Acumulador: caras sueltas (triángulos o cuadriláteros) con UV, color y ranura por esquina, repartidas por celdas."""

    def __init__(self):
        self.celdas = {}

    def cara(self, pts, uvs, ranura, color=(1, 1, 1), clave=None, normales=None):
        if clave is None:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            clave = (int((cx + L) // 200), int((cy + L) // 200))
        col = color if isinstance(color[0], (tuple, list, np.ndarray)) else [color] * len(pts)
        self.celdas.setdefault(clave, []).append((pts, uvs, ranura, col, normales))

    def triangulos(self):
        return sum(len(c[0]) - 2 for v in self.celdas.values() for c in v)


def materiales_blender():
    out = []
    for nombre in RANURAS:
        m = bpy.data.materials.new(nombre)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.08 if nombre == "suelo_agua" else 0.9
        bsdf.inputs["Specular IOR Level"].default_value = 0.5 if nombre == "suelo_agua" else 0.25
        base = nombre.replace("suelo_", "")
        if base == "agua":
            bsdf.inputs["Base Color"].default_value = (0.035, 0.06, 0.065, 1)
        else:
            tx = nt.nodes.new("ShaderNodeTexImage")
            tx.image = bpy.data.images.load(str(SAL / "tex" / f"{ {'via': 'hormigon', 'carril': 'asfalto'}.get(base, base) }.png"))
            vc = nt.nodes.new("ShaderNodeVertexColor")
            vc.layer_name = "Col"
            mz = nt.nodes.new("ShaderNodeMix")
            mz.data_type, mz.blend_type = "RGBA", "MULTIPLY"
            mz.inputs[0].default_value = 1.0
            nt.links.new(tx.outputs["Color"], mz.inputs[6])
            nt.links.new(vc.outputs["Color"], mz.inputs[7])
            nt.links.new(mz.outputs[2], bsdf.inputs["Base Color"])
            if base in ("valla", "baranda"):
                nt.links.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"])
        ruta_n = SAL / "tex" / f"{base}_n.png"
        if ruta_n.exists():
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = bpy.data.images.load(str(ruta_n))
            tn.image.colorspace_settings.name = "Non-Color"
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.25 if base == "agua" else 0.8
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        out.append(m)
    return out


MATS = materiales_blender()


def objeto(nombre, caras, origen=(0, 0, 0), exportar=True):
    verts, idx, caras_idx, uvs, cols, mats, nors = [], {}, [], [], [], [], []
    usados = sorted({c[2] for c in caras})
    suaves = any(len(c) > 4 and c[4] is not None for c in caras)
    for pts, uv, ran, col, *resto in caras:
        f = []
        for p in pts:
            k = (round(p[0] * 500), round(p[1] * 500), round(p[2] * 500))
            if k not in idx:
                idx[k] = len(verts)
                verts.append((p[0] - origen[0], p[1] - origen[1], p[2] - origen[2]))
            f.append(idx[k])
        if len(set(f)) < len(f):
            continue
        caras_idx.append(f)
        uvs += uv
        cols += col
        mats.append(usados.index(ran))
        if suaves:
            if resto and resto[0] is not None:
                nors += [tuple(float(k) for k in v) for v in resto[0]]
            else:
                v = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))
                nors += [tuple(float(k) for k in v / max(np.linalg.norm(v), 1e-9))] * len(pts)
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras_idx)
    for r in usados:
        me.materials.append(MATS[r])
    me.polygons.foreach_set("material_index", np.array(mats, np.int32))
    lu = me.uv_layers.new(name="UVMap")
    lu.data.foreach_set("uv", np.array(uvs, np.float32).ravel())
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    rgba = np.ones((len(cols), 4), np.float32)
    rgba[:, :3] = np.clip(np.array(cols, np.float32), 0, 1)
    ca.data.foreach_set("color", rgba.ravel())
    me.update()
    if suaves:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.normals_split_custom_set(nors)
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    ob.location = origen
    return ob


def exportar(ob, ruta):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    loc = ob.location.copy()
    ob.location = (0, 0, 0)
    bpy.ops.export_scene.gltf(filepath=str(ruta), use_selection=True, export_yup=True, export_image_format="NONE",
                              export_vertex_color="MATERIAL", export_normals=True, export_apply=False)
    ob.location = loc


FALDON = 0.45                                            # m que bajan los faldones de las losas


# ------------------------------------------------------------------ terreno
def dentro_de(p, anillo):
    """¿Cada punto cae dentro del anillo? (regla par-impar)"""
    x, y = p[:, 0], p[:, 1]
    r = np.zeros(len(p), bool)
    lo, hi = anillo.min(0), anillo.max(0)
    cerca = np.nonzero((x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1]))[0]
    x, y = x[cerca], y[cerca]
    s = np.zeros(len(cerca), bool)
    for (x0, y0), (x1, y1) in zip(anillo, np.roll(anillo, -1, axis=0)):
        if y0 != y1:
            s ^= ((y0 > y) != (y1 > y)) & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    r[cerca] = s
    return r


def terreno(nivel, malla):
    suf = "" if nivel == 0 else str(nivel)
    pts = D["lineas" + suf]
    largos = D["largos" + suf]
    extra = D["puntos" + suf]
    verts = np.vstack([pts, extra, [[-L, -L], [L, -L], [L, L], [-L, L]]])
    aristas, ini = [], 0
    for n in largos:
        aristas += [(i, i + 1) for i in range(ini, ini + int(n) - 1)]
        ini += int(n)
    # los bordes lisos de las sendas entran como aristas obligadas (al final: no cambian la cuenta de los contornos)
    for anillo in SENDAS["anillos"]:
        a = np.asarray(anillo if nivel < 2 else anillo[::4] + anillo[-1:], float)
        aristas += [(i, i + 1) for i in range(len(verts), len(verts) + len(a) - 1)]
        verts = np.vstack([verts, a])
    vv = [Vector((float(x), float(y))) for x, y in verts]
    res = delaunay_2d_cdt(vv, aristas, [], 0, 0.02)
    V = np.array([(v.x, v.y) for v in res[0]])
    F = np.array([f for f in res[2] if len(f) == 3])
    V = np.clip(V, -L, L)
    P = V[F]
    c = P.mean(1)
    a2 = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0])
    ok = np.abs(a2) > 1e-4
    F, P, c = F[ok], P[ok], c[ok]
    muestras = np.stack([c, c * 0.5 + P[:, 0] * 0.5, c * 0.5 + P[:, 1] * 0.5, c * 0.5 + P[:, 2] * 0.5], 1)
    i, j = celda_r(muestras[..., 0], muestras[..., 1], N, R)
    t4 = TIPO[i, j]
    cuenta = np.stack([(t4 == k).sum(1) for k in range(14)], 1)
    cuenta = cuenta * 2
    cuenta[np.arange(len(F)), t4[:, 0]] += 1
    via = CLARO[i[:, 0], j[:, 0]]
    carril = ZONA[i[:, 0], j[:, 0]] == 9
    if nivel == 0:
        # la zona se decide respetando los contornos, no triángulo a triángulo: sin dientes ni ranuras en los bordillos
        n_c = sum(int(n) - 1 for n in largos[:int(D["contornos"])])
        muro_ = {(min(a, b), max(a, b)) for (a, b), o in zip(res[1], res[4]) if any(k < n_c for k in o)}
        z4 = ZONA[i, j].astype(int)
        zr, tipo_z = clasificar(V, F, muro_, z4, t4.astype(int), ZONA_DE)
        mal, tiras, total = comprobar(V, F, zr, tipo_z, z4)
        print(f"triángulos {len(F)}: zona cambiada en {mal:.0f} m2 de triángulos grandes y {tiras:.0f} m2 en total de {total:.0f}", flush=True)
        if mal > 600:
            raise SystemExit("la clasificación del suelo no casa con el ráster: revisar los contornos")
        cuenta = np.zeros((len(F), 14))
        cuenta[np.arange(len(F)), tipo_z] = 1
        via, carril = zr == 8, zr == 9
    tipo = cuenta.argmax(1)
    parque = np.asarray(SENDAS["parque"])
    en_parque = dentro_de(c, parque)
    duro = np.zeros(len(F), bool)
    for anillo in SENDAS["anillos"]:
        duro ^= dentro_de(c, np.asarray(anillo))
    suelto = en_parque & np.isin(tipo, (SENDA, CESPED))
    tipo = np.where(suelto, np.where(duro, SENDA, CESPED), tipo)
    lisa = en_parque & (tipo == SENDA)
    Z0 = alt_s(V[:, 0], V[:, 1])
    # en el borde del paseo bajo el murete, la cota del firme: el ráster ya cae ahí hacia la escollera y el pavimento hacía ondas al pie del muro
    for i in range(0, len(MURETE), 40):
        a, b = np.nonzero(((V[:, None] - MURETE[None, i:i + 40]) ** 2).sum(2) < 0.35 ** 2)
        Z0[a] = np.maximum(Z0[a], alt_s(*FIRME[i + b].T))
    bajo = np.isin(tipo, (CALZADA, APARC, AGUA, ROCA))
    off = np.where(bajo, 0.0, 0.15)
    ic, jc = celda_r(c[:, 0], c[:, 1], N, R)
    bordillo = (~bajo) & CERCA[ic, jc] & (nivel < 2)
    ai = np.clip(((c[:, 1] + L - 2) / 4.0 + 0.5).astype(int), 0, ANG.shape[0] - 1)
    aj = np.clip(((c[:, 0] + L - 2) / 4.0 + 0.5).astype(int), 0, ANG.shape[1] - 1)
    ang = np.where(np.isin(tipo, (ACERA, HORMIGON, MEDIANA, EDIFICIO)), ANG[ai, aj], 0.0)
    tin = tinte_en(V)
    Z3 = Z0[F] + off[:, None]
    tri3 = np.dstack([P, Z3])
    nrm = np.cross(tri3[:, 1] - tri3[:, 0], tri3[:, 2] - tri3[:, 0])
    empinado = (np.hypot(*pendiente(c[:, 0], c[:, 1]).T) > 1.7) & np.isin(tipo, (CESPED, TIERRA, HORMIGON, EDIFICIO, ACERA))
    g_v = pendiente(V[:, 0], V[:, 1])
    NV = np.column_stack([-g_v, np.ones(len(V))])
    NV /= np.linalg.norm(NV, axis=1)[:, None]
    signo = np.where(a2[ok] > 0, 1, -1)
    for k in range(len(F)):
        t = int(tipo[k])
        ran, mod = DE_TIPO[t]
        losa = bool(via[k]) and t == CALZADA
        if losa:
            ran, mod = VIA, (0.93, 0.92, 0.89)
        elif carril[k] and t == PASEO:                 # carril para bicicletas: mismo firme, con la pintura en el material
            ran = CAR
        if lisa[k]:
            ran, mod = HEX, (1.0, 0.99, 0.97)
        if bordillo[k]:
            ran, mod = HOR, (1.0, 1.0, 0.98)
        if empinado[k]:
            ran, mod = ROC, (0.75, 0.73, 0.68)
        q = tri3[k]
        ids = F[k]
        if signo[k] < 0:
            q, ids = q[::-1], ids[::-1]
        esc = ESCALA.get(ran, 6.0)
        if losa:
            uv = uv_via(c[k], q)
        elif empinado[k]:
            eje = 0 if abs(nrm[k, 1]) > abs(nrm[k, 0]) else 1
            uv = [(p[eje] / esc, p[2] / esc) for p in q]
        elif ran == HEX:
            uv = [(p[0] / 2.437, p[1] / 2.462) for p in q]
        else:
            ca, sa = math.cos(ang[k]), math.sin(ang[k])
            uv = [((p[0] * ca + p[1] * sa) / esc, (p[1] * ca - p[0] * sa) / esc) for p in q]
        col = [np.minimum(tin[v] * mod, 1.0) for v in ids]
        malla.cara([tuple(p) for p in q], uv, ran, col, normales=NV[ids])
    # caras verticales de bordillo: aristas compartidas entre un lado bajo y otro alto
    if nivel < 2:
        dirig = {}
        for k in range(len(F)):
            ids = F[k] if signo[k] > 0 else F[k][::-1]
            for e in range(3):
                dirig[(int(ids[e]), int(ids[(e + 1) % 3]))] = k
        for (a, b), k in dirig.items():
            otro = dirig.get((b, a))
            if otro is None or off[k] <= off[otro]:
                continue
            if tipo[otro] == AGUA:
                continue
            pa, pb = V[a], V[b]
            lg = float(np.hypot(*(pb - pa)))
            za, zb = float(Z0[a]), float(Z0[b])
            u0 = float(pa[0] + pa[1]) / 6.0
            u1 = u0 + lg / 6.0
            col = np.minimum(tin[a] * np.array((0.72, 0.72, 0.7)), 1)
            # a->b recorre la cara alta en sentido antihorario: la pared mira hacia fuera de ella
            malla.cara([(pa[0], pa[1], za), (pb[0], pb[1], zb), (pb[0], pb[1], zb + 0.15), (pa[0], pa[1], za + 0.15)],
                       [(u0, 0.02), (u1, 0.02), (u1, 0.045), (u0, 0.045)], HOR, col)
    # bordillo estrecho de las sendas del parque: 9 cm de ancho y 3 sobre el césped, siguiendo el borde liso
    if nivel < 2:
        for x0, y0, x1, y1 in SENDAS["bordillo"]:
            a, b = np.array((x0, y0)), np.array((x1, y1))
            d = b - a
            lg = float(np.linalg.norm(d))
            if lg < .02:
                continue
            n = np.array((-d[1], d[0])) / lg * .045
            p = [a - n, b - n, b + n, a + n]
            z = [float(alt_s(*q)) + .15 for q in (a, b, b, a)]
            clave = (int(((a[0] + b[0]) / 2 + L) // 200), int(((a[1] + b[1]) / 2 + L) // 200))
            u = lg / 4
            col = (0.80, 0.78, 0.74)
            alto = [(p[i][0], p[i][1], z[i] + .03) for i in range(4)]
            malla.cara(alto, [(0, 0), (u, 0), (u, .022), (0, .022)], HOR, col, clave)
            for i, j in ((0, 1), (2, 3)):
                malla.cara([(p[i][0], p[i][1], z[i] - .03), (p[j][0], p[j][1], z[j] - .03), alto[j], alto[i]],
                           [(0, 0), (u, 0), (u, .015), (0, .015)], HOR, col, clave)

    # faldón: el lado que da a otra losa de 200 m baja a plomo, que entre dos losas de distinto detalle se abre una rendija
    losa_de = ((c + L) // 200).astype(int)
    lados = {}
    for k in range(len(F)):
        ids = F[k] if signo[k] > 0 else F[k][::-1]
        for e in range(3):
            lados[(int(ids[e]), int(ids[(e + 1) % 3]))] = k
    faldones = 0
    for (a, b), k in lados.items():
        otro = lados.get((b, a))
        if otro is None or (losa_de[k] == losa_de[otro]).all() or tipo[k] == AGUA:
            continue
        pa, pb = V[a], V[b]
        za, zb = float(Z0[a] + off[k]), float(Z0[b] + off[k])
        ran, mod = DE_TIPO[int(tipo[k])]
        esc = ESCALA.get(ran, 6.0)
        u0 = float(pa[0] + pa[1]) / esc
        u1 = u0 + float(np.hypot(*(pb - pa))) / esc
        malla.cara([(pa[0], pa[1], za - FALDON), (pb[0], pb[1], zb - FALDON), (pb[0], pb[1], zb), (pa[0], pa[1], za)],
                   [(u0, 0), (u1, 0), (u1, FALDON / esc), (u0, FALDON / esc)], ran,
                   [np.minimum(tin[v] * mod, 1.0) for v in (a, b, b, a)], clave=(int(losa_de[k][0]), int(losa_de[k][1])),
                   normales=NV[[a, b, b, a]])
        faldones += 1
    print(f"lod {nivel}: {faldones} faldones entre losas", flush=True)


# ------------------------------------------------------------------ detalles
def uv_casilla(k, pts):
    """UV dentro de la casilla k del atlas 4x4; pts en (0..1, 0..1)."""
    x0, y0 = (k % 4) / 4, 1 - (k // 4 + 1) / 4
    return [(x0 + 0.008 + u * 0.234, y0 + 0.008 + v * 0.234) for u, v in pts]


def caja(malla, a, b, ancho, z0a, z0b, alto, casilla, color=(1, 1, 1), ranura=DET, tapa=True):
    """Prisma de a a b (puntos 2D) con la base en z0a/z0b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    lg = np.linalg.norm(d)
    if lg < 1e-3:
        return
    n = np.array([-d[1], d[0]]) / lg * ancho / 2
    p = [a - n, b - n, b + n, a + n]
    zb = [z0a, z0b, z0b, z0a]
    abajo = [(p[i][0], p[i][1], zb[i]) for i in range(4)]
    arriba = [(p[i][0], p[i][1], zb[i] + alto) for i in range(4)]
    clave = (int(((a[0] + b[0]) / 2 + L) // 200), int(((a[1] + b[1]) / 2 + L) // 200))
    q = uv_casilla(casilla, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for i in range(4):
        j = (i + 1) % 4
        malla.cara([abajo[i], abajo[j], arriba[j], arriba[i]], q, ranura, color, clave)
    if tapa:
        malla.cara(arriba, q, ranura, color, clave)


def detalles(nivel, malla, bvh):
    def suelo_en(x, y):
        h = bvh.ray_cast(Vector((float(x), float(y), 300.0)), Vector((0, 0, -1)))
        return h[0].z if h[0] is not None else float(alt_s(x, y))

    def calcas(quads, casilla, alza, color=(1, 1, 1)):
        for q in quads:
            pts = [(float(x), float(y), suelo_en(x, y) + alza) for x, y in q]
            a2 = sum(pts[i][0] * pts[(i + 1) % 4][1] - pts[(i + 1) % 4][0] * pts[i][1] for i in range(4))
            uv = uv_casilla(casilla, [(0, 0), (1, 0), (1, 1), (0, 1)])
            if a2 < 0:
                pts = pts[::-1]
            malla.cara(pts, uv, DET, color)

    calcas(D["blancas"], 0, 0.012)
    calcas(D["amarillas"], 1, 0.012)
    calcas(D["bici"], 8, 0.014)
    for q in D["piscinas"]:
        c = q.mean(0)
        if math.hypot(c[0] - 119, c[1] + 284) < 40:      # la del club es posterior: en 1980 había una terraza (observado1980.md)
            continue
        z = max(suelo_en(x, y) for x, y in q) + 0.12
        for esc, alza, col, cas in ((1.12, 0.0, (1, 1, 1), 4), (1.0, 0.02, (0.40, 0.80, 1.0), 4)):
            pts = [(float(x), float(y), z + alza) for x, y in c + (q - c) * esc]
            malla.cara(pts, uv_casilla(cas, [(0, 0), (1, 0), (1, 1), (0, 1)]), DET, col)
        for i in range(4):
            caja(malla, c + (q[i] - c) * 1.12, c + (q[(i + 1) % 4] - c) * 1.12, 0.05, z - 0.5, z - 0.5, 0.5, 4)
    calcas(D["ovalo"], 6, 0.02, (0.86, 0.70, 0.50))        # ceniza y tierra: el pavimento rojo es de los noventa
    if nivel:
        return
    calcas(D["rayas"], 0, 0.028)
    calcas(D["parches"], 2, 0.006)
    for q in D["rojas"]:
        c = q.mean(0)
        pts = [(float(x), float(y), suelo_en(x, y) + 0.006) for x, y in q]
        malla.cara(pts, uv_casilla(0, [(0, 0), (1, 0), (1, 1), (0, 1)]), DET, (0.55, 0.17, 0.09))
    for p in D["tapas"]:
        ang = np.linspace(0, 2 * math.pi, 9)[:-1]
        z = suelo_en(*p) + 0.009
        pts = [(float(p[0] + 0.36 * math.cos(a)), float(p[1] + 0.36 * math.sin(a)), z) for a in ang]
        malla.cara(pts, uv_casilla(3, [(0.5 + 0.49 * math.cos(a), 0.5 + 0.49 * math.sin(a)) for a in ang]), DET)

    # vallas de tela metálica y redes
    for ax, ay, bx, by, h in D["vallas"]:
        a, b = np.array([ax, ay], float), np.array([bx, by], float)
        lg = np.linalg.norm(b - a)
        k = max(1, int(math.ceil(lg / 3.0)))
        for i in range(k):
            p, q = a + (b - a) * i / k, a + (b - a) * (i + 1) / k
            zp, zq = suelo_en(*p), suelo_en(*q)
            u0, u1 = lg * i / k, lg * (i + 1) / k
            red = h < 1.5
            malla.cara([(p[0], p[1], zp + (0.1 if red else 0)), (q[0], q[1], zq + (0.1 if red else 0)), (q[0], q[1], zq + h),
                        (p[0], p[1], zp + h)], [(u0, 0), (u1, 0), (u1, h), (u0, h)], VAL,
                       (0.25, 0.25, 0.25) if red else (1, 1, 1))
            caja(malla, p - (b - a) / lg * 0.035, p + (b - a) / lg * 0.035, 0.07, zp, zp, h + 0.05, 5, tapa=False)
            caja(malla, p, q, 0.05, zp + h, zq + h, 0.05, 5, tapa=False)

    # murete de la orilla: coronación de hormigón a ingletes, cara vertical hacia el agua (la barandilla va encima, instanciada).
    # Al sur del puente no hay barandilla sino un pretil macizo, más estrecho y alto, con la coronación en talud
    for q in lineas_baranda():
        t = np.gradient(q, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
        nrm = np.column_stack([-t[:, 1], t[:, 0]])
        zc = cota_baranda(q)
        s = np.arange(len(q)) * 2.4
        for i in range(len(q) - 1):
            j = i + 1
            if con_pretil(i):
                for lado in (1, -1):
                    for w0, h0, w1, h1 in ((0.30, -2.4 - PRETIL_H, 0.23, -0.16), (0.23, -0.16, 0.27, -0.13), (0.27, -0.13, 0.27, -0.03)):
                        a0, a1 = q[i] + nrm[i] * lado * w0, q[i] + nrm[i] * lado * w1
                        b0, b1 = q[j] + nrm[j] * lado * w0, q[j] + nrm[j] * lado * w1
                        z = [zc[i] + PRETIL_H, zc[j] + PRETIL_H]
                        pts = [(*a0, z[0] + h0), (*b0, z[1] + h0), (*b1, z[1] + h1), (*a1, z[0] + h1)]
                        uv = [(s[i] / 6, (z[0] + h0) / 6), (s[j] / 6, (z[1] + h0) / 6), (s[j] / 6, (z[1] + h1) / 6), (s[i] / 6, (z[0] + h1) / 6)]
                        if lado > 0:
                            pts, uv = pts[::-1], uv[::-1]
                        malla.cara(pts, uv, HOR, (0.74, 0.72, 0.67) if h1 < -0.14 else (0.86, 0.84, 0.79))
                    a0, a1, b0, b1 = q[i] + nrm[i] * lado * 0.27, q[i], q[j] + nrm[j] * lado * 0.27, q[j]
                    pts = [(*a0, zc[i] + PRETIL_H - 0.03), (*b0, zc[j] + PRETIL_H - 0.03), (*b1, zc[j] + PRETIL_H), (*a1, zc[i] + PRETIL_H)]
                    uv = [(s[i] / 6, 0), (s[j] / 6, 0), (s[j] / 6, 0.045), (s[i] / 6, 0.045)]
                    if lado > 0:
                        pts, uv = pts[::-1], uv[::-1]
                    malla.cara(pts, uv, HOR, (0.88, 0.86, 0.81))
                for k, otro in ((i, i - 1), (j, j)):                    # remates en los extremos
                    if not 0 <= otro < len(q) - 1 or con_pretil(otro):
                        continue
                    a, b = q[k] - nrm[k] * 0.25, q[k] + nrm[k] * 0.25
                    pts = [(*a, zc[k] - 0.3), (*b, zc[k] - 0.3), (*b, zc[k] + PRETIL_H - 0.02), (*a, zc[k] + PRETIL_H - 0.02)]
                    uv = [(0, 0), (0.08, 0), (0.08, 0.18), (0, 0.18)]
                    malla.cara(pts, uv, HOR, (0.80, 0.78, 0.73))
                    malla.cara(pts[::-1], uv[::-1], HOR, (0.80, 0.78, 0.73))
                continue
            for lado in (1, -1):
                a, b = q[i] + nrm[i] * lado * 0.46, q[j] + nrm[j] * lado * 0.46
                pts = [(*a, zc[i] - 2.4), (*b, zc[j] - 2.4), (*b, zc[j]), (*a, zc[i])]
                uv = [(s[i] / 6, (zc[i] - 2.4) / 6), (s[j] / 6, (zc[j] - 2.4) / 6), (s[j] / 6, zc[j] / 6), (s[i] / 6, zc[i] / 6)]
                if lado > 0:
                    pts, uv = pts[::-1], uv[::-1]
                malla.cara(pts, uv, HOR, (0.80, 0.78, 0.74))
            a, b, c, d = q[i] - nrm[i] * 0.46, q[j] - nrm[j] * 0.46, q[j] + nrm[j] * 0.46, q[i] + nrm[i] * 0.46
            malla.cara([(*a, zc[i]), (*b, zc[j]), (*c, zc[j]), (*d, zc[i])],
                       [(s[i] / 6, 0), (s[j] / 6, 0), (s[j] / 6, 0.08), (s[i] / 6, 0.08)], HOR, (0.92, 0.90, 0.86))

    # muros de los planos
    ini = 0
    for n in D["muros_largos"]:
        m = D["muros"][ini:ini + n]
        ini += n
        for i in range(len(m) - 1):
            x0, y0, zb0, za0 = m[i]
            x1, y1, zb1, za1 = m[i + 1]
            d = np.array([x1 - x0, y1 - y0], float)
            lg = float(np.linalg.norm(d))
            if lg < 0.05:
                continue
            nn = np.array([-d[1], d[0]]) / lg * 0.28
            a, b = np.array([x0, y0], float), np.array([x1, y1], float)
            for s in (1, -1):
                p, q = a + nn * s, b + nn * s
                pts = [(p[0], p[1], zb0), (q[0], q[1], zb1), (q[0], q[1], za1), (p[0], p[1], za0)]
                uv = [(0, zb0 / 4), (lg / 4, zb1 / 4), (lg / 4, za1 / 4), (0, za0 / 4)]
                if s > 0:
                    pts, uv = pts[::-1], uv[::-1]
                malla.cara(pts, uv, ROC, (0.85, 0.82, 0.76))
            malla.cara([(*(a - nn), za0), (*(b - nn), za1), (*(b + nn), za1), (*(a + nn), za0)],
                       uv_casilla(6, [(0, 0), (1, 0), (1, 1), (0, 1)]), DET)


def lineas_baranda():
    ini = 0
    for n in D["baranda_largos"]:
        yield D["baranda"][ini:ini + n].astype(float)
        ini += n


PRETIL_H = 0.80                                          # el pretil sube esto sobre la coronación del murete: 1,08 m sobre el paseo


def con_pretil(i):
    """¿El tramo i de la línea de la orilla lleva pretil macizo en vez de barandilla? (hay una sola línea)"""
    return float(D["pretil"][0]) <= float(D["baranda_s"][i]) <= float(D["pretil"][1])


def cota_baranda(q):
    """Coronación del murete: 28 cm sobre el firme del paseo, sin seguir los baches."""
    t = np.gradient(q, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    nrm = np.column_stack([-t[:, 1], t[:, 0]])
    z = np.maximum(alt_s(*(q + nrm * 1.4).T), alt_s(*(q - nrm * 1.4).T)) + 0.15
    k = np.ones(9) / 9
    return np.convolve(np.pad(z, 4, mode="edge"), k, mode="valid") + 0.28


def puente(nivel, malla):
    """Paso de la rampa de la 4.ª Avenida / Shore Road sobre el Belt: tablero, arco, antepechos."""
    P = json.loads(str(D["puente"]))
    if not P:
        return
    c, u = np.array(P["c"]), np.array(P["u"])
    v = np.array([-u[1], u[0]])
    a = np.array(P["anillo"])[:-1]
    tv = (a - c) @ v
    t0, t1, z0, z1 = P["t0"], P["t1"], P["z0"], P["z1"]
    ancho = [float(np.percentile(tv, 8)), float(np.percentile(tv, 92))]
    # las dos calzadas de la Belt cruzan en t = -5,2 y 7,5 (ejes oficiales)
    PILA, VANO = 1.15, 12.2
    bordes = [PILA - 0.75 - VANO, PILA - 0.75, PILA + 0.75, PILA + 0.75 + VANO]
    n_v = 12 if nivel == 0 else 5
    ts = np.concatenate([[t0], np.linspace(bordes[0], bordes[1], n_v + 1), np.linspace(bordes[2], bordes[3], n_v + 1), [t1]])
    if nivel == 0:
        ts = np.unique(np.concatenate([ts, np.arange(t0, bordes[0], 4.0), np.arange(bordes[3], t1, 4.0)]))
    z_de = lambda t: float(np.interp(t, [t0, t1], [z0, z1])) + 0.02
    suelo_t = lambda t: float(alt_s(*(c + u * t)))

    def boveda(t, i):
        """Intradós del vano i: arco rebajado de 1,15 m de flecha con 85 cm de clave."""
        medio = (bordes[2 * i] + bordes[2 * i + 1]) / 2
        return z_de(medio) - 0.85 - 1.15 * min(((t - medio) / (VANO / 2)) ** 2, 1.0)

    def pt(t, w, z):
        q = c + u * t + v * w
        return (float(q[0]), float(q[1]), float(z))

    piedra = lambda a, b, za, zb: uv_casilla(6, [(0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)])
    w0, w1 = ancho
    SILLAR, DOVELA = (0.86, 0.82, 0.74), (0.70, 0.67, 0.61)
    for i in range(len(ts) - 1):
        ta, tb = float(ts[i]), float(ts[i + 1])
        tm_ = (ta + tb) / 2
        za, zb = z_de(ta), z_de(tb)
        malla.cara([pt(ta, w0, za), pt(tb, w0, zb), pt(tb, w1, zb), pt(ta, w1, za)],
                   [(ta / 4, 0), (tb / 4, 0), (tb / 4, (w1 - w0) / 4), (ta / 4, (w1 - w0) / 4)], ASF, (0.85, 0.85, 0.86))
        vano = next((k for k in (0, 1) if bordes[2 * k] <= tm_ <= bordes[2 * k + 1]), None)
        if vano is None:                     # estribos y pila: macizos hasta por debajo del suelo
            ia, ib = min(suelo_t(ta), za) - 1.5, min(suelo_t(tb), zb) - 1.5
        else:
            ia, ib = boveda(ta, vano), boveda(tb, vano)
            malla.cara([pt(ta, w1, ia), pt(tb, w1, ib), pt(tb, w0, ib), pt(ta, w0, ia)], uv_casilla(4, [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)]),
                       DET, (0.62, 0.60, 0.56))
        for w, s in ((w0, -1), (w1, 1)):
            def frente(a_, b_, za_, zb_, zc_, zd_, sale, tono):
                f = w + s * sale
                q = [pt(a_, f, za_), pt(b_, f, zb_), pt(b_, f, zd_), pt(a_, f, zc_)]
                malla.cara(q[::-1] if s > 0 else q, piedra(a_, b_, za_, zb_), DET, tono)
            frente(ta, tb, ia, ib, za, zb, 0.0, SILLAR)
            if vano is not None:             # rosca de dovelas, un poco saliente
                frente(ta, tb, ia, ib, ia + 0.62, ib + 0.62, 0.06, DOVELA)
            caja(malla, c + u * ta + v * (w - s * 0.2), c + u * tb + v * (w - s * 0.2), 0.42, za - 0.35, zb - 0.35, 1.25, 6, SILLAR)
            caja(malla, c + u * ta + v * (w - s * 0.2), c + u * tb + v * (w - s * 0.2), 0.56, za + 0.90, zb + 0.90, 0.14, 4, (0.92, 0.89, 0.82))
    for k, t in enumerate(bordes):           # caras de los estribos y de la pila hacia la calzada
        z_a, z_b = boveda(t, k // 2), suelo_t(t) - 1.5
        q = [pt(t, w0, z_b), pt(t, w1, z_b), pt(t, w1, z_a), pt(t, w0, z_a)]
        malla.cara(q if k % 2 else q[::-1], piedra(0, 1, 0, 1), DET, SILLAR)


def paso_92(nivel, malla):
    """La calle 92 sobre la Gowanus: tablero de vigas de acero, tres pilas de hormigón, aceras, pretil con tela metálica y marcas."""
    P = json.loads(str(D["paso92"]))
    c, u = np.array(P["c"]), np.array(P["u"])
    v = np.array([-u[1], u[0]])
    t0, t1, W, ac = P["t0"], P["t1"], P["w"], P["acera"]
    wr = W - ac                                                    # media calzada
    z_de = lambda t: float(np.interp(t, [t0, t1], [P["z0"], P["z1"]])) + 0.02
    pt = lambda t, w, z: (float(c[0] + u[0] * t + v[0] * w), float(c[1] + u[1] * t + v[1] * w), float(z))
    HORMI, ACERO, LOSA = (0.80, 0.78, 0.72), (1.25, 1.35, 1.2), (0.95, 0.95, 0.93)
    pieza = uv_casilla(4, [(0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)])
    juntas = sorted(P["pilas"])
    cortes = np.unique(np.concatenate([[t0 - 0.4, t1 + 0.4], juntas, np.arange(t0, t1, 4.0 if nivel == 0 else 19.0)]))

    def viga(a, b, w, ancho, alto, baja, casilla, color, tapa=True):
        """Prisma a lo largo del tablero: centro w, `baja` metros por debajo de la rasante hasta la cara de arriba."""
        caja(malla, c + u * a + v * w, c + u * b + v * w, ancho, z_de(a) - baja - alto, z_de(b) - baja - alto, alto, casilla, color, tapa=tapa)

    for a, b in zip(cortes, cortes[1:]):
        za, zb = z_de(a), z_de(b)
        malla.cara([pt(a, -wr, za), pt(b, -wr, zb), pt(b, wr, zb), pt(a, wr, za)],
                   [(a / 4, 0), (b / 4, 0), (b / 4, wr / 2), (a / 4, wr / 2)], ASF, (0.86, 0.86, 0.87))
        for s in (1, -1):
            w0, w1 = s * wr, s * (W - 0.35)
            q = [pt(a, w0, za + 0.15), pt(b, w0, zb + 0.15), pt(b, w1, zb + 0.15), pt(a, w1, za + 0.15)]
            uv = [(a / 6, 0), (b / 6, 0), (b / 6, (W - 0.35 - wr) / 6), (a / 6, (W - 0.35 - wr) / 6)]
            malla.cara(q if s > 0 else q[::-1], uv if s > 0 else uv[::-1], HOR, LOSA)
            q = [pt(a, w0, za - 0.1), pt(b, w0, zb - 0.1), pt(b, w0, zb + 0.15), pt(a, w0, za + 0.15)]
            malla.cara(q if s > 0 else q[::-1], pieza, DET, (0.72, 0.72, 0.70))
        if nivel == 0:                                             # cara de abajo de la losa
            malla.cara([pt(a, W, za - 0.28), pt(b, W, zb - 0.28), pt(b, -W, zb - 0.28), pt(a, -W, za - 0.28)], pieza, DET, (0.42, 0.41, 0.39))
        for s in (1, -1):
            viga(a, b, s * (W - 0.05), 0.10, 0.62, -0.30, 4, HORMI)                      # frente de la losa
            viga(a, b, s * (W - 0.175), 0.35, 0.82, -0.97, 4, HORMI)                     # pretil
    for a, b in zip([t0 + 0.7] + juntas, juntas + [t1 - 0.7]):       # vigas de cada vano
        for w in (np.linspace(-(W - 0.75), W - 0.75, 11) if nivel == 0 else (-(W - 0.75), W - 0.75)):
            viga(a + 0.12, b - 0.12, float(w), 0.06, 1.02, 0.28, 5, ACERO, tapa=False)
            if nivel == 0:
                viga(a + 0.12, b - 0.12, float(w), 0.34, 0.05, 1.27, 5, ACERO)
        if nivel == 0:
            for t in np.linspace(a + 2.2, b - 2.2, 4):                                   # rigidizadores de la viga de borde
                for s in (1, -1):
                    k = c + u * t + v * s * (W - 0.68)
                    caja(malla, k - u * 0.02, k + u * 0.02, 0.12, z_de(t) - 1.27, z_de(t) - 1.27, 0.98, 5, ACERO, tapa=False)
    for t in juntas:                                               # pilas: cabecero y columnas
        z = z_de(t) - 1.34
        caja(malla, c + u * t - v * (W - 0.5), c + u * t + v * (W - 0.5), 1.05, z - 0.95, z - 0.95, 0.95, 4, HORMI)
        malla.cara([pt(t - 0.52, W - 0.5, z - 0.95), pt(t + 0.52, W - 0.5, z - 0.95), pt(t + 0.52, -W + 0.5, z - 0.95), pt(t - 0.52, -W + 0.5, z - 0.95)],
                   pieza, DET, (0.5, 0.49, 0.46))
        for w in np.linspace(-(W - 1.6), W - 1.6, 6):
            k = c + u * t + v * w
            pie = float(alt_s(*k)) - 0.6
            n_l = 10 if nivel == 0 else 6
            an = np.linspace(0, 2 * math.pi, n_l + 1)
            for i in range(n_l):
                a, b = [(k[0] + 0.42 * math.cos(x), k[1] + 0.42 * math.sin(x)) for x in (an[i], an[i + 1])]
                malla.cara([(a[0], a[1], pie), (b[0], b[1], pie), (b[0], b[1], z - 0.9), (a[0], a[1], z - 0.9)], pieza, DET, HORMI)
    for t, s in ((t0 + 0.35, 1), (t1 - 0.35, -1)):                 # estribos
        caja(malla, c + u * t - v * (W - 0.02), c + u * t + v * (W - 0.02), 0.7, z_de(t) - 4.2, z_de(t) - 4.2, 3.95, 4, HORMI)
    for s in (1, -1):                                              # tela metálica sobre el pretil
        g = np.linspace(t0, t1, 26)
        for i, (a, b) in enumerate(zip(g, g[1:])):
            za, zb = z_de(a) + 0.97, z_de(b) + 0.97
            w = s * (W - 0.175)
            malla.cara([pt(a, w, za), pt(b, w, zb), pt(b, w, zb + 1.25), pt(a, w, za + 1.25)], [(a, 0), (b, 0), (b, 1.25), (a, 1.25)], VAL)
            if nivel < 2:
                k = c + u * a + v * w
                caja(malla, k - u * 0.03, k + u * 0.03, 0.06, za, za, 1.3, 5, tapa=False)
                caja(malla, k, c + u * b + v * w, 0.05, za + 1.25, zb + 1.25, 0.05, 5, tapa=False)
    if nivel < 2:                                                  # doble línea amarilla, discontinuas y juntas
        def raya(a, b, w, ancho, casilla, color=(1, 1, 1), alza=0.012):
            q = [pt(a, w - ancho / 2, z_de(a) + alza), pt(b, w - ancho / 2, z_de(b) + alza), pt(b, w + ancho / 2, z_de(b) + alza), pt(a, w + ancho / 2, z_de(a) + alza)]
            malla.cara(q, uv_casilla(casilla, [(0, 0), (1, 0), (1, 1), (0, 1)]), DET, color)
        for a in np.arange(t0 + 6, t1 - 6, 3.0):
            for w in (-0.13, 0.13):
                raya(a, a + 3.0, w, 0.11, 1)
        for a in np.arange(t0 + 6, t1 - 8, 9.0):
            for w in (-3.45, 3.45, -6.9, 6.9):
                raya(a, a + 3.0, w, 0.11, 0)
        for t in juntas:
            for w in np.arange(-wr, wr - 0.1, wr / 4):
                q = [pt(t - 0.07, w, z_de(t) + 0.008), pt(t + 0.07, w, z_de(t) + 0.008), pt(t + 0.07, w + wr / 4, z_de(t) + 0.008), pt(t - 0.07, w + wr / 4, z_de(t) + 0.008)]
                malla.cara(q, uv_casilla(7, [(0, 0), (1, 0), (1, 1), (0, 1)]), DET, (0.7, 0.7, 0.7))


def construir(nivel):
    base = Malla()
    terreno(nivel, base)
    puente(nivel, base)
    paso_92(nivel, base)
    tris = [(c[0]) for v in base.celdas.values() for c in v if len(c[0]) == 3]
    det = Malla()
    if nivel < 2:
        verts = [p for t in tris for p in t]
        bvh = BVHTree.FromPolygons(verts, [(i, i + 1, i + 2) for i in range(0, len(verts), 3)])
        detalles(nivel, det, bvh)
    return base, det


inst = {"mallas": {}, "instancias": {}}
resumen = {}
niveles = [construir(n) for n in (0, 1, 2)]
for n, (base, det) in enumerate(niveles):
    resumen[f"lod{n}"] = {"terreno": base.triangulos(), "detalle": det.triangulos()}
    print("lod", n, resumen[f"lod{n}"], flush=True)

for parte, pref in ((0, "suelo"), (1, "detalle")):
    claves = sorted(set().union(*[set(nv[parte].celdas) for nv in niveles]))
    for k in claves:
        nombre = f"{pref}_{k[0]}_{k[1]}"
        centro = (-L + 200 * k[0] + 100, -L + 200 * k[1] + 100, 0.0)
        lods = 0
        for n in range(3):
            caras = niveles[n][parte].celdas.get(k)
            if not caras:
                break
            ob = objeto(nombre + ("" if n == 0 else f"_lod{n}"), caras, centro)
            exportar(ob, SAL / f"{nombre}{'' if n == 0 else f'_lod{n}'}.glb")
            if n:
                ob.hide_render = True
            lods += 1
        if not lods:
            continue
        inst["mallas"][nombre] = {"lods": lods, "colision": "compleja" if pref == "suelo" else "ninguna",
                                  "sombra": True, "distancia_max": 0 if pref == "suelo" else 600}
        inst["instancias"][nombre] = [[centro[0], centro[1], 0.0, 0, 1]]

# rocas de la escollera: tres bloques irregulares instanciados
for v in range(3):
    nombre = f"roca_{v}"
    g = np.random.default_rng(50 + v)
    base = {}
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                if (x, y, z) == (0, 0, 0):
                    continue
                q = np.array([x, y, z], float)
                q *= (0.55 + 0.45 / np.linalg.norm(q))
                base[(x, y, z)] = q * [0.95, 0.75, 0.55] * g.uniform(0.78, 1.2) + g.uniform(-0.08, 0.08, 3)
    for n in range(2):
        caras = []
        for eje in range(3):
            for s in (-1, 1):
                a1, a2 = [i for i in range(3) if i != eje]
                pasos = [(-1, 0), (0, 1)] if n == 0 else [(-1, 1)]
                for i0, i1 in pasos:
                    for j0, j1 in pasos:
                        pts = []
                        for i, j in ((i0, j0), (i1, j0), (i1, j1), (i0, j1)):
                            q = [0, 0, 0]
                            q[eje], q[a1], q[a2] = s, i, j
                            pts.append(tuple(float(t) for t in base[tuple(q)]))
                        d = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))
                        if d[eje] * s < 0:
                            pts = pts[::-1]
                        uv = [((p[a1] + v * 1.3) / 4 * 1.6, (p[a2] + eje) / 4 * 1.6) for p in pts]
                        tono = float(g.uniform(0.7, 0.95))
                        caras.append((pts, uv, ROC, [(tono, tono * 0.98, tono * 0.93)] * 4))
        ob = objeto(nombre + ("" if n == 0 else "_lod1"), caras)
        exportar(ob, SAL / f"{nombre}{'' if n == 0 else '_lod1'}.glb")
        ob.hide_render = True
        ob.hide_viewport = True
    inst["mallas"][nombre] = {"lods": 2, "colision": "ninguna", "sombra": True, "distancia_max": 800}
    inst["instancias"][nombre] = []
for x, y, z, ang, esc, v in D["rocas"]:
    inst["instancias"][f"roca_{int(v)}"].append([round(float(x), 2), round(float(y), 2), round(float(z) + 0.1, 2),
                                                 round(float(ang), 1), round(float(esc), 2)])

# barandilla de hierro del paseo: tramo de 2,4 m con barrotes, instanciado sobre el murete
def tramo_baranda(n):
    caras = []

    def barra(c, e, ran=DET, col=(1, 1, 1)):
        (cx, cy, cz), (ex, ey, ez) = c, e
        v = lambda a, b, d: (cx + a * ex, cy + b * ey, cz + d * ez)
        uv = uv_casilla(7, [(0, 0), (1, 0), (1, 1), (0, 1)])
        for q in ([(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)], [(1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)],
                  [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], [(-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)],
                  [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]):
            caras.append(([v(*k) for k in q], uv, ran, [col] * 4))

    if n < 2:
        barra((0, 0, 1.03), (1.2, 0.032, 0.022))
        barra((0, 0, 0.86), (1.2, 0.016, 0.016))
        barra((0, 0, 0.12), (1.2, 0.016, 0.016))
        for x in (-1.2, 1.2) if n == 0 else (-1.2,):
            barra((x, 0, 0.5), (0.03, 0.03, 0.54))
    if n == 0:
        for k in range(1, 18):
            barra((-1.2 + k * 2.4 / 18, 0, 0.49), (0.0095, 0.0095, 0.37))
    else:
        for s in (1, -1):
            q = [(-1.2 * s, 0.002 * s, 0), (1.2 * s, 0.002 * s, 0), (1.2 * s, 0.002 * s, 1.07), (-1.2 * s, 0.002 * s, 1.07)]
            caras.append((q, [(0, 0), (1, 0), (1, 1), (0, 1)], BAR, [(1, 1, 1)] * 4))
    return caras


for n in range(3):
    ob = objeto("baranda" + ("" if n == 0 else f"_lod{n}"), tramo_baranda(n))
    exportar(ob, SAL / f"baranda{'' if n == 0 else f'_lod{n}'}.glb")
    ob.hide_render = ob.hide_viewport = True
inst["mallas"]["baranda"] = {"lods": 3, "colision": "caja", "sombra": True, "distancia_max": 900}
inst["instancias"]["baranda"] = []
for q in lineas_baranda():
    zc = cota_baranda(q)
    for i in range(len(q) - 1):
        if con_pretil(i):
            continue
        m, d = (q[i] + q[i + 1]) / 2, q[i + 1] - q[i]
        inst["instancias"]["baranda"].append([round(float(m[0]), 3), round(float(m[1]), 3), round(float(zc[i] + zc[i + 1]) / 2 - 0.01, 3),
                                              round(math.degrees(math.atan2(d[1], d[0])), 2), 1])
print("tramos de barandilla", len(inst["instancias"]["baranda"]), flush=True)

# agua en z = 0 hasta más allá del horizonte (desde lo alto del puente se ve a 40 km), con celdas grandes a lo lejos
g = [190 * k for k in range(5)] + [1000, 1400, 2000, 3000, 4500, 7000, 11000, 18000, 32000, 60000, 120000]
g = [-v for v in g[:0:-1]] + g
caras = []
for i in range(len(g) - 1):
    for j in range(len(g) - 1):
        x0, x1, y0, y1 = g[i], g[i + 1], g[j], g[j + 1]
        pts = [(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)]
        caras.append((pts, [(p[0] / 24, p[1] / 24) for p in pts], AGU, [(1, 1, 1)] * 4))
ob = objeto("agua", caras)
exportar(ob, SAL / "agua.glb")
inst["mallas"]["agua"] = {"lods": 1, "colision": "ninguna", "sombra": False, "distancia_max": 0}
inst["instancias"]["agua"] = [[0, 0, 0, 0, 1]]

mat = {}
for r, tipo, rug in (("asfalto", "opaco", 0.9), ("hormigon", "opaco", 0.88), ("cesped", "opaco", 0.95), ("tierra", "opaco", 0.97),
                     ("roca", "opaco", 0.92), ("detalle", "opaco", 0.75), ("valla", "recortado", 0.5), ("agua", "agua", 0.08)):
    d = {"tipo": tipo, "color": f"tex/{r}.png" if r != "agua" else [0.035, 0.06, 0.065], "rugosidad": rug,
         "metal": 0.6 if r == "valla" else 0.0, "color_vertice": r != "agua"}
    if (SAL / "tex" / f"{r}_n.png").exists():
        d["normal"] = f"tex/{r}_n.png"
    mat[f"suelo_{r}"] = d
if not (SAL / "materiales.json").exists():       # los de foto se llevan aparte (tools/suelo_foto.py)
    (SAL / "materiales.json").write_text(json.dumps(mat, indent=1), encoding="utf-8")
(SAL / "instancias.json").write_text(json.dumps(inst), encoding="utf-8")
resumen["rocas"] = len(D["rocas"])
resumen["agua"] = len(caras) * 2
resumen["mallas"] = len(inst["mallas"])
(SAL / "_trabajo/resumen.json").write_text(json.dumps(resumen), encoding="utf-8")
print("RESUMEN", resumen)

# escena para las vistas de comprobación (rocas colocadas como copias enlazadas)
for o in bpy.data.objects:
    if o.name.startswith("roca_"):
        continue
for v in range(3):
    me = bpy.data.objects[f"roca_{v}"].data
    for k, (x, y, z, giro, esc) in enumerate(inst["instancias"][f"roca_{v}"]):
        o = bpy.data.objects.new(f"r{v}_{k}", me)
        o.location, o.scale = (x, y, z), (esc, esc, esc)
        o.rotation_euler.z = math.radians(giro)
        bpy.context.collection.objects.link(o)
for o in list(bpy.data.objects):
    if "_lod" in o.name:
        bpy.data.objects.remove(o)
for n in ("Cube", "Light", "Camera"):
    if n in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[n])
bpy.ops.wm.save_as_mainfile(filepath="D:/dev/verrazano-1980/renders/suelo.blend", compress=True)
