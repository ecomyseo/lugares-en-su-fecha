"""Aguas de Hermann Park a 23/01/1995, digitalizadas sobre datos/base/orto_1995.png.

Uso: python tools/lago.py
Genera datos/lago_1995.json, datos/investigacion/lago.json y salida/superposicion_lago_1995*.png.

Los vértices se apuntan en píxeles de un recorte ampliado: (x0, y0, k) es la esquina del
recorte en la ortofoto (1 px = 1 m) y su ampliación.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / 'datos' / 'base'
T = json.loads((BASE / 'transformaciones.json').read_text(encoding='utf-8'))
ORTO = T['orto_1995']
INVERSA = Transformer.from_crs(T['sistema']['proj4'], 'EPSG:4326', always_xy=True)

LAGO_R = (950, 945, 6)
# contorno en el sentido de las agujas del reloj, desde la punta del brazo noroeste
LAGO = """205,118 235,125 260,145 275,175 270,215 268,255 280,285 300,310 325,335 340,360 345,390 355,425
370,455 395,480 430,498 470,512 505,518 535,510 565,490 590,465 600,430 608,390 610,345 612,300 620,260
628,225 650,200 680,182 705,177 715,188 740,192 765,190 780,180 805,188 830,205 848,222 862,250 880,285
900,320 920,360 945,400 970,435 1005,465 1040,490 1065,515 1085,545 1095,585 1120,610 1150,630 1185,635
1220,620 1255,610 1268,650 1265,700 1250,730 1225,742 1195,765 1190,800 1172,820 1178,860 1172,900
1160,945 1145,995 1125,1040 1105,1075 1085,1110 1060,1135 1035,1155 1000,1165 965,1170
924,1168 915,1175 903,1181 885,1183 873,1184 859.8,1176 850.8,1167 834,1165 816,1168 808.2,1171 799.2,1181 789,1185 768,1184 754.8,1183 745.8,1174 738,1168 714,1166 697.8,1168 688.8,1178 680.4,1185 660,1186 642,1186 633,1180 625.2,1172 618,1168 594,1168 582,1171 570,1181 558,1187 546,1191 531,1186 519,1176 507,1164
495,1150 475,1115 455,1075 440,1040 420,1005 390,975 355,950
330,925 295,915 260,900 215,880 180,850 150,815 130,775 125,730 135,690 150,665 160,645 170,605 164,592
176,571 205,560 211,540 211,522 206,505 215,470 230,440 228,400 215,380 200,350 180,320 165,290 140,255 125,215
125,180 140,150 170,125"""

# nombre: (recorte, cerrado, vértices)
OTROS = {
    'estanque_largo': ((1000, 580, 4), True, '217,590 328,588 334,700 342,800 350,900 354,1000 348,1100 340,1200 230,1190 225,1000 222,800'),
    'golf_estanque_norte': ((1390, 1280, 6), True, '160,125 190,115 250,150 330,205 400,255 470,300 520,345 545,385 520,415 470,420 420,395 430,345 410,310 340,270 270,220 210,190 165,170'),
    'golf_estanque_central': ((1390, 1280, 6), True, '575,478 620,500 660,540 730,575 800,640 870,710 940,780 965,815 955,845 900,850 820,830 720,790 620,740 520,690 450,640 415,585 420,545 470,525 520,510'),
    'golf_estanque_sur': ((1390, 1280, 6), True, '245,650 290,638 340,660 390,700 440,735 490,775 560,800 605,820 600,860 560,885 490,890 440,860 400,815 340,775 270,750 225,715 220,680'),
    'japones_estanque_oeste': ((850, 830, 7), True, '350,260 370,300 375,390 440,400 500,395 540,420 545,470 590,530 560,565 450,580 430,500 390,480 330,495 270,480 280,400 300,320'),
    'japones_estanque_este': ((850, 830, 7), True, '775,240 840,230 880,290 940,390 930,420 850,430 800,400 770,300'),
    'muelle_oeste': ((950, 945, 6), True, '140,465 180,465 210,520 180,560 165,600 160,645 140,668 90,660 68,625 95,560 115,500'),
    'muelles_sur': ((950, 945, 6), False, '507,1166 519,1178 531,1188 546,1193 558,1189 570,1183 582,1173 594,1170 618,1170 625.2,1174 633,1182 642,1188 660,1188 680.4,1187 688.8,1180 697.8,1170 714,1168 738,1170 745.8,1176 754.8,1185 768,1186 789,1187 799.2,1183 808.2,1173 816,1170 834,1167 850.8,1169 859.8,1178 873,1186 885,1185 903,1183 915,1177 924,1170'),
    'paseo_este': ((950, 945, 6), False, '1035,1158 1085,1112 1125,1042 1160,947 1178,862 1175,820 1195,766 1228,743 1265,752 1300,790 1310,830'),
    'terraza_norte': ((950, 945, 6), False, '575,205 620,170 690,148 760,150 830,165 855,200'),
    'puente_tren': ((950, 945, 6), False, '180,335 268,262'),
    'puente_peatonal': ((950, 945, 6), False, '215,422 345,375'),
    'surtidor': ((950, 945, 6), False, '297,885'),
    'locomotora_982': ((950, 945, 6), False, '1195,995 1275,860'),
    'bayou_eje': ((700, 1300, 1), False, '150,1130 175,1050 195,975 225,930 260,900 310,888 370,872 440,860 520,848 580,838 630,833 680,845 720,860 760,862 800,855 840,835 875,800 900,760 915,710 920,650 928,580 945,520 975,470 1000,420 1030,375 1060,330 1090,290 1120,250 1150,232 1190,232 1230,243 1300,258 1380,268 1440,295 1480,340 1520,360 1580,355 1640,335 1700,310 1760,280 1810,262'),
    'acequia_golf_1': ((1150, 1450, 3), False, '725,50 712,130 728,220 738,300 750,400 765,430'),
    'acequia_golf_2': ((1150, 1450, 3), False, '640,575 720,565 790,560'),
}


def pixeles(recorte, texto):
    x0, y0, k = recorte
    p = np.array([v.split(',') for v in texto.split()], float)
    return p / k + (x0, y0)


def densificar(p, cerrado, paso=2.5):
    if len(p) < 2:
        return p
    q = np.vstack([p, p[:1]]) if cerrado else p
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    n = int(np.ceil(s[-1] / paso))
    t = np.linspace(0, s[-1], n + 1)
    if cerrado:
        t = t[:-1]
    return np.column_stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])])


def lonlat(p):
    lon, lat = INVERSA.transform(ORTO['x0'] + p[:, 0], ORTO['y1'] - p[:, 1])
    return [[round(float(a), 7), round(float(o), 7)] for a, o in zip(lat, lon)]


def area(p):
    x, y = p[:, 0], p[:, 1]
    return float(abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2)


def largo(p):
    return float(np.hypot(*np.diff(p, axis=0).T).sum())


# muelles rectangulares del borde sur (metros locales, de este a oeste). Medidos en la ortofoto de 1995:
# borde del agua en y = -539,5 en los muelles y -542,6 en los entrantes (±0,4 m); el tercer muelle empalma al este con la explanada.
Y_MUELLE, Y_ENTRANTE = -539.5, -542.6
ESQUINAS_SUR = [(34.4, Y_MUELLE), (34.4, Y_ENTRANTE), (25.3, Y_ENTRANTE), (25.3, Y_MUELLE), (15.9, Y_MUELLE), (15.9, Y_ENTRANTE),
                (6.6, Y_ENTRANTE), (6.6, Y_MUELLE), (-3.1, Y_MUELLE), (-3.1, Y_ENTRANTE), (-13.0, Y_ENTRANTE), (-13.0, Y_MUELLE),
                (-22.2, Y_MUELLE), (-22.2, Y_ENTRANTE)]


def a_local_px(p):
    """Píxeles de la ortofoto a metros locales."""
    return np.column_stack([ORTO['x0'] + p[:, 0], ORTO['y1'] - p[:, 1]])


def con_muelles(p):
    """Cambia el tramo de los muelles por su línea quebrada, conservando las esquinas. El resto de puntos no se toca."""
    q = a_local_px(p)
    i = np.nonzero((q[:, 0] > -25.0) & (q[:, 0] < 36.0) & (q[:, 1] < -535))[0]
    assert len(i) == i[-1] - i[0] + 1, 'el tramo sur del contorno no es seguido'
    esquinas = np.array(ESQUINAS_SUR) * (1, -1) - (ORTO['x0'], -ORTO['y1'])
    quebrada = np.vstack([p[i[0] - 1], esquinas, p[i[-1] + 1]])
    nuevo = [densificar(np.array([a, b]), False)[1:] for a, b in zip(quebrada[:-1], quebrada[1:])]
    return np.vstack([p[:i[0]], *nuevo[:-1], nuevo[-1][:-1], p[i[-1] + 1:]])


GEO = {'lago_mcgovern': (con_muelles(densificar(pixeles(LAGO_R, LAGO), True)), True)}
for nombre, (rec, cerrado, texto) in OTROS.items():
    GEO[nombre] = (densificar(pixeles(rec, texto), cerrado), cerrado)
# la línea del muro sur es el propio borde del lago, de oeste a este
_q = a_local_px(GEO['lago_mcgovern'][0])
_i = np.nonzero((_q[:, 0] > -33.6) & (_q[:, 0] < 36.1) & (_q[:, 1] < -530))[0]
_sur = GEO['lago_mcgovern'][0][_i]
GEO['muelles_sur'] = (_sur if _sur[0, 0] < _sur[-1, 0] else _sur[::-1], False)

# comprobación: la mancha de agua detectada automáticamente frente al contorno a mano
orto = Image.open(BASE / 'orto_1995.png').convert('RGB')
s = ndimage.gaussian_filter(np.array(orto, float), (1, 1, 0))
r, g, b = s[..., 0], s[..., 1], s[..., 2]
agua = (r < g - 18) & (b > r + 25) & (s.mean(2) > 45)
lab, _ = ndimage.label(ndimage.binary_opening(agua))
iou = {}
for nombre in ('lago_mcgovern', 'estanque_largo', 'golf_estanque_central'):
    mascara = Image.new('1', orto.size)
    ImageDraw.Draw(mascara).polygon([tuple(v) for v in GEO[nombre][0]], fill=1)
    m = np.array(mascara)
    etiquetas = lab[m]
    mayor = np.bincount(etiquetas[etiquetas > 0]).argmax()
    auto = lab == mayor
    iou[nombre] = round(float((m & auto).sum() / (m | auto).sum()), 3)

# superposiciones
K = 4
capa = orto.resize((orto.width * K, orto.height * K), Image.BICUBIC)
d = ImageDraw.Draw(capa)
for nombre, (p, cerrado) in GEO.items():
    pts = [tuple(v) for v in p * K]
    color = (255, 230, 0) if nombre in ('lago_mcgovern', 'estanque_largo') or 'estanque' in nombre else (0, 255, 120)
    if len(pts) == 1:
        x, y = pts[0]
        d.ellipse([x - 8, y - 8, x + 8, y + 8], outline=color, width=2)
    else:
        d.line(pts + pts[:1] if cerrado else pts, fill=color, width=2)
salida = RAIZ / 'salida'
salida.mkdir(exist_ok=True)
capa.crop((940 * K, 930 * K, 1200 * K, 1180 * K)).save(salida / 'superposicion_lago_1995.png')
capa.resize(orto.size, Image.LANCZOS).crop((550, 500, 2517, 2439)).save(salida / 'superposicion_aguas_1995.png')

FUENTE = 'Ortofoto TxGIO TOP 1 m, vuelo 23/01/1995 (datos/base/orto_1995.png)'
CITE = 'Cite, primavera 1983 (Fox; fotos de Paul Hester, feb. 1983), offcite.rice.edu'
SECRET = 'thesecret.pbworks.com, «Hermann Park History» (aérea y plano de 1989, película de 1985)'
elementos = []


def el(ident, nombre, tipo, geo, estado, notas, fuente=FUENTE, fecha=None, medidas=None, materiales=None, colores=None):
    d_ = {'id': ident, 'nombre': nombre, 'tipo': tipo}
    if geo:
        p, cerrado = GEO[geo]
        if len(p) == 1:
            d_['lat'], d_['lon'] = lonlat(p)[0]
        else:
            d_['poligono' if cerrado else 'linea'] = lonlat(p)
    m = dict(medidas or {})
    if geo and len(GEO[geo][0]) > 1:
        p, cerrado = GEO[geo]
        if cerrado:
            m.update(area_m2=round(area(p)), perimetro_m=round(largo(np.vstack([p, p[:1]]))))
        else:
            m['longitud_m'] = round(largo(p))
    d_.update(medidas=m, materiales=materiales, colores=colores, estado_1994=estado,
              fecha_construccion=fecha, fuente=fuente, notas=notas)
    elementos.append(d_)


el('lago_mcgovern', 'Lago (antiguo Grand Basin, luego McGovern Lake)', 'lago', 'lago_mcgovern', 'si',
   'Sin islas: el saliente arbolado del norte es una península unida a la orilla. Brazo estrecho al noroeste cruzado por dos puentes. '
   'Precisión estimada 1-2 m; bajo las copas del noreste y del brazo, 3 m. NO copiar la ampliación de 1999-2001 (unas 8 acres y tres islas).',
   FUENTE + '; forma coincidente con la aérea de 1989 (' + SECRET + ')', 'excavado desde 1925; remodelado en 1981-1983',
   colores={'agua': '#24485a en infrarrojo; el color visible no está documentado'})
el('muro_orilla_lago', 'Muro de orilla con barandilla (tramos sur, este y muelle oeste)', 'muro', 'muelles_sur', 'si',
   'Muro de hormigón con pilastras, paños rehundidos y desagües; barandilla metálica de barrotes verticales con algunos antepechos macizos. '
   'La línea dada es el tramo sur, con sus tres salientes. Alturas estimadas en foto tomando como escala las ruedas de la locomotora (±0,3 m). '
   'El resto de la orilla (norte y oeste) parece de tierra salvo donde hay paseo.',
   CITE + '; ' + FUENTE, '1982-1983',
   medidas={'altura_muro_desde_el_fondo_m': 1.4, 'altura_barandilla_m': 1.05},
   materiales=['hormigón', 'metal'], colores={'muro': 'gris hormigón', 'barandilla': 'clara (blanco o gris claro; foto en blanco y negro)'})
el('paseo_muelle_este', 'Paseo y plataforma de la orilla este', 'muelle', 'paseo_este', 'si',
   'Plataformas de pesca y paseo junto a la locomotora.', CITE + '; ' + SECRET + '; ' + FUENTE, '1982-1983', materiales=['hormigón', 'barandilla metálica'])
el('muelle_pesca_oeste', 'Muelle en la orilla oeste (bucle con jardinera central)', 'muelle', 'muelle_oeste', 'si',
   'Plataforma clara con interior vegetado y dos salientes hacia el agua.', FUENTE + '; ' + SECRET, '1982-1983', materiales=['hormigón'])
el('terraza_norte_lago', 'Borde curvo de la orilla norte', 'muro', 'terraza_norte', 'dudoso',
   'Franja clara curva con un saliente central; puede ser bordillo, paseo o mirador en el eje del obelisco.', fecha='1982-1983')
el('puente_tren_brazo', 'Puente del tren miniatura sobre el brazo noroeste', 'puente', 'puente_tren', 'si',
   'El más septentrional de los dos. Estructura oscura y estrecha.', SECRET + '; ' + FUENTE, '1958', medidas={'ancho_m': 1.5})
el('puente_peatonal_brazo', 'Pasarela peatonal sobre el brazo noroeste', 'puente', 'puente_peatonal', 'si',
   'Añadida entre 1982 y 1985, al sur del puente del tren. Material y diseño sin documentar.', SECRET + '; ' + FUENTE, '1982-1985', medidas={'ancho_m': 2})
el('surtidor_lago', 'Surtidor en la mitad oeste del lago', 'fuente', 'surtidor', 'si',
   'En la ortofoto se ve la mancha blanca del chorro con su sombra. Altura del chorro sin documentar.',
   FUENTE + '; ' + SECRET + ' (ya presente en 1981; desplazado algo al oeste en 1982)', 'antes de 1981')
el('locomotora_982', 'Locomotora Southern Pacific 982 con ténder, orilla este', 'monumento', 'locomotora_982', 'si',
   'Negra, rótulo «SOUTHERN PACIFIC», número 982, frente de la caja de humos plateado mirando al sur, dentro de una verja negra.',
   CITE + '; ' + SECRET, 'en el parque desde 1957; en la orilla este desde 1982')
el('botes_pedales', 'Barcas de pedales en el lago', 'actividad', None, 'dudoso',
   'Hay una foto de prensa fechada el 19/03/1990 de gente en barcas de pedales en el estanque de Hermann Park (anuncio ebay.com/itm/296443780121, sin verificar). '
   'No se ha localizado el embarcadero ni casa de botes de 1994: en la ortofoto de enero no se ven barcas.', 'anuncio de venta de foto de prensa, 1990')
el('casa_de_botes', 'Casa de botes o pabellón del plan de Kessler', 'edificio', None, 'no',
   'El plan de 1915-1917 preveía pérgolas, embarcaderos y un pabellón; en 1995 no hay ningún edificio en la orilla salvo el centro de visitantes del zoo, al sur.', CITE + '; ' + FUENTE)
el('estanque_largo', 'Estanque de reflexión (Reflecting Basin)', 'estanque', 'estanque_largo', 'si',
   'Rectángulo sencillo sin paseos ni bordillo monumental. En febrero de 1983 los bordes eran de tierra desnuda, con patos y troncos; en 1995 el contorno sigue rectilíneo. '
   'El borde este queda tapado por las copas (±3 m). La obra actual (2001-2003) es distinta: no copiarla.',
   FUENTE + '; ' + CITE, 'primer llenado en 1925', medidas={'ancho_m': 28, 'largo_m': 151}, materiales=['orilla de tierra (documentada en 1983)'])
for ident, nombre in (('golf_estanque_norte', 'Estanque alargado del golf (norte)'), ('golf_estanque_central', 'Estanque grande del golf'),
                      ('golf_estanque_sur', 'Estanque del golf con surtidor o aireador (sur)')):
    el(ident, nombre, 'estanque', ident, 'si', 'Orilla de césped, sin muro visible. El campo se rehízo en 1999.')
for ident, nombre in (('japones_estanque_oeste', 'Estanque del Jardín Japonés (oeste)'), ('japones_estanque_este', 'Estanque del Jardín Japonés (este)')):
    el(ident, nombre, 'estanque', ident, 'dudoso', 'Agua visible a medias entre copas; el contorno es aproximado.', fecha='jardín inaugurado hacia 1992')
el('brays_bayou', 'Brays Bayou canalizado (eje del agua)', 'canal', 'bayou_eje', 'si',
   'Canal trapecial enderezado y revestido: fondo y franja baja de hormigón, taludes de césped, caminos de servicio arriba. '
   'Sección medida en el lidar de 2001 (anterior a Project Brays en este tramo, sin comprobar): fondo unos 15 m, anchura entre coronaciones 70-85 m, profundidad unos 9 m.',
   FUENTE + '; Stephen Fox, Cite 1983; lidar HCFCD 2001 (datos/base/terreno.tif)', '1956-1959',
   medidas={'ancho_agua_m': 18, 'ancho_fondo_m': 15, 'ancho_coronacion_m': 80, 'profundidad_m': 9, 'cota_fondo_m': 2.5, 'cota_coronacion_m': 11.5},
   materiales=['hormigón', 'césped'], colores={'revestimiento': 'gris claro', 'agua': 'verdosa oscura (dudoso)'})
for ident, nombre in (('acequia_golf_1', 'Acequia de drenaje del golf 1'), ('acequia_golf_2', 'Acequia de drenaje del golf 2')):
    el(ident, nombre, 'acequia', ident, 'dudoso', 'Línea oscura fina en el césped; puede ser zanja de drenaje. Ancho estimado 2 m.', medidas={'ancho_m': 2})

datos = RAIZ / 'datos'
(datos / 'investigacion' / 'lago.json').write_text(json.dumps(elementos, ensure_ascii=False, indent=1), encoding='utf-8')
(datos / 'lago_1995.json').write_text(json.dumps({
    'fecha_imagen': '1995-01-23', 'fuente': FUENTE, 'orden': '[lat, lon]', 'paso_m': 2.5,
    'coincidencia_con_mascara_automatica_iou': iou,
    'elementos': {n: {'cerrado': c, 'puntos': lonlat(p)} for n, (p, c) in GEO.items()},
}, ensure_ascii=False), encoding='utf-8')
print('IoU', iou)
for e in elementos:
    print(e['id'], {k: v for k, v in e['medidas'].items() if k in ('area_m2', 'perimetro_m', 'longitud_m')})
