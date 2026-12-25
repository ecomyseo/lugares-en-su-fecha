"""python texturas.py : atlas propio del parque (opaco, su normal y recortado) y regiones.json (px y metros de cada zona)."""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
rng = random.Random(27)
npr = np.random.default_rng(1027)

# nombre: (x, y, ancho, alto en px del atlas de 2048), (ancho, alto en metros)
R = {
    "granito": (0, 0, 1024, 1024, 4.0, 4.0), "losas": (1024, 0, 1024, 1024, 5.0, 5.0),
    "hierro": (0, 1024, 512, 512, 2.0, 2.0), "canon": (512, 1024, 512, 512, 3.0, 3.0),
    "verde": (1024, 1024, 512, 128, 2.4, 0.6), "bandera_us": (1024, 1152, 384, 202, 1.0, 1.0),
    "bandera_navy": (1408, 1152, 128, 90, 1.0, 1.0), "bandera_ny": (1408, 1260, 128, 90, 1.0, 1.0),
    "hormigon": (1536, 1024, 512, 512, 2.0, 2.0), "roca": (0, 1536, 512, 512, 2.0, 2.0),
    "blanco": (512, 1536, 256, 256, 1.0, 1.0), "cobre": (512, 1792, 256, 256, 1.0, 1.0),
    "placa_mastil": (768, 1536, 384, 512, 1.0, 1.0), "placa_roca": (1152, 1536, 512, 384, 1.0, 1.0),
    "insc_frente": (1664, 1536, 384, 512, 1.0, 1.0), "tierra": (1152, 1920, 512, 128, 2.0, 0.5),
}


def fbm(h, w, escalas, sem):
    r = np.random.default_rng(sem)
    out = np.zeros((h, w), np.float32)
    for s, peso in escalas:
        n = ndimage.gaussian_filter(r.standard_normal((h, w)).astype(np.float32), s, mode="wrap")
        out += peso * n / (n.std() + 1e-6)
    return out


def base(h, w, col, escalas, amp, sem):
    return np.array(col, np.float32)[None, None] + fbm(h, w, escalas, sem)[..., None] * amp


color = Image.new("RGB", (2048, 2048), (128, 128, 128))
alto = np.zeros((2048, 2048), np.float32)


def pegar(nombre, img, h=None):
    x, y, w, hh = R[nombre][:4]
    if isinstance(img, np.ndarray):
        img = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    color.paste(img.resize((w, hh), Image.LANCZOS), (x, y))
    if h is not None:
        alto[y:y + hh, x:x + w] = h


def fuente(tam, negrita=False):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("timesbd.ttf" if negrita else "times.ttf"), tam)


def granito_px(h, w, col, sem):
    a = base(h, w, col, ((1.0, 1.0), (6, .5), (40, .5)), 7, sem)
    m = np.random.default_rng(sem + 1).random((h, w))
    a[m < .05] -= 45
    a[m > .965] += 30
    return a


# granito de Westerly, sin las juntas (las hace la geometría, bloque a bloque) con chorreones de 1980
a = granito_px(1024, 1024, (188, 184, 175), 3)
chorro = ndimage.gaussian_filter(npr.standard_normal((1024, 1024)), (90, 5), mode="wrap")
a -= np.clip(chorro / chorro.std() - .6, 0, 3)[..., None] * np.array((13, 14, 15))
a += fbm(1024, 1024, ((60, 1.0),), 9)[..., None] * 6
pegar("granito", a, fbm(1024, 1024, ((1.5, .25),), 4))

# losas de piedra de la plaza
a = base(1024, 1024, (128, 122, 112), ((1.2, 1), (20, .7)), 8, 11)
h = np.zeros((1024, 1024), np.float32)
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
tono = np.array(im).astype(np.float32)
y = 0
while y < 1024:
    fh = min(rng.choice((140, 170, 205)), 1024 - y)
    x = 0
    while x < 1024:
        fw = min(rng.randint(140, 300), 1024 - x)
        tono[y:y + fh, x:x + fw] += rng.uniform(-13, 13) + np.array((rng.uniform(-4, 5), 0, rng.uniform(-4, 3)))
        tono[y:y + 4, x:x + fw] *= .55
        tono[y:y + fh, x:x + 4] *= .55
        h[y:y + 5, x:x + fw] = h[y:y + fh, x:x + 5] = -2.0
        x += fw
    y += fh
