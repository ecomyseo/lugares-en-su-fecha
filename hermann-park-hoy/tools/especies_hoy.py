"""python -X utf8 tools/especies_hoy.py : árboles observados hoy en Hermann Park (iNaturalist, datos abiertos) -> datos/base/especies_hoy.json

Sirve para situar especies, nunca como prueba de 1981 por sí solo: tools/cipreses.py lo cruza con el láser de 2001 y las aéreas.
"""
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
import geo  # noqa: E402

CAJA = dict(swlat=29.7085, swlng=-95.4010, nelat=29.7262, nelng=-95.3800)
GENEROS = ('Taxodium', 'Pinus', 'Quercus', 'Ulmus', 'Carya', 'Platanus', 'Acer', 'Liquidambar', 'Magnolia', 'Lagerstroemia', 'Celtis', 'Fraxinus', 'Salix', 'Triadica', 'Ilex',
           'Cinnamomum', 'Sabal', 'Betula', 'Populus', 'Morus', 'Koelreuteria', 'Prunus', 'Pyrus', 'Juniperus', 'Washingtonia')


def pide(g):
    q = urllib.parse.urlencode({**CAJA, 'taxon_name': g, 'iconic_taxa': 'Plantae', 'per_page': 200})
    r = urllib.request.Request('https://api.inaturalist.org/v1/observations?' + q, headers={'User-Agent': 'map-research/1.0'})
    d = json.loads(urllib.request.urlopen(r, timeout=30).read())
    sal = []
    for o in d['results']:
        t = o.get('taxon') or {}
        if not o.get('location') or not (t.get('name') or '').startswith(g):
            continue
        la, lo = map(float, o['location'].split(','))
        x, y = (round(float(v), 1) for v in geo.a_local(la, lo))
        sal.append({'especie': t.get('name'), 'lat': la, 'lon': lo, 'x': x, 'y': y, 'error_m': o.get('positional_accuracy'), 'oculta': o.get('obscured'), 'fecha': o.get('observed_on'), 'calidad': o.get('quality_grade'),
                    'nota': (o.get('description') or '')[:200], 'url': o.get('uri')})
    return g, d['total_results'], sal


with ThreadPoolExecutor(2) as ex:
    todo = list(ex.map(pide, GENEROS))
sal = [o for _, _, s in todo for o in s]
(R / 'datos/base/especies_hoy.json').write_text(json.dumps(sal, ensure_ascii=False, indent=1), encoding='utf-8')
print({g: (n, len(s)) for g, n, s in todo})
