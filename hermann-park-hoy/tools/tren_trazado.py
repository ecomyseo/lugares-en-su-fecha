"""Escribe datos/tren_1994.json (trazado del tren en miniatura) y su lámina de comprobación.

La polilínea va en orden de marcha, en metros locales (tools/geo.py). Uso: python tools/tren_trazado.py
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from geo import local_a_pixel

RAIZ = Path(__file__).resolve().parents[1]

V85 = 'vídeo youtu.be/4Azy5IRIdzc (9/3/1985)'
V89 = 'vídeo youtu.be/vUgQiHIf4Ls (11/3/1989)'
PB = 'planos de thesecret.pbworks.com (Hermann Park History)'

TRAMOS = [
    ('estacion_a_tunel', False,
     f'{PB}: la vía sale de la esquina sureste hacia el noreste; Kinder Station (OSM) es la estación original renovada en 2009; {V89} 3:00-3:44',
     [(130, -541), (142, -530), (158, -515)]),
    ('tunel', False,
     f'Cubierta larga y estrecha en orto 1995 y 1983; barra negra de {PB}; {V89} 3:44-4:18',
     [(158, -515), (167, -503), (176, -491)]),
    ('borde_aparcamiento', False,
     f'{V85} 0:15-0:45 (sale del túnel y curva junto al aparcamiento); no se ve el carril en la ortofoto',
     [(176, -491), (184, -474), (192, -459), (204, -449), (222, -448), (245, -461), (268, -477), (290, -488),
      (310, -478), (326, -458), (332, -432), (318, -413)]),
    ('sur_del_teatro_miller', False,
     f'{V85} 0:45-1:57 y {V89} 4:29-5:05 (mural del Miller con coches delante, pinar y ladera); recorrido supuesto bajo arbolado',
     [(318, -413), (290, -395), (266, -377), (246, -354), (228, -330), (204, -320), (178, -326), (148, -342),
      (112, -352), (78, -356), (45, -357)]),
    ('norte_del_lago_ida_oeste', True,
     f'Línea doble en orto 17/02/1983; {PB} (plano de rutas sobre satélite); {V85} 2:00-2:24 (obelisco y ensenada a la izquierda)',
     [(45, -357), (0, -356), (-45, -357), (-90, -361), (-140, -368), (-180, -375)]),
    ('bucle_noroeste', True,
     f'Visible con el lago vaciado en orto 17/02/1983; {PB}: el trazado de 1958 no cambia hasta 2000',
     [(-180, -375), (-208, -382), (-235, -389), (-262, -399), (-279, -410), (-283, -421), (-276, -434),
      (-262, -447), (-245, -461), (-222, -476), (-198, -479), (-176, -479), (-155, -476)]),
    ('subida_al_puente', True,
     f'{PB} (plano de rutas sobre satélite); orto 1995 y 1983',
     [(-155, -476), (-136, -469), (-121, -454), (-108, -436), (-101, -420), (-92, -402)]),
    ('puente', True,
     'Línea norte de las dos que cruzan la cala en orto 23/01/1995; OSM; ' + V89 + ' 7:30-7:45',
     [(-92, -402), (-83, -395), (-72, -388)]),
    ('orilla_norte_vuelta_este', True,
     f'{PB} (planos de 1985 y 1989); orto 1983; {V85} 3:59',
     [(-72, -388), (-55, -380), (-38, -374), (-11, -368), (20, -366), (45, -369)]),
    ('este_del_lago_a_estacion', False,
     f'{PB}: pasa al este de la locomotora 982; {V85} 4:00-4:30; {V89} 8:40-9:10 (982 a la vista y marquesina)',
     [(45, -369), (68, -380), (88, -398), (101, -425), (105, -455), (103, -485), (103, -508), (109, -527),
      (119, -541), (130, -541)]),
]

PUENTES = [
    {'id': 'puente_tren', 'xy': [[-92, -402], [-72, -388]], 'largo_m': 24, 'ancho_m': 1.8, 'seguro': True,
     'forma': 'Tablero de madera sobre pilotes cortos, a poca altura del agua; a ambos lados postes verticales '
              'de madera o acero oxidado, marrón rojizo, muy juntos (cada 1,5 m aprox.), con pasamanos inclinados',
     'prueba': V89 + ' 7:30-7:45; orto 23/01/1995'},
    {'id': 'pasarela_peatonal', 'xy': [[-82, -416], [-61, -408]], 'largo_m': 22, 'seguro': True,
     'forma': 'Pasarela peatonal arqueada de madera oscura, justo al sur del puente del tren; no es del tren; '
              'construida entre 1982 y 1985',
     'prueba': 'orto 23/01/1995; ' + V85 + ' 3:20; ' + PB},
]

TUNEL = {
    'xy': [[158, -515], [176, -491]], 'largo_visible_m': 30, 'ancho_m': 5, 'seguro': False,
    'forma': 'Nave a ras de suelo (no excavada). Boca suroeste forrada de roca artificial gris claro en grandes '
             'bloques redondeados, hueco rectangular oscuro. Fuera, pared de chapa acanalada blanca o gris claro. '
             'Dentro, pórticos inclinados cada pocos metros, paredes oscuras, alguna escena iluminada y focos. '
             'A la entrada, señal de paso a nivel con cruz «RAILROAD CROSSING», dos luces rojas y rótulo '
             '«STOP ON RED SIGNAL»; a la salida, valla de malla con rótulo «DO NOT ENTER».',
    'prueba': V89 + ' 3:44-4:22; Cite, primavera de 1983, p. 23 (foto de la boca, Douglas Harvey o Paul Hester)',
}

ESTACION = {
    'centro': [140, -528], 'rumbo_grados': 45, 'largo_m': 30, 'ancho_m': 12, 'seguro': False,
    'forma': 'Marquesina plana con techo de chapa acanalada blanca sobre pilares metálicos finos, unos blancos y '
             'otros gris verdoso; un tronco de árbol atraviesa la cubierta. Varias vías paralelas bajo ella (dos '
             'trenes a la vez). Andén de hormigón, fluorescentes, altavoz, rótulo «EXIT» en el extremo, '
             'valla de malla metálica galvanizada de unos 1,1 m y taquilla bajo alero a un lado.',
    'rotulos': ['EXIT', 'DO NOT ENTER', 'Cartel blanco junto a la taquilla con letras negras «NO SMOKING» (poco legible)'],
    'prueba': V89 + ' 1:10-2:45 y 9:00; Cite, primavera de 1983, p. 23 (foto del andén)',
}

CRUCES = [
    {'xy': [158, -515], 'que': 'Paso con señal luminosa en la boca del túnel', 'seguro': True, 'prueba': V89 + ' 3:47'},
    {'xy': [-96, -410], 'que': 'El camino de la pasarela peatonal llega junto a la vía', 'seguro': False, 'prueba': 'orto 1995'},
    {'xy': [-130, -464], 'que': 'Camino del suroeste que cruza la rama sur del bucle', 'seguro': False, 'prueba': 'orto 1995'},
    {'xy': [110, -530], 'que': 'Acceso peatonal de la estación a la orilla del lago y a la 982', 'seguro': False, 'prueba': V89 + ' 8:50'},
]


def largo(p):
    return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


def main():
    total = sum(largo(t[3]) for t in TRAMOS)
    for a, b in zip(TRAMOS, TRAMOS[1:] + TRAMOS[:1]):
        assert a[3][-1] == b[3][0], (a[0], b[0])
    datos = {
        'estado': 'finales de 1994', 'sistema': 'metros locales (tools/geo.py)',
        'sentido': 'en el orden de la lista: estación, túnel, Miller, norte del lago hacia el oeste, bucle, puente, estación',
        'ancho_via_mm': 610, 'ancho_via_seguro': False,
        'longitud_m': round(total),
        'longitud_segura_m': round(sum(largo(t[3]) for t in TRAMOS if t[1])),
        'tramos': [{'id': i, 'seguro': s, 'prueba': p, 'xy': [list(v) for v in xy], 'largo_m': round(largo(xy))}
                   for i, s, p, xy in TRAMOS],
        'puentes': PUENTES, 'tunel': TUNEL, 'estacion': ESTACION, 'cruces_con_caminos': CRUCES,
        'locomotora_982': {'xy': [[84, -513], [90, -487]], 'frente': 'sur', 'seguro': True,
                           'prueba': 'orto 1983; ' + V89 + ' 8:40 y 9:10; ' + PB},
    }
    (RAIZ / 'datos/tren_1994.json').write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding='utf-8')

    x0, y0, x1, y1, k = -330, -600, 370, -260, 2.6
    gris = np.array(Image.open(RAIZ / 'datos/base/orto_1995.png').convert('L'))
    c0, f0 = local_a_pixel(x0, y1)
    c1, f1 = local_a_pixel(x1, y0)
    r = cv2.createCLAHE(2.0, (8, 8)).apply(gris[int(f0):int(f1), int(c0):int(c1)])
    img = Image.fromarray(cv2.resize(r, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)).convert('RGB')
    d = ImageDraw.Draw(img)

    def p(v):
        return ((v[0] - x0) * k, (y1 - v[1]) * k)

    for i, seguro, _, xy in TRAMOS:
        d.line([p(v) for v in xy], fill=(255, 230, 0) if seguro else (255, 120, 0), width=3)
    d.line([p(v) for v in TUNEL['xy']], fill=(0, 220, 255), width=8)
    for q in PUENTES:
        d.line([p(v) for v in q['xy']], fill=(255, 0, 255) if q['id'] == 'puente_tren' else (0, 255, 0), width=4)
    d.line([p(v) for v in datos['locomotora_982']['xy']], fill=(255, 0, 0), width=8)
    cx, cy = p(ESTACION['centro'])
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=(255, 0, 0), width=3)
    for c in CRUCES:
        a, b = p(c['xy'])
        d.rectangle([a - 4, b - 4, a + 4, b + 4], outline=(0, 255, 0), width=2)
    d.rectangle([0, img.height - 30, img.width, img.height], fill=(0, 0, 0))
    d.text((10, img.height - 22),
           f'Tren 1994 sobre orto 23/01/1995. Amarillo: seguro. Naranja: supuesto. Cian: tunel. Magenta: puente. '
           f'Verde: pasarela. Circulo rojo: estacion. Barra roja: SP 982. Total {total:.0f} m', fill=(255, 255, 255))
    img.save(RAIZ / 'referencia/tren_1995_comprobacion.png')
    print(json.dumps({k_: datos[k_] for k_ in ('longitud_m', 'longitud_segura_m')}), img.size)


main()
