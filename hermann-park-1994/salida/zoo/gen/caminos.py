"""Calco de paseos, plazas y recintos del zoo sobre la aérea de 23/01/1995 (salida/zoo/caminos.json).

Los puntos van en píxeles del recorte de gen/recorte.py en que se calcaron (7 px/m): (x0, y1) es la esquina de arriba a la izquierda.
El orden del fichero es de abajo arriba: césped, tierra, arena, plaza, senda, agua.
"""
import json
import math
import sys

import numpy as np

sys.path.insert(0, "D:/dev/hermann-park-1994/tools")
import geo  # noqa: E402

R = "D:/dev/hermann-park-1994"
T = {"g": (0, 0), "t1": (-100, -560), "t2": (40, -620), "t3": (-250, -560), "t4": (-110, -700), "t5": (30, -760), "t6": (-140, -840),
     "t7": (0, -840), "t8": (-250, -700), "t9": (-110, -940), "t10": (0, -940), "t11": (-130, -1060), "t12": (-250, -880)}
CAPAS = []


def m(t, pts):
    x0, y1 = T[t]
    if t == "g":
        return [[float(x), float(y)] for x, y in pts]
    return [[round(x0 + u / 7, 1), round(y1 - v / 7, 1)] for u, v in pts]


def area(tipo, t, pts, nombre):
    CAPAS.append({"tipo": tipo, "nombre": nombre, "poligono": m(t, pts)})


def circulo(tipo, x, y, r, nombre, n=28):
    CAPAS.append({"tipo": tipo, "nombre": nombre, "poligono": [[round(x + r * math.cos(a), 1), round(y + r * math.sin(a), 1)] for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]})


def senda(t, pts, ancho, nombre, tipo="senda"):
    """Banda de un ancho dado siguiendo una línea, con las esquinas en inglete."""
    p = np.array(m(t, pts), float)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = np.c_[-d[:, 1], d[:, 0]]
    ni = np.vstack([n[0], (n[:-1] + n[1:]) / np.maximum(1 + (n[:-1] * n[1:]).sum(1), .6)[:, None], n[-1]])
    q = np.vstack([p + ni * ancho / 2, (p - ni * ancho / 2)[::-1]])
    CAPAS.append({"tipo": tipo, "nombre": nombre, "poligono": q.round(1).tolist()})


# ---- suelo de fondo del recinto: la valla
inv = {d["id"]: d for d in json.load(open(R + "/datos/inventario.json", encoding="utf-8"))["elementos"]}
valla = [[round(float(v), 1) for v in p[:2]] for p in inv["zoo_perimetro"]["linea_local"]]
CAPAS.append({"tipo": "cesped", "nombre": "suelo del recinto", "poligono": valla[:-1] if valla[0] == valla[-1] else valla})

