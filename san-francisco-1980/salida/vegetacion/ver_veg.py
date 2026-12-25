"""blender -b -t 3 -P ver_veg.py -- [vista...] : render de comprobación de la vegetación con su suelo y el sol del contrato.

Vistas: modelos (todos en fila), fairmont (desde donde se hizo la HAER), parque, plaza, stanford.
Sin edificios: solo se mira la vegetación sobre el suelo y una pared de referencia.
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
REN = RAIZ / "renders"
REN.mkdir(exist_ok=True)
VISTAS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["modelos", "fairmont", "parque", "plaza", "stanford"]
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "tools"))
import importlib.util  # noqa: E402

import numpy as np  # noqa: E402

spec = importlib.util.spec_from_file_location("genv", AQUI / "gen.py")
genv = importlib.util.module_from_spec(spec)
_argv = sys.argv
sys.argv = ["x"]
spec.loader.exec_module(genv)
sys.argv = _argv

inst = json.loads((AQUI / "instancias.json").read_text(encoding="utf-8"))["instancias"]
for _i in range(20):                       # `suelo` puede estar reescribiendo el fichero en este momento
    try:
        with np.load(RAIZ / "datos" / "base" / "suelo_final.npz") as _f:
            SUELO = _f["a"], float(_f["x0"]), float(_f["y1"]), float(_f["paso"])
        break
    except Exception:  # noqa: BLE001
        time.sleep(6)
eje = json.loads((RAIZ / "datos" / "eje.json").read_text(encoding="utf-8"))
OR, U = np.array(eje["origen"]), np.array(eje["u"])
NO = np.array([-U[1], U[0]])


def de_calle(s, t):
    return OR + s * U + t * NO


def cota(x, y):
    a, x0, y1, p = SUELO
    i = min(a.shape[0] - 1, max(0, int((y1 - y) / p)))
    j = min(a.shape[1] - 1, max(0, int((x - x0) / p)))
    return float(a[i, j])


def liso(nombre, color, rug=.9):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rug
    return m


def escena():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    mats = {n: genv.material(n, f, r, nn) for n, f, r, nn in (
        ("veg_corteza", "corteza.png", False, "corteza_n.png"), ("veg_hoja", "ramillos.png", True, "ramillos_n.png"),
        ("veg_fondo", "fondo.png", False, None), ("veg_lejos", "lejos.png", True, None))}
    mallas = {}

    def malla(nombre):
        if nombre not in mallas:
            antes = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(AQUI / f"{nombre}.glb"))
            o = [o for o in bpy.data.objects if o not in antes and o.type == "MESH"][0]
            for i, ms in enumerate(o.data.materials):
                o.data.materials[i] = mats[ms.name.split(".")[0]]
            o.data.color_attributes[0].name = "Col"          # el importador lo llama de otra forma
            mallas[nombre] = (o.data, None)
            bpy.data.objects.remove(o)
        return mallas[nombre][0]

    def pon(nombre, x, y, z, giro, esc):
        o = bpy.data.objects.new(nombre, malla(nombre))
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, math.radians(giro))
        o.scale = (esc,) * 3
        s.collection.objects.link(o)

    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (.45, .6, .85, 1)
    bg.inputs["Strength"].default_value = .9
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy, sol.data.color, sol.data.angle = 4.0, (1, .92, .8), math.radians(.5)
    az, al = math.radians(243), math.radians(39)
    d = Vector((math.sin(az) * math.cos(al), math.cos(az) * math.cos(al), math.sin(al)))
    sol.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    s.collection.objects.link(sol)
    s.render.engine = "CYCLES"
    s.cycles.samples = 24
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.cycles.transparent_max_bounces = 48
    s.render.resolution_x, s.render.resolution_y = 960, 540
    s.view_settings.view_transform = "AgX"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    return pon, cam


def terreno(cx, cy, radio, paso=1.5):
    n = int(2 * radio / paso) + 1
    v = [(cx - radio + i * paso, cy - radio + j * paso) for j in range(n) for i in range(n)]
    v = [(x, y, cota(x, y) - .005) for x, y in v]
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new("suelo")
    me.from_pydata(v, [], f)
    me.materials.append(liso("gris", (.18, .17, .155)))
    o = bpy.data.objects.new("suelo", me)
    bpy.context.scene.collection.objects.link(o)


def mira(cam, ojo, punto, fov):
    cam.location = ojo
    cam.rotation_euler = (Vector(punto) - Vector(ojo)).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(fov)


def vista(nombre):
    pon, cam = escena()
    if nombre == "modelos":
        orden = list(genv.ARBOL) + list(genv.MATA) + list(genv.SETO) + ["hiedra"]
        x = 0.0
        for k, m in enumerate(orden):
            r = genv.ARBOL[m]["R"] if m in genv.ARBOL else .9
            x += r + .4
            pon(m, x, 0, 0, 0, 1.0)
            x += r + .4
        me = bpy.data.meshes.new("p")
        me.from_pydata([(-20, -30, 0), (x + 20, -30, 0), (x + 20, 30, 0), (-20, 30, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(liso("g", (.2, .19, .17)))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("p", me))
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = x + 2
        mira(cam, (x / 2, -100, 14), (x / 2, 0, 6), 40)
        bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1920, 440
        bpy.context.scene.view_settings.view_transform = "Standard"
    elif nombre == "niveles":
        # cada modelo en sus tres niveles, para ver que no cambia de bulto ni de color
        for fila, m in enumerate(("platano_joven_a", "redondo_m", "frondoso_g")):
            for k, suf in enumerate(("", "_lod1", "_lod2")):
                pon(m + suf, k * 11.0 + fila * 36.0, 0, 0, 0, 1.0)
        for k, suf in enumerate(("", "_lod1", "_lod2")):
            for i in range(4):
                pon("seto_a" + suf, 108.0 + k * 5.5 + i, 0, 0, 0, 1.0)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 128
        mira(cam, (58, -100, 14), (58, 0, 4), 40)
        bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1920, 260
    else:
        ojo, punto, fov = {
            # el fotógrafo de la HAER: acera norte junto al Fairmont, mirando al este
            "fairmont": ((157, 8.0, 3.2), (240, 7.5, -3.0), 45),
            "parque": ((35, 6.0, 1.7), (33, 45, 3.0), 75),
            "plaza": ((612, -10, 1.7), (640, -45, 3.0), 75),
            "stanford": ((262, 3.0, 1.7), (275, -12.9, 3.0), 60),
        }[nombre]
        ex, ey = de_calle(ojo[0], ojo[1])
        px, py = de_calle(punto[0], punto[1])
        ze = cota(ex, ey)
        cx, cy = (ex + px) / 2, (ey + py) / 2
        terreno(cx, cy, 90)
        for m, lista in inst.items():
            for x, y, z, g, e in lista:
                if math.hypot(x - cx, y - cy) < 110:
                    pon(m, x, y, z, g, e)
        if nombre == "stanford":
            o_ = math.degrees(math.atan2(U[1], U[0]))
            a, b = de_calle(255, -12.93), de_calle(284, -12.93)
            me = bpy.data.meshes.new("muro")
            me.from_pydata([(a[0], a[1], cota(*a) - 3), (b[0], b[1], cota(*b) - 3), (b[0], b[1], cota(*b) + 14), (a[0], a[1], cota(*a) + 14)], [], [(0, 1, 2, 3)])
            me.materials.append(liso("piedra", (.5, .42, .3)))
            bpy.context.scene.collection.objects.link(bpy.data.objects.new("muro", me))
        pz = cota(px, py)
        zp = ze + ojo[2] + punto[2] if nombre == "fairmont" else pz + punto[2]
        mira(cam, (ex, ey, ze + ojo[2]), (px, py, zp if nombre != "fairmont" else ze + ojo[2] - 9), fov)
    bpy.context.scene.render.filepath = str(REN / f"veg_{nombre}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", nombre, flush=True)


for v in VISTAS:
    vista(v)
