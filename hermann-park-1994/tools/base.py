"""Construye la base geográfica de datos/base: ortofotos, terreno, vectores y lámina.

Uso: python tools/base.py [orto|terreno|vectores|lamina]...   (sin argumentos, todo)
"""
import io
import json
import sys

import numpy as np
import requests
from PIL import Image, ImageDraw, TiffImagePlugin

import geo

BASE = geo.BASE
ORIG = BASE / 'originales'
SERVIDOR = 'https://imagery.geographic.texas.gov/server/rest/services'
ORTOS = {
    'orto_1995': ('TOP/TOP96_BW_CIR_1m', 'top-1996-cir-1m_2995212 (vuelo 23/01/1995)'),
    'orto_1983': ('NHAP/NHAP81_CIR_75cm', 'usgs-nhap-1981-cir-75cm_299521 (vuelo 17/02/1983)'),
}
S = requests.Session()
S.headers['User-Agent'] = 'map-research/1.0'
Image.MAX_IMAGE_PIXELS = None


def etiquetas(x0, y1, res):
    """Etiquetas GeoTIFF para una rejilla en el sistema local."""
    t = TiffImagePlugin.ImageFileDirectory_v2()
    t[33550] = (float(res), float(res), 0.0)
    t[33922] = (0.0, 0.0, 0.0, float(x0), float(y1), 0.0)
    for k in (33550, 33922, 34736):
        t.tagtype[k] = 12
    # Proyección definida por el usuario: Mercator transversa sobre NAD83.
    claves = [(1024, 0, 1, 1), (1025, 0, 1, 1), (2048, 0, 1, 4269), (3072, 0, 1, 32767),
              (3074, 0, 1, 32767), (3075, 0, 1, 1), (3076, 0, 1, 9001),
              (3080, 34736, 1, 0), (3081, 34736, 1, 1), (3082, 34736, 1, 2),
              (3083, 34736, 1, 3), (3092, 34736, 1, 4)]
    t[34735] = (1, 1, 0, len(claves)) + tuple(v for c in claves for v in c)
    t.tagtype[34735] = 3
    t[34736] = (geo.LON0, geo.LAT0, 0.0, 0.0, 1.0)
    return t


def apuntar(nombre, datos):
    f = BASE / 'transformaciones.json'
    d = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    d[nombre] = datos
    d['sistema'] = {'proj4': geo.PROJ4, 'lat0': geo.LAT0, 'lon0': geo.LON0,
                    'bbox_lonlat': geo.BBOX}
    f.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding='utf-8')


def orto():
    x0, y0, x1, y1 = geo.extension_local()
    ancho, alto = x1 - x0, y1 - y0
    sr = json.dumps({'wkt': geo.WKT_ESRI})
    for nombre, (servicio, hoja) in ORTOS.items():
        r = S.get(f'{SERVIDOR}/{servicio}/ImageServer/exportImage', timeout=300, params={
            'bbox': f'{x0},{y0},{x1},{y1}', 'bboxSR': sr, 'imageSR': sr,
            'size': f'{ancho},{alto}', 'format': 'tiff',
            'interpolation': 'RSP_CubicConvolution', 'f': 'image'})
        r.raise_for_status()
        im = Image.open(io.BytesIO(r.content)).convert('RGB')
        assert im.size == (ancho, alto), im.size
        im.save(BASE / f'{nombre}.tif', tiffinfo=etiquetas(x0, y1, 1), compression='tiff_deflate')
        im.save(BASE / f'{nombre}.png', optimize=True)
        # .pgw: afín del centro del píxel superior izquierdo
        (BASE / f'{nombre}.pgw').write_text(f'1.0\n0\n0\n-1.0\n{x0 + 0.5}\n{y1 - 0.5}\n')
        apuntar(nombre, {'x0': x0, 'y1': y1, 'res': 1.0, 'ancho': ancho, 'alto': alto,
                         'bandas': 'infrarrojo color (IR, rojo, verde)', 'hoja': hoja,
                         'servicio': f'{SERVIDOR}/{servicio}/ImageServer'})
        print(nombre, im.size)
    # Versión en grises, como la referencia en blanco y negro (banda roja).
    Image.open(BASE / 'orto_1995.png').split()[1].save(BASE / 'orto_1995_gris.png', optimize=True)


