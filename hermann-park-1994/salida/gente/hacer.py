"""python -X utf8 hacer.py [persona[:postura] ...]   construye las mallas (tres niveles), el atlas y las fichas; --andan, los ciclos de paso.
Deja mallas.json (lo que mide cada malla) para colocar.py."""
import json
import math
import sys
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import cuerpo as C  # noqa: E402
from figuras import ANDAN, MALLAS, P, POSTURAS  # noqa: E402

AQUI = Path(__file__).parent
LADO = 2048
POR_ATLAS = 7
PERSONAS = list(P)


def es_mujer(av):
    return av.startswith(("Female", "Business_Female"))


def sem(s):
    return zlib.crc32(s.encode()) % 100000


def sitio(persona):
    """(atlas, casilla x, casilla y) en píxeles de la persona dentro del atlas."""
    i = PERSONAS.index(persona)
    a, c = i // POR_ATLAS, i % POR_ATLAS
    return a, (c % 2) * 1024, (c // 2) * 512


@lru_cache(None)
def avatar(n):
    return C.Avatar(n)


# ---------------------------------------------------------------- texturas

def texturas(solo=None):
    """solo: repinta únicamente esas personas sobre los atlas que ya hay."""
    (AQUI / "tex").mkdir(exist_ok=True)
    n_atlas = (len(PERSONAS) - 1) // POR_ATLAS + 1
    color = [Image.new("RGB", (LADO, LADO), (128, 128, 128)) for _ in range(n_atlas)]
    norm = [Image.new("RGB", (LADO // 2, LADO // 2), (128, 128, 255)) for _ in range(n_atlas)]
    pelo = Image.new("RGBA", (LADO, LADO), (40, 30, 24, 0))
    if solo:
        color = [Image.open(AQUI / "tex" / f"gente_a{a}.png").convert("RGB") for a in range(n_atlas)]
        norm = [Image.open(AQUI / "tex" / f"gente_a{a}_n.png").convert("RGB") for a in range(n_atlas)]
        pelo = Image.open(AQUI / "tex" / "gente_pelo.png").convert("RGBA")
    for i, k in enumerate(PERSONAS):
        if solo and k not in solo:
            continue
        av_n, ropa, ex = P[k]
        cab = ex.get("cabeza", av_n)
        av, don = avatar(av_n), avatar(cab)
        a, x, y = sitio(k)
        ropa_m = dict(ropa)
        color[a].paste(C.textura_cuerpo(av, ropa_m, sem(k), ex).resize((512, 512), Image.LANCZOS), (x, y))
        color[a].paste(C.textura_cabeza(don, sem(k), ex.get("pelo")).resize((512, 512), Image.LANCZOS), (x + 512, y))
        for f, dx, quien in (("body_normal", 0, av), ("head_normal", 512, don)):
            ruta = C.DL / quien.nombre / f"{f}.png"
            if ruta.exists():
                norm[a].paste(Image.open(ruta).convert("RGB").resize((256, 256), Image.LANCZOS), ((x + dx) // 2, y // 2))
        op = C.DL / don.nombre / "opacity_color.png"
        if op.exists():
            im = Image.open(op).convert("RGBA").resize((256, 256), Image.LANCZOS)
            if ex.get("pelo"):
                q = np.asarray(im, np.float32) / 255
                lum = q[..., :3] @ [.3, .59, .11]
                med = max(np.median(lum[q[..., 3] > .5]) if (q[..., 3] > .5).any() else .2, .05)
                q = q.copy()
                q[..., :3] = np.clip(C.hexa(ex["pelo"]) * np.clip(lum / med, .3, 2.0)[..., None], 0, 1)
                im = Image.fromarray((q * 255).astype(np.uint8), "RGBA")
            pelo.paste(im, ((i % 8) * 256, (i // 8) * 256))
        print("textura", k, flush=True)
    muestras = C.textura_muestras()
    for a in range(n_atlas):
        color[a].paste(muestras, (1024, 1536))          # la octava casilla: el blanco de los accesorios
        for im, f in ((color[a], f"gente_a{a}.png"), (norm[a], f"gente_a{a}_n.png")):
            im.save(AQUI / "tex" / "_t.png")
            (AQUI / "tex" / "_t.png").replace(AQUI / "tex" / f)
    pelo.save(AQUI / "tex" / "_t.png")
    (AQUI / "tex" / "_t.png").replace(AQUI / "tex" / "gente_pelo.png")
    mats = {f"gente_a{a}": {"tipo": "opaco", "color": f"tex/gente_a{a}.png", "normal": f"tex/gente_a{a}_n.png", "rugosidad": .86, "metal": 0,
                            "color_vertice": True} for a in range(n_atlas)}
    mats["gente_pelo"] = {"tipo": "recortado", "color": "tex/gente_pelo.png", "rugosidad": .7, "metal": 0, "color_vertice": True}
    (AQUI / "materiales.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- cuerpo en reposo

@lru_cache(None)
def reposo(persona, lod):
    """Malla en reposo con la cabeza puesta: V, F, UV (ya en el atlas), M (0 cuerpo, 1 cabeza, 2 pelo), W, J."""
    av_n, _, ex = P[persona]
    av = avatar(av_n)
    d = av.d
    V, F, UV, M, W, J = (d[f"{k}{lod}"].copy() for k in ("V", "F", "UV", "M", "W", "J"))
    UV -= np.floor(UV.min(1, keepdims=True) + 1e-4)
    UV = np.clip(UV, 0, 1)
    cab = ex.get("cabeza")
    if cab:
        don = avatar(cab)
        e = don.d
        k = float(av.P[av.h("Head"), 2] / don.P[don.h("Head"), 2]) ** .5
        dv = (e[f"V{lod}"] - don.P[don.h("Head")]) * k + av.P[av.h("Head")]
        uvd = e[f"UV{lod}"].copy()
        uvd = np.clip(uvd - np.floor(uvd.min(1, keepdims=True) + 1e-4), 0, 1)
        deja, pone = M == 0, e[f"M{lod}"] != 0
        mapa = np.array([av.huesos.index(h) if h in av.huesos else av.h("Head") for h in don.huesos])
        # los nombres de Rocketbox llevan el mismo «Bip01»; lo que no exista cae en la cabeza
        F = np.vstack([F[deja], e[f"F{lod}"][pone] + len(V)])
        UV = np.vstack([UV[deja], uvd[pone]])
        M = np.concatenate([M[deja], e[f"M{lod}"][pone]])
        W = np.vstack([W, e[f"W{lod}"]])
        J = np.vstack([J, mapa[e[f"J{lod}"]]])
        V = np.vstack([V, dv])
        usados = np.unique(F)
        nuevo = np.full(len(V), -1)
        nuevo[usados] = np.arange(len(usados))
        V, W, J, F = V[usados], W[usados], J[usados], nuevo[F]
    # a coordenadas del atlas
    a, x, y = sitio(persona)
    i = PERSONAS.index(persona)
    out = UV.copy()
    for t in range(len(F)):
        if M[t] == 2:
            px, py, lado = (i % 8) * 256, (i // 8) * 256, 256
        else:
            px, py, lado = x + (512 if M[t] == 1 else 0), y, 512
        out[t, :, 0] = (px + 1 + UV[t, :, 0] * (lado - 2)) / LADO
        out[t, :, 1] = 1 - (py + 1 + (1 - UV[t, :, 1]) * (lado - 2)) / LADO
    return V, F, out, M, W.astype(float), J.astype(int)


# ---------------------------------------------------------------- posturas

def mano_a(post, lado, destino, codo=(-.4, 0, -1)):
    post.brazo(lado, np.asarray(destino, float), codo)


def cierra(post, lado, ang=.9):
    for i, h in enumerate(post.av.huesos):
        if f" {lado} Finger" in h and not h.endswith(f"{lado} Finger0"):
            corto = h.split(f"{lado} ")[1]
            post.gira(f"{lado} {corto}", C.giro(post.R[i][:, 2], ang if "Finger0" not in corto else ang * .3))


def sentar_en_suelo(av, post, V0, J, W, rng):
    """Culo en el suelo, rodillas dobladas, manos apoyadas detrás."""
    V = C.pelar(av, post, V0, J, W)
    pel = post.pos("Pelvis")
    culo = (np.abs(V[:, 0] - pel[0]) < .12) & (np.abs(V[:, 1] - pel[1]) < .18)
    post.P[:, 2] -= V[culo, 2].min() - .02
    post.P[:, 0] -= post.pos("Pelvis")[0]
    talon = av.P[av.h("L Foot"), 2]
    pierna = np.linalg.norm(post.pos("L Calf") - post.pos("L Thigh"))
    for lado, y in (("L", .15), ("R", -.15)):
        post.pierna(lado, (pierna * rng.uniform(1.25, 1.75), y, talon + .01), rodilla=(0, 0, 1))
    for lado, y in (("L", .30), ("R", -.30)):
        mano_a(post, lado, (-.30, y * post.pos("Head")[2] / .9, .05), codo=(-1, 0, .2))


def poner(persona, postura):
    """Postura de la persona en su sistema: pies (o suelo) en z = 0, mirando a +x."""
    av_n, _, ex = P[persona]
    av = avatar(av_n)
    h_, m_, t = POSTURAS[postura]
    rng = np.random.default_rng(sem(persona + postura))
    post = C.Postura(av, m_ if es_mujer(av_n) else h_, float(np.clip(t + rng.uniform(-.1, .1), 0, 1)))
    post.orienta()
    V0, F, _, M, W, J = reposo(persona, 0)
    V = C.pelar(av, post, V0, J, W)
    pies = np.array([any(k in av.huesos[j] for k in ("Foot", "Toe")) for j in J[:, 0]])
    centro = (post.pos("L Foot") + post.pos("R Foot")) / 2
    dz = -V[:, 2].min()
    sentado = postura.startswith(("banco", "tsienta"))
    if postura == "suelo":
        centro = post.pos("Pelvis").copy()
    if sentado:
        centro = post.pos("Pelvis").copy()
    post.P = post.P - [centro[0], centro[1], -dz]
    extra = {}
    talla = ex.get("talla", 1.0)
    if postura == "suelo":
        sentar_en_suelo(av, post, V0, J, W, rng)
    if sentado:
        asiento = .43 / talla
        V = C.pelar(av, post, V0, J, W)
        pel = post.pos("Pelvis")
        rabo = (np.abs(V[:, 0] - pel[0]) < .09) & (np.abs(V[:, 1] - pel[1]) < .15)
        post.P[:, 2] += asiento - V[rabo, 2].min() - .015
        post.P[:, 0] -= post.pos("Pelvis")[0]
        for lado, y in (("L", .13), ("R", -.13)):
            rod = post.pos(f"{lado} Calf")
            tobillo = av.P[av.h(f"{lado} Foot"), 2]
            largo_t = np.linalg.norm(post.pos(f"{lado} Calf") - post.pos(f"{lado} Thigh"))
            x = largo_t * .98 + rng.uniform(-.02, .10)
            post.pierna(lado, (x, y + rng.uniform(-.03, .03), tobillo + .005), rodilla=(1, 0, .6))
    elif postura == "estribo":
        # de cara a la barra: las dos manos, una sobre otra
        for lado, y, z in (("L", .07, 1.40), ("R", -.05, 1.14)):
            mano_a(post, lado, (.30, y, z / talla), codo=(-.3, 0, -1))
            cierra(post, lado, 1.2)
        for lado, y in (("L", .12), ("R", -.11)):
            p = post.pos(f"{lado} Foot")
            post.pierna(lado, (p[0] + (.03 if lado == "L" else -.02), y, p[2]))
    elif postura == "estribo_l":
        mano_a(post, "L", (.06, .27, 1.55 / talla), codo=(-.4, 0, -1))
        cierra(post, "L", 1.2)
    elif postura == "lee":
        for lado, y in (("L", .23), ("R", -.23)):
            mano_a(post, lado, (.31, y, av.P[av.h("Head"), 2] * .70), codo=(-.2, 0, -1))
            cierra(post, lado, .7)
    elif postura == "maquinista":
        mano_a(post, "L", (.36, .12, 1.12), codo=(-.6, 0, -.6))
        mano_a(post, "R", (.30, -.16, 1.05), codo=(-.6, 0, -.6))
        cierra(post, "L", 1.0)
        cierra(post, "R", 1.0)
    elif postura == "cobrador":
        mano_a(post, "R", (.14, -.24, 1.40), codo=(-.4, 0, -1))
        cierra(post, "R", 1.1)
    if not sentado and postura in ("pie", "pie2", "espera", "mira", "escucha", "escucha2", "habla", "habla2", "cobrador", "estribo_l"):
        brazos_caidos(post)
    if f"{persona}:{postura}" in BOLSILLOS:
        cadera = post.pos("Pelvis")
        for lado, s in (("L", 1), ("R", -1)):
            ancho = abs(post.pos(f"{lado} Thigh")[1] - cadera[1])
            mano_a(post, lado, (cadera[0] + .055, cadera[1] + s * (ancho + .075), cadera[2] + .015), codo=(-1, 0, -.2))
            cierra(post, lado, .5)
    if not sentado and ex.get("mano") in ("bolsa_rosa", "bolso", "cartera"):
        p = post.pos("R Hand")
        if p[2] > 1.0:
            mano_a(post, "R", (0.02, -.26, .78 * av.P[av.h("Head"), 2] / 1.6))
    if not sentado and ex.get("mano") == "caja":
        for lado, y in (("L", .22), ("R", -.22)):
            mano_a(post, lado, (.30, y, 1.05), codo=(-.5, 0, -.8))
    return post, talla


BOLSILLOS = ("h_sudadera:escucha2", "h_roja:habla", "h_camisa:pie2", "h_vaquera:habla", "h_beis:espera", "n_nino:pie2", "n_chino:pie", "h_gris2:escucha",
             "c_joven:mira", "h_coleta:espera", "c_chaqueta:habla", "o_blanca:pie2")


def abre(post, lado, hueso="UpperArm", fin="Forearm"):
    """Grados que el brazo se separa del cuerpo (0 = colgando)."""
    v = post.pos(f"{lado} {fin}") - post.pos(f"{lado} {hueso}")
    return math.degrees(math.atan2(v[1] * (1 if lado == "L" else -1), -v[2]))


def brazos_caidos(post):
    """Las posturas de reposo de Rocketbox dejan los brazos abiertos, como de maniquí: se cierran hasta casi tocar el cuerpo."""
    for lado in "LR":
        s = 1 if lado == "L" else -1
        for hueso, fin, tope in (("UpperArm", "Forearm", 8.0), ("Forearm", "Hand", 5.0)):
            v = post.pos(f"{lado} {fin}") - post.pos(f"{lado} {hueso}")
            a = abre(post, lado, hueso, fin)
            if -v[2] > .6 * np.linalg.norm(v) and a > tope:            # solo si el hueso va hacia abajo
                post.gira(f"{lado} {hueso}", C.giro((1, 0, 0), -s * math.radians(a - tope)))


# ---------------------------------------------------------------- accesorios

class Acc:
    def __init__(self, persona):
        a, _, _ = sitio(persona)
        self.P, self.N, self.UV, self.Col, self.T = [], [], [], [], []
        self.n = 0
        self.rng = np.random.default_rng(sem(persona) + 11)

    def quad(self, p, color):
        p = np.asarray(p, float)
        n = C.unit(np.cross(p[1] - p[0], p[3] - p[0]))
        u0, v0 = 1024 + self.rng.uniform(10, 380), 1536 + self.rng.uniform(10, 380)
        d = 100
        uv = np.array([[u0, v0 + d], [u0 + d, v0 + d], [u0 + d, v0], [u0, v0]]) / LADO
        uv[:, 1] = 1 - uv[:, 1]
        self.P.append(p)
        self.N.append(np.tile(n, (4, 1)))
        self.UV.append(uv)
        self.Col.append(np.tile(C.lin(C.hexa(color)) * 1.12, (4, 1)))
        self.T += [[self.n, self.n + 1, self.n + 2], [self.n, self.n + 2, self.n + 3]]
        self.n += 4

    def caja(self, c, dim, color, R=np.eye(3), bisel=.0):
        c = np.asarray(c, float)
        x, y, z = np.asarray(dim) / 2
        q = np.array([[a * x, b * y, d * z] for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]) @ R.T + c
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.quad(q[list(f)], color)

    def tubo(self, pts, r, color, lados=4):
        pts = np.asarray(pts, float)
        anillos = []
        for i, p in enumerate(pts):
            e = C.unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            a = C.unit(np.cross(e, (0, 0, 1) if abs(e[2]) < .9 else (1, 0, 0)))
            b = np.cross(e, a)
            anillos.append([p + r * (a * math.cos(t) + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, lados, endpoint=False)])
        for u, v in zip(anillos[:-1], anillos[1:]):
            for k in range(lados):
                self.quad([u[k], u[(k + 1) % lados], v[(k + 1) % lados], v[k]], color)


def accesorios(persona, postura, post, V, lod):
    """Gafas, cámara, bolsos, periódico... pegados a la postura."""
    _, _, ex = P[persona]
    A = Acc(persona)
    rng = np.random.default_rng(sem(persona) + 3)
    av = post.av
    mi, md = post.pos("L Hand"), post.pos("R Hand")
    pecho = post.pos("Spine2") if any(h.endswith("Spine2") for h in av.huesos) else post.pos("Neck") - [0, 0, .2]
    cab = post.pos("Head")

    def superficie(centro, direc, r=.09):
        """Cuánto sale el cuerpo desde `centro` hacia `direc`."""
        d = V - centro
        a = d @ C.unit(np.asarray(direc, float))
        lat = np.linalg.norm(d - np.outer(a, C.unit(np.asarray(direc, float))), axis=1)
        m = (lat < r) & (a > 0) & (a < .35)
        return float(a[m].max()) if m.any() else .1
    if ex.get("gafas") and lod < 2:
        ojos = [i for i, h in enumerate(av.huesos) if h.endswith(("LEye", "REye", "L Eye", "R Eye"))]
        c = post.P[ojos].mean(0) if ojos else cab + [.085, 0, .075]
        fx = superficie(c - [.06, 0, 0], (1, 0, 0), .02) + c[0] - .06 + .006
        for s in (-1, 1):
            q = [(fx, s * .032 + .023 * math.cos(t), c[2] + .016 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)]
            A.tubo(q, .0022, "#3a2c20", 3)
            A.tubo([(fx, s * .055, c[2] + .005), (fx - .09, s * .075, c[2] + .004)], .002, "#3a2c20", 3)
        A.tubo([(fx, -.009, c[2] + .006), (fx, .009, c[2] + .006)], .002, "#3a2c20", 3)
    if postura == "foto":
        c = (mi + md) / 2 + [.05, 0, .035]
        A.caja(c, (.06, .14, .085), "#17161a")
        A.caja(c + [0, 0, .046], (.055, .13, .012), "#b9b7b0")
        A.tubo([c + [.03, 0, 0], c + [.085, 0, 0]], .03, "#121114", 8)
        A.tubo([c + [.085, 0, 0], c + [.092, 0, 0]], .024, "#3a4454", 8)
    elif ex.get("cuello") == "camara" and not postura.startswith(("lee",)):
        z = pecho[2] - .09
        base = np.array((pecho[0], pecho[1], z))
        x = superficie(base, (1, 0, 0), .06) + .025
        c = base + [x, 0, 0]
        A.caja(c, (.05, .13, .085), "#1a191d")
        A.caja(c + [0, 0, .047], (.045, .12, .012), "#aaa8a2")
        A.tubo([c + [.02, 0, 0], c + [.065, 0, 0]], .027, "#141316", 8)
        nk = post.pos("Neck")
        for s in (-1, 1):
            A.tubo([c + [0, s * .06, .04], (c[0] - .025, s * .07, c[2] + .17), nk + [.04, s * .055, .02]], .006, "#4a2f1e", 4)
    if postura == "lee":
        c = (mi + md) / 2 + [.035, 0, .10]
        R = C.giro((0, 1, 0), -.3)
        for s in (-1, 1):
            Rz = R @ C.giro((0, 0, 1), -s * .22)
            o = c + Rz @ np.array((0, s * .135, 0))
            A.caja(o, (.004, .27, .38), "#bdb8a8", Rz)
            if lod == 0:
                for cara in (-1, 1):
                    A.caja(o + Rz @ np.array((cara * .003, 0, .15)), (.001, .23, .028), "#3a3834", Rz)
                    A.caja(o + Rz @ np.array((cara * .003, s * .055, .055)), (.001, .11, .09), "#67635a", Rz)
                    for k in range(17):
                        for col in (-.06, .062):
                            if col * s > 0 and k < 7:
                                continue
                            A.caja(o + Rz @ np.array((cara * .003, col, .115 - k * .017)), (.001, .105, .006), "#7c786e", Rz)
    if ex.get("gorra"):
        alto = V[np.linalg.norm(V[:, :2] - cab[:2], axis=1) < .14]
        tope = float(alto[:, 2].max())
        cx, cy = float(cab[0]) + .012, float(cab[1])
        anillo = lambda r, z: [(cx + r * 1.12 * math.cos(t), cy + r * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 9)]
        capas_ = [anillo(.102, tope - .068), anillo(.098, tope - .025), anillo(.066, tope + .006), anillo(.004, tope + .016)]
        for u, v in zip(capas_[:-1], capas_[1:]):
            for i in range(8):
                A.quad([u[i], u[i + 1], v[i + 1], v[i]], ex["gorra"])
        A.caja((cx + .155, cy, tope - .062), (.085, .14, .008), ex["gorra"])
    mano = ex.get("mano")
    if mano in ("bolsa_rosa", "bolso", "cartera") and not postura.startswith(("banco", "tsienta", "foto", "lee", "estribo")):
        dim, col = {"bolsa_rosa": ((.27, .13, .30), "#cf8a86"), "bolso": ((.26, .09, .19), "#5b3a26"), "cartera": ((.40, .09, .29), "#3a241a")}[mano]
        base = md + [0, -.015, -.11]
        c = base + [0, 0, -dim[2] / 2]
        A.caja(c, dim, col, C.giro((1, 0, 0), .04))
        A.caja(c + [0, 0, -dim[2] / 2 + .01], (dim[0] * .9, dim[1] * 1.08, .02), col)
        for s in (-1, 1):
            A.tubo([c + [s * dim[0] * .28, 0, dim[2] / 2], md + [s * .02, 0, -.05]], .006, col if mano != "bolsa_rosa" else "#b56a68", 4)
    if mano == "caja":
        c = (mi + md) / 2 + [.07, 0, .02]
        A.caja(c, (.34, .40, .26), "#a98456")
        A.caja(c + [0, 0, .132], (.345, .06, .002), "#8a6a40")
    if ex.get("hombro") and not postura.startswith(("foto", "lee")):
        h = post.pos("R UpperArm")
        base = post.pos("Pelvis") + [0, 0, .06]
        x = min(superficie(base, (0, -1, 0), .05), .19) + .035
        c = base + [-.02, -x, 0]
        if postura.startswith(("banco", "tsienta")):
            c = base + [.05, -x - .02, -.02]
        A.caja(c, (.26, .10, .20), ex["hombro"])
        A.caja(c + [0, -.052, .055], (.265, .006, .095), ex["hombro"])
        A.tubo([c + [.1, 0, .1], h + [.04, -.012, .05], h + [-.04, -.012, .05], c + [-.1, 0, .1]], .009, ex["hombro"], 4)
    if ex.get("espalda") and not postura.startswith(("banco", "tsienta")):
        base = pecho + [0, 0, -.06]
        x = superficie(base, (-1, 0, 0), .10) + .07
        c = base - [x, 0, 0]
        A.caja(c, (.14, .28, .34), ex["espalda"])
        A.caja(c - [.08, 0, .07], (.04, .22, .16), ex["espalda"])
        for s in (-1, 1):
            h = post.pos("L UpperArm" if s > 0 else "R UpperArm")
            A.tubo([c + [.05, s * .1, .16], (h[0], s * .11, h[2] + .07), (h[0] + .1, s * .12, h[2] - .08), c + [.07, s * .14, -.14]], .012, ex["espalda"], 4)
    if ex.get("placa") or ex.get("galones"):
        base = pecho + [0, .085, .02]
        x = superficie(base, (1, 0, 0), .025) + .006
        if ex.get("placa"):
            A.caja(base + [x, 0, 0], (.006, .045, .055), "#c9b05a")
        else:
            for k in range(3):
                zz = pecho + [0, 0, .06 - k * .09]
                xx = superficie(zz, (1, 0, 0), .025) + .008
                for s in (-1, 1):
                    A.caja(zz + [xx, s * .045, 0], (.008, .022, .022), "#d4b04e")
                A.caja(zz + [xx - .002, 0, 0], (.004, .075, .008), "#d4b04e")
    return A


# ---------------------------------------------------------------- montar una malla

def montar(persona, lod, post, talla, acc_de, V0lod=None):
    """Devuelve los primitivos {ranura: (P, N, UV, C, T)} y los índices de vértice de reposo usados."""
    av = post.av
    V0, F, UV, M, W, J = reposo(persona, lod)
    V = C.pelar(av, post, V0, J, W)
    N = C.normales(V, F)
    a, _, _ = sitio(persona)
    return V, N, F, UV, M


def prims_de(persona, V, N, F, UV, M, ao, acc, talla, mapa=False):
    a, _, _ = sitio(persona)
    out, indices = {}, {}
    for ranura, sel in ((f"gente_a{a}", M != 2), ("gente_pelo", M == 2)):
        if not sel.any():
            continue
        f = F[sel]
        clave = np.column_stack([f.ravel(), np.round(UV[sel].reshape(-1, 2) * 8192).astype(np.int64)])
        u, i, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True)
        vi = u[:, 0]
        col = np.repeat(np.clip(ao[vi], 0, 1)[:, None], 3, 1)
        out[ranura] = [V[vi] * talla, N[vi], UV[sel].reshape(-1, 2)[i], col, inv.reshape(-1, 3)]
        indices[ranura] = vi
    if acc is not None and acc.n:
        ranura = f"gente_a{a}"
        ap, an, au, ac, at = np.vstack(acc.P) * talla, np.vstack(acc.N), np.vstack(acc.UV), np.vstack(acc.Col), np.array(acc.T)
        if ranura in out:
            p, n, uv, c, t = out[ranura]
            out[ranura] = [np.vstack([p, ap]), np.vstack([n, an]), np.vstack([uv, au]), np.vstack([c, ac]), np.vstack([t, at + len(p)])]
        else:
            out[ranura] = [ap, an, au, ac, at]
    return out, indices


def sombra_vertices(V, N, F):
    ao = C.oclusion(V, N, F, .17, 1.0)
    z = V[:, 2] - V[:, 2].min()
    return (.12 + .88 * ao) * (.80 + .20 * np.clip(z / .35, 0, 1))


def construir(persona, postura):
    nombre = f"{persona}_{postura}"
    post, talla = poner(persona, postura)
    tris, info = [], {}
    for lod in range(3):
        V, N, F, UV, M = montar(persona, lod, post, talla, None)
        ao = sombra_vertices(V, N, F)
        acc = accesorios(persona, postura, post, V, lod)
        prims, _ = prims_de(persona, V, N, F, UV, M, ao, acc, talla)
        C.escribir_glb(AQUI / f"{nombre}{'' if not lod else f'_lod{lod}'}.glb", nombre, prims)
        tris.append(sum(len(p[4]) for p in prims.values()))
        if lod == 0:
            todo = np.vstack([p[0] for p in prims.values()])
            info = {"caja": [round(float(v), 3) for v in np.concatenate([todo.min(0), todo.max(0)])],
                    "mano_i": [round(float(v) * talla, 3) for v in post.pos("L Hand")]}
    info |= {"tris": tris, "persona": persona, "postura": postura, "hombros": [round(abre(post, "L"), 1), round(abre(post, "R"), 1)]}
    print("MALLA", nombre, tris, info["caja"], flush=True)
    return nombre, info


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--sin-texturas" not in sys.argv and "--andan" not in sys.argv:
        solo = [a[10:] for a in sys.argv if a.startswith("--textura=")]
        texturas(solo or None)
    if "--andan" in sys.argv:
        return
    fm = AQUI / "mallas.json"
    mallas = json.loads(fm.read_text(encoding="utf-8")) if fm.exists() else {}
    for m in MALLAS:
        persona, postura = m.split(":")
        if args and persona not in args and m not in args:
            continue
        try:
            n, info = construir(persona, postura)
            mallas[n] = info
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("FALLO", m, e)
    fm.write_text(json.dumps(mallas, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
