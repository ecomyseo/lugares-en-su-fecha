"""Escribe datos/investigacion/golf_y_arboles.json, datos/dudas/golf_y_arboles.json y
datos/fuentes_golf_y_arboles.md a partir del calco (golf_trazado.py), OSM y el censo de copas.

Uso: python tools/golf_y_arboles.py   (antes, python tools/arboles.py)
"""
import json
import math

import geo
import golf_trazado as g

RAIZ = geo.BASE.parents[1]
ORTO = 'Ortofoto TOP96 1 m, vuelo 23/01/1995 (TxGIO), datos/base/orto_1995.png'
E = []


def ll(c, f):
    lat, lon = geo.pixel_a_latlon(c, f)
    return [round(float(lat), 7), round(float(lon), 7)]


def add(id, nombre, tipo, estado, fuente, notas='', materiales='', colores='', fecha='', **geom):
    E.append({'id': id, 'nombre': nombre, 'tipo': tipo, **geom, 'materiales': materiales, 'colores': colores,
              'estado_1994': estado, 'fecha_construccion': fecha, 'fuente': fuente, 'notas': notas})


def elipse(c, f, a, b, giro=0, n=16):
    t = math.radians(giro)
    pts = []
    for i in range(n):
        u = i * 2 * math.pi / n
        pts.append(ll(c + a * math.cos(u) * math.cos(t) - b * math.sin(u) * math.sin(t),
                      f + a * math.cos(u) * math.sin(t) + b * math.sin(u) * math.cos(t)))
    return pts


# --- Golf ---
add('golf_campo', 'Hermann Park Golf Course, 18 hoyos, trazado anterior a la reforma', 'campo_golf', 'si',
    'Guía histórica de Hermann Park Conservancy (obra 1922, apertura julio de 1923); Wikipedia y GolfPass (reforma 1997-99, Carlton Gipson); ' + ORTO,
    'Diseño de John Bredemus. Municipal y sin segregación desde junio de 1954. La numeración de hoyos, el par y las distancias de 1994 no constan. '
    'Calles de césped continuo entre hileras de árboles, con vallas o zanjas finas transversales visibles como líneas oscuras.',
    materiales='césped', colores='calles verde apagado u ocre en invierno; greens más verdes', fecha='1922-1923')
for i, (c, f, a, b, duda) in enumerate(g.GREENS, 1):
    add(f'golf_green_{i:02d}', f'Green {i:02d} (orden de calco, no número de hoyo)', 'green', 'dudoso' if duda else 'si', ORTO,
        'Calco a mano, error 2-4 m.', materiales='césped segado raso', colores='verde más vivo que la calle',
        lat=ll(c, f)[0], lon=ll(c, f)[1], poligono=elipse(c, f, a, b), medidas={'ancho_m': 2 * a, 'largo_m': 2 * b})
for i, (c, f, a, b, t) in enumerate(g.BUNKERS, 1):
    add(f'golf_bunker_{i:02d}', f'Búnker {i:02d}', 'bunker', 'si', ORTO, 'Mancha clara de arena calcada a mano.',
        materiales='arena', colores='beige claro', lat=ll(c, f)[0], lon=ll(c, f)[1], poligono=elipse(c, f, a, b, t),
        medidas={'largo_m': 2 * a, 'ancho_m': 2 * b})
for k, p in g.ESTANQUES.items():
    add(k, k.replace('_', ' ').capitalize(), 'estanque', 'si', ORTO, 'Orilla calcada a mano; comprobar contra el trabajo del lago.',
        materiales='agua y orilla de césped', colores='verde azulado oscuro', poligono=[ll(*q) for q in p])
for i, p in enumerate(g.SENDAS, 1):
    add(f'golf_senda_{i:02d}', f'Senda del campo {i:02d}', 'camino', 'si', ORTO,
        'Trazado aproximado (3-6 m). El pavimento (asfalto u hormigón) no consta.', colores='gris claro',
        linea=[ll(*q) for q in p], medidas={'ancho_m': 2.5})
for k, p in g.NAVES.items():
    add('golf_' + k, 'Mantenimiento del campo: ' + k.replace('_', ' '), 'edificio', 'si', ORTO,
        'Uso deducido (naves y patio dentro del campo); altura y fachadas desconocidas.', colores='cubierta clara', poligono=[ll(*q) for q in p])

