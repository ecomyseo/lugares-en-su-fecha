"""blender -b -t 3 --factory-startup -P esc.py -- [clay franklin mcdonogh]
Esculpe las figuras de bronce y las deja en figuras/<nombre>.npz (V, F, N, C de los tres niveles), que gen.py mete en los GLB.

Base anatómica: avatares de Microsoft Rocketbox (licencia MIT; copia local de D:/dev/san-francisco-1980_dl/gente, solo lectura).
Se colocan en la postura de las fotos con sus huesos y encima se levantan la ropa, el pelo y los atributos; todo se funde por vóxeles
en una sola pieza, como una fundición, y se reduce. Ejes del monumento: +x al frente, +y a la izquierda de la figura, z arriba.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

DL = Path("D:/dev/san-francisco-1980_dl/gente")
AQUI = Path(__file__).parent
SAL = AQUI / "figuras"
SAL.mkdir(exist_ok=True)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
V3 = lambda *a: Vector(a)


def vacia():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MIEMBROS.clear()


def objeto(nombre, V, F, grueso=0.0):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    if grueso:
        aplica(ob, "SOLIDIFY", thickness=grueso, offset=0.0, use_even_offset=False)
    return ob


def aplica(ob, tipo, **k):
    md = ob.modifiers.new("m", tipo)
    for a, b in k.items():
        setattr(md, a, b)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me


# ------------------------------------------------------------------ persona
class Persona:
    def __init__(self, avatar):
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(DL / avatar / "modelo.fbx"))
        nuevos = set(bpy.data.objects) - antes
        self.arm = next(o for o in nuevos if o.type == "ARMATURE")
        mallas = sorted([o for o in nuevos if o.type == "MESH"], key=lambda o: -len(o.data.polygons))
        self.ob = mallas[0]
        for o in mallas[1:]:
            bpy.data.objects.remove(o)
        self.arm.animation_data_clear()
        for o in nuevos:
            if o.type == "EMPTY":
                pass
        # de mirar a -y a mirar a +x
        self.arm.matrix_world = Matrix.Rotation(math.pi / 2, 4, "Z") @ self.arm.matrix_world
        bpy.context.view_layer.update()
        self.pre = self.arm.pose.bones[0].name.split(" ")[0]

    def pb(self, n):
        for b in self.arm.pose.bones:
            if b.name.endswith(" " + n):
                return b
        raise KeyError(n)

    def pos(self, n):
        return (self.arm.matrix_world @ self.pb(n).matrix).translation.copy()

    def gira(self, n, q):
        """Gira el hueso n (y lo que cuelga) alrededor de su cabeza con el giro q dado en el mundo."""
        b = self.pb(n)
        W = self.arm.matrix_world
        M = W @ b.matrix
        h = M.translation.copy()
        R = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h)
        b.matrix = W.inverted() @ R @ M
        bpy.context.view_layer.update()

    def apunta(self, n, hijo, d):
        cur = self.pos(hijo) - self.pos(n)
        self.gira(n, cur.rotation_difference(Vector(d).normalized()))

    def brazo(self, s, mano, polo):
        """Cinemática inversa de dos huesos. s = 'L' | 'R'; mano: dónde va la muñeca; polo: hacia dónde sale el codo."""
        a, e, m = f"{s} UpperArm", f"{s} Forearm", f"{s} Hand"
        S = self.pos(a)
        l1, l2 = (self.pos(e) - S).length, (self.pos(m) - self.pos(e)).length
        T = Vector(mano)
        d = min((T - S).length, (l1 + l2) * .999)
        u = (T - S).normalized()
        p = Vector(polo)
        p = (p - u * p.dot(u)).normalized()
        c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
        c = max(-1.0, min(1.0, c))
        E = S + u * (l1 * c) + p * (l1 * math.sqrt(1 - c * c))
        self.apunta(a, e, E - S)
        self.apunta(e, m, S + u * d - self.pos(e))

    def pierna(self, s, muslo, pie_dir, pie=(1, 0, 0)):
        self.apunta(f"{s} Thigh", f"{s} Calf", muslo)
        self.apunta(f"{s} Calf", f"{s} Foot", pie_dir)
        self.apunta(f"{s} Foot", f"{s} Toe0", Vector(pie).normalized() * .85 + V3(0, 0, -.5))

    def palma_n(self, s):
        h = self.pos(f"{s} Hand")
        n = (self.pos(f"{s} Finger1") - h).cross(self.pos(f"{s} Finger4") - h).normalized()
        return n if s == "R" else -n

    def mano(self, s, dedos, palma, curva=(.25, .35, .45, .55), pulgar=.2):
        """Dirección de los dedos, hacia dónde mira la palma y cuánto se cierra cada dedo (rad por falange)."""
        h = f"{s} Hand"
        self.apunta(h, f"{s} Finger2", dedos)
        eje = (self.pos(f"{s} Finger2") - self.pos(h)).normalized()
        n = self.palma_n(s)
        t = Vector(palma)
        n = (n - eje * n.dot(eje)).normalized()
        t = (t - eje * t.dot(eje)).normalized()
        ang = math.atan2(eje.dot(n.cross(t)), n.dot(t))
        self.gira(h, Matrix.Rotation(ang, 3, eje).to_quaternion())
        n = self.palma_n(s)
        for k, c in zip((1, 2, 3, 4), curva):
            seg = [f"{s} Finger{k}", f"{s} Finger{k}1", f"{s} Finger{k}2"]
            for j, b in enumerate(seg):
                sig = self.pos(seg[j + 1]) if j < 2 else self.pos(b) + (self.pos(b) - self.pos(seg[j - 1]))
                d = (sig - self.pos(b)).normalized()
                q = Matrix.Rotation(c, 3, d.cross(n).normalized()).to_quaternion()
                self.gira(b, q)
        for b in (f"{s} Finger01", f"{s} Finger02"):
            p = self.pos(b) - self.pos(f"{s} Finger0")
            self.gira(b, Matrix.Rotation(pulgar, 3, p.cross(n).normalized()).to_quaternion())

    def cabeza(self, giro=0.0, alza=0.0, ladeo=0.0):
        """giro positivo: hacia su izquierda; alza positiva: mira arriba."""
        for n, f in (("Neck", .4), ("Head", .6)):
            fr = self.pos("MNose") - self.pos("Head")                          # hacia donde mira ahora
            fr = Vector((fr.x, fr.y, 0)).normalized()
            q = (Matrix.Rotation(giro * f, 3, Z) @ Matrix.Rotation(-alza * f, 3, Z.cross(fr)) @ Matrix.Rotation(ladeo * f, 3, fr)).to_quaternion()
            self.gira(n, q)

    def hornea(self, escala):
        """Malla ya posada, en el mundo, sin las láminas de pelo/pestañas; a escala desde el suelo. Guarda qué hueso manda en cada vértice."""
        huesos = {}
        for n in ("Pelvis", "Neck", "Head", "L Foot", "R Foot", "L Hand", "R Hand", "L Forearm", "R Forearm", "L UpperArm", "R UpperArm", "L Calf", "R Calf", "L Thigh", "R Thigh", "Spine2", "Spine1", "Spine", "L Finger2", "R Finger2", "REye", "LEye"):
            huesos[n] = self.pos(n) * escala
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.ob.evaluated_get(dg)
        me = ev.to_mesh()
        M = ev.matrix_world
        V = [(M @ v.co) * escala for v in me.vertices]
        nombres = [g.name for g in self.ob.vertex_groups]
        manda = []
        for v in self.ob.data.vertices:
            g = max(v.groups, key=lambda x: x.weight, default=None)
            manda.append(nombres[g.group].split(" ", 1)[1] if g else "")
        ranuras = [s.material.name.lower() for s in self.ob.material_slots]
        F = [tuple(p.vertices) for p in me.polygons if "opacity" not in ranuras[p.material_index]]
        cara = [("head" in ranuras[p.material_index]) for p in me.polygons if "opacity" not in ranuras[p.material_index]]
        ev.to_mesh_clear()
        bpy.data.objects.remove(self.ob)
        bpy.data.objects.remove(self.arm)
        return Cuerpo(V, F, manda, huesos, escala, cara)


# ------------------------------------------------------------------ cuerpo posado y lo que se le pone
class Cuerpo:
    def __init__(self, V, F, manda, huesos, k, cara):
        self.V, self.F, self.manda, self.h, self.k, self.cara = V, F, manda, huesos, k, cara
        self.bvh = BVHTree.FromPolygons(V, F)
        self.piezas = []
        N = [Vector() for _ in V]
        for f in F:
            a, b, c = V[f[0]], V[f[1]], V[f[2]]
            n = (b - a).cross(c - a)
            for i in f:
                N[i] += n
        self.N = [n.normalized() for n in N]

    def suf(self, i, *claves):
        return any(c in self.manda[i] for c in claves)

    subdivide = 0

    def pon(self, V, F, grueso=0.0, suave=False):
        ob = objeto("p", V, F, grueso)
        if suave and self.subdivide:
            aplica(ob, "SUBSURF", levels=self.subdivide, render_levels=self.subdivide)
        self.piezas.append(ob)

    def sup(self, origen, d, fuera=0.0):
        """Primer punto de la piel que se encuentra desde origen hacia d, separado 'fuera' por su normal."""
        p, n, *_ = self.bvh.ray_cast(Vector(origen), Vector(d).normalized())
        if p is None:
            p, n, *_ = self.bvh.find_nearest(Vector(origen))
        if n.dot(Vector(d)) > 0:
            n = -n
        return p + n * fuera

    def frente(self, y, z, fuera=0.0, giro=0.0):
        """Punto de delante del tronco a la altura z y lateral y (respecto al eje del cuerpo)."""
        c = self.eje(z)
        d = Matrix.Rotation(giro, 3, Z) @ X
        lado = Matrix.Rotation(giro, 3, Z) @ Y
        return self.sup(c + lado * y + d * 2.0, -d, 0) + d * fuera

    def eje(self, z):
        p, n, s = self.h["Pelvis"], self.h["Neck"], self.h["Spine2"]
        pts = [p, s, n]
        if z <= p.z:
            return V3(p.x, p.y, z)
        for a, b in zip(pts, pts[1:]):
            if z <= b.z:
                t = (z - a.z) / (b.z - a.z)
                q = a.lerp(b, t)
                return V3(q.x, q.y, z)
        return V3(n.x, n.y, z)

    def inflado(self, sel, d, grueso, arruga=None, quitar=None):
        """Prenda pegada: las caras cuyos vértices cumplen sel, separadas d por la normal."""
        usa = [i for i in range(len(self.V)) if sel(i)]
        dentro = set(usa)
        F = [f for f in self.F if all(i in dentro for i in f)]
        if quitar:
            F = [f for f in F if not quitar(sum((self.V[i] for i in f), Vector()) / len(f), sum((self.N[i] for i in f), Vector()).normalized())]
        nuevo = {}
        V = []
        for f in F:
            for i in f:
                if i not in nuevo:
                    nuevo[i] = len(V)
                    v = self.V[i]
                    V.append(v + self.N[i] * (d + (arruga(v) if arruga else 0)))
        if F:
            self.pon(V, [[nuevo[i] for i in f] for f in F], grueso, suave=True)

    def tronco(self, z0, z1, hueco, grueso, abre, pliegue=0.004, na=72, nz=30):
        """Cuerpo de la levita: tela tensada alrededor del tronco (sin brazos), abierta por delante abre(t) metros a cada lado."""
        V = []
        u = np.linspace(0, 1, na)
        R = []
        base = np.linspace(-math.pi, math.pi, 97)
        for j in range(nz):
            z = z0 + (z1 - z0) * j / (nz - 1)
            c = self.eje(z)
            r = self.radios(z, c, base, .035 * self.k, excl=("Arm", "Forearm", "Hand", "Finger", "Head")) + hueco
            t = j / (nz - 1)
            if t > .55:                                             # arriba la tela se ciñe a la caida del hombro
                piel = []
                for a_ in base:
                    d = V3(math.cos(a_), math.sin(a_), 0)
                    p, *_ = self.bvh.ray_cast(c + d * .7 * self.k, -d)
                    piel.append((p - c).length + hueco if p is not None else r[len(piel)])
                m = min(1.0, (t - .55) / .35)
                r = r * (1 - m) + np.minimum(r, np.array(piel)) * m
            R.append(r)
        R = np.array(R)
        for _ in range(3):
            R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
            R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
        for j in range(nz):
            t = j / (nz - 1)
            z = z0 + (z1 - z0) * t
            c = self.eje(z)
            media = abre(t)
            rf = float(np.interp(0, base, R[j]))
            a0 = math.asin(min(.95, media / max(rf, 1e-3)))
            a = a0 + u * (2 * math.pi - 2 * a0)
            aa = (a + math.pi) % (2 * math.pi) - math.pi
            rr = np.interp(aa, base, R[j]) + pliegue * self.k * np.sin(a * 9 + 14 * t) * math.sin(math.pi * t) * (1 - t)
            V += [V3(c.x + rr[i] * math.cos(a[i]), c.y + rr[i] * math.sin(a[i]), z) for i in range(na)]
        F = [(j * na + i, j * na + i + 1, (j + 1) * na + i + 1, (j + 1) * na + i) for j in range(nz - 1) for i in range(na - 1)]
        self.pon(V, F, grueso)
        alto = z1 - .035 * self.k
        self.inflado(lambda i: self.V[i].z > alto and self.suf(i, "Spine", "Clavicle"), hueco * .8, grueso)

    def cinta(self, pts, anchos, normales, grueso, comba=0.0):
        """Tira de tela: por cada punto, su ancho (vector lateral) y la normal hacia fuera."""
        V, F = [], []
        for p, a, n in zip(pts, anchos, normales):
            for j, t in enumerate((-.5, 0, .5)):
                V.append(Vector(p) + Vector(a) * t + Vector(n) * (comba if j == 1 else 0))
        for i in range(len(pts) - 1):
            for j in range(2):
                q = 3 * i + j
                F.append((q, q + 1, q + 4, q + 3))
        self.pon(V, F, grueso)

    def tubo(self, pts, radios, n=8, chato=1.0, fuera=None):
        P = [Vector(p) for p in pts]
        V, F = [], []
        for i, (p, r) in enumerate(zip(P, radios)):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            ref = (p - Vector(fuera)).normalized() if fuera is not None else (X if abs(t.x) < .9 else Y)
            u = (ref - t * ref.dot(t)).normalized()
            v = t.cross(u)
            for k in range(n):
                a = 2 * math.pi * k / n
                V.append(p + u * math.cos(a) * r * chato + v * math.sin(a) * r)
        for i in range(len(P) - 1):
            for k in range(n):
                F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
        F.append(tuple(range(n - 1, -1, -1)))
        F.append(tuple(range((len(P) - 1) * n, len(P) * n)))
        self.pon(V, F)

    def bola(self, c, r, escala=(1, 1, 1), giro=None, sub=2):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        V = []
        for v in bm.verts:
            p = V3(v.co.x * r * escala[0], v.co.y * r * escala[1], v.co.z * r * escala[2])
            V.append(Vector(c) + (giro @ p if giro else p))
        F = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        self.pon(V, F)

    def radios(self, z, centro, ang, banda, excl=("Arm", "Forearm", "Hand", "Finger", "Clavicle")):
        """Función soporte del cuerpo en la franja z: hasta dónde llega en cada dirección (como una tela tensada alrededor)."""
        pts = [self.V[i] - centro for i in range(len(self.V)) if abs(self.V[i].z - z) < banda and not self.suf(i, *excl)]
        if not pts:
            return np.zeros(len(ang))
        P = np.array([(p.x, p.y) for p in pts])
        D = np.column_stack([np.cos(ang), np.sin(ang)])
        s = P @ D.T
        return np.maximum(s.max(0), 0)

    def faldon(self, z1, z0, abre1, abre0, hueco, vuelo, pliegues, hondo, grueso, fase=0.0, na=88, nz=30, frente=0.0, cola=0.0):
        """Tela que cuelga de la cintura z1 hasta z0, abierta por delante de abre1 a abre0 radianes a cada lado; con pliegues que crecen hacia abajo."""
        V = []
        ang = np.linspace(0, 1, na)
        prev = None
        c0 = self.eje(z1)
        for j in range(nz):
            t = j / (nz - 1)
            z = z1 + (z0 - z1) * t
            ab = abre1 + (abre0 - abre1) * t ** .8
            a = frente + ab + ang * (2 * math.pi - 2 * ab)
            pies = self.radios(z, V3(c0.x, c0.y, z), a, .05 * self.k)
            r = pies + hueco + vuelo * t
            if prev is not None:
                r = np.maximum(r, prev - .004 * self.k)
                r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
                r[0], r[-1] = r[1], r[-2]
            r = np.maximum(r, pies + hueco)
            prev = r
            onda = np.sin(a * pliegues + fase + 1.7 * t + .8 * np.sin(a * 3.1)) + .45 * np.sin(a * pliegues * 2.3 + 4 * t)
            rr = r + hondo * t ** .6 * onda
            for i in range(na):
                largo = cola * t * max(0.0, -math.cos(a[i] - frente))
                zz = z - largo - (.02 * self.k * math.sin(a[i] * 5 + 1) if j == nz - 1 else 0)
                V.append(V3(c0.x + rr[i] * math.cos(a[i]), c0.y + rr[i] * math.sin(a[i]), zz))
        F = []
        for j in range(nz - 1):
            for i in range(na - 1):
                q = j * na + i
                F.append((q, q + na, q + na + 1, q + 1))
        self.pon(V, F, grueso)
        return [V[j * na] for j in range(nz)], [V[j * na + na - 1] for j in range(nz)]

    def aro(self, c, eje, radio, grueso, n=28, chato=1.0, abierto=0.0):
        eje = Vector(eje).normalized()
        u = (X - eje * X.dot(eje)).normalized()
        v = eje.cross(u)
        pts = [Vector(c) + (u * math.cos(a) + v * math.sin(a) * chato) * radio for a in np.linspace(abierto, 2 * math.pi - abierto, n)]
        self.tubo(pts, [grueso] * n, 8)

    def manga(self, s, r_codo, r_puno, vuelta=True, fin=1.0, hombro=None):
        """Manga de levita con arrugas en el codo y, si vuelta, la bocamanga con botones."""
        k = self.k
        A, E, M = self.h[f"{s} UpperArm"], self.h[f"{s} Forearm"], self.h[f"{s} Hand"]
        hombro = hombro or r_codo * 1.2
        pts, rad = [A], [hombro]
        for i in range(1, 9):
            t = i / 8
            pts.append(A.lerp(E, t))
            rad.append(hombro * (1 - t) + r_codo * t + (.003 * k * math.sin(t * 19) if t > .55 else 0))
        F_ = E.lerp(M, fin)
        for i in range(1, 9):
            t = i / 8
            pts.append(E.lerp(F_, t))
            rad.append(r_codo * (1 - t) + r_puno * t + (.003 * k * math.sin(t * 17 + 1) if t < .5 else 0))
        self.tubo(pts, rad, 14)
        d = (M - E).normalized()
        if vuelta:
            self.tubo([F_ - d * .085 * k, F_ - d * .08 * k, F_ + d * .004 * k, F_ + d * .008 * k], [r_puno, r_puno * 1.28, r_puno * 1.3, r_puno * .8], 14)
            fuera = d.orthogonal().normalized()
            if fuera.x < 0:
                fuera = -fuera
            for j in range(3):
                self.bola(F_ - d * (.015 + .027 * j) * k + fuera * r_puno * 1.3, .008 * k)

    def cabeza_marco(self):
        """Centro del cráneo y sus ejes (frente, izquierda, arriba) tal como queda posada la cabeza."""
        cab = [self.V[i] for i in range(len(self.V)) if self.manda[i] == "Head"]
        cuello = self.h["Head"]
        arriba = max(cab, key=lambda p: (p - cuello).z)
        u = (arriba - cuello).normalized().lerp(Z, .5).normalized()
        fr = (self.h["REye"] + self.h["LEye"]) / 2 - cuello
        fr = (fr - u * fr.dot(u)).normalized()
        alto = max((p - cuello).dot(u) for p in cab)
        c = cuello + u * (alto - .105 * self.k)
        return c, fr, u.cross(fr).normalized(), u

    def craneo(self, c, fr, iz, up, az, el, fuera):
        d = fr * math.cos(el) * math.cos(az) + iz * math.cos(el) * math.sin(az) + up * math.sin(el)
        p, *_ = self.bvh.ray_cast(c + d * .6 * self.k, -d)
        if p is None or (p - c).length > .2 * self.k:
            p = c + d * .1 * self.k
        return p + d * fuera

    def mechon(self, az, el0, el1, cae, grueso, onda=0.0, sal=0.0, retira=0.0, semilla=0):
        """Mechón: baja pegado al cráneo de la elevación el0 a la el1 y luego cuelga 'cae' metros."""
        k = self.k
        c, fr, iz, up = self.cabeza_marco()
        rs = np.random.default_rng(semilla + int(az * 1000) % 977 + 1000)
        pts = []
        for i in range(6):
            t = i / 5
            a = az + (math.pi - az if az > 0 else -math.pi - az) * retira * t
            pts.append(self.craneo(c, fr, iz, up, a, el0 + (el1 - el0) * t, grueso * .45 + sal * t * .3))
        if cae > 0:
            base = pts[-1]
            fuera = base - c
            fuera = (fuera - up * fuera.dot(up)).normalized()
            for i in range(1, 7):
                t = i / 6
                lado = up.cross(fuera)
                p = base - up * cae * t + fuera * (sal * t + onda * math.sin(t * 9 + rs.uniform(-1, 1))) + lado * onda * math.cos(t * 8 + az * 5) - fuera * .03 * k * t * t
                pts.append(p)
        n = len(pts)
        rad = [grueso * (.6 + .5 * math.sin(math.pi * min(1, (i + 1) / n * .9))) * (1 if i < n - 1 else .3) for i in range(n)]
        self.tubo(pts, rad, 7, .7, c)

    def rizos(self, n, r, el_min, frente_el=.45, semilla=3):
        c, fr, iz, up = self.cabeza_marco()
        rs = np.random.default_rng(semilla)
        for i in range(n):
            el = math.asin(1 - (i + .5) / n * (1 - math.sin(el_min)))
            az = (i * 2.39996) % (2 * math.pi) - math.pi
            if abs(az) < 1.1 and el < frente_el:
                continue
            p = self.craneo(c, fr, iz, up, az, el, r * .4)
            q = Matrix.Rotation(rs.uniform(0, 6.3), 3, (p - c).normalized())
            self.bola(p, r * rs.uniform(.8, 1.25), (1, .65, .75), q.to_quaternion(), sub=1)

    def botones(self, lista, r):
        for p in lista:
            self.bola(p, r, (.7, 1, 1))

    def arrugas(self, amp, centros):
        """Ondas de tela cerca de rodillas, ingle y tobillos."""
        def f(v):
            s = 0.0
            for c, r, frec in centros:
                d = (v - c).length
                if d < r:
                    s += math.sin((v.z - c.z) * frec + 2.5 * noise.noise(v * 9 / self.k)) * (1 - d / r)
            return amp * s + amp * .6 * noise.noise(v * 14 / self.k)
        return f

    def basto(self, F=None):
        """El cuerpo desnudo de la malla como pieza: soldado y con los agujeros tapados, que si no el vóxel lo corta."""
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in self.V]
        for f in (self.F if F is None else F):
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0015 * self.k)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        bm.verts.index_update()
        self.pon([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], suave=True)
        bm.free()

    def casco(self, grueso, onda=0.0, linea=.02):
        """Casquete de pelo macizo sobre el cráneo (frente despejada por delante de 'linea'), ondulado."""
        c, fr, iz, up = self.cabeza_marco()
        k = self.k

        def pelo(i):
            d = self.V[i] - c
            return self.manda[i] == "Head" and (d.dot(up) > .055 * k or (d.dot(fr) < linea * k and d.dot(up) > -.05 * k))
        self.inflado(pelo, grueso, grueso * 1.6, lambda v: onda * math.sin((v - c).dot(up) * 190 / k + 3 * math.atan2((v - c).dot(iz), (v - c).dot(fr))))


# ------------------------------------------------------------------ fundición
def fundir(piezas, voxel, extra_caras=()):
    V, F = [], []
    for o in piezas:
        n = len(V)
        V += [v.co.copy() for v in o.data.vertices]
        F += [[n + i for i in p.vertices] for p in o.data.polygons]
    for o in piezas:
        bpy.data.objects.remove(o)
    ob = objeto("todo", V, F)
    aplica(ob, "REMESH", mode="VOXEL", voxel_size=voxel, use_smooth_shade=True)
    aplica(ob, "SMOOTH", factor=.5, iterations=3)
    # fuera las burbujas interiores y las migas
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    visto, islas = set(), []
    for v in bm.verts:
        if v.index in visto:
            continue
        pila, isla = [v], []
        visto.add(v.index)
        while pila:
            a = pila.pop()
            isla.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in visto:
                    visto.add(b.index)
                    pila.append(b)
        islas.append(isla)
    sobra = []
    bm.normal_update()
    for isla in islas:
        caras = {f for v in isla for f in v.link_faces}
        vol = 0.0
        for f in caras:
            q = [v.co for v in f.verts]
            for a in range(1, len(q) - 1):
                vol += q[0].dot(q[a].cross(q[a + 1])) / 6
        if len(isla) < 300 or vol <= 0:
            sobra += isla
    bmesh.ops.delete(bm, geom=sobra, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


MIEMBROS = {}


def revisar_nivel(ob, lod, v, f):
    """Que la reducción no se haya comido nada: mismos miembros que en la pieza entera."""
    if ob.name not in MIEMBROS:
        return
    base = Vector(np.array([x.co for x in ob.data.vertices]).min(0).tolist())
    bvh = BVHTree.FromPolygons([Vector(x) for x in v], f.tolist())
    faltan = [m for m, (p, tol) in MIEMBROS[ob.name].items() if (bvh.find_nearest(base + p)[3] or 9) > tol * (1, 1.25, 1.8)[lod]]
    print("COMPROBADO nivel", lod, ob.name, "faltan", faltan or "nada", flush=True)
    if faltan:
        print("Error: el nivel", lod, "pierde", faltan, flush=True)
        sys.exit(1)


def verificar(ob, nombre, puntos):
    """Para el guion si la figura no es una sola malla cerrada con todos sus miembros."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    abiertos = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.verts.ensure_lookup_table()
    visto, islas = set(), []
    for v in bm.verts:
        if v.index in visto:
            continue
        pila, n = [v], 0
        visto.add(v.index)
        while pila:
            a = pila.pop()
            n += 1
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in visto:
                    visto.add(b.index)
                    pila.append(b)
        islas.append(n)
    bvh = BVHTree.FromBMesh(bm)
    faltan = [m for m, (p, tol) in puntos.items() if (bvh.find_nearest(p)[3] or 9) > tol]
    base = Vector(np.array([v.co for v in ob.data.vertices]).min(0).tolist())
    MIEMBROS[ob.name] = {m: (p - base, tol) for m, (p, tol) in puntos.items()}
    bm.free()
    print("COMPROBADO", nombre, "islas", len(islas), "bordes abiertos", abiertos, "faltan", faltan or "nada", flush=True)
    if len(islas) != 1 or abiertos > 0 or faltan:
        print("Error: figura rota:", nombre, sorted(islas, reverse=True)[:6], abiertos, faltan, flush=True)
        sys.exit(1)