# ---- patios de tierra y arena
area("tierra", "t8", [(610, 130), (660, 115), (775, 250), (700, 320), (600, 215)], "corral de camélidos norte")
area("tierra", "t8", [(400, 200), (560, 90), (620, 150), (480, 280)], "corral oeste 2")
area("arena", "t8", [(270, 700), (400, 690), (430, 830), (280, 830)], "corral oeste 3")
area("tierra", "t8", [(300, 520), (420, 500), (520, 640), (500, 700), (330, 650)], "corral oeste 4")
area("tierra", "t8", [(90, 930), (260, 960), (300, 1120), (130, 1100)], "corral suroeste")
area("cesped", "t12", [(60, 500), (260, 500), (410, 700), (330, 800), (130, 840), (60, 700)], "prado del oeste")
area("tierra", "t12", [(400, 210), (640, 230), (660, 420), (520, 430), (420, 330)], "patio de servicio oeste")
area("tierra", "t5", [(360, 230), (520, 240), (520, 390), (355, 370)], "solar de hierba rojiza (jirafas en el plano de 1999)")
CAPAS[-1]["tipo"] = "cesped"
area("tierra", "g", [(82, -738), (128, -740), (141, -776), (84, -756)], "obra de los guepardos")
area("tierra", "t5", [(600, 390), (690, 330), (770, 400), (770, 520), (690, 620), (600, 560)], "patio norte de elefantes")
area("tierra", "g", [(104, -880), (112, -875), (119, -878), (122, -882), (122, -892), (126, -902), (132, -905), (128, -912), (118, -918), (108, -915), (101, -905), (100, -892)], "patio de elefantes")
area("arena", "t10", [(510, 150), (590, 65), (690, 180), (650, 260), (560, 230)], "corral este 1")
area("arena", "t10", [(445, 245), (530, 225), (600, 310), (530, 420), (465, 340)], "corral este 2")
area("tierra", "t10", [(375, 400), (420, 370), (480, 470), (420, 520)], "corral este 3")
area("arena", "t10", [(305, 520), (380, 505), (475, 570), (480, 690), (385, 665), (300, 580)], "corral este 4")
area("arena", "t10", [(250, 630), (330, 600), (395, 690), (335, 805), (210, 755)], "corral este 5")
area("arena", "t10", [(145, 800), (245, 785), (320, 870), (190, 945), (115, 870)], "corral este 6")
area("cesped", "t9", [(625, 450), (760, 430), (930, 440), (980, 500), (980, 640), (850, 690), (700, 620)], "pradera de los rinocerontes")
area("tierra", "g", [(-33, -983), (-22, -978), (-8, -975), (15, -974), (30, -978), (44, -989), (40, -994), (20, -991), (0, -990), (-20, -991), (-31, -993)], "foso de los osos")
area("cesped", "g", [(-86, -967), (-84, -960), (-78, -951), (-70, -944), (-60, -939), (-50, -937), (-45, -939), (-42, -950), (-39, -965), (-38, -978), (-40, -987), (-62, -988), (-83, -987), (-86, -978)], "recinto de los leones")
area("tierra", "t9", [(270, 440), (420, 430), (440, 560), (300, 590)], "patio de los tigres")
area("cesped", "g", [(-105, -757), (-57, -758), (-57, -781), (-105, -780)], "flamencos")
area("tierra", "t11", [(760, 370), (850, 390), (900, 500), (880, 620), (790, 640), (740, 520)], "corral del zoo infantil (este)")
area("tierra", "t11", [(160, 420), (300, 450), (370, 560), (300, 620), (190, 540)], "corral del zoo infantil (oeste)")
area("tierra", "t11", [(390, 370), (520, 360), (560, 470), (450, 520)], "corral del zoo infantil (centro)")

# ---- plazas pavimentadas
area("plaza", "t1", [(575, 320), (640, 285), (720, 290), (810, 330), (945, 420), (975, 560), (975, 700), (880, 790), (700, 800), (690, 660), (610, 560), (570, 420)], "plaza de entrada")
area("plaza", "t1", [(690, 650), (880, 640), (900, 800), (860, 860), (700, 850), (650, 760)], "plaza de los leones marinos")
area("plaza", "g", [(-36, -640), (-27, -612), (-9, -598), (8, -603), (5, -625), (-8, -650), (-16, -678), (-28, -676), (-30, -658)], "plaza de las taquillas")
area("plaza", "g", [(-136, -655), (-190, -672), (-206, -660), (-214, -620), (-200, -590), (-150, -585), (-112, -645)], "patio de servicio del hospital")
area("plaza", "g", [(-30, -699), (30, -699), (30, -716), (-30, -716)], "cabecera norte del estanque")
area("plaza", "t4", [(380, 720), (470, 700), (540, 800), (660, 850), (560, 920), (430, 900)], "plaza al sur de la casa de aves")
area("plaza", "g", [(-18, -795), (33, -795), (33, -812), (-18, -812)], "cabecera sur del estanque")
area("cesped", "g", [(round(10 + 7 * math.cos(a), 1), round(-636 + 9 * math.sin(a), 1)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)], "parterre ovalado de la explanada")
circulo("plaza", -74.9, -883.9, 25.5, "anillo de la concesión central")
circulo("plaza", 94.5, -933.5, 13.5, "plazuela del puesto de comida este")
circulo("plaza", -91.2, -1125.3, 7, "plazuela del puesto de comida sur")
circulo("cesped", -74.9, -878.5, 7.5, "patio interior de la concesión")

