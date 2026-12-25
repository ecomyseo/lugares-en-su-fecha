"""Texturas propias, dibujadas por código."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def ruido(h, w, celda, rng):
    a = rng.random((max(2, h // celda), max(2, w // celda))).astype(np.float32)
    a = np.pad(a, ((0, 1), (0, 1)), mode="wrap")
    y = np.linspace(0, a.shape[0] - 1, h, endpoint=False)
    x = np.linspace(0, a.shape[1] - 1, w, endpoint=False)
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = (y - y0)[:, None], (x - x0)[None, :]
    return (a[y0][:, x0] * (1 - fy) * (1 - fx) + a[y0][:, x0 + 1] * (1 - fy) * fx
            + a[y0 + 1][:, x0] * fy * (1 - fx) + a[y0 + 1][:, x0 + 1] * fy * fx) - 0.5


def guardar(a, ruta):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ruta)


def normal(h, fuerza, ruta):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * fuerza
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2)[..., None]
    guardar((n * 0.5 + 0.5) * 255, ruta)


def acero(d, rng):
    n = 1024                                          # 8 m: 128 px/m
    a = np.zeros((n, n, 3), np.float32) + (138, 149, 150)
    a += (ruido(n, n, 256, rng) * 14 + ruido(n, n, 48, rng) * 7 + ruido(n, n, 4, rng) * 6)[..., None]
    vetas = ruido(8, n, 1, rng)
    vetas = ruido(n, n, 6, rng) * 0.3 + np.repeat(vetas.mean(0)[None], n, 0) + np.repeat(ruido(2, n, 7, rng)[:1], n, 0)
    cae = ((np.arange(n) % 512) / 512.0)[:, None]     # la suciedad baja desde cada junta
    a -= (np.clip(vetas, 0, 1) * (1 - cae) * 30)[..., None] * (0.7, 0.8, 0.9)
    ox = np.clip(ruido(n, n, 20, rng) + ruido(n, n, 5, rng) - 0.55, 0, 1)
    a += ox[..., None] * (60, -5, -45)
    h = np.zeros((n, n), np.float32)
    for y in (0, 512):                                # juntas horizontales con doble fila de remaches
        h[y:y + 34] += 1.0
        a[y + 34:y + 38] *= 0.78
        a[y:y + 2] *= 1.1
    for x in (0, 341, 682):
        h[:, x:x + 20] += 0.6
        a[:, x + 20:x + 23] *= 0.84
    yy, xx = np.mgrid[0:n, 0:n]

    def remache(cx, cy):
        r = (xx - cx) ** 2 + (yy - cy) ** 2
        h[r < 14] += 1.2
        a[(r < 14)] *= 1.07
        a[((xx - cx - 1) ** 2 + (yy - cy - 3) ** 2 < 12) & (r >= 14)] *= 0.74

    for y in (9, 25, 521, 537):
        for x in range(8, n, 20):
            remache(x, y)
    for x in (6, 15, 347, 356, 688, 697):
        for y in range(48, n, 22):
            remache(x, y)
    guardar(a, d / "acero.png")
    normal(h, 0.9, d / "acero_n.png")


def hormigon(d, rng):
    n = 1024                                          # 4,8 m
    a = np.zeros((n, n, 3), np.float32) + (188, 184, 173)
    a += (ruido(n, n, 200, rng) * 24 + ruido(n, n, 32, rng) * 14 + ruido(n, n, 3, rng) * 18)[..., None]
    h = ruido(n, n, 3, rng) * 0.25 + ruido(n, n, 24, rng) * 0.4
    for i in range(4):                                # tongadas de encofrado cada 1,2 m
        for j in range(2):
            y, x = i * 256, j * 512 + (256 if i % 2 else 0)
            a[y:y + 256, :] += rng.uniform(-3, 3)
            a[y:y + 256, x % n:x % n + 4] *= 0.84
            h[y:y + 256, x % n:x % n + 4] -= 0.8
            for tx, ty in ((64, 60), (448, 60), (64, 196), (448, 196)):
                yy, xx = np.mgrid[-7:8, -7:8]
                m = xx * xx + yy * yy < 36
                a[y + ty - 7:y + ty + 8, (x + tx) % n - 7:(x + tx) % n + 8][m] *= 0.68
        a[i * 256:i * 256 + 5] *= 0.8
        h[i * 256:i * 256 + 5] -= 1.0
    v = np.repeat(ruido(2, n, 9, rng)[:1] + ruido(2, n, 3, rng)[:1], n, 0) + ruido(n, n, 40, rng) * 0.6
    a -= (np.clip(v, 0, 1) * 26)[..., None] * (0.8, 0.9, 1.0)
    guardar(a, d / "hormigon.png")
    normal(h, 1.3, d / "hormigon_n.png")


def firme(d, rng):
    """Atlas de calzadas: 3 carriles (0-512), 2 carriles (512-832), 1 carril (832-1024). V = 15 m."""
    W, H = 1024, 1024
    a = np.zeros((H, W, 3), np.float32) + (146, 141, 131)
    a += (ruido(H, W, 2, rng) * 26 + ruido(H, W, 64, rng) * 16 + ruido(H, W, 260, rng) * 12)[..., None]
    im = a
    yy = np.arange(H)
    for x0, ancho_px, metros, n in ((0, 512, 11.3, 3), (512, 320, 9.6, 2), (832, 192, 7.0, 1)):
        ppm = ancho_px / metros
        arcen = (metros - n * 3.45) / 2
        x = np.arange(ancho_px)
        for c in range(n):                            # rodadas y goteo de aceite
            cx = (arcen + 3.45 * (c + 0.5)) * ppm
            for dx, f, s in ((-0.85, 24, 0.33), (0.85, 24, 0.33), (0.0, 16, 0.22)):
                perfil = np.exp(-((x - cx - dx * ppm) / (s * ppm)) ** 2) * f
                im[:, x0:x0 + ancho_px] -= perfil[None, :, None] * (1 + ruido(H, ancho_px, 90, rng))[..., None]

        def raya(pos, color, tramo=None):
            px = int(pos * ppm)
            g = max(2, int(0.15 * ppm / 2))
            sel = yy[:int(H * tramo)] if tramo else yy
            sub = im[sel, x0 + px - g:x0 + px + g]
            desg = (0.82 + ruido(H, 2 * g, 6, rng)[sel] * 0.5)[..., None]
            im[sel, x0 + px - g:x0 + px + g] = sub + (np.array(color) - sub) * np.clip(desg, 0, 1)

        for c in range(1, n):
            raya(arcen + 3.45 * c, (224, 222, 210), tramo=0.3)
        raya(max(0.25, arcen - 0.1), (206, 166, 60))
        raya(min(metros - 0.25, metros - arcen + 0.1), (224, 222, 210))
    im[0:5] *= 0.55                                   # junta de dilatación
    im[5:9] *= 1.15
    guardar(im, d / "firme.png")


def escollera(d, rng):
    n = 1024
    pts = rng.random((260, 2)) * n
    col = rng.uniform(-26, 26, 260)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    d1 = np.full((n, n), 1e9, np.float32)
    d2 = d1.copy()
    tono = np.zeros((n, n), np.float32)
    for (px, py), c in zip(pts, col):
        dx = np.minimum(abs(xx - px), n - abs(xx - px))
        dy = np.minimum(abs(yy - py), n - abs(yy - py))
        r = dx * dx + dy * dy
        m = r < d1
        d2 = np.where(m, d1, np.minimum(d2, r))
        tono[m] = c
        d1 = np.where(m, r, d1)
    b = np.clip((np.sqrt(d2) - np.sqrt(d1)) / 14, 0, 1)
    a = np.zeros((n, n, 3), np.float32) + (140, 128, 110)
    a += (tono + ruido(n, n, 4, rng) * 30 + ruido(n, n, 40, rng) * 20)[..., None]
    a *= (0.35 + 0.65 * b)[..., None]
    guardar(a, d / "escollera.png")
    normal(b * 3 + ruido(n, n, 16, rng), 2.0, d / "escollera_n.png")


def rotulos(d):
    im = Image.new("RGB", (1024, 1024), (10, 98, 74))
    dr = ImageDraw.Draw(im)

    def f(t):
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", t)

    textos = [("278", "Verrazano-Narrows Br", "Staten Island  New Jersey"), ("278", "Staten Island", "New Jersey  \u2193  \u2193  \u2193"),
              ("278", "Gowanus Expwy", "Manhattan  \u2193  \u2193"), (None, "Belt Pkwy", "92 St  Fort Hamilton  \u2197")]
    for i, (escudo, a, b) in enumerate(textos):
        y = i * 256
        dr.rounded_rectangle((8, y + 8, 1016, y + 248), 22, outline=(235, 238, 232), width=8)
        x0 = 40
        if escudo:
            dr.polygon([(40, y + 50), (100, y + 36), (160, y + 50), (156, y + 118), (100, y + 160), (44, y + 118)], fill=(30, 60, 140), outline=(240, 240, 240))
            dr.rectangle((44, y + 52, 156, y + 76), fill=(180, 30, 40))
            dr.text((100, y + 108), escudo, font=f(46), fill=(245, 245, 245), anchor="mm")
            x0 = 190
        dr.text(((x0 + 1000) / 2, y + 82), a, font=f(70 if len(a) < 16 else 60), fill=(240, 242, 238), anchor="mm")
        dr.text(((x0 + 1000) / 2, y + 180), b, font=f(56), fill=(240, 242, 238), anchor="mm")
    im.save(d / "rotulos.png")


def todas(d):
    d = Path(d)
    d.mkdir(exist_ok=True)
    rng = np.random.default_rng(1980)
    acero(d, rng)
    hormigon(d, rng)
    firme(d, rng)
    escollera(d, rng)
    rotulos(d)


if __name__ == "__main__":
    todas(Path(__file__).parent / "tex")
