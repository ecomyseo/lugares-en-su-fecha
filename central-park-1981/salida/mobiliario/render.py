"""blender -b -t 2 -P render.py -- escena.json salida.png
escena.json: {"inst": [[malla, x, y, z, giro, escala]], "cam": [x,y,z], "mira": [x,y,z], "lente": 35, "suelo": z|null,
              "malla_suelo": [[x,y,z]...], "res": [960,540], "muestras": 24}"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

AQUI = Path(__file__).parent
esc, sal = sys.argv[sys.argv.index("--") + 1:][:2]
E = json.loads(Path(esc).read_text(encoding="utf-8"))
MATS = {}
for f in ("materiales_mob.json", "materiales_gente.json", "materiales_extra.json"):
    if (AQUI / f).exists():
        MATS.update(json.loads((AQUI / f).read_text(encoding="utf-8")))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def material(nombre):
    m = bpy.data.materials.new("R_" + nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    d = MATS.get(nombre, {"color": [0.3, 0.3, 0.3]})

    def tex(ruta, datos=False):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(AQUI / ruta), check_existing=True)
        if datos:
            n.image.colorspace_settings.name = "Non-Color"
        return n

    c = d.get("color")
    if isinstance(c, str):
        t = tex(c)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if d.get("tipo") == "recortado":
            nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    elif c:
        b.inputs["Base Color"].default_value = (*c, 1)
    r = d.get("rugosidad", 0.7)
    if isinstance(r, str):
        nt.links.new(tex(r, True).outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = r
    b.inputs["Metallic"].default_value = d.get("metal", 0.0)
    if d.get("normal"):
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(d["normal"], True).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


cache, hechos = {}, {}
for nombre, x, y, z, giro, s in E["inst"]:
    if nombre not in cache:
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(AQUI / f"{nombre}.glb"))
        nuevos = [o for o in set(bpy.data.objects) - antes]
        partes = []
        for o in nuevos:
            if o.type != "MESH":
                continue
            for i, sl in enumerate(o.material_slots):
                base = sl.material.name.split(".")[0] if sl.material else ""
                if base.startswith("R_"):
                    continue
                if base not in hechos:
                    hechos[base] = material(base)
                o.data.materials[i] = hechos[base]
            partes.append((o.data, o.matrix_world.copy()))
        for o in nuevos:
            bpy.data.objects.remove(o)
        cache[nombre] = partes
    from mathutils import Matrix
    T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z") @ Matrix.Scale(s, 4)
    for me, mw in cache[nombre]:
        o = bpy.data.objects.new(nombre, me)
        o.matrix_world = T @ mw
        sc.collection.objects.link(o)


def plano(verts, caras, color):
    me = bpy.data.meshes.new("s")
    me.from_pydata(verts, [], caras)
    m = bpy.data.materials.new("suelo")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = 0.95
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new("s", me))


if E.get("suelo") is not None:
    z = E["suelo"]
    plano([(-300, -300, z), (300, -300, z), (300, 300, z), (-300, 300, z)], [(0, 1, 2, 3)], (0.09, 0.085, 0.075))
for color, v, f in E.get("caras", []):
    plano(v, f, color)
for g in E.get("rejillas", []):        # [color, n, m, [x,y,z]*n*m]
    color, n, m, v = g
    plano(v, [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)], color)

cam = bpy.data.cameras.new("c")
cam.lens = E.get("lente", 35)
cam.clip_end = 3000
co = bpy.data.objects.new("c", cam)
sc.collection.objects.link(co)
co.location = E["cam"]
co.rotation_euler = (Vector(E["mira"]) - Vector(E["cam"])).to_track_quat("-Z", "Y").to_euler()
sc.camera = co
sol = bpy.data.lights.new("sol", "SUN")
sol.energy, sol.color, sol.angle = 4.0, (1.0, 0.9, 0.76), math.radians(0.6)
so = bpy.data.objects.new("sol", sol)
sc.collection.objects.link(so)
# 24 de octubre a las 15:15: sol a unos 25 grados sobre el suroeste
so.rotation_euler = Vector((0.66, 0.62, -0.42)).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.5, 0.78, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
sc.render.engine = "CYCLES"
sc.cycles.samples = E.get("muestras", 24)
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = E.get("res", [960, 540])
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = sal
bpy.ops.render.render(write_still=True)
