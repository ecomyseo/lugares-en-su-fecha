"""Modelos de los árboles del North End: varias formas por especie, con el generador de Central Park 1981 (solo lectura).

    blender -b -t 2 --factory-startup -P salida/arboles/modelos.py -- [nombres...]
Después: python -X utf8 salida/arboles/gen.py (monta las estampas de lejos y coloca).
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

SAL = Path(__file__).resolve().parent
CP = Path("D:/dev/central-park-1981/salida/arboles/gen.py")
g = {"__name__": "cp", "__file__": str(SAL / "_base.py")}
exec(compile(CP.read_text(encoding="utf-8"), str(CP), "exec"), g)

B = g["ESP"]


def forma(base, **k):
    return dict(B[base], **k)


# H alto, R radio de copa, r radio del tronco, hb cruz (m)
ESP = {
    # Paul Revere Mall: tilos de hoja pequeña, en hilera, cruz alta para pasar debajo
    "tilo_a": forma("tilo", H=12.0, R=4.0, r=.24, hb=3.2, n=2300, ramas=9),
    "tilo_b": forma("tilo", H=10.8, R=3.5, r=.21, hb=2.9, n=2000, ramas=8),
    "tilo_c": forma("tilo", H=13.0, R=4.4, r=.28, hb=3.5, n=2500, ramas=11, forma="redonda"),
    "tilo_d": forma("tilo", H=11.4, R=3.2, r=.19, hb=3.0, n=1900, ramas=10),
    "tilo_e": forma("tilo", H=12.6, R=3.8, r=.26, hb=3.4, n=2300, ramas=7, forma="redonda"),
    # Copp's Hill Terrace: tilo plateado
    "plata_a": forma("tilo_plata", H=13.0, R=5.0, r=.30, hb=2.6, n=2500),
    "plata_b": forma("tilo_plata", H=11.0, R=4.0, r=.20, hb=2.3, n=2100, ramas=8),
    "plata_c": forma("tilo_plata", H=14.5, R=5.6, r=.38, hb=2.9, n=2700, ramas=11),
    # Copp's Hill Burying Ground: fresno blanco, tilo americano, castaño de Indias
    "fresno_a": forma("fresno", H=19.0, R=7.0, r=.44, hb=4.2, n=1500),
    "fresno_b": forma("fresno", H=17.0, R=6.0, r=.34, hb=3.6, n=1300, ramas=6),
    "fresno_c": forma("fresno", H=21.0, R=7.6, r=.52, hb=4.8, n=1650, ramas=8),
    "americano_a": forma("tilo", H=18.0, R=6.4, r=.45, hb=3.6, n=2900, ramas=11, lado=.80),
    "americano_b": forma("tilo", H=16.0, R=5.6, r=.38, hb=3.2, n=2600, ramas=9, lado=.80, forma="redonda"),
    "castano_a": forma("haya", H=15.0, R=6.2, r=.44, hb=2.6, n=2700, hojas=[5, 7], corteza=3),
    # arce real
    "arce_a": forma("arce", H=12.0, R=5.0, r=.26, hb=2.6, n=2300),
    "arce_b": forma("arce", H=10.0, R=4.0, r=.19, hb=2.2, n=1900, ramas=6),
    "arce_c": forma("arce", H=13.5, R=5.8, r=.32, hb=3.0, n=2600, ramas=8),
    # solares y patios: ailanto
    "ailanto_a": forma("ailanto", H=9.0, R=3.6, r=.16, hb=2.4, n=1200),
    "ailanto_b": forma("ailanto", H=7.0, R=2.8, r=.11, hb=1.8, n=900, ramas=4),
    "ailanto_c": forma("ailanto", H=11.0, R=4.2, r=.21, hb=3.0, n=1400, ramas=6),
    # jardín de St. Leonard: sauce llorón
    "sauce_a": forma("sauce", H=10.0, R=5.0, r=.32, hb=2.0, n=2400),
    # calles y parques plantados en los setenta
    "gleditsia_a": forma("gleditsia", H=8.0, R=3.6, r=.13, hb=2.8, n=1100),
    "gleditsia_b": forma("gleditsia", H=7.0, R=3.0, r=.11, hb=2.5, n=900, ramas=5),
    "gleditsia_c": forma("gleditsia", H=9.0, R=4.1, r=.16, hb=3.0, n=1300, ramas=7),
    "platano_a": forma("platano", H=11.0, R=4.4, r=.20, hb=3.2, n=2000, lado=.85),
    "platano_b": forma("platano", H=9.0, R=3.6, r=.15, hb=2.8, n=1600, lado=.80, ramas=5),
    "platano_c": forma("platano", H=15.0, R=6.2, r=.30, hb=4.0, n=2700),
    # ciruelos y cerezos de la terraza
    "cerezo_a": forma("cerezo", H=6.5, R=3.6, r=.19, hb=1.5, n=1500),
    "cerezo_b": forma("cerezo", H=5.6, R=3.0, r=.14, hb=1.3, n=1200, ramas=5),
    # pino rojo de la terraza
    "pino_a": forma("pino", H=10.0, R=3.0, r=.20, hb=2.8, n=1500),
    "pino_b": forma("pino", H=8.0, R=2.6, r=.15, hb=2.2, n=1200, ramas=18),
    # mata y seto
    "mata": forma("arbusto", H=1.8, R=1.2, hojas=[1], atlas=1),
    "seto": forma("seto", H=1.0, R=.7, hojas=[10], atlas=1),
}
ORDEN = list(ESP)
SIN_LEJOS = ("mata", "seto")
g.update(ESP=ESP, ORDEN=ORDEN, AQUI=SAL, TRA=SAL / "_trabajo")

SOLO = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TRA = SAL / "_trabajo"
TRA.mkdir(exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
material, Malla = g["material"], g["Malla"]
mats = [material("arb_corteza", "corteza.png", False, "corteza_n.png", "corteza_r.png"),
        material("arb_hoja", "hojas.png", True, "hojas_n.png"),
        material("arb_hoja2", "hojas2.png", True, "hojas2_n.png")]
lejos = [material("arb_lejos", "lejos.png", True), material("arb_lejos2", "lejos2.png", True)]
cam = g["preparar_render"]()
celda = 0
for nombre in ORDEN:
    mi = celda
    celda += 0 if nombre in SIN_LEJOS else 3
    if SOLO and nombre not in SOLO:
        continue
    m0, m1 = g["modelo"](nombre, 0), g["modelo"](nombre, 1)
    o0 = m0.objeto(nombre, mats)
    o1 = m1.objeto(nombre + "_lod1", mats)
    g["exportar"](o0, SAL / f"{nombre}.glb")
    g["exportar"](o1, SAL / f"{nombre}_lod1.glb")
    v = np.array([tuple(p) for p in m0.v])
    media = float(np.percentile(np.hypot(v[:, 0], v[:, 1]), 99.7))
    alto = float(v[:, 2].max())
    o1.hide_render = True
    o2 = None
    if nombre not in SIN_LEJOS:
        lado = max(2 * media, alto)
        cam.data.ortho_scale = lado
        for i in range(3):
            a = math.radians(i * 60)
            cam.location = (math.sin(a) * 80, -math.cos(a) * 80, lado / 2)
            cam.rotation_euler = (math.radians(90), 0, a)
            bpy.context.scene.render.filepath = str(TRA / f"{nombre}_{i}.png")
            bpy.ops.render.render(write_still=True)
        m2 = Malla()
        for i in range(3):
            a = math.radians(i * 60)
            d = Vector((math.cos(a), math.sin(a), 0))
            base = len(m2.v)
            for sx, z in ((-1, 0), (1, 0), (1, alto), (-1, alto)):
                m2.v.append(d * sx * media + Vector((0, 0, z)))
                m2.n.append(tuple((d * sx * 0.3 + Vector((0, 0, 0.6 + 0.4 * (z > 0)))).normalized()))
            cel = (mi + i) % 64
            hoja = 3 + (mi + i) // 64
            cx, cy = cel % 8, cel // 8
            u0, u1 = (cx + .5 - media / lado) / 8, (cx + .5 + media / lado) / 8
            v0 = 1 - (cy + 1) / 8
            v1 = v0 + (alto / lado) / 8
            lado_n = Vector((math.sin(a), -math.cos(a), 0)) * .02
            esq = m2.v[base:]
            m2.v[base:] = [p + lado_n for p in esq]
            m2.v += [p - lado_n for p in esq]
            m2.n += m2.n[base:base + 4]
            m2.f.append(tuple(range(base, base + 4)))
            m2.uv.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
            m2.mat.append(hoja)
            m2.f.append((base + 7, base + 6, base + 5, base + 4))
            m2.uv.append(((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
            m2.mat.append(hoja)
        o2 = m2.objeto(nombre + "_lod2", mats + lejos)
        g["exportar"](o2, SAL / f"{nombre}_lod2.glb")
    meta = dict(alto=alto, radio=media, celda=mi, lejos=nombre not in SIN_LEJOS, tri=[m0.triangulos(), m1.triangulos()], tronco=ESP[nombre]["r"])
    (TRA / f"{nombre}.json").write_text(json.dumps(meta))
    print("MODELO", nombre, meta, flush=True)
    for o in (o0, o1, o2):
        if o:
            bpy.data.objects.remove(o)
