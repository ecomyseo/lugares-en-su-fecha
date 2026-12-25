"""blender -b -t 4 -P render.py -- salida.png x y rumbo_grados [alto] [radio] : la calle vista desde (x, y), con los
aparcados, sobre el suelo real (color por tipo) y las casas como cajas. Solo para controlar esta pieza."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
from suelo_altura import altura, nombre_tipo, tipo  # noqa: E402

arg = sys.argv[sys.argv.index("--") + 1:]
salida, px, py, rumbo = arg[0], float(arg[1]), float(arg[2]), math.radians(float(arg[3]))
alto = float(arg[4]) if len(arg) > 4 else 1.65
radio = float(arg[5]) if len(arg) > 5 else 120.0
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
cache = {}


def material(carpeta, n, tono):
    clave = (str(carpeta), n, tono)
    if clave in cache:
        return cache[clave]
    d = json.loads((carpeta / "materiales.json").read_text(encoding="utf-8"))[n]
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Metallic"].default_value = d["metal"]

    def tex(f, color=True):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(carpeta / f), check_existing=True)
        if not color:
            t.image.colorspace_settings.name = "Non-Color"
        return t.outputs["Color"]

    if isinstance(d["rugosidad"], str):
        L.new(tex(d["rugosidad"], False), b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = d["rugosidad"]
    if isinstance(d["color"], str):
        c = tex(d["color"])
        if d.get("tono"):
            mx = N.new("ShaderNodeMix")
            mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
            mx.inputs[0].default_value = 1
            L.new(c, mx.inputs[6])
            mx.inputs[7].default_value = (*tono, 1)
            c = mx.outputs[2]
        L.new(c, b.inputs["Base Color"])
        if d["tipo"] == "emisivo":
            L.new(c, b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = 3
    else:
        b.inputs["Base Color"].default_value = (*d["color"], 1)
    if d.get("normal"):
        nm = N.new("ShaderNodeNormalMap")
        L.new(tex(d["normal"], False), nm.inputs["Color"])
        L.new(nm.outputs["Normal"], b.inputs["Normal"])
    cache[clave] = m
    return m


mallas = {}


def cargar(carpeta, nombre, tono):
    clave = (nombre, tono)
    if clave not in mallas:
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(carpeta / f"{nombre}.glb"))
        o = next(o for o in set(bpy.data.objects) - antes if o.type == "MESH")
        me = o.data
        for i, m in enumerate(me.materials):
            me.materials[i] = material(carpeta, m.name.split(".")[0], tono)
        bpy.data.objects.remove(o)
        mallas[clave] = me
    return mallas[clave]


for carpeta in (AQUI, AQUI.parent / "vehiculos"):
    d = json.loads((carpeta / "instancias.json").read_text(encoding="utf-8"))
    for nombre, lista in d["instancias"].items():
        for i, (x, y, z, g, e) in enumerate(lista):
            if math.hypot(x - px, y - py) > radio:
                continue
            tono = tuple(d["colores"][nombre][i]) if "colores" in d else (1, 1, 1)
            o = bpy.data.objects.new(nombre, cargar(carpeta, nombre, tono))
            o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, math.radians(g)), (e, e, e)
            sc.collection.objects.link(o)


def liso(nombre, color, rug=0.9):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rug
    return m


def malla(v, f, mats, idx=None):
    me = bpy.data.meshes.new("m")
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    if idx is not None:
        me.polygons.foreach_set("material_index", np.array(idx, np.int32))
    o = bpy.data.objects.new("m", me)
    sc.collection.objects.link(o)


# suelo en rejilla de 0,5 m
paso, r = 0.5, min(radio, 110)
xs, ys = np.arange(px - r, px + r, paso), np.arange(py - r, py + r, paso)
X, Y = np.meshgrid(xs, ys)
Z = altura(X.ravel(), Y.ravel())
T = tipo((X + paso / 2)[:-1, :-1].ravel(), (Y + paso / 2)[:-1, :-1].ravel())
COLOR = {"calzada": (.045, .045, .047), "acera": (.25, .235, .21), "bordillo": (.3, .29, .27), "cesped": (.06, .09, .025),
         "edificio": (.1, .08, .07)}
usados = sorted(set(T.tolist()))
ny, nx = X.shape
caras = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
malla(np.column_stack([X.ravel(), Y.ravel(), Z]).tolist(), caras,
      [liso(f"s{t}", COLOR.get(nombre_tipo(t), (.12, .11, .09))) for t in usados], [usados.index(t) for t in T.tolist()])
casa = [liso("ladrillo", (.19, .07, .045)), liso("ladrillo2", (.3, .2, .12))]
for k, e in enumerate(json.loads((RAIZ / "datos/edificios1980.json").read_text(encoding="utf-8"))):
    p = e["puntos"]
    if math.hypot(p[0][0] - px, p[0][1] - py) > radio:
        continue
    n, z0, h = len(p), e.get("suelo", 0), e.get("alto", 8)
    v = [(x, y, z0 - 1) for x, y in p] + [(x, y, z0 + h) for x, y in p]
    malla(v, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n, 2 * n))], [casa[k % 2]])

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.36, 0.52, 0.80, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
sol = bpy.data.lights.new("sol", "SUN")
sol.energy, sol.color, sol.angle = 4.2, (1.0, 0.84, 0.62), 0.009
o = bpy.data.objects.new("sol", sol)
sc.collection.objects.link(o)
o.rotation_euler = Vector((0.62, 0.66, -0.43)).to_track_quat("-Z", "Y").to_euler()     # sol bajo del suroeste
cam = bpy.data.cameras.new("c")
cam.lens = 32
c = bpy.data.objects.new("c", cam)
sc.collection.objects.link(c)
sc.camera = c
c.location = (px, py, altura(px, py) + alto)
c.rotation_euler = Vector((math.cos(rumbo), math.sin(rumbo), -0.02)).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "CYCLES"
sc.cycles.samples = 20
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1400, 788
sc.render.filepath = salida
sc.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
