"""datos/base/cambios_1981.json: correcciones por edificio (clave STRUCT_ID de MassGIS) que edificios.py aplica al final.

    python -X utf8 tools/cambios.py && python -X utf8 tools/edificios.py
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1]
CAMBIOS = {  # id de edificios.json: campos
    1313: dict(pieza='historicos', nombre='Casa Pierce-Hichborn', numero='29', prueba='Clio: 29 North Square, ladrillo, al sur del patio de Revere'),
    1224: dict(pieza='historicos', nombre="Mariners' House", numero='11', prueba="Clio: 11 North Square, con cúpula"),
    1317: dict(pieza='historicos', nombre='15-17 North Square (medianera de la casa de Revere)'),
    1311: dict(pieza='barrio', nombre=None),
    657: dict(existia_1981=True, nombre='Central eléctrica de Lincoln Wharf', pieza='muelles',
              prueba='fotos de 1975 (Boston Public Library, fotos_olmsted.json); reconvertida en viviendas en 1987'),
}

eds = {e['id']: e for e in json.loads((R / 'datos/edificios.json').read_text(encoding='utf-8'))}
f = R / 'datos/base/cambios_1981.json'
d = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
for i, c in CAMBIOS.items():
    d[eds[i]['struct']] = c
f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
print(len(d), 'correcciones')
