"""Comprobación en Blender.  blender.exe -b -t 2 -P salida/edificios/render.py -- <vista> [vista ...]
Vistas: F031 F048 F026 (desde la cámara ajustada a la foto), F039, F014, dakota, plaza, met, quinta, cpw, sur, gw, amnh, sherry."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "tools"))
sys.dont_write_bytecode = True
OUT = AQUI.parents[1] / "renders"
OUT.mkdir(exist_ok=True)
CAM = json.loads((AQUI / "camaras.json").read_text())
MAT = json.loads((AQUI / "materiales.json").read_text())
INST = json.loads((AQUI / "instancias.json").read_text())
r = math.radians(28.9)
EU, EV = np.array([math.sin(r), math.cos(r)]), np.array([math.cos(r), -math.sin(r)])


def xyz(u, v, h):
    p = u * EU + v * EV
    return (float(p[0]), float(p[1]), float(h))


# vista: (posición, mira a, focal mm, ancho, alto) en coordenadas de obra (u, v, altitud)
VISTAS = {
    "dakota": (xyz(-25, -408, 6), xyz(14, -468, 22), 24, 960, 720),
    "dakota_cerca": (xyz(-4, -415, 2), xyz(16, -440, 11), 24, 960, 640),
    "plaza": (xyz(-1035, 270, 2), xyz(-1100, 330, 34), 20, 800, 960),
    "cps": (xyz(-640, -60, 55), xyz(-1100, 80, 55), 24, 1200, 600),
    "cpw": (xyz(100, -120, 35), xyz(120, -500, 35), 26, 1200, 600),
    "met": (xyz(752, 433, 4), xyz(806, 395, 13), 20, 1100, 700),
    "quinta_calle": (xyz(-150, 458, 2), xyz(-90, 500, 16), 22, 960, 720),
    "sherry": (xyz(-930, 390, 10), xyz(-1045, 480, 80), 30, 720, 960),
    "sanremo": (xyz(100, -230, 10), xyz(175, -465, 55), 40, 900, 900),
    "amnh": (xyz(440, -360, 20), xyz(510, -520, 10), 24, 1100, 650),
    "gw": (xyz(-930, -330, 10), xyz(-1050, -500, 45), 22, 1100, 800),
    "aerea_sur": (xyz(1900, -250, 400), xyz(-1500, 0, 20), 38, 1280, 760),
    "norte": (xyz(400, 0, 120), xyz(1800, 0, 5), 28, 1200, 600),
    "midtown": (xyz(-200, -100, 70), xyz(-2500, 250, 100), 35, 1200, 600),
}
# F039: desde la orilla oeste del Conservatory Water mirando a la Quinta
VISTAS["F039"] = (xyz(10, 330, 2), xyz(75, 500, 38), 33, 640, 830)


def material(nombre):
    d = MAT[nombre]
    m = bpy.data.materials.new("x_" + nombre)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    def tex(f, color=True):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(AQUI / f))
        if not color:
            n.image.colorspace_settings.name = "Non-Color"
        return n

    c = d.get("color")
    if isinstance(c, str):
        t = tex(c)
        salida = t.outputs["Color"]
        if d.get("color_vertice"):
            att = nt.nodes.new("ShaderNodeVertexColor")
            att.layer_name = "Color"
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = "RGBA"
            mul.blend_type = "MULTIPLY"
            mul.inputs[0].default_value = 1.0
            nt.links.new(salida, mul.inputs[6])
            nt.links.new(att.outputs["Color"], mul.inputs[7])
            salida = mul.outputs[2]
        nt.links.new(salida, bsdf.inputs["Base Color"])
        if d["tipo"] in ("recortado", "hoja"):
            nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (*c, 1)
    rug = d.get("rugosidad", 0.8)
    if isinstance(rug, str):
        nt.links.new(tex(rug, False).outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rug
    if d["tipo"] == "ventana":
        bsdf.inputs["Specular IOR Level"].default_value = 1.0
        bsdf.inputs["IOR"].default_value = 1.8
    if isinstance(d.get("normal"), str):
        n = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(d["normal"], False).outputs["Color"], n.inputs["Color"])
        nt.links.new(n.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def cargar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = {}
    vistas = [a for a in sys.argv[sys.argv.index("--") + 1:]]
    CERCA = {"dakota_cerca", "met", "quinta_calle", "plaza", "F039", "dakota", "amnh", "gw", "F048", "sherry", "sanremo"}
    centros = [VISTAS[v][0] for v in vistas if v in VISTAS] + [(CAM[v]["x"], CAM[v]["y"]) for v in vistas if v in CAM]
    solo_cerca = all(v in CERCA for v in vistas)
    for nombre, pos in INST["instancias"].items():
        if solo_cerca:
            o_ = pos[0][:2]
            if nombre.startswith(("ed_manzanas", "ed_barrio", "ed_torres", "ed_norte", "ed_hito")):
                continue
            if not nombre.startswith("ed_suelo") and min(math.dist(o_, c[:2]) for c in centros) > 520:
                continue
        lods = INST["mallas"][nombre]["lods"]
        suf = "_lod1" if nombre.startswith("ed_fila") and lods > 1 else ""
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(AQUI / f"{nombre}{suf}.glb"))
        for o in set(bpy.data.objects) - antes:
            o.location = pos[0][:3]
            if o.type != "MESH":
                continue
            for i, s in enumerate(o.material_slots):
                k = s.material.name.split(".")[0]
                if k not in mats:
                    mats[k] = material(k)
                s.material = mats[k]
    # suelo de la zona, solo para el render
    xs, ys = np.arange(-1150, 1151, 12.0), np.arange(-1150, 1151, 12.0)
    X, Y = np.meshgrid(xs, ys)
    Z = np.load(AQUI / "_trabajo/suelo_render.npy")
    V = np.column_stack([X.ravel(), Y.ravel(), Z.ravel() - 0.3])
    n = len(xs)
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    me = bpy.data.meshes.new("suelo")
    me.from_pydata(V.tolist(), [], F)
    o = bpy.data.objects.new("suelo", me)
    bpy.context.collection.objects.link(o)
    m = bpy.data.materials.new("tierra")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.08, 0.04, 1)
    me.materials.append(m)
    return vistas


def luz():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("cielo")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.42, 0.55, 0.78, 1)
    bg.inputs["Strength"].default_value = 0.85
    sol = bpy.data.lights.new("sol", "SUN")
    sol.energy = 3.6
    sol.color = (1.0, 0.86, 0.66)
    sol.angle = math.radians(0.6)
    o = bpy.data.objects.new("sol", sol)
    sc.collection.objects.link(o)
    az, alt = math.radians(218), math.radians(29)        # 24 de octubre, 15:15
    d = Vector((math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt)))
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"


def vista(nombre):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new(nombre)
    o = bpy.data.objects.new(nombre, cam)
    sc.collection.objects.link(o)
    cam.clip_end = 20000
    cam.sensor_width = 36
    if nombre in CAM:
        c = CAM[nombre]
        k = min(1.0, 1100 / max(c["ancho"], c["alto"]))
        w, h = int(c["ancho"] * k), int(c["alto"] * k)
        cam.sensor_fit = "HORIZONTAL"
        cam.lens = c["f"] * 36 / c["ancho"]
        o.location = (c["x"], c["y"], c["z"])
        o.rotation_euler = (math.radians(90 + c["cabeceo"]), 0, -math.radians(c["rumbo"]))
    else:
        p, q, f, w, h = VISTAS[nombre]
        cam.lens = f
        T = np.load(AQUI / "_trabajo/suelo_render.npy")
        def alt(a):
            i, j = int(round((a[1] + 1150) / 12)), int(round((a[0] + 1150) / 12))
            return (a[0], a[1], float(T[max(0, min(i, T.shape[0] - 1)), max(0, min(j, T.shape[1] - 1))]) + a[2])
        p, q = alt(p), alt(q)
        o.location = p
        o.rotation_euler = (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = str(OUT / f"edificios_{nombre}.jpg")
    bpy.ops.render.render(write_still=True)
    print("render", sc.render.filepath, flush=True)


vs = cargar()
luz()
for v in vs:
    vista(v)
