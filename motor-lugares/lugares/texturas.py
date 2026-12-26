"""Texturas calculadas aquí (color, normal y rugosidad, repetibles): no se usa material de terceros ni fotos con derechos."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

LADO = 512


def ruido(semilla, escala, n=LADO):
    """Ruido repetible entre -1 y 1 con manchas de unos `escala` píxeles."""
    a = gaussian_filter(np.random.default_rng(semilla).standard_normal((n, n)), escala, mode='wrap')
    return a / (np.abs(a).max() + 1e-9)


def normal_de(alto, fuerza):
    dx = (np.roll(alto, -1, 1) - np.roll(alto, 1, 1)) * fuerza
    dy = (np.roll(alto, -1, 0) - np.roll(alto, 1, 0)) * fuerza
    n = np.stack([-dx, dy, np.ones_like(alto)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return (n * 127.5 + 127.5).astype(np.uint8)


def guardar(carpeta, nombre, color, alto, rug, fuerza=2.0):
    Image.fromarray(np.clip(color, 0, 255).astype(np.uint8)).save(carpeta / f'{nombre}.png')
    Image.fromarray(normal_de(alto, fuerza)).save(carpeta / f'{nombre}_n.png')
    r = np.clip(rug * 255, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([r, r, r], -1)).save(carpeta / f'{nombre}_r.png')


def grano(semilla, base, variacion, fino=0.7, grueso=24):
    r = ruido(semilla, fino) * 0.7 + ruido(semilla + 1, grueso) * 0.3
    return np.asarray(base, float) + r[..., None] * variacion, r


SUELOS = {
    # ranura: (color base, variación, metros por repetición)
    'suelo_asfalto': ((74, 74, 76), 26, 3.0), 'suelo_cesped': ((92, 112, 54), 46, 2.0), 'suelo_tierra': ((138, 116, 88), 40, 2.5),
    'suelo_arena': ((192, 174, 134), 26, 2.0), 'suelo_acera': ((166, 162, 154), 18, 3.0), 'suelo_losa': ((150, 143, 132), 22, 2.4), 'suelo_senda': ((142, 134, 122), 22, 2.0)}
LOSAS = {'suelo_acera': 2, 'suelo_losa': 4, 'suelo_senda': 5}      # juntas por repetición


def suelos(carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    fichas = {}
    for k, (ranura, (base, var, metros)) in enumerate(SUELOS.items()):
        color, alto = grano(10 + k * 7, base, var)
        if ranura in LOSAS:
            n = LOSAS[ranura]
            paso = LADO // n
            tono = np.random.default_rng(k).random((n + 1, n + 1)) * 14 - 7
            y, x = np.mgrid[0:LADO, 0:LADO]
            fila = y // paso
            xd = (x + (fila % 2) * paso // 2) % LADO
            color = color + tono[fila, xd // paso][..., None]
            junta = ((y % paso) < 2) | ((xd % paso) < 2)
            color[junta] *= 0.68
            alto = alto * 0.3 - junta * 1.0
        nombre = ranura[6:]
        guardar(carpeta, nombre, color, alto, 0.86 + 0.08 * alto, 1.5)
        oscuro, _ = grano(90 + k, base, var * 1.3, 6, 40)
        guardar(carpeta, nombre + '_b', oscuro, alto, np.full((LADO, LADO), 0.9), 0.5)
        fichas[ranura] = {'tipo': 'suelo', 'a': nombre, 'b': nombre + '_b', 'ea': metros, 'eb': metros * 3.1, 'me': 0.3, 'grietas': 0.0, 'hojas': 0.0, 'hojarasca': 0.0, 'macro': 0.6,
                          'fuerza': 1.0, 'color': f'tex/{nombre}.png', 'normal': f'tex/{nombre}_n.png', 'rugosidad': f'tex/{nombre}_r.png', 'color_vertice': True}
    return fichas


def fachadas(carpeta):
    """Paramentos neutros que se tiñen con el color de vértice, y los pocos materiales de los edificios. Una repetición = 2 m."""
    carpeta.mkdir(parents=True, exist_ok=True)
    y, x = np.mgrid[0:LADO, 0:LADO]
    # ladrillo: 26 hiladas en 2 m, piezas de 23 cm
    h, l = LADO / 26, LADO / 9
    fila = (y // h).astype(int)
    xd = (x + (fila % 2) * l / 2) % LADO
    tono = np.random.default_rng(3).random((27, 10)) * 70 - 35
    color, r = grano(31, (215, 215, 215), 30)
    color = color + tono[fila, (xd // l).astype(int)][..., None]
    junta = ((y % h) < 2.5) | ((xd % l) < 2.5)
    color[junta] = 235
    guardar(carpeta, 'ladrillo', color, r * 0.3 - junta, np.full((LADO, LADO), 0.88), 2.0)
    # sillería: 5 hiladas en 2 m
    h, l = LADO / 5, LADO / 3
    fila = (y // h).astype(int)
    xd = (x + (fila % 2) * l / 2) % LADO
    tono = np.random.default_rng(4).random((6, 4)) * 26 - 13
    color, r = grano(41, (222, 222, 222), 30, 1.0, 12)
    color = color + tono[fila, (xd // l).astype(int)][..., None]
    junta = ((y % h) < 3) | ((xd % l) < 3)
    color[junta] *= 0.72
    guardar(carpeta, 'sillar', color, r * 0.4 - junta, np.full((LADO, LADO), 0.85), 2.0)
    color, r = grano(51, (218, 218, 218), 22, 1.0, 40)
    guardar(carpeta, 'liso', color, r * 0.3, np.full((LADO, LADO), 0.82), 1.0)
    base = {'tipo': 'opaco', 'color_vertice': True, 'variacion': 0.18, 'metal': 0.0}
    fichas = {n: dict(base, color=f'tex/{n}.png', normal=f'tex/{n}_n.png', rugosidad=f'tex/{n}_r.png') for n in ('ladrillo', 'sillar', 'liso')}
    fichas['vidrio_ventana'] = {'tipo': 'opaco', 'color': [0.018, 0.024, 0.03], 'rugosidad': 0.08, 'color_vertice': True, 'metal': 0.0}
    fichas['carpinteria'] = {'tipo': 'opaco', 'color': [0.8, 0.8, 0.8], 'rugosidad': 0.6, 'color_vertice': True}
    fichas['bronce'] = {'tipo': 'opaco', 'color': [0.045, 0.07, 0.05], 'rugosidad': 0.45, 'metal': 0.6, 'color_vertice': True}
    fichas['agua'] = {'tipo': 'agua', 'color': [0.02, 0.035, 0.03]}
    return fichas


def hojas(carpeta, estacion):
    """Atlas de 1024: hoja ancha, hoja menuda, acícula (perenne) y corteza."""
    carpeta.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    atlas = Image.new('RGBA', (1024, 1024), (90, 110, 50, 0))
    verde = [(74, 108, 38), (92, 126, 44), (108, 138, 52), (64, 96, 36)]
    otono = [(176, 132, 34), (190, 98, 30), (150, 120, 40), (128, 70, 30)]
    pino = [(44, 74, 40), (56, 88, 46), (38, 62, 36), (62, 92, 50)]
    for celda, (cuantas, largo, ancho, tonos) in enumerate([(230, 46, 30, otono if estacion == 'otono' else verde), (520, 28, 15, otono if estacion == 'otono' else verde), (900, 46, 4, pino)]):
        im = Image.new('RGBA', (512, 512), tonos[0] + (0,))
        g = ImageDraw.Draw(im)
        for _ in range(cuantas):
            while True:
                cx, cy = rng.uniform(-1, 1, 2)
                if cx * cx + cy * cy < 1:
                    break
            cx, cy = 256 + cx * 215, 256 + cy * 215
            a = rng.uniform(0, 2 * np.pi)
            c, s = np.cos(a), np.sin(a)
            pts = [(cx + c * u - s * v, cy + s * u + c * v) for u, v in ((-largo / 2, 0), (-largo / 6, ancho / 2), (largo / 4, ancho / 3), (largo / 2, 0), (largo / 4, -ancho / 3), (-largo / 6, -ancho / 2))]
            t = np.array(tonos[rng.integers(len(tonos))]) * rng.uniform(0.8, 1.2)
            g.polygon(pts, fill=tuple(int(v) for v in np.clip(t, 0, 255)) + (255,))
        atlas.paste(im, ((celda % 2) * 512, (celda // 2) * 512))
    y, x = np.mgrid[0:512, 0:512]
    veta = gaussian_filter(rng.standard_normal((512, 512)), (14, 1.5), mode='wrap')
    veta /= np.abs(veta).max()
    c = np.clip(np.array((100, 86, 70)) + veta[..., None] * 60, 0, 255).astype(np.uint8)
    atlas.paste(Image.fromarray(c).convert('RGBA'), (512, 512))
    atlas.save(carpeta / 'arboles.png')
    return {'veg_hoja': {'tipo': 'hoja', 'color': 'tex/arboles.png', 'rugosidad': 0.6, 'metal': 0.0, 'variacion': 0.18, 'chispa': 0.6, 'color_vertice': True}}