def miembros(h, desp, k, pies=True):
    """Dónde tiene que haber superficie: cabeza, las dos manos y los dos pies."""
    cab = h["Head"] + Vector((0, 0, .07 * k)) + desp
    p = {"cabeza": (cab, .14 * k), "cuello": (h["Neck"] + desp, .11 * k)}
    for s_ in "LR":
        p["mano " + s_] = (h[f"{s_} Hand"] + desp, .06 * k)
        if pies:
            p["pie " + s_] = (h[f"{s_} Foot"] + desp, .08 * k)
            p["pantorrilla " + s_] = ((h[f"{s_} Calf"] + h[f"{s_} Foot"]) / 2 + desp, .09 * k)
    return p


def reducir(ob, n, finos=(), alto=None):
    """Copia reducida a n triángulos; finos: esferas (centro, radio) donde se guarda más detalle (cara y manos)."""
    c = ob.copy()
    c.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(c)
    tris = sum(len(p.vertices) - 2 for p in c.data.polygons)
    if finos:
        g = c.vertex_groups.new(name="resto")
        pesos = []
        for v in c.data.vertices:
            w = 1.0
            for p, r in finos:
                if (v.co - p).length < r:
                    w = .35
            pesos.append(w)
        for w in (1.0, .35):
            g.add([i for i, x in enumerate(pesos) if x == w], w, "REPLACE")
    k = dict(ratio=min(1, n / tris), use_collapse_triangulate=True)
    if finos:
        k |= dict(vertex_group="resto", vertex_group_factor=1.5)
    aplica(c, "DECIMATE", **k)
    me = c.data
    me.calc_loop_triangles()
    V = np.array([v.co for v in me.vertices])
    F = np.array([t.vertices for t in me.loop_triangles])
    N = np.array([v.normal for v in me.vertices])
    bpy.data.objects.remove(c)
    if alto:                                                        # normales de la pieza entera: el detalle se ve aunque haya menos caras
        bvh, hn, hf = alto
        for i, v in enumerate(V):
            p, _, f, _ = bvh.find_nearest(Vector(v))
            n_ = sum((hn[j] for j in hf[f]), Vector()).normalized()
            if n_.dot(Vector(N[i])) > .5:
                N[i] = n_
    return V, F, N


