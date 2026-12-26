"""Láminas por cuadro de 50 m: aérea oblicua de c. 1976 | juego desde la misma cámara | planta del juego | orto 2013 (solo situar).

    python -X utf8 tools/laminas_cuadros.py camara.png planta.png      (las dos imágenes salen de tools/planta.py)

camara.png: planta.py camara. planta.png: planta.py planta -400 400 -800 100 planta.png 4. Escribe datos/revision/laminas/<id>.jpg
y _visibles.json (qué parte de cada cuadro entra en la foto de 1976).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))
from cota import cota  # noqa: E402
from planta import TAM, proyecta  # noqa: E402

PX0, PX1, PY0, PY1, PE = -400, 400, -800, 100, 4
ALTO = 430
foto = Image.open(r'D:\dev\fotos-epoca\boston-1981\aproximado-1970\ca1970_aerial_view_of_the_north_end_6h440x90z.jpg').convert('RGB').resize(TAM)
juego = Image.open(sys.argv[1]).convert('RGB')
planta = Image.open(sys.argv[2]).convert('RGB')
om = json.loads((R / 'datos/base/orto_2013.json').read_text(encoding='utf-8'))
Image.MAX_IMAGE_PIXELS = None
orto = Image.open(R / 'datos/base/orto_2013.jpg')
orto.load()
salida = R / 'datos/revision/laminas'
salida.mkdir(parents=True, exist_ok=True)
visibles = {}


def z(x, y):
    return float(np.asarray(cota(x, y)).ravel()[0])


for c in json.loads((R / 'datos/revision/cuadros.json').read_text(encoding='utf-8')):
    x0, y0, x1, y1 = c['x0'], c['y0'], c['x1'], c['y1']
    lado = []
    for k in range(4):
        a, b = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)][k], [(x1, y0), (x1, y1), (x0, y1), (x0, y0)][k]
        lado += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, 9)]
    G = np.array([(x, y, z(x, y)) for x, y in lado])
    u, v, zc = proyecta(G)
    malla = np.array([(x, y, z(x, y) + 6) for x in np.linspace(x0 + 2, x1 - 2, 9) for y in np.linspace(y0 + 2, y1 - 2, 9)])
    mu, mv, mz = proyecta(malla)
    dentro = float(((mz > 20) & (mu > 30) & (mu < TAM[0] - 30) & (mv > 30) & (mv < TAM[1] - 30)).mean())
    visibles[c['id']] = round(dentro, 2)
    paneles = []
    if dentro > .15:
        caja = [u.min() - 15, v.min() - 75 * min(1.5, (u.max() - u.min()) / 250), u.max() + 15, v.max() + 10]
        caja = [max(0, int(caja[0])), max(0, int(caja[1])), min(TAM[0], int(caja[2])), min(TAM[1], int(caja[3]))]
        for im in (foto, juego):
            p = im.crop(caja)
            s = min(ALTO / p.height, 640 / p.width)
            p = p.resize((int(p.width * s), int(p.height * s)), Image.LANCZOS)
            d = ImageDraw.Draw(p)
            d.line([((a - caja[0]) * s, (b - caja[1]) * s) for a, b in zip(np.append(u, u[0]), np.append(v, v[0]))], fill=(255, 40, 40), width=1)
            paneles.append(p)
    for im, mx, my, e in ((planta, PX0, PY1, PE), (orto, om['x0'], om['y1'], 1 / om['res'])):
        p = im.crop((int((x0 - 5 - mx) * e), int((my - y1 - 5) * e), int((x1 + 5 - mx) * e), int((my - y0 + 5) * e))).resize((ALTO, ALTO), Image.LANCZOS)
        d = ImageDraw.Draw(p)
        k = ALTO / 60
        d.rectangle([5 * k, 5 * k, 55 * k, 55 * k], outline=(255, 40, 40))
        paneles.append(p)
    lam = Image.new('RGB', (sum(p.width + 4 for p in paneles), ALTO + 18), 'white')
    px = 0
    for p in paneles:
        lam.paste(p, (px, 18))
        px += p.width + 4
    d = ImageDraw.Draw(lam)
    d.text((4, 4), f"{c['id']}   x {x0}..{x1}  y {y0}..{y1}   " + ('c.1976 | juego misma camara | planta juego | orto 2013 (situar)' if dentro > .15
           else 'fuera de la foto de c.1976: planta juego | orto 2013 (situar)'), fill='black')
    lam.save(salida / f"{c['id']}.jpg", quality=85)
(salida / '_visibles.json').write_text(json.dumps(visibles), encoding='utf-8')
v = np.array(list(visibles.values()))
print('con foto 1976 (>50%):', (v > .5).sum(), ' parciales:', ((v > .15) & (v <= .5)).sum(), ' sin:', (v <= .15).sum())
