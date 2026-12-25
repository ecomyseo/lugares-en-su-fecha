"""Texturas de la pieza «arcos» (salida/arcos/tex) y materiales.json. Normales en OpenGL.

Las piedras llevan el tono de cada arco en el color de vértice: la textura es casi neutra y solo pone grano, manchas y relieve.
"""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PBR = Path("D:/dev/verrazano-1980_dl/pbr")
SAL = Path("D:/dev/central-park-1981/salida/arcos")
TEX = SAL / "tex"
TEX.mkdir(parents=True, exist_ok=True)


def carga(i, n, lado=1024, modo="RGB"):
    return np.asarray(Image.open(PBR / i / f"{n}.jpg").convert(modo).resize((lado, lado), Image.LANCZOS), np.float32) / 255


def guarda(a, n):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(TEX / n)


def normal_gl(i, out, fuerza=1.0):
    a = carga(i, "normal")
    a[..., 1] = 1 - a[..., 1]
    a[..., :2] = (a[..., :2] - 0.5) * fuerza + 0.5
    guarda(a, out)


def ruido(lado, escalas, semilla):
    r = np.random.default_rng(semilla)
    t = np.zeros((lado, lado), np.float32)
    for n, p in escalas:
        g = r.random((n, n)).astype(np.float32)
        g = np.pad(g, ((0, 1), (0, 1)), mode="wrap")
        im = Image.fromarray(g, mode="F").resize((lado + lado // n, lado + lado // n), Image.BICUBIC)
        t += (np.asarray(im)[:lado, :lado] - 0.5) * p
    return t


def neutra(i, medio, contraste, color, out, semilla):
    c = carga(i, "color")
    g = c.mean(-1, keepdims=True)
    g = (g - g.mean()) / max(g.std(), 1e-3) * contraste
    croma = (c - c.mean(-1, keepdims=True)) * color
    m = ruido(1024, [(4, 0.16), (13, 0.12), (47, 0.10), (201, 0.14)], semilla)[..., None]
    a = medio + g + croma + m
    # picaduras de la erosión y motas de hollín
    r = np.random.default_rng(semilla + 1).random((1024, 1024))
    p = np.asarray(Image.fromarray(((r > 0.994) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32)[..., None] / 255
    guarda(a * (1 - 0.8 * p), out)


neutra("rock_surface", 0.74, 0.075, 0.2, "arcos_piedra.png", 3)
normal_gl("rock_surface", "arcos_piedra_n.png", 1.2)
guarda(0.55 + carga("rock_surface", "rugosidad", modo="L") * 0.4, "arcos_piedra_r.png")
neutra("rock_face_03", 0.70, 0.13, 0.06, "arcos_rustica.png", 7)
normal_gl("rock_face_03", "arcos_rustica_n.png", 1.0)
guarda(0.6 + carga("rock_face_03", "rugosidad", modo="L") * 0.35, "arcos_rustica_r.png")

lad = carga("brick_wall_001", "color")
lad = lad * 0.75 + lad.mean((0, 1)) * 0.25
lad *= np.array([1.08, 0.93, 0.88]) * (1 + ruido(1024, [(5, 0.35), (31, 0.2)], 11))[..., None]
sal_ = np.clip(ruido(1024, [(7, 1.0), (29, 0.7), (120, 0.4)], 12) - 0.22, 0, 1)[..., None] * 1.3
guarda(lad * (1 - sal_) + np.array([0.72, 0.69, 0.64]) * sal_, "arcos_ladrillo.png")
normal_gl("brick_wall_001", "arcos_ladrillo_n.png")
guarda(carga("brick_wall_001", "rugosidad", modo="L"), "arcos_ladrillo_r.png")

h = carga("rusty_painted_metal", "color")
guarda(h.mean(-1, keepdims=True) * 0.45 + h * 0.35 + 0.42, "arcos_hierro.png")
normal_gl("rusty_painted_metal", "arcos_hierro_n.png", 0.7)

s = carga("worn_asphalt", "color")
guarda(s.mean(-1, keepdims=True) * 0.6 + s * 0.4, "arcos_suelo.png")
normal_gl("worn_asphalt", "arcos_suelo_n.png")

w = carga("Planks021", "color")
guarda(w * 0.5 + w.mean(-1, keepdims=True) * 0.5 + 0.08, "arcos_madera.png")
normal_gl("Planks021", "arcos_madera_n.png")

# ---------------- pintadas: garabatos de espray sin palabras reales, con sus chorretones ----------------
random.seed(1981)
atlas = Image.new("RGBA", (2048, 1024), (0, 0, 0, 0))
colores = [(18, 16, 16), (190, 190, 185), (120, 30, 28), (20, 16, 18), (40, 52, 90), (205, 196, 170), (16, 18, 16), (140, 40, 90)]
for k in range(8):
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = colores[k] + (235,)
    x, y = 50.0, 270.0 + random.uniform(-30, 30)
    ang = -1.2
    pts = [(x, y)]
    for letra in range(random.randint(4, 6)):
        cx, cy = x + 30, y + random.uniform(-40, 30)
        rx, ry = random.uniform(22, 45), random.uniform(45, 110)
        f0 = random.uniform(0, 6.3)
        giro = random.choice((-1, 1))
        for i in range(26):
            a = f0 + giro * i * random.uniform(0.17, 0.25)
            pts.append((cx + rx * math.cos(a) + i * 1.4, cy + ry * math.sin(a) * 0.75))
        x += random.uniform(55, 80)
    pts.append((x + 40, y - random.uniform(20, 90)))
    d.line(pts, fill=col, width=random.randint(9, 15), joint="curve")
    d.line([(60, y + 110), (440, y + 80), (470, y + 45)], fill=col, width=8, joint="curve")
    for _ in range(14):
        px, py = random.choice(pts)
        d.line([(px, py), (px, py + random.uniform(15, 80))], fill=col[:3] + (200,), width=3)
    atlas.paste(im, ((k % 4) * 512, (k // 4) * 512))
a = np.asarray(atlas, np.float32).copy()
mota = np.random.default_rng(4).random(a.shape[:2])
a[..., 3] *= np.where(mota > 0.12, 1.0, 0.0) * np.clip(0.85 + ruido(2048, [(60, 1.0)], 8)[:1024, :], 0, 1)
Image.fromarray(a.astype(np.uint8), "RGBA").save(TEX / "arcos_pintada.png")

# hiedra: hoja gris con sus nervios; el verde o el rojo de octubre va en el color de vértice
hc = carga("LeafSet029", "color")
g = hc.mean(-1)
g = np.clip(0.72 + (g - 0.42) * 0.9, 0, 1)
al = carga("LeafSet029", "opacidad", modo="L")
Image.fromarray((np.dstack([g, g, g, al]) * 255).astype(np.uint8), "RGBA").save(TEX / "arcos_hiedra.png")

M = {}
for n, vc, extra in (("piedra", True, {}), ("rustica", True, {}), ("ladrillo", True, {}), ("hierro", True, {"metal": 0.25, "rugosidad": 0.55}),
                     ("suelo", True, {"rugosidad": 0.92}), ("madera", True, {"rugosidad": 0.85})):
    m = {"tipo": "opaco", "color": f"tex/arcos_{n}.png", "normal": f"tex/arcos_{n}_n.png", "color_vertice": vc}
    if (TEX / f"arcos_{n}_r.png").exists():
        m["rugosidad"] = f"tex/arcos_{n}_r.png"
    m.update(extra)
    M[f"arcos_{n}"] = m
M["arcos_hiedra"] = {"tipo": "hoja", "color": "tex/arcos_hiedra.png", "rugosidad": 0.6, "color_vertice": True}
M["arcos_pintada"] = {"tipo": "recortado", "color": "tex/arcos_pintada.png", "rugosidad": 0.6}
(SAL / "materiales.json").write_text(json.dumps(M, indent=1), encoding="utf-8")
print("texturas hechas")