def patina(V, F, N, base, hueco, semilla):
    """Color por vértice (lineal): verde apagado en los huecos y chorreones; más claro y gastado en lo saliente."""
    med = np.zeros_like(V)
    cnt = np.zeros(len(V))
    for k in range(3):
        for j in (1, 2):
            np.add.at(med, F[:, k], V[F[:, (k + j) % 3]])
            np.add.at(cnt, F[:, k], 1)
    med /= np.maximum(cnt, 1)[:, None]
    lado = np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1).mean()
    conc = np.clip(((med - V) * N).sum(1) / (lado * .7), -1, 1)
    for _ in range(3):
        s, c_ = conc.copy(), np.ones(len(V))
        for k in range(3):
            for j in (1, 2):
                np.add.at(s, F[:, k], conc[F[:, (k + j) % 3]])
                np.add.at(c_, F[:, k], 1)
        conc = s / c_
    C = np.empty((len(V), 3))
    for i, p in enumerate(V):
        q = Vector((p[0] * 5 + semilla, p[1] * 5, p[2] * 1.3))
        ch = max(0.0, noise.noise(q) + .5 * noise.noise(q * 2.7))
        if base[0] > .3:
            ch = max(0.0, noise.noise(Vector((p[0] * 13, p[1] * 13, p[2] * 1.6))) + .6 * noise.noise(Vector((p[0] * 6, p[1] * 6, p[2] * 3))) - .02) * 2.4
        g = noise.noise(Vector(p) * 2.2 + Vector((semilla, 0, 0)))
        v = max(0.0, conc[i]) * .9 + ch * .7
        c = np.array(base) * (1 + .18 * g + .35 * max(0.0, -conc[i]))
        C[i] = c + (np.array(hueco) - c) * min(1.0, v)
    return C