def relleno(z, hueco):
    """Rellena huecos interpolando a resoluciones cada vez más gruesas."""
    if not hueco.any():
        return z
    h, w = z.shape
    ph, pw = h + h % 2, w + w % 2
    v = np.zeros((ph, pw), np.float64)
    n = np.zeros((ph, pw), np.float64)
    v[:h, :w] = np.where(hueco, 0, z)
    n[:h, :w] = ~hueco
    sv = v.reshape(ph // 2, 2, pw // 2, 2).sum((1, 3))
    sn = n.reshape(ph // 2, 2, pw // 2, 2).sum((1, 3))
    chico = relleno(sv / np.maximum(sn, 1), sn == 0)
    grande = np.asarray(Image.fromarray(chico.astype(np.float32)).resize((pw, ph), Image.BILINEAR))
    return np.where(hueco, grande[:h, :w], z)


def tejados(z, hueco, x0, y1):
    """Celdas que la clasificación da por suelo y son tejados o forjados: las que caen en un
    edificio de OpenStreetMap (ampliado 3 m) y las que sobresalen más de 3,5 m de una apertura
    morfológica de 61 m (la colina del teatro, ancha y tendida, se conserva)."""
    from scipy import ndimage

    alto, ancho = z.shape
    m = Image.new('L', (ancho, alto), 0)
    pinta = ImageDraw.Draw(m)
    for o in json.loads((BASE / 'vectores_hoy_local.json').read_text(encoding='utf-8'))['elementos']:
        if o['capa'] == 'building' and len(o.get('linea', [])) > 2:
            pinta.polygon([(x - x0, y1 - y) for x, y in o['linea']], fill=255)
    edificio = ndimage.binary_dilation(np.asarray(m) > 0, iterations=3)
    lleno = relleno(z, hueco | edificio)
    abierto = ndimage.grey_opening(lleno, size=61)
    return edificio | (~hueco & (z - abierto > 3.5))


def terreno():
    """MDT de 1 m desde el lidar HCFCD 2001 (puntos de suelo, clases 2 y 8)."""
    import laspy
    from pyproj import Transformer

    x0, y0, x1, y1 = geo.extension_local()
    ancho, alto = x1 - x0, y1 - y0
    suma = np.zeros(ancho * alto)
    cuenta = np.zeros(ancho * alto)
    cima = np.full(ancho * alto, -1e9)
    for f in sorted((ORIG / 'lidar2001').glob('*.laz')):
        las = laspy.read(f)
        crs = las.header.parse_crs()
        t = Transformer.from_crs(crs.sub_crs_list[0], geo.PROJ4, always_xy=True)
        x, y = t.transform(np.asarray(las.x), np.asarray(las.y))
        z, c = np.asarray(las.z), np.asarray(las.classification)
        col = np.floor(x - x0).astype(int)
        fila = np.floor(y1 - y).astype(int)
        ok = (col >= 0) & (col < ancho) & (fila >= 0) & (fila < alto)
        i = fila * ancho + col
        suelo = ok & ((c == 2) | (c == 8))
        suma += np.bincount(i[suelo], z[suelo], ancho * alto)
        cuenta += np.bincount(i[suelo], minlength=ancho * alto)
        todo = ok & (z < 250) & (z > -5)
        np.maximum.at(cima, i[todo], z[todo])
    hueco = (cuenta == 0).reshape(alto, ancho)
    z = (suma / np.maximum(cuenta, 1)).reshape(alto, ancho)
    hueco |= tejados(z, hueco, x0, y1)
    z = relleno(z, hueco).astype(np.float32)
    Image.fromarray(z).save(BASE / 'terreno.tif', tiffinfo=etiquetas(x0, y1, 1),
                            compression='tiff_deflate')
    cima = cima.reshape(alto, ancho).astype(np.float32)
    cima = np.where(cima < -1e8, z, cima)
    Image.fromarray(cima).save(BASE / 'superficie_2001.tif', tiffinfo=etiquetas(x0, y1, 1),
                               compression='tiff_deflate')
    np.save(BASE / 'terreno_sin_dato.npy', hueco)
    lo, hi = np.percentile(z, (0.5, 99.5))
    # Sombreado para mirar el relieve.
    gy, gx = np.gradient(z)
    sombra = np.clip(0.6 + (gx - gy) * 0.9, 0, 1)
    tinte = np.clip((z - lo) / (hi - lo), 0, 1)
    rgb = np.dstack([sombra * (0.5 + 0.5 * tinte), sombra * (0.7 + 0.2 * tinte),
                     sombra * (0.8 - 0.4 * tinte)])
    Image.fromarray((rgb * 255).astype(np.uint8)).save(BASE / 'terreno_sombreado.png')
    apuntar('terreno', {'x0': x0, 'y1': y1, 'res': 1.0, 'ancho': ancho, 'alto': alto,
                        'unidad_z': 'metros NAVD88 (geoide 18)',
                        'fuente': 'HCFCD lidar 7/10-5/11/2001, NOAA Digital Coast 102',
                        'fraccion_sin_dato': round(float(hueco.mean()), 3),
                        'z_min': round(float(z.min()), 2), 'z_max': round(float(z.max()), 2)})
    print('terreno', z.shape, round(float(z.min()), 2), round(float(z.max()), 2),
          'huecos', round(float(hueco.mean()), 3))


CAPAS = ('building', 'water', 'natural', 'waterway', 'railway', 'highway', 'leisure',
         'tourism', 'historic', 'amenity', 'barrier', 'landuse')


def vectores():
    d = json.loads((BASE / 'osm_hoy.json').read_text(encoding='utf-8'))
    salida = []

    def linea(g):
        xs, ys = geo.a_local([p['lat'] for p in g], [p['lon'] for p in g])
        return [[round(x, 2), round(y, 2)] for x, y in zip(xs, ys)]

    for e in d['elements']:
        tags = e.get('tags', {})
        capa = next((c for c in CAPAS if c in tags), None)
        if not capa:
            continue
        o = {'id': f"{e['type']}/{e['id']}", 'capa': capa, 'tags': tags}
        if e['type'] == 'node':
            x, y = geo.a_local(e['lat'], e['lon'])
            o['punto'] = [round(x, 2), round(y, 2)]
        elif e['type'] == 'way':
            o['linea'] = linea(e['geometry'])
        else:
            o['anillos'] = [{'papel': m.get('role'), 'linea': linea(m['geometry'])}
                            for m in e.get('members', []) if m.get('geometry')]
        salida.append(o)
    (BASE / 'vectores_hoy_local.json').write_text(json.dumps(
        {'aviso': 'OpenStreetMap de HOY (ODbL): sirve para situar, no prueba nada de 1994.',
         'elementos': salida}, ensure_ascii=False), encoding='utf-8')
    print('vectores', len(salida))


COLOR = {'building': (255, 230, 0), 'water': (0, 255, 255), 'natural': (0, 255, 255),
         'waterway': (0, 200, 255), 'railway': (255, 0, 255), 'highway': (255, 255, 255),
         'historic': (255, 120, 0)}


def lamina():
    im = Image.open(BASE / 'orto_1995.png').convert('RGB')
    d = json.loads((BASE / 'vectores_hoy_local.json').read_text(encoding='utf-8'))['elementos']
    k = 2
    im = im.resize((im.width * k, im.height * k), Image.LANCZOS)
    pinta = ImageDraw.Draw(im)

    def px(p):
        c, f = geo.local_a_pixel(*p)
        return c * k, f * k

    for o in d:
        color = COLOR.get(o['capa'])
        if not color:
            continue
        ancho = 1 if o['capa'] == 'highway' else 2
        if 'punto' in o:
            x, y = px(o['punto'])
            pinta.ellipse((x - 4, y - 4, x + 4, y + 4), outline=color, width=2)
        for linea in ([o['linea']] if 'linea' in o else [a['linea'] for a in o.get('anillos', [])]):
            pinta.line([px(p) for p in linea], fill=color, width=ancho)
    x, y = px((0, 0))
    pinta.ellipse((x - 9, y - 9, x + 9, y + 9), outline=(0, 255, 0), width=3)
    pinta.text((x + 12, y - 6), 'origen (0,0)', fill=(0, 255, 0))
    pinta.rectangle((0, 0, 760, 46), fill=(0, 0, 0))
    pinta.text((8, 6), 'Ortofoto CIR 23/01/1995 (TxGIO/USGS) + OpenStreetMap de HOY '
               '(solo para situar). Norte arriba.', fill=(255, 255, 255))
    pinta.text((8, 26), 'Barra blanca: 200 m', fill=(255, 255, 255))
    pinta.line((150, 32, 150 + 200 * k, 32), fill=(255, 255, 255), width=5)
    im.save(BASE / 'lamina_comprobacion.png', optimize=True)
    print('lámina', im.size)


if __name__ == '__main__':
    for paso in sys.argv[1:] or ['orto', 'terreno', 'vectores', 'lamina']:
        {'orto': orto, 'terreno': terreno, 'vectores': vectores, 'lamina': lamina}[paso]()
