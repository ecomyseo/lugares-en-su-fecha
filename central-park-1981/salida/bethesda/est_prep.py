"""Paso 4a (Blender): junta cada escaneo, lo baja a un intermedio y saca frente y lado para elegir giro y corte de pedestal.
blender -b -t 2 -P est_prep.py -- [nombre...]      intermedios y vistas en <scratch>"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from est_lista import FUENTES, GLB, TMP

arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TMP.mkdir(parents=True, exist_ok=True)
for nombre, uid in FUENTES.items():
    if nombre == "alicia" or (arg and nombre not in arg):    # alicia: alicia_reduce.py
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(GLB / f"{uid}.glb"), merge_vertices=nombre == "alicia")
    sc = bpy.context.scene
    mallas = [o for o in sc.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in mallas:
        o.select_set(True)
        if o.data.users > 1:
            o.data = o.data.copy()
    bpy.context.view_layer.objects.active = mallas[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(mallas) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    for o in list(sc.objects):
        if o != ob:
            bpy.data.objects.remove(o)
    n = len(ob.data.polygons)
    if n > 500000:
        m = ob.modifiers.new("d", "DECIMATE")
        m.ratio = 500000 / n
        bpy.ops.object.modifier_apply(modifier="d")
    pts = [v.co for v in ob.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    # normalizado: centrado en planta, pie en z=0, alto 1
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    k = 1.0 / (hi.z - lo.z)
    for v in ob.data.vertices:
        v.co = (v.co - c) * k
    ob.name = "alto"
    for img in bpy.data.images:
        if img.size[0] > 2048:
            img.scale(2048, 2048)
            img.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(TMP / f"{nombre}.blend"), compress=False)
    ancho = max((hi.x - lo.x) * k, (hi.y - lo.y) * k, 1.0)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ancho
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.color_type = "TEXTURE"
    sc.render.resolution_x = sc.render.resolution_y = 400
    for vista, pos, rot in (("f", (0, -9, .5), (1.5708, 0, 0)), ("l", (9, 0, .5), (1.5708, 0, 1.5708))):
        cam.location, cam.rotation_euler = pos, rot
        sc.render.filepath = str(TMP / f"{nombre}_{vista}.png")
        bpy.ops.render.render(write_still=True)
    print("LISTO", nombre, n, [round(x * k, 2) for x in (hi - lo)])
