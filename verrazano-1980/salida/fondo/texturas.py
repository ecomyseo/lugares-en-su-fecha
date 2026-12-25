"""Atlas de la pieza Fondo: fachadas y tejados (ciudad) y follaje de las copas (copa).   python salida/fondo/texturas.py"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

AQUI = Path(__file__).resolve().parent
TEX = AQUI / "tex"
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
rng = np.random.default_rng(7)


def foto(ident, ancho, alto, metros_tex=2.5, ancho_m=48.0, tono=None, k=1.0):
    """Textura fotográfica repetida para cubrir ancho_m metros en `ancho` píxeles, con tono medio `tono` (sRGB)."""
    im = Image.open(PBR / ident / "color.jpg").convert("RGB")
    lado = max(8, int(ancho * metros_tex / ancho_m))
    t = np.asarray(im.resize((lado, lado), Image.LANCZOS), np.float32)
    a = np.tile(t, (alto // lado + 1, ancho // lado + 1, 1))[:alto, :ancho]
    if tono is not None:
        m = a.reshape(-1, 3).mean(0)
        a = (a - m) * k + np.array(tono, np.float32)
    # manchas de baja frecuencia para romper la repetición
    r = Image.fromarray((rng.random((max(2, alto // 40), max(2, ancho // 40))) * 255).astype(np.uint8)).resize((ancho, alto), Image.BICUBIC)
    a = a * (0.9 + 0.2 * np.asarray(r, np.float32)[..., None] / 255)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def vidrio():
    v = rng.random()
    base = np.array([38, 46, 55]) + v * np.array([30, 34, 38])
    if rng.random() < 0.12:
        base = np.array([168, 160, 140]) - v * 40          # persiana bajada
    return tuple(int(c) for c in base)


def ventanas(im, plantas, huecos, av, hv, marco=(196, 190, 178), dintel=True):
    d = ImageDraw.Draw(im)
    W, H = im.size
    ph, pw = H / plantas, W / huecos
    for p in range(plantas):
        for h in range(huecos):
            cx, y = (h + 0.5) * pw, p * ph + ph * 0.22
            x0, x1, y1 = cx - pw * av / 2, cx + pw * av / 2, y + ph * hv
            d.rectangle([x0 - 2, y - 2, x1 + 2, y1 + 2], fill=marco)
            d.rectangle([x0, y, x1, y1], fill=vidrio())
            d.line([x0, (y + y1) / 2, x1, (y + y1) / 2], fill=marco, width=1)
            if dintel:
                d.rectangle([x0 - 3, y1 + 2, x1 + 3, y1 + 5], fill=(170, 164, 150))
    return im


def ciudad():
    A = Image.new("RGB", (2048, 2048), (128, 128, 128))
    b = []
    b.append(ventanas(foto("brick_wall_10", 2048, 256, tono=(128, 72, 56)), 4, 18, 0.36, 0.55))
    b.append(ventanas(foto("brown_brick_02", 2048, 256, tono=(166, 134, 100)), 4, 18, 0.4, 0.52))
    s = foto("WoodSiding008", 2048, 256, tono=(188, 184, 172), k=0.6)
    b.append(ventanas(s, 4, 16, 0.34, 0.5, marco=(225, 222, 214)))
    piedra = foto("concrete_wall_008", 2048, 256, metros_tex=6, tono=(172, 162, 144), k=0.6)
    d = ImageDraw.Draw(piedra)
    for h in range(24):                                     # pilastras verticales y ventanas
        x = h * 2048 / 24
        d.rectangle([x + 24, 0, x + 66, 256], fill=(112, 108, 100))
        for p in range(3):
            y = p * 256 / 3
            d.rectangle([x + 27, y + 14, x + 63, y + 68], fill=vidrio())
    b.append(piedra)
    g = Image.new("RGB", (2048, 256), (50, 56, 62))
    d = ImageDraw.Draw(g)
    for p in range(3):
        for h in range(32):
            v = int(rng.integers(-10, 14))
            d.rectangle([h * 64 + 2, p * 85 + 22, h * 64 + 62, p * 85 + 84], fill=(48 + v, 60 + v, 72 + v))
            d.rectangle([h * 64 + 2, p * 85, h * 64 + 62, p * 85 + 20], fill=(30, 32, 36))
        d.line([0, p * 85 + 21, 2048, p * 85 + 21], fill=(110, 112, 112), width=2)
    b.append(g)
    wtc = foto("concrete_wall_008", 2048, 256, metros_tex=8, tono=(178, 182, 186), k=0.25)
    d = ImageDraw.Draw(wtc)
    for h in range(48):                                     # pilares de aluminio de 1 m con ranura oscura
        x = h * 2048 / 48
        d.rectangle([x + 25, 0, x + 39, 256], fill=(82, 90, 102))
    for p in range(3):
        d.line([0, p * 85 + 3, 2048, p * 85 + 3], fill=(150, 154, 160), width=3)
    b.append(wtc)
    fort = foto("concrete_slab_wall", 2048, 256, metros_tex=3.5, tono=(146, 138, 126), k=1.1)
    d = ImageDraw.Draw(fort)
    for p in range(3):                                      # tres pisos de casamatas en arco
        y = p * 85
        d.rectangle([0, y, 2048, y + 8], fill=(176, 168, 154))
        for h in range(12):
            x = h * 2048 / 12 + 60
            d.pieslice([x, y + 22, x + 52, y + 66], 180, 360, fill=(176, 168, 154))
            d.pieslice([x + 6, y + 28, x + 46, y + 64], 180, 360, fill=(30, 27, 25))
            d.rectangle([x + 6, y + 45, x + 46, y + 74], fill=(30, 27, 25))
    b.append(fort)
    for i, im in enumerate(b):
        A.paste(im, (0, i * 256))
    y = 7 * 256
    for i, (ident, tono, m) in enumerate([("bitumen", (78, 74, 72), 4), ("grey_roof_01", (108, 104, 102), 3),
                                           ("red_slate_roof_tiles_01", (126, 74, 60), 3), ("concrete_layers_02", (150, 146, 138), 6)]):
        A.paste(foto(ident, 256, 256, metros_tex=m, ancho_m=12, tono=tono), (i * 256, y))
    blanco = np.clip(rng.normal(236, 7, (256, 1024, 1)), 0, 255).astype(np.uint8)
    A.paste(Image.fromarray(np.repeat(blanco, 3, 2)), (1024, y))
    A.save(TEX / "ciudad.png")


def copa():
    """Follaje opaco casi blanco (el color lo pone el vértice): hojas fotografiadas amontonadas."""
    hojas = []
    for ident in ("LeafSet023", "LeafSet024", "LeafSet027", "LeafSet029"):
        c = Image.open(PBR / ident / "color.jpg").convert("L").convert("RGBA")
        c.putalpha(Image.open(PBR / ident / "opacidad.jpg").convert("L"))
        hojas.append(c.resize((64, 64), Image.LANCZOS))
    A = Image.new("RGBA", (640, 640), (120, 120, 120, 255))
    for _ in range(3800):
        h = np.asarray(hojas[int(rng.integers(4))].rotate(float(rng.uniform(0, 360)), Image.BICUBIC), np.float32).copy()
        opaco = h[..., 3] > 128
        if not opaco.any():
            continue
        h[..., :3] = np.clip((h[..., :3] - h[..., :3][opaco].mean()) * 0.8 + rng.uniform(130, 255), 0, 255)
        t = int(rng.integers(20, 40))
        im = Image.fromarray(h.astype(np.uint8), "RGBA").resize((t, t), Image.LANCZOS)
        A.alpha_composite(im, (int(rng.integers(600)), int(rng.integers(600))))
    A.crop((64, 64, 576, 576)).convert("RGB").save(TEX / "copa.png")


if __name__ == "__main__":
    TEX.mkdir(exist_ok=True)
    ciudad()
    copa()
    print("hecho")