# ---- paseos (t4: paseo blanco al oeste del estanque)
senda("g", [(-14.8, -682), (-15.5, -713), (-15.2, -760), (-14.6, -800), (-13, -811)], 5.5, "paseo oeste del estanque")
senda("g", [(27, -681), (31, -714), (32, -760), (32, -800), (30, -809)], 5, "paseo este del estanque")
senda("g", [(-124, -731), (-98, -716), (-70, -712), (-36, -713), (-14, -712), (31, -713), (60, -716), (76, -712)], 5, "paseo transversal norte")
senda("g", [(26, -620), (40, -636), (62, -649), (79, -665), (78, -690), (77, -712), (76, -740), (75, -778), (76, -806)], 6, "paseo de la entrada al este")
senda("t5", [(150, 270), (230, 300), (300, 320), (322, 345)], 4, "paseo junto a la casa de reptiles")
senda("t5", [(310, 130), (318, 250), (322, 345), (355, 378), (430, 395), (530, 412)], 5, "paseo de los guepardos")
senda("t5", [(380, 405), (470, 440), (530, 510), (580, 610), (575, 680), (510, 720), (455, 640), (440, 590)], 5.5, "lazo de los elefantes")
senda("t5", [(500, 720), (540, 740), (600, 700), (640, 640), (660, 620)], 4, "paseo al mirador de elefantes")
senda("t7", [(630, 80), (690, 160), (680, 240), (640, 300), (570, 380), (550, 440), (580, 520), (640, 560), (700, 595), (800, 620), (850, 660)], 6, "paseo este")
senda("t7", [(440, 330), (480, 420), (550, 485)], 4, "ramal de los primates")
senda("t4", [(330, 710), (420, 760), (450, 830), (420, 900), (390, 980)], 7, "bajada a la concesión")
senda("t4", [(520, 880), (600, 900), (700, 850), (790, 830), (860, 880), (960, 900)], 4, "pasarela de entrada a los primates")
senda("g", [(10, -811), (8, -825), (16, -838), (30, -846), (44, -856), (52, -872), (58, -892), (66, -908), (74, -925)], 3.5, "recorrido interior de Wortham")
senda("g", [(-42, -912), (-12, -908), (4, -912), (30, -914), (66, -911), (80, -922)], 5, "paseo central transversal")
senda("t6", [(560, 0), (610, 50), (640, 100)], 5, "paso al estanque de aves")
senda("g", [(-137, -840), (-133, -848), (-130, -856), (-122, -869), (-114, -878), (-108, -892), (-105, -908), (-102, -922), (-98, -937), (-95, -950), (-92, -963), (-88, -975), (-85, -990), (-83, -1005), (-80, -1020), (-75, -1030)], 6, "paseo oeste")
senda("g", [(-94, -962), (-89, -954), (-81, -945), (-71, -937), (-59, -933), (-48, -932), (-41, -935), (-36, -942)], 4.5, "paseo norte de los leones")
senda("t6", [(455, 450), (470, 500), (500, 560), (510, 590)], 3, "paso de la concesión")
senda("t9", [(470, 0), (515, 120), (540, 230), (510, 300), (500, 380), (540, 470), (585, 560), (620, 620), (690, 700), (720, 800), (740, 880), (760, 960)], 5.5, "paseo central sur")
senda("t9", [(555, 260), (640, 225), (700, 215), (800, 210), (880, 225)], 4, "mirador de los osos")
senda("t9", [(240, 540), (270, 620), (250, 700), (190, 800), (100, 830), (50, 880)], 5, "paseo de los felinos")
senda("t9", [(270, 620), (290, 690), (360, 710), (430, 715), (500, 650), (545, 610)], 3.5, "pasarela de los tigres")
senda("t11", [(760, 0), (840, 90), (890, 180), (900, 320), (860, 390)], 5, "paseo al zoo infantil")
senda("t11", [(900, 320), (790, 300), (700, 260), (590, 300), (480, 290), (360, 330), (250, 300), (150, 240), (80, 150), (40, 80)], 4, "paseo norte del zoo infantil")
senda("t11", [(150, 240), (200, 420), (300, 520), (380, 640), (470, 700), (600, 690), (720, 620), (760, 520), (900, 320)], 3.5, "vuelta del zoo infantil")
senda("t8", [(830, 720), (825, 810), (850, 880), (870, 980), (920, 1070), (990, 1180)], 5, "paseo oeste (tramo de los corrales)")
senda("t8", [(830, 720), (850, 660), (870, 560), (900, 420), (890, 250), (850, 100), (920, 10)], 4.5, "paseo oeste (norte)")
senda("t8", [(0, 740), (90, 795), (200, 822), (300, 860), (420, 900), (470, 970), (600, 1040), (750, 1060), (870, 980)], 4, "calle de servicio oeste")
senda("t8", [(640, 440), (560, 600), (470, 780), (420, 900)], 3.5, "calle de servicio de los corrales")
senda("g", [(-200, -872), (-199, -900), (-198, -930), (-196, -950), (-190, -970), (-184, -985)], 4, "calle de servicio suroeste")
senda("g", [(-184, -985), (-175, -1010), (-166, -1036), (-155, -1060), (-142, -1078), (-130, -1093), (-118, -1108)], 4.5, "pista de servicio del suroeste")
senda("g", [(-239, -1012), (-222, -1005), (-205, -997), (-184, -985), (-172, -970), (-160, -958), (-153, -942), (-151, -920), (-152, -895), (-154, -875)], 4, "cruce de servicio suroeste")
senda("g", [(-96, -958), (-104, -962), (-115, -968), (-135, -979), (-151, -989)], 3.5, "ramal oeste del paseo")
senda("g", [(-33, -976), (-20, -973), (-8, -971), (8, -971), (20, -972), (32, -970), (46, -967)], 4, "paseo sur de los felinos")
senda("g", [(-42, -925), (-40, -936), (-38, -948), (-36, -960), (-34, -973)], 3.5, "paseo al oeste de los felinos")
senda("g", [(-35, -943), (-25, -944), (-14, -943)], 3, "acceso a la casa de felinos")
senda("g", [(-4, -912), (-2, -921), (-3, -930), (0, -938)], 2.5, "senda de la casa de felinos (oeste)")
senda("g", [(23, -912), (19, -921), (16, -930), (15, -938)], 2.5, "senda de la casa de felinos (este)")
senda("g", [(-112, -752), (-56, -752)], 3, "paseo norte del jardín de flamencos")
senda("g", [(-110, -752), (-108, -770), (-109, -788)], 3, "paseo oeste del jardín de flamencos")
senda("g", [(-114, -788), (-55, -788)], 3.5, "paseo sur del jardín de flamencos")
senda("g", [(-56, -716), (-55, -752), (-55, -800)], 3, "paseo este del jardín de flamencos")
senda("g", [(-109, -788), (-113, -800), (-114, -818), (-113, -835), (-107, -852), (-99, -864), (-92, -868)], 3.5, "paseo oeste del estanque de aves")

# ---- agua
x = [geo.a_local(29.71513, -95.390918)]
area("agua", "g", [(6.5, -712), (14, -712), (14, -798), (6.5, -798)], "estanque central")
area("agua", "g", [(0, -683), (15, -683), (16, -693), (9, -699), (0, -696)], "piscina de los leones marinos")
area("agua", "g", [(-108, -812), (-94, -812), (-74, -803), (-64, -815), (-71, -845), (-68, -858), (-86, -861), (-101, -828)], "estanque de aves acuáticas")
circulo("agua", 3, -1030, 3, "bebedero de la pradera")
circulo("cesped", -86, -822, 5.5, "isla norte del estanque de aves")
circulo("cesped", -83, -843, 6, "isla sur del estanque de aves")

json.dump(CAPAS, open(R + "/salida/zoo/caminos.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(CAPAS), {t: sum(c["tipo"] == t for c in CAPAS) for t in ("cesped", "tierra", "arena", "plaza", "senda", "agua")})
