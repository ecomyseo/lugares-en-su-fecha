"""blender -b -t 2 -P caballo.py : caballo de «Horse» de nikita (Sketchfab, CC BY) para los coches de la calle 59,
de pie, mirando a +x, con las herraduras en el suelo -> caballo(.glb, _lod1, _lod2), tex/caballo.png y su material."""
import json
import math
from pathlib import Path

import bpy
import numpy as np

AQUI = Path(__file__).parent
UID = "29a679df4a014b55a9476b520b430895"
origen = next(Path("D:/dev/verrazano-1980_dl/objaverse").rglob(UID + "*.glb"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(origen))
dg = bpy.context.evaluated_depsgraph_get()
V, caras, uvs, fuente = [], [], [], []
for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons) > 100]:
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    base = len(V)
    V += [tuple(o.matrix_world @ v.co) for v in me.vertices]
    capa = me.uv_layers.active.data if me.uv_layers.active else None
    img = None
    for s in o.material_slots:
        for n in s.material.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].is_linked:
                img = getattr(n.inputs["Base Color"].links[0].from_node, "image", None)
    print("OBJ", o.name, len(me.polygons), img and (img.name, img.size[:]), len(o.material_slots))
    for p in me.polygons:
        caras.append([base + i for i in p.vertices])
        uvs.append([tuple(capa[i].uv) if capa else (0, 0) for i in p.loop_indices])
        fuente.append(img)
    ev.to_mesh_clear()
V = np.array(V)
V -= (V.max(0) + V.min(0)) / 2
z0, h = V[:, 2].min(), np.ptp(V[:, 2])
tronco = V[(V[:, 2] > z0 + 0.35 * h) & (V[:, 2] < z0 + 0.65 * h), :2]
_, vec = np.linalg.eigh(np.cov((tronco - tronco.mean(0)).T))
e = vec[:, -1]                                            # eje largo del tronco
V[:, :2] = V[:, :2] @ np.array([e, (-e[1], e[0])]).T
V -= (V.max(0) + V.min(0)) / 2
arriba = V[V[:, 2] > np.percentile(V[:, 2], 97)]          # la cabeza
if arriba[:, 0].mean() < 0:
    V[:, :2] *= -1
V *= 2.1 / np.ptp(V[:, 2])
V[:, 2] -= V[:, 2].min()

# un atlas: cada imagen en una columna
imgs = []
for i in fuente:
    if i and i not in imgs:
        imgs.append(i)
lado = 1024
atlas = bpy.data.images.new("caballo", lado * max(1, len(imgs)), lado)
px = np.ones((lado, lado * max(1, len(imgs)), 4), np.float32) * (0.12, 0.07, 0.045, 1)
for k, i in enumerate(imgs):
    c = i.copy()
    c.scale(lado, lado)
    a = np.empty(lado * lado * 4, np.float32)
    c.pixels.foreach_get(a)
    px[:, k * lado:(k + 1) * lado] = a.reshape(lado, lado, 4)
px[..., 3] = 1
atlas.pixels.foreach_set(px.astype(np.float32).ravel())
atlas.filepath_raw = str(AQUI / "tex/caballo.png")
atlas.file_format = "PNG"
atlas.save()
n = max(1, len(imgs))
uvs = [[((u % 1.0 if u != 1 else 1) / n + (imgs.index(f) if f else 0) / n, v % 1.0 if v != 1 else 1) for u, v in uv]
       for uv, f in zip(uvs, fuente)]
for lod, objetivo in enumerate((9000, 2200, 500)):
    me = bpy.data.meshes.new("caballo")
    me.from_pydata(V.tolist(), [], caras)
    capa = me.uv_layers.new(name="UVMap").data
    for p, uv in zip(me.polygons, uvs):
        for j, l in enumerate(p.loop_indices):
            capa[l].uv = uv[j]
    me.materials.append(bpy.data.materials.get("mob_caballo") or bpy.data.materials.new("mob_caballo"))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("caballo", me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.001)
    bpy.ops.object.mode_set(mode="OBJECT")
    total = sum(len(p.vertices) - 2 for p in me.polygons)
    if total > objetivo:
        m = ob.modifiers.new("d", "DECIMATE")
        m.ratio = objetivo / total
    bpy.ops.export_scene.gltf(filepath=str(AQUI / ("caballo" + (f"_lod{lod}" if lod else "") + ".glb")), export_format="GLB",
                              use_selection=True, export_yup=True, export_apply=True, export_image_format="NONE")
    bpy.data.objects.remove(ob)
p = AQUI / "materiales_extra.json"
p.write_text(json.dumps({"mob_caballo": {"tipo": "opaco", "color": "tex/caballo.png", "rugosidad": 0.6, "metal": 0.0}}, indent=1))
(AQUI / "CREDITOS.md").write_text("# Créditos (mobiliario)\n\n- Personas: Microsoft Rocketbox Avatar Library, licencia MIT, "
                                  "https://github.com/microsoft/Microsoft-Rocketbox\n- Caballo: «Horse», nikita, CC BY, "
                                  f"https://sketchfab.com/3d-models/{UID}\n- Cartel de The Pond: foto de enero de 1981 "
                                  "(referencia 025, ver referencia/indice.json).\n", encoding="utf-8")
print("HECHO", np.ptp(V, axis=0).round(2))
