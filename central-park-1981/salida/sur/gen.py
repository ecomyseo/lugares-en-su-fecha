"""blender -b -t 2 -P gen.py [-- nombre ...] : genera los GLB, instancias.json y recorta materiales.json a lo usado."""
import json
import math
import struct
import sys
from pathlib import Path

import bpy
import numpy as np

AQUI = Path(__file__).parent
sys.path[:0] = [str(AQUI), str(AQUI.parent.parent / "tools")]
import edif  # noqa: E402
import obras  # noqa: E402
from malla import exportar  # noqa: E402

H = json.loads((AQUI / "_huellas.json").read_text(encoding="utf-8"))
MALLAS, INST = {}, {}
SOLO = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


R = np.load(AQUI / "_rejilla.npz")
NOM = [str(n) for n in R["nombres"]]


def alt(x, y):
    i, j = min(max(y + 1300.0, 0), 1299.999), min(max(x + 1200.0, 0), 1349.999)
    a, b = int(i), int(j)
    fy, fx = i - a, j - b
    q = R_Z[a:a + 2, b:b + 2]
    return float((q[0, 0] * (1 - fx) + q[0, 1] * fx) * (1 - fy) + (q[1, 0] * (1 - fx) + q[1, 1] * fx) * fy)


def es(x, y, *nombres):
    t = int(R_T[int(round(y + 1300)), int(round(x + 1200))])
    return t < len(NOM) and NOM[t] in nombres


R_Z, R_T = R["z"], R["t"]


class Marco:
    """Marco girado: (u, v) locales -> coordenadas del mundo."""

    def __init__(self, x, y, ang):
        self.x, self.y, self.a = x, y, ang
        r = math.radians(ang)
        self.c, self.s = math.cos(r), math.sin(r)

    def __call__(self, u, v):
        return self.x + u * self.c - v * self.s, self.y + u * self.s + v * self.c

    def inv(self, x, y):
        dx, dy = x - self.x, y - self.y
        return dx * self.c + dy * self.s, -dx * self.s + dy * self.c


def malla(nombre, fn, colision="compleja", lods=3, **kw):
    MALLAS[nombre] = {"lods": lods, "colision": colision, "sombra": True, "distancia_max": 0, "pantallas": [1.0, 0.25, 0.08][:lods]}
    INST.setdefault(nombre, [])
    if SOLO and nombre not in SOLO:
        return
    tris = []
    for i in range(lods):
        tris.append(exportar(fn(i, **kw), f"{nombre}_lod{i}" if i else nombre, AQUI))
    print(nombre, tris, flush=True)


def pon(nombre, x, y, z, giro=0.0, escala=1.0):
    INST[nombre].append([round(x, 2), round(y, 2), round(z, 2), round(giro % 360, 1), escala])


def base(marco, puntos, modo="min"):
    zs = [alt(*marco(u, v)) for u, v in puntos]
    return min(zs) if modo == "min" else float(np.median(zs))


def edificio(nombre, fn, x, y, ang, caja, z=None, **kw):
    malla(nombre, fn, **kw)
    mc = Marco(x, y, ang)
    if z is None:
        z = base(mc, [(u, v) for u in (-caja[0], 0, caja[0]) for v in (-caja[1], 0, caja[1])], "med")
    pon(nombre, x, y, z, ang)
    return mc, z


def suelto(nombre, x, y, giro=0.0, z=None, escala=1.0):
    pon(nombre, x, y, alt(x, y) if z is None else z, giro, escala)


# ------------------------------------------------------------------ The Dairy, ajedrez, carrusel
edificio("sur_dairy", edif.dairy, -187.3, -612.2, -28.0, (9, 8))
mc, z = edificio("sur_ajedrez", edif.ajedrez, -265.5, -611.9, -18.2, (5, 5))
malla("sur_mesa_ajedrez", edif.mesa_ajedrez, "caja")
for r, n, a0 in ((9.0, 10, 0.2), (11.6, 14, 0.0)):
    for k in range(n):
        a = a0 + 2 * math.pi * k / n
        x, y = mc(r * math.cos(a), r * math.sin(a))
        if not es(x, y, "agua", "edificio", "calzada") and abs(alt(x, y) - z) < 1.3:
            suelto("sur_mesa_ajedrez", x, y, math.degrees(a) - 18)
mc, z = edificio("sur_carrusel", edif.carrusel, -318.7, -520.8, 3.3, (10, 10))
malla("sur_tiovivo", edif.tiovivo, "compleja")
pon("sur_tiovivo", -318.7, -520.8, z, 3.3)

