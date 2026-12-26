"""El calco de 1995 llevado a 1981: lo que sobra se quita y lo que faltaba se añade, visto en la ortofoto del 17/02/1983
(datos/base/orto_1983.*). Lo usan suelo_plano.py y suelo_malla.py; calco_1995.json no se toca."""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

# sendas y calzadas del calco que son posteriores a 1981
FUERA_LINEAS = {'jj_norte', 'jj_vuelta', 'jj_oeste_a', 'jj_oeste_b', 'jj_entrada', 'jj_entrada_b', 'jj_este',  # jardín japonés (1992)
                'columnata_a', 'columnata_b', 'columnata_c',          # triángulo de la plaza del cáncer (1993): en 1983 es césped
                'museo_paseo_b', 'museo_paseo_c',                     # cruzan el aparcamiento que había al norte del museo
                'teatro_arriba',                                      # lazo de 1995 en la colina del Miller
                'servicio_zoo',                                       # patio de servicio del zoo (Cite, 1983: obra prevista para 1983)
                # trozos sueltos del calco de 1995: en 1983 no se ven así
                'jardin_norte', 'jardin_oeste', 'jardin_pabellon', 'jardin_laberinto', 'jardin_este_a', 'jardin_este_b', 'jardin_este_c',
                'jardin_sur_a', 'jardin_sur_b', 'museo_paseo_a', 'museo_paseo_d', 'estanque_oeste', 'obelisco_c',
                'teatro_este', 'teatro_o1', 'teatro_lazo_b',
                # diferencias_1981.json: el abanico se rehace entero (Z2b-06); lazos posteriores (Z3-01, Z3-11)
                'jardin_abanico_a', 'jardin_abanico_b', 'jardin_abanico_c', 'jardin_abanico_d', 'loop_curva', 'sunset_enlace',
                # golf: diagonal corrida (Z7-07) y sendas que en 1983 son hierba (Z7-06)
                'golf_sureste', 'golf_senda_17', 'golf_senda_18', 'golf_senda_20',
                'golf_course_dr_b'}           # corrida 9-15 m al oeste (Z5-09): la de 1983 está en LINEAS
# calzadas del calco que se quedaban cortas: (puntos delante, puntos detrás) para que lleguen a su enlace
ALARGA = {'loop_oeste': ([(181, -82)], []),
          'hermann_dr_parque': ([], [(295, -258), (280, -270), (262, -286), (245, -302), (232, -318), (222, -335)]),
          'museo_norte': ([(-118, 22), (-98, 47), (-82, 64)], []),
          'teatro_arco': ([(270, -107), (262, -110)], []),
          'montrose_o': ([], [(-22, 46)])}
FUERA_ZONAS = {'aparcamiento_personal'}
FUERA_PARTERRES = set()          # los arriates y el paseo del sur, como en 1988-1989 (decisión del usuario, 25/12/2026)
FUERA_AGUAS = {'jardin_oeste', 'jardin_este',                        # estanques del jardín japonés
               'golf_norte', 'golf_central', 'golf_sur'}              # en 1983 no hay esos estanques del golf (Z7-01, Z7-02)

