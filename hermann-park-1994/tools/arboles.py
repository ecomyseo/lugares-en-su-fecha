"""Árbol a árbol: copas del lidar de 2001 filtradas y clasificadas con la ortofoto de 1995.

Salida: datos/base/arboles_1995.json y datos/base/arboles_1995.png (comprobación).
Posición y presencia: copa en el lidar de 2001 que en enero de 1995 no era césped liso.
Altura y copa: las de 2001 (7 años después), así que son un máximo para 1994.
Grupo: estimado por el color del infrarrojo de enero; NO identifica la especie.
"""
import json

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import geo

Image.MAX_IMAGE_PIXELS = None
B = geo.BASE

orto = np.array(Image.open(B / 'orto_1995.png').convert('RGB'), dtype=float)
alt = np.array(Image.open(B / 'superficie_2001.tif'), dtype=float) - np.array(Image.open(B / 'terreno.tif'), dtype=float)
alt = np.nan_to_num(alt)
H, W = alt.shape

vec = json.loads((B / 'vectores_hoy_local.json').read_text(encoding='utf-8'))['elementos']
osm = json.loads((B / 'osm_hoy.json').read_text(encoding='utf-8'))['elements']


def pix(geometria):
    return [geo.latlon_a_pixel(p['lat'], p['lon']) for p in geometria]


# Ámbito: el contorno de la captura del usuario (Fannin, Hermann Drive, este del golf, Brays Bayou).
AMBITO = [(1010, 420), (1200, 430), (1420, 660), (1760, 950), (1990, 1400), (1900, 1520), (1780, 1560),
          (1700, 1780), (1600, 2000), (1250, 2100), (1050, 2050), (900, 1850), (800, 1600), (580, 1380), (640, 1180), (900, 760)]
mascara = Image.new('1', (W, H), 0)
d = ImageDraw.Draw(mascara)
d.polygon(AMBITO, fill=1)
# Fuera los edificios conocidos.
for e in osm:
    if 'building' in e.get('tags', {}) and len(e.get('geometry', [])) > 2:
        d.polygon(pix(e['geometry']), fill=0)
mascara = np.array(mascara)

suave = ndimage.gaussian_filter(np.where((alt > 2) & (alt < 35), alt, 0), 1.0)
picos = (suave == ndimage.maximum_filter(suave, size=7)) & (suave > 3) & mascara
etiquetas, n = ndimage.label(picos)
centros = ndimage.center_of_mass(picos, etiquetas, range(1, n + 1))

r_, g_, b_ = orto[..., 0], orto[..., 1], orto[..., 2]
lum = (r_ + g_ + b_) / 3
media = ndimage.uniform_filter(lum, 7)
desv = np.sqrt(np.maximum(ndimage.uniform_filter(lum * lum, 7) - media * media, 0))
ndvi = (r_ - g_) / np.maximum(r_ + g_, 1)

yy, xx = np.mgrid[-12:13, -12:13]
arboles = []
for fy, fx in centros:
    f, c = int(round(fy)), int(round(fx))
    if not (12 <= f < H - 12 and 12 <= c < W - 12):
        continue
    h = float(alt[f - 1:f + 2, c - 1:c + 2].max())
    # Radio de copa: hasta donde la altura baja de la mitad, en 8 direcciones.
    radios = []
    for dy, dx in ((0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)):
        paso = 1
        while paso < 9 and alt[f + dy * paso, c + dx * paso] > h * 0.45:
            paso += 1
        radios.append(paso * float(np.hypot(dy, dx)))
    radio = float(np.clip(np.median(radios), 1.5, 10))
    zona = (xx * xx + yy * yy) <= max(radio, 3) ** 2
    rec = lambda a: a[f - 12:f + 13, c - 12:c + 13][zona]
    textura, v, l = float(np.median(rec(desv))), float(np.median(rec(ndvi))), float(np.median(rec(lum)))
    # Césped liso y claro en 1995: el árbol no estaba (o era un plantón).
    if textura < 7 and l > 85:
        continue
    if v > 0.03 and l < 105:
        grupo = 'perenne_frondosa'     # rojizo y oscuro en enero: roble vivo, magnolia...
    elif l < 75:
        grupo = 'perenne_oscura'       # oscuro sin rojo: pino (y sombra densa)
    else:
        grupo = 'sin_hoja'             # gris pardo: caducifolio o ciprés calvo
    x, y = geo.pixel_a_local(fx + 0.5, fy + 0.5)
    arboles.append({'x': round(x, 1), 'y': round(y, 1), 'alto_2001': round(h, 1),
                    'copa_radio': round(radio, 1), 'grupo_1995': grupo, 'ndvi': round(v, 3), 'lum': round(l)})

por_grupo = {g: sum(a['grupo_1995'] == g for a in arboles) for g in ('perenne_frondosa', 'perenne_oscura', 'sin_hoja')}
(B / 'arboles_1995.json').write_text(json.dumps({
    'sistema': 'metros locales de tools/geo.py (x este, y norte)',
    'metodo': __doc__, 'total': len(arboles), 'por_grupo': por_grupo, 'arboles': arboles},
    ensure_ascii=False), encoding='utf-8')

im = Image.fromarray(orto.astype(np.uint8))
d = ImageDraw.Draw(im)
color = {'perenne_frondosa': (0, 255, 0), 'perenne_oscura': (255, 255, 0), 'sin_hoja': (0, 200, 255)}
for a in arboles:
    c, f = geo.local_a_pixel(a['x'], a['y'])
    d.ellipse([c - 1.5, f - 1.5, c + 1.5, f + 1.5], fill=color[a['grupo_1995']])
im.crop((550, 350, 2050, 2150)).save(B / 'arboles_1995.png')
print(len(arboles), por_grupo, 'alto mediano', np.median([a['alto_2001'] for a in arboles]))
