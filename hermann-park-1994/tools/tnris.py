"""Lista los recursos de TxGIO (antes TNRIS) que caen en las cuadrículas de Hermann Park.

Uso: python tools/tnris.py
"""
import re

import requests

S = requests.Session()
S.headers['User-Agent'] = 'map-research/1.0'
COLECCIONES = {
    'lidar_hcfcd_2001': '3dbe699f-1ba5-445b-b291-28390ae4f32d',
    'top_doqq_1995': '85d8fb09-cc72-442f-9b44-287ed8079dbc',
    'hgac_2000a': '338b3ade-2807-4a28-bbaf-73b50cecca7f',
    'nhap_1981_83': 'e732df59-8e00-4661-b43e-3184bb71a326',
}

for nombre, cid in COLECCIONES.items():
    url = f'https://api.tnris.org/api/v1/resources?collection_id={cid}&limit=1000'
    while url:
        d = S.get(url, timeout=120).json()
        for r in d['results']:
            if re.search(r'29952(1|2)', r['resource'].rsplit('/', 1)[-1]):
                print(nombre, r['resource'], r['filesize'], r['resource_type_abbreviation'], r['area_type_name'])
        url = d['next']
