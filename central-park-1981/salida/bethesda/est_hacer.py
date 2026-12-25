"""Paso 4b (Blender): de cada escaneo, malla reducida de alto 1 (pie en z=0, mirando a +x), normal y tono horneados -> <tmp>/<n>_bajo.blend
y <tmp>/<n>_col.png; tex/est_<n>_n.png.    blender -b -t 2 -P est_hacer.py -- [nombre...]"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
from est_lista import FUENTES, TMP

# giro (grados) hasta mirar a +x; corte = fracción de la altura que se quita por abajo (pedestal del original)
CFG = {"alicia": (90, 0.0, 30000), "andersen": (90, 0.47, 18000), "schiller": (180, 0.06, 16000), "mommsen": (-90, 0.07, 16000),
       "taine": (90, 0.41, 16000), "amerind": (90, 0.0, 16000), "aguila": (90, 0.0, 14000), "husky": (90, 0.0, 14000),
       "napoleon": (90, 0.04, 22000), "marco": (0, 0.385, 22000), "angel": (90, 0.07, 18000), "soldado": (90, 0.05, 16000)}
(AQUI / "tex").mkdir(exist_ok=True)
arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def borra_caras(ob, fuera):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if fuera(f.calc_center_median())], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def limites(ob):
    pts = [v.co for v in ob.data.vertices]
    return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))


def normaliza(ob):
    lo, hi = limites(ob)
    ob.data.transform(Matrix.Scale(1.0 / (hi.z - lo.z), 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))


for nombre in FUENTES:
    if arg and nombre not in arg:
        continue
    bpy.ops.wm.open_mainfile(filepath=str(TMP / f"{nombre}.blend"))
    sc = bpy.context.scene
    alto = bpy.data.objects["alto"]
    for o in list(sc.objects):
        if o != alto:
            bpy.data.objects.remove(o)
    giro, corte, meta = CFG[nombre]
    if nombre == "husky":       # el perro es lo más alto de un paisaje: se recorta alrededor de su punta
        top = max((v.co for v in alto.data.vertices), key=lambda p: p.z).copy()
        borra_caras(alto, lambda c: math.hypot(c.x - top.x, c.y - top.y) > 0.7 or c.z < top.z - 0.5)
    if nombre == "alicia":      # fuera el suelo de la plaza
        borra_caras(alto, lambda c: c.z < 0.085 or math.hypot(c.x, c.y) > 0.85)
    if corte:
        borra_caras(alto, lambda c: c.z < corte)
    normaliza(alto)
    alto.data.transform(Matrix.Rotation(math.radians(giro), 4, "Z"))

    bajo = alto.copy()
    bajo.data = alto.data.copy()
    bajo.name = "bajo"
    sc.collection.objects.link(bajo)
    bpy.ops.object.select_all(action="DESELECT")
    bajo.select_set(True)
    bpy.context.view_layer.objects.active = bajo
    bm = bmesh.new()
    bm.from_mesh(bajo.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0006)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(bajo.data)
    bm.free()
    if bajo.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    n = len(bajo.data.polygons)
    if n > meta:
        m = bajo.modifiers.new("d", "DECIMATE")
        m.ratio = meta / n
        bpy.ops.object.modifier_apply(modifier="d")
    if len(bajo.data.polygons) > meta * 1.5:         # escaneos a trozos sueltos: se funden antes de reducir
        bajo.data.remesh_voxel_size = 0.0065 if nombre == "alicia" else 0.0045
        bpy.ops.object.voxel_remesh()
        m = bajo.modifiers.new("d2", "DECIMATE")
        m.ratio = min(1.0, meta / (len(bajo.data.polygons) * 2))
        bpy.ops.object.modifier_apply(modifier="d2")
    bajo.data.polygons.foreach_set("use_smooth", [True] * len(bajo.data.polygons))
    while bajo.data.uv_layers:
        bajo.data.uv_layers.remove(bajo.data.uv_layers[0])
    bajo.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")

    mat = bpy.data.materials.new("beth_est_" + nombre)
    mat.use_nodes = True
    bajo.data.materials.clear()
    bajo.data.materials.append(mat)
    nodo = mat.node_tree.nodes.new("ShaderNodeTexImage")
    mat.node_tree.nodes.active = nodo
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 2
    sc.render.bake.use_selected_to_active = True
    sc.render.bake.cage_extrusion = 0.012
    sc.render.bake.max_ray_distance = 0.035
    sc.render.bake.margin = 8
    alto.select_set(True)
    for tipo, ruta in (("NORMAL", AQUI / "tex" / f"est_{nombre}_n.png"), ("DIFFUSE", TMP / f"{nombre}_col.png")):
        img = bpy.data.images.new(tipo, 1024, 1024, alpha=False)
        if tipo == "NORMAL":
            img.colorspace_settings.name = "Non-Color"
            img.generated_color = (0.5, 0.5, 1.0, 1.0)
        nodo.image = img
        if tipo == "DIFFUSE":
            for m in alto.data.materials:       # metal a cero para que el difuso no salga negro
                if m and m.use_nodes:
                    for x in m.node_tree.nodes:
                        if x.type == "BSDF_PRINCIPLED":
                            for l in list(x.inputs["Metallic"].links):
                                m.node_tree.links.remove(l)
                            x.inputs["Metallic"].default_value = 0.0
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
        else:
            bpy.ops.object.bake(type="NORMAL")
        img.filepath_raw = str(ruta)
        img.file_format = "PNG"
        img.save()
    bpy.data.objects.remove(alto)
    bpy.ops.wm.save_as_mainfile(filepath=str(TMP / f"{nombre}_bajo.blend"))
    lo, hi = limites(bajo)
    print("LISTO", nombre, len(bajo.data.polygons), [round(x, 2) for x in hi - lo])