osm = json.loads((geo.BASE / 'osm_hoy.json').read_text(encoding='utf-8'))['elements']
club = next(e for e in osm if e['id'] == 51817053)
add('golf_casa_club', 'Casa club del golf (hoy Lott Hall)', 'edificio', 'si',
    'Hermann Park Conservancy (Lott Hall: Arthur E. Nutter, 1933); Houston Chronicle (restauración; la reforma de 1999 llevó la casa club a Almeda); planta de OSM; ' + ORTO,
    'En el NRHP desde 2020 (ref. 100004968). Estilo de inspiración española. La cubierta se ve muy oscura en 1995. '
    'Los alzados actuales son posteriores a una restauración: no prueban los colores de 1994.',
    fecha='1933 (una fuente dice diseño 1924 y obra 1932)', poligono=[[p['lat'], p['lon']] for p in club['geometry']])

for k, p in g.APARCAMIENTOS.items():
    add(k, k.replace('_', ' ').capitalize(), 'aparcamiento', 'si', ORTO, 'Contorno grueso; los coches de la foto dan la disposición en hileras.',
        materiales='pavimento', colores='gris claro', poligono=[ll(*q) for q in p])

# --- Arbolado y césped ---
censo = json.loads((geo.BASE / 'arboles_1995.json').read_text(encoding='utf-8'))
add('arboles_censo', 'Censo de copas, árbol a árbol', 'arbolado', 'dudoso',
    'Lidar HCFCD octubre-noviembre 2001 (NOAA) filtrado con la ' + ORTO,
    f"datos/base/arboles_1995.json: {censo['total']} copas con x, y locales, altura, radio y grupo {censo['por_grupo']}. "
    'Altura y copa son de 2001 (máximo para 1994). El grupo es por color, no identifica especie. En masas cerradas el recuento es orientativo.')
TREES = 'https://hermannpark.org/visit/trees/ (consulta 24/12/2026, describe el parque de HOY)'
for id, nombre, donde, fuente, medidas, colores, nota in (
    ('sp_roble_vivo', 'Roble vivo, Quercus virginiana', 'Paseos, bordes de calles y trotes; la especie más numerosa', TREES + '; guía histórica (más de 200 plantados en 1920 en Cambridge Street)',
     {'alto_m': [9, 15], 'copa_m': [10, 18]}, 'verde oscuro, perenne', 'Unos 1.800 hoy. La plantación de 1920 está documentada para 1994; medidas estimadas.'),
    ('sp_pino_taeda', 'Pino taeda, Pinus taeda', 'Masas de pinar y bordes del golf', TREES + '; SWA Group (pinar mixto que había menguado)',
     {'alto_m': [15, 28], 'copa_m': [6, 10]}, 'verde oscuro, tronco pardo rojizo', 'Cerca de 1.400 hoy. Presencia en 1994 apoyada en el jardín japonés (1992, en un pinar).'),
    ('sp_roble_agua', 'Roble de agua, Quercus nigra', 'Zona de merienda detrás del Miller Outdoor Theatre', TREES,
     {'alto_m': [12, 22]}, 'verde medio; en enero conserva parte de la hoja', 'Ejemplares hoy «maduros», así que probablemente ya estaban.'),
    ('sp_crespon', 'Crespón, Lagerstroemia indica', 'Dispersos; valla del zoo', TREES,
     {'alto_m': [3, 6]}, 'flor rosa en verano; en octubre casi sin flor', 'No consta que estuvieran en 1994.'),
    ('sp_cipres_calvo', 'Ciprés calvo, Taxodium distichum', 'Hoy junto a la pasarela del área de picnic del lago', TREES,
     {'alto_m': [10, 20]}, 'verde en octubre virando a cobrizo', 'Zona rehecha después de 1995: no colocar sin foto anterior.'),
):
    add(id, nombre, 'especie', 'si' if id in ('sp_roble_vivo', 'sp_pino_taeda') else 'dudoso', fuente, f'{donde}. {nota}', colores=colores, medidas=medidas)
for id, nombre, linea in (
    ('alineacion_estanque_oeste', 'Hilera de árboles al oeste del reflecting pool', [(1040, 660), (1040, 900)]),
    ('alineacion_estanque_este', 'Hilera de árboles al este del reflecting pool', [(1092, 660), (1094, 900)]),
    ('alineacion_fannin', 'Hilera regular junto a Fannin, lado del parque', [(702, 1028), (746, 928), (785, 850), (833, 780), (889, 689), (937, 624), (967, 572), (998, 528)]),
):
    add(id, nombre, 'alineacion_arboles', 'si', ORTO, 'Árboles regulares visibles en enero de 1995; especie probable roble vivo (copa densa y perenne), sin prueba fotográfica de época.',
        linea=[ll(*q) for q in linea])
add('cesped', 'Césped del parque y del golf', 'cesped', 'si', ORTO + '; clima de Hobby de octubre de 1994',
    'En octubre, tras las lluvias del 16 al 18, verde y con charcos o barro posibles; la foto de enero (más apagada) no vale para el color de otoño.',
    materiales='césped de tipo bermuda (según publicidad actual, sin prueba de 1994)', colores='verde en octubre')

