"""Texturas propias: árido lavado, césped, medallón de la estatua y placa de los caídos."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

D = Path(__file__).parent / "tex"
LETRA = "C:/Windows/Fonts/times.ttf"
PALO = "C:/Windows/Fonts/arial.ttf"


def _lin(a):
    a = a / 255
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def _guarda(nombre, a):
    a = np.clip(a, 0, 255).astype(np.uint8)
    D.mkdir(exist_ok=True)
    alto, ancho = a.shape[:2]
    pot = tuple(2 ** round(float(np.log2(v))) for v in (ancho, alto))       # lado potencia de 2 (contrato)
    a = np.asarray(Image.fromarray(a).resize(pot, Image.LANCZOS))
    Image.fromarray(a).save(D / f"{nombre}.tmp.png")
    (D / f"{nombre}.tmp.png").replace(D / f"{nombre}.png")
    return [round(float(v), 4) for v in _lin(a[..., :3].astype(float)).reshape(-1, 3).mean(0)]


def _ruido(n, celda, sem):
    r = np.random.default_rng(sem).random((celda, celda)).astype(np.float32)
    r = np.tile(r, (3, 3))
    im = Image.fromarray(r, "F").resize((3 * n, 3 * n), Image.BICUBIC)
    return np.asarray(im)[n:2 * n, n:2 * n] - .5


def _fuente(f, t):
    return ImageFont.truetype(f, t)


def arido():
    n, r = 512, np.random.default_rng(4)
    a = np.full((n, n, 3), 190.0) + (_ruido(n, 8, 1) * 14 + _ruido(n, 40, 2) * 10)[..., None]
    for _ in range(9000):
        x, y, d = r.integers(0, n - 4), r.integers(0, n - 4), r.integers(1, 4)
        a[y:y + d, x:x + d] = a[y:y + d, x:x + d] * .35 + np.array([1, .96, .9]) * r.uniform(95, 250) * .65
    return _guarda("arido", a)


def cesped():
    n, r = 512, np.random.default_rng(7)
    base = np.array([72, 112, 42], float)
    a = base * (1 + _ruido(n, 6, 3) * .35 + _ruido(n, 30, 4) * .3)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for _ in range(14000):
        x, y = r.uniform(0, n), r.uniform(0, n)
        c = base * r.uniform(.6, 1.6) + np.array([r.uniform(-8, 30), r.uniform(-5, 15), 0])
        d.line([(x, y), (x + r.uniform(-4, 4), y - r.uniform(3, 9))], fill=tuple(int(min(255, max(0, v))) for v in c), width=1)
    return _guarda("cesped", np.asarray(im, float))


def medallon():
    """Placa redonda de acero inoxidable del pedestal: aro remachado con la leyenda grabada en inglés y disco central con la
    misma en chino, en columnas (foto de la placa publicada por ISSF, «Sun Yat-sen»; en 1974, sfm005-01302, se ve igual).
    Del chino solo se escriben los caracteres que se leen en la foto; el resto son trazos."""
    n = 1024
    c = n / 2
    im = Image.new("RGB", (n, n), (188, 186, 178))
    d = ImageDraw.Draw(im)
    tinta = (58, 56, 50)
    d.ellipse([c - 372, c - 372, c + 372, c + 372], fill=(172, 170, 162), outline=(92, 90, 82), width=9)
    d.ellipse([c - 360, c - 360, c + 360, c + 360], outline=(222, 220, 210), width=3)

    def aro(texto, radio, centro, tam, abajo=False):
        f = _fuente(LETRA, tam)
        anchos = [f.getlength(ch) + tam * .07 for ch in texto]
        ang = np.radians(centro) + (1 if abajo else -1) * sum(anchos) / radio / 2
        for ch, w in zip(texto, anchos):
            paso = (-1 if abajo else 1) * w / radio
            m = ang + paso / 2
            tq = Image.new("RGBA", (tam * 2, tam * 2), (0, 0, 0, 0))
            ImageDraw.Draw(tq).text((tam, tam), ch, font=f, fill=tinta + (255,), anchor="mm")
            tq = tq.rotate(-np.degrees(m) + (180 if abajo else 0), resample=Image.BICUBIC)
            im.paste(tq, (int(c + radio * np.sin(m) - tam), int(c - radio * np.cos(m) - tam)), tq)
            ang += paso

    aro("DR\u00b7SUN\u00b7YAT\u00b7SEN", 438, 0, 58)
    aro("1866 \u2013 1925", 396, 0, 40)
    aro("FATHER OF THE CHINESE REPVBLIC", 440, -73, 25)
    aro("AND FIRST PRESIDENT", 404, -71, 25)
    aro("FOVNDER OF THE KVO MIN TANG", 440, 73, 25)
    aro("CHAMPION OF DEMOCRACY", 404, 72, 25)
    aro("LOVER OF MANKIND: PROPONENT OF FRIENDSHIP AND PEACE", 401, 180, 24, True)
    aro("AMONG THE NATIONS, BASED ON EQVALITY, JVSTICE AND GOODWILL", 441, 180, 24, True)
    # columnas de derecha a izquierda; «·» es un carácter que en la foto no se distingue
    cols = [(.46, -.52, "\u00b7\u83ef\u570b\u7236\u00b7\u00b7\u00b7\u00b7\u4ed9"), (.33, -.58, "\u63a8\u00b7\u5c08\u5236\u00b7\u89e3\u00b7\u00b7"), (.19, -.54, "\u00b7\u00b7\u00b7\u52d9\u00b7\u00b7\u00b7\u00b7"),
            (.05, -.50, "\u00b7\u00b7\u00b7\u5b88\u00b7\u5927\u00b7\u00b7"), (-.08, -.50, "\u00b7\u00b7\u00b7\u5fb7\u00b7\u4e2d\u00b7\u00b7"), (-.21, -.50, "\u00b7\u00b7\u00b7\u7fa9\u00b7\u4e16\u00b7\u00b7"),
            (-.34, .08, "\u00b7\u656c\u9801"), (-.49, -.04, "\u4e8c\u5341\u516d\u5e74\u4e94\u6708")]
    han = _fuente("C:/Windows/Fonts/msjh.ttc", 33)
    r = np.random.default_rng(9)
    ri = 360
    for x, y, texto in cols:
        for k, ch in enumerate(texto):
            u, v = c + x * ri, c + y * ri + k * 38
            if ch == "\u00b7":
                for _ in range(7):
                    x0, y0 = u + r.uniform(-13, 13), v + r.uniform(-13, 13)
                    dx, dy = [(12, 0), (0, 12), (8, 9), (-8, 9)][int(r.integers(4))]
                    d.line([(x0 - dx / 2, y0 - dy / 2), (x0 + dx / 2, y0 + dy / 2)], fill=(104, 100, 90), width=2)
            else:
                d.text((u, v), ch, font=han, fill=(84, 80, 70), anchor="mm")
    a = np.asarray(im, float) + (_ruido(n, 5, 12) * 26 + _ruido(n, 90, 11) * 10)[..., None]
    return _guarda("medallon", a)


def inox():
    """Chapa de acero inoxidable al aire desde 1937: cepillada a lo alto, con aguas anchas de la chapa batida y algo de
    suciedad en regueros (sfm005-01302, 1974). Color, rugosidad y relieve."""
    n, r = 512, np.random.default_rng(1937)
    rayas = np.tile(np.asarray(Image.fromarray(r.random((1, 256)).astype(np.float32), "F").resize((n, 1), Image.BICUBIC)) - .5, (n, 1))
    ancho = _ruido(n, 5, 31)
    a = np.zeros((n, n, 3)) + np.array([205, 207, 206.0])
    a += (rayas * 16 + ancho * 26 + _ruido(n, 64, 33) * 7)[..., None]
    mugre = np.clip(_ruido(n, 12, 35) * 2 - .35, 0, 1)[..., None]
    a -= mugre * np.array([34, 36, 40.0])
    media = _guarda("inox", a)
    rug = 58 + rayas * 22 + _ruido(n, 9, 36) * 40 + mugre[..., 0] * 80
    _guarda("inox_r", np.repeat(rug[..., None], 3, 2))
    h = (_ruido(n, 4, 41) + .45 * _ruido(n, 9, 42)) * 7.0 + rayas * .10        # aguas de la chapa: hondas y anchas
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    nz = np.ones_like(h)
    v = np.stack([-gx * 1.6, gy * 1.6, nz], -1)
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    _guarda("inox_n", (v * .5 + .5) * 255)
    return media


def placa():
    """Placa de bronce de 1951: la leyenda que se lee; los nombres, en trazos (no se copian)."""
    w, h = 1024, 768
    base = np.zeros((h, w, 3)) + np.array([112, 95, 76])
    base = base * (1 + _ruido(1024, 10, 5)[:h, :w] * .3)[..., None] + (_ruido(1024, 80, 6)[:h, :w] * 16)[..., None]
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([16, 16, w - 16, h - 16], 26, outline=(170, 150, 118), width=9)
    for i, t in enumerate(("WE SALUTE THESE AMERICANS OF", "CHINESE ANCESTRY WHO GAVE THEIR LIVES", "FOR AMERICA IN WORLD WARS I AND II")):
        f = _fuente(PALO, 40)
        d.text((w / 2 + 2, 342 + i * 44 + 2), t, font=f, fill=(52, 42, 32), anchor="mm")
        d.text((w / 2, 342 + i * 44), t, font=f, fill=(186, 178, 152), anchor="mm")
    r = np.random.default_rng(3)
    for col in range(5):
        for fila in range(17):
            x, y = 92 + col * 178, 482 + fila * 13
            for pal in range(2 + int(r.integers(0, 2))):
                lw = int(r.integers(24, 52))
                for k in range(0, lw, 7):
                    d.line([(x + k, y + int(r.integers(0, 3))), (x + k + 4, y + 8 - int(r.integers(0, 3)))], fill=(170, 166, 146), width=2)
                x += lw + 10
    for x, y, q in ((180, 228, 42), (330, 232, 40), (694, 232, 40), (850, 230, 42), (110, 700, 34), (914, 700, 34)):
        d.ellipse([x - q, y - q, x + q, y + q], outline=(178, 156, 116), width=7, fill=(132, 112, 84))
        d.polygon([(x - q * .5, y - q * .2), (x, y - q * .6), (x + q * .5, y - q * .2), (x, y + q * .6)], fill=(168, 146, 108))
    return _guarda("placa", np.asarray(im.filter(ImageFilter.SMOOTH), float))


def materiales(pz):
    pz.material("plaza_arido", tipo="opaco", color="tex/arido.png", color_vertice=True, lado_m=1.6, media=arido(), rugosidad=.88, variacion=.3)
    pz.material("plaza_cesped", tipo="suelo", a="cesped_a", b="cesped_b", ea=.57, eb=.45, me=.34, hojas=.2, macro=.6, Brillo=.15, color_vertice=True, lado_m=1.7, media=[.1355, .1161, .0322])         # el mismo césped escaneado de Hermann Park
    pz.material("plaza_medallon", tipo="opaco", color="tex/medallon.png", color_vertice=True, lado_m=1, media=medallon(), rugosidad=.28, metal=.85)
    pz.material("plaza_placa", tipo="opaco", color="tex/placa.png", color_vertice=True, lado_m=1, media=placa(), rugosidad=.45, metal=.55)
    pz.material("plaza_inox", tipo="opaco", color="tex/inox.png", normal="tex/inox_n.png", rugosidad="tex/inox_r.png", color_vertice=True, lado_m=1.6, media=inox(), metal=1.0)
