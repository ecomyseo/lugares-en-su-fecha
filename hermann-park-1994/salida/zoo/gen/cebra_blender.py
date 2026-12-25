"""Blender: la cebra en tres niveles (unos 12.000 / 4.000 / 1.000 triángulos) con sus UV y su textura de rayas.

    blender -b -t 2 --factory-startup -P cebra_blender.py

Sale gen/animales/cebra.npz (V<n>, F<n>, UV<n> por esquina) y tex/cebra.png.
"""
import glob
from pathlib import Path

import bpy
import numpy as np

SAL = Path("D:/dev/hermann-park-1994/salida/zoo")
f = glob.glob("D:/dev/verrazano-1980_dl/objaverse/glb/2546097d*.glb")[0]
datos, imagen = {}, None
for nivel, tope in enumerate((12300, 4000, 1000)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    bpy.context.scene.frame_set(int(bpy.context.scene.frame_start))
    mallas = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("Icosphere")]
    total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mallas)
    VV, FF, UU, n0 = [], [], [], 0
    for o in mallas:
        w = o.modifiers.new("s", "WELD")
        w.merge_threshold = 1e-4 * max(o.dimensions)
        if total > tope:
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = tope / total
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        me.calc_loop_triangles()
        V = np.array([ev.matrix_world @ v.co for v in me.vertices])
        uv = np.array([d.uv for d in me.uv_layers.active.data])
        for t in me.loop_triangles:
            FF.append([v + n0 for v in t.vertices])
            UU.append(uv[list(t.loops)])
        if imagen is None:
            mat = me.materials[me.loop_triangles[0].material_index]
            tex = [n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB"]
            imagen = tex[0]
            ancho, alto = imagen.size
            px = np.empty(ancho * alto * 4, np.float32)
            imagen.pixels.foreach_get(px)
            out = bpy.data.images.new("cebra", ancho, alto, alpha=False)
            px[3::4] = 1
            out.pixels.foreach_set(px)
            if max(ancho, alto) > 1024:
                out.scale(1024, 1024)
            out.filepath_raw = str(SAL / "tex" / "cebra.png")
            out.file_format = "PNG"
            out.save()
            print("TEXTURA", ancho, alto, "materiales", len(me.materials))
        VV.append(V)
        n0 += len(V)
        ev.to_mesh_clear()
    datos[f"V{nivel}"], datos[f"F{nivel}"], datos[f"UV{nivel}"] = np.concatenate(VV), np.array(FF), np.array(UU)
    print("CEBRA nivel", nivel, len(FF))
np.savez_compressed(SAL / "gen" / "animales" / "cebra.npz", **datos)
