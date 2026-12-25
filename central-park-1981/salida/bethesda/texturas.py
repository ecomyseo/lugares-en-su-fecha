"""Paso 2 (python del sistema): texturas de la pieza en tex/ (normales en OpenGL) y materiales.json."""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
rng = np.random.default_rng(1981)
random.seed(1981)


def ruido(n, escalas=(4, 16, 64), pesos=(0.6, 0.3, 0.1)):
    """Ruido periódico en [0,1] de lado n."""
    out = np.zeros((n, n))
    for e, p in zip(escalas, pesos):
        g = rng.random((e, e))
        g = np.tile(g, (3, 3))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((n * 3, n * 3), Image.BICUBIC).crop((n, n, 2 * n, 2 * n))
        out += p * np.asarray(im, float) / 255
    return out


def guarda(nombre, a):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(TEX / f"{nombre}.png")


def normal_de_altura(h, fuerza):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * fuerza        # OpenGL: verde hacia arriba
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * 0.5 + 0.5) * 255


def pbr(ident, nombre, tinte, contraste=1.0, mugre=0.35, n=1024):
    c = np.asarray(Image.open(PBR / ident / "color.jpg").convert("RGB").resize((n, n)), float)
    lum = c @ [0.3, 0.55, 0.15]
    lum = (lum - lum.mean()) * contraste + lum.mean()
    c = lum[..., None] / lum.mean() * np.array(tinte, float)
    m = ruido(n, (3, 9, 40), (0.55, 0.3, 0.15))
    s = np.clip((m - 0.45) * 3, 0, 1)[..., None]                 # costras negras de hollín
    c = c * (1 - mugre * s) + np.array([38, 34, 28]) * mugre * s
    guarda(nombre, c)
    nn = np.asarray(Image.open(PBR / ident / "normal.jpg").convert("RGB").resize((n, n)), float)
    nn[..., 1] = 255 - nn[..., 1]                                # DirectX -> OpenGL
    guarda(nombre + "_n", nn)


# arenisca de New Brunswick, parda oliva y ennegrecida
pbr("large_sandstone_blocks_01", "sillar", (128, 108, 82), 1.0, 0.55)
pbr("sandstone_cracks", "moldura", (134, 114, 86), 0.8, 0.5)
pbr("concrete_wall_008", "granito", (132, 128, 120), 1.2, 0.3)


def talla(nombre, semilla):
    """Panel tallado: marco, roleos de hojas y roseta; alguna parte rota."""
    r = random.Random(semilla)
    n = 512
    h = Image.new("L", (n, n), 90)
    d = ImageDraw.Draw(h)
    d.rectangle([8, 8, n - 9, n - 9], outline=200, width=22)
    d.rectangle([44, 44, n - 45, n - 45], outline=150, width=9)

    def hoja(x, y, a, l, g):
        pts = []
        for t in np.linspace(0, 1, 12):
            w = math.sin(math.pi * t) * l * 0.28
            pts.append((x + math.cos(a) * l * t - math.sin(a) * w, y + math.sin(a) * l * t + math.cos(a) * w))
        for t in np.linspace(1, 0, 12):
            w = -math.sin(math.pi * t) * l * 0.28
            pts.append((x + math.cos(a) * l * t - math.sin(a) * w, y + math.sin(a) * l * t + math.cos(a) * w))
        d.polygon(pts, fill=g)
        d.line([(x, y), (x + math.cos(a) * l * 0.8, y + math.sin(a) * l * 0.8)], fill=g - 70, width=3)

    for lado in (-1, 1):
        x, y, a = n / 2, n - 70, -math.pi / 2 + lado * 0.9
        for k in range(34):
            a -= lado * (0.05 + k * 0.006)
            x2, y2 = x + math.cos(a) * 17, y + math.sin(a) * 17
            d.line([(x, y), (x2, y2)], fill=170, width=11)
            if k % 2 == 0:
                hoja(x, y, a + r.choice((-1.3, 1.3)), r.uniform(45, 85), r.randint(165, 235))
            x, y = x2, y2
    for k in range(10):
        hoja(n / 2, n * 0.4, k * math.tau / 10, 80, 225)
    d.ellipse([n / 2 - 24, n * 0.4 - 24, n / 2 + 24, n * 0.4 + 24], fill=245)
    for k in range(7):                                           # desconchones
        x, y = r.randint(40, n - 40), r.randint(40, n - 40)
        d.polygon([(x + r.uniform(-30, 30), y + r.uniform(-22, 22)) for _ in range(7)], fill=105)
    hh = np.asarray(h.filter(ImageFilter.GaussianBlur(2.2)), float) + ruido(n, (32, 128), (0.6, 0.4)) * 22
    base = np.asarray(Image.open(TEX / "moldura.png").resize((n, n)), float)
    hueco = np.asarray(h.filter(ImageFilter.GaussianBlur(9)), float)
    ao = np.clip(0.95 + (hh - hueco) / 130, 0.45, 1.18)          # fondos con mugre, cantos gastados
    guarda(nombre, base * ao[..., None])
    guarda(nombre + "_n", normal_de_altura(hh / 255, 7.0))


