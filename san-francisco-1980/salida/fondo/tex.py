"""Texturas propias de la pieza «fondo» (dibujadas en código) y su materiales.json.

Fachadas repetibles (4 vanos x 4 plantas), atlas de huecos para los edificios cercanos, rótulos de las dos torres,
reja de escaleras de incendios, suelo pintado desde los ejes de calle y la bahía.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
rng = np.random.default_rng(1980)


def ruido(w, h, escala, fuerza):
    a = rng.random((max(1, h // escala), max(1, w // escala)))
    im = Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return (np.asarray(im, np.float32) / 255 - .5) * fuerza


def guarda(nombre, a):
    if isinstance(a, np.ndarray):
        a = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    a.save(TEX / f"{nombre}.tmp.png")
    (TEX / f"{nombre}.tmp.png").replace(TEX / f"{nombre}.png")


def ensuciar(im, f=14):
    a = np.asarray(im, np.float32)
    w, h = im.size
    a += (ruido(w, h, 2, f) + ruido(w, h, 32, f * 1.3))[..., None]
    return a


# ---------------------------------------------------------------- muros
def muro():
    a = np.full((512, 512, 3), 232.0)
    a += (ruido(512, 512, 2, 16) + ruido(512, 512, 16, 14) + ruido(512, 512, 128, 18))[..., None]
    # churretes verticales
    c = Image.fromarray((rng.random((8, 128)) * 255).astype(np.uint8)).resize((512, 512), Image.BICUBIC)
    a += ((np.asarray(c, np.float32) / 255 - .5) * 14)[..., None]
    guarda("muro", a)


def ladrillo():
    im = Image.new("RGB", (512, 512), (188, 178, 168))
    d = ImageDraw.Draw(im)
    hil = 512 / 24
    for f in range(24):
        x = -(f % 2) * 21
        while x < 512:
            v = int(rng.integers(-16, 17))
            d.rectangle([x + 1, f * hil + 1, x + 40, (f + 1) * hil - 2], fill=(214 + v, 198 + v, 186 + v))
            x += 42.67
    guarda("ladrillo", ensuciar(im, 14))


# ---------------------------------------------------------------- fachadas repetibles
def fachada(nombre, muro_rgb, vano, tipo):
    """Teja de 4 vanos x 4 plantas a 1024 px. `vano` = (ancho, alto) del hueco en fracción de la celda."""
    W = 1024
    c = W // 4
    im = Image.new("RGB", (W, W), muro_rgb)
    ru = Image.new("L", (W, W), 225)
    d, r = ImageDraw.Draw(im), ImageDraw.Draw(ru)
    aw, ah = int(c * vano[0]), int(c * vano[1])
    for j in range(4):
        y0 = j * c + (c - ah) // 2
        if tipo == "banda":
            d.rectangle([0, y0 + ah, W, y0 + ah + 6], fill=tuple(int(v * .62) for v in muro_rgb))
        for i in range(4):
            x0 = i * c + (c - aw) // 2
            v = int(rng.integers(-12, 13))
            vidrio = (52 + v, 62 + v, 72 + v)
            if tipo == "oscuro":
                vidrio = (34 + v // 2, 40 + v // 2, 46 + v // 2)
            d.rectangle([x0, y0, x0 + aw, y0 + ah], fill=vidrio)
            r.rectangle([x0, y0, x0 + aw, y0 + ah], fill=18)
            # cortina o persiana a media altura en unos cuantos
            if rng.random() < (.55 if tipo == "res" else .35):
                alto = int(ah * rng.uniform(.18, .6))
                tono = [(196, 190, 172), (168, 160, 146), (214, 208, 196), (140, 128, 110)][int(rng.integers(4))]
                if tipo == "oscuro":
                    tono = tuple(int(t * .45) for t in tono)
                d.rectangle([x0 + 3, y0 + 3, x0 + aw - 3, y0 + alto], fill=tono)
                r.rectangle([x0 + 3, y0 + 3, x0 + aw - 3, y0 + alto], fill=70)
            if tipo in ("res", "ofi"):
                # sombra del hueco hundido, marco claro, travesaño, alféizar y suciedad debajo
                d.rectangle([x0, y0, x0 + aw, y0 + 9], fill=(30, 32, 36))
                d.rectangle([x0, y0, x0 + 7, y0 + ah], fill=(44, 46, 50))
                marco = (222, 218, 206) if tipo == "res" else (96, 90, 80)
                for caja in ([x0 + 7, y0 + 9, x0 + aw - 2, y0 + 14], [x0 + 7, y0 + ah - 6, x0 + aw - 2, y0 + ah],
                             [x0 + 7, y0 + 9, x0 + 12, y0 + ah], [x0 + aw - 7, y0 + 9, x0 + aw - 2, y0 + ah],
                             [x0 + 7, y0 + ah // 2 - 3, x0 + aw - 2, y0 + ah // 2 + 3]):
                    d.rectangle(caja, fill=marco)
                    r.rectangle(caja, fill=170)
                d.rectangle([x0 - 8, y0 + ah + 1, x0 + aw + 8, y0 + ah + 11], fill=tuple(min(255, int(v * 1.12)) for v in muro_rgb))
                d.rectangle([x0 - 8, y0 + ah + 12, x0 + aw + 8, y0 + ah + 16], fill=tuple(int(v * .6) for v in muro_rgb))
                d.rectangle([x0 - 6, y0 - 14, x0 + aw + 6, y0 - 4], fill=tuple(min(255, int(v * 1.07)) for v in muro_rgb))
            else:
                d.line([x0 + aw // 2, y0, x0 + aw // 2, y0 + ah], fill=(120, 124, 126), width=3)
                d.rectangle([x0, y0, x0 + aw, y0 + ah], outline=(110, 112, 114), width=3)
        if tipo in ("res", "ofi"):
            d.line([0, j * c + 2, W, j * c + 2], fill=tuple(int(v * .82) for v in muro_rgb), width=4)
    a = ensuciar(im, 9)
    guarda(f"f_{nombre}", Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS))
    guarda(f"f_{nombre}_r", ru.resize((512, 512), Image.LANCZOS))


# ---------------------------------------------------------------- atlas de huecos cercanos: 8 columnas x 4 filas de 128 x 256
def huecos():
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (210, 205, 195))
    ru = Image.new("L", (W, H), 200)
    d, r = ImageDraw.Draw(im), ImageDraw.Draw(ru)

    def vidrio(x0, y0, x1, y1):
        for y in range(y0, y1):
            k = (y - y0) / max(1, y1 - y0)
            d.line([x0, y, x1 - 1, y], fill=(int(60 - 30 * k), int(70 - 32 * k), int(82 - 36 * k)))
        r.rectangle([x0, y0, x1 - 1, y1 - 1], fill=15)

    def pinta(caja, col, rg=150):
        d.rectangle(caja, fill=col)
        r.rectangle(caja, fill=rg)

    marcos = [(226, 222, 210), (226, 222, 210), (214, 206, 182), (74, 62, 50), (226, 222, 210), (92, 104, 90), (226, 222, 210), (120, 60, 48)]
    for fila in range(2):                                  # ventanas de guillotina
        for i in range(8):
            x, y = i * 128, fila * 256
            m = marcos[i]
            pinta([x, y, x + 127, y + 255], m)
            vidrio(x + 11, y + 12, x + 117, y + 244)
            modo = (i + fila * 3) % 5
            tono = [(206, 198, 178), (176, 166, 148), (222, 218, 208), (150, 70, 58), (190, 180, 150)][(i * 3 + fila) % 5]
            if modo == 0:                                  # estor a media altura
                pinta([x + 11, y + 12, x + 117, y + 80 + 9 * i], tono, 90)
            elif modo == 1:                                # visillos recogidos
                d.polygon([(x + 11, y + 12), (x + 54, y + 12), (x + 20, y + 244), (x + 11, y + 244)], fill=tono)
                d.polygon([(x + 117, y + 12), (x + 76, y + 12), (x + 108, y + 244), (x + 117, y + 244)], fill=tono)
            elif modo == 2:                                # persiana de lamas
                for k in range(y + 14, y + 130 + 12 * (i % 4), 9):
                    pinta([x + 11, k, x + 117, k + 5], (188, 184, 170), 110)
            elif modo == 3:
                pinta([x + 14, y + 130, x + 114, y + 244], (112, 106, 98), 80)
            pinta([x + 11, y + 122, x + 117, y + 134], m)
            pinta([x + 62, y + 134, x + 66, y + 244], m)
            d.line([x + 11, y + 135, x + 117, y + 135], fill=(20, 20, 22), width=3)
            d.rectangle([x + 11, y + 12, x + 117, y + 17], fill=(22, 22, 24))
    for i in range(4):                                     # escaparates 256 x 256
        x, y = i * 256, 512
        m = [(70, 46, 36), (48, 60, 52), (110, 36, 30), (60, 60, 64)][i]
        pinta([x, y, x + 255, y + 255], m)
        vidrio(x + 10, y + 46, x + 166, y + 208)
        vidrio(x + 180, y + 46, x + 244, y + 244)          # puerta
        vidrio(x + 10, y + 12, x + 244, y + 36)
        pinta([x + 180, y + 140, x + 244, y + 148], m)
        pinta([x + 188, y + 150, x + 194, y + 168], (200, 170, 90), 60)
        for k in range(14):                                # género en el escaparate
            cx, cy = x + 18 + int(rng.integers(140)), y + 150 + int(rng.integers(40))
            col = tuple(int(v) for v in rng.integers(50, 190, 3))
            pinta([cx, cy, cx + int(rng.integers(8, 22)), y + 206], col, 120)
        pinta([x + 10, y + 214, x + 166, y + 250], tuple(int(v * 1.25) for v in m))
    for i in range(4):                                     # portales y garajes 256 x 256
        x, y = i * 256, 768
        pinta([x, y, x + 255, y + 255], (206, 200, 188), 210)
        if i < 2:                                          # portal con montante
            m = [(78, 50, 34), (44, 48, 52)][i]
            pinta([x + 40, y + 8, x + 216, y + 255], (60, 52, 44))
            vidrio(x + 50, y + 16, x + 206, y + 52)
            for k in (x + 50, x + 130):
                pinta([k, y + 60, k + 76, y + 252], m, 110)
                vidrio(k + 14, y + 76, k + 62, y + 168)
                pinta([k + 14, y + 184, k + 62, y + 236], tuple(int(v * .8) for v in m))
                pinta([k + 66 if k < x + 100 else k + 4, y + 172, k + 72 if k < x + 100 else k + 10, y + 184], (196, 166, 88), 50)
        elif i == 2:                                       # persiana de garaje de madera
            for k in range(0, 8):
                pinta([x + 8, y + 24 + k * 29, x + 247, y + 24 + k * 29 + 26], (118, 104, 86), 170)
        else:                                              # ventana baja con rejas
            vidrio(x + 40, y + 50, x + 216, y + 190)
            for k in range(x + 48, x + 216, 16):
                pinta([k, y + 50, k + 3, y + 190], (26, 26, 28), 140)
    a = np.asarray(im, np.float32) + (ruido(W, H, 2, 10) + ruido(W, H, 64, 12))[..., None]
    guarda("huecos", a)
    guarda("huecos_r", ru)


def reja():
    im = Image.new("RGBA", (256, 128), (40, 38, 36, 0))
    d = ImageDraw.Draw(im)
    col = (38, 36, 34, 255)
    d.rectangle([0, 0, 255, 9], fill=col)
    d.rectangle([0, 118, 255, 127], fill=col)
    for x in range(0, 256, 26):
        d.rectangle([x, 0, x + 5, 127], fill=col)
    guarda("reja", im)


def rotulos():
    """RO-104 «MUTUAL BENEFIT LIFE» (letras oscuras sobre remate claro) y RO-103 «GW» (blanco sobre muro oscuro)."""
    im = Image.new("RGB", (1024, 512), (208, 204, 196))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("C:/Windows/Fonts/timesbd.ttf", 92)
    texto = "MUTUAL BENEFIT LIFE"
    anchos = [d.textlength(ch, font=f) for ch in texto]
    k = 990 / (sum(anchos) + 6 * (len(texto) - 1))
    f = ImageFont.truetype("C:/Windows/Fonts/timesbd.ttf", int(92 * min(1, k)))
    x = 512 - (sum(d.textlength(ch, font=f) for ch in texto) + 6 * (len(texto) - 1)) / 2
    for ch in texto:
        d.text((x, 70), ch, font=f, fill=(44, 40, 36))
        x += d.textlength(ch, font=f) + 6
    d.rectangle([0, 256, 1023, 511], fill=(30, 36, 52))
    # monograma GW de trazo grueso y redondeado
    blanco = (236, 236, 232)
    d.arc([262, 282, 462, 488], 40, 320, fill=blanco, width=40)
    d.line([362, 392, 462, 392], fill=blanco, width=36)
    d.line([442, 392, 442, 470], fill=blanco, width=36)
    d.line([502, 296, 560, 470, 622, 330, 684, 470, 742, 296], fill=blanco, width=38, joint="curve")
    guarda("rotulos", im)


def agua():
    a = np.zeros((512, 512, 3), np.float32)
    a[:] = (78, 96, 108)
    a += (ruido(512, 512, 4, 10) + ruido(512, 512, 64, 14))[..., None]
    guarda("agua", a)
    gx = ruido(512, 512, 8, 1.0)
    n = np.dstack([128 + gx * 40, 128 + np.roll(gx, 37, 0) * 40, np.full((512, 512), 253.0)])
    guarda("agua_n", n)


def materiales():
    def op(color, rug, **k):
        return {"tipo": "opaco", "color": f"tex/{color}.png", "rugosidad": rug, "metal": 0.0, "color_vertice": True, **k}

    def ve(n):
        return {"tipo": "ventana", "color": f"tex/f_{n}.png", "rugosidad": f"tex/f_{n}_r.png", "metal": 0.0}

    m = {
        "fondo_muro": op("muro", .88), "fondo_ladrillo": op("ladrillo", .86),
        "fondo_res": op("f_res", "tex/f_res_r.png"), "fondo_ofi": op("f_ofi", "tex/f_ofi_r.png"),
        "fondo_banda": ve("banda"), "fondo_blanco": ve("blanco"), "fondo_oscuro": ve("oscuro"),
        "fondo_huecos": op("huecos", "tex/huecos_r.png"),
        "fondo_reja": {"tipo": "recortado", "color": "tex/reja.png", "rugosidad": .5, "metal": 0.0, "corte": .5},
        "fondo_rotulo": {"tipo": "opaco", "color": "tex/rotulos.png", "rugosidad": .5},
        "fondo_suelo": op("suelo_cerca", .9), "fondo_suelo_lejos": op("suelo_lejos", .92),
        "fondo_agua": op("agua", .22, normal="tex/agua_n.png"),
    }
    (AQUI / "materiales.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


def todo():
    muro()
    ladrillo()
    fachada("res", (226, 222, 214), (.40, .62), "res")
    fachada("ofi", (222, 216, 204), (.52, .66), "ofi")
    fachada("banda", (206, 204, 196), (.90, .52), "banda")
    fachada("blanco", (228, 228, 224), (.62, .64), "blanco")
    fachada("oscuro", (50, 56, 72), (.84, .72), "oscuro")
    huecos()
    reja()
    rotulos()
    agua()
    materiales()