# --- Calles y puentes (trazado de OSM, existencia contrastada a la vista con la ortofoto) ---
MAYORES = ('Fannin Street', 'Main Street', 'Cambridge Street', 'Almeda Road', 'North MacGregor Way', 'South MacGregor Way', 'MacGregor Drive', 'North MacGregor Drive', 'Hermann Drive')
INTERIORES = ('Hermann Park Drive', 'Zoo Circle Drive', 'Hermann Lake Drive', 'Hermann Circle Drive', 'Hermann Museum Circle', 'MacGregor Way')
for e in osm:
    n = e.get('tags', {}).get('name')
    if e['type'] != 'way' or 'highway' not in e.get('tags', {}) or n not in MAYORES + INTERIORES:
        continue
    pts = [(p['lat'], p['lon']) for p in e['geometry']]
    dentro = any(550 < c < 2050 and 350 < f < 2150 for c, f in (geo.latlon_a_pixel(*p) for p in pts))
    if not dentro:
        continue
    puente = 'bridge' in e['tags']
    add(f"via_{e['id']}", n + (' (puente)' if puente else ''), 'puente' if puente else 'calle', 'si' if n in MAYORES else 'dudoso',
        'OpenStreetMap de hoy (trazado, ODbL) y ' + ORTO,
        'Trazado y carriles de hoy: ajustar a la ortofoto de 1995. El nombre de 1994 puede diferir.', materiales='pavimento', colores='gris',
        linea=[[p[0], p[1]] for p in pts])

# --- Vehículos, sonidos, tiempo ---
add('coche_policia', 'Coche patrulla HPD', 'vehiculo', 'si', 'Houston Chronicle, «Houston police car guy fixing up vintage cruisers»',
    'Flota de mediados de los noventa toda en azul Columbia; el blanco con franja azul llega en 1999. Modelo Chevrolet Caprice 9C1.',
    colores='azul claro «Columbia blue»', medidas={'largo_m': 5.44, 'ancho_m': 1.97})
add('taxi_yellow', 'Taxi Yellow Cab de Houston', 'vehiculo', 'si', 'Sentencia Hassan v. Greater Houston Transportation Co. (CourtListener)',
    'Amarillo desde los años cuarenta, letras negras y logotipo de sables cruzados (no copiar el logotipo). En 1993 había más de 20 empresas con amarillo dominante.', colores='amarillo y negro')
add('bus_metro', 'Autobús urbano de METRO', 'vehiculo', 'dudoso', 'Houston Chronicle, necrológica de Alan Kiepper (METRO de blanco con franjas rojas y azules)',
    'Falta una foto fechada de 1994 con la disposición de las franjas. No usar el modelo New Flyer posterior a 2000.', colores='blanco con franjas rojas y azules', medidas={'largo_m': 12.2, 'ancho_m': 2.6, 'alto_m': 3.0})
add('snd_tren', 'Tren miniatura de Hermann Park (único tren del parque)', 'sonido', 'dudoso', 'OpenStreetMap (railway=miniature, hoy)',
    'El tren pesado no pasa por el parque y METRORail es de 2004. El recorrido y la locomotora de 1994 son del tema del tren o del zoo.')
add('snd_grackle', 'Zanates (grackles)', 'sonido', 'si', 'Houston Audubon: residente todo el año y abundante (https://houstonaudubon.org/birding/gallery/great-tailed-grackle.html)', 'Muy ruidosos al atardecer en aparcamientos y arboledas.')
add('snd_cigarra', 'Cigarras', 'sonido', 'dudoso', 'Fenología general (sin registro de 1994)', 'En octubre ya en retirada: volumen bajo y solo en horas cálidas; grillos al anochecer.')
add('snd_trafico', 'Tráfico de Fannin, Main, MacGregor y del Centro Médico', 'sonido', 'si', ORTO + ' (vías y coches visibles)', 'Más intenso al oeste y sur; sirenas de ambulancia hacia el Centro Médico.')
add('tiempo_oct94', 'Tiempo de octubre de 1994 (aeropuerto Hobby, a unos 11 km)', 'ambiente', 'si',
    'NOAA NCEI daily-summaries USW00012918 y global-hourly 72243512918, datos/base/originales/noaa/',
    'Día tipo recomendado: 20 al 24 de octubre, seco. Media de octubre a las 9 h 19,8 °C y 83 % de humedad; 12 h 24,3 °C y 65 %; 15 h 25,8 °C y 59 %; 18 h 24,9 °C y 62 %. '
    'Viento medio de 3 a 4,5 m/s del este o sureste. Máximas del 19 al 24: 28,9 a 30,6 °C. Lluvias extremas 15 (63 mm), 17 (200 mm) y 18 (184 mm): inundaciones.')
