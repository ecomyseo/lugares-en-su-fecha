"""Render de comprobación de la pieza (Cycles, CPU):
blender -b -t 3 -P salida/fondo/ver.py -- <salida.png> s t h mira_s mira_t mira_z fov_h [ancho alto muestras] [+pieza ...]"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

RAIZ = Path("D:/dev/san-francisco-1980")
sys.path.insert(0, str(RAIZ / "tools"))
a = sys.argv[sys.argv.index("--") + 1:]
extra = [x[1:] for x in a if x.startswith("+")]
a = [x for x in a if not x.startswith("+")]
destino = a[0]
s, t, h, ms, mt, mz, fov = map(float, a[1:8])
ancho, alto, muestras = (int(x) for x in (a[8:11] if len(a) > 8 else (960, 540, 24)))

eje = json.loads((RAIZ / "datos/eje.json").read_text(encoding="utf-8"))
o, u = eje["origen"], eje["u"]


def calle(s, t):
    return o[0] + s * u[0] - t * u[1], o[1] + s * u[1] + t * u[0]


import numpy as np  # noqa: E402

with np.load(RAIZ / "datos/base/terreno.npz") as f:
    A, X0, Y1, PASO = f["a"], float(f["x0"]), float(f["y1"]), float(f["paso"])


def cota(x, y):
    return float(A[int((Y1 - y) / PASO), int((x - X0) / PASO)])


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
NIEBLA = (0.55, 0.62, 0.72)
DENSIDAD = 0.000075


def material(nombre, ficha, carpeta):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]

    def imagen(ruta, datos=False):
        n = N.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(carpeta / ruta), check_existing=True)
        if datos:
            n.image.colorspace_settings.name = "Non-Color"
        return n

    color = ficha.get("color")
    base = None
    if isinstance(color, str):
        ti = imagen(color)
        base = ti.outputs["Color"]
        if ficha.get("tipo") in ("recortado", "hoja"):
            L.new(ti.outputs["Alpha"], b.inputs["Alpha"])
    elif color:
        b.inputs["Base Color"].default_value = (*color[:3], 1)
    if ficha.get("color_vertice"):
        v = N.new("ShaderNodeVertexColor")
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        if base:
            L.new(base, mx.inputs[6])
        else:
            mx.inputs[6].default_value = b.inputs["Base Color"].default_value
        L.new(v.outputs["Color"], mx.inputs[7])
        base = mx.outputs[2]
    if base:
        L.new(base, b.inputs["Base Color"])
    r = ficha.get("rugosidad", .8)
    if isinstance(r, str):
        L.new(imagen(r, True).outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = r
    b.inputs["Metallic"].default_value = ficha.get("metal", 0.0)
    if ficha.get("tipo") == "ventana":
        b.inputs["IOR"].default_value = 1.9
    # bruma por distancia
    cam = N.new("ShaderNodeCameraData")
    mu = N.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    L.new(cam.outputs["View Distance"], mu.inputs[0])
    mu.inputs[1].default_value = -DENSIDAD
    ex = N.new("ShaderNodeMath")
    ex.operation = "EXPONENT"
    L.new(mu.outputs[0], ex.inputs[0])
    inv = N.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    L.new(ex.outputs[0], inv.inputs[1])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*NIEBLA, 1)
    ms_ = N.new("ShaderNodeMixShader")
    L.new(inv.outputs[0], ms_.inputs["Fac"])
    L.new(b.outputs[0], ms_.inputs[1])
    L.new(em.outputs[0], ms_.inputs[2])
    L.new(ms_.outputs[0], N["Material Output"].inputs["Surface"])
    return m


fichas = {}
comun = RAIZ / "salida/comun/materiales.json"
if comun.exists():
    for k, v in json.loads(comun.read_text(encoding="utf-8")).items():
        fichas[k] = (v, RAIZ / "salida/comun")
for pieza in ["fondo", *extra]:
    d = RAIZ / "salida" / pieza
    if (d / "materiales.json").exists():
        for k, v in json.loads((d / "materiales.json").read_text(encoding="utf-8")).items():
            fichas[k] = (v, d)

mats = {}
for pieza in ["fondo", *extra]:
    d = RAIZ / "salida" / pieza
    if not (d / "instancias.json").exists():
        continue
    ins = json.loads((d / "instancias.json").read_text(encoding="utf-8"))["instancias"]
    for malla, lista in ins.items():
        g = d / f"{malla}.glb"
        if not g.exists():
            continue
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(g))
        nuevos = [ob for ob in bpy.data.objects if ob not in antes]
        for ob in nuevos:
            if ob.type == "MESH":
                for i, sl in enumerate(ob.material_slots):
                    n = sl.material.name.split(".")[0]
                    if n in fichas:
                        if n not in mats:
                            mats[n] = material("R_" + n, *fichas[n])
                        ob.material_slots[i].material = mats[n]
        base = [ob for ob in nuevos if ob.type == "MESH"]
        for k, (x, y, z, giro, esc) in enumerate(lista[:400]):
            for ob in base:
                q = ob if k == 0 else ob.copy()
                if k:
                    sc.collection.objects.link(q)
                q.location = (x, y, z)
                q.rotation_mode = "XYZ"
                q.rotation_euler = (0, 0, math.radians(giro))
                q.scale = (esc, esc, esc)

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
geo_ = N.new("ShaderNodeTexCoord")
sep = N.new("ShaderNodeSeparateXYZ")
L.new(geo_.outputs["Generated"], sep.inputs[0])
ramp = N.new("ShaderNodeValToRGB")
e = ramp.color_ramp.elements
e[0].position, e[0].color = 0.0, (*NIEBLA, 1)
e[1].position, e[1].color = 0.6, (0.13, 0.27, 0.58, 1)
e2 = ramp.color_ramp.elements.new(0.12)
e2.color = (0.45, 0.60, 0.82, 1)
L.new(sep.outputs["Z"], ramp.inputs[0])
L.new(ramp.outputs[0], N["Background"].inputs["Color"])
N["Background"].inputs["Strength"].default_value = 1.0

sol = bpy.data.lights.new("sol", "SUN")
sol.energy = 4.2
sol.color = (1.0, 0.91, 0.78)
sol.angle = math.radians(.5)
so = bpy.data.objects.new("sol", sol)
sc.collection.objects.link(so)
az, al = math.radians(243), math.radians(39)
d_ = Vector((math.sin(az) * math.cos(al), math.cos(az) * math.cos(al), math.sin(al)))
so.rotation_euler = d_.to_track_quat("Z", "Y").to_euler()

cam = bpy.data.cameras.new("c")
co = bpy.data.objects.new("c", cam)
sc.collection.objects.link(co)
sc.camera = co
x, y = calle(s, t)
co.location = (x, y, cota(x, y) + h)
tx, ty = calle(ms, mt)
d_ = Vector((tx, ty, mz)) - co.location
# cámara nivelada y descentrada (como la de placas de la HAER): las verticales salen verticales
horiz = math.hypot(d_.x, d_.y)
co.rotation_euler = Vector((d_.x, d_.y, 0)).to_track_quat("-Z", "Y").to_euler()
cam.sensor_fit = "HORIZONTAL"
cam.angle = math.radians(fov)
f = .5 / math.tan(math.radians(fov) / 2)
cam.shift_y = f * d_.z / horiz
cam.clip_end = 60000

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = muestras
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.cycles.transparent_max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = ancho, alto
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = destino
bpy.ops.render.render(write_still=True)
print("LISTO", destino, "cámara z", round(co.location.z, 1))