def guarda(nombre, partes):
    """partes: [(ob_fundido, [n0, n1, n2], finos, ranura, color_base, color_hueco)]"""
    sal = {}
    altos = {}
    for p in partes:
        me = p[0].data
        hf = [tuple(q.vertices) for q in me.polygons]
        altos[p[0].name] = (BVHTree.FromPolygons([v.co for v in me.vertices], hf), [v.normal.copy() for v in me.vertices], hf)
    ranuras = sorted({p[3] for p in partes})
    for lod in range(3):
        for r in ranuras:
            V, F, N, C, base = [], [], [], [], 0
            for ob, ns, finos, ran, cb, ch in partes:
                if ran != r or not ns[lod]:
                    continue
                v, f, n = reducir(ob, ns[lod], (), altos[ob.name])
                revisar_nivel(ob, lod, v, f)
                V.append(v)
                F.append(f + base)
                N.append(n)
                C.append(patina(v, f, n, cb, ch, len(V)))
                base += len(v)
            sal |= {f"V{lod}|{r}": np.concatenate(V), f"F{lod}|{r}": np.concatenate(F), f"N{lod}|{r}": np.concatenate(N), f"C{lod}|{r}": np.concatenate(C)}
        print("FIGURA", nombre, "nivel", lod, sum(len(sal[f"F{lod}|{r}"]) for r in ranuras), "triángulos", flush=True)
    np.savez_compressed(SAL / f"{nombre}.npz", **sal)


BRONCE = ((.040, .048, .038), (.055, .095, .072))        # Clay: patina apagada (sin foto de 1976-1991)
BLANCO = ((.330, .370, .310), (.035, .050, .038))      # McDonogh en la foto de Highsmith: blanquecino con churretes oscuros
VIEJO = ((.200, .225, .165), (.055, .072, .048))        # Franklin y McDonogh: patina palida (foto de 1968 y foto de Highsmith)