talla("talla", 3)


def ladrillo():
    """Ladrillo en espiga (aparejo a 45 grados no: recto), parcheado con asfalto. La textura cubre 2,4 x 2,4 m."""
    n, paso = 1024, 1024 // 24                                  # celda = 10 cm
    col = np.zeros((n, n, 3))
    hh = np.zeros((n, n))
    tono = {}
    ys, xs = np.mgrid[0:n, 0:n]
    cx, cy = xs // paso, ys // paso
    fx, fy = xs % paso, ys % paso
    # espiga 2:1 clásica sobre rejilla: (x - y) mod 4 decide la pieza
    k = (cx - cy) % 4
    hor = k < 2
    ox = np.where(hor, cx - k, cx)
    oy = np.where(hor, cy, cy - (3 - k))
    clave = (ox % 24) * 100 + (oy % 24) + 10000 * hor
    for c in np.unique(clave):
        t = rng.normal(0, 1)
        tono[c] = np.array([124, 66, 50]) * (1 + 0.13 * t) + rng.normal(0, 5, 3)
    for c, t in tono.items():
        col[clave == c] = t
    junta = np.where(hor, ((k == 0) & (fx < 3)) | (fy < 3), (fx < 3) | ((k == 3) & (fy < 3)))
    col[junta] = [84, 72, 60]
    hh[~junta] = 1.0
    g = ruido(n, (8, 32, 256), (0.4, 0.3, 0.3))
    col *= (0.72 + 0.56 * g)[..., None]
    guarda("ladrillo", col)
    hh = np.asarray(Image.fromarray((hh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), float) / 255
    guarda("ladrillo_n", normal_de_altura(hh + g * 0.5, 2.0))


ladrillo()


def liso(nombre, color, var, fuerza=1.5, n=512):
    a, b = ruido(n, (4, 12, 48), (0.5, 0.3, 0.2)), ruido(n, (64, 256), (0.5, 0.5))
    guarda(nombre, np.array(color, float) * (1 + var * (a - 0.5) * 2 + 0.12 * (b - 0.5))[..., None])
    guarda(nombre + "_n", normal_de_altura(a * 2 + b, fuerza))


liso("bronce", (52, 58, 46), 0.45)
liso("losa_azul", (92, 98, 104), 0.25)
liso("asfalto", (68, 66, 62), 0.2, 2.5)
liso("fundicion", (208, 198, 172), 0.16, 1.0)                    # Bow Bridge: arena grisácea (F027, F029)
liso("caliza", (158, 148, 128), 0.3)
liso("negro", (34, 36, 34), 0.4)
liso("verde_banco", (46, 84, 66), 0.3)


def minton(nombre, faltan):
    """Un paño del techo (según foto c004, forma): crema, cuartos de círculo en las esquinas, roseta y roleos; sucio en 1981."""
    n = 1024
    im = Image.new("RGB", (n, n), (188, 172, 134))
    d = ImageDraw.Draw(im)
    azul, granate, verde, crema = (44, 66, 122), (104, 38, 34), (46, 64, 40), (196, 182, 146)
    for cx, cy in ((0, 0), (n, 0), (0, n), (n, n)):
        for r, c in ((390, azul), (362, crema), (340, azul), (268, crema), (248, granate), (150, crema), (130, azul), (60, granate)):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
        for k in range(48):
            a = k * math.tau / 48
            for r, c, t in ((305, crema, 17), (198, crema, 20), (98, crema, 13)):
                x, y = cx + r * math.cos(a), cy + r * math.sin(a)
                d.ellipse([x - t, y - t, x + t, y + t], fill=c)
    h = n / 2
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        for lado in (-1, 1):
            x, y, b = h + 70 * math.cos(a), h + 70 * math.sin(a), a + lado * 0.9
            for i in range(26):
                b -= lado * (0.03 + 0.007 * i)
                x2, y2 = x + 9 * math.cos(b), y + 9 * math.sin(b)
                d.line([x, y, x2, y2], fill=verde, width=9)
                if i % 4 == 1:
                    d.ellipse([x2 - 17 - 14 * lado, y2 - 9, x2 + 17 - 14 * lado, y2 + 9], fill=verde)
                x, y = x2, y2
    for r, c in ((92, granate), (60, crema), (44, azul)):
        d.polygon([(h + r * math.cos(k * math.pi / 2), h + r * math.sin(k * math.pi / 2)) for k in range(4)], fill=c)
    for k in range(8):
        a = k * math.tau / 8
        d.ellipse([h + 25 * math.cos(a) - 9, h + 25 * math.sin(a) - 9, h + 25 * math.cos(a) + 9, h + 25 * math.sin(a) + 9], fill=crema)
    for m, c, w in ((0, granate, 44), (30, azul, 20), (52, granate, 8)):
        d.rectangle([m, m, n - m - 1, n - m - 1], outline=c, width=w)
    paso = 46
    for i in range(0, n, paso):                                  # juntas de azulejo
        d.line([i, 0, i, n], fill=(128, 116, 94), width=2)
        d.line([0, i, n, i], fill=(128, 116, 94), width=2)
    r = random.Random(faltan)
    for _ in range(faltan):                                      # piezas caídas: mortero a la vista
        x, y = r.randrange(2, 20) * paso, r.randrange(2, 20) * paso
        for _ in range(r.randint(1, 7)):
            d.rectangle([x, y, x + paso, y + paso], fill=r.choice([(112, 98, 80), (92, 80, 66)]), outline=(70, 60, 48))
            x += r.choice((-paso, 0, paso))
            y += r.choice((-paso, 0, paso))
    a = np.asarray(im, float)
    m = ruido(n, (3, 7, 20, 80), (0.4, 0.3, 0.2, 0.1))
    s = np.clip((m - 0.38) * 2.2, 0, 1)[..., None]
    a = a * (1 - 0.6 * s) + np.array([64, 48, 30]) * 0.6 * s     # hollín y filtraciones
    guarda(nombre, a * 0.92)


minton("minton_a", 3)
minton("minton_b", 12)


def viga():
    n = 512
    im = Image.new("RGB", (n, n), (40, 48, 86))
    d = ImageDraw.Draw(im)
    for y in (0, n - 40):
        d.rectangle([0, y, n, y + 40], fill=(128, 100, 46))
    for x in range(0, n, 128):
        for k in range(6):
            a = k * math.tau / 6
            cx, cy = x + 64 + 70 * math.cos(a), n / 2 + 70 * math.sin(a)
            d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(146, 116, 54))
        d.ellipse([x + 30, n / 2 - 34, x + 98, n / 2 + 34], fill=(92, 34, 30))
    a = np.asarray(im, float)
    guarda("viga", a * (0.55 + 0.6 * ruido(n))[..., None])


