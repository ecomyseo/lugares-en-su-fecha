"""Segundo atlas de letreros (tex/atlas2.png) y textura de hormigón con árido. Sin fotos. Deja tex/atlas2.json."""
import json
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

import tex
from tex import NEGRO, T, chapa, envejecer, guardar, ruido, texto

ROJO = (172, 30, 34)
F = "bahnschrift.ttf"


def lineas(d, filas, x0=22, x1=None, W=256):
    for s, y0, y1, col in filas:
        texto(d, (x0, y0, x1 or W - x0, y1), s, col, F)


def arido():
    """Hormigón de árido visto: grano, poros, chorretones y manchas."""
    n = 512
    base = 196 + ruido(n, 24) * 9 + ruido(n, 4) * 7 + ruido(n, .7) * 13
    c = np.stack([base, base * .992, base * .966], -1)
    for umbral, col in ((1.9, (108, 98, 86)), (1.7, (226, 220, 208)), (2.1, (150, 116, 92))):
        m = np.clip((ruido(n, 1.3) - umbral) * 2.5, 0, 1)[..., None]
        c = c * (1 - m) + np.array(col, float) * m
    poro = np.clip((ruido(n, .9) - 2.6) * 3, 0, 1)[..., None]
    c = c * (1 - poro * .55)
    chorreo = gaussian_filter(tex.rng.standard_normal((n, n)), (40, 2), mode="wrap")
    c -= np.clip(chorreo / chorreo.std() - .9, 0, None)[..., None] * 16
    guardar(c, "arido")


