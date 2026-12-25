"""blender -b -P exportar_glb.py : _trabajo/geo_lod*.pkl -> <malla>[_lodN].glb, instancias.json, materiales.json, puente.blend."""
import json
import pickle
from pathlib import Path

import bpy
import numpy as np

AQUI = Path(__file__).parent
TRA = AQUI / "_trabajo"
meta = json.loads((TRA / "meta.json").read_text(encoding="utf-8"))


def lin(c):
    return [round(((v / 255 + 0.055) / 1.055) ** 2.4, 4) for v in c]


MATS = {
    "acero": {"tipo": "opaco", "color": "tex/acero.png", "normal": "tex/acero_n.png", "rugosidad": 0.55, "metal": 0.15},
    "cable": {"tipo": "opaco", "color": lin((152, 160, 160)), "rugosidad": 0.45, "metal": 0.3},
    "pendola": {"tipo": "opaco", "color": lin((108, 115, 117)), "rugosidad": 0.5, "metal": 0.3},
    "rejilla": {"tipo": "opaco", "color": lin((88, 92, 90)), "rugosidad": 0.7, "metal": 0.3},
    "hueco": {"tipo": "opaco", "color": lin((34, 36, 38)), "rugosidad": 0.8, "metal": 0.0},
    "hormigon": {"tipo": "opaco", "color": "tex/hormigon.png", "normal": "tex/hormigon_n.png", "rugosidad": 0.9, "metal": 0.0},
    "firme": {"tipo": "opaco", "color": "tex/firme.png", "rugosidad": 0.92, "metal": 0.0},
    "escollera": {"tipo": "opaco", "color": "tex/escollera.png", "normal": "tex/escollera_n.png", "rugosidad": 0.95, "metal": 0.0},
    "rotulo": {"tipo": "opaco", "color": "tex/rotulos.png", "rugosidad": 0.5, "metal": 0.0},
    "luz": {"tipo": "opaco", "color": lin((206, 214, 214)), "rugosidad": 0.2, "metal": 0.0},
    "baliza": {"tipo": "emisivo", "color": lin((190, 22, 16)), "rugosidad": 0.4, "metal": 0.0},
    "luz_farola": {"tipo": "opaco", "color": lin((178, 186, 184)), "rugosidad": 0.12, "metal": 0.0},
    "baranda": {"tipo": "hilo", "color": lin((124, 131, 132)), "rugosidad": 0.5, "metal": 0.0},
    "hormigon_t": {"tipo": "opaco", "color": "tex/hormigon.png", "normal": "tex/hormigon_n.png", "rugosidad": 0.9, "metal": 0.0},
}
for _n in ("torre", "torre_b", "celosia", "cartela", "fondo", "anclaje", "pilar"):      # las pinta tools/puente_foto.py
    MATS[_n] = {"tipo": "opaco", "color": f"tex/{_n}.png", "normal": f"tex/{_n}_n.png", "rugosidad": 0.7, "metal": 0.0}


def material(n):
    if n in bpy.data.materials:
        return bpy.data.materials[n]
    d = MATS[n]
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = d["rugosidad"]
    b.inputs["Metallic"].default_value = d["metal"]
    if isinstance(d["color"], str):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(AQUI / d["color"]))
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*d["color"], 1)
    if "normal" in d:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(AQUI / d["normal"]))
        t.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if d["tipo"] == "emisivo":
        b.inputs["Emission Color"].default_value = (*d["color"], 1)
        b.inputs["Emission Strength"].default_value = 2.0
    return m


