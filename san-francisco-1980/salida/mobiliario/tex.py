"""Texturas propias: pintura gastada (color, normal, rugosidad) y atlas de letreros. Deja tex/atlas.json."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

AQUI = Path(__file__).parent
T = AQUI / "tex"
T.mkdir(exist_ok=True)
rng = np.random.default_rng(1980)


def ruido(n, s):
    a = gaussian_filter(rng.standard_normal((n, n)), s, mode="wrap")
    return (a - a.mean()) / a.std()


def guardar(a, nombre):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(T / (nombre + ".tmp.png"))
    (T / (nombre + ".tmp.png")).replace(T / (nombre + ".png"))


def pintura():
    n = 1024
    base = np.full((n, n), 232.0) + ruido(n, 40) * 7 + ruido(n, 6) * 4 + ruido(n, 1) * 3
    chorreo = gaussian_filter(rng.standard_normal((n, n)), (60, 2), mode="wrap")
    chorreo /= chorreo.std()
    base -= np.clip(chorreo - 0.8, 0, None) * 12
    c = np.stack([base, base, base * 0.985], -1)
    # desconchones y óxido
    d = ruido(n, 3) + ruido(n, 14) * 0.9
    salta = np.clip((d - 3.3) * 3, 0, 1)[..., None]
    c = c * (1 - salta) + np.array((150, 112, 86.0)) * salta
    halo = gaussian_filter(salta[..., 0], 5, mode="wrap")[..., None]
    c = c * (1 - np.clip(halo * 1.6, 0, .5) * (1 - salta)) + np.array((168, 128, 92.0)) * np.clip(halo * 1.6, 0, .5) * (1 - salta)
    guardar(c, "pintura")
    alt = ruido(n, 2) * 0.35 + ruido(n, 9) * 0.25 - salta[..., 0] * 2.0
    alt = gaussian_filter(alt, 0.8, mode="wrap")
    dx = (np.roll(alt, -1, 1) - np.roll(alt, 1, 1)) * 0.5
    dy = (np.roll(alt, -1, 0) - np.roll(alt, 1, 0)) * 0.5
    nx, ny = -dx * 0.9, dy * 0.9  # OpenGL
    l = np.sqrt(nx * nx + ny * ny + 1)
    guardar((np.stack([nx / l, ny / l, 1 / l], -1) * 0.5 + 0.5) * 255, "pintura_n")
    rug = 118 + ruido(n, 20) * 14 + ruido(n, 2) * 6 + salta[..., 0] * 90 + np.clip(chorreo, 0, None) * 10
    guardar(rug[::2, ::2], "pintura_r")


def escamas():
    """Escamas en teja para los dragones: color (casi blanco, con pátina en los bordes) y normal."""
    n, k = 512, 8
    paso = n / k
    y, x = np.mgrid[0:n, 0:n].astype(float)
    alt = np.zeros((n, n))
    hecho = np.zeros((n, n), bool)
    for fila in range(-1, 2 * k + 2):  # de arriba abajo: la fila de arriba tapa a la de abajo
        cy = fila * paso / 2
        for col in range(-1, k + 1):
            cx = (col + 0.5 * (fila % 2)) * paso
            r = np.hypot((x - cx) / (paso * 0.56), (y - cy) / (paso * 0.72))
            zona = (r < 1) & (~hecho) & (y >= cy - paso * 0.2)
            alt[zona] = (1 - r[zona] ** 3) * 0.6 + np.clip((y[zona] - cy) / paso, 0, 1) * 0.6
            hecho |= zona
    alt = gaussian_filter(alt, 1.2, mode="wrap")
    c = 150 + np.clip(alt, 0, 1) * 100 + ruido(n, 14) * 10 + ruido(n, 2) * 4
    guardar(np.stack([c, c * 0.985, c * 0.94], -1), "escamas")
    dx = (np.roll(alt, -1, 1) - np.roll(alt, 1, 1)) * 0.5
    dy = (np.roll(alt, -1, 0) - np.roll(alt, 1, 0)) * 0.5
    nx, ny = -dx * 9, dy * 9
    l = np.sqrt(nx * nx + ny * ny + 1)
    guardar((np.stack([nx / l, ny / l, 1 / l], -1) * 0.5 + 0.5) * 255, "escamas_n")


def fuente(tam, nombre="arialbd.ttf"):
    f = ImageFont.truetype("C:/Windows/Fonts/" + nombre, tam)
    if nombre.startswith("bahn"):
        f.set_variation_by_name("Bold Condensed")
    return f


class Atlas:
    W = 2048

    def __init__(self):
        self.img = Image.new("RGBA", (self.W, self.W), (128, 128, 128, 0))
        self.x = self.y = self.alto = 0
        self.uv = {}

    def pon(self, nombre, im):
        w, h = im.size
        if self.x + w + 8 > self.W:
            self.x, self.y, self.alto = 0, self.y + self.alto + 8, 0
        assert self.y + h <= self.W, "atlas lleno en " + nombre
        self.img.paste(im, (self.x, self.y))
        self.uv[nombre] = [(self.x + 1) / self.W, (self.y + 1) / self.W, (self.x + w - 1) / self.W, (self.y + h - 1) / self.W]
        self.x += w + 8
        self.alto = max(self.alto, h)


def texto(d, caja, s, color, nombre="arialbd.ttf", esp=0.0, tam=None):
    """Centra la línea en la caja (x0, y0, x1, y1), con espaciado, encogiendo si no cabe."""
    x0, y0, x1, y1 = caja
    tam = tam or int((y1 - y0) * 1.25)
    while True:
        f = fuente(tam, nombre)
        anchos = [d.textlength(c, font=f) for c in s]
        w = sum(anchos) + esp * tam * (len(s) - 1)
        b = d.textbbox((0, 0), s, font=f)
        if (w <= x1 - x0 and b[3] - b[1] <= y1 - y0) or tam < 8:
            break
        tam -= 2
    x = (x0 + x1 - w) / 2
    y = (y0 + y1) / 2 - (b[1] + b[3]) / 2
    for c, a in zip(s, anchos):
        d.text((x, y), c, font=f, fill=color)
        x += a + esp * tam


def envejecer(im, k=1.0):
    a = np.asarray(im.convert("RGBA")).astype(float)
    h, w = a.shape[:2]
    m = gaussian_filter(rng.standard_normal((h, w)), 9)
    m /= m.std()
    s = gaussian_filter(rng.standard_normal((h, w)), (20, 2))
    s /= s.std()
    suc = np.clip(m * 0.035 + np.clip(s - 1, 0, None) * 0.07, -0.02, 0.22) * k
    a[..., :3] *= (1 - suc)[..., None]
    pt = gaussian_filter((rng.random((h, w)) > 0.9985).astype(float), 1.0) * 5
    a[..., :3] = a[..., :3] * (1 - np.clip(pt, 0, .8)[..., None]) + np.array((105, 76, 58)) * np.clip(pt, 0, .8)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def chapa(w, h, fondo=(238, 237, 230), borde=(25, 25, 25), m=8, r=18, g=6):
    im = Image.new("RGBA", (w, h), fondo + (255,))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([m, m, w - m - 1, h - m - 1], r, outline=borde, width=g)
    return im, d


NEGRO = (22, 22, 22)


def atlas():
    A = Atlas()
    # placas de calle blancas
    for calle in ("TAYLOR", "MASON", "POWELL", "STOCKTON", "GRANT", "KEARNY", "CALIFORNIA"):
        im, d = chapa(512, 128, g=4, m=6, r=8)
        texto(d, (26, 28, 486, 102), calle, NEGRO, "bahnschrift.ttf", 0.14)
        for x in (14, 498):
            d.ellipse([x - 4, 60, x + 4, 68], fill=(90, 90, 88))
        A.pon("placa_" + calle, envejecer(im))
    for n in ("500", "600", "700", "800", "900", "1000", "1100"):
        for fl, s in (("d", n + " \u2192"), ("i", "\u2190 " + n)):
            im, d = chapa(160, 72, g=3, m=3, r=6)
            texto(d, (12, 12, 148, 60), s, NEGRO)
            A.pon(f"num_{n}{fl}", envejecer(im))
    im, d = chapa(384, 112, g=4, m=5, r=8)
    texto(d, (30, 14, 354, 98), "\u90fd\u677f\u8857", NEGRO, "msjhbd.ttc", 0.25)
    A.pon("placa_chino", envejecer(im))
    # sin giro a la izquierda (símbolo)
    im, d = chapa(320, 320)
    d.line([(198, 250), (198, 140), (130, 140)], fill=NEGRO, width=32, joint="curve")
    d.polygon([(72, 140), (134, 94), (134, 186)], fill=NEGRO)
    d.ellipse([40, 40, 280, 280], outline=(176, 30, 36), width=26)
    d.line([(76, 76), (244, 244)], fill=(176, 30, 36), width=26)
    A.pon("no_izq", envejecer(im))
    im, d = chapa(320, 384)
    for i, s in enumerate(("NO", "LEFT", "TURN")):
        texto(d, (34, 36 + i * 108, 286, 126 + i * 108), s, NEGRO, "bahnschrift.ttf", 0.06)
    A.pon("no_izq_texto", envejecer(im))
    im, d = chapa(320, 256)
    for i, s in enumerate(("CABLE", "CARS", "EXCEPTED")):
        texto(d, (28, 24 + i * 74, 292, 84 + i * 74), s, NEGRO, "bahnschrift.ttf", 0.04)
    A.pon("excepto", envejecer(im))
    # rombo de peatones: la chapa es el rombo (geometría), el dibujo llena el cuadrado
    im = Image.new("RGBA", (384, 384), (232, 178, 30, 255))
    d = ImageDraw.Draw(im)
    d.polygon([(192, 10), (374, 192), (192, 374), (10, 192)], outline=NEGRO, width=9)
    d.ellipse([178, 70, 214, 106], fill=NEGRO)
    for seg, g in ((((188, 114), (178, 196)), 40), (((178, 190), (216, 232), (222, 296)), 26), (((176, 190), (158, 240), (128, 290)), 26),
                   (((186, 128), (228, 164), (256, 172)), 18), (((184, 128), (146, 156), (134, 196)), 18)):
        d.line(seg, fill=NEGRO, width=g, joint="curve")
    A.pon("peaton", envejecer(im))
    im, d = chapa(256, 384)
    texto(d, (24, 24, 232, 80), "NO", (170, 28, 34), "bahnschrift.ttf")
    texto(d, (24, 86, 232, 142), "PARKING", (170, 28, 34), "bahnschrift.ttf")
    texto(d, (24, 154, 232, 204), "ANY TIME", (170, 28, 34), "bahnschrift.ttf")
    texto(d, (24, 224, 232, 268), "4 P.M. - 6 P.M.", NEGRO, "bahnschrift.ttf")
    texto(d, (24, 282, 232, 320), "TOW-AWAY ZONE", NEGRO, "bahnschrift.ttf")
    A.pon("no_aparcar", envejecer(im))
    im, d = chapa(256, 384, borde=(28, 96, 60))
    g = (28, 96, 60)
    texto(d, (24, 20, 232, 130), "2 HOUR", g, "bahnschrift.ttf")
    texto(d, (24, 138, 232, 200), "PARKING", g, "bahnschrift.ttf")
    texto(d, (24, 216, 232, 268), "8 AM TO 9 PM", g, "bahnschrift.ttf")
    texto(d, (24, 290, 232, 340), "MON THRU SAT", g, "bahnschrift.ttf")
    A.pon("dos_horas", envejecer(im))
    im, d = chapa(448, 256, borde=(150, 30, 30))
    texto(d, (30, 26, 418, 120), "PARK HERE", (150, 30, 30), "bahnschrift.ttf", 0.05)
    texto(d, (30, 140, 418, 226), "GARAGE \u2192", NEGRO, "bahnschrift.ttf", 0.05)
    A.pon("park_here", envejecer(im, 1.6))
    im, d = chapa(288, 192)
    for i, s in enumerate(("CABLE CAR", "STOP")):
        texto(d, (22, 24 + i * 76, 266, 90 + i * 76), s, NEGRO, "bahnschrift.ttf", 0.06)
    A.pon("parada", envejecer(im))
    # garita
    im, d = chapa(448, 320, fondo=(20, 20, 20), borde=(214, 205, 180), g=5, m=10, r=6)
    for i, s in enumerate(("CABLE CAR", "SIGNAL", "ONLY")):
        texto(d, (32, 30 + i * 90, 416, 102 + i * 90), s, (232, 228, 214), "bahnschrift.ttf", 0.08)
    A.pon("signal_only", envejecer(im, 0.7))
    # emblema enroscado (cinta en S doble con las puntas rizadas)
    im = Image.new("RGBA", (384, 256), (201, 187, 138, 0))
    d = ImageDraw.Draw(im)
    oro = (206, 192, 140, 255)
    oro = (198, 164, 84, 255)
    # cinta ancha que cruza arriba y cae en dos cabos rizados hacia fuera (diapositiva de los años 70)
    def curva(p0, p1, p2, p3, n=24):
        t = np.linspace(0, 1, n)[:, None]
        q = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * np.array(p1) + 3 * (1 - t) * t ** 2 * np.array(p2) + t ** 3 * np.array(p3)
        return [tuple(v) for v in q]
    cabo = (curva(np.array((192, 78)), (130, 62), (96, 66), (92, 92)) + curva(np.array((92, 92)), (90, 120), (132, 134), (112, 164))
            + curva(np.array((112, 164)), (96, 192), (40, 196), (36, 160)) + curva(np.array((36, 160)), (36, 138), (68, 136), (68, 158)))
    for pts in (cabo, [(384 - x, y) for x, y in cabo]):
        for k, (x, y) in enumerate(pts):
            r = 19 - 11 * k / len(pts)
            d.ellipse([x - r, y - r, x + r, y + r], fill=oro)
        d.line(pts, fill=(128, 94, 42, 255), width=4, joint="curve")
    A.pon("emblema", envejecer(im, 0.6))
    # semáforo peatonal
    for n, ls, col in (("walk", ("WALK",), (236, 240, 232)), ("dont_walk", ("DON'T", "WALK"), (255, 118, 30))):
        im = Image.new("RGBA", (192, 192), (14, 14, 13, 255))
        d = ImageDraw.Draw(im)
        for i, s in enumerate(("DON'T", "WALK")):
            activo = n == "dont_walk" or s == "WALK"
            texto(d, (14, 18 + i * 84, 178, 90 + i * 84), s, col if activo else (40, 38, 34), "bahnschrift.ttf", 0.05)
        A.pon(n, im)
    # esfera del parquímetro
    for n, roja in (("esfera", False), ("esfera_roja", True)):
        im = Image.new("RGBA", (192, 160), (196, 198, 192, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([10, 10, 182, 108], fill=(232, 230, 215), outline=(40, 40, 40), width=4)
        d.arc([30, 34, 162, 166], 215, 325, fill=NEGRO, width=3)
        for i, s in enumerate(("0", "15", "30", "45", "60")):
            a = math.radians(225 + i * 22.5)
            texto(d, (96 + 62 * math.cos(a) - 16, 100 + 62 * math.sin(a) - 4, 96 + 62 * math.cos(a) + 16, 100 + 62 * math.sin(a) + 16), s, NEGRO)
        d.line([(96, 100), (58, 56) if roja else (118, 46)], fill=(160, 30, 26), width=5)
        if roja:
            d.rectangle([54, 70, 138, 102], fill=(180, 34, 30))
            texto(d, (58, 74, 134, 98), "EXPIRED", (245, 240, 230))
        texto(d, (16, 116, 176, 134), "5\u00a2 10\u00a2 25\u00a2", NEGRO)
        texto(d, (16, 138, 176, 154), "1 HOUR LIMIT", NEGRO)
        A.pon(n, envejecer(im))
    # periódicos
    for n, cab, tit in (("chronicle", "San Francisco Chronicle", "BAY AREA"), ("examiner", "The Examiner", "CITY FINAL")):
        im = Image.new("RGBA", (256, 320), (214, 209, 194, 255))
        d = ImageDraw.Draw(im)
        texto(d, (10, 8, 246, 46), cab, NEGRO, "timesbd.ttf")
        d.line([(10, 52), (246, 52)], fill=NEGRO, width=3)
        texto(d, (10, 60, 246, 106), tit, NEGRO, "timesbd.ttf")
        d.rectangle([14, 116, 140, 216], fill=(110, 108, 100))
        for x0, x1, y0 in ((150, 244, 116), (14, 90, 226), (96, 172, 226), (178, 244, 226)):
            for y in range(y0, 310 if y0 > 200 else 216, 7):
                d.line([(x0, y), (x1 - int(rng.integers(0, 14)), y)], fill=(105, 102, 95), width=3)
        A.pon(n, im)
        im = Image.new("RGBA", (320, 80), (236, 234, 226, 255))
        d = ImageDraw.Draw(im)
        texto(d, (10, 12, 310, 68), cab, NEGRO, "timesbd.ttf")
        A.pon("cab_" + n, envejecer(im))
    im = Image.new("RGBA", (320, 192), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    b = (232, 232, 228, 255)
    texto(d, (20, 8, 300, 72), "U.S. MAIL", b, "arialbi.ttf")
    d.polygon([(60, 112), (150, 92), (268, 96), (232, 124), (180, 120), (130, 150), (96, 150), (128, 122)], fill=b)
    texto(d, (20, 152, 300, 186), "UNITED STATES POSTAL SERVICE", b, "bahnschrift.ttf")
    A.pon("usmail", envejecer(im, 0.5))
    im, d = chapa(256, 112, fondo=(150, 28, 24), borde=(228, 222, 205), g=4, m=5, r=6)
    texto(d, (14, 14, 242, 58), "FIRE ALARM", (236, 230, 212), "bahnschrift.ttf")
    texto(d, (14, 64, 242, 96), "PULL HOOK DOWN", (236, 230, 212), "bahnschrift.ttf")
    A.pon("alarma", envejecer(im))
    # pegatinas y papeles pegados, sin marcas
    for i, (f, c, s) in enumerate((((226, 214, 90), NEGRO, ("NO", "NUKES")), ((230, 228, 220), (150, 30, 30), ("LOST", "CAT")),
                                   ((60, 62, 66), (226, 224, 214), ("SAVE THE", "CABLE CARS")))):
        im = Image.new("RGBA", (128, 160), f + (255,))
        d = ImageDraw.Draw(im)
        for j, t in enumerate(s):
            texto(d, (8, 20 + j * 56, 120, 70 + j * 56), t, c, "bahnschrift.ttf")
        A.pon(f"pegatina{i}", envejecer(im, 3))
    # greca del farol de dragón (recortada, dorada) y panel de bambú
    im = Image.new("RGBA", (256, 160), (178, 140, 84, 0))
    d = ImageDraw.Draw(im)
    o = (186, 150, 92, 255)
    lineas = ([(0, 8), (256, 8)], [(8, 0), (8, 152)], [(248, 0), (248, 152)],
              [(8, 140), (44, 140), (44, 104), (26, 104), (26, 122)], [(44, 122), (62, 122), (62, 62), (30, 62), (30, 84), (46, 84)],
              [(62, 40), (96, 40), (96, 70), (80, 70), (80, 56)], [(96, 8), (96, 40)], [(96, 26), (160, 26)])
    for l in lineas:
        for p in (l, [(256 - x, y) for x, y in l]):
            d.line(p, fill=o, width=11)
    d.rectangle([113, 14, 143, 40], outline=o, width=9)
    A.pon("greca", im)
    im = Image.new("RGBA", (256, 160), (120, 36, 30, 255))
    d = ImageDraw.Draw(im)
    for i in range(70):
        x, y = rng.uniform(20, 236), rng.uniform(20, 140)
        a = rng.uniform(0, 6.28)
        L, w = rng.uniform(20, 38), rng.uniform(5, 8)
        u, v = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
        p = np.array((x, y))
        d.polygon([tuple(p - u * L), tuple(p + v * w), tuple(p + u * L), tuple(p - v * w)],
                  fill=(int(rng.integers(180, 214)), int(rng.integers(136, 165)), 62))
    d.rectangle([3, 3, 252, 156], outline=(206, 164, 76), width=8)
    A.pon("bambu", im)
    A.img.save(T / "atlas.tmp.png")
    (T / "atlas.tmp.png").replace(T / "atlas.png")
    (T / "atlas.json").write_text(json.dumps(A.uv), encoding="utf-8")
    print("atlas: alto usado", A.y + A.alto, "px,", len(A.uv), "recortes")


if __name__ == "__main__":
    pintura()
    escamas()
    atlas()
    base = {"color_vertice": True, "variacion": 0.12}
    p = dict(base, color="tex/pintura.png", normal="tex/pintura_n.png", rugosidad="tex/pintura_r.png")
    mats = {
        "mob_pintura": dict(p, tipo="opaco", metal=0.0),
        "mob_metal": dict(p, tipo="opaco", metal=0.55),
        "mob_oro": {"tipo": "opaco", "color": "tex/escamas.png", "normal": "tex/escamas_n.png", "rugosidad": 0.34, "metal": 0.8, "color_vertice": True},
        "mob_vidrio": {"tipo": "opaco", "color": "tex/pintura.png", "rugosidad": 0.12, "metal": 0.0, "color_vertice": True},
        "mob_luz": {"tipo": "emisivo", "color": "tex/pintura.png", "rugosidad": 0.2, "metal": 0.0, "intensidad": 2.2, "color_vertice": True},
        "mob_rotulo": {"tipo": "opaco", "color": "tex/atlas.png", "rugosidad": 0.45, "metal": 0.0, "color_vertice": True},
        "mob_rotulo_luz": {"tipo": "emisivo", "color": "tex/atlas.png", "rugosidad": 0.3, "metal": 0.0, "intensidad": 1.3, "color_vertice": True},
        "mob_calca": {"tipo": "recortado", "color": "tex/atlas.png", "rugosidad": 0.5, "metal": 0.0, "color_vertice": True},
    }
    (AQUI / "materiales.json").write_text(json.dumps(mats, indent=1), encoding="utf-8")
