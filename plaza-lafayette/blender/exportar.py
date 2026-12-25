"""Saca de plaza.blend las piezas para Unreal: GLB por pieza + instancias.json.

Uso: blender -b plaza.blend -P exportar.py -- <carpeta_salida> <carpeta_texturas>
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

SALIDA, TEX = sys.argv[sys.argv.index("--") + 1:][:2]
escena = bpy.context.scene


def aplanar_materiales():
    """glTF no entiende los nodos de relieve ni los materiales procedurales: color o textura directos."""
    colores = {"corteza": None, "hoja": (0.09, 0.16, 0.035), "hoja_magnolia": (0.022, 0.065, 0.014),
               "hoja_platano": (0.11, 0.2, 0.03), "hoja_copa": (0.028, 0.075, 0.014)}
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nombre = m.name.split(".")[0]
        nt = m.node_tree
        if nombre == "corteza" and not any(n.type == "TEX_IMAGE" for n in nt.nodes):
            nt.nodes.clear()
            sal = nt.nodes.new("ShaderNodeOutputMaterial")
            b = nt.nodes.new("ShaderNodeBsdfPrincipled")
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(f"{TEX}/corteza.png", check_existing=True)
            b.inputs["Roughness"].default_value = 0.95
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            nt.links.new(b.outputs["BSDF"], sal.inputs["Surface"])
        elif nombre in colores and colores[nombre]:
            nt.nodes.clear()
            sal = nt.nodes.new("ShaderNodeOutputMaterial")
            b = nt.nodes.new("ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value = (*colores[nombre], 1)
            nt.links.new(b.outputs["BSDF"], sal.inputs["Surface"])


def uv_corteza(me):
    """Los tubos no traen UV: se proyectan en cilindro."""
    if me.uv_layers:
        return
    capa = me.uv_layers.new(name="UVMap")
    for pol in me.polygons:          # proyección en caja: cada cara por su lado, sin estirar la corteza
        de_lado = abs(pol.normal.x) > abs(pol.normal.y)
        for li in pol.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            capa.data[li].uv = ((v.y if de_lado else v.x) * 0.9, v.z * 0.6)


def exportar(objetos, nombre):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objetos:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objetos[0]
    bpy.ops.export_scene.gltf(filepath=f"{SALIDA}/{nombre}.glb", export_format="GLB", use_selection=True,
                              export_apply=True, export_yup=True)


def unir(origenes, nombre):
    """Copia y funde varias mallas en un solo objeto (un solo asset en Unreal)."""
    copias = []
    for o in origenes:
        c = bpy.data.objects.new(o.name + "_x", o.data.copy())
        c.matrix_world = o.matrix_basis.copy()
        escena.collection.objects.link(c)
        copias.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in copias:
        c.select_set(True)
    bpy.context.view_layer.objects.active = copias[0]
    if len(copias) > 1:
        bpy.ops.object.join()
    res = bpy.context.view_layer.objects.active
    res.name = res.data.name = nombre
    return res


def tarjeta(nombre, textura, lado):
    """Tres planos cruzados con la textura recortada: un ramillete barato."""
    v, f, uv = [], [], []
    for eje in (Matrix.Identity(3), Matrix.Rotation(math.pi / 2, 3, "X"), Matrix.Rotation(math.pi / 2, 3, "Y")):
        base = len(v)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(eje @ Vector((x * lado / 2, y * lado / 2, 0)))
        f.append(tuple(range(base, base + 4)))
        uv += [(0, 0), (1, 0), (1, 1), (0, 1)]
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v, [], f)
    capa = me.uv_layers.new(name="UVMap")
    capa.data.foreach_set("uv", [c for par in uv for c in par])
    m = bpy.data.materials.new("m_" + nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(f"{TEX}/{textura}.png", check_existing=True)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    r = nt.nodes.new("ShaderNodeMath")
    r.operation = "ROUND"                      # así el glTF sale con alfa recortado (MASK)
    nt.links.new(t.outputs["Alpha"], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.75
    m.use_backface_culling = False
    me.materials.append(m)
    o = bpy.data.objects.new(nombre, me)
    escena.collection.objects.link(o)
    return o


aplanar_materiales()
for me in bpy.data.meshes:
    if me.materials and me.materials[0] and me.materials[0].name.startswith("corteza"):
        uv_corteza(me)

manifiesto = {"estaticos": [], "plantillas": {}, "instancias": {}}
fijos = [o for o in escena.collection.objects if o.type == "MESH"]
exportar(fijos, "estatico")
manifiesto["estaticos"].append("estatico")

for nombre in ("farola", "farola3", "farola_parque", "bolardo", "banco", "papelera", "cartel", "senal",
               "aspidistra0", "aspidistra1", "aspidistra2", "mata_seto", "mata_seto_claro", "hojarasca0", "hojarasca1",
               "hojarasca2", "hierba0", "hierba1", "hierba2"):
    if nombre not in bpy.data.collections:
        print("SIN USO", nombre)
        continue
    o = unir(list(bpy.data.collections[nombre].objects), "p_" + nombre)
    exportar([o], nombre)
    manifiesto["plantillas"][nombre] = {"malla": nombre, "hojas": [], "tarjeta": None}

# madera de los árboles, troceada por zonas; cada trozo es una malla
manifiesto["madera"] = []
for o in list(bpy.data.collections["arbolado"].objects):
    exportar([o], o.name)
    manifiesto["madera"].append(o.name)

# hojas: una tarjeta por ramillete, agrupadas por zonas y por especie
manifiesto["follaje"] = {}
with open(os.path.join(os.path.dirname(SALIDA.rstrip("/\\")), "follaje.json"), encoding="utf-8") as fh:
    for x, y, z, rx, ry, rz, e, especie in json.load(fh):
        clave = f"{('roble', 'magnolia', 'platano', 'copa')[int(especie)]}_{int((x + 135) // 90)}{int((y + 135) // 90)}"
        manifiesto["follaje"].setdefault(clave, []).append([x, y, z, rx, ry, rz, e])

exportar([tarjeta("hoja_roble", "hojas_roble", 1.05)], "hoja_roble")
exportar([tarjeta("hoja_magnolia", "hojas_magnolia", 1.1)], "hoja_magnolia")
exportar([tarjeta("hoja_platano", "hojas_platano", 1.15)], "hoja_platano")
exportar([tarjeta("hoja_copa", "hojas_copa", 1.05)], "hoja_copa")

for e in escena.collection.objects:
    if e.type == "EMPTY" and e.instance_collection:
        manifiesto["instancias"].setdefault(e.instance_collection.name, []).append(
            [round(e.location.x, 2), round(e.location.y, 2), round(e.location.z, 2),
             round(e.rotation_euler.z, 3), round(abs(e.scale.x), 3), round(abs(e.scale.y), 3), round(e.scale.z, 3)])
manifiesto["materiales"] = {}
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b:
        continue
    entrada = b.inputs["Base Color"]
    nodo = entrada.links[0].from_node if entrada.is_linked else None
    textura = nodo.image.filepath.replace("\\", "/").split("/")[-1][:-4] if nodo and nodo.type == "TEX_IMAGE" else None
    manifiesto["materiales"].setdefault(m.name.split(".")[0], {
        "textura": textura, "color": [1, 1, 1] if textura else list(entrada.default_value)[:3],
        "rugoso": b.inputs["Roughness"].default_value, "metal": b.inputs["Metallic"].default_value,
        "hoja": b.inputs["Alpha"].is_linked})
manifiesto["salida"] = list((escena.camera.location.x, escena.camera.location.y))
with open(f"{SALIDA}/instancias.json", "w", encoding="utf-8") as f:
    json.dump(manifiesto, f)
print("EXPORTADO", {k: len(v) for k, v in manifiesto["instancias"].items()},
      "| madera", len(manifiesto["madera"]), "| hojas", sum(map(len, manifiesto["follaje"].values())))