def redondas(me, v, g):
    """Cada cara trae sus vértices, así que «suave» no basta: la normal de un vértice es la media de las caras suaves que se tocan en ese punto."""
    s = np.array(g["s"], bool)
    if not s.any():
        return
    n = len(me.polygons)
    normal, ini, tot = np.empty(n * 3), np.empty(n, int), np.empty(n, int)
    me.polygons.foreach_get("normal", normal)
    me.polygons.foreach_get("loop_start", ini)
    me.polygons.foreach_get("loop_total", tot)
    normal = normal.reshape(-1, 3)
    cara = np.repeat(np.arange(n), tot)
    vert = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", vert)
    mat = np.array([hash(m) for m in g["m"]])[cara]
    sale = normal[cara].copy()
    si = np.where(s[cara])[0]
    clave = np.column_stack([np.round(v[vert[si]] * 500).astype(np.int64), mat[si]])
    _, inv = np.unique(clave, axis=0, return_inverse=True)
    inv = inv.ravel()
    suma = np.zeros((inv.max() + 1, 3))
    np.add.at(suma, inv, normal[cara[si]])
    m = suma[inv]
    largo = np.linalg.norm(m, axis=1, keepdims=True)
    sale[si] = np.where(largo > 0.2, m / np.maximum(largo, 1e-9), sale[si])
    me.normals_split_custom_set(sale.tolist())


def malla(nombre, g):
    o = np.array(g["o"], float)
    v = np.array(g["v"], float)
    if nombre.startswith("ancl"):                     # piezas en coordenadas de mundo: origen propio
        o = np.array([*np.round((v[:, :2].min(0) + v[:, :2].max(0)) / 2), 0.0])
        v = v - o
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v.tolist(), [], g["f"])
    nombres = sorted(set(g["m"]))
    for n in nombres:
        me.materials.append(material(n))
    idx = {n: i for i, n in enumerate(nombres)}
    me.polygons.foreach_set("material_index", [idx[n] for n in g["m"]])
    me.polygons.foreach_set("use_smooth", g["s"])
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", np.array(g["uv"], np.float32).ravel())
    me.update()
    redondas(me, v, g)
    return bpy.data.objects.new(nombre, me), o


bpy.ops.wm.read_factory_settings(use_empty=True)
for viejo in AQUI.glob("*.glb"):
    viejo.unlink()
ins = {"mallas": {}, "instancias": {}}
for lod in range(3):
    with open(TRA / f"geo_lod{lod}.pkl", "rb") as f:
        geom = pickle.load(f)
    col = bpy.data.collections.new(f"lod{lod}")
    bpy.context.scene.collection.children.link(col)
    for nombre, g in geom.items():
        ob, o = malla(nombre, g)
        ob.name = nombre if lod == 0 else f"{nombre}_lod{lod}"
        col.objects.link(ob)
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        archivo = nombre + ("" if lod == 0 else f"_lod{lod}") + ".glb"
        bpy.ops.export_scene.gltf(filepath=str(AQUI / archivo), export_format="GLB", use_selection=True, export_yup=True,
                                  export_image_format="NONE", export_apply=True)
        if lod == 0:
            grupo = nombre.split("_")[0]
            ins["mallas"][nombre] = {"lods": 3, "colision": {"cab": "ninguna", "pil": "caja"}.get(grupo, "compleja"),
                                     "sombra": True, "distancia_max": 0}
            if nombre == "torre":
                t = meta["torre"]
                ins["instancias"][nombre] = [[*np.round(t[k], 3).tolist(), 0.0, round(t["ang"], 4), 1.0] for k in ("T1", "T2")]
            else:
                ins["instancias"][nombre] = [[*o.tolist(), 0.0, 1.0]]
        ob["origen"] = o.tolist()
    for nombre in ins["mallas"]:
        if nombre not in geom:
            print("AVISO falta en lod", lod, nombre)
(AQUI / "instancias.json").write_text(json.dumps(ins, indent=1), encoding="utf-8")
if not (AQUI / "materiales.json").exists():             # el bueno es el fotográfico (tools/puente_foto.py): no se pisa
    (AQUI / "materiales.json").write_text(json.dumps(MATS, indent=1), encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(TRA / "puente.blend"))
tam = sum(p.stat().st_size for p in AQUI.glob("*.glb"))
print("GLB", len(list(AQUI.glob("*.glb"))), round(tam / 1e6, 1), "MB")