# caballos: modelo de Objaverse reducido y repintado
CAB = Path("D:/dev/verrazano-1980_dl/objaverse")


def buscar_glb(uid):
    return next(CAB.rglob(uid + "*.glb"))


def modelo(nombre, uid, alto, mat, caras, giro_x=0.0, giro_z=0.0):
    """Importa un GLB ajeno, lo une, lo reduce, lo escala a `alto` con la base en z=0 y le pone una sola ranura."""
    import bmesh
    MALLAS[nombre] = {"lods": 3, "colision": "ninguna", "sombra": True, "distancia_max": 0, "pantallas": [1.0, 0.25, 0.08]}
    INST.setdefault(nombre, [])
    if SOLO and nombre not in SOLO:
        return
    tris = []
    for lod, fr in enumerate((1.0, 0.25, 0.06)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(buscar_glb(uid)))
        obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        bm = bmesh.new()
        for o in obs:
            me = o.data.copy()
            me.transform(o.matrix_world)
            bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=float(np.ptp(np.array([v.co for v in bm.verts]), axis=0).max()) * 4e-4)
        me = bpy.data.meshes.new(nombre)
        bm.to_mesh(me)
        bm.free()
        for o in list(bpy.context.scene.objects):
            bpy.data.objects.remove(o)
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(ob)
        co = np.array([v.co for v in me.vertices])
        from mathutils import Matrix
        me.transform(Matrix.Rotation(math.radians(giro_z), 4, "Z") @ Matrix.Rotation(math.radians(giro_x), 4, "X"))
        co = np.array([v.co for v in me.vertices])
        s = alto / np.ptp(co[:, 2])
        c = (co.max(0) + co.min(0)) / 2
        me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-c[0], -c[1], -co[:, 2].min())))
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        me.calc_loop_triangles()
        objetivo = caras * fr
        if len(me.loop_triangles) > objetivo:
            md = ob.modifiers.new("d", "DECIMATE")
            md.ratio = objetivo / len(me.loop_triangles)
            bpy.ops.object.modifier_apply(modifier=md.name)
        me = ob.data
        me.materials.clear()
        me.materials.append(bpy.data.materials.new("sur_" + mat))
        for p in me.polygons:
            p.material_index = 0
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(50))
        me.calc_loop_triangles()
        tris.append(len(me.loop_triangles))
        bpy.ops.export_scene.gltf(filepath=str(AQUI / (f"{nombre}_lod{lod}.glb" if lod else f"{nombre}.glb")), export_format="GLB",
                                  export_yup=True, export_apply=True)
    print(nombre, tris, flush=True)


for nombre, mat in (("sur_caballo_a", "pintura_blanca"), ("sur_caballo_b", "madera"), ("sur_caballo_c", "hierro")):
    modelo(nombre, "1c044fcd478247beb911a6a91083057a", 1.55, mat, 6000)
tio = Marco(-318.7, -520.8, 3.3)
zt = INST["sur_tiovivo"][0][2]
k = 0
for r, n in ((4.3, 14), (5.8, 20), (7.2, 24)):
    for i in range(n):
        a = 2 * math.pi * i / n + r
        x, y = tio(r * math.cos(a), r * math.sin(a))
        pon(("sur_caballo_a", "sur_caballo_b", "sur_caballo_c")[k % 3], x, y, zt + 0.45 + 0.3 * (i % 2), math.degrees(a) + 93.3)
        k += 1

# ------------------------------------------------------------------ Tavern on the Green, Mineral Springs, aseos
tv, ztav = edificio("sur_tavern", edif.tavern, -517.2, -266.0, -17.0, (20, 18))
cx, cy = tv(9.0, 3.0)
malla("sur_crystal", edif.crystal)
pon("sur_crystal", cx, cy, ztav, -17)
import random  # noqa: E402
arb = json.loads((AQUI.parent / "arboles/instancias.json").read_text(encoding="utf-8"))["instancias"]
troncos = sorted([(math.hypot(p[0] - cx, p[1] - cy), p) for n, l in arb.items() for p in l
                  if not any(t in n for t in ("arbusto", "hierba", "seto", "hoja", "mata")) and p[4] > 0.6
                  and 9 < math.hypot(p[0] - cx, p[1] - cy) < 42])[:14]
if troncos:
    malla("sur_luces_tavern", obras.luces, "ninguna", troncos=[(p[0] - cx, p[1] - cy, p[2] - ztav) for _, p in troncos])
    pon("sur_luces_tavern", cx, cy, ztav)
