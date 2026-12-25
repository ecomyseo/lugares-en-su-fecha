"""python -X utf8 texturas.py : tex/*.png y materiales.json (ranuras sur_*)."""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

AQUI = Path(__file__).parent
T = AQUI / "tex"
T.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
M = {}
random.seed(1981)


def foto(nombre, pbr, m, brillo=1.0, sat=1.0, tinte=(1, 1, 1), var=0.25, rug=None, lado=1024, **kw):
    """material de foto CC0; m = metros que cubre la textura (lo usa gen.py para las UV)."""
    c = Image.open(PBR / pbr / "color.jpg").convert("RGB").resize((lado, lado), Image.LANCZOS)
    c = ImageEnhance.Color(c).enhance(sat)
    a = np.asarray(c, float) * np.array(tinte) * brillo
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(T / f"{nombre}.png")
    n = np.array(Image.open(PBR / pbr / "normal.jpg").convert("RGB").resize((lado, lado), Image.LANCZOS))
    n[..., 1] = 255 - n[..., 1]
    Image.fromarray(n).save(T / f"{nombre}_n.png")
    Image.open(PBR / pbr / "rugosidad.jpg").convert("L").resize((lado // 2, lado // 2)).save(T / f"{nombre}_r.png")
    M[f"sur_{nombre}"] = {"tipo": "opaco", "color": f"tex/{nombre}.png", "normal": f"tex/{nombre}_n.png",
                          "rugosidad": rug if rug is not None else f"tex/{nombre}_r.png", "variacion": var, "m": m, **kw}


def liso(nombre, rgb, rug=0.6, metal=0.0, tipo="opaco", **kw):
    M[f"sur_{nombre}"] = {"tipo": tipo, "color": list(rgb), "rugosidad": rug, "metal": metal, "m": 1.0, **kw}


foto("ladrillo", "factory_brick", 1.8, 0.86, 1.1, (1.05, 0.9, 0.85))
foto("ladrillo_zoo", "brick_wall_09", 2.4, 0.82, 1.05, (1.04, 0.95, 0.9))
foto("ladrillo_arsenal", "brick_wall_001", 1.7, 0.95, 0.75)
foto("gneis", "rustic_stone_wall_02", 2.6, 0.78, 0.6)
foto("caliza", "large_sandstone_blocks_01", 2.4, 1.05, 0.45)
foto("arenisca", "large_sandstone_blocks_01", 2.0, 0.95, 0.9, (1.12, 0.93, 0.76))
foto("granito", "concrete_wall_008", 3.0, 1.08, 0.3)
foto("pizarra", "grey_roof_01", 2.2, 1.05, 0.6)
foto("madera", "Planks021", 1.6, 0.55, 0.7)
foto("hormigon", "concrete_wall_008", 3.5, 0.82, 0.7)
foto("solera", "concrete_floor_worn_001", 4.0, 1.35, 0.6)
foto("arena", "dirt", 2.0, 1.75, 0.8, (1.1, 1.0, 0.85))
foto("cobre", "green_metal_rust", 2.5, 1.5, 0.55, (0.9, 1.15, 1.2))

# pizarra con bandas de color (Dairy): la misma foto, con hiladas rojizas y verdosas cada tanto
a = np.asarray(Image.open(T / "pizarra.png"), float)
y = np.arange(a.shape[0]) / a.shape[0]
for y0, y1, col in ((0.10, 0.17, (1.55, 0.95, 0.8)), (0.22, 0.25, (0.95, 1.2, 0.9)), (0.60, 0.67, (1.55, 0.95, 0.8)), (0.72, 0.75, (0.95, 1.2, 0.9))):
    a[(y >= y0) & (y < y1)] *= col
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(T / "pizarra_bandas.png")
M["sur_pizarra_bandas"] = dict(M["sur_pizarra"], color="tex/pizarra_bandas.png")

# chapa ondulada / tela de sombrilla y toldo: rayas
for nombre, c1, c2 in (("rayas", (176, 58, 42), (222, 214, 190)), ("rayas_v", (52, 92, 66), (220, 212, 186)), ("rayas_a", (206, 160, 52), (224, 218, 196))):
    im = Image.new("RGB", (256, 256), c1)
    d = ImageDraw.Draw(im)
    for i in range(0, 256, 64):
        d.rectangle([i, 0, i + 31, 255], fill=c2)
    a = np.asarray(im, float) * (0.9 + 0.1 * np.random.default_rng(3).random((256, 256, 1)))
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(T / f"{nombre}.png")
    M[f"sur_{nombre}"] = {"tipo": "opaco", "color": f"tex/{nombre}.png", "rugosidad": 0.85, "variacion": 0.2, "m": 1.0}


def fuente(px, negrita=True):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("arialbd.ttf" if negrita else "arial.ttf"), px)


def ruido(im, amt=14, seed=5):
    a = np.asarray(im, float)
    r = np.random.default_rng(seed)
    big = np.asarray(Image.fromarray((r.random((16, 16)) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC), float)[..., None]
    a = a + (r.random(a.shape[:2])[..., None] - 0.5) * amt + (big - 128) * 0.14
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


# friso de caliza con animales en bajorrelieve (dibujo propio, no copia de los de Roth)
W, H = 2048, 256
alt = Image.new("L", (W, H), 80)
d = ImageDraw.Draw(alt)
d.rectangle([0, 0, W, 18], fill=170)
d.rectangle([0, H - 20, W, H], fill=170)


def animal(x, tipo):
    c = 190
    if tipo == 0:   # elefante
        d.ellipse([x + 40, 70, x + 170, 175], fill=c); d.ellipse([x + 140, 55, x + 210, 130], fill=c)
        d.line([(x + 200, 90), (x + 228, 150), (x + 214, 190)], fill=c, width=22)
        for p in (55, 90, 125, 150):
            d.rectangle([x + p, 140, x + p + 20, 232], fill=c)
        d.ellipse([x + 140, 68, x + 178, 140], fill=220)
    elif tipo == 1:  # oso
        d.ellipse([x + 45, 95, x + 175, 190], fill=c); d.ellipse([x + 150, 65, x + 215, 130], fill=c)
        d.ellipse([x + 160, 52, x + 178, 72], fill=c); d.polygon([(x + 205, 90), (x + 232, 115), (x + 200, 122)], fill=c)
        for p in (55, 90, 130, 158):
            d.rectangle([x + p, 160, x + p + 24, 232], fill=c)
    else:           # ciervo
        d.ellipse([x + 60, 105, x + 170, 165], fill=c); d.line([(x + 160, 125), (x + 195, 70)], fill=c, width=26)
        d.ellipse([x + 180, 55, x + 222, 85], fill=c)
        d.line([(x + 190, 60), (x + 175, 28), (x + 160, 36)], fill=c, width=7); d.line([(x + 198, 58), (x + 212, 26), (x + 228, 34)], fill=c, width=7)
        for p in (70, 90, 142, 160):
            d.line([(x + p, 150), (x + p + random.randint(-8, 8), 232)], fill=c, width=11)


for i in range(8):
    animal(i * 256 + 8, i % 3)
h = np.asarray(alt.filter(ImageFilter.GaussianBlur(3)), float)
gy, gx = np.gradient(h)
piedra = np.asarray(Image.open(T / "caliza.png").resize((1024, 1024)), float)
piedra = np.tile(piedra[:256], (1, 2, 1))
col = piedra * (0.93 + 0.0016 * (h - 100))[..., None] + ((-gx - gy) * 3.0)[..., None]
Image.fromarray(col.clip(0, 255).astype(np.uint8)).save(T / "friso.png")
n = np.dstack([-gx / 6, gy / 6, np.ones_like(h)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray((n * 127 + 128).clip(0, 255).astype(np.uint8)).save(T / "friso_n.png")
M["sur_friso"] = {"tipo": "opaco", "color": "tex/friso.png", "normal": "tex/friso_n.png", "rugosidad": 0.8, "m": 1.0}


def cartel(nombre, lineas, fondo, tinta, tam=(512, 256), desgaste=18):
    im = Image.new("RGB", tam, fondo)
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, tam[0] - 9, tam[1] - 9], outline=tinta, width=5)
    total = sum(s for _, s in lineas) * 1.25
    y = (tam[1] - total) / 2
    for txt, s in lineas:
        f = fuente(s)
        d.text(((tam[0] - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=tinta)
        y += s * 1.25
    ruido(im, desgaste).save(T / f"{nombre}.png")
    M[f"sur_{nombre}"] = {"tipo": "opaco", "color": f"tex/{nombre}.png", "rugosidad": 0.6, "m": 1.0}


cartel("c_wollman", [("WOLLMAN RINK", 52), ("CLOSED", 74), ("DANGER  KEEP OUT", 36), ("CITY OF NEW YORK  PARKS", 24)], (226, 224, 212), (150, 32, 24))
cartel("c_zoo", [("CENTRAL PARK ZOO", 46), ("PLEASE DO NOT", 36), ("FEED THE ANIMALS", 36)], (30, 62, 40), (228, 224, 200))
cartel("c_ninos", [("CHILDREN'S ZOO", 56), ("ADMISSION 10¢", 34)], (232, 196, 70), (60, 40, 110))
cartel("c_cafe", [("CAFETERIA", 80)], (40, 70, 46), (232, 228, 206), (512, 128))
cartel("c_metro", [("SUBWAY", 70)], (26, 26, 26), (232, 232, 226), (512, 128), 8)
cartel("c_dairy", [("THE DAIRY", 60), ("PARK INFORMATION", 36)], (58, 40, 30), (226, 208, 160))

# esfera de reloj
im = Image.new("RGB", (256, 256), (222, 214, 190))
d = ImageDraw.Draw(im)
d.ellipse([4, 4, 251, 251], outline=(60, 50, 30), width=8)
for i, r in enumerate(["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]):
    a_ = i * math.pi / 6
    d.text((128 + 96 * math.sin(a_), 128 - 96 * math.cos(a_)), r, font=fuente(22), fill=(30, 26, 20), anchor="mm")
for ang, largo, g in ((97.5, 60, 10), (90, 90, 6)):   # las 15:15
    d.line([(128, 128), (128 + largo * math.sin(math.radians(ang)), 128 - largo * math.cos(math.radians(ang)))], fill=(20, 16, 12), width=g)
im.save(T / "reloj.png")
M["sur_reloj"] = {"tipo": "opaco", "color": "tex/reloj.png", "rugosidad": 0.3, "m": 1.0}

Image.open(AQUI.parent / "mobiliario/tex/mob_malla.png").save(T / "malla.png")
M["sur_malla"] = {"tipo": "recortado", "color": "tex/malla.png", "rugosidad": 0.45, "metal": 0.6, "m": 1.0}

liso("pintura_crema", (0.55, 0.45, 0.25), 0.55, variacion=0.15)
liso("pintura_roja", (0.22, 0.025, 0.018), 0.5, variacion=0.15)
liso("pintura_verde", (0.028, 0.11, 0.055), 0.5, variacion=0.15)
liso("pintura_blanca", (0.55, 0.53, 0.47), 0.6, variacion=0.25)
liso("pintura_azul", (0.05, 0.14, 0.27), 0.5)
liso("pintura_amarilla", (0.62, 0.36, 0.03), 0.5)
liso("hierro", (0.012, 0.012, 0.013), 0.45, 0.7)
liso("bronce", (0.045, 0.052, 0.038), 0.4, 0.85, variacion=0.4)
liso("bronce_verde", (0.07, 0.19, 0.15), 0.55, 0.6, variacion=0.4)
liso("dorado", (0.72, 0.46, 0.12), 0.32, 1.0, variacion=0.2)
liso("vidrio", (0.018, 0.025, 0.028), 0.06, 0.0, "vidrio")
liso("cristal", (0.25, 0.3, 0.3), 0.04, 0.0, "vidrio")
liso("hueco", (0.004, 0.004, 0.004), 0.9)
liso("agua", (0.018, 0.035, 0.025), 0.06, 0.0, "agua")
liso("espejo", (0.5, 0.5, 0.52), 0.08, 1.0)
liso("luz", (1.0, 0.72, 0.35), 0.5, 0.0, "emisivo")
liso("globo", (0.02, 0.2, 0.08), 0.15)
(AQUI / "materiales.json").write_text(json.dumps(M, indent=1), encoding="utf-8")
print(len(M), "materiales")
