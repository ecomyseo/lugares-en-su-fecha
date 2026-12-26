"""Superpone todos los temas sobre la ortofoto de 23/01/1995, por recortes, para revisarlos.

    python revisar_superposicion.py x0 y0 x1 y1 escala salida.png [temas,...]

Coordenadas en metros locales (geo.py).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from geo import a_local, local_a_pixel, transformacion

RAIZ = Path(__file__).resolve().parents[1]
COLORES = {
    'museo': (255, 255, 0), 'zoo': (255, 128, 0), 'teatro_y_parque': (0, 255, 255),
    'golf_y_arboles': (0, 255, 0), 'lago': (60, 140, 255), 'tren': (255, 0, 255),
    'base': (255, 255, 255),
}


def lee(ruta):
    return json.loads((RAIZ / ruta).read_text(encoding='utf-8'))


def geometria(e):
    """[(tipo, [(x, y), ...])] de un elemento en lat/lon."""
    salida = []
    for clave, tipo in (('poligono', 'P'), ('linea', 'L')):
        if e.get(clave):
            salida.append((tipo, [a_local(p[0], p[1]) for p in e[clave]]))
    for linea in e.get('lineas') or []:
        puntos = linea.get('linea') or linea.get('puntos') if isinstance(linea, dict) else linea
        if puntos:
            salida.append(('L', [a_local(p[0], p[1]) for p in puntos]))
    if not salida and e.get('lat') is not None:
        salida.append(('p', [a_local(e['lat'], e['lon'])]))
    return salida


def capas(temas):
    for tema in temas:
        if tema == 'tren':
            for t in lee('datos/tren_1994.json')['tramos']:
                yield tema, t['id'], 'L', [tuple(p) for p in t['xy']], 'si' if t['seguro'] else 'dudoso'
            continue
        datos = lee(f'datos/investigacion/{tema}.json')
        for e in datos if isinstance(datos, list) else datos['elementos']:
            if tema == 'base' and e['id'] in ('base_orto_1995', 'base_orto_1983', 'base_terreno', 'base_vectores_hoy'):
                continue
            for tipo, pts in geometria(e):
                yield tema, e['id'], tipo, pts, e.get('estado_1994')


def pinta(x0, y0, x1, y1, escala, salida, temas, rotulos=True):
    orto = Image.open(RAIZ / 'datos/base/orto_1995_gris.png').convert('RGB')
    res = transformacion()['res']
    c0, f0 = local_a_pixel(x0, y1)
    c1, f1 = local_a_pixel(x1, y0)
    img = orto.crop((int(c0), int(f0), int(c1), int(f1)))
    img = img.resize((int((x1 - x0) * escala), int((y1 - y0) * escala)), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    letra = ImageFont.truetype('arial.ttf', 11)

    def p(q):
        return ((q[0] - x0) * escala, (y1 - q[1]) * escala)

    for tema, ident, tipo, pts, estado in capas(temas):
        if not any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts):
            continue
        color = COLORES[tema] if estado != 'no' else (255, 0, 0)
        q = [p(v) for v in pts]
        if tipo == 'P':
            d.line(q + q[:1], fill=color, width=1)
        elif tipo == 'L':
            d.line(q, fill=color, width=1)
        else:
            d.ellipse((q[0][0] - 3, q[0][1] - 3, q[0][0] + 3, q[0][1] + 3), outline=color, width=2)
        if rotulos and not ident.startswith(('via_', 'golf_senda', 'golf_bunker')):
            cx = sum(v[0] for v in q) / len(q)
            cy = sum(v[1] for v in q) / len(q)
            d.text((cx + 3, cy - 5), ident[:26], fill=color, font=letra, stroke_width=2, stroke_fill=(0, 0, 0))
    img.save(salida)
    assert res > 0


if __name__ == '__main__':
    a = sys.argv[1:]
    pinta(*map(float, a[:5]), a[5], a[6].split(',') if len(a) > 6 else list(COLORES))
