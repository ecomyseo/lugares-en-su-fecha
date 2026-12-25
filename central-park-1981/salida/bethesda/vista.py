"""Renders de comprobación: monta instancias.json con materiales.json.   blender -b -t 2 -P vista.py -- vista [vista...]
Salida: D:/dev/central-park-1981/renders/bethesda_<vista>.jpg"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

AQUI = Path(__file__).parent
REN = Path("D:/dev/central-park-1981/renders")
arg = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
D = json.loads((AQUI / "_datos.json").read_text(encoding="utf-8"))
I = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))["instancias"]
MAT = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
sc = bpy.context.scene
co, si = math.cos(math.radians(D["giro"])), math.sin(math.radians(D["giro"]))
OX, OY, OZ = D["origen"]


def uv(u, v, z):
    return (OX + u * co - v * si, OY + u * si + v * co, OZ + z)


def si_tex(img_ruta, nc=False):
    img = bpy.data.images.load(str(AQUI / img_ruta), check_existing=True)
    if nc:
        img.colorspace_settings.name = "Non-Color"
    return img


hechos = {}


def material(nombre):
    if nombre in hechos:
        return hechos[nombre]
    d = MAT[nombre]
    m = bpy.data.materials.new("v_" + nombre)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = N["Principled BSDF"]
    p.inputs["Roughness"].default_value = d.get("rugosidad", 0.8) if not isinstance(d.get("rugosidad"), str) else 0.8
    p.inputs["Metallic"].default_value = d.get("metal", 0.0)
    if d["tipo"] in ("agua", "vidrio"):
        p.inputs["Base Color"].default_value = (*d["color"], 1)
        if d["tipo"] == "vidrio":
            p.inputs["Alpha"].default_value = 0.45
        else:
            b = N.new("ShaderNodeBump")
            r = N.new("ShaderNodeTexNoise")
            r.inputs["Scale"].default_value = 1.6
            g = N.new("ShaderNodeNewGeometry")
            L.new(g.outputs["Position"], r.inputs["Vector"])
            L.new(r.outputs["Fac"], b.inputs["Height"])
            b.inputs["Distance"].default_value = 0.05
            L.new(b.outputs[0], p.inputs["Normal"])
    else:
        c = d["color"]
        if isinstance(c, str):
            t = N.new("ShaderNodeTexImage")
            t.image = si_tex(c)
            col = t.outputs["Color"]
        else:
            r = N.new("ShaderNodeRGB")
            r.outputs[0].default_value = (*c, 1)
            col = r.outputs[0]
        if d.get("color_vertice"):
            a = N.new("ShaderNodeAttribute")
            a.attribute_name = "Color"
            x = N.new("ShaderNodeMix")
            x.data_type, x.blend_type = "RGBA", "MULTIPLY"
            x.inputs[0].default_value = 1.0
            L.new(col, x.inputs[6])
            L.new(a.outputs["Color"], x.inputs[7])
            col = x.outputs[2]
        L.new(col, p.inputs["Base Color"])
        if d.get("normal"):
            t = N.new("ShaderNodeTexImage")
            t.image = si_tex(d["normal"], True)
            n = N.new("ShaderNodeNormalMap")
            L.new(t.outputs["Color"], n.inputs["Color"])
            L.new(n.outputs[0], p.inputs["Normal"])
    hechos[nombre] = m
    return m


for nombre, lista in I.items():
    antes = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(AQUI / f"{nombre}.glb"))
    nuevos = [o for o in sc.objects if o not in antes and o.type == "MESH"]
    for o in nuevos:
        for ranura in o.material_slots:
            ranura.material = material(ranura.material.name.split(".")[0])
        base = o.matrix_world.copy()
        for k, (x, y, z, g, e) in enumerate(lista):
            c = o if k == 0 else o.copy()
            if k:
                sc.collection.objects.link(c)
            c.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(g), 4, "Z") @ Matrix.Scale(e, 4) @ base

# suelo de relleno y lago (solo para la vista: el suelo del juego es de otra pieza)
def plano(nombre, pts, color, rug):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(pts, [], [list(range(len(pts)))])
    o = bpy.data.objects.new(nombre, me)
    sc.collection.objects.link(o)
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rug
    me.materials.append(m)


plano("lago", [uv(-200, 76, -1.1), uv(200, 76, -1.1), uv(200, 320, -1.1), uv(-200, 320, -1.1)], (0.03, 0.05, 0.035), 0.08)
for nombre, z, r in (("prado", 16.2, 900), ):
    plano(nombre, [(-r, -r - 500, z - 2.2), (r, -r - 500, z - 2.2), (r, r, z - 2.2), (-r, r, z - 2.2)], (0.06, 0.07, 0.025), 1.0)

S = D["sitios"]
a = D["arco"]
ca, sa = math.cos(math.radians(a["giro"])), math.sin(math.radians(a["giro"]))


def bow(s, l, z):
    return (a["c"][0] + s * ca - l * sa, a["c"][1] + s * sa + l * ca, a["agua"] + z)


def rel(k, d, ang, h, mira=1.6):
    x, y, z, g = S[k]
    r = math.radians(g + ang)
    return (x + d * math.cos(r), y + d * math.sin(r), z + h), (x, y, z + mira)


VISTAS = {
    "plaza": (uv(-21, -6, 9.0), uv(3, 50, 1.0), 32),           # como F019
    "arcada": (uv(-3, 30, 1.7), uv(1, 0, 3.0), 28),
    "interior": (uv(-4, -24, 1.65), uv(2, -4, 2.8), 20),
    "fuente": (uv(2, 27, 1.7), uv(1.2, 51.7, 3.6), 32),
    "escalinata": (uv(-4, 24, 1.7), uv(-17, 4, 3.5), 28),
    "bow": (bow(8, -52, 2.0), bow(0, 0, 3.0), 45),
    "bowcerca": (bow(-21, -7, 5.0), bow(4, 2, 3.2), 28),
    "concha": (*rel("concha", 27, 0, 2.2, 6.0), 30),
    "cherry": (*rel("cherry", 11, 30, 1.7, 2.4), 35),
    "pabellon": (*rel("pabellon", 13, 60, 2.0, 2.0), 35),
}
for k in ("shakespeare", "peregrino", "scott", "halleck", "indio", "aguilas", "alicia", "andersen", "balto", "jagiello", "sherman", "bolivar", "marti", "setimo"):
    d = {"alicia": 10, "jagiello": 14, "sherman": 14, "bolivar": 16, "marti": 16}.get(k, 9)
    VISTAS[k] = (*rel(k, d, 25, 1.7, 2.8), 40)

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 24
if arg == ["interior"]:
    sc.view_settings.exposure = 2.8
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.45, 0.58, 0.85, 1)
bg.inputs["Strength"].default_value = 0.85
sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sol.data.energy, sol.data.color, sol.data.angle = 4.0, (1.0, 0.9, 0.75), 0.01
az, el = math.radians(225), math.radians(31)
hacia = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
sol.rotation_euler = hacia.to_track_quat("Z", "Y").to_euler()
sc.collection.objects.link(sol)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 3000
for v in arg:
    pos, mira, lente = VISTAS[v]
    cam.location = pos
    cam.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lente
    chico = v in S or v in ("cherry", "pabellon")
    sc.render.resolution_x, sc.render.resolution_y = (480, 480) if chico else (960, 540)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    sc.render.filepath = str(REN / f"bethesda_{v}.jpg")
    bpy.ops.render.render(write_still=True)
    print("LISTO", v)
