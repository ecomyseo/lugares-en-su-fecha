"""El calco de 1995 llevado a 1981: lo que sobra se quita y lo que faltaba se añade, visto en la ortofoto del 17/02/1983
(datos/base/orto_1983.*). Lo usan suelo_plano.py y suelo_malla.py; calco_1995.json no se toca."""
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

# sendas y calzadas del calco que son posteriores a 1981
FUERA_LINEAS = {'jj_norte', 'jj_vuelta', 'jj_oeste_a', 'jj_oeste_b', 'jj_entrada', 'jj_entrada_b', 'jj_este',  # jardín japonés (1992)
                'columnata_a', 'columnata_b', 'columnata_c',          # triángulo de la plaza del cáncer (1993): en 1983 es césped
                'museo_paseo_b', 'museo_paseo_c',                     # cruzan el aparcamiento que había al norte del museo
                'teatro_arriba',                                      # lazo de 1995 en la colina del Miller
                'servicio_zoo',                                       # patio de servicio del zoo (Cite, 1983: obra prevista para 1983)
                'lago_982_a', 'lago_982_b',                           # sendas de la 982 en la orilla este (1982)
                # trozos sueltos del calco de 1995: en 1983 no se ven así
                'jardin_norte', 'jardin_oeste', 'jardin_pabellon', 'jardin_laberinto', 'jardin_este_a', 'jardin_este_b', 'jardin_este_c',
                'jardin_sur_a', 'jardin_sur_b', 'museo_paseo_a', 'museo_paseo_d', 'estanque_oeste', 'obelisco_c',
                'teatro_este', 'teatro_o1', 'teatro_lazo_b'}
# calzadas del calco que se quedaban cortas: (puntos delante, puntos detrás) para que lleguen a su enlace
ALARGA = {'loop_oeste': ([(181, -82)], []),
          'hermann_dr_parque': ([], [(295, -258), (280, -270), (262, -286), (245, -302), (232, -318), (222, -335)]),
          'museo_norte': ([(-118, 22), (-98, 47), (-82, 64)], []),
          'teatro_arco': ([(270, -107), (262, -110)], []),
          'montrose_o': ([], [(-22, 46)]),
          'sunset_enlace': ([(-232, -147)], [])}
FUERA_ZONAS = {'aparcamiento_personal'}
FUERA_PARTERRES = {'arriate_sur_1', 'arriate_sur_2', 'arriate_sur_3', 'paseo_sur_lago'}
FUERA_AGUAS = {'jardin_oeste', 'jardin_este'}                         # estanques del jardín japonés

LINEAS = [
    {'id': 'calzada_noroeste_1983', 'clase': 'hormigon', 'ancho': 11,
     'puntos': [(-153, -134), (-168, -148), (-180, -164), (-186, -180), (-187.5, -200), (-186, -230), (-180, -257.5), (-171, -277.5), (-160, -294), (-146, -306), (-130, -319), (-115, -325), (-98, -329)]},
    {'id': 'miller_diagonal_1983', 'clase': 'hormigon', 'ancho': 5,
     'puntos': [(128.6, -214), (143, -201), (157, -189), (171, -177), (183, -173), (197, -170), (220, -164), (234, -156), (249, -146)]},
    {'id': 'miller_bajada_norte_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(151, -140), (161, -150), (166, -160), (173, -176)]},
    {'id': 'miller_anillo_1983', 'clase': 'senda', 'ancho': 2.5,
     'puntos': [(170, -272), (158, -253), (142, -232), (128.6, -214), (112, -201), (112, -186), (123, -171), (137, -155), (151, -140), (170, -132), (189, -129),
                (207, -127), (223, -129), (238, -136), (249, -146), (257, -168), (261, -195), (258, -220), (251.9, -233.9)]},
    # paseos del Garden Center vistos en 1983
    {'id': 'jardin_sur_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(208, -18), (217, -20), (240, -26), (263, -33), (286, -41), (305, -52)]},
    {'id': 'jardin_diagonal_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(240, -26), (239, -20), (249, -6), (257, 14), (258, 32)]},
    {'id': 'jardin_norte_1983', 'clase': 'senda', 'ancho': 2.5,
     'puntos': [(211, 30), (234, 29), (258, 32), (280, 34), (297, 26), (309, 17), (320, 18), (333, 36), (342, 50)]},
]
APARCAMIENTOS = [
    {'id': 'patio_trasero_teatro', 'clase': 'hormigon', 'poligono': [(192, -296), (226, -294), (237, -330), (224, -346), (196, -342), (184, -316)]},
    {'id': 'aparcamiento_norte_museo', 'clase': 'asfalto', 'poligono': [(163, 60), (183, 90), (210, 70), (192, 40)]},
    {'id': 'aparcamiento_noroeste_zoo', 'clase': 'asfalto',
     'poligono': [(-194, -549), (-161, -496), (-145, -500), (-75, -542), (-60, -562), (-52, -585), (-64, -600), (-120, -616), (-137, -610), (-150, -585)]},
]


def calco_1981(calco):
    c = dict(calco)
    c['lineas'] = [l for l in calco['lineas'] if l['id'] not in FUERA_LINEAS]
    for i, l in enumerate(c['lineas']):
        if l['id'] in ALARGA:
            antes, despues = ALARGA[l['id']]
            c['lineas'][i] = dict(l, puntos=[list(p) for p in antes] + l['puntos'] + [list(p) for p in despues])
    for i, l in enumerate(c['lineas']):                         # el brazo oeste del obelisco no se ve en 1983
        if l['id'] == 'obelisco_ancha':
            c['lineas'][i] = dict(l, puntos=[p for p in l['puntos'] if p[0] > -9])
    c['lineas'] += LINEAS
    c['zonas'] = [z for z in calco['zonas'] if z.get('id') not in FUERA_ZONAS]
    c['parterres'] = [z for z in calco['parterres'] if z.get('id') not in FUERA_PARTERRES]
    return c


def patio_de_1995(e):
    """El patio de servicio del noroeste del zoo (salida/zoo/caminos.json) es posterior: en 1983 allí hay pistas y arbolado."""
    q = e['poligono']
    return e['tipo'] == 'plaza' and max(p[0] for p in q) < -100 and max(p[1] for p in q) > -600


HOLGURA = .07      # m que queda el terreno por debajo de la losa del paseo sur (tools/comprobar_paseo.py exige 5 cm)


def muestras_paseo():
    """Puntos (x, y, z) cada 25 cm de la losa del paseo sur, según salida/lago/orilla.json."""
    f = Path(__file__).resolve().parents[1] / 'salida/lago/orilla.json'
    s = np.asarray(json.loads(f.read_text(encoding='utf-8'))['paseo_sur'], float)
    sal = []
    for p, q in zip(s[:-1], s[1:]):
        for u in np.linspace(0, 1, max(2, int(np.hypot(*(q[:2] - p[:2])) / .25) + 1)):
            r = p + (q - p) * u
            for w in np.linspace(0, 1, 17):
                sal.append((*(r[:2] + (r[2:4] - r[:2]) * w), r[4]))
    return np.array(sal)


def rebaja_paseo(xy, z, margen):
    """z con el terreno por debajo de la losa en su huella y `margen` metros alrededor."""
    s = muestras_paseo()
    d, i = cKDTree(s[:, :2]).query(xy, k=48, distance_upper_bound=margen)     # el más bajo de alrededor: en el extremo se pisan paños
    return np.minimum(z, np.r_[s[:, 2], np.inf][i].min(1) - HOLGURA)
