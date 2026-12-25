"""blender -b -t 2 -P render.py -- vista [vista...] : renders/sur_<vista>.jpg con las instancias cercanas y el suelo."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

AQUI = Path(__file__).parent
MATS = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
D = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))
R = np.load(AQUI / "_rejilla.npz")
COL = {"agua": (0.02, 0.04, 0.03), "cesped": (0.07, 0.09, 0.025), "tierra": (0.16, 0.11, 0.06), "senda": (0.07, 0.07, 0.07),
       "calzada": (0.04, 0.04, 0.045), "hormigon": (0.2, 0.19, 0.17), "acera_hex": (0.14, 0.14, 0.14), "roca": (0.12, 0.11, 0.1)}
# vista: centro (x, y), rumbo de la cámara respecto al centro (grados desde el este), distancia, altura, alto de mira, lente
VISTAS = {
    "dairy": (-187.3, -612.2, -105, 30, 2.6, 3.0, 35), "ajedrez": (-265.5, -611.9, -80, 19, 2.2, 2.0, 32),
    "carrusel": (-318.7, -520.8, -70, 30, 2.4, 3.0, 32), "tiovivo": (-318.7, -520.8, -87, 14, 1.8, 2.0, 24),
    "tavern": (-508.0, -262.0, -10, 46, 6.0, 2.5, 30), "arsenal": (19.0, -770.0, -20, 62, 4.0, 9.0, 32),
    "focas": (-37.0, -754.0, -119, 27, 7.0, 0.5, 35), "cafe": (-80.0, -722.0, -28.9, 30, 1.8, 3.0, 28),
    "zoo": (-20.0, -750.0, -119, 100, 45.0, 0.0, 32), "reloj": (14.0, -707.0, -119, 24, 1.8, 4.5, 30),
    "ninos": (77.0, -684.0, -30, 30, 4.0, 1.5, 30), "wollman": (-252.0, -759.0, -119, 55, 9.0, 0.0, 30),
    "juegos": (-514.0, -660.0, -60, 34, 7.0, 1.0, 30), "respaldo": (-470.0, -500.0, -60, 80, 12.0, 0.0, 30),
    "pulitzer": (-172.0, -1171.0, 61, 30, 1.8, 4.5, 35), "maine": (-802.0, -715.0, 45, 36, 1.8, 8.0, 35),
    "colon": (-878.0, -735.0, -29, 48, 1.8, 11.0, 35), "metro": (-898.0, -811.0, -10, 9, 1.8, 0.8, 32),
    "mineral": (-251.0, -176.0, -105, 38, 2.0, 2.0, 32), "heck": (-472.7, -698.0, -100, 28, 2.0, 3.0, 32),
}
cache = {}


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
    else:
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
    if d.get("tipo") == "vidrio" and nombre.endswith("cristal"):
        b.inputs["Alpha"].default_value = 0.22
    if d.get("tipo") == "emisivo":
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = 5.0
    return m


def cargar(nombre):
    if nombre not in cache:
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(AQUI / f"{nombre}.glb"))
        nuevos = list(set(bpy.data.objects) - antes)
        partes = []
        for o in nuevos:
            if o.type != "MESH":
                continue
            for i, sl in enumerate(o.material_slots):
                base = sl.material.name.split(".")[0]
                m = bpy.data.materials.get("R_" + base) or material(base)
                o.data.materials[i] = m
            partes.append((o.data, o.matrix_world.copy()))
        for o in nuevos:
            bpy.data.objects.remove(o)
        cache[nombre] = partes
    return cache[nombre]


for vista in sys.argv[sys.argv.index("--") + 1:]:
    cx, cy, rumbo, dist, alto, mira, lente = VISTAS[vista]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cache.clear()
    sc = bpy.context.scene
    cam_x, cam_y = cx + dist * math.cos(math.radians(rumbo)), cy + dist * math.sin(math.radians(rumbo))
    radio = max(45.0, dist * 1.2)
    for nombre, lista in D["instancias"].items():
        for x, y, z, giro, s in lista:
            if math.hypot(x - cx, y - cy) > radio:
                continue
            T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z") @ Matrix.Diagonal((s, s if nombre != "sur_valla" else 1, s if nombre != "sur_valla" else 1, 1))
            for me, mw in cargar(nombre):
                o = bpy.data.objects.new(nombre, me)
                o.matrix_world = T @ mw
                sc.collection.objects.link(o)
    # suelo a 1,5 m
    ext = radio * 2.2
    g = np.arange(-ext, ext, 1.5)
    X, Y = np.meshgrid(cx + g, cy + g)
    jj, ii = np.clip((X + 1200).round().astype(int), 0, 1350), np.clip((Y + 1300).round().astype(int), 0, 1300)
    Z, TT = R["z"][ii, jj], R["t"][ii, jj]
    n = len(g)
    me = bpy.data.meshes.new("s")
    me.from_pydata(np.column_stack([X.ravel(), Y.ravel(), Z.ravel() - 0.02]).tolist(), [],
                   [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)])
    nombres = [str(a) for a in R["nombres"]]
    for k, nm in enumerate(nombres + ["fuera"]):
        mt = bpy.data.materials.new("suelo_" + nm)
        mt.use_nodes = True
        mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*COL.get(nm, (0.1, 0.095, 0.08)), 1)
        mt.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
        me.materials.append(mt)
    me.polygons.foreach_set("material_index", np.minimum(TT[:-1, :-1].ravel(), len(nombres)).astype(np.int32))
    sc.collection.objects.link(bpy.data.objects.new("s", me))
    cam = bpy.data.cameras.new("c")
    cam.lens, cam.clip_end = lente, 3000
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    zg = float(R["z"][min(max(int(round(cam_y + 1300)), 0), 1300), min(max(int(round(cam_x + 1200)), 0), 1350)])
    zc = float(R["z"][int(round(cy + 1300)), int(round(cx + 1200))])
    co.location = (cam_x, cam_y, max(zg, zc) + alto)
    co.rotation_euler = (Vector((cx, cy, zc + mira)) - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    sol = bpy.data.lights.new("sol", "SUN")
    sol.energy, sol.color, sol.angle = 4.0, (1.0, 0.9, 0.76), math.radians(0.6)
    so = bpy.data.objects.new("sol", sol)
    sc.collection.objects.link(so)
    so.rotation_euler = Vector((0.66, 0.62, -0.42)).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.5, 0.78, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.85
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 800, 500
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.filepath = str(AQUI / "renders" / f"sur_{vista}.jpg")
    bpy.ops.render.render(write_still=True)
    print("hecho", vista, flush=True)
