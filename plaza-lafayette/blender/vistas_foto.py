"""Renderiza plaza.blend desde las cámaras calculadas para cada captura (a media resolución).

Uso: blender -b plaza.blend -P vistas_foto.py -- <camaras.json> <carpeta_salida> <muestras> [nombres]
"""
import json
import math
import sys

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
CAMARAS = json.load(open(ARGS[0], encoding="utf-8"))
escena = bpy.context.scene
escena.cycles.samples = int(ARGS[2])
cam = escena.camera
for nombre, c in CAMARAS.items():
    if len(ARGS) > 3 and nombre not in ARGS[3].split(","):
        continue
    rumbo, cabeceo = math.radians(c["rumbo"]), math.radians(c["cabeceo"])
    frente = Vector((math.cos(cabeceo) * math.cos(rumbo), math.cos(cabeceo) * math.sin(rumbo), math.sin(cabeceo)))
    cam.location = c["pos"]
    cam.rotation_euler = frente.to_track_quat("-Z", "Y").to_euler()
    cam.data.shift_x = cam.data.shift_y = 0
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.lens = cam.data.sensor_width / 2 / math.tan(math.radians(c["campo"]) / 2)
    escena.render.resolution_x, escena.render.resolution_y = c["tam"][0] // 2, c["tam"][1] // 2
    escena.render.filepath = f"{ARGS[1]}/{nombre}_blender.png"
    bpy.ops.render.render(write_still=True)
    print("RENDER", nombre)
