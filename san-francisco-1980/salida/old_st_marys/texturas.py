"""Texturas propias: vidriera emplomada, vidrio texturado, esfera del reloj y placas de la casa parroquial."""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _ficha(img, fichero, rug=.5, lado=1.0):
    img.save(fichero)
    a = np.asarray(img.convert("RGB"), float) / 255
    lin = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    return {"tipo": "opaco", "color": f"tex/{fichero.name}", "color_vertice": True, "lado_m": lado,
            "media": [round(float(v), 4) for v in lin.mean((0, 1))], "rugosidad": rug}


def vidriera(n=512):
    """Rombos de plomo con vidrios apagados y la rejilla de protección."""
    r = np.random.default_rng(5)
    im = Image.new("RGB", (n, n), "#1b1b1d")
    d = ImageDraw.Draw(im)
    paso = n / 8
    tonos = ["#7f8c98", "#939ea6", "#6d7c88", "#969084", "#80918a", "#9e8874", "#6a707c"]
    for i in range(-1, 9):
        for j in range(-1, 17):
            x, y = i * paso + (j % 2) * paso / 2, j * paso / 2
            d.polygon([(x, y - paso / 2), (x + paso / 2, y), (x, y + paso / 2), (x - paso / 2, y)],
                      fill=tonos[(i % 8 * 7 + j % 16 * 3 + int(r.integers(2))) % len(tonos)], outline="#121214", width=4)
    for k in range(0, n, 16):
        d.line([(k, 0), (k, n)], fill="#a4a8a6", width=1)
        d.line([(0, k), (n, k)], fill="#a4a8a6", width=1)
    return im


def texturado(n=256):
    r = np.random.default_rng(9)
    a = Image.fromarray((r.random((n // 4, n // 4)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    a = np.asarray(a, float) / 255 - .5
    base = np.array([92, 104, 106], float)
    return Image.fromarray(np.clip(base + a[..., None] * 60, 0, 255).astype(np.uint8))


def reloj(n=512, fondo="#d9d8ce", hierro="#4a4638", centro="#c4b58c"):
    """Esfera opalina, centro crema y romanos de hierro (foto del reloj). La oeste es negra con cifras doradas (sfm005-01301, 1974)."""
    k = 3
    N = n * k
    c = N / 2
    im = Image.new("RGB", (N, N), fondo)
    d = ImageDraw.Draw(im)

    def aro(r, g):
        d.ellipse([c - r, c - r, c + r, c + r], outline=hierro, width=int(g))

    R = c * .99
    aro(R, N * .022)
    aro(R * .87, N * .014)
    aro(R * .50, N * .014)
    d.ellipse([c - R * .49, c - R * .49, c + R * .49, c + R * .49], fill=centro)
    for i in range(60):
        a = i * math.pi / 30
        d.line([(c + R * .87 * math.sin(a), c - R * .87 * math.cos(a)), (c + R * math.sin(a), c - R * math.cos(a))], fill=hierro, width=int(N * .010))
    try:
        fuente = ImageFont.truetype("C:/Windows/Fonts/times.ttf", int(N * .15))
    except OSError:
        fuente = ImageFont.load_default()
    for i, txt in enumerate(["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]):
        lz = Image.new("L", (N // 3, N // 5), 0)
        dl = ImageDraw.Draw(lz)
        dl.text((N / 6, N / 10), txt, font=fuente, fill=255, anchor="mm", stroke_width=int(N * .003))
        x0, y0, x1, y1 = lz.getbbox()
        lz = lz.crop((x0, y0, x1, y1))
        if lz.width > int(N * .125):
            lz = lz.resize((int(N * .125), lz.height), Image.LANCZOS)
        lz = lz.rotate(-i * 30, resample=Image.BICUBIC, expand=True)
        a = i * math.pi / 6
        x, y = c + R * .685 * math.sin(a), c - R * .685 * math.cos(a)
        im.paste(hierro, (int(x - lz.width / 2), int(y - lz.height / 2)), lz)
    return im.resize((n, n), Image.LANCZOS)


def letras(n=512):
    """Atlas: a la izquierda la placa de 1966; arriba a la derecha el interfono."""
    im = Image.new("RGB", (n * 2, n * 2), "#4a3d2a")
    d = ImageDraw.Draw(im)
    oro = "#cdb277"

    def t(x, y, txt, alto, ancho):
        while True:
            f = ImageFont.truetype("C:/Windows/Fonts/times.ttf", alto)
            if d.textlength(txt, font=f) <= ancho or alto < 10:
                break
            alto -= 2
        d.text((x, y), txt, font=f, fill=oro, anchor="mm")

    W, H = int(n * 2 * .62), n * 2
    cx = W / 2
    d.rectangle([12, 12, W - 12, H - 12], outline=oro, width=6)
    d.ellipse([cx - 150, 60, cx + 150, 360], outline=oro, width=7)          # globo terráqueo
    for k in (50, 105):
        d.ellipse([cx - k, 60, cx + k, 360], outline=oro, width=4)
    for y in (135, 210, 285):
        d.line([(cx - 140, y), (cx + 140, y)], fill=oro, width=4)
    for sg in (-1, 1):
        d.arc([cx + sg * 90 - 110, 340, cx + sg * 90 + 110, 470], 0 if sg < 0 else 90, 90 if sg < 0 else 180, fill=oro, width=7)
    t(cx, 500, "GOING THEREFORE", 56, W - 70)
    t(cx, 565, "TO TEACH YE ALL NATIONS", 56, W - 70)
    d.polygon([(cx - 180, 660), (cx, 690), (cx + 180, 660), (cx + 180, 790), (cx, 820), (cx - 180, 790)], outline=oro, width=6)
    d.line([(cx, 690), (cx, 820)], fill=oro, width=5)
    t(cx, 855, "THERE SHALL BE ONE FOLD ONE SHEPHERD", 40, W - 60)
    t(cx, 900, "JOHN 10:16", 36, W - 60)
    t(cx, 955, "ERECTED IN 1966 ON THE SITE OF", 36, W - 60)
    t(cx, 990, "THE ORIGINAL RECTORY BUILT IN 1854", 36, W - 60)
    x0 = int(n * 2 * .66)
    d.rectangle([x0, 0, n * 2, int(n * 2 * .42)], fill="#80643a")
    mx = (x0 + n * 2) / 2
    t(mx, 70, "OLD ST. MARY'S", 46, n * 2 - x0 - 30)
    t(mx, 130, "PARISH HOUSE", 46, n * 2 - x0 - 30)
    for k in range(6):
        d.line([(mx - 90, 200 + k * 22), (mx + 90, 200 + k * 22)], fill="#2a2014", width=8)
    d.ellipse([mx - 25, 350, mx + 25, 400], fill="#2a2014")
    return im.resize((n, n), Image.LANCZOS)


def hacer(carpeta):
    d = Path(carpeta) / "tex"
    d.mkdir(parents=True, exist_ok=True)
    return {"old_vidriera": _ficha(vidriera(), d / "old_vidriera.png", .18),
            "old_texturado": _ficha(texturado(), d / "old_texturado.png", .25),
            "old_reloj": _ficha(reloj(), d / "old_reloj.png", .35),
            "old_reloj_oeste": _ficha(reloj(fondo="#17181a", hierro="#c39a48", centro="#1d1e20"), d / "old_reloj_oeste.png", .35),
            "old_letras": _ficha(letras(), d / "old_letras.png", .45)}
