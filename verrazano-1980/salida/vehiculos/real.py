"""blender -b -P salida/vehiculos/real.py -- [modelo...]   (antes: python salida/vehiculos/real_atlas.py)

Convierte los modelos libres de real_modelos.py en piezas del juego: morro hacia +x, metros, ruedas en el suelo, derechas y con su buje anotado para que
giren, matrículas de Nueva York, y sin lo que nunca se ve (bajos, interior tapado). Escribe <modelo>.glb (con interior y cristal transparente), <modelo>_lod1.glb
(sin interior; Unreal lo reduce para los niveles lejanos), una vista en real/<modelo>.jpg y sus medidas en real/<modelo>_medidas.json.

Canales de textura: 0 atlas; en ruedas 1 = buje (x, z) y 2 = (1, 0); en matrículas 2 = (0, 1); en cristales 1 = (x atrás, x delante), 2 = (borde bajo, techo), 3 = (medio ancho, 0)."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from real_modelos import MODELOS  # noqa: E402

GIRO = {"+x": 0, "-x": 180, "+y": -90, "-y": 90}


class Sopa:
    """Triángulos sueltos: P posiciones, N normales por esquina, U textura, M material (índice en nombres)."""

    def __init__(self, P, N, U, M, nombres):
        self.P, self.N, self.U, self.M, self.nombres = P, N, U, M, nombres

    def quedarse(self, si):
        return Sopa(self.P[si], self.N[si], self.U[si], self.M[si], self.nombres)


def leer(ruta):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=ruta)
    P, N, U, M, nombres = [], [], [], [], []
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        me = o.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if not n:
            continue
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        W = np.array(o.matrix_world)
        co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        lv, ll = np.empty(n * 3, int), np.empty(n * 3, int)
        me.loop_triangles.foreach_get("vertices", lv)
        me.loop_triangles.foreach_get("loops", ll)
        cn = np.empty(len(me.loops) * 3)
        me.corner_normals.foreach_get("vector", cn)
        cn = cn.reshape(-1, 3) @ np.linalg.inv(W[:3, :3])
        cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-9)
        uv = np.zeros((len(me.loops), 2))
        if me.uv_layers:
            t = np.empty(len(me.loops) * 2)
            me.uv_layers[0].uv.foreach_get("vector", t)
            uv = t.reshape(-1, 2)
        mi = np.empty(n, int)
        me.loop_triangles.foreach_get("material_index", mi)
        mapa = []
        for s in o.material_slots:
            nom = s.material.name if s.material else "-"
            if nom not in nombres:
                nombres.append(nom)
            mapa.append(nombres.index(nom))
        if not mapa:
            if "-" not in nombres:
                nombres.append("-")
            mapa = [nombres.index("-")]
        p = co[lv].reshape(-1, 3, 3)
        if np.linalg.det(W[:3, :3]) < 0:                    # pieza en espejo: se le da la vuelta al triángulo
            p, ll = p[:, ::-1], ll.reshape(-1, 3)[:, ::-1].ravel()
        P.append(p)
        N.append(cn[ll].reshape(-1, 3, 3))
        U.append(uv[ll].reshape(-1, 3, 2))
        M.append(np.array(mapa)[np.minimum(mi, len(mapa) - 1)])
    return Sopa(np.concatenate(P), np.concatenate(N), np.concatenate(U), np.concatenate(M), nombres)


def componentes(P, tol=0.0008):
    """Número de pieza suelta de cada triángulo, soldando por posición."""
    k = np.round(P.reshape(-1, 3) / tol).astype(np.int64)
    k = k[:, 0] * 73856093 ^ k[:, 1] * 19349663 ^ k[:, 2] * 83492791
    _, v = np.unique(k, return_inverse=True)
    t = v.reshape(-1, 3)
    e = np.arange(v.max() + 1)
    while True:
        m = e[t].min(1)
        n = e.copy()
        for i in range(3):
            np.minimum.at(n, t[:, i], m)
        n = n[n]
        if (n == e).all():
            break
        e = n
    return np.unique(e[t[:, 0]], return_inverse=True)[1]


def ruedas(s, L):
    """Cuatro ruedas: (triángulos, buje x, centro y, buje z, radio, semiancho). Las busca por su forma: redondas de perfil y tocando el suelo."""
    c = componentes(s.P)
    n = c.max() + 1
    lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
    for i in range(3):
        np.minimum.at(lo, c, s.P[:, i])
        np.maximum.at(hi, c, s.P[:, i])
    ext, cen = hi - lo, (hi + lo) / 2
    suelo = lo[:, 2][(ext[:, 2] > 0.4) & (ext[:, 2] < 1.1) & (np.abs(ext[:, 0] / np.maximum(ext[:, 2], 1e-6) - 1) < 0.3)]
    if not len(suelo):
        return c, []
    base = np.percentile(suelo, 5)
    cand = [i for i in range(n) if 0.42 < ext[i, 2] < 1.1 and abs(ext[i, 0] / ext[i, 2] - 1) < 0.3 and ext[i, 1] < 0.62 and lo[i, 2] < base + 0.07]
    grupos = {}
    for i in cand:
        k = (cen[i, 0] > 0, cen[i, 1] > np.median(cen[cand, 1]))
        grupos.setdefault(k, []).append(i)
    out = []
    for k, g in grupos.items():
        r = max(ext[i, 2] for i in g) / 2
        gordas = [i for i in g if ext[i, 2] > r * 1.8]
        hx, hz = np.mean([cen[i, 0] for i in gordas]), np.mean([cen[i, 2] for i in gordas])
        y0, y1 = min(lo[i, 1] for i in gordas), max(hi[i, 1] for i in gordas)
        d = np.zeros(n)
        for i in range(3):
            np.maximum.at(d, c, np.hypot(s.P[:, i, 0] - hx, s.P[:, i, 2] - hz))
        dentro = (d < r * 1.05) & (lo[:, 1] > y0 - 0.09) & (hi[:, 1] < y1 + 0.09)
        out.append((dentro[c], hx, (y0 + y1) / 2, hz, r, (y1 - y0) / 2, gordas))
    return c, out


def cara(s):
    g = np.cross(s.P[:, 1] - s.P[:, 0], s.P[:, 2] - s.P[:, 0])
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)


def esfera(n=56):
    i = np.arange(n) + 0.5
    z = i / n
    a = math.pi * (1 + 5 ** 0.5) * i
    r = np.sqrt(1 - z * z)
    d = np.column_stack([r * np.cos(a), r * np.sin(a), z])
    b = np.arange(28) * 2 * math.pi / 28
    return np.vstack([d, np.column_stack([np.cos(b), np.sin(b), np.full(28, 0.03)]), np.column_stack([np.cos(b + 0.1), np.sin(b + 0.1), np.full(28, 0.14)])])


def visibles(s, tapa, prueba, voltear=False):
    """Triángulos de `prueba` que se ven desde fuera del coche (desde el suelo hacia arriba), con `tapa` de obstáculo."""
    arbol = BVHTree.FromPolygons(s.P[tapa].reshape(-1, 3).tolist(), np.arange(tapa.sum() * 3).reshape(-1, 3).tolist())
    D = esfera()
    dirs = [Vector(d) for d in D]
    g = np.cross(s.P[:, 1] - s.P[:, 0], s.P[:, 2] - s.P[:, 0])
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
    vale = np.ones(len(s.P), bool)
    reves = np.zeros(len(s.P), bool)
    W = np.array([[1 / 3, 1 / 3, 1 / 3], [0.7, 0.15, 0.15], [0.15, 0.7, 0.15], [0.15, 0.15, 0.7]])
    def ve(i, n):
        fren = np.flatnonzero(D @ n > 0.03)
        fren = fren[np.argsort(-(D[fren] @ n))]
        pts = W @ s.P[i] + n * 0.0015
        return any(arbol.ray_cast(Vector(p), dirs[k], 12.0)[0] is None for p in pts for k in fren)

    for i in np.flatnonzero(prueba):
        vale[i] = ve(i, g[i])
        if not vale[i] and voltear and ve(i, -g[i]):       # el original se dibuja por las dos caras: la que da fuera es la de atrás
            vale[i] = reves[i] = True
    return (vale, reves) if voltear else vale


def dar_vuelta(s, si):
    s.P[si], s.U[si] = s.P[si][:, ::-1].copy(), s.U[si][:, ::-1].copy()
    s.N[si] = -s.N[si][:, ::-1]


def malla(nombre, partes):
    """partes: [(material, P, N, U0, U1, U2, U3)] -> objeto de Blender con las normales originales."""
    P = np.concatenate([p[1] for p in partes])
    N = np.concatenate([p[2] for p in partes])
    k = np.round(P.reshape(-1, 3) / 0.0002).astype(np.int64)
    _, pri, v = np.unique(k, axis=0, return_index=True, return_inverse=True)
    v = v.ravel()
    t = v.reshape(-1, 3)
    bien = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(P.reshape(-1, 3)[pri].tolist(), [], t[bien].tolist())
    mats = []
    mi = []
    for m, p, *_ in partes:
        if m not in mats:
            mats.append(m)
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        mi.append(np.full(len(p), mats.index(m)))
    me.polygons.foreach_set("material_index", np.concatenate(mi)[bien])
    for i, n in enumerate(("UVMap", "Datos0", "Datos1", "Datos2")):
        u = np.concatenate([p[3 + i] for p in partes])[bien].reshape(-1, 2).copy()
        u[:, 1] = 1 - u[:, 1]                              # el exportador de glTF da la vuelta a la v
        me.uv_layers.new(name=n).uv.foreach_set("vector", u.ravel())
    if len(me.polygons) != int(bien.sum()):
        raise SystemExit(f"{nombre}: se han perdido triángulos")
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set(N[bien].reshape(-1, 3).tolist())
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def exportar(o, fichero):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(fichero), export_format="GLB", use_selection=True, export_yup=True, export_image_format="NONE", export_materials="EXPORT",
                              export_normals=True, export_texcoords=True, export_apply=False)


def hacer(nombre):
    conf, info = MODELOS[nombre], json.loads((AQUI / "real" / f"{nombre}.json").read_text(encoding="utf-8"))
    mats = info["materiales"]
    s = leer(info["glb"])
    clase = np.array([mats.get(n, {}).get("clase", "x") for n in s.nombres])[s.M]
    s, clase = s.quedarse(clase != "x"), clase[clase != "x"]
    if conf.get("solo"):                                   # el fichero trae más de un coche
        si = conf["solo"](s.P.mean(1))
        s, clase = s.quedarse(si), clase[si]
    a = math.radians(GIRO[conf["frente"]])
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    s.P, s.N = s.P @ R.T, s.N @ R.T
    pts = s.P[np.isin(clase, list("pPdz"))].reshape(-1, 3)
    if "largo" in conf:
        esc = conf["largo"] / (np.percentile(pts[:, 0], 99.98) - np.percentile(pts[:, 0], 0.02))
    else:
        esc = conf["esc"]
    s.P = s.P * esc
    pts = pts * esc
    s.P -= [(pts[:, 0].min() + pts[:, 0].max()) / 2, (pts[:, 1].min() + pts[:, 1].max()) / 2, 0]
    comp, R4 = ruedas(s, 0)
    if len(R4) != 4:
        print("AVISO", nombre, "ruedas encontradas:", len(R4))
    # derechas: si el modelo trae las de delante giradas, se devuelven a su sitio
    es_rueda = np.zeros(len(s.P), bool)
    buje = np.zeros((len(s.P), 2))
    giros = []
    for dentro, hx, yc, hz, r, w, gordas in R4:
        q = s.P[np.isin(comp, gordas)].reshape(-1, 3)
        c0 = (q.min(0) + q.max(0)) / 2
        e, v = np.linalg.eigh(np.cov((q - c0).T))
        eje = v[:, 0] if v[1, 0] > 0 else -v[:, 0]
        th = math.atan2(eje[0], eje[1])
        giros.append(round(math.degrees(th), 1))
        if 0.02 < abs(th) < 0.9:
            c, z = math.cos(th), math.sin(th)
            G = np.array([[c, -z, 0], [z, c, 0], [0, 0, 1]])
            s.P[dentro] = (s.P[dentro] - c0) @ G.T + c0
            s.N[dentro] = s.N[dentro] @ G.T
        q = s.P[np.isin(comp, gordas)].reshape(-1, 3)
        hx, hz = (q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 2].min() + q[:, 2].max()) / 2
        es_rueda |= dentro
        buje[dentro] = hx, hz
    z0 = min(s.P[np.isin(comp, x[6])][..., 2].min() for x in R4) if R4 else s.P[..., 2].min()
    yc = np.mean([x[2] for x in R4]) if len(R4) == 4 else 0.0
    s.P -= [0, yc, z0]
    buje[es_rueda, 1] -= z0
    # la cara de dentro de las ruedas no se ve nunca, salvo que la llanta venga del revés
    g = cara(s)
    lado_r = np.sign(s.P[..., 1].mean(1))
    dentro_r = es_rueda & (g[:, 1] * lado_r < -0.45)
    if es_rueda.any():
        arbol = BVHTree.FromPolygons(s.P[es_rueda].reshape(-1, 3).tolist(), np.arange(es_rueda.sum() * 3).reshape(-1, 3).tolist())
        libre = np.array([arbol.ray_cast(Vector(s.P[i].mean(0) + [0, lado_r[i] * 0.002, 0]), Vector((0, lado_r[i], 0)), 1.0)[0] is None if dentro_r[i] else False for i in range(len(s.P))])
        dar_vuelta(s, libre)
        dentro_r &= ~libre
    vidrio, interior, placa = clase == "v", clase == "i", clase == "m"
    con_interior = interior.any() or conf.get("interior", False)
    fuera, reves = visibles(s, ~placa & (~vidrio if con_interior else np.ones(len(clase), bool)), ~es_rueda & ~placa & ~vidrio, True)
    dar_vuelta(s, reves)
    g = cara(s)
    ok = fuera & ~dentro_r & ~placa
    ok1 = ok & ~interior
    if con_interior:                                       # de lejos el cristal es opaco: también sobra lo que solo se ve a través de él
        ok1 &= visibles(s, ~placa & ~interior, ok & ~interior & ~es_rueda & ~vidrio)
    # textura en el atlas
    U = np.zeros_like(s.U)
    for i, n in enumerate(s.nombres):
        m = mats.get(n)
        si = s.M == i
        if not m or "s" not in m or not si.any():
            continue
        u = s.U[si].copy()
        u[..., 1] = 1 - u[..., 1]                          # Blender ya le había dado la vuelta: aquí v crece hacia abajo, como en la imagen
        if m.get("liso"):
            u[:] = 0.5
        else:
            nx, ny = m["repite"] or (1, 1)
            u -= np.floor(u.min(1, keepdims=True) + 1e-4)
            u = np.clip(u / [nx, ny], 0, 1)
        U[si] = [m["u"], m["v"]] + u * m["s"]
    if conf.get("policia"):                                # azul claro con capó, techo y maletero blancos
        cen = s.P.mean(1)
        alto = s.P[clase == "z"][..., 2].max()
        blanco = (g[:, 2] > 0.55) | (cen[:, 2] > alto - 0.46)
        for k, si in (("#azul", (clase == "z") & ~blanco), ("#blanco", (clase == "z") & blanco)):
            U[si] = [mats[k]["u"] + mats[k]["s"] / 2, mats[k]["v"] + mats[k]["s"] / 2]
    # cristales: el hueco del habitáculo, para el interior fingido de lejos
    cero = np.zeros_like(U)
    q = s.P[vidrio].reshape(-1, 3) if vidrio.any() else None
    if q is not None and len(q):
        cab = (q[:, 0].min(), q[:, 0].max(), np.percentile(q[:, 2], 8), q[:, 2].max() + 0.03, np.abs(q[:, 1]).max())
    else:
        cab = (0, 0, 0, 0, 0)
    pint = "veh_" + nombre.split("_", 1)[1]

    def partes(si, cristal):
        out = []
        c = si & ~vidrio
        U1, U2 = cero.copy(), cero.copy()
        U1[es_rueda] = buje[es_rueda][:, None]
        U2[es_rueda] = [1, 0]
        out.append((pint, s.P[c], s.N[c], U[c], U1[c], U2[c], cero[c]))
        for f in placas:
            out.append((pint, *f))
        c = vidrio
        if c.any():
            t = np.ones((int(c.sum()), 3, 1))
            out.append((cristal, s.P[c], s.N[c], U[c], t * [cab[0], cab[1]], t * [cab[2], cab[3]], t * [cab[4], 0.0]))
        return out

    # matrículas
    placas = []
    sitios = []
    for sg in (1, -1):
        si = placa & (np.sign(s.P[..., 0].mean(1)) == sg)
        if si.any():
            q = s.P[si].reshape(-1, 3)
            c = (q.min(0) + q.max(0)) / 2
            print("   placa original", nombre, "delante" if sg > 0 else "detrás", "centro", c.round(2), "mide", np.ptp(q, 0).round(2), "normal", g[si][:4].round(2).tolist())
            if sg in dict(conf.get("placas", [])):
                continue
            inc = max(-0.2, min(0.2, math.atan2(np.ptp(q[:, 0]) * (1 if q[q[:, 2] > c[2], 0].mean() * sg < c[0] * sg else -1), max(np.ptp(q[:, 2]), 0.05))))
            sitios.append((np.array([(q[:, 0].max() if sg > 0 else q[:, 0].min()), c[1], c[2]]), np.array([sg * math.cos(inc), 0, math.sin(inc)]), sg))
    arbol = BVHTree.FromPolygons(s.P[ok].reshape(-1, 3).tolist(), np.arange(ok.sum() * 3).reshape(-1, 3).tolist())
    for sg, z in conf.get("placas", []):                   # se apoya en lo que haya a esa altura en el morro o en la cola
        toca = [arbol.ray_cast(Vector((sg * 5, y, z + dz)), Vector((-sg, 0, 0)))[0] for y in (-0.12, 0.0, 0.12) for dz in (-0.06, 0.06)]
        if None in toca:
            raise SystemExit(f"{nombre}: no hay dónde poner la matrícula a {z} m")
        abajo, arriba = (max(sg * p[0] for p in toca[i::2]) for i in (0, 1))
        inc = math.atan2(abajo - arriba, 0.12)
        sitios.append((np.array([sg * (abajo + arriba) / 2, 0, z]), np.array([sg * math.cos(inc), 0, math.sin(inc)]), sg))
    for c, n, sg in sitios:
        lado = np.array([0, float(sg), 0])                 # la derecha de quien la lee
        alto = np.cross(n, lado)
        c = c + n * 0.006
        e = [c - lado * 0.1525 - alto * 0.076, c + lado * 0.1525 - alto * 0.076, c + lado * 0.1525 + alto * 0.076, c - lado * 0.1525 + alto * 0.076]
        w = [(0, 1), (1, 1), (1, 0), (0, 0)]
        ix = [(0, 1, 2), (0, 2, 3)]
        pp = np.array([[e[j] for j in t] for t in ix])
        if np.cross(pp[0, 1] - pp[0, 0], pp[0, 2] - pp[0, 0]) @ n < 0:
            raise SystemExit(nombre + ": matrícula del revés")
        placas.append((pp, np.tile(n, (2, 3, 1)), np.array([[w[j] for j in t] for t in ix], float), np.zeros((2, 3, 2)), np.zeros((2, 3, 2)) + [0, 1], np.zeros((2, 3, 2))))
    if conf.get("policia"):
        m = mats["#letras"]
        for clave, eje, cx, cz, an, al, sg in (("puerta", "y", 0.42, 0.66, 0.92, 0.23, 1), ("puerta", "y", 0.42, 0.66, 0.92, 0.23, -1), ("escudo", "y", -0.52, 0.66, 0.46, 0.23, 1),
                                               ("escudo", "y", -0.52, 0.66, 0.46, 0.23, -1), ("capo", "z", 1.62, 0, 0.92, 0.23, 1), ("capo", "z", -2.05, 0, 0.92, 0.23, -1)):
            f0, f1, c0, c1 = {"puerta": (0.0, 0.25, 0, 1), "escudo": (0.25, 0.5, 0, 0.5), "capo": (0.5, 0.75, 0, 1)}[clave]
            nx, nz = 10, 3
            P9, N9 = np.zeros((nz + 1, nx + 1, 3)), np.zeros((nz + 1, nx + 1, 3))
            for a in range(nz + 1):
                for b in range(nx + 1):
                    u, v = (b / nx - 0.5) * an, (0.5 - a / nz) * al
                    if eje == "y":                         # se lee desde fuera: en el costado izquierdo (+y) el texto corre hacia atrás
                        o, d = Vector((cx - sg * u, sg * 3, cz + v)), Vector((0, -sg, 0))
                    else:                                  # tumbado; se lee desde delante en el capó y desde detrás en el maletero
                        o, d = Vector((cx - sg * v, sg * u, 3)), Vector((0, 0, -1))
                    p, q, *_ = arbol.ray_cast(o, d)
                    if p is None:
                        raise SystemExit(f"{nombre}: el rótulo {clave} cae fuera de la chapa")
                    q = q if q.dot(d) < 0 else -q
                    P9[a, b], N9[a, b] = p + q * 0.004, q
            tri = [t for a in range(nz) for b in range(nx) for t in (((a, b), (a + 1, b), (a + 1, b + 1)), ((a, b), (a + 1, b + 1), (a, b + 1)))]
            pp, nn = np.array([[P9[i] for i in t] for t in tri]), np.array([[N9[i] for i in t] for t in tri])
            uu = np.array([[(c0 + (c1 - c0) * i[1] / nx, f0 + (f1 - f0) * i[0] / nz) for i in t] for t in tri]) * m["s"] + [m["u"], m["v"]]
            mal = np.einsum("ij,ij->i", np.cross(pp[:, 1] - pp[:, 0], pp[:, 2] - pp[:, 0]), nn.mean(1)) < 0
            if mal.mean() > 0.5:
                pp, nn, uu = pp[:, ::-1], nn[:, ::-1], uu[:, ::-1]
            placas.append((pp, nn, uu, np.zeros_like(uu), np.zeros_like(uu), np.zeros_like(uu)))
    o0 = malla(nombre, partes(ok, "veh_cristal" if con_interior else "veh_vidrio"))
    o1 = malla(nombre + "_lod1", partes(ok1, "veh_vidrio"))
    exportar(o0, AQUI / f"{nombre}.glb")
    exportar(o1, AQUI / f"{nombre}_lod1.glb")
    q = s.P[ok].reshape(-1, 3)
    med = {"largo": round(float(np.ptp(q[:, 0])), 3), "ancho": round(float(np.percentile(np.abs(q[:, 1]), 97) * 2), 3), "alto": round(float(np.percentile(q[:, 2], 99.9)), 3),
           "tris": [len(o0.data.polygons), len(o1.data.polygons)], "original": len(s.P), "ruedas": [[round(float(v), 3) for v in x[1:6]] for x in R4],
           "giradas": giros, "cab": [round(float(v), 2) for v in cab], "placas": len(placas), "interior": bool(con_interior)}
    (AQUI / "real" / f"{nombre}_medidas.json").write_text(json.dumps(med, indent=1), encoding="utf-8")
    print("COCHE", nombre, json.dumps(med), flush=True)
    vista(nombre, o0, o1, cab)


def vista(nombre, o0, o1, cab):
    sc = bpy.context.scene
    for o in list(sc.objects):
        if o not in (o0, o1):
            bpy.data.objects.remove(o)
    pint = "veh_" + nombre.split("_", 1)[1]
    tono = {True: (0.075, 0.14, 0.22), False: (1, 1, 1)}[MODELOS[nombre]["tono"]]
    m = bpy.data.materials[pint]
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tx = {}
    for k in ("", "_n", "_r"):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(AQUI / "tex" / f"{nombre}{k}.png"), check_existing=True)
        if k:
            t.image.colorspace_settings.name = "Non-Color"
        else:
            t.image.alpha_mode = "CHANNEL_PACKED"
        tx[k] = t
    x = nt.nodes.new("ShaderNodeMix")
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs[7].default_value = (*[1.35 * v for v in tono], 1)
    nt.links.new(tx[""].outputs["Color"], x.inputs[6])
    nt.links.new(tx[""].outputs["Alpha"], x.inputs[0])
    nt.links.new(x.outputs[2], b.inputs["Base Color"])
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tx["_r"].outputs["Color"], sp.inputs[0])
    nt.links.new(sp.outputs[0], b.inputs["Roughness"])
    nt.links.new(sp.outputs[1], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tx["_n"].outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    for n, alfa in (("veh_cristal", 0.25), ("veh_vidrio", 1.0)):
        v = bpy.data.materials.get(n)
        if v:
            v.use_nodes = True
            b = v.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (0.02, 0.025, 0.027, 1)
            b.inputs["Roughness"].default_value = 0.03
            b.inputs["Alpha"].default_value = alfa
            v.surface_render_method = "BLENDED" if alfa < 1 else "DITHERED"
    o1.location = (0, 2.9, 0)
    bpy.ops.mesh.primitive_plane_add(size=60)
    s = bpy.data.materials.new("s")
    s.use_nodes = True
    s.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.12, 0.12, 1)
    bpy.context.object.data.materials.append(s)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    e = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(str(AQUI.parent.parent / "datos" / "unreal" / "calle.hdr"), check_existing=True)
    w.node_tree.links.new(e.outputs["Color"], w.node_tree.nodes["Background"].inputs["Color"])
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.1
    sun = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sun.data.energy, sun.rotation_euler = 2.0, (0.8, 0.3, 0.4)
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.lens = 40
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples = 16
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.render.image_settings.file_format = "JPEG"
    sc.view_settings.view_transform = "AgX"
    for i, (az, d) in enumerate(((-38, 7.2), (142, 7.2))):
        o1.location = (0, 2.9 if i == 0 else -2.9, 0)
        a = math.radians(az)
        cam.location = (d * math.cos(a), d * math.sin(a), 1.65)
        cam.rotation_euler = (Vector((0, 0.9 if i == 0 else -0.9, 0.55)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(AQUI / "real" / f"{nombre}_{i}.jpg")
        bpy.ops.render.render(write_still=True)


for n in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or MODELOS:
    hacer(n)
