"""Texturas propias del suelo (PNG, potencia de 2, normales OpenGL). Fuentes CC0 en D:/dev/verrazano-1980_dl/pbr."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

AQUI = Path(__file__).parent
TEX = AQUI / "tex"
TEX.mkdir(exist_ok=True)
PBR = Path("D:/dev/verrazano-1980_dl/pbr")
R = np.random.default_rng(1980)


def leer(i, mapa, lado):
    im = Image.open(PBR / i / f"{mapa}.jpg").convert("L" if mapa == "rugosidad" else "RGB")
    return np.asarray(im.resize((lado, lado), Image.LANCZOS), np.float32) / 255


def guardar(n, a):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(TEX / f"{n}.png")


def tono(c, rgb, contraste=1.0):
    """Lleva la media de la foto al color pedido (sRGB 0-255) conservando el detalle."""
    y = c.mean(-1, keepdims=True)
    d = (y - y.mean()) * contraste
    return np.asarray(rgb, np.float32) / 255 * (1 + d / max(y.mean(), .05))


def normal_gl(n):
    n = n.copy()
    n[..., 1] = 1 - n[..., 1]
    return n


def normal_de_altura(h, f):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * f
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * f
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * .5 + .5


def ruido(lado, sig):
    a = gaussian_filter(R.standard_normal((lado, lado)).astype(np.float32), sig, mode="wrap")
    return a / a.std()


def asfalto():
    # medido en Porter (1979): gris neutro tirando a frío, con grano muy marcado
    for n, i, rgb, k in (("suelo_asfalto_a", "asphalt_04", (61, 65, 70), 1.7), ("suelo_asfalto_b", "Asphalt031", (46, 50, 55), 1.6)):
        guardar(n, tono(leer(i, "color", 1024), rgb, k))
        if n.endswith("_a"):
            guardar(n + "_n", normal_gl(leer(i, "normal", 1024)))
            guardar(n + "_r", np.clip(leer(i, "rugosidad", 512) * .25 + .62, 0, 1))


def acera():
    """Paños de 1,2 m (4 x 4 en 4,8 m), junta hundida, cada paño con su tono, chicles y manchas."""
    L = 2048
    base = tono(leer("concrete_floor_worn_001", "color", 1024), (156, 153, 146), .55)
    base = np.tile(base, (2, 2, 1))
    paso = L // 4
    for i in range(4):
        for j in range(4):
            base[i * paso:(i + 1) * paso, j * paso:(j + 1) * paso] *= 1 + R.uniform(-.075, .06)
    base *= (1 + ruido(L, 60)[..., None] * .025 + ruido(L, 9)[..., None] * .018)
    yy, xx = np.mgrid[0:L, 0:L]
    dj = np.minimum(np.minimum(xx % paso, paso - xx % paso), np.minimum(yy % paso, paso - yy % paso)).astype(np.float32)
    junta = np.clip((4.0 - dj) / 2.5, 0, 1)
    base *= (1 - junta[..., None] * .42)
    base *= (1 - np.clip((16 - dj) / 16, 0, 1)[..., None] * .05)
    # chicles (2-3 cm) y goteos
    im = Image.new("L", (L, L), 0)
    d = ImageDraw.Draw(im)
    for _ in range(230):
        x, y, r = R.integers(0, L), R.integers(0, L), R.uniform(2.5, 6.5)
        d.ellipse([x - r, y - r, x + r, y + r * R.uniform(.7, 1.1)], fill=int(R.uniform(90, 230)))
    chic = gaussian_filter(np.asarray(im, np.float32) / 255, 1)
    base = base * (1 - chic[..., None] * .45)
    man = np.clip(ruido(L, 22) - 1.9, 0, 1)
    base *= (1 - man[..., None] * .22)
    guardar("suelo_acera", base)
    n = normal_gl(np.tile(leer("concrete_floor_worn_001", "normal", 1024), (2, 2, 1))) * 2 - 1
    j = normal_de_altura(-gaussian_filter(junta, 1.2), 2.5) * 2 - 1
    n[..., :2] = n[..., :2] * .6 + j[..., :2]
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    guardar("suelo_acera_n", np.asarray(Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS), np.float32) / 255)
    guardar("suelo_hormigon", tono(leer("concrete_floor_worn_001", "color", 1024), (140, 137, 130), .8))
    guardar("suelo_hormigon_n", normal_gl(leer("concrete_floor_worn_001", "normal", 1024)))


def pintura():
    """Gris casi blanco (el color lo pone el vértice) con el alfa comido por el árido y el tráfico. 2 x 2 m."""
    L = 1024
    a = ruido(L, 1.3) * .55 + ruido(L, 6) * .55 + ruido(L, 40) * .45
    a /= a.std()
    alfa = np.clip((a + 1.35) * 3.0, 0, 1)
    # cuarteada: rajas finas donde la pintura ha saltado
    rajas = (np.abs(ruido(L, 7)) < .075) & (ruido(L, 45) > -.3)
    alfa = np.where(rajas, 0, alfa)
    c = np.clip(.9 + ruido(L, 2)[..., None] * .05 + ruido(L, 30)[..., None] * .06, 0, 1)
    guardar("suelo_pintura", np.dstack([c, c, c, alfa]))


def hierro():
    """Atlas 1024: arriba izquierda registro redondo, arriba derecha rejilla, abajo chapa con marco y remaches."""
    L = 1024
    at = np.zeros((L, L, 3), np.float32)
    al = np.zeros((L, L), np.float32)
    # registro (foto CC0)
    c = tono(leer("ManholeCover011", "color", 512), (84, 76, 68), .9)
    n = normal_gl(leer("ManholeCover011", "normal", 512))
    op = np.asarray(Image.open(PBR / "ManholeCover011" / "opacidad.jpg").convert("L").resize((512, 512)), np.float32) / 255
    at[:512, :512] = c
    al[:512, :512] = op
    nor = np.zeros((L, L, 3), np.float32) + (.5, .5, 1)
    nor[:512, :512] = n
    # rejilla de imbornal y chapa
    h = np.zeros((L, L), np.float32)
    col = np.full((L, L), 1.0, np.float32)
    h[8:504, 520:1016] = 1
    for k in range(7):
        x = 560 + k * 62
        h[50:462, x:x + 30] = 0
        col[50:462, x:x + 30] = .12
    h[520:1016, 8:1016] = 1
    for x0, y0, x1, y1 in ((30, 542, 994, 994), ):
        h[y0:y0 + 8, x0:x1] = .2
        h[y1 - 8:y1, x0:x1] = .2
        h[y0:y1, x0:x0 + 8] = .2
        h[y0:y1, x1 - 8:x1] = .2
    yy, xx = np.mgrid[0:L, 0:L]
    rombos = (((xx + yy) % 56 < 9) ^ ((xx - yy) % 56 < 9)) & (yy > 570) & (yy < 965) & (xx > 70) & (xx < 955)
    h[rombos] = 1.45
    for x in (62, 512, 962):
        for y in (575, 961):
            h[((xx - x) ** 2 + (yy - y) ** 2) < 190] = 1.6
    base = np.array((84, 76, 68), np.float32) / 255
    g = 1 + ruido(L, 1.5) * .09 + ruido(L, 25) * .13
    zona = np.ones((L, L), bool)
    zona[:512, :512] = False
    at[zona] = (base * (g * col * (.75 + .25 * np.clip(h, 0, 1.6)))[..., None])[zona]
    at[rombos] *= 1.18
    al[zona] = 1
    nor[zona] = normal_de_altura(gaussian_filter(h, 1.6), 3.0)[zona]
    # las cuatro tapas de compañía, a la derecha del atlas
    at2, nor2 = np.zeros((L, L, 3), np.float32), np.zeros((L, L, 3), np.float32) + (.5, .5, 1)
    for k, (texto, rgb) in enumerate(((("PG&E", "GAS"), (88, 80, 70)), (("PACIFIC", "TELEPHONE"), (80, 74, 68)),
                                      (("S.F.W.D.", "WATER"), (94, 74, 58)), ((), (138, 134, 124)))):
        alt_, col_ = tapa_compania(texto)
        x0, y0 = k % 2 * 512, k // 2 * 512
        g = 1 + ruido(512, 1.2) * .09 + ruido(512, 30) * .12
        at2[y0:y0 + 512, x0:x0 + 512] = np.asarray(rgb, np.float32) / 255 * (g * col_)[..., None]
        nor2[y0:y0 + 512, x0:x0 + 512] = normal_de_altura(gaussian_filter(alt_, 1.4), 3.0)
    guardar("suelo_hierro", np.concatenate([at, at2], 1))
    guardar("suelo_hierro_n", np.concatenate([nor, nor2], 1))


def tapa_compania(texto):
    """Relieve y tono de una tapa de fundición con su letrero (sin letrero: arqueta de hormigón con dos tiradores)."""
    h = Image.new("L", (512, 512), 110)
    d = ImageDraw.Draw(h)
    if texto:
        d.ellipse([10, 10, 502, 502], outline=200, width=16)
        d.ellipse([46, 46, 466, 466], outline=60, width=8)
        for y in (110, 402):
            for x in range(150, 370, 34):
                d.rectangle([x, y - 12, x + 18, y + 12], fill=190)
        for i, t in enumerate(texto):
            f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 104 if len(t) <= 4 else 62)
            d.text((256, 214 + i * 90), t, font=f, anchor="mm", fill=215)
    else:
        d.rectangle([6, 6, 506, 506], outline=40, width=14)
        for x in (150, 362):
            d.ellipse([x - 26, 230, x + 26, 282], fill=30)
    a = np.asarray(h, np.float32) / 255
    return a * 1.6, .62 + a * .85


def acero():
    """Acero del raíl pulido por el uso: estrías a lo largo (u). 0,5 m de lado."""
    L = 256
    a = gaussian_filter(R.standard_normal((L, L)).astype(np.float32), (.6, 14), mode="wrap")
    a /= a.std()
    guardar("suelo_acero", np.clip(np.array((150, 148, 144), np.float32) / 255 * (1 + a[..., None] * .09 + ruido(L, 10)[..., None] * .05), 0, 1))


if __name__ == "__main__":
    asfalto(); acera(); pintura(); hierro(); acero()
    print("texturas", sorted(p.name for p in TEX.iterdir()))
