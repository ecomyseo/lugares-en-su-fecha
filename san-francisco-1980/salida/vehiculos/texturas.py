"""Texturas propias: rótulos y anuncios (un solo atlas), madera barnizada y matrículas. Devuelve las cajas UV de cada letrero."""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = Path(__file__).resolve().parent
TEX = AQUI / "tex"
F = "C:/Windows/Fonts/"
ORO, CREMA, GRANATE, NEGRO = "#d9b25a", "#e6dabb", "#5e1f24", "#14110f"


def fu(nombre, t):
    for n in (nombre, "timesbd.ttf"):
        try:
            return ImageFont.truetype(F + n, t)
        except OSError:
            pass


def centrado(d, caja, texto, fuente, color, t, sep=0):
    """Texto centrado que se encoge hasta caber."""
    x0, y0, x1, y1 = caja
    while True:
        f = fu(fuente, t)
        w = d.textlength(texto, font=f) + sep * (len(texto) - 1)
        if w <= (x1 - x0) * 0.96 or t < 8:
            break
        t -= 2
    x = (x0 + x1 - w) / 2
    asc = f.getbbox("H")
    y = (y0 + y1) / 2 - (asc[1] + asc[3]) / 2
    if sep:
        for c in texto:
            d.text((x, y), c, font=f, fill=color)
            x += d.textlength(c, font=f) + sep
    else:
        d.text((x, y), texto, font=f, fill=color)


def frontis(d, w, h, numero):
    """Testero de California como en la foto del coche 51 (3-08-1979): cartelas crema tostado, letra blanca con sombra negra y banda roja abajo."""
    fondo, cinta_c, filo = "#7d1d2e", "#d2bb7e", "#5a3f22"
    d.rectangle([0, 0, w, h], fill=fondo)
    d.rectangle([0, h * 0.93, w, h], fill="#c8362a")
    d.line([(w * 0.362, 0), (w * 0.362, h)], fill="#5e1522", width=3)
    d.line([(w * 0.638, 0), (w * 0.638, h)], fill="#5e1522", width=3)

    def onda(pts):
        d.polygon([(x * w, y * h) for x, y in pts], fill=cinta_c, outline=filo)

    # los dobleces en diagonal que unen la cartela de arriba con las dos de abajo, algo más tostados
    for espejo in (False, True):
        pts = [(.17, .32), (.35, .30), (.435, .48), (.39, .56), (.25, .55)]
        d.polygon([(((1 - x) if espejo else x) * w, y * h) for x, y in pts], fill="#bfa668", outline=filo)
    onda([(.085, .10), (.20, .13), (.36, .11), (.64, .11), (.80, .13), (.915, .10), (.905, .33), (.79, .35), (.62, .31), (.57, .42), (.43, .42), (.38, .31), (.21, .35), (.095, .33)])
    onda([(.035, .46), (.085, .45), (.095, .54), (.20, .55), (.385, .50), (.39, .72), (.22, .76), (.09, .80), (.085, .90), (.035, .88), (.06, .77), (.03, .67), (.065, .57)])
    onda([(.965, .46), (.915, .45), (.905, .54), (.80, .55), (.615, .50), (.61, .72), (.78, .76), (.91, .80), (.915, .90), (.965, .88), (.94, .77), (.97, .67), (.935, .57)])

    # las puntas enrolladas de las cartelas de abajo
    for x, y in ((.065, .50), (.085, .85), (.935, .50), (.915, .85)):
        d.ellipse([x * w - 14, y * h - 14, x * w + 14, y * h + 14], fill=cinta_c, outline=filo, width=2)
        d.arc([x * w - 7, y * h - 7, x * w + 7, y * h + 7], 20, 320, fill=filo, width=2)

    def texto(caja, t, tam):
        for dx, col in ((4, NEGRO), (0, "#f4efe0")):
            centrado(d, (caja[0] * w + dx, caja[1] * h + dx, caja[2] * w + dx, caja[3] * h + dx), t, "Century751 SeBd BT Semi Bold.ttf", col, int(tam * h))

    texto((.11, .12, .89, .33), "Van Ness Ave., California", .17)
    texto((.09, .56, .375, .75), "& Market", .16)
    texto((.625, .56, .91, .75), "Streets", .16)
    texto((.40, .41, .60, .57), str(numero), .18)


def letrero_alto(d, w, h, numero):
    d.rectangle([0, 0, w, h], fill=GRANATE)
    d.rectangle([2, 3, w - 3, h - 4], outline=ORO, width=2)
    centrado(d, (10, 0, 150, h), str(numero), "timesbd.ttf", ORO, int(h * 0.7))
    centrado(d, (w - 150, 0, w - 10, h), str(numero), "timesbd.ttf", ORO, int(h * 0.7))
    centrado(d, (170, 0, w - 170, h), "MARKET ST. CHINATOWN, NOB HILL & VAN NESS AVE. VIA CALIFORNIA ST.", "timesbd.ttf", ORO, int(h * 0.66), 2)


