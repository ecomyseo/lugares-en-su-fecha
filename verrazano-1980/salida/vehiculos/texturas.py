"""python texturas.py : atlas de los vehículos (tex/). Pintura con juntas y suciedad, detalle (rejillas, pilotos,
matrículas, madera, rótulos) y sus normales. El grano y la madera salen de fotos CC0 de _dl/pbr."""
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from modelos import CELDAS, FILAS, MODELOS

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
rng = random.Random(1980)


def fuente(px, n="arialbd.ttf"):
    return ImageFont.truetype(f"C:/Windows/Fonts/{n}", px)


def foto(mat, lado, gris=False):
    f = sorted((PBR / mat).glob("*olor*")) or sorted((PBR / mat).glob("*diff*"))
    im = Image.open(f[0]).convert("L" if gris else "RGB")
    return im.resize((lado, lado), Image.LANCZOS)


def normal(altura, fuerza=2.0):
    a = np.asarray(altura, np.float32) / 255.0
    dx = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) * fuerza
    dy = (np.roll(a, -1, 0) - np.roll(a, 1, 0)) * fuerza
    n = np.dstack([-dx, dy, np.ones_like(a)])  # convención OpenGL (la de Blender)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray((n * 127.5 + 127.5).astype(np.uint8))


# ------------------------------------------------------------------ pintura: una fila de 2048x128 por modelo
W, H = 2048, 2048
grano = np.asarray(foto("concrete_floor_worn_001", 1024, True), np.float32)
grano = np.tile((grano - grano.mean()) / (grano.std() + 1e-6), (2, 2))
base = np.clip(246 + grano * 3.0, 0, 255)
junta = Image.new("L", (W, H), 255)          # 255 = liso
dj = ImageDraw.Draw(junta)
suc = np.ones((H, W), np.float32)
for nombre, fila in FILAS.items():
    m = MODELOS[nombre]
    L, alto = m["L"], m["H"]
    alto_px = H // 16
    y0 = fila * alto_px

    def pt(x, z):
        return ((x + L / 2) / L * W, y0 + alto_px - 1 - z / alto * (alto_px - 1))

    # polvo y salpicaduras en los bajos y tras las ruedas
    for j in range(alto_px):
        z = (alto_px - 1 - j) / (alto_px - 1) * alto
        suc[y0 + j] = 1.0 - 0.30 * max(0.0, (0.75 - z) / 0.55)
    for x, z0, z1 in m.get("puertas", []):
        dj.line([pt(x, z0), pt(x, z1)], fill=40, width=3)
    for x0, x1, z in m.get("bajo_puertas", []):
        dj.line([pt(x0, z), pt(x1, z)], fill=60, width=2)
    for x, z in m.get("manillas", []):
        a = pt(x, z)
        dj.rectangle([a[0] - 14, a[1], a[0] + 14, a[1] + 3], fill=110)
