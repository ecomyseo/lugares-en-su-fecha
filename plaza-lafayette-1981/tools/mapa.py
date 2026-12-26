"""referencia/mapa_aereo_1981.jpg (±220 m, aérea de 1978 con todo colocado y rotulado) y datos/revision/cuadros.json.

Uso: python -I mapa.py
Árboles y demás piezas salen de salida/*/instancias.json.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
MEDIO, E = 220, 8                       # metros a cada lado, píxeles por metro
im = Image.open(RAIZ / 'referencia' / 'aerea_1978.jpg').crop(((600 - MEDIO) * 2, (600 - MEDIO) * 2,
                                                             (600 + MEDIO) * 2, (600 + MEDIO) * 2))
im = im.resize((2 * MEDIO * E, 2 * MEDIO * E), Image.BICUBIC).convert('RGB')
d = ImageDraw.Draw(im)
letra = ImageFont.truetype('arial.ttf', 20)
grande = ImageFont.truetype('arialbd.ttf', 30)


def px(x, y):
    return (x + MEDIO) * E, (MEDIO - y) * E


def rotulo(x, y, texto, f=letra, color=(255, 255, 255)):
    d.text(px(x, y), texto, font=f, fill=color, anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))


COLOR = {'cesped': (60, 220, 60), 'tierra': (210, 150, 80), 'senda': (255, 255, 200), 'ladrillo': (255, 110, 80),
         'asfalto': (120, 160, 255), 'parterre': (0, 150, 60), 'via': (255, 0, 255)}
for tipo, polis in json.load(open(RAIZ / 'datos' / 'suelo' / 'poligonos.json')).items():
    if tipo in COLOR:
        for g in polis:
            for anillo in g['coordinates']:
                d.line([px(*p) for p in anillo], fill=COLOR[tipo], width=2)
for r in json.load(open(RAIZ / 'datos' / 'edificios.json', encoding='utf-8')):
    d.line([px(*p) for p in r['p'] + r['p'][:1]], fill=(255, 230, 0) if r['existia_1981'] else (255, 60, 60), width=3)
    c = np.mean(r['p'], axis=0)
    if np.abs(c).max() < MEDIO - 15:
        texto = r['nombre'][:28] or (r['numero'] + ' ' + r['calle']).strip()
        if not r['existia_1981']:
            texto = f"(posterior, {r['ano']})"
        rotulo(*c, f"{texto}\n{r['alto']:.0f} m" if texto else f"{r['alto']:.0f} m")
puntos = {}
for f in sorted((RAIZ / 'salida').glob('*/instancias.json')):
    if f.parent.name in ('suelo', 'fondo', 'comun', 'edificios'):
        continue
    j = json.load(open(f, encoding='utf-8'))
    for malla, lista in j.get('instancias', j).items():
        for i in lista:
            if isinstance(i, list) and (i[0], i[1]) != (0, 0) and max(abs(i[0]), abs(i[1])) < MEDIO:
                x, y = px(i[0], i[1])
                d.ellipse((x - 6, y - 6, x + 6, y + 6), outline=(0, 255, 255), width=3)
                puntos.setdefault(f.parent.name, []).append(malla)
for x, y, t in ((0, 8, 'Henry Clay'), (-43, 17, 'McDonogh'), (43, -3, 'Franklin')):
    rotulo(x, y, t)
for x, y, t in ((-68, 25, 'St. Charles Ave\n(tranvía)'), (60, 15, 'Camp St'), (14, 60, 'North Maestri'),
                (-12, -60, 'South Maestri'), (150, 108, 'Poydras St'), (-120, 18, 'Lafayette St')):
    rotulo(x, y, t, grande, (150, 210, 255))
for v in range(-200, 201, 50):
    d.line([px(v, -MEDIO), px(v, MEDIO)], fill=(200, 200, 200), width=1)
    d.line([px(-MEDIO, v), px(MEDIO, v)], fill=(200, 200, 200), width=1)
    d.text(px(v + 1, MEDIO - 1), f'x {v}', font=letra, fill=(255, 255, 255))
    d.text(px(-MEDIO + 1, v - 1), f'y {v}', font=letra, fill=(255, 255, 255))
d.text((20, 40), 'Lafayette Square, Nueva Orleans, 1981. Fondo: aérea USGS de 1978. Amarillo: edificios de 1981; '
       'rojo: posteriores; cian: piezas colocadas.', font=grande, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
im.save(RAIZ / 'referencia' / 'mapa_aereo_1981.jpg', quality=88)

# cuadros de 50 m sobre las manzanas de la plaza: con aérea de 3 m por píxel, el suelo no se puede dar por comprobado
cuadros = [{'id': f'x{x}_y{y}', 'x0': x, 'y0': y, 'x1': x + 50, 'y1': y + 50, 'estado': 'sin prueba',
            'nota': 'puesto con el plano de hoy; la aérea de 1978 solo confirma manzanas y masas de árboles'}
           for x in range(-150, 150, 50) for y in range(-150, 150, 50)]
(RAIZ / 'datos' / 'revision').mkdir(parents=True, exist_ok=True)
json.dump(cuadros, open(RAIZ / 'datos' / 'revision' / 'cuadros.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('piezas en el mapa', {k: len(v) for k, v in puntos.items()}, 'cuadros', len(cuadros))