viga()

# gota/velo de agua
a = ruido(512, (64, 128), (0.6, 0.4))
guarda("agua_velo", np.dstack([200 + 55 * a] * 3))


def mat(tex, rug=0.85, normal=True, metal=0.0, cv=True, tipo="opaco"):
    d = {"tipo": tipo, "color": f"tex/{tex}.png", "rugosidad": rug, "metal": metal, "variacion": 0.25, "color_vertice": cv}
    if normal:
        d["normal"] = f"tex/{tex}_n.png"
    return d


M = {"beth_sillar": mat("sillar"), "beth_moldura": mat("moldura"), "beth_talla": mat("talla"), "beth_granito": mat("granito", 0.75),
     "beth_ladrillo": mat("ladrillo", 0.8), "beth_losa": mat("losa_azul", 0.7), "beth_asfalto": mat("asfalto", 0.9),
     "beth_bronce": mat("bronce", 0.45, metal=0.6), "beth_fundicion": mat("fundicion", 0.55), "beth_caliza": mat("caliza"),
     "beth_hierro": mat("negro", 0.5, metal=0.4), "beth_banco": mat("verde_banco", 0.6), "beth_minton_a": mat("minton_a", 0.35, False),
     "beth_minton_b": mat("minton_b", 0.35, False), "beth_viga": mat("viga", 0.5, False),
     "beth_agua": {"tipo": "agua", "color": [0.02, 0.035, 0.028], "rugosidad": 0.08, "metal": 0.0},
     "beth_chorro": {"tipo": "vidrio", "color": [0.65, 0.7, 0.72], "rugosidad": 0.12, "metal": 0.0}}
(AQUI / "materiales_base.json").write_text(json.dumps(M, indent=1), encoding="utf-8")
print("texturas", len(list(TEX.glob("*.png"))))
