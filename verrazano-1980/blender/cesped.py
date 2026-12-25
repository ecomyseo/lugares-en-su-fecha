"""Matas de césped segado para las cercanías del jugador (las reparte AVHierba en tiempo de juego).
    blender -b -t 2 -P blender/cesped.py
Escribe salida/cesped/{mata_cerca_a,mata_cerca_b,mata_lejos_a,mata_lejos_b}.glb, instancias.json y materiales.json.
Color de vértice: R azar de la brizna (verde o seca), G altura 0-1, B claridad. La normal hacia arriba la pone el material."""
import json
import math
from pathlib import Path

import bpy
import numpy as np

SAL = Path("D:/dev/verrazano-1980/salida/cesped")
SAL.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new("cesped_brizna")
LADO = 1.05


def mata(nombre, n, semilla, ancho, segmentos):
    rng = np.random.default_rng(semilla)
    verts, caras, cols, uvs, nors = [], [], [], [], []
    # penachos: las briznas nacen agrupadas
    centros = rng.uniform(-LADO / 2, LADO / 2, (max(8, n // 9), 2))
    for k in range(n):
        c = centros[rng.integers(len(centros))]
        x, y = np.clip(c + rng.normal(0, 0.035, 2), -LADO / 2, LADO / 2)
        alto = float(np.clip(rng.normal(0.070, 0.018), 0.030, 0.125))
        w = ancho * rng.uniform(0.7, 1.25)
        a = rng.uniform(0, 2 * math.pi)
        dx, dy = math.cos(a), math.sin(a)                 # hacia dónde se dobla
        lx, ly = -dy, dx                                   # ancho de la hoja
        dobla = alto * rng.uniform(0.15, 0.95)
        azar, claro = rng.random(), rng.uniform(0.75, 1.0)
        i0 = len(verts)
        for s in range(segmentos + 1):
            t = s / segmentos
            px, py, pz = x + dx * dobla * t * t, y + dy * dobla * t * t, alto * (t - 0.18 * t * t * (dobla / alto))
            m = w / 2 * (1 - t ** 1.6)
            nn = np.array([-dx * 0.35, -dy * 0.35, 1.0])
            nn /= np.linalg.norm(nn)
            lados = ((-1, 0), (1, 1)) if s < segmentos else ((0, 0.5),)
            for lado, u in lados:
                verts.append((px + lx * m * lado, py + ly * m * lado, pz))
                cols.append((azar, t, claro, 1.0))
                uvs.append((u, t))
                nors.append(tuple(nn))
        for s in range(segmentos):
            b = i0 + s * 2
            if s < segmentos - 1:
                caras.append((b, b + 1, b + 3, b + 2))
            else:
                caras.append((b, b + 1, b + 2))
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    me.materials.append(mat)
    # primero se crean las dos capas y luego se piden: crear una mueve la otra de sitio y la referencia vieja corrompe la memoria
    me.uv_layers.new(name="UVMap")
    me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    idx = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", idx)
    me.uv_layers["UVMap"].data.foreach_set("uv", np.array(uvs, np.float32)[idx].ravel())
    me.color_attributes["Col"].data.foreach_set("color", np.array(cols, np.float32)[idx].ravel())
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(SAL / f"{nombre}.glb"), use_selection=True, export_yup=True, export_image_format="NONE",
                              export_vertex_color="ACTIVE", export_normals=True, export_apply=False)
    print(nombre, sum(len(p.vertices) - 2 for p in me.polygons), "triángulos")


mata("mata_cerca_a", 330, 1, 0.0058, 2)
mata("mata_cerca_b", 330, 2, 0.0058, 2)
mata("mata_lejos_a", 170, 3, 0.0125, 1)
mata("mata_lejos_b", 170, 4, 0.0125, 1)
info = {"lods": 1, "colision": "ninguna", "sombra": False, "distancia_max": 30}
nombres = ("mata_cerca_a", "mata_cerca_b", "mata_lejos_a", "mata_lejos_b")
(SAL / "instancias.json").write_text(json.dumps({"mallas": {n: info for n in nombres}, "instancias": {}}), encoding="utf-8")
(SAL / "materiales.json").write_text(json.dumps({"cesped_brizna": {"tipo": "hierba"}}), encoding="utf-8")