# ------------------------------------------------------------------ Henry Clay
def clay():
    vacia()
    P = Persona("Business_Male_02")
    alto = 1.822
    k = 3.3 / alto
    P.pierna("L", (.24, .10, -1), (.13, .03, -1), (1, .35, 0))
    P.pierna("R", (-.01, -.11, -1), (-.04, -.02, -1), (1, -.25, 0))
    P.apunta("Spine1", "Neck", (-.035, 0, 1))
    P.cabeza(giro=-.80, alza=.12)
    P.apunta("R UpperArm", "R Forearm", (-.08, -.22, -1))
    P.apunta("R Forearm", "R Hand", (.60, -.75, -.30))
    d = (P.pos("R Hand") - P.pos("R Forearm")).normalized()
    P.mano("R", d, (0, 0, 1), (0, 0, 0, 0), .55)
    d = (P.pos("R Hand") - P.pos("R Forearm")).normalized()
    for n_, curva in zip((1, 2, 3, 4), (.18, .27, .36, .46)):                         # dedos juntos, algo doblados
        seg = [f"R Finger{n_}", f"R Finger{n_}1", f"R Finger{n_}2"]
        lado = d.cross(Z).normalized()
        for j_, b in enumerate(seg):
            q = Matrix.Rotation(curva * (j_ + 1) / 2, 3, d.cross(Z).normalized()) @ d
            if j_ < 2:
                P.apunta(b, seg[j_ + 1], q)
            else:
                cur = P.pos(b) - P.pos(seg[j_ - 1])
                P.gira(b, cur.rotation_difference(q))
    sl = P.pos("L UpperArm")
    tapa = 1.04 / k
    mano_l = V3(sl.x - .02, sl.y + .20, tapa + .085)
    P.brazo("L", mano_l, (-.7, .5, .2))
    P.mano("L", (.45, .15, -.85), (.05, -.3, -1), (.18, .28, .36, .42), .15)
    C = P.hornea(k)
    C.subdivide = 2
    h = C.h
    z0 = min(v.z for v in C.V)
    cin, cue = h["Pelvis"].z + .05 * k, h["Neck"].z
    C.basto([f for f in C.F if not all(C.suf(i, "R Hand", "R Finger") for i in f)])
    # mano derecha hecha aparte: tumbada, palma arriba, dedos juntos y algo doblados, siguiendo el antebrazo
    w = h["R Hand"]
    d = (w - h["R Forearm"]).normalized()
    d = (d + V3(0, 0, -.04)).normalized()
    a = d.cross(Z).normalized()                                                       # ancho de la palma
    arriba = a.cross(d).normalized()
    C.tubo([w - d * .03 * k, w + d * .025 * k, w + d * .06 * k, w + d * .095 * k], [.026 * k, .036 * k, .047 * k, .044 * k], 14, chato=.42, fuera=None)
    for j in range(4):
        b = w + d * .092 * k + a * (j - 1.5) * .0215 * k
        largo = (.085, .097, .092, .075)[j] * k
        pts = [b]
        for t, sube in ((.34, .05), (.68, .24), (1.0, .50)):
            pts.append(pts[-1] + (d * math.cos(sube) + arriba * math.sin(sube)) * largo / 3)
        C.tubo(pts, [.0125 * k, .012 * k, .0112 * k, .0095 * k], 10)
    signo = 1 if a.y > 0 else -1                                                      # el pulgar, por fuera (lejos del cuerpo)
    pulgar = -signo
    b = w + d * .03 * k + a * pulgar * .035 * k
    C.tubo([b, b + (d * .7 + a * pulgar * .55 + arriba * .15) * .045 * k, b + (d * 1.0 + a * pulgar * .55 + arriba * .45) * .062 * k], [.017 * k, .0135 * k, .0105 * k], 10)
    print("MANO", tuple(round(x, 3) for x in w + V3(0, 0, 6.48 - z0)), "dir", tuple(round(x, 2) for x in d), flush=True)
    # pantalón largo, ancho sobre el zapato
    lisas = C.arrugas(.006 * k, [(h["L Calf"], .22 * k, 95 / k), (h["R Calf"], .2 * k, 95 / k), (h["Pelvis"], .2 * k, 70 / k), (h["L Foot"], .16 * k, 130 / k), (h["R Foot"], .16 * k, 130 / k)])
    def arr(v):                                                                    # pliegues en zigzag de las perneras
        z = (v.z - z0) / k
        g = math.asin(math.sin(z * 55 + math.atan2(v.y, v.x + .001) * 2.0 + 1.5 * math.sin(v.y * 30))) / (math.pi / 2)
        fuerza = .35 + .65 * max(math.exp(-((z - .50) / .14) ** 2), math.exp(-((z - .12) / .12) ** 2), math.exp(-((z - .92) / .08) ** 2))
        return lisas(v) + .0085 * k * g * fuerza
    C.inflado(lambda i: C.suf(i, "Thigh", "Calf", "Pelvis"), .008 * k, .012 * k, arr)
    for s_ in "LR":
        c, f = h[f"{s_} Calf"], h[f"{s_} Foot"]
        C.tubo([c, c.lerp(f, .35), c.lerp(f, .7), f + V3(0, 0, .025 * k), f + V3(.012 * k, 0, -.012 * k)], [.066 * k, .060 * k, .056 * k, .060 * k, .052 * k], 16)
    # chaleco con sus pliegues y levita abierta
    C.inflado(lambda i: C.suf(i, "Spine", "Clavicle", "Pelvis") and cin - .02 * k < C.V[i].z < cue, .006 * k, .012 * k, lambda v: .005 * k * math.sin(v.z * 130 / k + 3 * noise.noise(v * 5)) if v.z < cin + .28 * k else 0)

    C.tronco(cin - .02 * k, h["L UpperArm"].z - .02 * k, .026 * k, .015 * k, lambda t: (.075 + .06 * max(0, t - .35) - .03 * max(0, t - .85) * 6) * k)
    for s_ in "LR":
        C.manga(s_, .058 * k, .040 * k, vuelta=False, fin=.93)
    iz, de = C.faldon(cin + .05 * k, h["L Calf"].z - .14 * k, .95, 2.05, .030 * k, .045 * k, 9, .017 * k, .032 * k, cola=.04 * k)
    # solapas y cuello
    for s_ in (1, -1):
        pts, an, nor = [], [], []
        for t, y, w in ((.34, .075, .012), (.46, .082, .032), (.58, .092, .054), (.70, .105, .064), (.80, .098, .028), (.90, .086, .046), (.97, .064, .040)):
            z = cin + (cue - cin) * t
            pts.append(C.frente(s_ * y * k, z, .044 * k))
            an.append(V3(0, s_ * w * k, 0))
            nor.append(V3(1, s_ * .3, 0).normalized())
        C.cinta(pts, an, nor, .012 * k, .006 * k)
    n = h["Neck"]
    C.aro(n + V3(-.01 * k, 0, .012 * k), (-.2, 0, 1), .074 * k, .022 * k, abierto=.55)
    # corbatín atado y cuello de la camisa
    for zz, r in ((.028, .064), (.048, .062)):
        C.aro(n + V3(.006 * k, 0, zz * k), (-.05, 0, 1), r * k, .014 * k)
    nudo = C.frente(0, cue - .005 * k, .03 * k)
    C.bola(nudo, .026 * k, (.8, 1.3, .9))
    for s_ in (1, -1):
        C.cinta([nudo, nudo + V3(.004 * k, s_ * .045 * k, -.012 * k), nudo + V3(-.004 * k, s_ * .07 * k, -.038 * k)],
                [V3(0, 0, .018 * k), V3(0, 0, .028 * k), V3(0, 0, .016 * k)], [X] * 3, .012 * k)
    for t in (.10, .23, .36, .49):
        z = cin + (cue - cin) * t
        C.botones([C.frente(0, z, .024 * k)], .0085 * k)
        C.botones([C.frente(s_ * .11 * k, z, .048 * k) for s_ in (1, -1)], .012 * k)
    for s_ in (1, -1):                                                              # zapatos con suela
        f = h[("L" if s_ > 0 else "R") + " Foot"]
        C.bola(f + V3(.075 * k, s_ * .012 * k, -.052 * k), .05 * k, (1.9, .95, .6))
    # pelo: frente muy despejada, largo sobre las orejas y la nuca
    for i in range(60):
        az = -math.pi + 2 * math.pi * (i + .5) / 60
        if abs(az) < 1.15:
            continue
        atras = abs(az) > 2.1
        C.mechon(az, 1.0 - .25 * (abs(az) < 1.8), -.05 if not atras else -.25, .035 * k if atras or abs(az) > 1.7 else .012 * k, .012 * k, .006 * k, .012 * k, .35, i)
    for i in range(9):                                                              # mechones finos peinados hacia atrás
        C.mechon(-.9 + .225 * i, .95 + .12 * math.cos(i), 1.35, 0, .005 * k, 0, 0, .75, 100 + i)
    for j, t in enumerate((.04, .12, .20, .28, .36, .44)):                       # pliegues horizontales del chaleco
        z = cin + (cue - cin) * t
        C.tubo([C.frente(y * k, z + .007 * k * math.cos(y * 40 + j), .020 * k) for y in (-.07, -.035, 0, .035, .07)], [.006 * k, .010 * k, .011 * k, .010 * k, .006 * k], 6)
    for s_ in (1, -1):                                                            # hombros cerrados
        C.bola(h[("L" if s_ > 0 else "R") + " UpperArm"] + V3(0, -s_ * .012 * k, -.008 * k), .068 * k, (.9, 1, .85))
    c, fr, iz, up = C.cabeza_marco()                                              # cejas, pomulos y nariz
    for s_ in (1, -1):
        C.bola(C.sup(c + fr * .3 * k + iz * s_ * .045 * k - up * .02 * k, -fr, -.006 * k), .018 * k, (.8, 1.1, .7))
    C.tubo([C.sup(c + fr * .3 * k + up * z * k, -fr, d * k) for z, d in ((.0, .002), (-.022, .009), (-.042, .012))], [.006 * k, .008 * k, .010 * k], 8)
    for s_ in (1, -1):
        C.tubo([C.sup(c + fr * .3 * k + iz * s_ * y * k + up * (z * k), -fr, .002 * k) for y, z in ((.012, -.004), (.032, .006), (.052, -.002))], [.0055 * k, .007 * k, .004 * k], 6)
    finos = [(h["Head"] + V3(0, 0, .07 * k), .15 * k), (h["L Hand"].lerp(h["L Finger2"], .7), .09 * k), (h["R Hand"].lerp(h["R Finger2"], .7), .09 * k)]
    pie = 6.42
    fig = fundir(C.piezas, .0058 * k)
    verificar(fig, "clay", miembros(h, V3(0, 0, 0), k))
    desp = V3(0, 0, pie + .06 - z0)
    for v in fig.data.vertices:
        v.co += desp
    finos = [(p + desp, r) for p, r in finos]
    # atril y plinto redondo, aparte para que sus aristas queden vivas
    mano = h["L Hand"].lerp(h["L Finger2"], .8) + desp
    cx, cy, ct = mano.x, mano.y + .02, mano.z - .075
    piezas = []

    def prisma(cx, cy, perfil, lados, giro=0.0):
        V, F = [], []
        for z, r in perfil:
            for j in range(lados):
                a = giro + 2 * math.pi * j / lados
                V.append(V3(cx + r * math.cos(a), cy + r * math.sin(a), z))
        for i in range(len(perfil) - 1):
            for j in range(lados):
                F.append((i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j))
        F.append(tuple(range(lados - 1, -1, -1)))
        F.append(tuple(range((len(perfil) - 1) * lados, len(perfil) * lados)))
        return objeto("a", V, F)
    q = math.pi / 4
    base = pie + .04
    piezas.append(prisma(cx, cy, [(base, .32), (base + .09, .32), (base + .12, .28), (base + .15, .255), (ct - .13, .24), (ct - .11, .27), (ct - .07, .275), (ct - .05, .31), (ct, .31), (ct + .012, .29)], 8, math.pi / 8))
    piezas.append(prisma(.0, 0, [(pie, .70), (pie + .07, .70), (pie + .09, .67)], 40))
    atril = fundir(piezas, .012)
    guarda("clay", [(fig, [44000, 9000, 1500], finos, "monumentos_patina", *BRONCE), (atril, [1800, 600, 200], (), "monumentos_patina", *BRONCE)])


