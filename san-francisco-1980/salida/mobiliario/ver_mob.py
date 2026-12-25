"""Render de comprobación (Cycles CPU). blender -b -t 3 -P ver_mob.py -- vistas.json
vistas = [{"salida": "x.png", "objeto": "nombre" | null, "pos": [x,y,z], "mira": [x,y,z], "fov": 40, "res": [960,540], "muestras": 32, "lod": 0}]
Con "objeto" pinta un solo modelo en el origen; sin él, la calle con todas las instancias cercanas. En modo calle pos/mira son (s, t, altura sobre el suelo)."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "tools"))
vistas = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
mats = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))["instancias"]
ej = json.loads((RAIZ / "datos" / "eje.json").read_text(encoding="utf-8"))
O, U = ej["origen"], ej["u"]


def de_calle(s, t):
    return O[0] + s * U[0] - t * U[1], O[1] + s * U[1] + t * U[0]


def material(nombre):
    f = mats[nombre]
    m = bpy.data.materials.new(nombre + "_v")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]

    def tex(r, lineal=False):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(AQUI / r), check_existing=True)
        if lineal:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    c = tex(f["color"])
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1
    nt.links.new(c.outputs["Color"], mix.inputs[6])
    nt.links.new(vc.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], p.inputs["Base Color"])
    p.inputs["Metallic"].default_value = f.get("metal", 0)
    if isinstance(f.get("rugosidad"), str):
        nt.links.new(tex(f["rugosidad"], True).outputs["Color"], p.inputs["Roughness"])
    else:
        p.inputs["Roughness"].default_value = f.get("rugosidad", 0.8)
    if "normal" in f:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(f["normal"], True).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    if f["tipo"] == "recortado":
        nt.links.new(c.outputs["Alpha"], p.inputs["Alpha"])
    if f["tipo"] == "emisivo":
        nt.links.new(mix.outputs[2], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = f.get("intensidad", 1.5)
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
M = {n: material(n) for n in mats}
CACHE = {}


def modelo(n):
    if n not in CACHE:
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(AQUI / (n + ".glb")))
        nuevos = [o for o in bpy.data.objects if o not in antes]
        malla = next(o for o in nuevos if o.type == "MESH")
        me = malla.data
        for i, mt in enumerate(me.materials):
            me.materials[i] = M[mt.name.split(".")[0]]
        if me.color_attributes:
            me.color_attributes[0].name = "Color"
        for o in nuevos:
            bpy.data.objects.remove(o)
        CACHE[n] = me
    return CACHE[n]


def plano(nombre, pts, color, rug=0.9):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(pts[0], [], pts[1])
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rug
    me.materials.append(m)
    o = bpy.data.objects.new(nombre, me)
    sc.collection.objects.link(o)
    return o


w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.36, 0.52, 0.82, 1)
bg.inputs["Strength"].default_value = 0.85
sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sol.data.energy = 4.0
sol.data.color = (1.0, 0.93, 0.82)
sol.data.angle = math.radians(0.53)
az, al = math.radians(243), math.radians(39)
d = Vector((math.sin(az) * math.cos(al), math.cos(az) * math.cos(al), math.sin(al)))
sol.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
sc.collection.objects.link(sol)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
puestos = []
for v in vistas:
    for o in puestos:
        bpy.data.objects.remove(o)
    puestos = []

    def poner(me, pos, giro=0, esc=1.0):
        o = bpy.data.objects.new("i", me)
        o.location = pos
        o.rotation_euler = (0, 0, math.radians(giro))
        o.scale = (esc,) * 3
        sc.collection.objects.link(o)
        puestos.append(o)
    suf = "" if not v.get("lod") else f"_lod{v['lod']}"
    if v.get("objeto"):
        poner(modelo(v["objeto"] + suf), (0, 0, 0), v.get("giro", 0))
        puestos.append(plano("suelo", ([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)]), (0.22, 0.22, 0.2)))
        pos, mira = Vector(v["pos"]), Vector(v["mira"])
    else:
        import numpy as np

        class cota:  # datos/base/suelo_final.npz (tools/cota.py necesita pyproj, que Blender no trae)
            f = np.load(RAIZ / "datos" / "base" / "suelo_final.npz")
            a, x0, y1, paso = f["a"], float(f["x0"]), float(f["y1"]), float(f["paso"])

            @classmethod
            def cota(c, x, y):
                col = np.clip((np.asarray(x, float) - c.x0) / c.paso - .5, 0, c.a.shape[1] - 1.001)
                fil = np.clip((c.y1 - np.asarray(y, float)) / c.paso - .5, 0, c.a.shape[0] - 1.001)
                i, j = fil.astype(int), col.astype(int)
                u, v_ = fil - i, col - j
                return (c.a[i, j] * (1 - v_) + c.a[i, j + 1] * v_) * (1 - u) + (c.a[i + 1, j] * (1 - v_) + c.a[i + 1, j + 1] * v_) * u
        s0 = v["pos"][0]
        for n, lista in inst.items():
            for x, y, z, g, e in lista:
                if math.hypot(x - de_calle(s0, 0)[0], y - de_calle(s0, 0)[1]) < v.get("radio", 160):
                    poner(modelo(n), (x, y, z), g, e)
        import numpy as np
        ss = np.arange(s0 - 60, s0 + 200, 2.0)
        tt = np.array([-16, -12, -9.15, -9.0, -6, -3, 0, 3, 6, 9.0, 9.15, 12, 16], float)
        S, T = np.meshgrid(ss, tt, indexing="ij")
        X, Y = de_calle(S, T)
        Z = cota.cota(X.ravel(), Y.ravel()).reshape(X.shape)
        V = np.stack([X, Y, Z], -1).reshape(-1, 3).tolist()
        n = len(tt)
        for clave, col in (("calzada", (0.06, 0.06, 0.065)), ("acera", (0.27, 0.26, 0.24))):
            F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(ss) - 1) for j in range(n - 1)
                 if (abs((tt[j] + tt[j + 1]) / 2) < 9.1) == (clave == "calzada")]
            puestos.append(plano(clave, (V, F), col))

        def p3(q):
            x, y = de_calle(q[0], q[1])
            return Vector((x, y, float(cota.cota(x, y)) + q[2]))
        pos, mira = p3(v["pos"]), p3(v["mira"])
    cam.location = pos
    cam.rotation_euler = (mira - pos).to_track_quat("-Z", "Y").to_euler()
    res = v.get("res", [960, 540])
    sc.render.resolution_x, sc.render.resolution_y = res
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = math.radians(v.get("fov", 40))
    sc.cycles.samples = v.get("muestras", 28)
    sc.render.filepath = v["salida"]
    bpy.ops.render.render(write_still=True)
    print("VISTA", v["salida"])