LINEAS = [
    {'id': 'calzada_noroeste_1983', 'clase': 'hormigon', 'ancho': 11,
     'puntos': [(-153, -134), (-168, -148), (-180, -164), (-186, -180), (-187.5, -200), (-186, -230), (-180, -257.5), (-171, -277.5), (-160, -294), (-146, -306), (-130, -319), (-115, -325), (-98, -329)]},
    {'id': 'miller_diagonal_1983', 'clase': 'hormigon', 'ancho': 5,
     'puntos': [(128.6, -214), (143, -201), (157, -189), (171, -177), (183, -173), (197, -170), (220, -164), (234, -156), (249, -146)]},
    {'id': 'miller_bajada_norte_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(151, -140), (161, -150), (166, -160), (173, -176)]},
    {'id': 'miller_anillo_1983', 'clase': 'senda', 'ancho': 2.5,
     'puntos': [(170, -272), (158, -253), (142, -232), (128.6, -214), (112, -201), (112, -186), (123, -171), (137, -155), (151, -140), (170, -132), (189, -129),
                (207, -127), (223, -129), (238, -136), (249, -146), (257, -168), (261, -195), (258, -220), (251.9, -233.9)]},
    # el camino que cruza el puente de peatones, a los dos lados (aérea del 17/02/1983; Bill Block, 1984, 3:20)
    {'id': 'puente_peatones_oeste', 'clase': 'hormigon', 'ancho': 3, 'puntos': [(-97, -428), (-94.5, -422.5), (-91, -418.6), (-87.5, -416.6), (-83.5, -415.4)]},
    {'id': 'puente_peatones_este', 'clase': 'hormigon', 'ancho': 2.6,
     'puntos': [(-61.5, -407.6), (-57, -406.8), (-50, -406.4), (-43, -405.8), (-37.5, -402.5), (-33.5, -396), (-30, -389), (-26, -383), (-21, -378)]},
    # paseos del Garden Center vistos en 1983
    {'id': 'jardin_sur_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(208, -18), (217, -20), (240, -26), (263, -33), (286, -41), (305, -52)]},
    {'id': 'jardin_diagonal_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(240, -26), (239, -20), (249, -6), (257, 14), (258, 32)]},
    {'id': 'jardin_norte_1983', 'clase': 'senda', 'ancho': 2.5,
     'puntos': [(211, 30), (234, 29), (258, 32), (280, 34), (297, 26), (309, 17), (320, 18), (333, 36), (342, 50)]},
    # datos/revision/diferencias_1981.json, confirmadas (aérea del 17/02/1983)
    {'id': 'privado_oeste_1983', 'clase': 'hormigon', 'ancho': 3, 'puntos': [(-451, 97), (-443, 85), (-436, 82), (-426, 84), (-419, 84), (-411, 80), (-409, 76)]},
    {'id': 'waverly_court_1983', 'clase': 'asfalto', 'ancho': 7.5, 'puntos': [(-222, 421), (-221, 410), (-219, 362)]},
    {'id': 'abanico_interior', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(420, -54), (425, -57.5), (432, -60), (438, -59.5), (445, -55), (449.5, -49.5)]},
    {'id': 'abanico_medio', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(415, -65), (423, -71.5), (432, -73.5), (441, -72.5), (448, -70), (455, -65), (459.5, -60.5)]},
    {'id': 'abanico_radial_a', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(420, -54), (415, -65)]},
    {'id': 'abanico_radial_b', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(443, -59), (449.5, -70)]},
    {'id': 'abanico_radial_c', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(410, -73), (407, -82)]},
    {'id': 'anillo_norte_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(324, -5), (325.5, -14), (330, -23.5)]},
    {'id': 'diagonal_zoo_1983', 'clase': 'asfalto', 'ancho': 8, 'puntos': [(-212, -722), (-180, -684), (-160, -664), (-140, -649), (-124, -637), (-114, -620), (-110, -605)]},
    {'id': 'enlace_pista_zoo', 'clase': 'asfalto', 'ancho': 5, 'puntos': [(-173.2, -687.9), (-178, -682)]},
    {'id': 'senda_oeste_s', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(-405, -549), (-385, -563), (-370, -582), (-350, -592)]},
    {'id': 'senda_oeste_n', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(-395, -532), (-370, -545)]},
    {'id': 'senda_plazoleta_a', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(-440.5, -602), (-439, -610), (-442, -622), (-443, -628)]},
    {'id': 'senda_plazoleta_b', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(-444, -655), (-451, -664), (-458, -669), (-469, -676), (-480, -683)]},
    {'id': 'camino_tren_1983', 'clase': 'tierra', 'ancho': 4, 'puntos': [(-267, -440), (-254, -449), (-238, -462), (-226, -473), (-217, -479), (-208, -484), (-201, -493), (-192, -502), (-187, -514)]},
    {'id': 'estanque_oeste_1983', 'clase': 'hormigon', 'ancho': 4.7, 'puntos': [(152, -543), (164, -528), (174, -515), (182, -502), (186, -488), (189.5, -475), (194, -462), (199, -455), (207, -450), (219, -451), (230, -455), (240, -461), (250, -467)]},
    {'id': 'estanque_ramal_a', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(195, -455), (194.5, -445), (199, -429), (205, -413), (207, -400)]},
    {'id': 'estanque_ramal_b', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(230, -455), (228, -447), (221, -435), (219.5, -423)]},
    {'id': 'senda_arbolado_1983', 'clase': 'senda', 'ancho': 3, 'puntos': [(189, -369), (187, -371), (184.5, -379), (180, -387.5), (173, -394), (164, -399), (158, -402), (151.5, -410)]},
    {'id': 'zanja_golf_1983', 'clase': 'tierra', 'ancho': 3, 'puntos': [(359, -707), (375, -717), (390, -727), (402, -737), (414, -745)]},
    {'id': 'golf_senda_norte_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(467, -897), (468, -903), (451, -930), (438, -960), (433, -988)]},
    {'id': 'golf_senda_17_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(415, -1118), (405, -1133), (395, -1163), (375, -1193), (363, -1217), (347, -1228), (347, -1260)]},
    {'id': 'golf_senda_18_sur', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(317, -1185), (307, -1210), (294, -1240), (292, -1260), (312, -1270), (332, -1260)]},
    {'id': 'golf_lazo_1983', 'clase': 'senda', 'ancho': 3, 'puntos': [(257, -816), (263, -811), (276, -809), (286, -814), (298, -824), (304, -832), (300, -840), (290, -848), (280, -849), (270, -845), (264, -836), (261, -827), (257, -816)]},
    {'id': 'golf_u_1983', 'clase': 'senda', 'ancho': 3, 'puntos': [(644, -769), (660, -792), (676, -808), (690, -822), (698, -833), (707, -834), (708, -827), (698, -815), (690, -800), (684, -782), (681, -762)]},
    {'id': 'golf_diagonal_1983', 'clase': 'senda', 'ancho': 3, 'puntos': [(606, -810), (630, -830), (656, -852), (676, -872), (688, -878), (695, -876)]},
    {'id': 'almeda_sur_oeste', 'clase': 'asfalto', 'ancho': 9, 'puntos': [(808, -1100), (797, -1120), (770, -1205), (750, -1275), (734, -1333), (714, -1400), (697, -1455), (686, -1500)]},
    {'id': 'almeda_sur_este', 'clase': 'asfalto', 'ancho': 9, 'puntos': [(820, -1103), (801, -1182), (776, -1276), (759, -1337), (740, -1402), (722, -1456), (720, -1481), (695, -1563), (687, -1604)]},
    {'id': 'acceso_este_1983', 'clase': 'senda', 'ancho': 3, 'puntos': [(768, -442), (780, -435), (806, -427), (835, -422), (890, -406)]},
    {'id': 'lazo_este_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(617, -288), (610, -293), (611, -300), (620, -312), (628, -325), (638, -330), (637, -322), (630, -310), (626, -296), (617, -288)]},
    {'id': 'golf_course_dr_b_1983', 'clase': 'asfalto', 'ancho': 7, 'puntos': [(361, -252), (373, -275), (382, -314), (388, -347), (391, -370), (390, -396), (386, -418), (383, -440), (382, -490), (361, -540), (340, -598), (323, -632)]},
    {'id': 'cuneta_golf_1983', 'clase': 'tierra', 'ancho': 2, 'puntos': [(589, -612), (564, -623), (550, -627), (537, -634), (526, -648), (519, -659), (510, -675), (512, -682), (525, -710)]},
    {'id': 'golf_senda_z5_1983', 'clase': 'senda', 'ancho': 2.5, 'puntos': [(448, -446), (456, -456), (460, -466), (461, -484), (462, -497), (482, -505)]},
    {'id': 'bayou_norte_1983', 'clase': 'senda', 'ancho': 3, 'puntos': [(400, -1521), (431, -1505), (459, -1484), (477, -1462), (493, -1434)]},
    {'id': 'bayou_sur_1983', 'clase': 'senda', 'ancho': 3, 'puntos': [(400, -1596), (441, -1582), (473, -1567), (501, -1550), (526, -1525), (546, -1495), (558, -1465), (565, -1435)]},
    {'id': 'dixie_drive_1983', 'clase': 'asfalto', 'ancho': 14, 'puntos': [(728, -1458), (847, -1497), (948, -1537), (1048, -1582)]},
    {'id': 'senda_bayou_oeste_1983', 'clase': 'senda', 'ancho': 3, 'puntos': [(238, -1270), (230, -1292), (223, -1315), (215, -1328), (207, -1332), (187, -1333)]},
    {'id': 'senda_bayou_ramal_1983', 'clase': 'senda', 'ancho': 2, 'puntos': [(211, -1275), (207, -1295), (195, -1310), (182, -1313)]},
]
APARCAMIENTOS = [
    {'id': 'patio_trasero_teatro', 'clase': 'hormigon', 'poligono': [(192, -296), (226, -294), (237, -330), (224, -346), (196, -342), (184, -316)]},
    {'id': 'aparcamiento_norte_museo', 'clase': 'asfalto', 'poligono': [(163, 60), (183, 90), (210, 70), (192, 40)]},
    {'id': 'aparcamiento_noroeste_zoo', 'clase': 'asfalto',
     'poligono': [(-194, -549), (-161, -496), (-145, -500), (-75, -542), (-60, -562), (-52, -585), (-64, -600), (-120, -616), (-137, -610), (-150, -585)]},
    {'id': 'losa_oeste_1983', 'clase': 'hormigon', 'poligono': [(-455, 90), (-440, 90), (-440, 100), (-455, 100)]},
    {'id': 'explanada_suroeste_museo', 'clase': 'hormigon', 'poligono': [(222, 48), (232, 52), (235, 70), (250, 82), (253, 93), (236, 95), (229, 83), (220, 75), (222, 62)]},
    {'id': 'explanada_oeste', 'clase': 'asfalto', 'poligono': [(-448, -322), (-433, -325), (-420, -329), (-428, -341), (-434, -351), (-439, -351), (-444, -340), (-453, -334)]},
    {'id': 'firme_noroeste_zoo_sur', 'clase': 'hormigon', 'poligono': [(-125, -580), (-66, -580), (-60, -607), (-108, -632), (-125, -628)]},
    {'id': 'aparcamiento_diagonal_1983', 'clase': 'asfalto', 'poligono': [(-390, -1045), (-345, -990), (-300, -1045), (-345, -1100)]},
    {'id': 'patio_servicio_zoo_1983', 'clase': 'hormigon', 'poligono': [(-189, -875), (-162, -875), (-162, -964), (-189, -964)]},
    {'id': 'glorieta_museo_1983', 'clase': 'asfalto', 'poligono': [(870, -340), (905, -340), (905, -400), (870, -400)]},
    {'id': 'aparcamiento_este_1983', 'clase': 'asfalto', 'poligono': [(748, -111), (759, -108), (817, -145), (802, -172), (780, -191), (766, -160)]},
    {'id': 'aparcamiento_calle_este', 'clase': 'asfalto', 'poligono': [(792, -480), (806, -487), (846, -532), (836, -548), (838, -580), (828, -580)]},
    {'id': 'ensanche_lazo_este', 'clase': 'senda', 'poligono': [(625, -320), (642, -320), (642, -333), (625, -333)]},
    {'id': 'aparcamiento_sur_bayou', 'clase': 'asfalto', 'poligono': [(-448, -1524), (-333, -1524), (-333, -1605), (-448, -1605)]},
    {'id': 'pavimento_suroeste', 'clase': 'asfalto', 'poligono': [(-490, -1470), (-455, -1470), (-455, -1600), (-490, -1600)]},
    {'id': 'solera_canal_1983', 'clase': 'hormigon', 'poligono': [(-66, -1562), (-35, -1562), (-35, -1578), (-66, -1578)]},
    {'id': 'aparcamiento_zoo_sur_1983', 'clase': 'asfalto', 'poligono': [(-257, -1148), (-150, -1217), (-210, -1290), (-315, -1220)]},
    {'id': 'aparcamiento_triangular_1983', 'clase': 'asfalto', 'poligono': [(-238, -1381), (-207, -1339), (-167, -1408)]},
    {'id': 'triangulo_golf_1983', 'clase': 'hormigon', 'poligono': [(323, -1228), (360, -1216), (343, -1242)]},
    {'id': 'losa_cruce_norte', 'clase': 'hormigon', 'poligono': [(492, -1403), (504, -1407), (500, -1419), (488, -1415)]},
    {'id': 'losa_cruce_sur', 'clase': 'hormigon', 'poligono': [(556, -1423), (568, -1427), (564, -1439), (552, -1435)]},
]


def franja(puntos, ancho):
    """Polígono de una franja recta de extremos (puntos) y `ancho` metros."""
    p = np.asarray(puntos, float)
    g = np.gradient(p, axis=0)
    n = np.c_[-g[:, 1], g[:, 0]] / np.hypot(*g.T)[:, None] * ancho / 2
    return np.r_[p + n, (p - n)[::-1]].round(2).tolist()


def elipse(cx, cy, a, b):
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    return np.c_[cx + a * np.cos(t), cy + b * np.sin(t)].round(2).tolist()


# lo que va encima de todo lo anterior: isletas, claros y el golf de 1983
PIEZAS = [
    ('canal_sur_bayou', 'canal', [(-113.2, -1542.9), (-104.8, -1534.3), (-61.8, -1581.7), (-70.2, -1590.3)]),
    ('rotonda_waverly', 'asfalto', elipse(-219, 362, 5, 5)),
    ('claro_camino_tren', 'tierra', elipse(-218, -492, 6, 4)),
    ('suelo_pelado_zoo', 'tierra', [(-234, -954), (-206, -954), (-206, -996), (-234, -996)]),
    ('franja_vegetal_zoo', 'pradera', [(-113, -622), (-66, -599), (-61, -607), (-108, -632)]),
    ('parterre_teatro_n', 'cesped', elipse(211.5, -311, 9, 8)),
    ('parterre_teatro_s', 'cesped', elipse(211, -338, 10, 8)),
    ('claro_estanque_central', 'arena', [(410, -758), (430, -762), (452, -778), (460, -790), (453, -797), (438, -795), (423, -783), (415, -773)]),
    ('green_1983', 'green', elipse(292, -868, 12, 12)),
    ('bunker_1983_o', 'arena', franja([(278, -876), (290, -884)], 5)),
    ('bunker_1983_e', 'arena', franja([(307, -874), (299, -886)], 5)),
    ('bunker_1983_diag', 'arena', franja([(827, -799), (835, -793), (843, -788)], 4)),
]
FUERA_BUNKERS = {'golf_bunker_09', 'golf_bunker_12', 'golf_bunker_13', 'golf_bunker_14', 'golf_bunker_19', 'golf_bunker_25'}   # Z7-03
# agua que no está en el calco de 1995: la media luna del estanque grande del golf (Z7-02)
AGUAS_1981 = {'golf_media_luna': {'nivel': 10.72, 'puntos': franja([(448, -799), (457, -804), (466, -804), (477, -797)], 6)}}
# manchas de firme de 1995 que barrio.py no debe pintar: en 1983 allí hay arbolado, césped o hierba
QUITAR_FIRME = [
    [(465, 155), (525, 155), (525, 182), (465, 182)],                                     # Z2a-10
    [(250, 265), (300, 332), (322, 318), (275, 250)],                                     # Z2a-11
    [(489, 88), (538, 160), (610, 117), (580, 60)],                                       # Z2b-01
    [(436, 155), (455, 158), (470, 143), (472, 122), (485, 112), (478, 106), (458, 118), (448, 125), (438, 140)],   # Z2b-03
    [(452, -4), (470, 4), (480, 2), (490, -6), (484, -15), (487, -27), (477, -39), (462, -30), (450, -10)],          # Z2b-05
    [(590, -1300), (675, -1300), (690, -1400), (665, -1440), (595, -1440)],               # fallos.json: era bosque
    [(915, -405), (936, -405), (936, -432), (915, -432)],                                 # Z5-16
    [(915, -1640), (990, -1640), (990, -1660), (915, -1660)],                             # Z8b-09
]
ARBOLADO_1983 = [QUITAR_FIRME[0], QUITAR_FIRME[2], QUITAR_FIRME[3], QUITAR_FIRME[5], QUITAR_FIRME[7]]


def calle_1983(osm, q):
    """Puntos del eje de hoy (n, 2) que sí se pintan."""
    x, y = q[:, 0], q[:, 1]
    if osm in ('way/1041371884', 'way/1123226927') or osm.startswith('way/10517681'):
        return ~((y < -1100) & (y > -1500))                    # Almeda: van las dos calzadas de LINEAS
    if osm == 'way/15368351':
        return (y < -1405) & (x > 645)                         # el lazo del conjunto que no existía
    if osm == 'way/45822022':
        return np.zeros(len(q), bool)                          # glorieta que en 1983 era aparcamiento (Z5-04)
    if osm == 'way/1123226928':
        return y < -1604                                       # la calzada este va en LINEAS (Z8b-05)
    if osm in ('way/1410977275', 'way/917684726', 'way/45781451'):
        return ~((x > 915) & (x < 990) & (y < -1640))          # Z8b-09
    return np.ones(len(q), bool)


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
    """Puntos (x, y, z) cada 25 cm de la cara de arriba de las losas del paseo del lago (mallas paseo_* de salida/lago)."""
    import json as _json
    import struct
    R = Path(__file__).resolve().parents[1] / 'salida/lago'
    inst = _json.loads((R / 'instancias.json').read_text(encoding='utf-8'))['instancias']
    sal = {}
    for malla in ('paseo_sur', 'paseo_este'):
        b = (R / f'{malla}.glb').read_bytes()
        n = struct.unpack('<I', b[12:16])[0]
        j, d = _json.loads(b[20:20 + n]), b[28 + n:]

        def acc(i):
            a = j['accessors'][i]
            v = j['bufferViews'][a['bufferView']]
            t = {5121: np.dtype('u1'), 5123: np.dtype('<u2'), 5125: np.dtype('<u4'), 5126: np.dtype('<f4')}[a['componentType']]
            k = {'SCALAR': 1, 'VEC3': 3}[a['type']]
            paso = v.get('byteStride', t.itemsize * k)
            ini = v.get('byteOffset', 0) + a.get('byteOffset', 0)
            return np.array([np.frombuffer(d, t, k, ini + i_ * paso) for i_ in range(a['count'])])

        x0, y0, z0 = inst[malla][0][:3]
        for m in j['meshes']:
            for pr in m['primitives']:
                v = acc(pr['attributes']['POSITION']).astype(float)
                v = np.c_[v[:, 0] + x0, -v[:, 2] + y0, v[:, 1] + z0]
                for T in v[acc(pr['indices']).ravel().reshape(-1, 3)]:
                    nor = np.cross(T[1] - T[0], T[2] - T[0])
                    if abs(nor[2]) < .9 * np.linalg.norm(nor) or not np.linalg.norm(nor):
                        continue                                        # solo las caras casi horizontales
                    k = int(max(np.hypot(*(T[a_, :2] - T[b_, :2])) for a_, b_ in ((0, 1), (1, 2), (2, 0))) / .2) + 1
                    for u in range(k + 1):
                        for w in range(k + 1 - u):
                            q = T[0] + (T[1] - T[0]) * u / k + (T[2] - T[0]) * w / k
                            c = (round(q[0] * 4), round(q[1] * 4))
                            if c not in sal or q[2] > sal[c][2]:
                                sal[c] = q
    return np.array(list(sal.values()))


@lru_cache(maxsize=1)
def _indice_paseo():
    """Se calcula una vez por montaje. Todas las celdas comparten el mismo paseo."""
    s = muestras_paseo()
    if not len(s):
        return None, None
    return cKDTree(s[:, :2]), np.r_[s[:, 2], np.inf]


def rebaja_paseo(xy, z, margen):
    """z con el terreno por debajo de la losa en su huella y al margen indicado."""
    arbol, cotas = _indice_paseo()
    if arbol is None:
        return z
    # En los extremos se solapan paños. Se mantiene la menor cota de los 48 vecinos.
    # Reservar ambas matrices para todo el plano superaba los 9 GiB.
    salida = np.array(z, dtype=np.result_type(z, cotas), copy=True)
    lo, hi = arbol.mins - margen, arbol.maxes + margen
    for inicio in range(0, len(xy), 32768):
        parte = slice(inicio, inicio + 32768)
        puntos = xy[parte]
        dentro = ((puntos >= lo) & (puntos <= hi)).all(axis=1)
        if not dentro.any():
            continue
        indices = arbol.query(puntos[dentro], k=48, distance_upper_bound=margen)[1]
        bloque = salida[parte]
        bloque[dentro] = np.minimum(bloque[dentro], cotas[indices].min(1) - HOLGURA)
    return salida