# ------------------------------------------------------------------ Benjamin Franklin
def franklin():
    vacia()
    P = Persona("Business_Male_07")
    k = 2.45 / 1.795
    P.pierna("R", (.17, -.10, -1), (.07, -.02, -1), (1, -.45, 0))
    P.pierna("L", (-.05, .13, -1), (-.03, .02, -1), (1, .3, 0))
    P.cabeza(giro=-.06, alza=.04)
    s = P.pos("R UpperArm")
    P.brazo("R", s + V3(.05, -.15, -.52), (-1, -.3, 0))
    P.mano("R", (.12, -.02, -1), (.15, 1, 0), (.3, .45, .6, .65), .25)
    sl = P.pos("L UpperArm")
    P.brazo("L", sl + V3(.19, -.02, -.38), (-.3, 1, 0))
    P.mano("L", (.25, -.9, -.35), (-1, -.1, 0), (.8, .9, 1.0, 1.05), .45)
    C = P.hornea(k)
    C.subdivide = 2
    h = C.h
    z0 = min(v.z for v in C.V)
    cin, cue = h["Pelvis"].z + .05 * k, h["Neck"].z
    C.basto()
    rod = (h["L Calf"].z + h["R Calf"].z) / 2
    arr = C.arrugas(.006 * k, [(h["L Calf"], .2 * k, 100 / k), (h["R Calf"], .2 * k, 100 / k), (h["Pelvis"], .22 * k, 65 / k)])
    C.inflado(lambda i: C.suf(i, "Thigh", "Calf", "Pelvis") and C.V[i].z > rod - .075 * k, .016 * k, .012 * k, arr)
    for s_ in "LR":
        t, c, f = h[f"{s_} Thigh"], h[f"{s_} Calf"], h[f"{s_} Foot"]
        a = c.lerp(f, .17)
        C.tubo([c.lerp(t, .1), c, a], [.068 * k, .063 * k, .060 * k], 16)             # calzón hasta debajo de la rodilla
        d = (f - c).normalized()
        C.aro(a, d, .058 * k, .010 * k)
        for j in range(3):
            C.bola(a - d * (.015 + .03 * j) * k + V3(.01, (1 if s_ == "L" else -1), 0).normalized() * .068 * k, .008 * k)
        C.tubo([a, c.lerp(f, .38), c.lerp(f, .62), c.lerp(f, .88), f], [.052 * k, .057 * k, .045 * k, .033 * k, .038 * k], 16)   # medias
        fr = V3(1, -.45 if s_ == "R" else .3, 0).normalized()
        giro = fr.to_track_quat("X", "Z")
        C.bola(f + fr * .07 * k + V3(0, 0, -.045 * k), .055 * k, (2.0, .95, .62), giro)
        C.cinta([f + fr * .03 * k + V3(0, 0, .0), f + fr * .058 * k + V3(0, 0, .045 * k), f + fr * .062 * k + V3(0, 0, .078 * k)],
                [fr.cross(Z) * w * k for w in (.07, .085, .066)], [fr] * 3, .012 * k)          # lengüeta alta
        C.bola(f + fr * .085 * k + V3(0, 0, -.004 * k), .022 * k, (.7, 1.6, .9), giro)
        C.tubo([f + fr * -.05 * k + V3(0, 0, -.06 * k), f + fr * -.035 * k + V3(0, 0, -.085 * k)], [.035 * k, .033 * k], 10)

    # chaleco abotonado, con faldoncillos y carteras
    C.inflado(lambda i: C.suf(i, "Spine", "Clavicle", "Pelvis") and cin - .03 * k < C.V[i].z < cue - .02 * k, .014 * k, .012 * k)
    C.faldon(cin + .02 * k, cin - .17 * k, .05, .48, .026 * k, .008 * k, 9, .004 * k, .013 * k, na=72, nz=12)

    C.tronco(cin - .03 * k, h["L UpperArm"].z - .02 * k, .040 * k, .016 * k, lambda t: (.11 - .06 * max(0, t - .7) * 3.3) * k)
    for s_ in "LR":
        C.manga(s_, .060 * k, .048 * k, vuelta=True, fin=.90)
    iz, de = C.faldon(cin + .03 * k, rod - .12 * k, .62, 1.05, .042 * k, .10 * k, 8, .024 * k, .032 * k, fase=1.1)
    # cantos de la casaca: tira y botones en el derecho
    for s_ in (1, -1):
        pts = [C.frente(s_ * (.112 - .05 * max(0, t - .7) * 3.3) * k, cin + (cue - cin) * t, .046 * k) for t in (0, .2, .4, .6, .75, .87, .96)]
        C.cinta(pts, [V3(0, .030 * k, 0)] * 7, [X] * 7, .016 * k)
    C.botones([C.frente(-.125 * k, cin + (cue - cin) * t, .058 * k) for t in (.02, .17, .32, .47, .62, .76, .87)], .013 * k)
    for j, p in enumerate(iz[1:9]):
        C.cinta([iz[j + 1], iz[j + 2]], [V3(0, .03 * k, 0)] * 2, [X] * 2, .016 * k)
        C.cinta([de[j + 1], de[j + 2]], [V3(0, .03 * k, 0)] * 2, [X] * 2, .016 * k)
    C.botones([C.frente(0, cin + (cue - cin) * t, .03 * k) for t in (-.02, .075, .17, .265, .36, .455, .55, .645, .73, .80)], .0095 * k)
    for s_ in (1, -1):                                                              # carteras
        z = cin - .015 * k
        pts = [C.frente(s_ * y * k, z + dz * k, .03 * k) for y, dz in ((.035, -.012), (.075, 0), (.115, .006))]
        C.cinta(pts, [V3(0, 0, .034 * k)] * 3, [X] * 3, .012 * k)
        C.botones([p + V3(.012 * k, 0, -.018 * k) for p in pts], .007 * k)
    n = h["Neck"]
    C.aro(n + V3(-.012 * k, 0, .01 * k), (-.18, 0, 1), .082 * k, .016 * k, abierto=.6)      # cuello vuelto
    C.aro(n + V3(.008 * k, 0, .035 * k), (-.05, 0, 1), .064 * k, .014 * k)
    for j in range(5):                                                              # chorrera de encaje
        z = cue - (.012 + .022 * j) * k
        w = (.085 - .012 * j) * k
        pts = [C.frente(t * w / 2, z + .006 * k * math.sin(t * 9), .034 * k + .006 * k * math.cos(t * 11)) for t in np.linspace(-1, 1, 9)]
        C.tubo(pts, [.009 * k] * 9, 8)
    # calva arriba y melena hasta los hombros
    for i in range(64):
        az = -math.pi + 2 * math.pi * (i + .5) / 64
        if abs(az) < 1.2:
            continue
        lado = abs(az) < 2.0
        C.mechon(az, .80 if lado else .95, .05, (.115 if lado else .135) * k, .013 * k, .008 * k, (.024 if lado else .03) * k, .1, i)
        C.mechon(az + .03, .35, -.15, .10 * k, .011 * k, .012 * k, .03 * k, .05, 200 + i)
    c, fr, iz_, up = C.cabeza_marco()                                              # papada y mofletes
    for s_ in (1, -1):
        C.bola(c + fr * .055 * k + iz_ * s_ * .042 * k - up * .068 * k, .028 * k, (1, 1, .85))
    C.bola(c + fr * .048 * k - up * .098 * k, .034 * k, (1, 1.2, .65))
    finos = [(h["Head"] + V3(0, 0, .07 * k), .15 * k), (h["L Hand"].lerp(h["L Finger2"], .7), .09 * k), (h["R Hand"].lerp(h["R Finger2"], .7), .09 * k)]
    pie = 2.50
    fig = fundir(C.piezas, .0057 * k)
    verificar(fig, "franklin", miembros(h, V3(0, 0, 0), k))
    desp = V3(-h["Pelvis"].x + .02, -h["Pelvis"].y, pie - .012 - z0)
    for v in fig.data.vertices:
        v.co += desp
    finos = [(p + desp, r) for p, r in finos]
    guarda("franklin", [(fig, [46000, 10500, 1700], finos, "monumentos_patina", *VIEJO)])


