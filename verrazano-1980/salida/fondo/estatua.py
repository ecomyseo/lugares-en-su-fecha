"""La estatua de la Libertad, su pedestal y el fuerte Wood -> fondo_estatua(.glb, _lod1, _lod2), tex/estatua.png y estatua.json.
    blender -b -t 3 -P salida/fondo/estatua.py
Parte de «Statue Of Liberty Low Poly» de e-sfera (CC BY, ver CREDITOS.md): se escala a las medidas reales (93 m del suelo a la punta
de la antorcha, 46 m de los pies a la punta), se reduce y se le pone la llama de cristal ámbar de 1916 (la dorada es de 1986)."""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, "D:/dev/verrazano-1980/tools")
AQUI = Path(__file__).resolve().parent
FUENTE = "D:/dev/verrazano-1980_dl/objaverse/glb/e899267a0951468aaa868e5daf22c290.glb"
PIES = 0.476          # fracción de la altura del modelo a la que están los pies de la estatua
FUERTE = 0.105        # hasta aquí, el fuerte en estrella
RUMBO = 140.0         # la estatua mira al sureste
# posición real 40.689247 N, 74.044502 O, en metros locales (tools/geo.py)
X, Y = -985.4, 8680.5

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=FUENTE)
mallas = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in mallas:
    M = o.matrix_world.copy()
    o.parent = None
    o.data.transform(M)
    o.matrix_world = Matrix.Identity(4)


def imagen_de(mat):
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].is_linked:
            origen = n.inputs["Base Color"].links[0].from_node
            if origen.type == "TEX_IMAGE":
                return origen.image
            return tuple(n.inputs["Base Color"].default_value[:3])
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return tuple(n.inputs["Base Color"].default_value[:3])
    return (0.3, 0.3, 0.3)


# ---- atlas: una casilla por material
mats = []
for o in mallas:
    for s in o.material_slots:
        if s.material not in mats:
            mats.append(s.material)
LISOS = [(166, 156, 138), (128, 118, 104), (92, 100, 56)]     # granito, granito en sombra y hierba
lado = math.ceil(math.sqrt(len(mats) + len(LISOS)))
TAM = 1024
casilla = TAM // lado
atlas = np.ones((TAM, TAM, 4), np.float32)
for k, m in enumerate(mats):
    cx, cy = k % lado, k // lado
    im = imagen_de(m)
    if isinstance(im, tuple):
        atlas[cy * casilla:(cy + 1) * casilla, cx * casilla:(cx + 1) * casilla, :3] = np.array(im) ** (1 / 2.2)
    else:
        c = im.copy()
        c.scale(casilla, casilla)
        a = np.array(c.pixels[:], np.float32).reshape(casilla, casilla, 4)
        atlas[cy * casilla:(cy + 1) * casilla, cx * casilla:(cx + 1) * casilla] = a
for k, c in enumerate(LISOS, len(mats)):
    cx, cy = k % lado, k // lado
    grano = np.random.default_rng(k).normal(1.0, 0.07, (casilla, casilla, 1)).astype(np.float32)
    atlas[cy * casilla:(cy + 1) * casilla, cx * casilla:(cx + 1) * casilla, :3] = np.clip(np.array(c, np.float32) / 255 * grano, 0, 1)
r, g, b = atlas[..., 0], atlas[..., 1], atlas[..., 2]
oro = (r > 0.55) & (g > 0.4) & (b < 0.5) & (r - b > 0.22)
atlas[..., :3][oro] = atlas[..., :3][oro] * np.array([0.72, 0.62, 0.55], np.float32)
atlas[..., 3] = 1
img = bpy.data.images.new("estatua", TAM, TAM, alpha=True)
img.pixels.foreach_set(atlas.ravel())
(AQUI / "tex").mkdir(exist_ok=True)
img.filepath_raw = str(AQUI / "tex/estatua.png")
img.file_format = "PNG"
img.save()
for o in mallas:
    uv = o.data.uv_layers.active or o.data.uv_layers.new()
    for p in o.data.polygons:
        k = mats.index(o.material_slots[p.material_index].material)
        cx, cy = k % lado, k // lado
        us = [uv.data[i].uv.copy() for i in p.loop_indices]
        du, dv = math.floor(min(u.x for u in us) + 1e-4), math.floor(min(u.y for u in us) + 1e-4)
        for i, u in zip(p.loop_indices, us):
            uv.data[i].uv = ((cx + min(max(u.x - du, 0.004), 0.996)) / lado, (cy + min(max(u.y - dv, 0.004), 0.996)) / lado)