def atlas2():
    A = tex.Atlas()

    cola = []

    def pon(nombre, im, k=1.0):
        cola.append((nombre, envejecer(im, k)))

    # ONE WAY: flecha blanca sobre negro con las letras en negro dentro
    im = Image.new("RGBA", (600, 200), (18, 18, 18, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([7, 7, 592, 192], outline=(235, 235, 228), width=7)
    d.polygon([(28, 100), (150, 30), (150, 55), (566, 55), (566, 145), (150, 145), (150, 170)], fill=(236, 234, 226))
    texto(d, (160, 62, 556, 138), "ONE WAY", NEGRO, F, .06)
    pon("one_way_i", im)
    im2 = Image.new("RGBA", (600, 200), (18, 18, 18, 255))
    d = ImageDraw.Draw(im2)
    d.rectangle([7, 7, 592, 192], outline=(235, 235, 228), width=7)
    d.polygon([(572, 100), (450, 30), (450, 55), (34, 55), (34, 145), (450, 145), (450, 170)], fill=(236, 234, 226))
    texto(d, (44, 62, 440, 138), "ONE WAY", NEGRO, F, .06)
    pon("one_way_d", im2)
    # TOW-AWAY / NO STOPPING / 4 TO 6 P.M. (Tim Welsh, 1983)
    im, d = chapa(360, 520, borde=ROJO, g=7, m=7, r=16)
    d.rectangle([12, 12, 347, 92], fill=ROJO)
    texto(d, (24, 24, 336, 82), "TOW-AWAY", (244, 240, 232), F, .04)
    d.rectangle([20, 104, 128, 208], fill=ROJO)
    texto(d, (28, 118, 120, 196), "NO", (244, 240, 232), F)
    texto(d, (138, 120, 342, 192), "STOPPING", ROJO, F)
    texto(d, (30, 270, 330, 390), "4 TO 6 P.M.", ROJO, F, .03)
    for i, s in enumerate(("EXCEPT SAT. & SUN.", "FOR TOWED CARS", "PHONE 553-1235")):
        texto(d, (50, 420 + i * 28, 310, 442 + i * 28), s, ROJO, F)
    pon("tow46", im)
    # TOW-AWAY NO PARKING … P.M. (dos placas solapadas, HAER 1981)
    im, d = chapa(300, 480, borde=ROJO)
    lineas(d, (("TOW-AWAY", 24, 92, ROJO), ("NO", 104, 190, ROJO), ("PARKING", 200, 270, ROJO), ("4 P.M. TO 6 P.M.", 300, 360, NEGRO),
               ("COMMERCIAL", 384, 420, NEGRO), ("STREET", 424, 458, NEGRO)), W=300)
    pon("tow_pm", im)
    im, d = chapa(360, 420, borde=(30, 30, 30), g=9, m=10)
    lineas(d, (("PREVENT", 30, 96, NEGRO), ("RUNAWAYS", 104, 172, NEGRO), ("CURB WHEELS", 200, 252, NEGRO), ("PARK IN GEAR", 270, 322, NEGRO),
               ("SET BRAKE", 340, 392, NEGRO)), x0=30, W=360)
    pon("runaways", im, 1.4)
    # señal de estacionamiento de dos paneles (Kearny, 1979)
    im, d = chapa(240, 520, borde=ROJO)
    d.rectangle([14, 14, 225, 250], fill=ROJO)
    lineas(d, (("NO", 30, 130, (244, 240, 232)), ("PARKING", 140, 200, (244, 240, 232))), W=240)
    lineas(d, (("TOW-AWAY", 270, 320, ROJO), ("7 TO 9 A.M.", 340, 390, NEGRO), ("4 TO 6 P.M.", 400, 450, NEGRO), ("EXCEPT SUN.", 470, 498, NEGRO)), W=240)
    pon("aparcar_dos", im)
    im, d = chapa(256, 384, borde=ROJO)
    lineas(d, (("NO", 24, 110, ROJO), ("PARKING", 120, 180, ROJO), ("ANY", 200, 270, ROJO), ("TIME", 280, 350, ROJO)))
    pon("aparcar_rojo", im)
    im, d = chapa(320, 320)
    d.line([(200, 260), (200, 130), (132, 130)], fill=ROJO, width=34, joint="curve")
    d.polygon([(70, 130), (136, 80), (136, 180)], fill=ROJO)
    texto(d, (40, 264, 280, 302), "ONLY", ROJO, F)
    pon("giro", im)
    im = Image.new("RGBA", (384, 440), (234, 232, 222, 255))
    d = ImageDraw.Draw(im)
    azul = (24, 44, 108)
    d.polygon([(100, 108), (284, 108), (372, 224), (284, 340), (100, 340), (12, 224)], fill=azul)
    texto(d, (20, 22, 364, 96), "PLEASE", azul, F, .04)
    texto(d, (100, 138, 284, 206), "NO", (240, 238, 230), F, .05)
    texto(d, (40, 222, 344, 300), "LITTER", (240, 238, 230), F, .04)
    pon("litter", im, 1.3)
    for n, s in (("chino_cal", "加利福尼亞街"), ("chino_gr", "都板街")):
        im, d = chapa(448, 104, fondo=(196, 198, 192), g=3, m=4, r=6)
        texto(d, (20, 14, 428, 90), s, NEGRO, "msjhbd.ttc", .12)
        pon(n, im)
    for n, s in (("n700", "← 700"), ("n600", "← 600"), ("n500", "500 →")):
        im, d = chapa(192, 80, g=3, m=3, r=6)
        texto(d, (14, 14, 178, 66), s, NEGRO)
        pon(n, im)
    for n in ("CALIFORNIA", "GRANT", "KEARNY", "MASON"):
        im, d = chapa(768 if n == "CALIFORNIA" else 576, 172, g=7, m=8, r=10)
        texto(d, (34, 34, im.width - 34, 138), n, NEGRO, F, .12)
        for x in (20, im.width - 20):
            d.ellipse([x - 5, 81, x + 5, 91], fill=(92, 90, 84))
        pon("g_" + n, im)
    # garita
    im = Image.new("RGBA", (200, 400), (214, 160, 22, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 191, 391], outline=NEGRO, width=6)
    for i, s in enumerate(("SIGNALS", "GOVERN", "CABLE CARS", "ONLY")):
        texto(d, (18, 36 + i * 90, 182, 92 + i * 90), s, NEGRO, F)
    pon("govern", im)
    im = Image.new("RGBA", (160, 120), (0, 0, 0, 0))
    texto(ImageDraw.Draw(im), (8, 8, 152, 112), "52", (232, 228, 208, 255), "arialbd.ttf")
    pon("num52", im, .5)
    im = Image.new("RGBA", (320, 140), (224, 220, 204, 255))
    d = ImageDraw.Draw(im)
    lineas(d, (("NO INFORMATION GIVEN HERE", 14, 48, NEGRO), ("PASSENGERS PLEASE WAIT", 56, 90, NEGRO), ("ON SIDEWALK", 98, 128, NEGRO)), x0=14, W=320)
    pon("cartel_garita", im, 2)
    # cabinas
    for n, fondo, col in (("telefono", (238, 236, 226), (26, 52, 116)), ("telefono_rojo", (120, 26, 22), (238, 214, 140))):
        im = Image.new("RGBA", (384, 96), fondo + (255,))
        texto(ImageDraw.Draw(im), (24, 16, 360, 80), "TELEPHONE" if n == "telefono" else "電 話  PHONE", col,
              F if n == "telefono" else "msjhbd.ttc", .1)
        pon(n, im)
    im = Image.new("RGBA", (192, 256), (32, 34, 34, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, 172, 70], fill=(226, 224, 214))
    texto(d, (26, 26, 166, 64), "10¢", NEGRO, F)
    for i in range(4):
        for j in range(3):
            d.ellipse([46 + j * 36, 96 + i * 34, 70 + j * 36, 120 + i * 34], fill=(188, 190, 186))
    d.rectangle([60, 232, 132, 250], fill=(8, 8, 8))
    pon("aparato", im)
    # caballete y expositor (fotos de los comercios de la esquina, sin marcas)
    im = Image.new("RGBA", (320, 560), (232, 228, 214, 255))
    d = ImageDraw.Draw(im)
    texto(d, (16, 14, 304, 74), "CHINATOWN", (150, 30, 26), F)
    texto(d, (16, 84, 304, 128), "唐 人 街", NEGRO, "msjhbd.ttc")
    r = np.random.default_rng(7)
    for fila in range(2):
        for k in range(2):
            x, y = 24 + k * 142, 148 + fila * 150
            d.rectangle([x, y, x + 130, y + 134], fill=tuple(int(v) for v in r.integers(70, 170, 3)))
            for _ in range(28):
                cx, cy, q = r.uniform(x + 12, x + 118), r.uniform(y + 12, y + 122), r.uniform(4, 14)
                d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=tuple(int(v) for v in r.integers(40, 225, 3)))
    texto(d, (16, 456, 304, 500), "TOURS · MAPS", NEGRO, F)
    texto(d, (16, 508, 304, 544), "FILM · POSTCARDS", (150, 30, 26), F)
    pon("caballete", im, 2)
    im = Image.new("RGBA", (192, 256), (214, 178, 28, 255))
    d = ImageDraw.Draw(im)
    texto(d, (12, 14, 180, 58), "THE CITY", NEGRO, "timesbd.ttf")
    d.rectangle([20, 72, 172, 214], fill=(214, 209, 194))
    for y in range(84, 208, 8):
        d.line([(28, y), (164 - int(r.integers(0, 30)), y)], fill=(96, 94, 88), width=3)
    pon("diario_amarillo", im)
    # pegatinas y carteles rasgados para postes y armarios
    for i, (f, c, s) in enumerate((((236, 232, 220), NEGRO, ("ROOMS", "FOR RENT")), ((232, 140, 40), NEGRO, ("DANCE", "SAT 9 PM")),
                                   ((200, 210, 228), (30, 40, 110), ("VOTE", "NOV. 4")), ((228, 226, 214), (150, 26, 26), ("POST NO", "BILLS")))):
        im = Image.new("RGBA", (160, 200), f + (255,))
        d = ImageDraw.Draw(im)
        for j, t in enumerate(s):
            texto(d, (12, 30 + j * 62, 148, 84 + j * 62), t, c, F)
        for y in range(160, 188, 9):
            d.line([(20, y), (140 - int(r.integers(0, 40)), y)], fill=c, width=3)
        a = np.asarray(envejecer(im, 3)).copy()
        borde = gaussian_filter(r.standard_normal((200, 160)), 3)
        yy, xx = np.mgrid[0:200, 0:160]
        dist = np.minimum(np.minimum(xx, 159 - xx), np.minimum(yy, 199 - yy))
        a[..., 3] = np.where(dist + borde * 40 < 3, 0, 255)      # esquinas rotas
        cola.append((f"papel{i}", Image.fromarray(a)))
    for nombre, im in sorted(cola, key=lambda c: -c[1].height):  # por alturas: aprovecha las filas
        A.pon(nombre, im)
    A.img.save(T / "atlas2.tmp.png")
    (T / "atlas2.tmp.png").replace(T / "atlas2.png")
    (T / "atlas2.json").write_text(json.dumps(A.uv), encoding="utf-8")
    print("atlas2: alto usado", A.y + A.alto, "px,", len(A.uv), "recortes")


def materiales():
    f = tex.AQUI / "materiales.json"
    m = json.loads(f.read_text(encoding="utf-8"))
    base = {"color_vertice": True, "metal": 0.0}
    m["mob_hormigon"] = dict(base, tipo="opaco", color="tex/arido.png", normal="tex/pintura_n.png", rugosidad=0.9, variacion=0.14)
    m["mob_rotulo2"] = dict(base, tipo="opaco", color="tex/atlas2.png", rugosidad=0.45)
    m["mob_calca2"] = dict(base, tipo="recortado", color="tex/atlas2.png", rugosidad=0.55)
    f.write_text(json.dumps(m, indent=1), encoding="utf-8")


if __name__ == "__main__":
    arido()
    atlas2()
    materiales()
