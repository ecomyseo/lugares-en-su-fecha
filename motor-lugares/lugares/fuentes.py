"""Paso 1, «recoger»: baja el terreno, OpenStreetMap, OpenHistoricalMap, los catálogos de la ciudad y las aéreas, y busca documentos de la época."""
import csv
import hashlib
import io
import math
import re

import numpy as np
from PIL import Image

from .comun import RAIZ, ErrorLugar, escribir, leer
from .red import bajar, json_de

LIC_OSM = 'ODbL 1.0, © colaboradores de OpenStreetMap: https://www.openstreetmap.org/copyright'
LIC_OHM = 'CC0 salvo que el elemento diga otra cosa, OpenHistoricalMap: https://www.openhistoricalmap.org/copyright'
LIC_3DEP = 'Dominio público, U.S. Geological Survey 3D Elevation Program (3DEP)'
LIC_TERRARIUM = 'Terrain Tiles de Mapzen en AWS Open Data; atribución a sus fuentes: https://github.com/tilezen/joerd/blob/master/docs/attribution.md'


def catalogos(lugar):
    lat, lon = lugar.plano.lat0, lugar.plano.lon0
    out = []
    for f in sorted((RAIZ / 'catalogo').glob('*.json')):
        c = leer(f)
        s, o, n, e = c['caja']
        if s <= lat <= n and o <= lon <= e:
            out.append(c)
    return out


def medio_descarga(lugar):
    return lugar.radio + 60


# ------------------------------------------------------------------ teselas web (Mercator)
def _tesela(lat, lon, z):
    n = 2 ** z
    return ((lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def mosaico(cache, plantilla, zoom, plano, medio, px_por_m, ext='png'):
    """Imagen cuadrada de semilado `medio` metros (norte arriba) a partir de teselas {z}/{x}/{y}."""
    lado = int(round(2 * medio * px_por_m))
    xs = -medio + (np.arange(lado) + 0.5) / px_por_m
    ys = medio - (np.arange(lado) + 0.5) / px_por_m
    lats = plano.lat0 + ys / plano.mlat
    lons = plano.lon0 + xs / plano.mlon
    n = 2 ** zoom
    tx = (lons + 180) / 360 * n
    ty = (1 - np.arcsinh(np.tan(np.radians(lats))) / math.pi) / 2 * n
    x0, x1, y0, y1 = int(tx[0]), int(tx[-1]), int(ty[0]), int(ty[-1])
    todo = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256, 3), np.uint8)
    hay, distintas = 0, set()
    for j in range(y0, y1 + 1):
        for i in range(x0, x1 + 1):
            f = bajar(cache, plantilla.format(z=zoom, x=i, y=j), ext=ext, obligatoria=False, intentos=2)
            if not f:
                continue
            todo[(j - y0) * 256:(j - y0 + 1) * 256, (i - x0) * 256:(i - x0 + 1) * 256] = np.asarray(Image.open(f).convert('RGB').resize((256, 256)))
            hay += 1
            distintas.add(hashlib.sha1(f.read_bytes()).hexdigest())
    if not hay or (hay > 3 and len(distintas) == 1):
        return None
    u = np.clip(((tx - x0) * 256).astype(int), 0, todo.shape[1] - 1)
    v = np.clip(((ty - y0) * 256).astype(int), 0, todo.shape[0] - 1)
    return Image.fromarray(todo[v][:, u])