edificio("sur_mineral", edif.mineral, -251.0, -176.0, -20.0, (13, 5))
malla("sur_aseos", edif.aseos)
for x, y in ((-218.0, -741.5),):
    suelto("sur_aseos", x, y, -45)

# ------------------------------------------------------------------ zoo de 1934 (marco de la cuadrícula; medidas de foto1951)
Z = Marco(-20.0, -760.0, -28.9)
zz = base(Z, [(u, v) for u in (-35, -20, 0, 20) for v in (-25, 0, 30)], "med")


def zoo(nombre, u, v, giro=0.0, z=None):
    x, y = Z(u, v)
    pon(nombre, x, y, zz if z is None else z, -28.9 + giro)


malla("sur_zoo_largo", edif.pabellon, L=38.0, A=9.0)
malla("sur_zoo_corto", edif.pabellon, L=27.0, A=9.0)
zoo("sur_zoo_largo", -20, 55.5)
zoo("sur_zoo_corto", 33.5, 55.5)
zoo("sur_zoo_largo", -20, -47)
zoo("sur_zoo_corto", 33.5, -46.5)
zoo("sur_zoo_largo", -28, -80)
malla("sur_zoo_cafe", edif.cafeteria)
zoo("sur_zoo_cafe", -71, 7)
malla("sur_sombrilla", edif.sombrilla, "caja", tela="rayas")
malla("sur_sombrilla_v", edif.sombrilla, "caja", tela="rayas_v")
malla("sur_sombrilla_a", edif.sombrilla, "caja", tela="rayas_a")
for i, v in enumerate(range(-10, 26, 5)):
    for j, u in enumerate((-70.5, -66.0)):
        zoo(("sur_sombrilla", "sur_sombrilla_v", "sur_sombrilla_a")[(i + j) % 3], u + 0.5 * (i % 2), v + 2.2 * j, 37 * i, zz + 2.6)
malla("sur_focas", edif.foca)
zoo("sur_focas", -23, 6)
malla("sur_jaula", edif.jaula, L=12.0, A=6.0)
for u in (-32, -16, 27, 40):
    zoo("sur_jaula", u if u < 0 else u - 1, 47.2)
    zoo("sur_jaula", u if u < 0 else u - 1, -38.7)
for v in (30, -14):
    zoo("sur_jaula", -52, v, 90)
malla("sur_verja", edif.verja, "compleja", L=4.0)
for u in range(-52, 4, 4):
    if not -26 <= u <= -20:
        zoo("sur_verja", u, -64)
for v in range(32, 52, 4):
    zoo("sur_verja", -46, v, 90)
for u in range(-38, -2, 4):
    zoo("sur_verja", u, 66)
malla("sur_reloj", edif.reloj_delacorte)
zoo("sur_reloj", 9.5, 55.5)
x, y = 63.0, -689.5
malla("sur_zoo_ninos", edif.ninos)
pon("sur_zoo_ninos", x + 14, y + 6, base(Marco(x + 14, y + 6, -30), [(-8, -8), (0, 0), (8, 8)], "med"), -30)

# The Arsenal: huella 265347583
ars = np.array(next(e["p"] for e in H["zoo"]["el"] if str(e["id"]) == "265347583"))
q = np.array([Z.inv(*p) for p in ars])
cu, cv = (q.max(0) + q.min(0)) / 2
largo = float(np.ptp(q[:, 1])) - 4.0
malla("sur_arsenal", edif.arsenal, L=largo, A=15.0)
x, y = Z(cu, cv)
pon("sur_arsenal", x, y, base(Z, [(cu - 8, cv), (cu + 8, cv), (cu, cv - 20), (cu, cv + 20)], "med"), -28.9)
print("arsenal", round(cu, 1), round(cv, 1), round(largo, 1), "zz", round(zz, 2), flush=True)

# ------------------------------------------------------------------ Wollman cerrada
wm = Marco(-252.0, -759.0, -28.9)
orig = np.array(next(e["p"] for e in H["wollman"]["el"] if str(e["id"]) == "136507647"))
cont = np.array([wm.inv(*p) for p in orig])
if np.allclose(cont[0], cont[-1]):
    cont = cont[:-1]