# ------------------------------------------------------------------ John McDonogh: niño, niña y busto
def nino():
    """De puntillas sobre la cartela, pegado a la columna, de espaldas: la izquierda en alto hacia el busto y la derecha estirada abajo dando la mano."""
    P = Persona("Male_Child_01")
    k = 1.50 / 1.433
    P.arm.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ P.arm.matrix_world      # mira a -x (a la columna)
    bpy.context.view_layer.update()
    P.pierna("L", (-.03, -.03, -1), (.02, -.01, -1), (-.55, -.3, -.55))
    P.pierna("R", (-.10, .10, -1), (.09, .02, -1), (-.55, .35, -.55))
    P.apunta("Spine", "Spine2", (.05, -.10, 1))
    P.apunta("Spine2", "Neck", (.10, -.07, 1))
    P.cabeza(giro=-.35, alza=.85, ladeo=.0)
    cl = (P.pos("R UpperArm") - P.pos("R Clavicle")).normalized()
    P.apunta("R Clavicle", "R UpperArm", cl + V3(0, 0, -1.15))                       # el hombro derecho cae
    sl = P.pos("L UpperArm")
    P.brazo("L", sl + V3(-.14, -.12, .37), (.2, -1, 0))
    P.mano("L", (-.35, .1, 1), (-1, 0, -.2), (.45, .55, .65, .75), .3)
    sr = P.pos("R UpperArm")
    u = V3(.34, .44, -.83).normalized()
    P.brazo("R", sr + u * .6, (1, .3, 0))
    P.mano("R", u, (1, 0, 0), (1.1, 1.25, 1.3, 1.35), .7)
    C = P.hornea(k)
    h = C.h
    z0 = min(v.z for v in C.V)
    cin, cue = h["Pelvis"].z + .045 * k, h["Neck"].z
    # pies descalzos: se quita el zapato y se modela el pie con sus dedos
    descalzo = [f for f in C.F if not all(C.suf(i, "Foot", "Toe") for i in f)]
    C.basto(descalzo)
    for s_ in "LR":
        f = h[f"{s_} Foot"]
        fr = V3(-1, -.3 if s_ == "L" else .35, 0).normalized()
        lado = fr.cross(Z)
        punta = f + fr * .10 * k + V3(0, 0, -.075 * k)
        C.tubo([f + V3(0, 0, .03 * k), f + fr * .0 * k + V3(0, 0, -.02 * k), f.lerp(punta, .5), punta], [.032 * k, .035 * k, .032 * k, .026 * k], 10)
        C.bola(f - fr * .015 * k + V3(0, 0, -.015 * k), .028 * k)
        for j in range(5):
            C.bola(punta + lado * (j - 2) * .014 * k + fr * (.014 - .002 * abs(j - 1)) * k, .011 * k, (1.3, 1, .9))
    rod = (h["L Calf"].z + h["R Calf"].z) / 2
    arr = C.arrugas(.007 * k, [(h["L Calf"], .16 * k, 120 / k), (h["R Calf"], .16 * k, 120 / k), (h["Pelvis"], .2 * k, 85 / k), (h["Spine1"], .22 * k, 80 / k)])
    C.inflado(lambda i: C.suf(i, "Thigh", "Calf", "Pelvis") and rod - .07 * k < C.V[i].z < cin + .02 * k, .012 * k, .012 * k, arr)
    for s_ in "LR":
        c, f = h[f"{s_} Calf"], h[f"{s_} Foot"]
        C.aro(c.lerp(f, .2), f - c, .042 * k, .010 * k)                               # pretina bajo la rodilla
    C.inflado(lambda i: C.suf(i, "Spine", "Clavicle", "Pelvis") and cin - .02 * k < C.V[i].z < cue, .018 * k, .013 * k, C.arrugas(.011 * k, [(h["Spine1"], .25 * k, 70 / k), (h["L UpperArm"], .2 * k, 90 / k), (h["R UpperArm"], .2 * k, 90 / k)]))
    C.aro(C.eje(cin), Z, float(np.mean(C.radios(cin, C.eje(cin), np.linspace(0, 6.28, 20), .03 * k))) + .012 * k, .014 * k, chato=1.2)
    for s_ in "LR":
        A, E, M = h[f"{s_} UpperArm"], h[f"{s_} Forearm"], h[f"{s_} Hand"]
        C.tubo([A, A.lerp(E, .3), A.lerp(E, .65), E, E.lerp(M, .1)], [.055 * k, .050 * k, .043 * k, .042 * k, .037 * k], 12)
        C.tubo([E, E.lerp(M, .5), M], [.032 * k, .028 * k, .022 * k], 10)
        for j, t in enumerate((.0, .13)):
            C.aro(E.lerp(M, t), M - E, (.040 - .002 * j) * k, .011 * k)               # manga remangada
    n = h["Neck"]
    C.aro(n + V3(0, 0, .012 * k), (.1, 0, 1), .060 * k, .012 * k)
    atras = lambda y, z, d: C.sup(C.eje(z) + V3(1.0, y, 0), (-1, 0, 0), 0) + V3(d, 0, 0)
    pts = [atras(0, cue - z * k, .022 * k) for z in (.015, .05, .09, .13)]
    C.cinta(pts, [V3(0, w * k, 0) for w in (.13, .20, .20, .17)], [X] * 4, .013 * k, .006 * k)
    C.casco(.008 * k, .004 * k)
    C.rizos(170, .019 * k, -.15, .7, semilla=11)                                     # pelo corto rizado
    finos = [(h["Head"] + V3(0, 0, .06 * k), .14 * k)]
    fig = fundir(C.piezas, .0052 * k)
    desp = V3(.50 - (h["L Foot"].x + h["R Foot"].x) / 2, -.10 - (h["L Foot"].y + h["R Foot"].y) / 2, 1.372 - min(v.co.z for v in fig.data.vertices))
    for v in fig.data.vertices:
        v.co += desp
    verificar(fig, "nino", miembros(h, desp, k))
    w = h["R Hand"] + desp
    dedos = h["R Finger2"] + desp
    return fig, [(p + desp, r) for p, r in finos], w, (dedos - w).normalized()


def nina(mano_nino, u):
    """En el escalón, cara levantada hacia él, su derecha estirada arriba cogida a la mano del niño y un libro en la izquierda."""
    P = Persona("Female_Child_01")
    k = 1.50 / 1.433
    yaw = math.radians(-62)
    R = Matrix.Rotation(yaw, 3, "Z")
    P.arm.matrix_world = Matrix.Rotation(yaw, 4, "Z") @ P.arm.matrix_world
    bpy.context.view_layer.update()
    P.pierna("L", R @ V3(.03, .04, -1), R @ V3(0, 0, -1), R @ V3(1, .2, 0))
    P.pierna("R", R @ V3(-.03, -.05, -1), R @ V3(-.02, 0, -1), R @ V3(1, -.3, -.25))
    P.apunta("Spine1", "Neck", V3(-.04, -.30, 1))                                     # se estira hacia el niño
    P.apunta("Neck", "Head", V3(.02, .04, 1))                                       # la cabeza, derecha aunque el cuerpo se ladee
    P.cabeza(giro=-.25, alza=.45)
    cl = P.pos("R UpperArm") - P.pos("R Clavicle")
    P.apunta("R Clavicle", "R UpperArm", cl.normalized() + V3(0, 0, .75))
    pie = V3(.90, .70, .39)
    pel = (P.pos("L Foot") + P.pos("R Foot")) / 2
    zs = min(P.pos("L Toe0").z, P.pos("R Toe0").z) - .02
    base = V3(pel.x, pel.y, zs)
    muneca = mano_nino + u * .082 + V3(.022, 0, 0)                                     # las palmas se cruzan
    S = P.pos("R UpperArm")
    largo = (P.pos("R Forearm") - S).length + (P.pos("R Hand") - P.pos("R Forearm")).length
    s_fin = pie + (S - base) * k                                                      # el pie sigue en el escalon: se mueve solo en planta
    alcanza = largo * k * .99
    dz = muneca.z - s_fin.z
    llano = V3(muneca.x - s_fin.x, muneca.y - s_fin.y, 0)
    sobra = llano.length - math.sqrt(max(0.0, alcanza ** 2 - dz ** 2))
    if sobra > 0:
        pie += llano.normalized() * sobra
    pie.y = max(pie.y, .55)                                                           # a la derecha, sin tapar la cartela
    if math.hypot(pie.x, pie.y) < 1.0:                                                # ni meterse en el tambor
        g = 1.0 / math.hypot(pie.x, pie.y)
        pie.x, pie.y = pie.x * g, pie.y * g
    print("BRAZO nina: falta en alto %.3f m" % max(0.0, abs(dz) - alcanza), flush=True)
    obj = (muneca - pie) / k + base
    P.brazo("R", obj, V3(.2, .3, -1))
    P.mano("R", -u, V3(-1, 0, 0), (.7, .8, .9, 1.0), .5)
    sl = P.pos("L UpperArm")
    P.brazo("L", sl + R @ V3(.03, .12, -.38), R @ V3(-1, .3, 0))
    P.mano("L", R @ V3(.2, -.1, -1), R @ V3(.1, -1, 0), (.5, .6, .7, .75), .3)
    C = P.hornea(k)
    h = C.h
    z0 = min(v.z for v in C.V)
    cin, cue = h["Spine1"].z, h["Neck"].z
    C.basto()
    C.inflado(lambda i: C.suf(i, "Spine", "Clavicle", "Pelvis") and h["Pelvis"].z < C.V[i].z < cue, .016 * k, .012 * k)
    C.faldon(cin + .03 * k, z0 + .23 * k, .0, .0, .026 * k, .095 * k, 21, .014 * k, .026 * k, na=150, nz=34, frente=yaw)
    C.aro(C.eje(cin + .03 * k), Z, float(np.mean(C.radios(cin, C.eje(cin), np.linspace(0, 6.28, 20), .03 * k))) + .03 * k, .013 * k, chato=1.1)
    for s_ in "LR":
        A, E, M = h[f"{s_} UpperArm"], h[f"{s_} Forearm"], h[f"{s_} Hand"]
        g_ = 1.0 if s_ == "L" else .72
        C.tubo([A, A.lerp(E, .25), A.lerp(E, .55), A.lerp(E, .78), A.lerp(E, .86)], [.05 * k, .09 * k * g_, .08 * k * g_, .042 * k, .034 * k], 16)     # manga de farol
        C.tubo([A.lerp(E, .8), E, E.lerp(M, .5), M], [.033 * k, .031 * k, .027 * k, .022 * k], 10)
    n = h["Neck"]
    for j, (dz, r, onda) in enumerate(((-.05, .115, .016), (-.105, .150, .024))):     # cuello grande de volantes
        pts = []
        for t in np.linspace(0, 2 * math.pi, 49):
            rr = r * k
            d = V3(math.cos(t), math.sin(t), 0)
            c = C.eje(n.z + dz * k)
            p, *_ = C.bvh.ray_cast(c + d * .6, -d)
            if p is not None and (p - c).length < .2 * k:
                rr = min(rr, (p - c).length + .038 * k)
            pts.append(c + d * rr + V3(0, 0, onda * k * math.sin(t * 15 + j)))
        C.cinta(pts, [V3(0, 0, .055 * k)] * 49, [(p - C.eje(p.z)).normalized() for p in pts], .013 * k)
    C.aro(n + V3(0, 0, .015 * k), Z, .050 * k, .011 * k)
    # melena ondulada hasta los hombros, maciza, con lazo
    C.casco(.014 * k, .004 * k, .02)
    for i in range(13):
        az = 1.55 + (2 * math.pi - 3.1) * i / 12
        az = az - 2 * math.pi if az > math.pi else az
        C.mechon(az, .25, -.35, .085 * k, .030 * k, .012 * k, .014 * k, .1, i)
    c, frc, iz, up = C.cabeza_marco()
    nudo = c - frc * .11 * k + up * .045 * k
    C.bola(nudo, .018 * k)
    for s_ in (1, -1):
        lazo = [nudo, nudo + iz * s_ * .055 * k + up * .03 * k - frc * .01 * k, nudo + iz * s_ * .07 * k - up * .012 * k, nudo + iz * s_ * .012 * k - up * .008 * k]
        C.tubo(lazo, [.010 * k, .013 * k, .013 * k, .009 * k], 8)
        C.tubo([nudo, nudo + iz * s_ * .035 * k - up * .075 * k - frc * .02 * k], [.012 * k, .007 * k], 6)
    m = h["L Hand"].lerp(h["L Finger2"], .9)
    q = R.to_quaternion()
    V = [m + q @ V3(sx * .08 * k, sy * .022 * k, sz * .10 * k) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    C.pon(V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)])
    finos = [(h["Head"] + V3(0, 0, .06 * k), .14 * k)]
    pel = (h["L Foot"] + h["R Foot"]) / 2
    desp = V3(pie.x - pel.x, pie.y - pel.y, pie.z - z0)
    centro = mano_nino + u * .058 - desp                                              # el puño del niño envuelve su mano
    lado = u.orthogonal().normalized()
    otro = u.cross(lado)
    C.bola(centro, .033 * k, (1, 1, 1))
    for j in range(4):
        base = centro + u * (j - 1.5) * .019 * k
        C.tubo([base + (lado * math.cos(a) + otro * math.sin(a)) * .037 * k for a in np.linspace(.3 * j * .2, 4.6, 12)], [.0105 * k] * 12, 8)
    C.tubo([mano_nino - u * .01 - desp, centro - lado * .02 * k], [.022 * k, .028 * k], 10)
    fig = fundir(C.piezas, .0046 * k)
    for v in fig.data.vertices:
        v.co += desp
    verificar(fig, "nina", miembros(h, desp, k))
    w = h["R Hand"] + desp
    palma_g = w.lerp(h["R Finger2"] + desp, .55)
    palma_b = mano_nino + u * .05
    print("AGARRE: nino", tuple(round(x, 3) for x in palma_b), "nina", tuple(round(x, 3) for x in palma_g), "separacion %.3f m" % (palma_g - palma_b).length, "pie nina", tuple(round(x, 2) for x in pie), flush=True)
    if (palma_g - palma_b).length > .045:
        print("Error: las manos no se tocan", flush=True)
        sys.exit(1)
    return fig, [(p + desp, r) for p, r in finos]