def muni(d, w, h):
    d.rectangle([0, 0, w, h], fill=CREMA)
    d.rectangle([6, 6, w - 7, h - 7], outline=GRANATE, width=3)
    centrado(d, (20, 0, w - 20, h), "SAN FRANCISCO MUNICIPAL RAILWAY", "timesbd.ttf", GRANATE, int(h * 0.62), 4)


def gaitero(d, x, y, a):
    """Silueta del gaitero del anuncio (a = alto)."""
    k = a / 100
    p = lambda pts, c: d.polygon([(x + i * k, y + j * k) for i, j in pts], fill=c)
    p([(-10, 0), (8, 0), (10, 20), (-8, 22)], "#171310")                 # gorro de piel
    p([(-7, 21), (7, 20), (8, 30), (-6, 31)], "#c89a78")
    p([(-14, 31), (13, 30), (17, 56), (-16, 58)], "#1d2a2a")             # guerrera
    p([(-18, 58), (18, 56), (24, 76), (-22, 78)], "#8a2a26")             # falda
    p([(-12, 78), (-4, 78), (-6, 100), (-13, 100)], "#2a2320")
    p([(6, 77), (14, 76), (15, 100), (8, 100)], "#2a2320")
    d.ellipse([x + 4 * k, y + 36 * k, x + 30 * k, y + 56 * k], fill="#6d1f1d")    # fuelle
    for i, j in ((26, 4), (33, 12), (20, 2)):
        d.line([(x + 18 * k, y + 40 * k), (x + i * k, y + j * k)], fill="#2a1d12", width=max(2, int(3 * k)))


def dewars(d, w, h):
    d.rectangle([0, 0, w, h], fill="#ead9b0")
    d.rectangle([6, 6, w - 7, h - 7], outline="#3a2a18", width=4)
    gaitero(d, w * 0.11, h * 0.08, h * 0.84)
    centrado(d, (w * 0.22, h * 0.06, w, h * 0.62), "DEWAR'S", "timesbd.ttf", "#1c1710", int(h * 0.6), 6)
    centrado(d, (w * 0.22, h * 0.6, w, h * 0.95), "“White Label”", "timesbi.ttf", "#1c1710", int(h * 0.34))


def jack(d, w, h):
    d.rectangle([0, 0, w, h], fill="#0e0d0c")
    d.rectangle([8, 8, w - 9, h - 9], outline="#e8e4da", width=3)
    centrado(d, (0, h * 0.06, w, h * 0.58), "JACK DANIEL'S", "Clarendon BT Bold.ttf", "#f2eee4", int(h * 0.46), 3)
    centrado(d, (0, h * 0.6, w, h * 0.92), "long prized for its sippin' smoothness", "arialbd.ttf", "#f2eee4", int(h * 0.22))


def macys(d, w, h):
    d.rectangle([0, 0, w, h], fill="#efe6c8")
    d.rectangle([5, 5, w - 6, h - 6], outline="#1f4a32", width=5)
    centrado(d, (w * 0.14, 0, w * 0.86, h), "Macy's", "georgiaz.ttf", "#1f4a32", int(h * 0.8))
    rng = random.Random(57)
    for cx in (w * 0.07, w * 0.93):
        for _ in range(26):
            x, y, r = cx + rng.uniform(-40, 40), rng.uniform(18, h - 18), rng.uniform(9, 17)
            for k in range(6):
                a = k * math.pi / 3
                d.ellipse([x + r * .6 * math.cos(a) - r * .5, y + r * .6 * math.sin(a) - r * .5, x + r * .6 * math.cos(a) + r * .5, y + r * .6 * math.sin(a) + r * .5], fill="#e8b923")
            d.ellipse([x - r * .35, y - r * .35, x + r * .35, y + r * .35], fill="#8a5a14")


def powell_lado(d, w, h, ruta):
    d.rectangle([0, 0, w, h], fill=CREMA)
    d.rectangle([4, 4, w - 5, h - 5], outline=NEGRO, width=3)
    centrado(d, (10, 0, w - 10, h), ruta, "timesbd.ttf", NEGRO, int(h * 0.72), 3)


def tablilla(d, w, h, lineas):
    d.rectangle([0, 0, w, h], fill="#eeeeee")
    d.rectangle([0, 0, w, h * 0.34], fill="#e8b923")
    d.rectangle([0, h * 0.66, w, h], fill="#e8b923")
    ys = [0.02, 0.12, 0.22, 0.36, 0.45, 0.54, 0.69, 0.78, 0.87]
    for i, t in enumerate(lineas):
        tam = int(h * (0.075 if i not in (3, 4, 5) else 0.05))
        centrado(d, (6, h * ys[i], w - 6, h * (ys[i] + 0.1)), t, "arialbd.ttf", "#111111", tam)


def dash_powell(d, w, h, numero):
    d.rectangle([0, 0, w, h], fill=CREMA)
    d.rectangle([10, 10, w - 11, h - 11], outline="#2f5a33", width=6)
    centrado(d, (w * 0.3, h * 0.2, w * 0.7, h * 0.8), str(numero), "timesbd.ttf", "#2b2416", int(h * 0.5))


