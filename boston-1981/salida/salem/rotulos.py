"""Atlas de los rótulos de Salem Street (tex/rotulos.png). Los textos son los que se leen en las fotos; los colores, supuestos (las fotos son en blanco y negro)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 512

N, B, I, S = "ariblk.ttf", "timesbd.ttf", "timesbi.ttf", "segoesc.ttf"
# clave: (fondo, tinta, ancho/alto del rótulo, [(texto, fuente, fracción del alto)], marco)
R = {
    "dr": ("#8e1f1c", "#f1ead8", 1.3, [("D & R", N, .2), ("MEAT", N, .34), ("MARKET", N, .3)], True),
    "n58": ("#e8e4d8", "#1a1a1a", 2.0, [("58", N, .85)], False),
    "meyers": ("#ece5d2", "#1d3a2a", 1.75, [("Meyer's", S, .36), ("MEAT MARKET", B, .34), ("QUALITY • SERVICE", N, .16)], True),
    "chicken": ("#c9a227", "#1b1b1b", 2.3, [("CHICKEN VILLE", B, .5), ("CUT UP POULTRY", N, .28)], True),
    "supreme": ("#efe9da", "#8e1f1c", 1.55, [("SUPREME", N, .34), ("PUBLIC", N, .14), ("MARKET", N, .34)], True),
    "italrest": ("#eee8d8", "#20456a", 1.05, [("Damore's", S, .26), ("ITALIAN", B, .2), ("RESTAURANT", B, .2), ("BBQ PIZZA", N, .2)], True),
    "michelob": ("#17213d", "#e6d9b0", 1.2, [("MICHELOB", B, .34), ("BEER", B, .2)], True),
    "pizza": ("#f1ead8", "#8e1f1c", 1.15, [("italian", S, .24), ("cuisine", S, .24), ("subs", S, .22), ("pizza", S, .24)], True),
    "wholesale": ("#e9e3cf", "#1b1b1b", 1.1, [("SALEM", N, .27), ("WHOLESALE", N, .2), ("SUPPLY", N, .25)], True),
    "delbene": ("#f1ead8", "#9a1f1c", 2.2, [("DEL BENE", B, .3), ("MEAT MARKET", N, .34), ("We Aim To Please", B, .2)], True),
    "zenith": ("#16263f", "#eef0f2", 2.0, [("ZENITH", I, .58), ("TELEVISION", N, .2)], True),
    "netv": ("#efe9da", "#1b1b1b", 8.0, [("NORTH END TV & APPLIANCE", N, .66)], False),
    "groceries": ("#22402f", "#eee8d6", 9.0, [("GROCERIES        ( 54 )", B, .7)], False),
    "drmarket": ("#22402f", "#eee8d6", 9.0, [("D & R MARKET", B, .7)], False),
    "n68": ("#1c2b22", "#eee8d6", 4.0, [("68", N, .8)], False),
    "n67": ("#efe9da", "#1b1b1b", 1.6, [("67", N, .7)], True),
    "coldcuts": ("#e9e4d6", "#1b1b1b", .65, [("FANCY", N, .14), ("COLD", N, .3), ("CUTS", N, .3)], False),
    "oils": ("#e9e4d6", "#1b1b1b", .65, [("IMPORTED", N, .12), ("OLIVE", N, .28), ("OILS", N, .28)], False),
    "cheese": ("#e9e4d6", "#1b1b1b", .65, [("IMPORTED", N, .12), ("PROVOLONE", N, .16), ("CHEESE", N, .24)], False),
    "p89": ("#efebdf", "#22222a", 1.0, [("89¢", S, .6)], False),
    "p129": ("#efebdf", "#22222a", 1.0, [("1.29", S, .55)], False),
    "shoeshine": ("#8e1f1c", "#f1ead8", 4.2, [("SHOE SHINE", N, .7)], False),
}
FILAS = list(R)


def _f(n, t):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/" + n, t)
    except OSError:
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", t)


def atlas(destino: Path):
    img = Image.new("RGB", (W, H * len(FILAS)))
    for i, k in enumerate(FILAS):
        fondo, tinta, asp, lineas, marco = R[k]
        w, h = (W, int(W / asp)) if asp >= 1 else (int(W * asp), W)
        c = Image.new("RGB", (w, h), fondo)
        d = ImageDraw.Draw(c)
        if marco:
            g = max(4, h // 40)
            d.rectangle([g * 2, g * 2, w - g * 2 - 1, h - g * 2 - 1], outline=tinta, width=g)
        tot = sum(x[2] for x in lineas)
        y = h * (1 - min(tot, .96)) / 2
        for t, fu, fr in lineas:
            alto = h * fr * min(1, .96 / tot)
            talla = int(alto * .95)
            while talla > 8 and d.textlength(t, font=_f(fu, talla)) > w * .9:
                talla -= 2
            d.text((w / 2, y + alto / 2), t, font=_f(fu, talla), fill=tinta, anchor="mm")
            y += alto
        img.paste(c.resize((W, H)), (0, i * H))
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.resize((512, 256 * len(FILAS))).save(destino)
