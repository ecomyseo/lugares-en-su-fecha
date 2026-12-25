"""python texturas.py : atlas del mobiliario en tex/. Normales en OpenGL."""
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from atlas import CALLES, K, M, R

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
REF = Path("D:/dev/central-park-1981/referencia")
rng = np.random.default_rng(1981)
random.seed(1981)


def ruido(w, h, escala, octavas=4):
    a, peso = np.zeros((h, w), np.float32), 0
    for o in range(octavas):
        e = max(1, escala >> o)
        p = rng.random((h // e + 2, w // e + 2)).astype(np.float32)
        a += np.asarray(Image.fromarray(p).resize((w + 2 * e, h + 2 * e), Image.BICUBIC))[:h, :w] * 0.6 ** o
        peso += 0.6 ** o
    a /= peso
    return (a - a.min()) / (a.max() - a.min() + 1e-6)


def foto(pid, que, w, h, zoom=1024):
    im = Image.open(PBR / pid / f"{que}.jpg").convert("RGB").resize((zoom, zoom), Image.LANCZOS)
    t = Image.new("RGB", (w, h))
    for x in range(0, w, zoom):
        for y in range(0, h, zoom):
            t.paste(im, (x, y))
    return np.asarray(t, np.float32)


def normal_de(alt, fuerza):
    gy, gx = np.gradient(alt)
    n = np.dstack([-gx * fuerza, gy * fuerza, np.ones_like(alt)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)


col = np.zeros((2048, 2048, 3), np.float32)
alt = np.zeros((2048, 2048), np.float32)
rug = np.full((2048, 2048), 0.7, np.float32)


def pon(nombre, c, a, r):
    x, y, w, h = M[nombre]
    col[y:y + h, x:x + w] = c
    alt[y:y + h, x:x + w] = a
    rug[y:y + h, x:x + w] = r


def veta(w, h):
    """Veta de madera horizontal: ruido muy estirado."""
    p = ruido(max(8, w // 16), h, 4)
    return np.asarray(Image.fromarray(p).resize((w, h), Image.BICUBIC))


def pintada_verde(w, h, color, desc):
    v, m = veta(w, h), ruido(w, h, 64)
    madera = np.array((118, 98, 76)) * (0.65 + 0.6 * v)[..., None]
    pint = np.array(color) * (0.82 + 0.25 * m + 0.18 * (v - 0.5))[..., None]
    pelado = np.clip((ruido(w, h, 32) * 0.6 + v * 0.4 - (1 - desc)) * 9, 0, 1)[..., None]
    borde = np.clip(1 - np.minimum(np.arange(h), h - 1 - np.arange(h)) / 14, 0, 1)[:, None] * np.clip(ruido(w, h, 16) * 2 - 0.7, 0, 1)
    pelado = np.maximum(pelado, borde[..., None])
    c = pint * (1 - pelado) + madera * pelado
    c *= (1 - 0.25 * np.clip(ruido(w, h, 8) * 3 - 2, 0, 1))[..., None]
    return c, v * 2 - pelado[..., 0] * 1.5, 0.55 + 0.35 * pelado[..., 0]


pon("verde", *pintada_verde(1024, 256, (54, 92, 68), 0.22))
pon("verde_desc", *pintada_verde(1024, 256, (62, 96, 80), 0.46))
for n, color in (("madera_osc", (66, 50, 38)), ("liston", (112, 62, 44))):
    v = veta(1024, 256)
    c = np.array(color) * (0.55 + 0.7 * v + 0.3 * ruido(1024, 256, 64))[..., None]
    pon(n, c, v * 3, 0.85)

c = foto("concrete_wall_008", "color", 512, 512, 512)
c = c * (178 / c.mean()) * np.array((1.0, 0.98, 0.93)) * (1 - 0.3 * ruido(512, 512, 128))[..., None]
c *= (1 - 0.35 * np.linspace(0, 1, 512)[:, None] ** 3 * ruido(512, 512, 32))[..., None]
pon("hormigon", c, foto("concrete_wall_008", "color", 512, 512, 512).mean(2) / 14, 0.9)

g = ruido(512, 512, 3, 2)
c = np.array((148, 143, 138)) + (g - 0.5)[..., None] * 150 + (ruido(512, 512, 96) - 0.5)[..., None] * 50
c[ruido(512, 512, 4, 1) > 0.78] *= 0.45
pon("granito", c, g * 1.5, 0.75)

c = np.array((34, 36, 35)) * (0.7 + 0.7 * ruido(512, 512, 64))[..., None]
ox = np.clip(ruido(512, 512, 48) * 4 - 2.6, 0, 1)[..., None]
c = c * (1 - ox) + np.array((88, 52, 32)) * ox
pon("hierro", c, ruido(512, 512, 8), 0.5 + 0.4 * ox[..., 0])
c = np.array((138, 140, 136)) * (0.75 + 0.45 * ruido(512, 512, 40))[..., None]
pon("galv", c, ruido(512, 512, 8) * 0.5, 0.5)

for n, color, r in (("negro", (22, 22, 24), 0.35), ("rojo", (146, 34, 28), 0.45), ("amarillo", (214, 160, 24), 0.45),
                    ("blanco", (216, 212, 200), 0.6), ("azul", (26, 52, 112), 0.5), ("granate", (92, 26, 30), 0.3),
                    ("cuero", (48, 30, 22), 0.45), ("crin", (30, 20, 14), 0.8), ("alum", (150, 152, 150), 0.45),
                    ("bidon", (48, 66, 52), 0.55), ("oxido", (98, 60, 40), 0.85), ("globo", (222, 214, 188), 0.18),
                    ("papel", (208, 204, 190), 0.9), ("naranja", (204, 92, 30), 0.55), ("kraft", (150, 116, 78), 0.9),
                    ("verde_p", (30, 84, 58), 0.45)):
    w = ruido(256, 256, 32)
    c = np.array(color) * (0.86 + 0.28 * w)[..., None]
    if n in ("bidon", "rojo", "alum"):
        ox = np.clip(ruido(256, 256, 24) * 4 - 2.5, 0, 1)[..., None]
        c = c * (1 - ox) + np.array((96, 58, 36)) * ox
    pon(n, c, w, r)

# sombrilla de perritos: gajos amarillos y azules con la marca
im = Image.new("RGB", (1024, 256), (226, 176, 30))
d = ImageDraw.Draw(im)
fn = lambda t: ImageFont.truetype("C:/Windows/Fonts/" + t[0], t[1])
for i in range(0, 8, 2):
    d.rectangle((i * 128, 0, i * 128 + 127, 255), fill=(34, 54, 120))
for i in range(1, 8, 2):
    d.text((i * 128 + 64, 150), "Sabrett", font=fn(("georgiaz.ttf", 34)), fill=(160, 30, 30), anchor="mm")
pon("sombrilla", np.asarray(im, np.float32), ruido(1024, 256, 8), 0.8)

# frente del quiosco: revistas y periódicos
im = Image.new("RGB", (1024, 512), (40, 56, 44))
d = ImageDraw.Draw(im)
for fila in range(4):
    x = 8
    while x < 990:
        w = random.randint(62, 90)
        fondo = random.choice([(200, 40, 36), (228, 222, 204), (236, 190, 40), (40, 70, 140), (220, 216, 208), (30, 30, 30)])
        y = 16 + fila * 124
        d.rectangle((x, y, x + w, y + 108), fill=fondo)
        tinta = (240, 236, 220) if sum(fondo) < 400 else (24, 24, 24)
        d.text((x + w / 2, y + 14), random.choice(["TIME", "LIFE", "NEWS", "DAILY NEWS", "POST", "SPORT", "VOGUE", "TV", "THE TIMES"]),
               font=fn(("timesbd.ttf", 15)), fill=tinta, anchor="mm")
        d.ellipse((x + 16, y + 34, x + w - 16, y + 80), fill=tuple(int(c * 0.6) + 40 for c in random.choice([(200, 150, 120), (90, 120, 160)])))
        for k in range(3):
            d.line((x + 8, y + 88 + k * 6, x + w - 8, y + 88 + k * 6), fill=tinta, width=2)
        x += w + 8
pon("prensa", np.asarray(im, np.float32), np.asarray(im.convert("L"), np.float32) / 200, 0.6)

Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(TEX / "mob.png")
Image.fromarray(normal_de(alt, 0.9)).save(TEX / "mob_n.png")
Image.fromarray((rug * 255).astype(np.uint8)).save(TEX / "mob_r.png")

# ---------------- rótulos
rot = Image.new("RGB", (2048, 2048), (30, 60, 45))


def caja(nombre, im):
    x, y, w, h = R[nombre]
    rot.paste(im.resize((w, h), Image.LANCZOS), (x, y))


def gastar(im, f=0.18):
    a = np.asarray(im, np.float32)
    h, w = a.shape[:2]
    a *= (1 - f * ruido(w, h, 96))[..., None]
    a *= (1 - 0.4 * np.clip(ruido(w, h, 6) * 5 - 3.8, 0, 1))[..., None]
    return Image.fromarray(a.astype(np.uint8))


# Operation Green Grass (F026, enero de 1981): franja diagonal blanca con el lema y recuadro con las normas
im = Image.new("RGB", (768, 512), (24, 108, 66))
capa = Image.new("RGBA", (1100, 230), (232, 232, 222, 255))
d = ImageDraw.Draw(capa)
d.text((550, 45), "OPERATION", font=fn(("arial.ttf", 70)), fill=(24, 108, 66), anchor="mm")
d.text((550, 117), "GREENGRASS", font=fn(("arial.ttf", 70)), fill=(24, 108, 66), anchor="mm")
d.text((470, 188), "SEPT.1979 ", font=fn(("arial.ttf", 54)), fill=(24, 108, 66), anchor="mm")
d.text((705, 188), "FALL1980", font=fn(("arial.ttf", 54)), fill=(178, 40, 36), anchor="mm")
capa = capa.resize((957, 200), Image.LANCZOS).rotate(38, expand=True, resample=Image.BICUBIC)
im.paste(capa, (232 - capa.width // 2, 188 - capa.height // 2), capa)
d = ImageDraw.Draw(im)
d.rectangle((245, 258, 740, 478), fill=(232, 232, 224), outline=(178, 40, 36), width=4)
for i, t in enumerate(["WE ARE OPEN ON A SCHEDULE (almost)", "FOR HOURS SEE A RANGER.", "ENJOY STROLLING, PICNICKING,",
                       "KITE FLYING, FRISBEE, SUN BATHING.", "YOU MUST OBTAIN A PERMIT FOR", "ATHLETICS & ORGANIZED EVENTS.",
                       "Call 999-3115 for information."]):
    d.text((492, 282 + i * 29), t, font=fn(("times.ttf", 25)), fill=(150, 36, 34), anchor="mm")
caja("ogg", gastar(im))
# cartel de obras de The Pond: los dos paneles de la propia foto de enero de 1981 (F025, LBM1948)
f = Image.open(next(REF.glob("025_*"))).convert("RGB")
w, h = f.size
esq = lambda x, y: (x / 589 * w, y / 875 * h)
cuad = [esq(178, 26), esq(178, 345), esq(533, 348), esq(533, 27)]
caja("pond", f.transform((1280, 1024), Image.QUAD, [c for p in cuad for c in p], Image.BICUBIC))
for nombre, lineas in (("parks", ["CITY OF NEW YORK", "PARKS & RECREATION", "CENTRAL PARK"]),
                       ("parrillas", ["NO BICYCLE RIDING", "NO DOGS UNLEASHED", "NO BARBECUES"])):
    im = Image.new("RGB", (768, 256), (30, 86, 58))
    d = ImageDraw.Draw(im)
    d.rectangle((10, 10, 757, 245), outline=(226, 226, 214), width=5)
    for i, t in enumerate(lineas):
        d.text((384, 56 + i * 72), t, font=fn(("arialbd.ttf", 50)), fill=(232, 232, 220), anchor="mm")
    caja(nombre, gastar(im, 0.25))
im = Image.new("RGB", (768, 384), (222, 190, 60))
d = ImageDraw.Draw(im)
for i, t in enumerate(["DANGER", "WOLLMAN RINK", "CLOSED", "NO TRESPASSING"]):
    d.text((384, 55 + i * 90), t, font=fn(("impact.ttf", 72)), fill=(20, 20, 20), anchor="mm")
caja("obras", gastar(im, 0.3))
# rótulos de calle de Manhattan: amarillos con letra negra
for t in CALLES:
    im = Image.new("RGB", (512, 128), (232, 184, 30))
    d = ImageDraw.Draw(im)
    tam = 84
    while fn(("arialbd.ttf", tam)).getlength(t) > 480:
        tam -= 4
    d.text((256, 66), t, font=fn(("arialbd.ttf", tam)), fill=(20, 18, 14), anchor="mm")
    caja(t, gastar(im, 0.15))
# señal municipal de ruta ciclista (cartel de abril de 1980, Museum of the City of New York, redibujado)
im = Image.new("RGB", (512, 384), (232, 232, 222))
d = ImageDraw.Draw(im)
d.rounded_rectangle((8, 8, 503, 375), 34, fill=(36, 128, 66))
B = (232, 232, 222)
for cx in (132, 380):
    d.ellipse((cx - 74, 76, cx + 74, 224), outline=B, width=12)
for a, b in (((132, 150), (188, 92)), ((188, 92), (318, 92)), ((318, 92), (380, 150)), ((188, 92), (250, 172)), ((250, 172), (318, 92)),
             ((250, 172), (380, 150)), ((132, 150), (182, 44)), ((182, 44), (216, 40)), ((318, 92), (312, 56))):
    d.line((a, b), fill=B, width=11)
d.line((290, 54, 340, 52), fill=B, width=16)
d.ellipse((236, 158, 264, 186), outline=B, width=7)
d.text((256, 304), "BIKE  ROUTE", font=fn(("arialbd.ttf", 66)), fill=B, anchor="mm")
caja("bici", gastar(im, 0.18))
rot.save(TEX / "mob_rot.png")

# ---------------- calcas: pintadas (firmas inventadas) y restos
k = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
FIRMAS = ["REY 81", "ZIP", "MOSCA 7", "DUKE 156", "TINO", "JET ONE", "LUZ '80", "KOOL B", "SPIN 2", "ACE 110", "NITA ♥ RAY",
          "BOOTS"]
COLORES = [(16, 16, 18), (16, 16, 18), (226, 226, 220), (176, 36, 32), (28, 56, 150), (16, 16, 18)]
for i, t in enumerate(FIRMAS):
    x, y, w, h = K[f"tag{i}"]
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    color = COLORES[i % len(COLORES)]
    fuente = fn((["Inkfree.ttf", "segoescb.ttf", "Inkfree.ttf", "segoeprb.ttf"][i % 4], 110 if len(t) < 7 else 80))
    d.text((w / 2, h / 2), t, font=fuente, fill=color + (235,), anchor="mm", stroke_width=2 if i % 2 else 5, stroke_fill=color + (235,))
    p = [(60 + j * 40, h / 2 + 90 + 14 * np.sin(j * 1.3 + i)) for j in range(11)]
    d.line(p, fill=color + (220,), width=9, joint="curve")
    c = c.rotate(random.uniform(-12, 12), resample=Image.BICUBIC)
    a = np.asarray(c, np.float32).copy()
    a[..., 3] *= 0.6 + 0.4 * ruido(w, h, 24)
    k.paste(Image.fromarray(a.astype(np.uint8)), (x, y))


def resto(nombre, dibuja):
    x, y, w, h = K[nombre]
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dibuja(ImageDraw.Draw(c), w, h)
    a = np.asarray(c, np.float32).copy()
    a[..., :3] *= (0.75 + 0.4 * ruido(w, h, 48))[..., None]
    k.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x, y))


def periodico(d, w, h):
    d.polygon([(40, 80), (400, 50), (420, 380), (60, 400)], fill=(196, 190, 172, 255))
    d.text((230, 110), "DAILY NEWS", font=fn(("timesbd.ttf", 46)), fill=(30, 30, 30, 255), anchor="mm")
    for i in range(11):
        for x0 in (80, 200, 310):
            d.line((x0, 160 + i * 20, x0 + 90, 157 + i * 20), fill=(96, 94, 88, 255), width=5)


def bola(d, w, h):
    p = [(224 + random.uniform(60, 110) * np.cos(t), 224 + random.uniform(50, 100) * np.sin(t)) for t in np.linspace(0, 6.28, 14)]
    d.polygon(p, fill=(216, 212, 200, 255))
    for i in range(14):
        d.line((p[i], (224, 224)), fill=(160, 156, 148, 255), width=4)


def lata(d, w, h):
    d.rounded_rectangle((130, 180, 320, 270), 26, fill=(168, 30, 30, 255))
    d.rectangle((130, 190, 150, 260), fill=(170, 170, 170, 255))
    d.line((170, 215, 280, 235), fill=(230, 230, 230, 255), width=14)


def vaso(d, w, h):
    d.polygon([(130, 170), (310, 190), (300, 260), (150, 290)], fill=(222, 218, 206, 255))
    d.line((170, 180, 180, 280), fill=(30, 70, 140, 255), width=24)


def hojas(d, w, h):
    for i in range(70):
        cx, cy, r, a = random.gauss(224, 80), random.gauss(224, 80), random.uniform(16, 34), random.uniform(0, 6.3)
        p = [(cx + r * (1 if j % 2 == 0 else 0.45) * np.cos(a + j * 0.628), cy + r * (1 if j % 2 == 0 else 0.45) * np.sin(a + j * 0.628))
             for j in range(10)]
        d.polygon(p, fill=random.choice([(176, 112, 30), (150, 62, 24), (190, 150, 40), (112, 80, 40), (128, 120, 44)]) + (255,))


def anillas(d, w, h):
    for i in range(14):
        x, y = random.uniform(60, 390), random.uniform(60, 390)
        d.ellipse((x, y, x + 20, y + 14), outline=(186, 186, 190, 255), width=4)


def colillas(d, w, h):
    for i in range(26):
        x, y, a = random.uniform(60, 390), random.uniform(60, 390), random.uniform(0, 3.14)
        dx, dy = 22 * np.cos(a), 22 * np.sin(a)
        d.line((x, y, x + dx, y + dy), fill=(214, 208, 192, 255), width=8)
        d.line((x + dx * 0.6, y + dy * 0.6, x + dx, y + dy), fill=(190, 128, 60, 255), width=8)


for n, fun in (("periodico", periodico), ("papel_bola", bola), ("lata", lata), ("vaso", vaso), ("hojas0", hojas), ("hojas1", hojas),
               ("anillas", anillas), ("colillas", colillas)):
    resto(n, fun)
k.save(TEX / "mob_calca.png")

# ---------------- malla romboidal: una baldosa de 0,5 m con 8 rombos
s = 1024
mm = Image.new("L", (s, s), 0)
d = ImageDraw.Draw(mm)
paso = s // 8
for i in range(-8, 17):
    d.line((i * paso, 0, i * paso + s, s), fill=255, width=9)
    d.line((i * paso, s, i * paso + s, 0), fill=255, width=9)
mm = mm.resize((512, 512), Image.LANCZOS)
g = (np.array((98, 102, 100)) * (0.7 + 0.5 * ruido(512, 512, 24))[..., None]).astype(np.uint8)
Image.fromarray(np.dstack([g, np.asarray(mm)])).save(TEX / "mob_malla.png")
print("ok")