# ------------------------------------------------------------------ terreno
def terreno(lugar, cache, datos):
    """Rejilla de 1 m, fila 0 al sur, en datos/terreno.npz."""
    medio = math.ceil(medio_descarga(lugar))
    n = 2 * medio + 1
    s, o, nn, e = lugar.plano.caja(medio + 0.5)
    z = None
    en_eeuu = any(a <= lugar.plano.lat0 <= b and c <= lugar.plano.lon0 <= d for a, b, c, d in ((24, 50, -125, -66), (51, 72, -170, -129), (18, 23, -161, -154), (17, 19, -68, -64)))
    if en_eeuu:
        f = bajar(cache, 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage', ext='tif', obligatoria=False,
                  parametros={'bbox': f'{o},{s},{e},{nn}', 'bboxSR': 4326, 'imageSR': 4326, 'size': f'{n},{n}', 'format': 'tiff', 'pixelType': 'F32', 'interpolation': 'RSP_BilinearInterpolation', 'f': 'image'})
        if f:
            a = np.asarray(Image.open(f), np.float32)[::-1]
            if a.shape == (n, n) and np.isfinite(a).all() and a.min() > -500 and a.max() < 9000:
                z, de, lic = a, 'USGS 3DEP (altitud NAVD88, hoy)', LIC_3DEP
    if z is None:
        zoom = 15
        xs = np.arange(-medio, medio + 1.0)
        lats = lugar.plano.lat0 + xs / lugar.plano.mlat
        lons = lugar.plano.lon0 + xs / lugar.plano.mlon
        tx = (lons + 180) / 360 * 2 ** zoom * 256
        ty = (1 - np.arcsinh(np.tan(np.radians(lats))) / math.pi) / 2 * 2 ** zoom * 256
        teselas = {}

        def alt(px, py):
            k = (px // 256, py // 256)
            if k not in teselas:
                f = bajar(cache, f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{zoom}/{k[0]}/{k[1]}.png', ext='png')
                c = np.asarray(Image.open(f).convert('RGB'), np.float32)
                teselas[k] = c[..., 0] * 256 + c[..., 1] + c[..., 2] / 256 - 32768
            return teselas[k][py % 256, px % 256]

        z = np.zeros((n, n), np.float32)
        for j, y in enumerate(ty - 0.5):
            for i, x in enumerate(tx - 0.5):
                x0, y0 = int(x), int(y)
                fx, fy = x - x0, y - y0
                z[j, i] = ((alt(x0, y0) * (1 - fx) + alt(x0 + 1, y0) * fx) * (1 - fy) + (alt(x0, y0 + 1) * (1 - fx) + alt(x0 + 1, y0 + 1) * fx) * fy)
        de, lic = 'Terrain Tiles (AWS), resolución de decenas de metros', LIC_TERRARIUM
    np.savez_compressed(datos / 'terreno.npz', z=z.astype(np.float32), x0=-medio, y0=-medio)
    return {'que': 'terreno', 'fuente': de, 'licencia': lic, 'aviso': 'Relieve de hoy: el de la fecha pedida puede haber sido otro.'}


# ------------------------------------------------------------------ OpenStreetMap y OpenHistoricalMap
def consulta(caja):
    b = ','.join(f'{v:.7f}' for v in caja)
    filtros = ['way["building"]', 'relation["building"]', 'way["highway"]', 'relation["highway"]["area"="yes"]', 'way["natural"]', 'relation["natural"]', 'way["waterway"]',
               'way["landuse"]', 'relation["landuse"]', 'way["leisure"]', 'relation["leisure"]', 'way["amenity"]', 'way["place"="square"]', 'way["man_made"]', 'way["historic"]',
               'node["natural"="tree"]', 'way["natural"="tree_row"]', 'node["historic"]', 'node["man_made"]', 'node["amenity"="fountain"]']
    return '[out:json][timeout:90];(' + ''.join(f'{f}({b});' for f in filtros) + ');out geom;'


def osm(lugar, cache, datos):
    caja = lugar.plano.caja(medio_descarga(lugar))
    d = json_de(cache, 'https://overpass-api.de/api/interpreter', datos={'data': consulta(caja)})
    escribir(datos / 'osm.json', d, None)
    h = json_de(cache, 'https://overpass-api.openhistoricalmap.org/api/interpreter', datos={'data': consulta(caja)}, obligatoria=False)
    escribir(datos / 'ohm.json', h or {'elements': []}, None)
    return [{'que': 'planta de hoy', 'fuente': f'OpenStreetMap ({len(d["elements"])} elementos, consulta de {d.get("osm3s", {}).get("timestamp_osm_base", "?")[:10]})', 'licencia': LIC_OSM,
             'aviso': 'Sirve para situar, no prueba cómo era.'},
            {'que': 'historia', 'fuente': f'OpenHistoricalMap ({len((h or {}).get("elements", []))} elementos)' if h else 'OpenHistoricalMap no ha contestado', 'licencia': LIC_OHM}]


# ------------------------------------------------------------------ catálogos municipales e inventarios propios
def municipales(lugar, cache, datos):
    s, o, n, e = lugar.plano.caja(medio_descarga(lugar))
    edificios, arboles, hechas = [], [], []
    for c in catalogos(lugar):
        ed = c.get('edificios')
        if ed:
            donde = ed['donde'].format(s=f'{s:.6f}', o=f'{o:.6f}', n=f'{n:.6f}', e=f'{e:.6f}')
            d = json_de(cache, ed['url'], parametros={'$where': donde, '$limit': 50000}, obligatoria=False)
            for f in (d or {}).get('features', []):
                p, g = f.get('properties', {}), f.get('geometry') or {}
                anillos = g.get('coordinates', [])
                anillos = [x[0] for x in anillos] if g.get('type') == 'MultiPolygon' else anillos[:1]
                alto = float(p.get(ed['alto']) or 0) * (0.3048 if ed.get('alto_en_pies') else 1)
                for k, a in enumerate(anillos):
                    edificios.append({'id': f'{ed["id"]}:{p.get(ed["id"])}' + (f'/{k}' if k else ''), 'anillo': [[lat, lon] for lon, lat in (q[:2] for q in a)],
                                      'ano': p.get(ed['ano']), 'alto': round(alto, 2) or None, 'fuente': ed['nombre']})
            hechas.append({'que': 'edificios', 'fuente': f'{ed["nombre"]} ({len((d or {}).get("features", []))})', 'enlace': ed['enlace'], 'licencia': c['licencia']})
        for ar in c.get('arboles', []):
            v = dict(s=f'{s:.6f}', o=f'{o:.6f}', n=f'{n:.6f}', e=f'{e:.6f}')
            d = json_de(cache, ar['url'], parametros={'$where': ar['donde'].format(**v), '$limit': 50000}, obligatoria=False)
            for p in d or []:
                try:
                    if not (s <= float(p[ar['lat']]) <= n and o <= float(p[ar['lon']]) <= e):
                        continue
                    arboles.append({'lat': float(p[ar['lat']]), 'lon': float(p[ar['lon']]), 'especie': p.get(ar['especie']),
                                    'diametro_m': round(float(p.get(ar['diametro_pulgadas']) or 0) * 0.0254, 3) or None,
                                    'inventario': ar.get('ano_inventario'), 'fuente': ar['nombre'], 'error_m': ar.get('error_posicion_m', 0)})
                except (KeyError, ValueError):
                    continue
            hechas.append({'que': 'árboles', 'fuente': f'{ar["nombre"]} ({sum(1 for x in arboles if x["fuente"] == ar["nombre"])})', 'enlace': ar['enlace'], 'licencia': c['licencia']})
    for inv in lugar.extra.get('inventario_arboles', []):
        texto = lugar.ruta(inv['fichero']).read_text(encoding='utf-8-sig')
        filas = list(csv.DictReader(io.StringIO(texto)))
        for p in filas:
            arboles.append({'lat': float(p[inv.get('lat', 'lat')]), 'lon': float(p[inv.get('lon', 'lon')]), 'especie': p.get(inv.get('especie', 'especie')),
                            'diametro_m': float(p.get(inv.get('diametro_m', 'diametro_m')) or 0) or None, 'plantado': p.get(inv.get('plantado', 'plantado')),
                            'inventario': inv.get('ano'), 'fuente': inv.get('nombre', inv['fichero']), 'error_m': inv.get('error_posicion_m', 0)})
        hechas.append({'que': 'árboles', 'fuente': f'{inv.get("nombre", inv["fichero"])} ({len(filas)})', 'licencia': inv.get('licencia', 'la que indique quien aporta el fichero')})
    escribir(datos / 'municipal.json', {'edificios': edificios, 'arboles': arboles}, None)
    return hechas


# ------------------------------------------------------------------ aéreas
def aereas(lugar, cache, datos):
    """Aéreas y mapas cercanos a la fecha. Baja las que tienen servicio abierto y apunta todas."""
    lista, a, b = [], *lugar.margen
    carpeta = datos / 'aereas'
    carpeta.mkdir(exist_ok=True)
    medio = math.ceil(medio_descarga(lugar))
    for c in catalogos(lugar):
        for x in c.get('aereas', []):
            item = {'ano': x['ano'], 'autor': x['autor'], 'licencia': c['licencia'], 'enlace': x['teselas'], 'en_margen': a <= x['ano'] <= b}
            if item['en_margen'] and lugar.extra.get('descargar_aereas', True):
                im = mosaico(cache, x['teselas'], x['zoom'], lugar.plano, medio, 4)
                if im:
                    f = carpeta / f'aerea_{x["ano"]}.png'
                    im.save(f)
                    item.update(fichero=f.name, medio_m=medio)
                else:
                    item['sin_descargar'] = 'el servicio no ha dado imágenes'
                    print(f'  aérea de {x["ano"]}: el servicio no ha dado imágenes')
            lista.append(item)
    for x in lugar.extra.get('aereas', []):
        s, o, n, e = x['caja']
        im = Image.open(lugar.ruta(x['fichero'])).convert('RGB')
        (x0, y0), (x1, y1) = lugar.plano.xy(s, o), lugar.plano.xy(n, e)
        k = im.width / (x1 - x0), im.height / (y1 - y0)
        lado = medio * 8
        im = im.crop((int((-medio - x0) * k[0]), int((y1 - medio) * k[1]), int((medio - x0) * k[0]), int((y1 + medio) * k[1]))).resize((lado, lado))
        f = carpeta / f'aerea_{x.get("ano", "propia")}_propia.png'
        im.save(f)
        lista.append({'ano': x.get('ano'), 'autor': x.get('autor', 'aportada'), 'licencia': x.get('licencia', 'la que indique quien la aporta'), 'fichero': f.name,
                      'medio_m': medio, 'en_margen': a <= int(x.get('ano', 0)) <= b})
    # catálogo público de ArcGIS Online: servicios de imagen con un año del margen en el título que cubran el punto
    s, o, n, e = lugar.plano.caja(medio)
    d = json_de(cache, 'https://www.arcgis.com/sharing/rest/search', obligatoria=False,
                parametros={'q': '(aerial OR ortho OR imagery OR orthophoto) AND (type:"Image Service" OR type:"Map Service")', 'bbox': f'{o},{s},{e},{n}', 'num': 100, 'f': 'json'})
    for r in (d or {}).get('results', []):
        anos = [int(y) for y in re.findall(r'(?<!\d)(19\d\d)(?!\d)', r.get('title', ''))]
        ext = r.get('extent') or []
        # solo coberturas locales (menos de 3 grados): las mundiales son de hoy
        if not anos or not any(a <= y <= b for y in anos) or len(ext) != 2 or ext[1][0] - ext[0][0] > 3:
            continue
        lista.append({'ano': min(y for y in anos if a <= y <= b), 'autor': r.get('owner'), 'titulo': r.get('title'), 'enlace': r.get('url'),
                      'licencia': re.sub(r'<[^>]+>', ' ', r.get('licenseInfo') or 'sin indicar').strip()[:300], 'en_margen': True, 'sin_descargar': 'revisar su licencia antes de usarlo'})
    # mapas topográficos históricos del USGS (dominio público)
    t = json_de(cache, 'https://tnmaccess.nationalmap.gov/api/v1/products', obligatoria=False,
                parametros={'datasets': 'Historical Topographic Maps', 'bbox': f'{o},{s},{e},{n}', 'max': 200, 'outputFormat': 'JSON'})
    for r in (t or {}).get('items', []):
        m = re.search(r'(18|19|20)\d\d', r.get('title', '').split('(')[0]) or re.search(r'(19\d\d)', r.get('publicationDate', ''))
        if m and a <= int(m.group(0)) <= b:
            lista.append({'ano': int(m.group(0)), 'autor': 'USGS', 'titulo': r.get('title'), 'enlace': r.get('downloadURL'), 'licencia': 'Dominio público (USGS)', 'en_margen': True, 'mapa': True})
    escribir(datos / 'aereas.json', sorted(lista, key=lambda x: str(x.get('ano'))))
    return [{'que': 'aéreas y mapas', 'fuente': f'{len(lista)} apuntadas, {sum(1 for x in lista if x.get("fichero"))} descargadas', 'licencia': 'la de cada una, en datos/aereas.json'}]


# ------------------------------------------------------------------ fotos a pie
def fotos(lugar, cache, datos):
    """Fotos de Wikimedia Commons con coordenadas cerca del sitio: se apuntan las del margen. No se usan como textura."""
    lat, lon = lugar.plano.lat0, lugar.plano.lon0
    d = json_de(cache, 'https://commons.wikimedia.org/w/api.php', obligatoria=False,
                parametros={'action': 'query', 'format': 'json', 'generator': 'geosearch', 'ggscoord': f'{lat}|{lon}', 'ggsradius': int(min(10000, lugar.radio + 100)), 'ggslimit': 500,
                            'ggsnamespace': 6, 'prop': 'imageinfo', 'iiprop': 'url|extmetadata', 'iiextmetadatafilter': 'DateTimeOriginal|LicenseShortName|Artist'})
    a, b = lugar.margen
    lista = []
    for p in ((d or {}).get('query', {}).get('pages') or {}).values():
        ii = (p.get('imageinfo') or [{}])[0]
        m = ii.get('extmetadata', {})
        cuando = re.sub(r'<[^>]+>', '', str(m.get('DateTimeOriginal', {}).get('value', '')))
        y = re.search(r'(18|19|20)\d\d', cuando)
        if y and a <= int(y.group(0)) <= b:
            lista.append({'titulo': p.get('title'), 'fecha': cuando.strip()[:40], 'autor': re.sub(r'<[^>]+>', '', str(m.get('Artist', {}).get('value', ''))).strip()[:80],
                          'licencia': m.get('LicenseShortName', {}).get('value', 'sin indicar'), 'enlace': ii.get('descriptionurl')})
    for x in lugar.extra.get('fotos', []):
        lista.append(dict(x, titulo=x.get('titulo', x.get('fichero'))))
    escribir(datos / 'fotos.json', sorted(lista, key=lambda x: str(x.get('fecha'))))
    return [{'que': 'fotos a pie', 'fuente': f'{len(lista)} del margen (Wikimedia Commons y aportadas)', 'licencia': 'la de cada una, en datos/fotos.json'}]


def recoger(lugar):
    datos = lugar.carpeta / 'datos'
    datos.mkdir(parents=True, exist_ok=True)
    cache = lugar.carpeta / 'datos' / 'crudo'
    hechas = [terreno(lugar, cache, datos)]
    print('  terreno:', hechas[0]['fuente'])
    for paso in (osm, municipales, aereas, fotos):
        r = paso(lugar, cache, datos)
        for x in r:
            print(f'  {x["que"]}: {x["fuente"]}')
        hechas += r
    escribir(datos / 'fuentes.json', hechas)
    if not (datos / 'osm.json').exists():
        raise ErrorLugar('No hay datos de OpenStreetMap')