pegar("losas", tono, h + fbm(1024, 1024, ((3, .2),), 12))

a = base(512, 512, (27, 27, 29), ((1, .6), (25, 1)), 4, 21)
a += np.clip(fbm(512, 512, ((6, 1),), 22) - 1.8, 0, 2)[..., None] * np.array((26, 12, 4))
pegar("hierro", a, fbm(512, 512, ((2, .3),), 23))
a = base(512, 512, (56, 43, 37), ((2, .5), (30, 1), (80, .8)), 4, 25)
veta = ndimage.gaussian_filter(npr.standard_normal((512, 512)), (2, 50), mode="wrap")
a += np.clip(veta / veta.std() - 1.2, 0, 2)[..., None] * np.array((14, 8, 5))
pegar("canon", a, fbm(512, 512, ((1.5, .25),), 26))

# listones pintados de verde
v = ndimage.gaussian_filter(npr.standard_normal((128, 512)), (.6, 14), mode="wrap")
a = np.array((48, 74, 52), np.float32) + (v / v.std())[..., None] * 6 + fbm(128, 512, ((8, 1),), 31)[..., None] * 3
a[fbm(128, 512, ((1.5, 1), (7, 1)), 32) > 3.2] = (112, 96, 72)
pegar("verde", a, v / v.std() * .4)

a = granito_px(512, 512, (152, 148, 138), 41)
pegar("hormigon", a, fbm(512, 512, ((1.2, .5), (10, .5)), 42))
a = granito_px(512, 512, (132, 122, 110), 51) + fbm(512, 512, ((18, 1.0),), 52)[..., None] * 13
a[fbm(512, 512, ((3, 1), (12, 1)), 53) > 2.6] *= np.array((.75, .85, .6))          # liquen
pegar("roca", a, fbm(512, 512, ((2, 1), (9, 2), (30, 3)), 54))
pegar("blanco", base(256, 256, (206, 208, 205), ((1, .5), (20, 1)), 3, 61), np.zeros((256, 256)))
a = base(256, 256, (92, 132, 112), ((2, 1), (18, 1)), 9, 62)
pegar("cobre", a, np.zeros((256, 256)))
pegar("tierra", base(128, 512, (86, 66, 46), ((1, 1), (6, 1)), 12, 63), np.zeros((128, 512)))


# banderas
def estrella(d, cx, cy, r, col):
    pts = []
    for k in range(10):
        rr = r if k % 2 == 0 else r * .4
        ang = -math.pi / 2 + k * math.pi / 5
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=col)


f = Image.new("RGB", (760, 400), (236, 233, 225))
d = ImageDraw.Draw(f)
for i in range(0, 13, 2):
    d.rectangle([0, i * 400 / 13, 760, (i + 1) * 400 / 13], fill=(168, 30, 42))
d.rectangle([0, 0, 304, 400 * 7 / 13], fill=(34, 42, 92))
for fila in range(9):
    n = 6 if fila % 2 == 0 else 5
    for c in range(n):
        estrella(d, 25 + c * 50.6 + (25 if n == 5 else 0), 22 + fila * 21.5, 11, (236, 233, 225))
pegar("bandera_us", f, np.zeros((202, 384)))
f = Image.new("RGB", (256, 180), (20, 34, 78))
d = ImageDraw.Draw(f)
d.ellipse([78, 30, 178, 130], outline=(205, 170, 70), width=10)
d.line([128, 40, 128, 118], fill=(205, 170, 70), width=8)
d.arc([98, 70, 158, 120], 0, 180, fill=(205, 170, 70), width=8)
d.rectangle([50, 142, 206, 162], fill=(205, 170, 70))
pegar("bandera_navy", f, np.zeros((90, 128)))
f = Image.new("RGB", (240, 180), (232, 228, 218))
d = ImageDraw.Draw(f)
d.rectangle([0, 0, 80, 180], fill=(36, 62, 140))
d.rectangle([160, 0, 240, 180], fill=(218, 122, 40))
d.ellipse([92, 62, 148, 118], outline=(36, 62, 140), width=7)
pegar("bandera_ny", f, np.zeros((90, 128)))