mat = bpy.data.materials.new("estatua")
mat.use_nodes = True
t = mat.node_tree.nodes.new("ShaderNodeTexImage")
t.image = img
mat.node_tree.links.new(t.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
for o in mallas:
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.material_index = 0

bpy.ops.object.select_all(action="DESELECT")
for o in mallas:
    o.select_set(True)
bpy.context.view_layer.objects.active = mallas[0]
if len(mallas) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
me = obj.data

# ---- medidas reales
co = np.array([v.co for v in me.vertices])
z0, z1 = co[:, 2].min(), co[:, 2].max()
h = z1 - z0
esc = 46.0 / ((1 - PIES) * h)                       # metros por unidad en la estatua
zpies = z0 + PIES * h
alto = co[:, 2] > zpies - 0.06 * h
centro = (co[alto & (co[:, 2] < zpies)][:, :2].max(0) + co[alto & (co[:, 2] < zpies)][:, :2].min(0)) / 2
ang = math.radians(180 - RUMBO)                     # el frente del modelo mira a -Y (rumbo 180)
R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
for v in me.vertices:
    x, y, z = v.co
    p = np.array([x, y]) - centro
    f = (z - z0) / h
    k = esc * (1.35 if f < FUERTE else 1.0)
    zz = (z - z0) / (PIES * h) * 47.0 if z < zpies else 47.0 + (z - zpies) * esc
    q = R @ (p * k)
    v.co = (q[0], q[1], zz)
me.update()
# del modelo se queda solo la figura: el fuerte y el pedestal del original son un bloque liso y se hacen aquí
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 46.6], context="VERTS")
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02)
bmesh.ops.triangulate(bm, faces=bm.faces)
bm.to_mesh(me)
bm.free()
print("triángulos de la figura", len(me.polygons))


def base():
    """Fort Wood (estrella de once puntas), terraplén y pedestal escalonado de granito hasta los 47 m."""
    V, F, U = [], [], []

    def cara(pts, liso):
        k = len(mats) + liso
        cx, cy = k % lado, k // lado
        n = len(V)
        V.extend(pts)
        F.append(list(range(n, n + len(pts))))
        U.append([((cx + 0.2 + 0.6 * (i in (1, 2))) / lado, (cy + 0.2 + 0.6 * (i >= 2)) / lado) for i in range(len(pts))])

    def tronco(n, r0, r1, z0, z1, liso, giro, tapa=None):
        a = [giro + 2 * math.pi * i / n for i in range(n + 1)]
        q = lambda r, i, z: (r[i % len(r)] * math.cos(a[i]), r[i % len(r)] * math.sin(a[i]), z)
        for i in range(n):
            cara([q(r0, i, z0), q(r0, i + 1, z0), q(r1, i + 1, z1), q(r1, i, z1)], liso)
            if tapa is not None:
                cara([(0, 0, z1), q(r1, i, z1), q(r1, i + 1, z1)], tapa)

    giro = math.radians(90 - RUMBO)
    tronco(22, [47, 30], [45.5, 29], 0, 8, 1, giro, tapa=2)                       # estrella del fuerte
    cuadro = giro + math.pi / 4
    for r0, r1, z0, z1, liso in ((19.5, 19, 8, 14, 0), (15.5, 14.6, 14, 17, 1), (13.0, 11.6, 17, 33, 0), (13.4, 13.4, 33, 34.6, 1),
                                 (10.6, 10.0, 34.6, 42, 0), (11.6, 11.6, 42, 43.4, 1), (8.4, 8.2, 43.4, 47, 0)):
        tronco(4, [r0 * 1.2], [r1 * 1.2], z0, z1, liso, cuadro, tapa=liso)
    for k in range(4):                                                             # huecos de la galería, en sombra
        a = giro + k * math.pi / 2
        e, t = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        for d in (-3.6, 0.0, 3.6):
            q = lambda s_, z: (e[0] * 9.0 + t[0] * (d + s_), e[1] * 9.0 + t[1] * (d + s_), z)
            cara([q(-1.1, 35.6), q(1.1, 35.6), q(1.1, 40.6), q(-1.1, 40.6)], 1)
    m = bpy.data.meshes.new("base")
    m.from_pydata(V, [], F)
    uv = m.uv_layers.new(name=me.uv_layers.active.name)
    for p, us in zip(m.polygons, U):
        for i, u in zip(p.loop_indices, us):
            uv.data[i].uv = u
    m.materials.append(mat)
    o = bpy.data.objects.new("base", m)
    bpy.context.scene.collection.objects.link(o)
    return o


def reducir(objetivo, fichero):
    o = obj.copy()
    o.data = obj.data.copy()
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    b = base()
    cupo = objetivo - sum(len(p.vertices) - 2 for p in b.data.polygons)
    if len(o.data.polygons) > cupo:
        m = o.modifiers.new("r", "DECIMATE")
        m.ratio = max(cupo, 200) / len(o.data.polygons)
        bpy.ops.object.modifier_apply(modifier="r")
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    b.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()
    o.name = o.data.name = Path(fichero).stem
    bpy.ops.export_scene.gltf(filepath=str(AQUI / fichero), use_selection=True, export_yup=True, export_image_format="AUTO")
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    bpy.data.objects.remove(o)
    return n


tris = [reducir(n, f) for n, f in ((5600, "fondo_estatua.glb"), (2000, "fondo_estatua_lod1.glb"), (1100, "fondo_estatua_lod2.glb"))]
(AQUI / "estatua.json").write_text(json.dumps({"lods": 3, "triangulos": tris, "instancia": [X, Y, -1.0, 0, 1]}), encoding="utf-8")
print("estatua triángulos", tris)
