"""blender -b -P blender/ver_glb.py -- carpeta_salida fichero.glb [fichero.glb...]

Dos vistas de cada modelo descargado y su ficha técnica: medidas, triángulos, materiales con su textura y piezas."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

arg = sys.argv[sys.argv.index("--") + 1:]
sal = Path(arg[0])
sal.mkdir(parents=True, exist_ok=True)
for f in map(Path, arg[1:]):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    try:
        bpy.ops.import_scene.gltf(filepath=str(f))
    except Exception as e:
        print("FICHA", f.stem, "no se abre:", str(e)[:200])
        continue
    mallas = [o for o in sc.objects if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in mallas for c in o.bound_box]
    lo, hi = Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
    mats = {}
    for o in mallas:
        o.data.calc_loop_triangles()
        for t in o.data.loop_triangles:
            m = o.material_slots[t.material_index].material if o.material_slots else None
            k = m.name if m else "-"
            mats[k] = mats.get(k, 0) + 1
    texturas = {}
    for m in bpy.data.materials:
        if m.use_nodes:
            texturas[m.name] = [f"{n.image.name[:24]} {n.image.size[0]}x{n.image.size[1]}" for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
    ficha = {"uid": f.stem, "lo": [round(v, 3) for v in lo], "hi": [round(v, 3) for v in hi], "objetos": len(mallas), "tri": sum(mats.values()),
             "materiales": {k: [v, texturas.get(k, [])] for k, v in sorted(mats.items(), key=lambda x: -x[1])},
             "nombres": [o.name for o in mallas][:40]}
    (sal / f"{f.stem}.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=1), encoding="utf-8")
    c, r = (lo + hi) / 2, (hi - lo).length / 2
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.72, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
    luz = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    luz.data.energy = 3
    luz.rotation_euler = (0.9, 0.2, 0.6)
    sc.collection.objects.link(luz)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.lens = 50
    cam.data.clip_start, cam.data.clip_end = r * 0.01, r * 50
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples = 8
    sc.render.resolution_x, sc.render.resolution_y = 720, 440
    sc.render.image_settings.file_format = "JPEG"
    for i, az in enumerate((35, 215)):
        d = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0.32)).normalized()
        cam.location = c + d * r * 2.75
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(sal / f"{f.stem}_{i}.jpg")
        bpy.ops.render.render(write_still=True)
    print("FICHA", f.stem, ficha["tri"], "tri", [round(b - a, 2) for a, b in zip(lo, hi)], {k: v[0] for k, v in ficha["materiales"].items()})
