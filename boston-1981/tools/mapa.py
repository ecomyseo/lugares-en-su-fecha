"""El mapa aéreo del escenario: referencia/mapa_aereo_1981.jpg.

    python -X utf8 tools/mapa.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
from autopista import EJE, ANCHO, PUENTE  # noqa: E402
from lamina import Lamina, fuente  # noqa: E402

X0, Y0, X1, Y1, E = -640, -900, 560, 520, 2.85


def main():
    l = Lamina(X0, Y0, X1, Y1, escala=E, fondo='orto_2013', apagar=.28)
    eds = json.loads((R / 'datos/edificios.json').read_text(encoding='utf-8'))
    col = dict(epoca=(30, 110, 220), tasacion=(235, 180, 30), supuesto=(235, 100, 30), despues=(200, 30, 30))
    cuenta = dict.fromkeys(col, 0)
    for e in eds:
        if not e['existia_1981']:
            k = 'despues'
        elif e['pieza'] == 'historicos' or 'fotos de' in (e['prueba'] or ''):
            k = 'epoca'
        elif e['ano']:
            k = 'tasacion'
        else:
            k = 'supuesto'
        cuenta[k] += 1
        l.poligono(e['p'], col[k] + (255,), 2, 0 if k == 'despues' else 150)

    # Central Artery y puente de Charlestown de 1981
    banda = LineString(EJE).buffer(ANCHO / 2, cap_style='flat')
    l.poligono(list(banda.exterior.coords), (30, 90, 55, 255), 3, 190)
    l.linea(PUENTE, (90, 90, 90, 255), int(20 * E))

    # calles
    calles = json.loads((R / 'datos/suelo/calles.json').read_text(encoding='utf-8'))
    mejor = {}
    for c in calles:
        if c['nombre'] and c['tipo'] != 'service':
            n = LineString(c['eje']).length
            if n > mejor.get(c['nombre'], (0, None))[0]:
                mejor[c['nombre']] = (n, c['eje'])
    from PIL import Image, ImageDraw
    for nombre, (largo, eje) in mejor.items():
        linea = LineString(eje)
        q = linea.interpolate(.5, normalized=True)
        if not (X0 + 30 < q.x < X1 - 30 and Y0 + 30 < q.y < 60) or largo < 45:
            continue
        a, b = linea.interpolate(max(linea.length / 2 - 8, 0)), linea.interpolate(min(linea.length / 2 + 8, linea.length))
        ang = np.degrees(np.arctan2(b.y - a.y, b.x - a.x))
        if ang > 90:
            ang -= 180
        if ang < -90:
            ang += 180
        f = fuente(19)
        w = int(l.d.textlength(nombre, font=f)) + 8
        t = Image.new('RGBA', (w, 28), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((4, 2), nombre, font=f, fill=(20, 20, 20), stroke_width=3, stroke_fill=(255, 255, 255))
        t = t.rotate(ang, expand=True, resample=Image.BICUBIC)
        x, y = l.px([(q.x, q.y)])[0]
        l.im.paste(t, (int(x - t.width / 2), int(y - t.height / 2)), t)

    sitios = [('Casa de Paul Revere', (80, -540), (190, -505)), ('North Square', (90, -532), (190, -470)), ('Old North Church', (15, -257), (-110, -235)),
              ("Copp's Hill Burying Ground", (-90, -170), (-210, -130)), ('Paul Revere Mall', (60, -310), (190, -300)), ("St. Stephen's", (154, -362), (260, -385)),
              ("St. Leonard's", (28, -431), (-90, -450)), ('CAMPO PUOPOLO', (0, -25), (-20, 45)), ('Langone Park', (-105, -15), (-175, 30)),
              ('Central Lincoln Wharf', (240, -200), (390, -90)), ('USS CONSTITUTION', (-159, 424), (-90, 470)), ('USS Cassin Young', (10, 397), (110, 440)),
              ('Charlestown Navy Yard', (120, 380), (240, 350)), ('CENTRAL ARTERY (elevada)', (-312, -490), (-450, -560)),
              ('Puente de Charlestown', (-440, 30), (-300, 110)), ('PUERTO', (330, 130), (330, 130))]
    for nombre, p, t in sitios:
        if p != t:
            l.linea([p, t], (255, 255, 255, 255), 3)
            x, y = l.px([p])[0]
            l.d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(255, 40, 40), outline=(255, 255, 255), width=2)
        l.texto(t, nombre, (255, 255, 255), 27)

    d = l.d
    d.rectangle((20, 20, 1150, 330), fill=(255, 255, 255, 230), outline=(0, 0, 0))
    d.text((40, 32), 'Boston, North End, 1981', font=fuente(58), fill=(0, 0, 0))
    filas = [('epoca', 'con foto o documento de época'), ('tasacion', 'año de construcción de la tasación (dato de hoy)'),
             ('supuesto', 'sin año: supuesto'), ('despues', 'de después de 1981: no se construye')]
    for i, (k, texto) in enumerate(filas):
        y = 110 + i * 40
        d.rectangle((42, y, 78, y + 28), fill=col[k] + (150 if k != 'despues' else 0,), outline=col[k], width=3)
        d.text((92, y), f'{texto} ({cuenta[k]})', font=fuente(27), fill=(0, 0, 0))
    d.text((40, 282), 'Fondo: ortofoto MassGIS/USGS 2013-2014, solo para situar. Autopista: trazado supuesto.', font=fuente(23), fill=(60, 60, 60))
    # escala y norte
    x, y = 60, l.im.height - 60
    d.line((x, y, x + 100 * E, y), fill=(255, 255, 255), width=8)
    d.text((x, y - 40), '100 m', font=fuente(30), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    d.text((l.im.width - 90, 30), 'N ↑', font=fuente(48), fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    (R / 'referencia').mkdir(exist_ok=True)
    l.guardar(str(R / 'referencia/mapa_aereo_1981.jpg'), 90)
    print(l.im.size, cuenta)


if __name__ == '__main__':
    main()