j = np.asarray(junta.filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255.0
mancha = np.asarray(Image.fromarray(np.clip(128 + grano * 20, 0, 255).astype(np.uint8)).resize((256, 256)).resize((W, H), Image.BICUBIC), np.float32)
suc = suc - (1 - suc) * (mancha - 128) / 90.0
v = base * np.clip(suc, 0.55, 1.0) * (0.25 + 0.75 * j)
pintura = np.dstack([v, v * (0.995 - (1 - np.clip(suc, 0, 1)) * 0.03), v * (0.99 - (1 - np.clip(suc, 0, 1)) * 0.09)])
pintura = np.clip(pintura, 0, 255)
Image.fromarray(pintura.astype(np.uint8)).save(TEX / "pintura.png")
normal(junta.filter(ImageFilter.GaussianBlur(1.2)), 2.5).save(TEX / "pintura_n.png")
for nom, col in (("taxi", (243, 180, 8)), ("policia", (118, 166, 208)), ("ups", (84, 54, 34))):
    Image.fromarray((pintura * np.array(col) / 250.0).clip(0, 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(
        TEX / f"pintura_{nom}.png")

# ------------------------------------------------------------------ atlas de detalle 1024
D = Image.new("RGB", (1024, 1024), (30, 30, 30))
A = Image.new("L", (1024, 1024), 128)
d, da = ImageDraw.Draw(D), ImageDraw.Draw(A)


def caja(n):
    x, y, w, h = CELDAS[n]
    return x, y, x + w - 1, y + h - 1


def lleno(n, col):
    d.rectangle(caja(n), fill=col)


def ruido(n, col, amp):
    x, y, w, h = CELDAS[n]
    g = grano[:h, :w, None] * amp + np.array(col, np.float32)
    D.paste(Image.fromarray(g.clip(0, 255).astype(np.uint8)), (x, y))


ruido("goma", (24, 23, 22), 5)
ruido("banda_blanca", (212, 208, 196), 9)
ruido("negro", (13, 13, 14), 2)
ruido("blanco", (232, 232, 226), 5)
ruido("vinilo", (38, 32, 28), 6)
ruido("azul_bus", (26, 36, 84), 4)
ruido("rojo", (150, 16, 14), 5)
ruido("ambar", (222, 128, 14), 5)
ruido("bajos", (22, 20, 19), 6)
ruido("gris", (120, 122, 124), 6)


def rejilla(n, vertical, paso, fondo=(16, 16, 17), barra=(168, 170, 172)):
    x0, y0, x1, y1 = caja(n)
    d.rectangle(caja(n), fill=fondo)
    da.rectangle(caja(n), fill=60)
    it = range(x0 + 3, x1, paso) if vertical else range(y0 + 3, y1, paso)
    for k in it:
        r = [k, y0, k + paso // 2 - 1, y1] if vertical else [x0, k, x1, k + paso // 2 - 1]
        d.rectangle(r, fill=barra)
        da.rectangle(r, fill=200)
    d.rectangle(caja(n), outline=(190, 192, 195), width=6)


rejilla("rejilla_h", False, 16)
rejilla("rejilla_v", True, 14)
rejilla("rejilla_c", True, 20)
for k in range(CELDAS["rejilla_c"][1] + 6, caja("rejilla_c")[3], 20):
    d.rectangle([CELDAS["rejilla_c"][0], k, caja("rejilla_c")[2], k + 5], fill=(150, 152, 155))
rejilla("lamas", False, 24, (8, 8, 8), (70, 70, 72))


def faro(n, redondo):
    x0, y0, x1, y1 = caja(n)
    d.rectangle(caja(n), fill=(176, 180, 182))
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - 7, (y1 - y0) / 2 - 7
    f = d.ellipse if redondo else d.rounded_rectangle
    for k, c in ((1.0, (150, 156, 160)), (0.82, (206, 212, 214)), (0.45, (232, 234, 226)), (0.14, (150, 140, 120))):
        f([cx - rx * k, cy - ry * k, cx + rx * k, cy + ry * k], fill=c)
    for k in range(int(cx - rx) + 6, int(cx + rx), 9):
        d.line([k, cy - ry * 0.7, k, cy + ry * 0.7], fill=(178, 184, 188), width=2)
        da.line([k, cy - ry * 0.7, k, cy + ry * 0.7], fill=170, width=3)


faro("faro_cuad", False)
faro("faro_red", True)
for n, c, c2 in (("piloto", (140, 8, 10), (196, 30, 26)), ("piloto_amb", (190, 100, 8), (240, 156, 40))):
    x0, y0, x1, y1 = caja(n)
    lleno(n, c)
    for k in range(y0 + 8, y1 - 4, 12):
        d.rectangle([x0 + 6, k, x1 - 6, k + 5], fill=c2)
        da.rectangle([x0 + 6, k, x1 - 6, k + 5], fill=180)
    d.rectangle(caja(n), outline=(182, 184, 188), width=7)


def texto(n, t, px, col, fondo=None, fnt="arialbd.ttf"):
    x, y, w, h = CELDAS[n]
    if fondo:
        lleno(n, fondo)
    f = fuente(px, fnt)
    im = Image.new("L", (int(f.getlength(t)) + 8, px + 16), 0)
    ImageDraw.Draw(im).text((4, 4), t, font=f, fill=255)
    im = im.crop(im.getbbox())
    if im.width > w - 10:
        im = im.resize((w - 10, im.height), Image.LANCZOS)
    D.paste(Image.new("RGB", im.size, col), (x + (w - im.width) // 2, y + (h - im.height) // 2), im)


AMBAR, AZUL = (236, 170, 30), (20, 30, 90)
for i in range(8):
    n = f"placa{i}"
    letras = "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(3))
    lleno(n, AMBAR)
    x0, y0, x1, y1 = caja(n)
    d.rounded_rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], 10, outline=AZUL, width=4)
    f = fuente(62, "arialbd.ttf")
    s = f"{rng.randint(100, 999)}·{letras}"
    f = fuente(44)
    d.text(((x0 + x1) / 2, y0 + 52), s, font=f, fill=AZUL, anchor="mm")
    da.text(((x0 + x1) / 2, y0 + 52), s, font=f, fill=190, anchor="mm")
    d.text(((x0 + x1) / 2, y1 - 18), "NEW YORK", font=fuente(24, "arialbd.ttf"), fill=AZUL, anchor="mm")

texto("policia", "POLICE", 54, (16, 30, 90), (232, 232, 226))
texto("taxi", "TAXI", 50, (20, 20, 20), (236, 232, 214))
texto("nyc", "CITY OF NEW YORK", 34, (16, 30, 90), (232, 232, 226))
texto("destino", "B16  FT HAMILTON", 58, (232, 232, 214), (10, 10, 10))
texto("destino2", "B63  5 AVE - 100 ST", 58, (232, 232, 214), (10, 10, 10))
texto("numero", "4273", 60, (26, 36, 84), (232, 232, 226))
texto("reparto", "BAY RIDGE BAKING CO.", 46, (110, 24, 20), (232, 232, 226), "georgiab.ttf")

x0, y0, x1, y1 = caja("damero")
lleno("damero", (240, 182, 10))
q = (y1 - y0 + 1) // 2
for i, x in enumerate(range(x0, x1, q)):
    d.rectangle([x, y0 + (i % 2) * q, min(x + q - 1, x1), y0 + (i % 2) * q + q - 1], fill=(14, 14, 14))

x, y, w, h = CELDAS["madera"]
# vinilo de imitación a madera: veta a lo largo del coche y sin juntas, así que se usa el interior de una sola tabla
mad = foto("Planks021", 2048).crop((450, 1132, 1350, 1282)).resize((w, h), Image.LANCZOS)
a = np.asarray(mad.convert("L"), np.float32)
a = a - np.asarray(mad.convert("L").resize((8, 2), Image.BICUBIC).resize((w, h), Image.BICUBIC), np.float32) * 0.8
a = (a - a.mean()) / (a.std() + 1e-6)
D.paste(Image.fromarray((np.array((104, 64, 38)) + a[..., None] * (11, 8, 5)).clip(0, 255).astype(np.uint8)), (x, y))

x0, y0, x1, y1 = caja("acanalado")
for k in range(y0, y1 + 1):
    t = ((k - y0) % 16) / 16
    c = int(150 + 70 * np.sin(t * 2 * np.pi))
    d.line([x0, k, x1, k], fill=(c, c + 2, c + 4))
    da.line([x0, k, x1, k], fill=c)

D.save(TEX / "veh.png")

# rugosidad por celda: goma y bajos mates, pilotos y faros brillantes, rejillas metálicas, polvo encima
MATE = {"goma": .93, "banda_blanca": .82, "bajos": .92, "negro": .7, "vinilo": .6, "faro_cuad": .1, "faro_red": .1,
        "piloto": .15, "piloto_amb": .15, "rojo": .15, "ambar": .15, "gris": .42, "rejilla_h": .28, "rejilla_v": .28,
        "rejilla_c": .28, "acanalado": .35}
Rg = np.full((1024, 1024), .45, np.float32)
for n in CELDAS:
    x0, y0, w, h = CELDAS[n]
    Rg[y0:y0 + h, x0:x0 + w] = MATE.get(n, .45)
polvo = np.asarray(Image.effect_noise((128, 128), 40).resize((1024, 1024), Image.BICUBIC), np.float32) / 255 - .5
Image.fromarray(((Rg + polvo * .12).clip(.05, 1) * 255).astype(np.uint8)).save(TEX / "veh_r.png")
normal(A.filter(ImageFilter.GaussianBlur(0.8)), 3.0).save(TEX / "veh_n.png")
print("texturas listas")