def busto():
    P = Persona("Business_Male_04")
    k = 1.78
    P.cabeza(giro=.34, alza=.03)
    C = P.hornea(k)
    h = C.h
    cue = h["Neck"].z
    corte = cue - .225 * k
    ancho = lambda z: (.135 + .10 * min(1, max(0, (z - corte) / (.13 * k)))) * k

    C.basto()
    C.tronco(corte - .03 * k, h["L UpperArm"].z - .02 * k, .018 * k, .015 * k, lambda t: .004 * k)
    n = h["Neck"]
    # levita: solapas anchas, cuello alto y gran lazo
    for s_ in (1, -1):
        pts, an = [], []
        for t, y, w in ((0.0, .02, .025), (.3, .055, .042), (.6, .092, .068), (.78, .112, .075), (.92, .095, .04), (1.0, .068, .04)):
            z = corte + .035 * k + (cue - corte - .045 * k) * t
            pts.append(C.frente(s_ * y * k, z, .026 * k))
            an.append(V3(0, s_ * w * k, 0))
        C.cinta(pts, an, [V3(1, s_ * .35, 0).normalized()] * 6, .022 * k, .004 * k)
    C.aro(n + V3(-.012 * k, 0, .015 * k), (-.2, 0, 1), .08 * k, .019 * k, abierto=.65)
    for zz, r in ((.03, .064), (.052, .061)):
        C.aro(n + V3(.008 * k, 0, zz * k), (-.05, 0, 1), r * k, .014 * k)
    for s_ in (1, -1):                                                              # picos del cuello de la camisa
        C.cinta([n + V3(.048 * k, s_ * .038 * k, .05 * k), n + V3(.072 * k, s_ * .048 * k, .085 * k)], [V3(0, s_ * .03 * k, 0), V3(0, s_ * .006 * k, 0)], [X] * 2, .01 * k)
    nudo = C.frente(0, cue - .018 * k, .038 * k)
    C.bola(nudo, .026 * k, (.8, 1.2, 1))
    for s_ in (1, -1):
        C.cinta([nudo, nudo + V3(.016 * k, s_ * .045 * k, .014 * k), nudo + V3(-.006 * k, s_ * .09 * k, -.012 * k)], [V3(0, 0, w * k) for w in (.022, .052, .032)], [X] * 3, .013 * k, .012 * k)
        C.cinta([nudo, nudo + V3(.004 * k, s_ * .032 * k, -.05 * k), nudo + V3(-.006 * k, s_ * .05 * k, -.098 * k)], [V3(0, w * k, 0) for w in (.018, .032, .042)], [X] * 3, .011 * k)
    for j in range(4):
        C.botones([C.frente(0, cue - (.085 + .032 * j) * k, .016 * k)], .009 * k)
    # melena peinada a un lado, hasta el cuello
    for i in range(60):
        az = -math.pi + 2 * math.pi * (i + .5) / 60
        if abs(az) < 1.15:
            continue
        C.mechon(az, 1.2, -.05, .10 * k if abs(az) > 1.5 else .035 * k, .016 * k, .013 * k, .032 * k, .25, i)
    for i in range(16):
        C.mechon(-1.1 + .15 * i, 1.05, 1.42, 0, .009 * k, 0, 0, .8, 500 + i)
    c, fr, iz, up = C.cabeza_marco()                                              # cara enjuta: nariz larga, cejas y labios
    cara = lambda y, z, f=0.0: C.sup(c + fr * .3 * k + iz * y * k + up * z * k, -fr, f * k)
    C.tubo([cara(0, .0, .002), cara(0, -.022, .010), cara(0, -.043, .014)], [.006 * k, .008 * k, .010 * k], 8)
    for s_ in (1, -1):
        C.tubo([cara(s_ * y, z, .002) for y, z in ((.010, .006), (.030, .015), (.052, .008))], [.0055 * k, .0075 * k, .004 * k], 6)
    C.tubo([cara(y, -.066, .001) for y in (-.022, 0, .022)], [.003 * k, .0055 * k, .003 * k], 6)
    finos = [(h["Head"] + V3(0, 0, .07 * k), .16 * k)]
    fig = fundir(C.piezas, .0036 * k)
    # corte del busto: por abajo en curva y los hombros en bisel
    c0 = C.eje(corte)
    perfil = [(-.05, 0), (.05, 0), (.095, .012), (.14, .04), (.18, .085), (.21, .14), (.22, .20), (.19, .28), (.16, .34), (.16, .6), (-.16, .6), (-.16, .34), (-.19, .28), (-.22, .20), (-.21, .14), (-.18, .085), (-.14, .04), (-.095, .012)]
    V = [V3(c0.x + x * k, c0.y + y * k, corte + z * k) for x in (-.6, .6) for y, z in perfil]
    n_ = len(perfil)
    F = [(i, (i + 1) % n_, (i + 1) % n_ + n_, i + n_) for i in range(n_)] + [tuple(range(n_ - 1, -1, -1)), tuple(range(n_, 2 * n_))]
    molde = objeto("molde", V, F)
    bm = bmesh.new()
    bm.from_mesh(molde.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(molde.data)
    bm.free()
    aplica(fig, "BOOLEAN", operation="INTERSECT", object=molde, solver="EXACT")
    bpy.data.objects.remove(molde)
    peana = []
    for z, r in ((corte - .10 * k, .12 * k), (corte - .075 * k, .115 * k), (corte - .05 * k, .075 * k), (corte + .03 * k, .085 * k)):
        peana.append([V3(c0.x + r * math.cos(a), c0.y + r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 33)[:-1]])
    V = [v for an in peana for v in an]
    F = [(i * 32 + j, i * 32 + (j + 1) % 32, (i + 1) * 32 + (j + 1) % 32, (i + 1) * 32 + j) for i in range(3) for j in range(32)]
    F += [tuple(range(31, -1, -1)), tuple(range(96, 128))]
    pe = objeto("peana", V, F)
    fig = fundir([fig, pe], .0036 * k)
    verificar(fig, "busto", {"cabeza": (h["Head"] + V3(0, 0, .07 * k), .14 * k), "cuello": (h["Neck"], .11 * k)})
    desp = V3(-C.eje(corte).x, -C.eje(corte).y, 3.0 - (corte - .10 * k))
    for v in fig.data.vertices:
        v.co += desp
    return fig, [(p + desp, r) for p, r in finos]


def mcdonogh():
    vacia()
    a, fa, mano, u = nino()
    b, fb = nina(mano, u)
    c, fc = busto()
    guarda("mcdonogh", [(a, [15500, 3700, 620], fa, "monumentos_patina", *BLANCO), (b, [16000, 3800, 630], fb, "monumentos_patina", *BLANCO), (c, [13500, 2800, 440], fc, "monumentos_patina", *BLANCO)])


for nombre in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["clay", "franklin", "mcdonogh"]):
    {"clay": clay, "franklin": franklin, "mcdonogh": mcdonogh}[nombre]()
