"""Baja de Digital Commonwealth las aéreas del North End (1975-1988) y las apunta en datos/investigacion/fotos_mercator.json.

    python -X utf8 tools/fotos_dc.py <dc_vistos.json>
"""
import json
import re
import sys
from pathlib import Path

import requests

R = Path(__file__).resolve().parents[1]
F = Path(r'D:\dev\fotos-epoca\boston-1981')
S = requests.Session()
S.headers['User-Agent'] = 'map-research/1.0'
QUIERO = re.compile(r'^(Aerial photo of Boston|Aerial photograph of Boston|Aerial view of the North End|Aerial photo of Charlestown|Aerial views of North End|'
                    r'North End waterfront|N End |John F\. Fitzgerald plaque|Central Artery from|Central Artery, Quincy)')


def nombre(a, ano, i):
    t = re.sub(r'[^a-z0-9]+', '_', a['title_info_primary_tsi'].lower()).strip('_')[:50]
    return f'{ano}_{t}_{i.split(":")[1]}.jpg'


apuntes = []
for i, a in json.loads(Path(sys.argv[1]).read_text()).items():
    if not QUIERO.match(a.get('title_info_primary_tsi', '')) or not a.get('exemplary_image_ssi'):
        continue
    fecha = (a.get('date_tsim') or [''])[0]
    m = re.search(r'19\d\d', fecha)
    ano = m.group(0) if m else 'aproximado-1980'
    d = F / ano
    d.mkdir(parents=True, exist_ok=True)
    f = d / nombre(a, ano, i)
    if not f.exists():
        r = S.get(f'https://iiif.digitalcommonwealth.org/iiif/2/{a["exemplary_image_ssi"]}/full/!3000,3000/0/default.jpg', timeout=120)
        if r.status_code != 200 or r.content[:2] != b'\xff\xd8':
            print(r.status_code, i, a['title_info_primary_tsi'])
            continue
        f.write_bytes(r.content)
    apuntes.append(dict(fichero=str(f), titulo=a['title_info_primary_tsi'], fecha=fecha, autor='; '.join(a.get('name_tsim') or []),
                        archivo=a.get('institution_name_ssi', '') + ' (Digital Commonwealth)',
                        licencia='; '.join(a.get('license_ss') or a.get('rights_ss') or []),
                        enlace=f'https://www.digitalcommonwealth.org/search/{i}', ensena='aérea o vista del North End y sus muelles'))
(R / 'datos/investigacion').mkdir(parents=True, exist_ok=True)
(R / 'datos/investigacion/fotos_mercator.json').write_text(json.dumps(apuntes, ensure_ascii=False, indent=1), encoding='utf-8')
print(len(apuntes), 'fotos')
