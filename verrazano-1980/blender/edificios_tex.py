"""Atlas de la pieza Edificios, dibujados por código (Python del sistema).

    python blender/edificios_tex.py  -> salida/edificios/tex/{ladrillo,exterior,piezas,rejas,lejos}.png (+ normales)

ladrillo: 8 franjas de 2 m que repiten a lo ancho (16 m). exterior: 16 franjas de 2 m. lejos: 16 franjas de una planta.
piezas: celdas sueltas (ver PIEZAS en edificios.py). rejas: hierro recortado.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX = Path("D:/dev/verrazano-1980/salida/edificios/tex")
TEX.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(1980)
W = 2048


def ruido(h, w, escala, amp):
    """Ruido suave que repite a lo ancho y a lo alto."""
    n = rng.standard_normal((max(2, h // escala), max(2, w // escala))).astype(np.float32)
    im = Image.fromarray(n, "F")
    g = Image.new("F", (im.width * 3, im.height * 3))
    for i in range(3):
        for j in range(3):
            g.paste(im, (i * im.width, j * im.height))
    g = g.resize((w * 3, h * 3), Image.BICUBIC).crop((w, h, 2 * w, 2 * h))
    return np.asarray(g) * amp


def fondo(h, w, color, m=8.0, grano=5.0):
    a = np.zeros((h, w, 3), np.float32) + np.array(color, np.float32)
    a += (ruido(h, w, 64, m) + ruido(h, w, 3, grano))[..., None]
    return a


def normal(alt, fuerza):
    dx = (np.roll(alt, -1, 1) - np.roll(alt, 1, 1)) * fuerza
    dy = (np.roll(alt, 1, 0) - np.roll(alt, -1, 0)) * fuerza
    n = np.dstack([-dx, -dy, np.ones_like(alt)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)


PBR = Path("D:/dev/verrazano-1980_dl/pbr")
_cache = {}


def foto(ident):
    """[color RGB, normal OpenGL, rugosidad] de una textura fotográfica."""
    if ident not in _cache:
        col = np.asarray(Image.open(PBR / ident / "color.jpg").convert("RGB"), np.float32)
        nor = np.asarray(Image.open(PBR / ident / "normal.jpg").convert("RGB"), np.float32).copy()
        nor[..., 1] = 255 - nor[..., 1]                      # DirectX -> OpenGL
        rug = np.asarray(Image.open(PBR / ident / "rugosidad.jpg").convert("L"), np.float32)
        if ident.startswith("red_slate"):                    # fuera el remate blanco de arriba
            for m in (col, nor, rug):
                m[:len(m) // 8] = m[len(m) // 4:len(m) // 4 + len(m) // 8]
        _cache[ident] = [col, nor, rug]
    return _cache[ident]


def escala(a, w, h):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32)


def teje(a, w, h, dx=0, dy=0):
    rep = (h // a.shape[0] + 2, w // a.shape[1] + 2) + (1,) * (a.ndim - 2)
    return np.tile(a, rep)[dy % a.shape[0]:, dx % a.shape[1]:][:h, :w].copy()


def tono(a, objetivo, contraste=1.0):
    """Lleva el color medio al objetivo conservando el detalle de la foto."""
    m = a.reshape(-1, 3).mean(0)
    return (a - m) * contraste * np.clip(np.array(objetivo) / m, 0.5, 1.6) + np.array(objetivo)


def gris(a, objetivo, contraste=1.0):
    g = a.mean(2)
    return np.array(objetivo, np.float32) * (1 + (g / g.mean() - 1) * contraste)[..., None]


HILADAS = {"factory_brick": 16}          # contadas a mano: el espectro da el tercer armónico (48) y los ladrillos salían el triple de grandes


def hiladas_de(col, ident=""):
    """Número de hiladas de una foto de ladrillo y fila de la primera junta."""
    g = col.mean(2)
    perfil = g.mean(1) - g.mean()
    f = np.fft.rfft(perfil)
    k0 = HILADAS.get(ident) or 8 + int(np.argmax(np.abs(f[8:70])))
    alto = len(perfil) / k0
    # la junta: la fase en la que las filas se parecen más entre sí a lo ancho
    var = g.std(1)
    fase = min(range(int(alto)), key=lambda d: var[(d + np.arange(k0) * alto).astype(int) % len(var)].sum())
    return k0, fase


def ladrillo(ident, color, contraste=1.0):
    col, nor, rug = foto(ident)
    c, fase = hiladas_de(col, ident)
    c -= c % 2
    lado_h = c * 8                                             # 8 px por hilada: 30 hiladas = 240 px = 2 m
    lado_w = 2048 // max(1, round(2048 / (lado_h * 128 / 120)))
    out = []
    desp = [int(rng.integers(0, lado_w)) for _ in range(15)]
    vert = int(rng.integers(0, c // 2)) * 16
    for i, mapa in enumerate((tono(col, color, contraste), nor, rug[..., None].repeat(3, 2))):
        a = escala(np.roll(mapa, -fase, 0), lado_w, lado_h)
        a = teje(a, 2048, 240, 0, vert)
        for j in range(15):                                    # cada dos hiladas, otro desfase: el dibujo no se repite
            a[j * 16:(j + 1) * 16] = np.roll(a[j * 16:(j + 1) * 16], desp[j], 1)
        out.append(a)
    c_ = out[0]
    c_ *= (1 + ruido(240, W, 110, 0.04) + ruido(240, W, 30, 0.022))[..., None]
    for _ in range(9):                                         # remiendos de mortero y reposiciones
        x, y = int(rng.integers(0, W - 90)), int(rng.integers(0, 26)) * 8
        w, h = int(rng.integers(20, 90)), 8 * int(rng.integers(1, 5))
        z = c_[y:y + h, x:x + w]
        z[:] = z * 0.62 + z.mean((0, 1)) * 0.38 * rng.uniform(0.78, 1.25)
    for _ in range(14):                                        # chorretones
        x, w = int(rng.integers(0, W - 20)), int(rng.integers(3, 14))
        c_[:, x:x + w] *= 1 - (np.hanning(w + 2)[1:-1] * rng.uniform(0.02, 0.08))[None, :, None]
    return out


def con_juntas(mapas, alto, ancho, hondo=0.7):
    """Sillares sobre una foto lisa: juntas rehundidas y tono distinto por pieza."""
    col, nor, rug = mapas
    h = col.shape[0]
    for f in range((h + alto - 1) // alto):
        y, d = f * alto, (f % 2) * ancho // 2
        for k in range(W // ancho):
            xs = np.arange(k * ancho + d, (k + 1) * ancho + d) % W
            col[y:y + alto, xs] *= rng.uniform(0.9, 1.08)
            v = xs[:3]
            col[y:y + alto, v] *= hondo
            nor[y:y + alto, v] = (90, 128, 225)
        col[y:y + 3] *= hondo
        nor[y:y + 3] = (128, 80, 225)
    return mapas


def liso(ident, color, h, metros=2.0, contraste=1.0, rugo=None, plano=False):
    """Paño de h px de alto (2 m) y 2048 de ancho (16 m) a partir de una foto que mide `metros`."""
    col, nor, rug = foto(ident)
    lw = W // max(1, round(16 / metros))
    lh = max(16, int(round(lw * h / 128 / metros * metros)))
    lh = int(round(metros * h / 2))
    dx, dy = int(rng.integers(0, lw)), int(rng.integers(0, lh))
    out = [teje(escala(m, lw, lh), W, h, dx, dy) for m in ((gris(col, color, contraste)), nor, rug[..., None].repeat(3, 2))]
    out[0] *= (1 + ruido(h, W, 110, 0.035) + ruido(h, W, 9, 0.025))[..., None]
    if plano:
        out[1][:] = (128, 128, 255)
    if rugo is not None:
        out[2][:] = rugo * 255
    return out


def atlas(nombre, tiras, alto):
    """Apila las franjas con margen repetido (8 px en 256, 4 en 128) para que no sangren en los niveles de textura."""
    pad = alto // 32
    listas = []
    for t in tiras:
        fila = []
        for m in t:
            dentro = m if m.shape[0] == alto - 2 * pad else escala(m, W, alto - 2 * pad)
            fila.append(np.pad(dentro, ((pad, pad), (0, 0), (0, 0)), mode="wrap"))
        listas.append(fila)
    for i, suf in enumerate(("", "_n", "_r")):
        a = np.vstack([t[i] for t in listas])
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        if suf == "_r":
            im = im.convert("L")
        if suf:
            im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        im.save(TEX / f"{nombre}{suf}.png")
    return listas


# ---------------------------------------------------------------- muros
tiras = [ladrillo("brick_wall_001", (138, 76, 60), 0.75), ladrillo("factory_brick", (116, 68, 55)), ladrillo("brick_wall_09", (158, 96, 70)),
         ladrillo("brick_wall_09", (170, 138, 108)), ladrillo("brick_wall_11", (184, 158, 116), 0.9), ladrillo("brick_wall_10", (104, 72, 58)),
         ladrillo("brick_wall_11", (196, 188, 170), 0.55),
         con_juntas(liso("painted_plaster_wall", (188, 179, 158), 240, contraste=2.2), 30, 128)]
tiras = atlas("ladrillo", tiras, 256)


# exterior: 16 m x 2 m por franja a 256 x 120 px por metro, dibujado pieza a pieza (las fotos ampliadas hacían nubes y tablas de juguete)
ALTO = 240


def lineal(h, ancho_px, amp, alarga=24):
    """Vetas: ruido estirado a lo ancho."""
    return escala_f(ruido(h, max(64, W // alarga), 2, amp), W, h) if ancho_px is None else ruido(h, W, ancho_px, amp)


def escala_f(a, w, h):
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w, h), Image.BICUBIC))


def remata(col, alt, rug, fuerza):
    """[color, normal, rugosidad] a partir de la altura en px."""
    return [col, normal(alt.astype(np.float32), fuerza).astype(np.float32), np.clip(rug, 0, 1)[..., None].repeat(3, 2) * 255]


def ajada(col, mucho=1.0):
    """Suciedad ancha y regueros verticales muy tenues."""
    h = col.shape[0]
    chorro = escala_f(rng.standard_normal((2, W // 10)).astype(np.float32), W, h) * 0.012
    return col * (1 + (ruido(h, W, 120, 0.014) + chorro) * mucho)[..., None]


def tablas(color, n=18, junta_m=3.66, brillo=0.55):
    """Tabla solapada (n por cada 2 m) con sus juntas a tope; chapa de aluminio si n es 10."""
    col, alt = np.zeros((ALTO, W, 3), np.float32) + np.array(color, np.float32), np.zeros((ALTO, W), np.float32)
    for k in range(n):
        a, b = round(k * ALTO / n), round((k + 1) * ALTO / n)
        f = (np.arange(a, b) + 0.5 - a) / (b - a)
        luz = 0.985 + 0.03 * f
        luz[-1] *= 0.56                                        # sombra bajo el canto
        luz[0] *= 0.84
        luz[-2] *= 1.05
        alt[a:b] = (f * 1.6)[:, None]
        x = int(rng.integers(0, W))
        while x < W * 2:
            largo = int(junta_m * 256 * rng.uniform(0.55, 1.0))
            xs = np.arange(x, x + largo) % W
            col[a:b, xs] = np.array(color) * rng.uniform(0.975, 1.025) * luz[:, None, None]
            col[a:b, xs[:1]] *= 0.74
            x += largo
    col *= (1 + lineal(ALTO, None, 0.010) + ruido(ALTO, W, 2, 0.010))[..., None]
    return remata(ajada(col), alt, brillo + ruido(ALTO, W, 60, 0.03), 0.9)


def tejuela(color, n=10, ancho=(0.10, 0.28), varia=0.10, veta=0.05, irregular=2, onda=0.0, rugo=0.85):
    """Tejuela de madera, pizarra o fibrocemento: piezas de ancho suelto, cantos desiguales y veta vertical."""
    col, alt = np.zeros((ALTO, W, 3), np.float32), np.zeros((ALTO, W), np.float32)
    yy, xx = np.mgrid[0:ALTO, 0:W]
    for k in range(n + 1):
        a, b = round(k * ALTO / n), round((k + 1) * ALTO / n)
        anchos, x = [], 0
        if ancho[0] == ancho[1] and k % 2:                     # piezas iguales: a media junta
            anchos, x = [(0, int(ancho[0] * 128))], int(ancho[0] * 128)
        while x < W:
            w = int(rng.uniform(*ancho) * 256)
            w = W - x if W - x - w < ancho[0] * 200 else w
            anchos.append((x, w))
            x += w
        for x, w in anchos:
            baja = int(rng.integers(0, irregular + 1))
            z = np.s_[max(0, a - 1):min(ALTO, b), x:x + w]
            t_ = np.array(color) * rng.uniform(1 - varia, 1 + varia) * (1 + rng.normal(0, 0.012, 3))
            trozo = np.zeros((min(ALTO, b) - max(0, a - 1), w, 3), np.float32) + t_
            trozo *= (1 + np.repeat(rng.normal(0, veta, max(2, w // 2 + 1)), 2)[:w])[None, :, None]
            col[z] = trozo
            alt[z] = np.linspace(0, 2.4, trozo.shape[0])[:, None]
            canto = b - 3 - baja - int(np.ceil(onda))
            if canto < ALTO:
                borde = canto + np.round(onda * np.sin(np.arange(w) / w * 2 * np.pi * 3)).astype(int)
                for d, v in ((0, 0.62), (1, 0.42), (2, 0.55)):
                    yb = borde + d
                    ok = (yb >= 0) & (yb < min(ALTO, b))
                    col[yb[ok], x + np.flatnonzero(ok)] *= v
            col[max(0, a):min(ALTO, b), x:x + 1] *= 0.5
            alt[max(0, a):min(ALTO, b), x:x + 1] = 0
    col *= (1 + ruido(ALTO, W, 2, 0.02))[..., None]
    return remata(ajada(col, 1.6), alt, rugo + ruido(ALTO, W, 40, 0.03), 0.8)


def asfaltica(color, varia=0.06):
    """Teja asfáltica de tres faldones: 12,5 cm vistos, faldones de 30 cm a media junta y árido de color."""
    n, faldon = 16, 78
    lado = W // round(W / faldon)
    col, alt = np.zeros((ALTO, W, 3), np.float32) + np.array(color, np.float32), np.zeros((ALTO, W), np.float32)
    for k in range(n):
        a, b = k * 15, (k + 1) * 15
        d = (k % 2) * lado // 2 + int(rng.integers(-3, 4))
        for x in range(0, W, lado):
            xs = (np.arange(x, x + lado) + d) % W
            col[a:b, xs] *= rng.uniform(1 - varia, 1 + varia)
            col[a:b, xs[:2]] *= 0.5
            alt[a:b, xs[:2]] = -1
        col[b - 1] *= 0.55
        col[a] *= 0.86
        alt[a:b] += np.linspace(0, 1.2, 15)[:, None]
    grano = rng.normal(0, 0.075, (ALTO, W, 1)) + rng.normal(0, 0.03, (ALTO, W, 3))
    return remata(ajada(col * (1 + grano), 2.2), alt + ruido(ALTO, W, 2, 0.15), 0.93 + ruido(ALTO, W, 30, 0.02), 0.7)


def bloques(ident, color, alto_m, ancho_m, varia, contraste, junta=0.72, clara=False, metros=2.0):
    """Fábrica de bloque o sillar con junta fina, sobre foto a su escala."""
    col, nor, rug = liso(ident, color, ALTO, metros=metros, contraste=contraste)
    h, w = round(alto_m * 120), W // round(16 / ancho_m)
    for k in range(ALTO // h):
        y, d = k * h, (k % 2) * w // 2
        for x in range(0, W, w):
            xs = (np.arange(x, x + w) + d) % W
            col[y:y + h, xs] *= rng.uniform(1 - varia, 1 + varia)
            for v in xs[:2]:
                col[y:y + h, v] = col[y:y + h, v] * 0.35 + np.array(color) * (1.12 if clara else junta) * 0.65
                nor[y:y + h, v] = (96, 128, 226)
        col[y:y + 1] = col[y:y + 1] * 0.35 + np.array(color) * (1.12 if clara else junta) * 0.65
        nor[y:y + 1] = (128, 90, 226)
    return [ajada(col, 1.5), nor, rug]


def enfoscado(color):
    """Revoco a la llana: grano fino, alguna fisura de la foto y regueros."""
    col, nor, rug = liso("painted_plaster_wall", color, ALTO, contraste=0.4)
    grano = ruido(ALTO, W, 2, 0.022) + rng.normal(0, 0.012, (ALTO, W))
    fino = normal((grano * 40).astype(np.float32), 0.5).astype(np.float32)
    return [ajada(col * (1 + grano)[..., None], 1.8), np.clip(nor * 0.4 + fino * 0.6, 0, 255), rug]


def rollo(ident, color, contraste, sucio, parches=26, metros=4.0, rugo=None):
    """Cubierta plana: rollos de 1 m con su solape de alquitrán, charcos secos y remiendos de borde difuso."""
    col, nor, rug = liso(ident, color, ALTO, metros=metros, contraste=contraste, rugo=rugo)
    charco = ruido(ALTO, W, 80, 1.0)
    col *= (1 - sucio * np.clip(charco, 0, 1.4))[..., None]
    for y in (0, 120):
        borde = np.round(ruido(ALTO, W, 60, 1.2)[y]).astype(int)
        for d in range(4):
            col[(y + borde + d) % ALTO, np.arange(W)] *= (0.62, 0.5, 0.62, 0.84)[d]
    masc = np.zeros((ALTO, W), np.float32)
    for _ in range(parches):
        x, y, w, h = int(rng.integers(0, W - 260)), int(rng.integers(4, ALTO - 60)), int(rng.integers(40, 250)), int(rng.integers(14, 56))
        masc[y:y + h, x:x + w] = rng.uniform(-0.16, 0.06)
    masc = escala_f(escala_f(masc, W // 3, ALTO // 3), W, ALTO)
    return [col * (1 + masc)[..., None], nor, rug]


W = 4096
ext = [tablas((208, 205, 194)), tablas((140, 154, 160), 10), tablas((206, 188, 142)),
       tejuela((126, 100, 80)),
       tejuela((150, 163, 138), 8, (0.6, 0.6), 0.025, 0.02, 0, 2.2, 0.8),
       enfoscado((184, 170, 144)),
       bloques("concrete_floor_worn_001", (128, 122, 113), 0.2, 0.4, 0.05, 1.3),
       bloques("painted_plaster_wall", (184, 177, 160), 0.5, 1.0, 0.035, 0.45),
       rollo("concrete_floor_worn_001", (60, 59, 58), 0.7, 0.10),
       rollo("PaintedPlaster017", (170, 170, 166), 1.2, 0.10, 30, 2.0, 0.75),
       rollo("concrete_floor_worn_001", (122, 118, 110), 2.0, 0.10),
       tejuela((82, 83, 88), 11, (0.17, 0.30), 0.13, 0.012, 1, 0.0, 0.7),
       tejuela((146, 82, 60), 10, (0.19, 0.21), 0.09, 0.015, 1, 0.0, 0.8),
       asfaltica((86, 104, 90)), asfaltica((112, 86, 68)), asfaltica((112, 112, 115), 0.05)]
ext = atlas("exterior", ext, 256)
W = 2048


# ---------------------------------------------------------------- piezas
def fuente(n, negrita=True, serifa=False):
    f = ("georgiab.ttf" if serifa else "arialbd.ttf") if negrita else "arial.ttf"
    return ImageFont.truetype("C:/Windows/Fonts/" + f, n)


P = Image.new("RGB", (W, W), (128, 128, 128))
D = ImageDraw.Draw(P)


def pega(x, y, a):
    P.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x, y))


RUG = Image.new("L", (W, W), 190)
DR = ImageDraw.Draw(RUG)


def cristal(x0, y0, x1, y1):
    """Vidrio oscuro: cielo arriba, sombras de la acera de enfrente abajo."""
    h, w = y1 - y0, x1 - x0
    g = np.linspace(0, 1, h)[:, None, None]
    corte = rng.uniform(0.25, 0.7)
    cielo = np.array((78, 94, 112)) * rng.uniform(0.7, 1.15)
    a = cielo * np.clip(1 - g / max(corte, 0.1), 0, 1) + np.array((28, 31, 33)) * np.clip(g / max(corte, 0.1), 0, 1)
    a = a + np.zeros((h, w, 3)) + ruido(h, w, 40, 6)[..., None]
    ramas = ruido(h, w, 9, 1.0) + ruido(h, w, 30, 1.2)          # reflejo difuso de árboles y casas
    a *= (1 - 0.22 * np.clip((ramas - 0.6) / 2.0, 0, 1))[..., None]
    pega(x0, y0, a)
    DR.rectangle([x0, y0, x1 - 1, y1 - 1], fill=28)


def tela_sobre(x0, y0, x1, y1, puntos, color, opaca=1.0, pliegue=11):
    """Visillo o cortina con caída y pliegues, recortado a un polígono."""
    w, h = x1 - x0, y1 - y0
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon([(px * w, py * h) for px, py in puntos], fill=int(255 * opaca))
    xx = np.arange(w)[None, :] + ruido(h, w, 50, 4.0)
    luz = 0.8 + 0.16 * np.sin(xx * 2 * np.pi / pliegue) + 0.09 * np.sin(xx * 2 * np.pi / (pliegue * 2.7) + 1) + ruido(h, w, 3, 0.025)
    luz *= np.linspace(0.82, 1.0, h)[:, None]
    t = np.clip(np.array(color, np.float32) * luz[..., None], 0, 255).astype(np.uint8)
    P.paste(Image.fromarray(t), (x0, y0), m)


def curva(lado, arriba, cintura, abajo, yc):
    """Cortina recogida a un lado: borde curvo, sin picos que formen rombos."""
    pts = [(0, 0)]
    for i in range(13):
        t = i / 12
        if t <= yc:
            k = t / yc
            x = arriba + (cintura - arriba) * k ** 2.2
        else:
            k = (t - yc) / (1 - yc)
            x = cintura + (abajo - cintura) * k ** 0.6
        pts.append((x, t))
    pts.append((0, 1))
    return [(1 - x, y) for x, y in pts] if lado else pts


def ventana(x, y, w, h, marco, tipo, hojas=1):
    D.rectangle([x, y, x + w - 1, y + h - 1], fill=marco)
    b = 9
    cristal(x + b, y + b, x + w - b, y + h - b)
    ix0, ix1, iy0, iy1 = x + b, x + w - b, y + b, y + h - b
    hi = iy1 - iy0
    tela = [(196, 190, 174), (170, 152, 118), (205, 203, 198), (128, 82, 68), (108, 118, 96), (176, 140, 92)][rng.integers(0, 6)]
    if tipo == 1:    # persiana enrollable, cada una a su altura
        yb = iy0 + int(hi * rng.uniform(0.18, 0.62))
        tela_sobre(ix0, iy0, ix1, yb, [(0, 0), (1, 0), (1, 1), (0, 1)], [(186, 170, 126), (192, 186, 168), (108, 122, 96)][rng.integers(0, 3)], 1, 260)
        D.line([ix0, yb, ix1, yb], fill=(92, 84, 64), width=3)
    elif tipo == 2:  # cortinas recogidas, distintas a cada lado
        for lado in (0, 1):
            tela_sobre(ix0, iy0, ix1, iy1, curva(lado, rng.uniform(.28, .46), rng.uniform(.08, .16), rng.uniform(.14, .26), rng.uniform(.58, .75)), tela)
    elif tipo == 3:  # veneciana
        fin = iy0 + int(hi * rng.uniform(.4, .97))
        sube = int(rng.integers(-5, 6))
        for yy in range(iy0, fin, 8):
            k = (yy - iy0) / max(1, fin - iy0)
            D.line([ix0, yy, ix1, yy + int(sube * k)], fill=(184, 181, 170), width=5)
            D.line([ix0, yy + 3, ix1, yy + 3 + int(sube * k)], fill=(112, 110, 102), width=2)
        for xx in (ix0 + (ix1 - ix0) // 4, ix1 - (ix1 - ix0) // 4):
            D.line([xx, iy0, xx, fin], fill=(150, 146, 136), width=3)
    elif tipo == 4:  # visillo de encaje en la mitad baja
        tela_sobre(ix0, iy0, ix1, iy1, [(0, .52), (1, .52), (1, 1), (0, 1)], (178, 178, 172), 0.82, 13)
    elif tipo == 5:  # cortina entera medio corrida
        a = rng.uniform(.35, 1.0)
        tela_sobre(ix0, iy0, ix1, iy1, [(0, 0), (a, 0), (a * rng.uniform(.85, 1), 1), (0, 1)], tela, 0.96, 15)
    elif tipo == 6:  # visillo entero translúcido
        tela_sobre(ix0, iy0, ix1, iy1, [(0, 0), (1, 0), (1, 1), (0, 1)], (190, 190, 184), 0.5, 17)
    D.rectangle([x + b, y + h // 2 - 5, x + w - b - 1, y + h // 2 + 5], fill=marco)
    D.line([x + b, y + h // 2 + 6, x + w - b - 1, y + h // 2 + 6], fill=(30, 30, 30), width=3)
    D.line([x + b, y + b + 1, x + w - b - 1, y + b + 1], fill=(20, 20, 20), width=3)     # sombra del cerco
    DR.rectangle([x + b, y + h // 2 - 5, x + w - b - 1, y + h // 2 + 5], fill=150)
    for k in range(1, hojas):
        D.rectangle([x + k * w // hojas - 4, y + b, x + k * w // hojas + 4, y + h - b], fill=marco)
        DR.rectangle([x + k * w // hojas - 4, y + b, x + k * w // hojas + 4, y + h - b], fill=150)
    D.rectangle([x, y, x + w - 1, y + h - 1], outline=(70, 68, 64), width=2)


# fila 0: 16 guillotinas de madera blanca; fila 1: 8 ventanas anchas de aluminio
for i in range(16):
    ventana(i * 128, 0, 128, 256, [(208, 204, 192), (198, 196, 188), (92, 60, 44), (214, 208, 190)][(i * 7) % 4 if i % 5 else 2], [0, 1, 2, 3, 4, 5, 1, 6, 1, 3, 2, 0, 6, 5, 4, 0][i])
for i in range(8):
    ventana(i * 256, 256, 256, 256, (168, 172, 176), [0, 3, 1, 5, 2, 0, 3, 4][i], hojas=2 if i % 2 else 3)
# fila 2: 16 puertas
PUERTAS = [(96, 52, 34), (60, 34, 24), (130, 40, 36), (36, 70, 54), (222, 218, 204), (40, 44, 70), (150, 100, 56), (160, 164, 168)]
for i in range(16):
    x, y, c = i * 128, 512, PUERTAS[i % 8]
    D.rectangle([x, y, x + 127, y + 255], fill=(210, 204, 190) if i < 8 else (70, 48, 34))
    D.rectangle([x + 12, y + 8, x + 115, y + 255], fill=c)
    osc = tuple(int(v * .7) for v in c)
    if i < 8:
        cristal(x + 34, y + 30, x + 94, y + 110)
        for j in range(2):
            D.rectangle([x + 26, y + 130 + j * 60, x + 101, y + 176 + j * 60], outline=osc, width=5)
    else:   # contrapuerta de aluminio con travesaños
        D.rectangle([x + 18, y + 14, x + 109, y + 250], outline=(186, 188, 190), width=8)
        cristal(x + 30, y + 26, x + 98, y + 150)
        D.line([x + 26, y + 88, x + 102, y + 88], fill=(186, 188, 190), width=6)
        for j in range(5):
            D.line([x + 30, y + 166 + j * 15, x + 98, y + 166 + j * 15], fill=(186, 188, 190), width=4)
    D.ellipse([x + 96, y + 150, x + 106, y + 160], fill=(200, 164, 80))
# fila 3: 4 escaparates
for i in range(4):
    x, y = i * 512, 768
    marco = [(170, 174, 178), (60, 62, 66), (120, 84, 52), (40, 80, 70)][i]
    D.rectangle([x, y, x + 511, y + 255], fill=marco)
    cristal(x + 10, y + 12, x + 502, y + 214)
    for j in range(60):      # género y estantes
        cx, cy = x + 20 + rng.integers(0, 440), y + 150 + rng.integers(0, 50)
        D.rectangle([cx, cy, cx + rng.integers(10, 40), y + 212], fill=tuple(int(v) for v in rng.integers(40, 120) + rng.integers(-18, 22, 3)))
    px = x + [210, 380, 30, 230][i]
    D.rectangle([px, y + 24, px + 96, y + 250], fill=marco)
    cristal(px + 10, y + 34, px + 86, y + 236)
    for xx in range(0, 512, 170):
        D.line([x + xx + 4, y + 12, x + xx + 4, y + 214], fill=marco, width=8)
    D.line([x + 10, y + 60, x + 502, y + 60], fill=marco, width=7)
    D.rectangle([x, y + 216, x + 511, y + 255], fill=(84, 66, 56))
# filas 4 y 5: 8 rótulos (+4 en la fila 6)
ROT = [("PHARMACY", (30, 70, 52), (240, 232, 200)), ("PIZZA", (168, 36, 30), (250, 244, 224)), ("DELI · GROCERY", (232, 196, 60), (60, 30, 24)),
       ("LUNCHEONETTE", (36, 50, 92), (238, 232, 214)), ("BARBER SHOP", (228, 224, 210), (140, 30, 34)), ("HARDWARE", (122, 40, 28), (244, 228, 170)),
       ("CANDY · STATIONERY", (44, 92, 110), (244, 240, 226)), ("LAUNDROMAT", (240, 238, 228), (30, 80, 150)), ("LIQUORS", (30, 30, 34), (232, 190, 90)),
       ("BAKERY", (150, 92, 48), (250, 236, 200)), ("DRY CLEANERS", (58, 110, 70), (244, 244, 230)), ("REAL ESTATE", (52, 40, 70), (230, 222, 200))]
for i, (t, fdo, tinta) in enumerate(ROT):
    x, y = (i % 4) * 512, 1024 + (i // 4) * 128
    pega(x, y, fondo(128, 512, fdo, 8, 5))
    n = 68
    while D.textlength(t, font=fuente(n, serifa=i % 2 == 0)) > 468:
        n -= 3
    D.text((x + 256, y + 66), t, font=fuente(n, serifa=i % 2 == 0), fill=tinta, anchor="mm")
    D.rectangle([x + 8, y + 8, x + 503, y + 119], outline=tinta, width=4)
# fila 1408: 8 lonas
for i, (a_, b_) in enumerate([((44, 96, 70), None), ((150, 40, 36), (226, 218, 198)), ((40, 84, 66), (222, 220, 204)), ((34, 52, 96), None),
                              ((200, 190, 160), None), ((170, 120, 50), (232, 224, 196)), ((120, 36, 40), None), ((150, 156, 160), (214, 218, 220))]):
    x = i * 256
    pega(x, 1408, fondo(128, 256, a_, 8, 4))
    if b_:
        for k in range(0, 256, 48):
            D.rectangle([x + k, 1408, x + k + 23, 1535], fill=b_)
    D.rectangle([x, 1518, x + 255, 1535], fill=tuple(int(v * .75) for v in a_))
# fila 1536: 4 portones, aire acondicionado y colores lisos
for i, c in enumerate([(196, 192, 180), (110, 80, 56), (150, 156, 160), (74, 92, 80)]):
    x = i * 256
    pega(x, 1536, fondo(256, 256, c, 7, 5))
    for y in range(1536, 1792, 40):
        D.line([x + 4, y, x + 251, y], fill=tuple(int(v * .62) for v in c), width=4)
    for k in (8, 128, 247):
        D.line([x + k, 1536, x + k, 1791], fill=tuple(int(v * .7) for v in c), width=4)
    D.rectangle([x + 112, 1700, x + 144, 1712], fill=(40, 40, 40))
D.rectangle([1024, 1536, 1151, 1663], fill=(186, 184, 172))
for y in range(1548, 1656, 9):
    D.line([1032, y, 1143, y], fill=(96, 96, 92), width=4)
LISOS = [(228, 224, 212), (28, 28, 30), (84, 56, 40), (190, 182, 164), (150, 146, 138), (86, 140, 120), (138, 70, 52), (40, 80, 60),
         (188, 190, 188), (120, 96, 72), (110, 112, 116), (60, 34, 28)]
# orden: blanco, hierro, madera, piedra, hormigon, cobre, teja, verde, plata, cuba, plomo, marron
huecos = [(1152 + 128 * i, 1536) for i in range(7)] + [(1024 + 128 * i, 1664) for i in range(1, 8)]
for (x, y), c in zip(huecos, LISOS):
    ident = {(190, 182, 164): "painted_plaster_wall", (150, 146, 138): "concrete_floor_worn_001", (138, 70, 52): "grey_roof_01"}.get(c, "PaintedPlaster017")
    pega(x, y, gris(escala(foto(ident)[0], 128, 128), c, 1.6 if ident != "grey_roof_01" else 0.8))
    if c == (120, 96, 72):
        for k in range(0, 128, 16):
            D.line([x + k, y, x + k, y + 127], fill=(80, 62, 46), width=2)
# fila 1792: arco de cañonera (0), vidriera (1), portal de bloque (2), ventana de arco (3), rejilla de sótano (4)
pega(0, 1792, fondo(256, 256, (128, 118, 108), 9, 10))
D.pieslice([48, 1840, 208, 2000], 180, 360, fill=(160, 100, 74))
D.rectangle([48, 1920, 208, 2030], fill=(160, 100, 74))
D.pieslice([66, 1858, 190, 1982], 180, 360, fill=(22, 22, 24))
D.rectangle([66, 1920, 190, 2018], fill=(22, 22, 24))
for x in range(80, 190, 22):
    D.line([x, 1870, x, 2016], fill=(62, 58, 54), width=4)
pega(256, 1792, fondo(256, 256, (150, 142, 128), 8, 8))
D.pieslice([300, 1800, 468, 1970], 180, 360, fill=(40, 40, 56))
D.rectangle([300, 1885, 468, 2040], fill=(40, 40, 56))
for x in range(304, 466, 20):
    for y in range(1824, 2036, 22):
        if y > 1885 or (x - 384) ** 2 + (y - 1885) ** 2 < 78 ** 2:
            D.rectangle([x, y, x + 15, y + 17], fill=tuple(int(v) for v in [(70, 40, 40), (44, 60, 92), (90, 80, 40), (40, 70, 60)][rng.integers(0, 4)]))
D.line([384, 1800, 384, 2040], fill=(170, 164, 150), width=7)
pega(512, 1792, fondo(256, 256, (196, 186, 162), 7, 6))
D.rectangle([540, 1832, 740, 2047], fill=(48, 34, 28))
for x in (550, 648):
    cristal(x, 1842, x + 82, 1998)
    D.rectangle([x + 4, 2004, x + 78, 2042], fill=(90, 62, 44))
D.text((640, 1812), "· APARTMENTS ·", font=fuente(20, serifa=True), fill=(80, 70, 56), anchor="mm")
pega(768, 1792, fondo(256, 256, (190, 180, 158), 7, 6))
D.pieslice([800, 1808, 992, 2000], 180, 360, fill=(222, 218, 206))
D.rectangle([800, 1904, 992, 2040], fill=(222, 218, 206))
D.pieslice([814, 1822, 978, 1986], 180, 360, fill=(48, 58, 70))
D.rectangle([814, 1904, 978, 2030], fill=(48, 58, 70))
for x in (856, 896, 936):
    D.line([x, 1826, x, 2030], fill=(222, 218, 206), width=6)
D.line([814, 1904, 978, 1904], fill=(222, 218, 206), width=8)
a = np.asarray(P, np.float32) * (1 + ruido(W, W, 140, 0.05) + ruido(W, W, 23, 0.03))[..., None]    # polvo
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(TEX / "piezas.png", optimize=True)
RUG.resize((1024, 1024), Image.LANCZOS).save(TEX / "piezas_r.png", optimize=True)

# ---------------------------------------------------------------- rejas (RGBA recortado)
R = Image.new("RGBA", (1024, 1024), (30, 30, 30, 0))
r = ImageDraw.Draw(R)
NEG = (30, 30, 32, 255)
# 0-256: barandilla (balcón / escalera de incendios), 1,0 m de alto, repite cada 2 m
r.rectangle([0, 4, 1023, 20], fill=NEG)
r.rectangle([0, 236, 1023, 252], fill=NEG)
for x in range(0, 1024, 40):
    r.rectangle([x, 4, x + 8, 255], fill=NEG)
# 256-512: verja de jardín
r.rectangle([0, 300, 1023, 312], fill=NEG)
r.rectangle([0, 470, 1023, 482], fill=NEG)
for x in range(0, 1024, 36):
    r.rectangle([x, 278, x + 8, 511], fill=NEG)
    r.polygon([(x - 3, 282), (x + 4, 258), (x + 11, 282)], fill=NEG)
# 512-768: peldaños de la escalera de incendios (izq.) y celosía del depósito (der.)
r.line([0, 520, 512, 520], fill=NEG, width=16)
r.line([0, 760, 512, 760], fill=NEG, width=16)
for x in range(0, 512, 34):
    r.line([x, 520, x, 760], fill=NEG, width=10)
for x in (520, 760, 1016):
    r.line([x, 512, x, 767], fill=NEG, width=18)
for x in (520, 760):
    r.line([x, 520, x + 240, 760], fill=NEG, width=9)
    r.line([x + 240, 520, x, 760], fill=NEG, width=9)
# 768-1024: antena de televisión (256 de ancho), x4 variantes
for i in range(4):
    x = i * 256 + 128
    r.line([x, 790, x, 1023], fill=NEG, width=7)
    for k in range(5 + i % 3):
        y = 796 + k * 24
        a = 100 - k * 9 if i % 2 else 50 + k * 10
        r.line([x - a, y, x + a, y], fill=NEG, width=6)
R.save(TEX / "rejas.png", optimize=True)

# ---------------------------------------------------------------- lejos: una planta por franja, 8 huecos en 16 m
L = []
for i in range(16):
    if i < 8:
        a = escala(tiras[i][0], W, 128)
    elif i < 13:
        a = escala(ext[i - 8][0], W, 128)
    elif i == 13:
        a = escala(tiras[1][0], W, 128)
    elif i == 14:
        a = escala(ext[6][0], W, 128)
    else:
        a = escala(tiras[0][0], W, 128)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for k in range(8):
        x = k * 256 + 70
        if i < 13:
            d.rectangle([x + 20, 30, x + 96, 100], fill=(222, 218, 208))
            d.rectangle([x + 25, 35, x + 91, 95], fill=(48, 58, 70))
            if rng.random() < .5:
                d.rectangle([x + 25, 35, x + 91, 35 + rng.integers(14, 34)], fill=(196, 182, 140))
            d.line([x + 25, 64, x + 91, 64], fill=(222, 218, 208), width=4)
            d.rectangle([x + 16, 100, x + 100, 107], fill=(190, 184, 170))
        elif i == 13:
            d.rectangle([k * 256 + 12, 24, k * 256 + 244, 127], fill=(46, 54, 62))
            d.rectangle([k * 256 + 8, 0, k * 256 + 248, 22], fill=ROT[k][1])
        elif i == 14:
            d.pieslice([x + 24, 40, x + 90, 106], 180, 360, fill=(30, 28, 28))
            d.rectangle([x + 24, 72, x + 90, 104], fill=(30, 28, 28))
    L.append(np.asarray(im))
Image.fromarray(np.vstack(L)).save(TEX / "lejos.png", optimize=True)
print(sorted(p.name for p in TEX.iterdir()))
