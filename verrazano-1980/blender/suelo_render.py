"""Vistas de comprobación del suelo (Cycles CPU).
    blender -b renders/suelo.blend -P blender/suelo_render.py -- vistas.json [nombres...]
"cenital" es una proyección ortogonal de 1520 x 1520 m para comparar con foto1996."""
import json
import math
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
vistas = json.load(open(args[0]))
solo = args[1:]
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 16
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.view_settings.view_transform = "Standard"
w = sc.world or bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.42, 0.55, 0.75, 1)
bg.inputs["Strength"].default_value = 0.65
sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sc.collection.objects.link(sol)
sol.data.energy, sol.data.color, sol.data.angle = 4.2, (1.0, 0.86, 0.66), 0.01
az, alt = math.radians(235), math.radians(24)
d = Vector((math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt)))
sol.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 20000

if not solo or "cenital" in solo:
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1520
    cam.location, cam.rotation_euler = (0, 0, 2000), (0, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 2000
    sc.cycles.samples = 8
    sc.render.filepath = "D:/dev/verrazano-1980/renders/suelo_cenital.png"
    bpy.ops.render.render(write_still=True)
cam.data.type = "PERSP"
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.cycles.samples = 20
for v in vistas:
    if solo and v["n"] not in solo:
        continue
    cam.data.lens = v["lente"]
    cam.location = v["p"]
    cam.rotation_euler = (Vector(v["m"]) - Vector(v["p"])).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"D:/dev/verrazano-1980/renders/suelo_{v['n']}.png"
    bpy.ops.render.render(write_still=True)
    print("VISTA", v["n"], flush=True)
