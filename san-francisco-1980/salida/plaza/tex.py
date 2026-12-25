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
    """Aro de acero con la leyenda «DR SUN YAT SEN 1866-1925» y el disco liso del centro."""
    n = 768
    im = Image.new("RGB", (n, n), (176, 178, 176))
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse([c - 270, c - 270, c + 270, c + 270], outline=(120, 122, 120), width=5)
    for k in range(90):
        a = k / 90 * 2 * np.pi
        d.ellipse([c + 368 * np.cos(a) - 6, c + 368 * np.sin(a) - 6, c + 368 * np.cos(a) + 6, c + 368 * np.sin(a) + 6], fill=(214, 216, 214), outline=(100, 100, 98))

    def aro(texto, radio, a0, a1, tam):
        f = _fuente(LETRA, tam)
        anchos = [f.getlength(ch) + tam * .08 for ch in texto]
        tot = sum(anchos)
        ang = a0 + (a1 - a0 - tot / radio) / 2
        for ch, w in zip(texto, anchos):
            m = ang + w / 2 / radio
            t = Image.new("RGBA", (tam * 2, tam * 2), (0, 0, 0, 0))
            ImageDraw.Draw(t).text((tam, tam), ch, font=f, fill=(46, 46, 44, 255), anchor="mm")
            t = t.rotate(-np.degrees(m), resample=Image.BICUBIC)
            x, y = c + radio * np.sin(m), c - radio * np.cos(m)
            im.paste(t, (int(x - tam), int(y - tam)), t)
            ang += w / radio

    aro("DR. SUN YAT SEN", 328, -1.25, 1.25, 56)
    d.text((c, c - 292), "1866 – 1925", font=_fuente(LETRA, 36), fill=(46, 46, 44), anchor="mm")
    # la orla de abajo no se lee en las fotos: trazos sin letras
    r = np.random.default_rng(9)
    for a in np.linspace(1.45, 2 * np.pi - 1.45, 150):
        x, y = c + 322 * np.sin(a), c - 322 * np.cos(a)
        d.line([(x, y), (x + r.uniform(-9, 9), y + r.uniform(-9, 9))], fill=(78, 80, 76), width=4)
    a = np.asarray(im, float) + (_ruido(n, 90, 11) * 14)[..., None]
    return _guarda("medallon", a)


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
    pz.material("plaza_inox", tipo="opaco", color=[.84, .77, .70], color_vertice=True, lado_m=1, media=[1, 1, 1], rugosidad=.40, metal=.45)
