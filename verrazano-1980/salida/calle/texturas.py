"""python texturas.py : atlas de la calle (color, normal OpenGL, rugosidad) y de rótulos. El grano, el óxido y el
desgaste salen de fotos CC0 de _dl/pbr; las letras son lo único dibujado."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from atlas import CALLE, NOMBRES, ROTULOS

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")


def fuente(px, n="arialbd.ttf"):
    return ImageFont.truetype(f"C:/Windows/Fonts/{n}", px)


def foto(mat, mapa, w, h):
    im = Image.open(PBR / mat / f"{mapa}.jpg").convert("RGB").resize((512, 512), Image.LANCZOS)
    lienzo = Image.new("RGB", (w, h))
    for x in range(0, w, 512):
        for y in range(0, h, 512):
            lienzo.paste(im, (x, y))
    return np.asarray(lienzo, np.float32)


def grano(mat, w, h):
    g = foto(mat, "color", w, h).mean(2)
    return (g - g.mean()) / (g.std() + 1e-6)


oxido = foto("rusty_painted_metal", "color", 2048, 2048)
suc = np.asarray(Image.effect_noise((96, 96), 70).resize((2048, 2048), Image.BICUBIC), np.float32) / 255 - .5
g_met = grano("green_metal_rust", 2048, 2048)

# pintura de cada material: (color sRGB, rugosidad, cuánto óxido asoma, foto de grano)
PINTURA = {"alum": ((146, 148, 146), .42, .03, "green_metal_rust"), "amarillo": ((196, 146, 22), .45, .08, "green_metal_rust"),
           "verde": ((52, 63, 48), .5, .07, "green_metal_rust"), "negro": ((24, 24, 24), .45, .06, "green_metal_rust"),
           "azul": ((26, 46, 100), .38, .06, "green_metal_rust"), "oliva": ((88, 94, 70), .5, .08, "green_metal_rust"),
           "galv": ((128, 131, 132), .5, .10, "rusty_painted_metal"), "madera": ((92, 76, 60), .9, 0, "Planks021"),
           "hierro": ((32, 30, 29), .55, .18, "rusty_painted_metal"), "plata": ((168, 170, 170), .38, .08, "green_metal_rust"),
           "gris": ((104, 110, 116), .4, .08, "green_metal_rust"), "hormigon": ((140, 136, 128), .9, 0, "concrete_wall_008"),
           "rojo": ((150, 28, 22), .4, .05, "green_metal_rust"), "blanco": ((214, 212, 204), .45, .06, "green_metal_rust")}

C = Image.new("RGB", (2048, 2048), (60, 60, 60))
R = np.full((2048, 2048), .5, np.float32)
H = Image.new("L", (2048, 2048), 128)
for n, (col, rug, ox, mat) in PINTURA.items():
    x, y, w, h = CALLE[n]
    g = grano(mat, w, h)
    base = np.array(col, np.float32) * (1 + g[..., None] * (.16 if mat in ("Planks021", "concrete_wall_008") else .045))
    m = (np.clip((grano("rusty_painted_metal", w, h) - 1.3 + ox * 6) * ox * 5, 0, .8))[..., None] if ox else 0
    base = base * (1 - m) + oxido[y:y + h, x:x + w] * .75 * m if ox else base
    base *= (1 + suc[y:y + h, x:x + w, None] * .18)
    C.paste(Image.fromarray(base.clip(0, 255).astype(np.uint8)), (x, y))
    R[y:y + h, x:x + w] = rug + g * .03 + (m[..., 0] * .3 if ox else 0)
    H.paste(Image.fromarray((128 + g * 9).clip(0, 255).astype(np.uint8)), (x, y))

d = ImageDraw.Draw(C)


def centro(dib, caja, texto, px, color, f="arialbd.ttf"):
    x, y, w, h = caja
    fnt = fuente(px, f)
    while dib.textlength(texto, font=fnt) > w * .92:
        px -= 2
        fnt = fuente(px, f)
    dib.text((x + w / 2, y + h / 2), texto, font=fnt, fill=color, anchor="mm")


def fondo(n, color):
    x, y, w, h = CALLE[n]
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=color)
    R[y:y + h, x:x + w] = .35
    return x, y, w, h


x, y, w, h = fondo("stop", (158, 26, 30))
oct_ = [(x + w / 2 + 182 * np.cos(np.pi / 8 + i * np.pi / 4), y + h / 2 + 182 * np.sin(np.pi / 8 + i * np.pi / 4)) for i in range(8)]
d.line(oct_ + oct_[:2], fill=(226, 224, 214), width=10, joint="curve")
centro(d, (x, y, w, h), "STOP", 130, (232, 230, 220))
for n, sentido in (("uno_d", 1), ("uno_i", -1)):
    x, y, w, h = fondo(n, (20, 20, 20))
    cx, cy = x + w / 2, y + h / 2
    pts = [(-236, -44), (130, -44), (130, -74), (240, 0), (130, 74), (130, 44), (-236, 44)]
    d.polygon([(cx + sentido * px, cy + py) for px, py in pts], fill=(232, 230, 220))
    centro(d, (int(cx - 30 * sentido - 160), y, 320, h), "ONE WAY", 62, (18, 18, 18))
for n, lineas in (("aparcar", ("NO", "PARKING", "ANY TIME")), ("limpieza", ("NO PARKING", "8AM-11AM", "TUES & FRI"))):
    x, y, w, h = fondo(n, (218, 216, 206))
    d.rectangle([x + 8, y + 8, x + w - 9, y + h - 9], outline=(160, 24, 30), width=7)
    for i, t in enumerate(lineas):
        centro(d, (x, y + 40 + i * 100, w, 100), t, 72, (160, 24, 30))
x, y, w, h = fondo("parada", (214, 212, 204))
d.rectangle([x, y, x + w - 1, y + 120], fill=(28, 52, 112))
centro(d, (x, y, w, 120), "BUS STOP", 54, (232, 230, 220))
centro(d, (x, y + 140, w, 110), "B8", 90, (28, 52, 112))
centro(d, (x, y + 260, w, 80), "NO STANDING", 34, (160, 24, 30))
x, y, w, h = fondo("buzon", (26, 46, 100))
centro(d, (x, y + 20, w, 110), "U.S. MAIL", 80, (226, 226, 220))
centro(d, (x, y + 140, w, 90), "UNITED STATES POSTAL SERVICE", 30, (200, 205, 210))
x, y, w, h = fondo("cabina", (28, 60, 130))
centro(d, (x, y, w, h), "TELEPHONE", 80, (232, 232, 226))
x, y, w, h = fondo("parq", (96, 100, 106))
d.pieslice([x + 24, y + 10, x + w - 25, y + 150], 180, 360, fill=(206, 208, 200))
d.line([x + 96, y + 78, x + 130, y + 36], fill=(170, 30, 20), width=6)
centro(d, (x, y + 90, w, 50), "PARKING METER", 22, (20, 20, 20))
centro(d, (x, y + 135, w, 50), "25¢  1 HOUR", 24, (232, 232, 226))
for n, t, col in (("walk", "WALK", (232, 236, 228)), ("dont", "DON'T\nWALK", (238, 112, 40))):
    x, y, w, h = fondo(n, (14, 14, 14))
    d.multiline_text((x + w / 2, y + h / 2), t, font=fuente(52), fill=col, anchor="mm", align="center")
for n, col in (("luz_roja", (255, 40, 24)), ("luz_verde", (60, 255, 170)), ("lente_roja", (74, 12, 10)),
               ("lente_ambar", (86, 52, 8)), ("lente_verde", (10, 54, 40)), ("bombilla", (188, 196, 190))):
    x, y, w, h = fondo(n, col)
    R[y:y + h, x:x + w] = .12
    for k in range(8, 64, 8):
        d.ellipse([x + k, y + k, x + w - k, y + h - k], outline=tuple(int(c * .85) for c in col), width=2)

# polvo y lluvia sobre las chapas rotuladas
a = np.asarray(C, np.float32)
a[512:1280] *= (1 + suc[512:1280, :, None] * .14 + np.clip(g_met[512:1280, :, None], -2, 2) * .02)
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(TEX / "calle.png")


def normal(altura, fuerza):
    z = np.asarray(altura.filter(ImageFilter.GaussianBlur(.6)), np.float32) / 255 * fuerza
    nx = -np.gradient(z, axis=1)
    ny = np.gradient(z, axis=0)                                  # OpenGL: verde hacia arriba
    n = np.dstack([nx, ny, np.ones_like(z)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray((n * 127.5 + 127.5).astype(np.uint8))


normal(H, 6.0).save(TEX / "calle_n.png")
Image.fromarray(((R + suc * .15).clip(.05, 1) * 255).astype(np.uint8)).save(TEX / "calle_r.png")

T = Image.new("RGB", (2048, 2048), (18, 18, 18))
d = ImageDraw.Draw(T)
for nombre, clave in NOMBRES.items():
    x, y, w, h = ROTULOS[clave]
    d.rectangle([x + 7, y + 7, x + w - 8, y + h - 8], outline=(226, 226, 220), width=3)
    centro(d, (x, y, w, h), nombre, 66, (236, 236, 230))
PANELES = [("VERRAZANO BRIDGE", "STATEN ISLAND", "UPPER · LOWER LEVEL"),
           ("BELT PKWY EAST", "KENNEDY AIRPORT", "EXIT 3  1/4 MILE"),
           ("FORT HAMILTON PKWY", "4 AVENUE", "EXIT 2"),
           ("GOWANUS EXPWY", "MANHATTAN", "NEXT 2 EXITS")]
for i, lineas in enumerate(PANELES):
    x, y, w, h = ROTULOS[f"panel{i}"]
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=(14, 92, 62))
    d.rounded_rectangle([x + 14, y + 14, x + w - 15, y + h - 15], 30, outline=(228, 230, 222), width=9)
    for k, t in enumerate(lineas):
        centro(d, (x + 30, y + 36 + k * 106, w - 60, 100), t, 96 if k < 2 else 62, (232, 234, 226))
a = np.asarray(T, np.float32)
a *= 1 + suc[..., None] * .22 + np.clip(g_met[..., None], -2, 2) * .025
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(TEX / "rotulos.png")
print("texturas listas")