add('luz_oct94', 'Sol del 22 de octubre de 1994 en Hermann Park (hora de verano CDT)', 'ambiente', 'si', 'Cálculo astronómico (fórmulas NOAA)',
    'Elevación/azimut: 9 h 18°/115°; 12 h 46°/156°; 13:15 49°/183°; 16 h 32°/232°; 18 h 8°/252°. Amanece hacia las 7:30 y anochece antes de las 19 h.')

(RAIZ / 'datos/investigacion/golf_y_arboles.json').write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding='utf-8')

DUDAS = [
    'Numeración, par, distancias y tees de los 18 hoyos de 1994: falta una tarjeta de juego o un plano. Solo se han calcado 16 greens claros; faltan al menos 2 (y el de prácticas) y los tees.',
    'Campo de prácticas de 1994: no identificado.',
    'Musgo español en los robles de Hermann Park: ninguna fuente lo acredita; poner muy poco o nada hasta tener foto de época.',
    'Palmeras: ni las fuentes ni la ortofoto las muestran; no plantar sin prueba.',
    'Especie árbol a árbol: el censo solo distingue grupos por color. Las especies del Conservancy describen el parque de hoy.',
    'Alturas de árboles: lidar de 2001, siete años posterior.',
    'Semáforos, señales, farolas, papeleras y matrículas de 1994: sin fotos. Matrícula de Texas de 1994: diseño exacto sin confirmar.',
    'Franjas exactas y modelos de los autobuses METRO de 1994; líneas que paraban en el parque.',
    'Nombre «Golf Course Drive» y «Hermann Loop» en 1994: no aparecen en el OSM de hoy; identificar en el callejero de época.',
    'Puente Bill Coats y pasarelas ciclistas actuales: probablemente posteriores a 1995; no ponerlos. Pasarela sobre la vía: no hay vía de tren junto al parque en los datos.',
    'Puentes sobre Brays Bayou: comprobar tablero y barandillas de 1994 (los de MacGregor y Almeda pueden haberse rehecho tras 2001).',
    'Casa club en 1994: uso exacto y colores anteriores a la restauración.',
    'La estructura circular de muchas piezas al norte de la casa club parece un parque infantil; corresponde confirmarlo a otro tema.',
]
(RAIZ / 'datos/dudas/golf_y_arboles.json').write_text(json.dumps(DUDAS, ensure_ascii=False, indent=1), encoding='utf-8')

(RAIZ / 'datos/fuentes_golf_y_arboles.md').write_text('''# Fuentes de golf, arbolado y calles (consultadas el 24/12/2026)

## Datos guardados en el proyecto
- Ortofoto TOP96 1 m, vuelo 23/01/1995, TxGIO (dato público): `datos/base/orto_1995.png`.
- Lidar HCFCD 2001, NOAA Digital Coast (dato público): `datos/base/superficie_2001.tif`, `terreno.tif`.
- OpenStreetMap (ODbL), trazado de hoy: `datos/base/osm_hoy.json`.
- NOAA NCEI, resúmenes diarios USW00012918 (dominio público): `datos/base/originales/noaa/hobby_diario_1994-10.csv`.
- NOAA Global Hourly 72243512918, 1994 (dominio público): `datos/base/originales/noaa/hobby_horario_1994.csv`.

## Citadas, sin copiar material
- https://hermannpark.org/about/hermann-park-history-guide/
- https://hermannpark.org/visit/trees/
- https://houstonaudubon.org/birding/gallery/great-tailed-grackle.html
- https://hermannpark.org/place/lott-hall/
- https://www.houstonchronicle.com/life/article/Hermann-Park-s-historic-clubhouse-blossoms-into-15772832.php
- https://en.wikipedia.org/wiki/Hermann_Park_Golf_Course
- https://www.golfpass.com/travel-advisor/courses/3031-hermann-park-golf-course
- https://www.swagroup.com/projects/hermann-park/
- https://en.wikipedia.org/wiki/Japanese_Garden_(Houston)
- https://www.chron.com/news/houston-texas/houston/article/Houston-police-car-guy-fixing-up-vintage-13413128.php
- https://www.courtlistener.com/opinion/1450402/hassan-v-greater-houston-transportation-co/
- https://www.chron.com/news/houston-texas/article/Kiepper-who-turned-Houston-s-buses-around-dies-1740648.php
''', encoding='utf-8')
import collections
print(len(E), collections.Counter(e['tipo'] for e in E))