def cartelon(d, w, h, fondo, color, l1, l2):
    d.rectangle([0, 0, w, h], fill=fondo)
    centrado(d, (8, h * 0.04, w - 8, h * 0.66), l1, "arialbd.ttf", color, int(h * 0.52), 2)
    centrado(d, (8, h * 0.62, w - 8, h * 0.96), l2, "arialbd.ttf", color, int(h * 0.24))


def placa(d, w, h, texto, fondo, letra):
    d.rectangle([0, 0, w, h], fill=fondo)
    d.rectangle([3, 3, w - 4, h - 4], outline=letra, width=2)
    centrado(d, (0, 2, w, h * 0.3), "CALIFORNIA", "arialbd.ttf", letra, int(h * 0.2), 2)
    centrado(d, (0, h * 0.28, w, h * 0.96), texto, "arialbd.ttf", letra, int(h * 0.6), 3)


def atlas():
    TEX.mkdir(exist_ok=True)
    im = Image.new("RGB", (2048, 2048), GRANATE)
    cajas, filas = {}, []                                   # filas: [y, alto, x siguiente]

    def poner(nombre, w, h, pinta, *args):
        fila = next((f for f in filas if h <= f[1] <= h * 1.7 and f[2] + w <= 2048), None)
        if not fila:
            fila = [filas[-1][0] + filas[-1][1] + 6 if filas else 0, h, 0]
            filas.append(fila)
        x, y = fila[2], fila[0]
        assert y + h <= 2048, (nombre, y + h)
        sub = Image.new("RGB", (w, h))
        pinta(ImageDraw.Draw(sub), w, h, *args)
        im.paste(sub, (x, y))
        cajas[nombre] = [(x + 1) / 2048, (y + 1) / 2048, (x + w - 1) / 2048, (y + h - 1) / 2048]
        fila[2] = x + w + 6

    for n in (49, 57, 60):
        poner(f"frontis_{n}", 600, 254, frontis, n)
    for n in (49, 57, 60):
        poner(f"alto_{n}", 2048, 56, letrero_alto, n)
    poner("muni", 1600, 72, muni)
    poner("dewars", 900, 210, dewars)
    poner("jack", 900, 210, jack)
    poner("macys", 1024, 160, macys)
    poner("ruta_mason", 1400, 80, powell_lado, "POWELL & MASON Sts.")
    poner("ruta_hyde", 1400, 80, powell_lado, "POWELL & HYDE Sts.")
    poner("tab_mason", 200, 400, tablilla, ["POWELL", "AND", "MARKET", "FISHERMAN'S WHARF", "3 BLOCKS", "FROM TERMINAL", "BAY", "AND", "TAYLOR"])
    poner("tab_hyde", 200, 400, tablilla, ["POWELL", "AND", "MARKET", "FISHERMAN'S WHARF", "AQUATIC PARK", "TERMINAL", "HYDE", "AND", "BEACH"])
    poner("dash_11", 560, 260, dash_powell, 11)
    poner("dash_506", 560, 260, dash_powell, 506)
    poner("examiner", 900, 260, cartelon, "#232a3a", "#f4f2ec", "EXAMINER", "TODAY'S NEWS TODAY!")
    poner("yellow", 420, 150, cartelon, "#e3a81a", "#16130c", "Yellow Cab", "CO.")
    poner("piloto", 260, 90, cartelon, "#f0ead2", "#16130c", "YELLOW CAB", "")
    poner("piloto79", 260, 90, cartelon, "#eeece4", "#8c2432", "79", "")
    rng = random.Random(1980)
    letras = "ABCDEFGHJKLMNPRSTUVWXYZ"
    for i in range(10):
        t = f"{rng.randint(100, 999)} {''.join(rng.choice(letras) for _ in range(3))}"
        fondo, letra = ("#12284e", "#f0c231") if i < 8 else ("#0d0d0d", "#e3b52b")
        poner(f"placa_{i}", 200, 100, placa, t, fondo, letra)
    im.save(TEX / "vehiculos_letras.png")

    # madera barnizada: veta a lo largo de U
    g = np.random.default_rng(7)
    n = 512
    yy = np.arange(n)[:, None] / n
    xx = np.arange(n)[None, :] / n
    onda = 0.012 * np.sin(2 * math.pi * (xx * 2 + yy)) + 0.006 * np.sin(2 * math.pi * xx * 5)
    veta = sum(a * np.sin(2 * math.pi * f * (yy + onda) + g.uniform(0, 6)) for f, a in ((9, 0.5), (23, 0.3), (57, 0.2)))
    ruido = np.asarray(Image.fromarray((g.random((n, 16)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), float) / 255 - 0.5
    v = 0.78 + 0.13 * veta + 0.18 * ruido
    Image.fromarray((np.clip(v[..., None] * np.array([1.0, 0.93, 0.85]), 0, 1) * 255).astype(np.uint8)).save(TEX / "vehiculos_madera.png")
    (AQUI / "_trabajo" / "atlas.json").write_text(json.dumps(cajas), encoding="utf-8")
    return cajas


if __name__ == "__main__":
    atlas()
