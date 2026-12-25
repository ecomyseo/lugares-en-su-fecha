"""Huesos, posturas, atlas y escritura de GLB de la gente (python normal: numpy, PIL, scipy)."""
import json
import math
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import binary_dilation, gaussian_filter, distance_transform_edt
from scipy.spatial import cKDTree

DL = Path("D:/dev/san-francisco-1980_dl/gente")
AQUI = Path(__file__).parent


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def hexa(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def orto(M):
    """Parte de giro (sin escala) de matrices 3x3."""
    U, _, Vt = np.linalg.svd(M)
    return U @ Vt


def giro(eje, ang):
    x, y, z = unit(np.asarray(eje, float))
    c, s = math.cos(ang), math.sin(ang)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def entre(a, b):
    """Giro mínimo que lleva la dirección a a la b."""
    a, b = unit(a), unit(b)
    v = np.cross(a, b)
    c = float(a @ b)
    if np.linalg.norm(v) < 1e-8:
        return np.eye(3) if c > 0 else giro((0, 0, 1), math.pi)
    return giro(v, math.atan2(np.linalg.norm(v), c))


class Avatar:
    def __init__(self, nombre):
        self.nombre = nombre
        f = np.load(DL / "npz" / f"{nombre}.npz")
        self.d = {k: f[k] for k in f.files}
        self.huesos = [str(h) for h in self.d["huesos"]]
        self.padres = self.d["padres"]
        M = self.d["reposo"]
        self.R = orto(M[:, :3, :3])
        self.P = M[:, :3, 3]
        self.orden = []
        vistos = set()
        while len(self.orden) < len(self.huesos):
            for i, p in enumerate(self.padres):
                if i not in vistos and (p < 0 or p in vistos):
                    self.orden.append(i)
                    vistos.add(i)

    def h(self, n):
        for i, x in enumerate(self.huesos):
            if x.endswith(" " + n):
                return i
        raise KeyError(n)

    def hijos(self, i):
        out = [i]
        for j in self.orden:
            if self.padres[j] in out:
                out.append(j)
        return out


@lru_cache(None)
def anim(nombre):
    f = np.load(DL / "npz" / f"anim_{nombre}.npz")
    nombres = [str(h) for h in f["huesos"]]
    return nombres, f["Q"], f["reposo"], [str(h) for h in f["reposo_nombres"]], float(f["fps"]), int(f["paso"])


class Postura:
    """Giros y posiciones en el mundo de cada hueso."""

    def __init__(self, av, nombre_anim, t, en_sitio=True):
        self.av = av
        nom, Q, reposo, rnom, _, _ = anim(nombre_anim)
        k = int(round(t * (len(Q) - 1))) if t <= 1 else int(t)
        q = Q[min(k, len(Q) - 1)]
        n = len(av.huesos)
        self.R, self.P = np.zeros((n, 3, 3)), np.zeros((n, 3))
        pel = av.h("Pelvis")
        nombre_pel = "Bip01" + av.huesos[pel][5:]
        for i in av.orden:
            p, hn = av.padres[i], "Bip01" + av.huesos[i][5:]        # los niños van con Bip02
            if hn in nom:
                self.R[i] = orto(q[nom.index(hn)][:3, :3])
            elif p >= 0:
                self.R[i] = self.R[p] @ av.R[p].T @ av.R[i]
            else:
                self.R[i] = av.R[i]
            if hn == nombre_pel and nombre_pel in nom:
                j = nom.index(nombre_pel)
                escala = av.P[pel, 2] / max(reposo[rnom.index(nombre_pel)][2, 3], .1)
                pos = q[j][:3, 3].copy()
                self.escala_pelvis = escala
                pos *= escala
                self.pelvis_bruta = pos.copy()
                if en_sitio:
                    pos[:2] = 0
                self.P[i] = pos
            elif p >= 0:
                self.P[i] = self.P[p] + self.R[p] @ av.R[p].T @ (av.P[i] - av.P[p])
            else:
                self.P[i] = av.P[i] if not en_sitio else av.P[i] * [0, 0, 1]

    def pos(self, n):
        return self.P[self.av.h(n)]

    def gira(self, n, Rd):
        """Gira el hueso n y sus hijos alrededor de su articulación."""
        i = self.av.h(n)
        o = self.P[i].copy()
        for j in self.av.hijos(i):
            self.P[j] = o + Rd @ (self.P[j] - o)
            self.R[j] = Rd @ self.R[j]

    def alcanza(self, lado, cadena, destino, codo_hacia):
        """Dos huesos (brazo o pierna): el extremo llega a `destino` con el codo o la rodilla hacia `codo_hacia`."""
        a, b, c = (f"{lado} {x}" for x in cadena)
        A, B, C = self.pos(a).copy(), self.pos(b).copy(), self.pos(c).copy()
        l1, l2 = np.linalg.norm(B - A), np.linalg.norm(C - B)
        v = np.asarray(destino, float) - A
        d = min(max(np.linalg.norm(v), abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
        e = unit(v)
        x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        y = math.sqrt(max(l1 * l1 - x * x, 0))
        w = np.asarray(codo_hacia, float)
        w = unit(w - e * (w @ e))
        B1 = A + e * x + w * y
        self.gira(a, entre(B - A, B1 - A))
        B2, C2 = self.pos(b).copy(), self.pos(c).copy()
        self.gira(b, entre(C2 - B2, A + e * d - B2))

    def brazo(self, lado, destino, codo=(-.3, 0, -1)):
        y = 1 if lado == "L" else -1
        self.alcanza(lado, ("UpperArm", "Forearm", "Hand"), destino, (codo[0], codo[1] + .5 * y, codo[2]))

    def pierna(self, lado, destino, rodilla=(1, 0, .3)):
        # el pie conserva su orientación
        pie = self.av.h(f"{lado} Foot")
        R0 = self.R[pie].copy()
        self.alcanza(lado, ("Thigh", "Calf", "Foot"), destino, rodilla)
        self.gira(f"{lado} Foot", R0 @ self.R[pie].T)

    def orienta(self):
        """El frente, +x (de talón a puntera)."""
        d = (self.pos("L Toe0") - self.pos("L Foot")) + (self.pos("R Toe0") - self.pos("R Foot"))
        G = giro((0, 0, 1), -math.atan2(d[1], d[0]))
        self.P = self.P @ G.T
        self.R = G @ self.R
        return G


def pelar(av, post, V, J, W, N=None):
    """Deformación lineal: vértices en reposo -> en la postura."""
    Rd = post.R @ np.transpose(av.R, (0, 2, 1))
    out = np.zeros_like(V)
    for k in range(4):
        j = J[:, k]
        out += W[:, k, None] * (np.einsum("nij,nj->ni", Rd[j], V - av.P[j]) + post.P[j])
    return out


def normales(V, F):
    """Normal por vértice, suavizada por posición (las costuras de UV no se notan)."""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    _, inv = np.unique(np.round(V * 2000).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.ravel()
    ac = np.zeros((inv.max() + 1, 3))
    for k in range(3):
        np.add.at(ac, inv[F[:, k]], n)
    return unit(ac)[inv]


def oclusion(V, N, F, radio=.16, fuerza=1.0):
    """Sombra de contacto por vértice: cuánta superficie cercana hay por delante de cada punto."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    rng = np.random.default_rng(5)
    nm = 12000
    i = rng.choice(len(F), nm, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(nm)), rng.random(nm)
    S = a[i] * (1 - r1)[:, None] + b[i] * (r1 * (1 - r2))[:, None] + c[i] * (r1 * r2)[:, None]
    arbol = cKDTree(S)
    da = area.sum() / nm
    ao = np.ones(len(V))
    for k, vec in enumerate(arbol.query_ball_point(V + N * .012, radio)):
        if not vec:
            continue
        d = S[vec] - V[k]
        L = np.linalg.norm(d, axis=1)
        cos = np.clip((d @ N[k]) / (L + 1e-9), 0, 1)
        ao[k] = 1 - np.clip((cos * da / (math.pi * (L * L + .0009))).sum() * fuerza, 0, .6)
    return ao


# ---------------------------------------------------------------- texturas

PARTES = {"torso": 0, "piernas": 1, "pies": 2, "manos": 3, "cabeza": 4, "mangas": 5}   # 6: antebrazo


def parte_de(hueso):
    if any(k in hueso for k in ("Foot", "Toe")):
        return 2
    if any(k in hueso for k in ("Thigh", "Calf", "Pelvis")):
        return 1
    if any(k in hueso for k in ("Hand", "Finger")):
        return 3
    if "Forearm" in hueso:
        return 6
    if "UpperArm" in hueso:
        return 5
    if any(k in hueso for k in ("Spine", "Clavicle")):
        return 0
    return 4


def mascaras(av, lado=1024):
    """Qué parte del cuerpo pinta cada téxel de la textura del cuerpo."""
    d = av.d
    F, UV, M, W, J = d["F0"], d["UV0"], d["M0"], d["W0"], d["J0"]
    pv = np.array([parte_de(av.huesos[J[i, 0]]) for i in range(len(W))])
    V = d["V0"]
    zc = V[F][:, :, 2].mean(1)
    z_cintura = av.P[av.h("Pelvis"), 2] + .06
    im = Image.new("L", (lado, lado), 255)
    g = ImageDraw.Draw(im)
    for t in range(len(F)):
        if M[t] != 0:
            continue
        p = np.bincount(pv[F[t]], minlength=7).argmax()
        if p == 0 and zc[t] < z_cintura and abs(V[F[t], 0].mean()) < .2 and "Spine" in av.huesos[J[F[t, 0], 0]]:
            p = 1
        uv = UV[t] - np.floor(UV[t].min(0) + 1e-4)
        g.polygon([(u * lado, (1 - v) * lado) for u, v in uv], fill=int(p), outline=int(p))
    a = np.array(im)
    for p in range(7):                      # se dilata sobre lo vacío
        m = binary_dilation(a == p, iterations=4) & (a == 255)
        a[m] = p
    return a


def mancha(rng, lado, sigma, fuerza):
    r = gaussian_filter(rng.standard_normal((lado, lado)).astype(np.float32), sigma)
    return 1 + r / (r.std() + 1e-9) * fuerza


def tine(rgb, m, color, contraste=.9):
    """Cambia el color de una prenda conservando pliegues y costuras (la luminancia)."""
    if not m.any():
        return
    lum = rgb[m] @ [.3, .59, .11]
    med = max(np.median(lum), .03)
    k = np.clip(lum / med, .25, 3.0) ** contraste
    k = np.where(k > 1.25, 1.25 + (k - 1.25) * .35, k)
    rgb[m] = np.clip(np.asarray(color) * k[:, None], 0, 1)


def alturas(av, n):
    """Cota (z en reposo) de cada téxel del cuerpo; nan donde no hay malla."""
    V, F, UV, M = (av.d[k] for k in ("V0", "F0", "UV0", "M0"))
    sal = np.full((n, n), np.nan, np.float32)
    for t in np.nonzero(M == 0)[0]:
        uv = UV[t] - np.floor(UV[t].min(0) + 1e-4)
        p = np.c_[uv[:, 0] * n, (1 - uv[:, 1]) * n]
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 2, n)
        a, b, c = p
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9 or x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1] + .5
        k1 = ((xx - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (yy - a[1])) / det
        k2 = ((b[0] - a[0]) * (yy - a[1]) - (xx - a[0]) * (b[1] - a[1])) / det
        m = (k1 > -.08) & (k2 > -.08) & (k1 + k2 < 1.08)
        z = V[F[t], 2]
        r = sal[y0:y1, x0:x1]
        r[m] = (z[0] + k1 * (z[1] - z[0]) + k2 * (z[2] - z[0]))[m]
    return sal


def dobladillo(rgb, z, donde, z0, banda):
    """Altura a la que más cambia la tela alrededor de z0: el bajo de la prenda."""
    lum = rgb @ [.3, .59, .11]
    k = np.arange(z0 - banda, z0 + banda, .01)
    v = np.full(len(k), np.nan)
    for i, a in enumerate(k):
        arr, aba = donde & (z >= a) & (z < a + .03), donde & (z < a) & (z >= a - .03)
        if arr.sum() > 60 and aba.sum() > 60:
            v[i] = np.linalg.norm(np.median(rgb[arr], 0) - np.median(rgb[aba], 0)) + .5 * abs(lum[arr].std() - lum[aba].std())
    if not np.isfinite(v).any() or np.nanmax(v) < .012:
        return z0
    return float(k[int(np.nanargmax(v))])


def zonas(av, n):
    """Por téxel del cuerpo: posición en reposo (nan fuera) y si es brazo (sin mano) o pierna (sin pie)."""
    V, F, UV, M, W, J = (av.d[k] for k in ("V0", "F0", "UV0", "M0", "W0", "J0"))
    hueso = J[np.arange(len(J)), W.argmax(1)]
    brazo = np.zeros(len(V), bool)
    pierna = np.zeros(len(V), bool)
    for lado in "LR":
        brazo |= np.isin(hueso, list(set(av.hijos(av.h(f"{lado} UpperArm"))) - set(av.hijos(av.h(f"{lado} Hand")))))
        pierna |= np.isin(hueso, list(set(av.hijos(av.h(f"{lado} Thigh"))) - set(av.hijos(av.h(f"{lado} Foot")))))
    pos = np.full((n, n, 3), np.nan, np.float32)
    es_brazo, es_pierna = np.zeros((n, n), bool), np.zeros((n, n), bool)
    for t in np.nonzero(M == 0)[0]:
        uv = UV[t] - np.floor(UV[t].min(0) + 1e-4)
        p = np.c_[uv[:, 0] * n, (1 - uv[:, 1]) * n]
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 2, n)
        a, b, c = p
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9 or x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1] + .5
        k1 = ((xx - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (yy - a[1])) / det
        k2 = ((b[0] - a[0]) * (yy - a[1]) - (xx - a[0]) * (b[1] - a[1])) / det
        m = (k1 > -.08) & (k2 > -.08) & (k1 + k2 < 1.08)
        v = V[F[t]]
        q = v[0] + k1[..., None] * (v[1] - v[0]) + k2[..., None] * (v[2] - v[0])
        pos[y0:y1, x0:x1][m] = q[m]
        es_brazo[y0:y1, x0:x1][m] = brazo[F[t]].sum() >= 2
        es_pierna[y0:y1, x0:x1][m] = pierna[F[t]].sum() >= 2
    # el margen de las costuras toma lo del téxel con malla más cercano
    d, (i, j) = distance_transform_edt(np.isnan(pos[..., 0]), return_indices=True)
    cerca = d < 7
    pos[cerca], es_brazo[cerca], es_pierna[cerca] = pos[i, j][cerca], es_brazo[i, j][cerca], es_pierna[i, j][cerca]
    return pos, es_brazo, es_pierna


def textura_cuerpo(av, ropa, semilla, ex={}):
    rng = np.random.default_rng(semilla)
    rgb = np.asarray(Image.open(DL / av.nombre / "body_color.png").convert("RGB"), np.float32) / 255
    rgb = rgb.copy()
    if ropa:
        partes = mascaras(av)
        # la piel: cercana en tono al color de las manos
        def crom(c):
            return c / (c.sum(-1, keepdims=True) + .05)
        manos = rgb[partes == 3]
        ref = np.median(manos, 0) if len(manos) else np.array((.7, .5, .4))
        piel = (np.linalg.norm(crom(rgb) - crom(ref), axis=-1) < .035) & (np.abs(rgb @ [.3, .59, .11] - ref @ [.3, .59, .11]) < .2)
        # la frontera entre prendas no sigue los triángulos: se decide téxel a téxel por el color original
        V, F, UV, M = (av.d[k] for k in ("V0", "F0", "UV0", "M0"))
        n = partes.shape[0]
        cota = None
        for arriba, abajo, z, banda in ((0, 1, av.P[av.h("Pelvis"), 2] + .04, .17), (1, 2, av.P[av.h("L Foot"), 2] + .08, .11)):
            im = Image.new("L", (n, n), 0)
            g = ImageDraw.Draw(im)
            for t in np.nonzero((M == 0) & (np.abs(V[F][:, :, 2].mean(1) - z) < banda))[0]:
                uv = UV[t] - np.floor(UV[t].min(0) + 1e-4)
                g.polygon([(u * n, (1 - v) * n) for u, v in uv], fill=255, outline=255)
            zona = (np.array(im) > 0) & ((partes == arriba) | (partes == abajo))
            ca, cb = rgb[(partes == arriba) & ~zona], rgb[(partes == abajo) & ~zona]
            if not zona.any() or not len(ca) or not len(cb):
                continue
            ca, cb = np.median(ca, 0), np.median(cb, 0)
            if np.linalg.norm(ca - cb) < .10:
                cota = alturas(av, n) if cota is None else cota
                corte = dobladillo(rgb, cota, zona, z, banda * .8)
                partes[zona & (cota >= corte)] = arriba
                partes[zona & (cota < corte)] = abajo
                print("   dobladillo", av.nombre, arriba, round(z, 3), "->", round(corte, 3), flush=True)
                continue
            suave = np.stack([gaussian_filter(rgb[..., i], 5) for i in range(3)], -1)
            es_a = np.linalg.norm(suave - ca, axis=-1) < np.linalg.norm(suave - cb, axis=-1)
            partes[zona & es_a] = arriba
            partes[zona & ~es_a] = abajo
        partes[partes == 6] = 5
        # los bordes de la ropa se cortan por la geometría, no por triángulos ni por el color: dobladillos rectos
        pos, es_brazo, es_pierna = zonas(av, partes.shape[0])
        desnudo = np.zeros(partes.shape, bool)
        manga = np.zeros(partes.shape, bool)
        if ex.get('manga'):
            largo = np.full(partes.shape, -9.0)                  # recorrido a lo largo del brazo: 0 hombro, 1 codo
            lejos = np.full(partes.shape, 9.0)
            for lado in "LR":
                s, e = av.P[av.h(f"{lado} UpperArm")], av.P[av.h(f"{lado} Forearm")]
                eje = (e - s) / np.linalg.norm(e - s)
                q = np.nan_to_num(pos - s, nan=9.0)
                d = np.linalg.norm(q, axis=-1)
                mio = d < lejos
                largo[mio], lejos[mio] = (q @ eje / np.linalg.norm(e - s))[mio], d[mio]
            desnudo |= es_brazo & (largo > .68)
            manga = es_brazo & ~desnudo
            partes[manga] = 5
        if ex.get('corto'):
            z = np.nan_to_num(pos[..., 2], nan=-9.0)
            pie = av.P[av.h('L Foot'), 2]
            corte = ex['corto'] if ex['corto'] < 0 else .03        # negativo: bermudas, metros bajo la rodilla
            zona = (es_pierna | (partes == 2)) & (z > pie + .035)
            piernas_b = zona & (z < av.P[av.h('L Calf'), 2] + corte)
            desnudo |= piernas_b & (z > pie + .10)
            partes[piernas_b & ~desnudo] = 7                      # calcetín, también con el borde recto
            partes[zona & ~piernas_b & (partes != 0)] = 1
        cuello = np.zeros(partes.shape, bool)
        if 'torso' in ropa:
            q = np.nan_to_num(pos - av.P[av.h('Neck')], nan=9.0)
            cuello = (np.linalg.norm(q, axis=-1) < .085) & (q[..., 2] > -.05) & ~es_brazo
        for clave, val in ropa.items():
            p = PARTES[clave]
            m = (partes == p) & ~desnudo
            if clave == 'torso':
                m &= ~cuello
            elif clave == 'mangas' and not ex.get('manga'):
                m &= ~piel
            tine(rgb, m, hexa(val))
        tine(rgb, partes == 7, hexa('#d8d6ce'), .5)
        desnudo |= cuello
        if desnudo.any():
            piel_lisa = np.clip(ref * (1 + .03 * (mancha(rng, partes.shape[0], 6, 1.0) - 1))[..., None], 0, 1)
            rgb[desnudo] = piel_lisa[desnudo]
    # tela mate, con grano y desgaste
    n = rgb.shape[0]
    rgb *= (mancha(rng, n, 24, .035) * mancha(rng, n, .7, .025))[..., None]
    gris = rgb @ [.3, .59, .11]
    rgb = gris[..., None] + (rgb - gris[..., None]) * .92
    rgb = rgb * .93 + .012
    return Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))


def textura_cabeza(av, semilla, pelo_color=None):
    rng = np.random.default_rng(semilla + 7)
    rgb = np.asarray(Image.open(DL / av.nombre / "head_color.png").convert("RGB"), np.float32) / 255
    n = rgb.shape[0]
    rgb = rgb.copy()
    lum = rgb @ [.3, .59, .11]
    piel = (rgb[..., 0] > rgb[..., 1] * 1.08) & (rgb[..., 1] > rgb[..., 2] * 1.02) & (lum > .22)
    if pelo_color:
        sin_cara = ~piel & (lum < .45)
        v, u = np.mgrid[0:n, 0:n] / n
        sin_cara &= ((u - .5) / .17) ** 2 + ((v - .33) / .22) ** 2 > 1      # ojos, cejas y narinas: teñidos eran manchas
        sin_cara &= ~((u < .38) & (v > .58))                                 # boca y dientes, abajo a la izquierda
        oscuro = gaussian_filter(sin_cara.astype(np.float32), 2)
        k = np.clip(lum / max(np.median(lum[oscuro > .5]) if (oscuro > .5).any() else .2, .05), .3, 2.2)
        nuevo = np.clip(hexa(pelo_color) * k[..., None], 0, 1)
        rgb = rgb + (nuevo - rgb) * oscuro[..., None] * .85
    # piel con variación de color: rojeces y zonas cetrinas, poro
    r = mancha(rng, n, 9, 1.0) - 1
    rgb[piel] *= (1 + np.clip(r[piel], -2, 2)[:, None] * np.array((.018, -.012, -.008)))
    rgb *= (mancha(rng, n, 30, .025) * mancha(rng, n, .8, .022))[..., None]
    return Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))


def textura_muestras(semilla=3):
    """Casilla blanca con grano de tela, para accesorios (el color va en el vértice)."""
    rng = np.random.default_rng(semilla)
    g = .9 * mancha(rng, 512, 1.0, .05) * mancha(rng, 512, 20, .04)
    return Image.fromarray((np.clip(np.stack([g, g, g], -1), 0, 1) * 255).astype(np.uint8))


# ---------------------------------------------------------------- GLB

def escribir_glb(fichero, nombre, prims):
    """prims: {ranura: (P, N, UV, C, T)}: P/N en ejes del juego (z arriba), UV con v desde abajo, C lineal, T triángulos.
    El orden de los vértices se conserva tal cual (lo usa la textura de vértices de los que andan)."""
    j = {"asset": {"version": "2.0", "generator": "gente"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": nombre}],
         "meshes": [{"name": nombre, "primitives": []}], "materials": [], "accessors": [], "bufferViews": [], "buffers": []}
    trozos, pos = [], 0

    def mete(a, tipo, comp, extra=None, destino=34962):
        nonlocal pos
        b = a.tobytes()
        b += b"\0" * (-len(b) % 4)
        j["bufferViews"].append({"buffer": 0, "byteOffset": pos, "byteLength": len(b), "target": destino})
        j["accessors"].append({"bufferView": len(j["bufferViews"]) - 1, "componentType": comp, "count": len(a), "type": tipo} | (extra or {}))
        trozos.append(b)
        pos += len(b)
        return len(j["accessors"]) - 1

    for ranura, (P, N, UV, C, T) in prims.items():
        p = (P[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        n = unit(N[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        uv = np.column_stack([UV[:, 0], 1 - UV[:, 1]]).astype(np.float32)
        c = np.column_stack([np.round(np.clip(C, 0, 1) * 65535), np.full(len(p), 65535)]).astype(np.uint16)
        at = {"POSITION": mete(p, "VEC3", 5126, {"min": p.min(0).tolist(), "max": p.max(0).tolist()}), "NORMAL": mete(n, "VEC3", 5126),
              "TEXCOORD_0": mete(uv, "VEC2", 5126), "COLOR_0": mete(c, "VEC4", 5123, {"normalized": True})}
        j["materials"].append({"name": ranura})
        j["meshes"][0]["primitives"].append({"attributes": at, "material": len(j["materials"]) - 1,
                                             "indices": mete(T.astype(np.uint32).ravel(), "SCALAR", 5125, destino=34963)})
    j["buffers"] = [{"byteLength": pos}]
    t = json.dumps(j, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    dat = b"".join(trozos)
    tmp = Path(str(fichero) + ".tmp")
    tmp.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(dat)) + struct.pack("<I4s", len(t), b"JSON") + t
                    + struct.pack("<I4s", len(dat), b"BIN\0") + dat)
    tmp.replace(fichero)