def placa(nombre, lineas, fondo, tinta, marco=True):
    w, hh = R[nombre][2] * 2, R[nombre][3] * 2
    a = base(hh, w, fondo, ((1, .6), (30, 1)), 5, len(lineas))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    relieve = Image.new("L", (w, hh), 0)
    d, dr = ImageDraw.Draw(im), ImageDraw.Draw(relieve)
    if marco:
        for dib, c in ((d, tinta), (dr, 255)):
            dib.rectangle([14, 14, w - 15, hh - 15], outline=c, width=8)
    total = sum(t * 1.3 for _, t in lineas)
    y = (hh - total) / 2
    for texto, tam in lineas:
        fu = fuente(tam, True)
        while fu.getlength(texto) > w * .9 and tam > 10:
            tam -= 1
            fu = fuente(tam, True)
        for dib, c in ((d, tinta), (dr, 255)):
            dib.text((w / 2, y + tam * .65), texto, font=fu, fill=c, anchor="mm")
        y += tam * 1.3
    h = np.array(relieve.resize((w // 2, hh // 2), Image.LANCZOS), np.float32) / 255 * (2.0 if marco else -2.0)
    pegar(nombre, im, h)


placa("placa_mastil", [("IN HONOR OF", 46), ("JOHN PAUL JONES", 74), ("FATHER OF THE U.S. NAVY", 42), (" ", 20),
                       ("THIS FLAGPOLE HAS BEEN REFABRICATED", 32), ("FROM THE MAST OF THE U.S.S. DANIEL NO. 335", 32),
                       ("BY LT. ALTON DOUGLAS AND THE CREW OF THE", 32), ("U.S.S. SEATTLE A.O.E. 3 AND INSTALLED", 32),
                       ("ON THIS SITE WITH THE GENEROUS", 32), ("ASSISTANCE OF INTERESTED CONTRACTORS", 32), (" ", 20),
                       ("MEMORIAL COMMITTEE", 46), ("EDWARD V. EVANS, PRESIDENT", 34), ("ARTHUR J. O'BRIEN, VICE PRESIDENT", 34),
                       ("JEAN GRAY BARRY, TREASURER", 34), ("HONORABLE ANGELO J. ARCULEO", 34), ("COUNCIL MINORITY LEADER", 28),
                       ("CHARLES J. HENRY, ENGINEER", 34), (" ", 20), ("ERECTED OCTOBER 27, 1980", 42)], (104, 98, 84), (196, 176, 122))
placa("placa_roca", [("TO COMMEMORATE", 66), ("THE FIRST RESISTANCE", 66), ("MADE TO BRITISH ARMS", 66), ("IN NEW YORK STATE", 66),
                     ("AUGUST 1776", 66), (" ", 24), ("ERECTED BY THE", 38), ("LONG ISLAND SOCIETY", 38),
                     ("DAUGHTERS OF THE REVOLUTION", 38), ("A.D. 1916", 38)], (72, 74, 60), (170, 158, 120))
placa("insc_frente", [("TO THE GLORY OF GOD", 62), ("AND IN EVERLASTING", 62), ("REMEMBRANCE OF", 62), ("THE DOVER PATROL", 66),
                      ("1914 - 1919", 62), (" ", 30), ("THEY DIED THAT WE MIGHT LIVE", 40), ("MAY WE BE WORTHY", 40),
                      ("OF THEIR SACRIFICE", 40)], (176, 172, 164), (66, 62, 56), False)

# ------------------------------------------------------------ fotografía (pbr/, CC0): grano, relieve y rugosidad reales
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
# zona: (material, metros que cubre la foto, fuerza del grano, color propio de la foto 0..1)
FOTOS = {"granito": ("concrete_wall_008", 2.0, .8, 0), "losas": ("concrete_pavement_02", 2.0, .9, .15),
         "hierro": ("green_metal_rust", 1.2, .55, .12), "canon": ("green_metal_rust", 2.5, .3, .08),
         "verde": ("Planks021", 1.2, .8, 0), "hormigon": ("concrete_floor_worn_001", 1.5, .8, .1),
         "roca": ("Rock058", 1.5, 1.0, .35), "tierra": ("forrest_ground_01", 1.5, .9, .4)}
col_f = np.array(color).astype(np.float32)
nor_f = np.zeros((2048, 2048, 2), np.float32)
rug = np.full((2048, 2048), .8, np.float32) * 255
for zona, (ident, metros, fuerza, propio) in FOTOS.items():
    x, y, w, h, mw, mh = R[zona]
    d = PBR / ident
    if not d.exists():
        print("falta", ident)
        continue

    def teja(mapa, modo):
        lado = max(8, int(round(metros * w / mw)))
        a = np.array(Image.open(d / f"{mapa}.jpg").convert(modo).resize((lado, lado), Image.LANCZOS))
        rep = (h // lado + 1, w // lado + 1) + ((1,) if a.ndim == 3 else ())
        return np.tile(a, rep)[:h, :w].astype(np.float32)

    f = teja("color", "RGB")
    lum = f @ np.array((.3, .59, .11), np.float32)
    k = np.clip(1 + (lum / lum.mean() - 1) * fuerza, .4, 1.7)[..., None]
    base_c = col_f[y:y + h, x:x + w]
    foto_c = f * (base_c.mean((0, 1)).dot((.3, .59, .11)) / lum.mean())
    col_f[y:y + h, x:x + w] = base_c * k * (1 - propio) + foto_c * propio
    n = teja("normal", "RGB")
    if zona == "canon":
        n = n * .35 + np.array((127.5, 127.5, 255.0)) * .65
    nor_f[y:y + h, x:x + w, 0] = n[..., 0] / 127.5 - 1
    nor_f[y:y + h, x:x + w, 1] = 1 - n[..., 1] / 127.5                # DirectX -> OpenGL
    rug[y:y + h, x:x + w] = teja("rugosidad", "L")
color = Image.fromarray(np.clip(col_f, 0, 255).astype(np.uint8))
Image.fromarray(rug.astype(np.uint8)).save(TEX / "parque_r.png")
color.save(TEX / "parque.png")
alto = ndimage.gaussian_filter(alto, .7)
dx = (np.roll(alto, -1, 1) - np.roll(alto, 1, 1)) * .55
dy = (np.roll(alto, -1, 0) - np.roll(alto, 1, 0)) * .55
n = np.stack([-dx, dy, np.ones_like(alto)], -1)
n[..., :2] += nor_f
n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(TEX / "parque_n.png")

# ---------------------------------------------------------------- recortado: mallas de alambre, red y barrotes
red = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
d = ImageDraw.Draw(red)
for k in range(-512, 512, 36):                    # red de portería (512 x 512 = 1,5 x 1,5 m)
    d.line([k, 0, k + 512, 512], fill=(196, 196, 188, 255), width=4)
    d.line([k + 512, 0, k, 512], fill=(196, 196, 188, 255), width=4)
d.rectangle([512, 0, 1023, 511], fill=(0, 0, 0, 0))
for k in range(-256, 256, 30):                    # papelera de alambre (512 x 256 = 1,0 x 0,8 m)
    d.line([512 + k, 0, 512 + k + 256, 256], fill=(52, 70, 50, 255), width=5)
    d.line([512 + k + 256, 0, 512 + k, 256], fill=(52, 70, 50, 255), width=5)
for k in range(0, 1025, 512):
    pass
d.rectangle([512, 0, 1023, 14], fill=(46, 62, 44, 255))
d.rectangle([512, 120, 1023, 130], fill=(46, 62, 44, 255))
d.rectangle([512, 242, 1023, 255], fill=(46, 62, 44, 255))
for k in range(8):                                # verja de lejos (1024 x 512 = 2 x 1,1 m)
    x = 20 + k * 128
    for j in (0, 64):
        d.rectangle([x + j - 6, 512 + 26, x + j + 6, 1023], fill=(24, 24, 26, 255))
d.rectangle([0, 512 + 70, 1023, 512 + 90], fill=(24, 24, 26, 255))
d.rectangle([0, 1023 - 90, 1023, 1023 - 70], fill=(24, 24, 26, 255))
a = np.array(red)
op = a[..., 3] > 100
_, (i, j) = ndimage.distance_transform_edt(~op, return_indices=True)
a[..., :3] = a[i, j, :3]
Image.fromarray(a, "RGBA").save(TEX / "parque_red.png")
(AQUI / "regiones.json").write_text(json.dumps(R))
print("atlas del parque listo")