malla("sur_wollman_solera", obras.solera, contorno=cont)
zw = base(wm, [tuple(p) for p in cont[::3]] + [(0, 0)], "med")
pon("sur_wollman_solera", wm.x, wm.y, zw, -28.9)
malla("sur_valla", obras.valla, "caja", L=3.0, alto=2.2)
malla("sur_cartel_wollman", obras.cartel_obra, "caja")
cc = cont.mean(0)
ext = [p + (p - cc) / np.linalg.norm(p - cc) * 3.0 for p in cont]
ext.append(ext[0])
resto, puntos = 0.0, []
for a, b in zip(ext, ext[1:]):
    L = np.linalg.norm(b - a)
    s = resto
    while s < L:
        puntos.append(a + (b - a) * s / L)
        s += 3.0
    resto = s - L
for i, a in enumerate(puntos):
    b = puntos[(i + 1) % len(puntos)]
    xa, ya = wm(*a)
    xb, yb = wm(*b)
    pon("sur_valla", xa, ya, min(alt(xa, ya), alt(xb, yb)), math.degrees(math.atan2(yb - ya, xb - xa)), round(float(np.hypot(xb - xa, yb - ya)) / 3.0, 3))
    if i % 17 == 4:
        g = math.degrees(math.atan2(yb - ya, xb - xa))
        x, y = wm(*(a + (a - cc) / np.linalg.norm(a - cc) * 0.25))
        suelto("sur_cartel_wollman", x, y, g)

# ------------------------------------------------------------------ Heckscher, Adventure Playground, campos
edificio("sur_heckscher_casa", edif.heckscher_casa, -472.7, -698.0, 39.7 - 90, (8, 8))
malla("sur_juegos", obras.juegos, semilla=1)
malla("sur_juegos_b", obras.juegos, semilla=5)
malla("sur_agua_dattner", obras.agua_dattner)
for nombre, x, y, g, e in (("sur_juegos", -522.0, -662.0, -28.9, 1.0), ("sur_juegos_b", -512.0, -146.0, 61.0, 1.0),
                          ("sur_agua_dattner", -508.0, -636.0, -28.9, 1.0), ("sur_juegos_b", -488.0, -663.0, 150.0, 0.8)):
    suelto(nombre, x, y, g, None, e)
malla("sur_respaldo", obras.rejilla_beisbol, "compleja")
campos = [e for e in H["campos"]["el"] if e["t"].get("name", "").startswith("Heckscher Ballfield ")]
for e in campos:
    p = np.array(e["p"])[:-1]
    c = p.mean(0)
    # el plato: vértice de unos 90 grados (dos lados largos), el más agudo
    mejor = None
    for i in range(len(p)):
        a, b = p[i - 1] - p[i], p[(i + 1) % len(p)] - p[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if min(la, lb) < 8:
            continue
        ang = math.degrees(math.acos(np.clip(a @ b / (la * lb), -1, 1)))
        if 60 < ang < 120 and (mejor is None or la + lb > mejor[0]):
            mejor = (la + lb, i)
    h = p[mejor[1]] if mejor else p[np.argmax(np.linalg.norm(p - c, axis=1))]
    d = (c - h) / np.linalg.norm(c - h)
    pos = h - d * 3.0
    suelto("sur_respaldo", float(pos[0]), float(pos[1]), math.degrees(math.atan2(d[1], d[0])) - 90)

# ------------------------------------------------------------------ Grand Army Plaza, Columbus Circle, metro
malla("sur_pulitzer", obras.pulitzer)
px, py = -172.0, -1171.0
zp = alt(px, py)
pon("sur_pulitzer", px, py, zp, -28.9)
modelo("sur_pomona", "53082b5d6cef4c34a9701a2a24f58075", 2.5, "bronce_verde", 14000)
pon("sur_pomona", px, py, zp + 5.7, -28.9 + 90)
malla("sur_maine", obras.maine)
suelto("sur_maine", -802.0, -715.0, 45)
malla("sur_colon", obras.colon)
suelto("sur_colon", -878.0, -735.0, -28.9)
malla("sur_metro", obras.metro, "compleja")
for x, y, g in ((-820.0, -782.0, 61), (-898.0, -811.0, -29), (-859.0, -667.0, 61), (-264.0, -1046.0, -29), (-75.0, -1094.0, 61), (-64.0, -1102.0, 61)):
    suelto("sur_metro", x, y, g)

# ------------------------------------------------------------------ salida
if not SOLO:
    INST = {k: v for k, v in INST.items() if v}
    MALLAS = {k: MALLAS[k] for k in INST}
    (AQUI / "instancias.json").write_text(json.dumps({"mallas": MALLAS, "instancias": INST}), encoding="utf-8")
    print(len(MALLAS), "mallas,", sum(map(len, INST.values())), "instancias")
