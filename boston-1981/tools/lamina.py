"""Pinta capas encima de la aérea, en metros locales.

    from lamina import Lamina
    l = Lamina(x0, y0, x1, y1, escala=2)        # píxeles por metro
    l.linea(puntos, color, ancho); l.poligono(puntos, color, ancho, relleno=alfa); l.texto((x, y), 'texto')
    l.guardar('ruta.jpg')

Línea de órdenes (aérea con rejilla de 50 m y, si se pide, edificios.json):
    python -X utf8 tools/lamina.py salida.jpg x0 y0 x1 y1 [escala] [--edificios] [--osm]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[1]
B = R / 'datos/base'


def fuente(t):
    try:
        return ImageFont.truetype('arial.ttf', t)
    except OSError:
        return ImageFont.load_default()


class Lamina:
    def __init__(self, x0, y0, x1, y1, escala=2.0, fondo='orto_2013', apagar=0.0):
        m = json.loads((B / f'{fondo}.json').read_text(encoding='utf-8'))
        im = Image.open(B / f'{fondo}.jpg')
        r = m['res']
        caja = (int((x0 - m['x0']) / r), int((m['y1'] - y1) / r), int((x1 - m['x0']) / r), int((m['y1'] - y0) / r))
        self.x0, self.y1, self.e = x0, y1, escala
        self.im = im.crop(caja).resize((int((x1 - x0) * escala), int((y1 - y0) * escala)), Image.LANCZOS).convert('RGB')
        if apagar:
            self.im = Image.blend(self.im, Image.new('RGB', self.im.size, (255, 255, 255)), apagar)
        self.d = ImageDraw.Draw(self.im, 'RGBA')

    def px(self, puntos):
        return [((x - self.x0) * self.e, (self.y1 - y) * self.e) for x, y in puntos]

    def linea(self, puntos, color, ancho=2):
        self.d.line(self.px(puntos), fill=color, width=ancho, joint='curve')

    def poligono(self, puntos, color, ancho=1, relleno=0):
        p = self.px(puntos)
        if relleno:
            self.d.polygon(p, fill=tuple(color[:3]) + (relleno,))
        self.d.line(p + p[:1], fill=color, width=ancho)

    def texto(self, punto, texto, color=(255, 255, 0), tam=12, borde=(0, 0, 0), centrado=True):
        x, y = self.px([punto])[0]
        f = fuente(tam)
        if centrado:
            x -= self.d.textlength(texto, font=f) / 2
            y -= tam / 2
        self.d.text((x, y), texto, fill=color, font=f, stroke_width=2, stroke_fill=borde)

    def rejilla(self, paso=50, color=(255, 255, 255, 110)):
        x1, y0 = self.x0 + self.im.width / self.e, self.y1 - self.im.height / self.e
        for x in np.arange(np.ceil(self.x0 / paso) * paso, x1, paso):
            self.linea([(x, y0), (x, self.y1)], color, 1)
            self.texto((x, self.y1 - 8 / self.e), f'{x:.0f}', tam=11)
        for y in np.arange(np.ceil(y0 / paso) * paso, self.y1, paso):
            self.linea([(self.x0, y), (x1, y)], color, 1)
            self.texto((self.x0 + 18 / self.e, y), f'{y:.0f}', tam=11)

    def guardar(self, ruta, calidad=88):
        self.im.save(ruta, quality=calidad)


if __name__ == '__main__':
    a = [v for v in sys.argv[1:] if not v.startswith('--')]
    l = Lamina(*map(float, a[1:5]), escala=float(a[5]) if len(a) > 5 else 2.0)
    if '--edificios' in sys.argv:
        for e in json.loads((R / 'datos/edificios.json').read_text(encoding='utf-8')):
            l.poligono(e['p'], (255, 220, 0, 255) if e['existia_1981'] else (255, 40, 40, 255), 2)
            l.texto(np.mean(e['p'], axis=0), str(e['id']), tam=10)
    if '--osm' in sys.argv:
        import geo
        for el in json.loads((B / 'osm_hoy.json').read_text(encoding='utf-8'))['elements']:
            t = el.get('tags', {})
            if el['type'] == 'way' and 'highway' in t and 'geometry' in el:
                p = [geo.a_local(g['lat'], g['lon']) for g in el['geometry']]
                l.linea(p, (0, 220, 255, 200), 2)
                if 'name' in t:
                    l.texto(p[len(p) // 2], t['name'], (150, 240, 255), 11)
    l.rejilla()
    l.guardar(a[0])
