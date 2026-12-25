"""python -X utf8 arboles80.py [modelo ...]   : mallas (nivel 0 y 1) y estampas de lejos en _trabajo/
   python -X utf8 arboles80.py montar        : atlas de lejos, nivel 2 y materiales.json
   python -X utf8 arboles80.py pelado x.png  : estampas de lejos sin hoja, para el invierno
   python -X utf8 arboles80.py ver a b c ... : lámina con esos modelos a la luz de la tarde

Los árboles de Hermann Park a finales de 1994 (generador copiado de San Francisco 1980): roble vivo, pino taeda, roble de agua, olmo, pacana y monte bajo. Cada uno: esqueleto que coloniza el volumen de su copa,
tubos con grosor de tubería, y ramillos fotografiados sobre la capa de fuera. El color de vértice lleva la luz del cielo que llega
adentro de la copa; su alfa es 0 en la madera. Todo va en un solo material (`veg_hoja`): un árbol, una llamada.
"""
import json
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np
from numba import njit
from scipy.spatial import cKDTree

AQUI = Path(__file__).parent
TEX, TRA = AQUI / "tex", AQUI / "_trabajo"
sys.path.insert(0, str(AQUI))
import raster  # noqa: E402

COLS, FILAS = 4, 8
Z = np.array((0.0, 0.0, 1.0))
TIRA = dict(platano=0, parda=1, rugosa=2, tutor=3, palmera=4, clara=5, pino=6, nudoso=7)

# perfil de la copa: (altura relativa, radio relativo)
OVAL = [(0, .30), (.08, .62), (.22, .90), (.42, 1), (.62, .95), (.80, .74), (.92, .45), (1, .06)]
BOLA = [(0, .45), (.06, .72), (.18, .93), (.38, 1), (.62, .97), (.80, .80), (.92, .52), (1, .08)]
ANCHA = [(0, .52), (.08, .82), (.25, 1), (.50, .98), (.72, .82), (.88, .55), (1, .10)]
ALTA = [(0, .30), (.06, .55), (.18, .86), (.36, 1), (.58, .92), (.76, .70), (.90, .42), (1, .05)]
HUSO = [(0, .25), (.08, .55), (.25, .90), (.45, 1), (.70, .82), (.88, .45), (1, .04)]
CONO = [(0, .75), (.06, 1), (.20, .92), (.40, .72), (.60, .50), (.80, .27), (.93, .10), (1, .02)]
SOMBRILLA = [(0, .30), (.10, .62), (.28, .92), (.46, 1), (.66, .94), (.84, .70), (.95, .38), (1, .06)]
MONTON = [(0, .92), (.15, 1), (.40, .96), (.65, .80), (.85, .52), (1, .08)]

# H alto, R radio, hb arranque de la copa, r radio del tronco; n ramillos de `tam` metros con esas celdas del atlas
A = {
    # plátanos jóvenes de la acera del Fairmont, casi una banda oscura seguida (HAER, 1981); con tutor
    "pl_joven_a": dict(H=6.2, R=1.90, hb=2.40, r=.060, tipo="guia", perfil=OVAL, corteza="platano", celdas=[3, 1, 3, 27, 0], n=1000, tam=.58, tutor=True, lob=.20, grumos=26),
    "pl_joven_b": dict(H=5.7, R=1.75, hb=2.30, r=.054, tipo="guia", perfil=BOLA, corteza="platano", celdas=[3, 1, 3, 27, 2], n=900, tam=.57, tutor=True, lob=.22, grumos=22),
    "pl_joven_c": dict(H=6.6, R=2.00, hb=2.55, r=.066, tipo="guia", perfil=ALTA, corteza="platano", celdas=[3, 1, 3, 27, 0], n=1080, tam=.58, tutor=True, lob=.20, grumos=28),
    # bolas recortadas y muy cerradas de Powell a Joice (1974 y 1979)
    "pl_bola_a": dict(H=6.9, R=2.65, hb=2.45, r=.115, tipo="vaso", brazos=5, perfil=BOLA, corteza="platano", celdas=[3, 1, 0, 27, 3], n=1750, tam=.60, lob=.10, grumos=44, junto=.25),
    "pl_bola_b": dict(H=6.6, R=2.85, hb=2.35, r=.125, tipo="vaso", brazos=6, perfil=BOLA, corteza="platano", celdas=[3, 1, 2, 27, 3], n=1850, tam=.61, lob=.12, grumos=46, junto=.25),
    # plátanos hechos de la acera norte (Joice, y la fila seguida de Quincy a Kearny)
    "pl_fila_a": dict(H=8.3, R=3.30, hb=2.15, r=.150, tipo="vaso", brazos=4, perfil=ANCHA, corteza="platano", celdas=[3, 27, 3, 0, 27], n=2050, tam=.68, lob=.20, grumos=52),
    "pl_fila_b": dict(H=7.8, R=3.20, hb=2.20, r=.140, tipo="vaso", brazos=5, perfil=BOLA, corteza="platano", celdas=[3, 27, 3, 2, 27], n=1980, tam=.67, lob=.22, grumos=50),
    "pl_fila_c": dict(H=7.1, R=2.80, hb=2.30, r=.130, tipo="vaso", brazos=4, perfil=OVAL, corteza="platano", celdas=[3, 27, 3, 1, 27], n=1750, tam=.64, lob=.22, grumos=44),
    # el del 780: tronco de 0,55 m, muñón a 3 m y brazos negros y retorcidos (Tim Welsh, 1983)
    "pl_nudoso": dict(H=7.2, R=2.80, hb=4.15, cruz=2.85, r=.255, tipo="nudoso", brazos=3, perfil=[(0, .62), (.14, .92), (.34, 1), (.60, .94), (.82, .70), (1, .12)], corteza="clara", corteza2="nudoso",
                      celdas=[0, 3, 2, 3], n=1300, tam=.58, lob=.46, grumos=11, junto=.86, vuelo=.10),
    # desmochados de Taylor
    "pl_desmochado": dict(H=4.2, R=1.40, hb=2.25, r=.120, tipo="desmochado", brazos=5, perfil=BOLA, corteza="platano", corteza2="nudoso", celdas=[0, 3, 27], n=640, tam=.54, lob=.20, grumos=11, junto=.7),
    # copas redondas y oscuras de Huntington Park
    "hunt_p": dict(H=5.2, R=2.30, hb=1.85, r=.125, tipo="vaso", brazos=5, perfil=BOLA, corteza="parda", celdas=[4, 5, 4], n=1250, tam=.56, lob=.12, grumos=34, junto=.3),
    "hunt_m": dict(H=6.4, R=3.10, hb=2.05, r=.175, tipo="vaso", brazos=5, perfil=BOLA, corteza="parda", celdas=[4, 5, 4], n=1650, tam=.64, lob=.13, grumos=46, junto=.3),
    "hunt_g": dict(H=7.5, R=3.95, hb=2.25, r=.225, tipo="vaso", brazos=6, perfil=BOLA, corteza="parda", celdas=[4, 5, 4], n=1950, tam=.74, lob=.14, grumos=58, junto=.3),
    # junto a la iglesia: alto y derecho, de hoja menuda y brillante; y los medianos de su lado
    "alamo": dict(H=17.0, R=3.10, hb=2.90, r=.230, tipo="guia", perfil=HUSO, corteza="clara", celdas=[7, 8], n=2350, tam=.76, lob=.24, grumos=70, sube=.75, junto=.5),
    # chopo lombardo de la fila de Quincy (foto de 1959; Royston conservó la fila): huso cerrado de ramas derechas desde abajo
    "chopo": dict(H=13.0, R=1.35, hb=.90, r=.170, tipo="guia", perfil=[(0, .34), (.06, .62), (.22, .92), (.45, 1), (.68, .82), (.86, .50), (1, .05)], corteza="rugosa", celdas=[7, 8, 7], n=1500, tam=.62, lob=.30, grumos=54, sube=2.6, junto=.5),
    "frondoso_c": dict(H=8.4, R=2.80, hb=2.50, r=.130, tipo="vaso", brazos=4, perfil=OVAL, corteza="clara", celdas=[7, 8, 8], n=1450, tam=.64, lob=.24, grumos=40, junto=.5),
    # pino de copa ancha con velas, árbol claro de ramas pálidas y frondosos de St. Mary's Square
    "pino": dict(H=9.6, R=5.60, hb=3.30, r=.260, tipo="vaso", brazos=6, perfil=SOMBRILLA, corteza="pino", celdas=[18, 19, 19], n=2650, tam=.66, lob=.18, grumos=60, sube=2.4, junto=.5, cara="fuera"),
    "claro": dict(H=6.2, R=2.80, hb=2.20, cruz=1.25, r=.105, tipo="vaso", brazos=5, perfil=ANCHA, corteza="clara", celdas=[9, 10], n=1300, tam=.54, lob=.34, grumos=20, junto=.88, vuelo=.30),
    "claro_fino": dict(H=6.8, R=1.55, hb=2.30, r=.055, tipo="guia", perfil=ALTA, corteza="clara", celdas=[9, 10], n=560, tam=.54, lob=.26, grumos=20, junto=.55),
    "plaza_m": dict(H=8.4, R=3.35, hb=2.50, r=.160, tipo="vaso", brazos=4, perfil=ANCHA, corteza="rugosa", celdas=[11, 15, 11], n=1650, tam=.70, lob=.22, grumos=48),
    "plaza_g": dict(H=8.8, R=4.60, hb=2.60, r=.230, tipo="vaso", brazos=5, perfil=ANCHA, corteza="rugosa", celdas=[11, 15, 11], n=2050, tam=.84, lob=.20, grumos=62),
    "plaza_xg": dict(H=9.6, R=5.80, hb=2.80, r=.300, tipo="vaso", brazos=6, perfil=ANCHA, corteza="rugosa", celdas=[11, 15, 15], n=2350, tam=.98, lob=.20, grumos=76),
    # Powell a Stockton: el ciprés ancho y negro, el del jardín del 850 y el fino
    "cipres": dict(H=10.0, R=4.00, hb=1.70, r=.260, tipo="guia", perfil=[(0, .42), (.08, .74), (.24, .98), (.46, 1), (.68, .86), (.86, .56), (1, .08)], corteza="rugosa", celdas=[20, 21], n=2450, tam=.74,
                   lob=.24, grumos=46, junto=.7, plano=.62, ao=1.1),
    "jardin": dict(H=5.6, R=2.60, hb=1.60, r=.110, tipo="vaso", brazos=5, perfil=ANCHA, corteza="rugosa", celdas=[15, 11, 15], n=1250, tam=.58, lob=.22, grumos=34),
    "fino": dict(H=7.0, R=1.50, hb=2.10, r=.060, tipo="guia", perfil=ALTA, corteza="parda", celdas=[6, 8, 6], n=640, tam=.50, lob=.26, grumos=20, junto=.5),
    # acera sur: copas densas y oscuras de hoja menuda
    "sur_bola": dict(H=4.6, R=2.60, hb=1.55, r=.115, tipo="vaso", brazos=5, perfil=BOLA, corteza="rugosa", celdas=[6, 14, 6], n=1350, tam=.56, lob=.12, grumos=38, junto=.3),
    "sur_alto": dict(H=7.3, R=2.90, hb=2.30, r=.150, tipo="vaso", brazos=5, perfil=OVAL, corteza="rugosa", celdas=[6, 11, 6], n=1600, tam=.62, lob=.20, grumos=44),
    "arbolillo": dict(H=3.9, R=1.60, hb=.55, r=.055, tipo="vaso", brazos=5, perfil=OVAL, corteza="parda", celdas=[6, 6, 11], n=760, tam=.46, lob=.22, grumos=24),
    # jardín de la mansión: cedro del Himalaya y laureles recortados; laurel de macetón (Grant)
    "cedro": dict(H=9.0, R=2.50, hb=.70, r=.130, tipo="cedro", perfil=CONO, corteza="rugosa", celdas=[26], n=1350, tam=.74, lob=.22, grumos=0, ao=1.1),
    "laurel": dict(H=3.2, R=1.55, hb=.90, r=.060, tipo="vaso", brazos=4, perfil=BOLA, corteza="parda", celdas=[6, 14], n=760, tam=.44, lob=.08, grumos=24, junto=.2),
    "bola_copa": dict(H=2.05, R=.50, hb=1.10, r=.022, tipo="vaso", brazos=4, perfil=BOLA, corteza="parda", celdas=[6, 14], n=260, tam=.24, lob=.05, grumos=10, junto=.1),
    "laurel_maceta": dict(H=2.6, R=.80, hb=1.05, r=.032, tipo="vaso", brazos=4, perfil=BOLA, corteza="parda", celdas=[6, 14], n=330, tam=.32, lob=.08, grumos=12, junto=.2),
    # el arbolito seco y retorcido de la escalera de Quincy (3 de agosto de 1979)
    "seco": dict(H=3.1, R=1.50, hb=1.20, cruz=.95, r=.060, tipo="nudoso", brazos=4, perfil=ANCHA, corteza="nudoso", celdas=[27, 6], n=70, tam=.30, lob=.35, grumos=9, junto=.8),
    # matas hasta el suelo
    "mata_g": dict(H=2.9, R=1.60, hb=.06, r=.045, tipo="mata", brazos=7, perfil=MONTON, corteza="parda", celdas=[14, 6, 14], n=820, tam=.46, lob=.18, grumos=26, junto=.35),
    "mata_m": dict(H=1.6, R=.95, hb=.04, r=.030, tipo="mata", brazos=6, perfil=MONTON, corteza="parda", celdas=[12, 14, 6], n=380, tam=.34, lob=.20, grumos=14, junto=.4),
    "mata_p": dict(H=.62, R=.42, hb=.02, r=.014, tipo="mata", brazos=5, perfil=MONTON, corteza="parda", celdas=[12, 14], n=130, tam=.20, lob=.18, grumos=6, junto=.4),
}
# ---- Hermann Park: especies con prueba en datos/investigacion/golf_y_arboles.json y fotos.json
ENCINA = [(0, .74), (.07, .95), (.22, 1), (.45, .95), (.68, .78), (.86, .50), (1, .10)]            # roble vivo: más ancho que alto, casi plano por abajo
CALVO = [(0, .70), (.06, .94), (.18, 1), (.36, .92), (.55, .74), (.74, .50), (.90, .24), (1, .05)]
TAEDA = [(0, .34), (.07, .70), (.18, .92), (.32, 1), (.50, .86), (.68, .66), (.84, .42), (.95, .20), (1, .05)]             # pino taeda adulto: fuste limpio y copa corta y rota arriba
A.clear()
A.update({
    # roble vivo (Quercus virginiana): hileras del estanque largo, paseos y Fannin, plantados desde 1920
    "vivo_a": dict(H=11.5, R=7.6, hb=2.5, cruz=2.0, r=.44, tipo="vaso", brazos=6, perfil=ENCINA, corteza="rugosa", celdas=[12, 13, 12], n=3200, tam=0.92, racimos=(58, 1.75, .62), lob=.36, grumos=70, junto=.62),
    "vivo_b": dict(H=9.5, R=5.8, hb=2.3, cruz=1.8, r=.32, tipo="vaso", brazos=5, perfil=ENCINA, corteza="rugosa", celdas=[13, 12, 13], n=2600, tam=0.84, racimos=(46, 1.45, .62), lob=.36, grumos=56, junto=.62),
    "vivo_c": dict(H=13.0, R=9.4, hb=2.9, cruz=2.2, r=.56, tipo="vaso", brazos=7, perfil=ENCINA, corteza="rugosa", celdas=[12, 13, 12], n=3400, tam=1.08, racimos=(64, 2.05, .62), lob=.40, grumos=80, junto=.62),
    # pino taeda (Pinus taeda): fustes desnudos en las fotos del tren y del lago (1982-1989)
    "taeda_a": dict(H=23.0, R=4.0, hb=11.0, r=.25, tipo="guia", perfil=TAEDA, corteza="pino", celdas=[18, 19, 18], n=1700, tam=0.86, racimos=(34, 1.15, .50), lob=.62, grumos=30, sube=.15, junto=.92, vuelo=.22),
    "taeda_b": dict(H=19.0, R=3.2, hb=8.0, r=.20, tipo="guia", perfil=TAEDA, corteza="pino", celdas=[19, 18, 18], n=1500, tam=0.8, racimos=(30, .98, .50), lob=.60, grumos=28, sube=.15, junto=.92, vuelo=.22),
    "taeda_c": dict(H=26.5, R=4.6, hb=14.0, r=.31, tipo="guia", perfil=TAEDA, corteza="pino", celdas=[18, 18, 19], n=1900, tam=0.94, racimos=(36, 1.30, .50), lob=.68, grumos=30, sube=.12, junto=.92, vuelo=.22),
    "taeda_j": dict(H=11.0, R=2.6, hb=2.6, r=.13, tipo="guia", perfil=CONO, corteza="pino", celdas=[18, 19], n=1500, tam=.82, lob=.26, grumos=44, sube=.35, junto=.5),
    # roble de agua (Quercus nigra)
    "nigra_a": dict(H=17.5, R=6.2, hb=4.2, r=.33, tipo="vaso", brazos=5, perfil=OVAL, corteza="parda", celdas=[14, 6, 14], n=2900, tam=0.92, racimos=(52, 1.55, .74), lob=.46, grumos=54, sube=.5, junto=.72),
    "nigra_b": dict(H=13.5, R=4.7, hb=3.4, r=.23, tipo="vaso", brazos=5, perfil=OVAL, corteza="parda", celdas=[14, 14, 6], n=2300, tam=0.82, racimos=(44, 1.25, .74), lob=.46, grumos=44, sube=.5, junto=.72),
    # caducos sin especie probada (olmo, almez, pacana son lo corriente en el bayou): sin hoja en la aérea de enero, con ella en octubre
    "olmo_a": dict(H=15.5, R=5.8, hb=3.8, r=.27, tipo="vaso", brazos=5, perfil=ANCHA, corteza="rugosa", celdas=[11, 15, 11], n=2500, tam=0.86, racimos=(50, 1.45, .68), lob=.50, grumos=46, sube=.4, junto=.78),
    "olmo_b": dict(H=11.0, R=4.2, hb=3.0, r=.18, tipo="vaso", brazos=5, perfil=OVAL, corteza="rugosa", celdas=[15, 11, 15], n=1950, tam=0.74, racimos=(42, 1.12, .68), lob=.50, grumos=38, sube=.4, junto=.78),
    "pacana": dict(H=19.5, R=6.8, hb=5.2, r=.34, tipo="vaso", brazos=5, perfil=OVAL, corteza="parda", celdas=[7, 8, 7], n=2600, tam=0.94, racimos=(50, 1.70, .72), lob=.52, grumos=46, sube=.6, junto=.80),
    # ciprés calvo (Taxodium distichum): el árbol más anotado hoy en la orilla del lago; tronco recto que ensancha abajo y pisos de ramas casi horizontales
    "calvo_a": dict(H=16.5, R=5.6, hb=2.7, r=.36, tipo="cedro", perfil=CALVO, corteza="parda", celdas=[20, 20, 20, 21], n=3600, tam=1.0, cortina=.50, lob=.30, grumos=0, ao=1.0, pisos=19, cae=.42, pie=1.5, alza=.22, vence=.10, rama=(.62, 1.25), tuerce=.07),
    "calvo_b": dict(H=11.5, R=3.7, hb=1.9, r=.23, tipo="cedro", perfil=CALVO, corteza="parda", celdas=[20, 20, 21, 20], n=2500, tam=.84, cortina=.34, lob=.28, grumos=0, ao=1.0, pisos=18, cae=.42, pie=1.4, alza=.25, vence=.14, rama=(.66, 1.2), tuerce=.06),
    "calvo_c": dict(H=7.0, R=1.9, hb=1.1, r=.10, tipo="cedro", perfil=CONO, corteza="parda", celdas=[20, 20, 20, 21], n=1250, tam=.60, cortina=.18, lob=.22, grumos=0, ao=1.0, pisos=17, cae=.36, pie=1.3, alza=.30, vence=.22, rama=(.75, 1.12), tuerce=.05),
    # sicómoro (Platanus occidentalis) y liquidámbar (Liquidambar styraciflua)
    "sicomoro": dict(H=19.5, R=5.6, hb=4.2, r=.33, tipo="guia", perfil=OVAL, corteza="platano", celdas=[0, 1, 2], n=2400, tam=.94, racimos=(48, 1.65, .74), lob=.46, grumos=46, sube=.4, junto=.75),
    "ambar": dict(H=16.0, R=4.3, hb=3.2, r=.25, tipo="guia", perfil=ALTA, corteza="rugosa", celdas=[26], n=2300, tam=.80, racimos=(44, 1.25, .72), lob=.40, grumos=42, sube=.4, junto=.7),
    "joven": dict(H=6.5, R=2.3, hb=1.9, r=.08, tipo="vaso", brazos=4, perfil=OVAL, corteza="parda", celdas=[14, 6, 11], n=1150, tam=0.52, racimos=(22, .72, .75), lob=.24, grumos=34, junto=.4),
    # monte bajo
    "mata_g": dict(H=2.6, R=1.5, hb=.06, r=.045, tipo="mata", brazos=7, perfil=MONTON, corteza="parda", celdas=[14, 6, 14], n=620, tam=.52, lob=.18, grumos=26, junto=.35),
    "mata_m": dict(H=1.4, R=.9, hb=.04, r=.030, tipo="mata", brazos=6, perfil=MONTON, corteza="parda", celdas=[12, 14, 6], n=330, tam=.36, lob=.20, grumos=14, junto=.4),
})
ESPECIALES = ["seto_a"]
CON_ESTAMPA = [*A]                         # 9 x 9 celdas, tres por árbol: caben 27; las matas pequeñas no la llevan
SIN_ESTAMPA = {"mata_g", "mata_m"}
ESTAMPA = [m for m in CON_ESTAMPA if m not in SIN_ESTAMPA]
LADO_L, REJ_L = 292 * 8, 8                # 292 px por estampa, como cuando cabían 7 x 7 en 2048
assert len(ESTAMPA) * 3 <= REJ_L ** 2, "no caben más estampas"


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ------------------------------------------------------------------ copa
class Copa:
    """Volumen de la copa: perfil de revolución con bultos."""

    def __init__(self, d, rng, centro=(0, 0)):
        self.R, self.z0, self.z1, self.c = d["R"], d["hb"], d["H"], np.array(centro, float)
        p = np.array(d["perfil"], float)
        self.h = np.linspace(0, 1, 81)
        self.r = np.interp(self.h, p[:, 0], p[:, 1])
        self.r = np.convolve(np.pad(self.r, 3, mode="edge"), np.ones(7) / 7, "valid")
        self.dirs = unit(rng.normal(size=(22, 3)))
        self.amp = rng.uniform(-1, .7, 22) * d["lob"]
        # el borde de abajo no es un plano: sube y baja con el rumbo
        self.fase = rng.uniform(0, 2 * np.pi, 4)
        self.vuelo = d.get("vuelo", .16 if d["perfil"] is not MONTON else .0) * min(self.z1 - self.z0, 1.4 * self.R)

    def bajo(self, a):
        f = sum(np.sin(k * a + self.fase[k - 1]) / k ** .6 for k in (1, 2, 3, 4)) / 2.2
        return self.z0 + self.vuelo * (f - .25)

    def bulto(self, x, y, h):
        u = unit(np.stack([x / self.R, y / self.R, 2 * h - 1], -1))
        return 1 + (np.exp(7 * (u @ self.dirs.T - 1)) @ self.amp)

    def radio(self, x, y, h):
        return self.R * np.interp(h, self.h, self.r) * self.bulto(x, y, h)

    def hondo(self, P):
        """1 en el eje, 0 en la superficie, negativo fuera."""
        x, y = P[:, 0] - self.c[0], P[:, 1] - self.c[1]
        b = self.bajo(np.arctan2(y, x))
        h = (P[:, 2] - b) / (self.z1 - b)
        f = 1 - np.hypot(x, y) / np.maximum(self.radio(x, y, np.clip(h, 0, 1)), 1e-3)
        return np.where((h < 0) | (h > 1), -1.0, f)

    def superficie(self, n, rng):
        Hc = self.z1 - self.z0
        w = self.r * self.R * np.sqrt(1 + (np.gradient(self.r, self.h) * self.R / Hc) ** 2) + 1e-6
        ac = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
        h = np.interp(rng.random(n), ac / ac[-1], self.h)
        a = rng.uniform(0, 2 * np.pi, n)
        r = self.radio(np.cos(a) * self.R, np.sin(a) * self.R, h)
        b = self.bajo(a)
        return np.stack([self.c[0] + r * np.cos(a), self.c[1] + r * np.sin(a), b + h * (self.z1 - b)], -1)

    def eje(self, P):
        """Punto del eje hacia el que mira cada punto de la superficie."""
        h = np.clip((P[:, 2] - self.z0) / (self.z1 - self.z0), 0, 1)
        k = .30 + .42 * h
        return np.stack([np.full(len(P), self.c[0]), np.full(len(P), self.c[1]), self.z0 + k * (self.z1 - self.z0)], -1)

    def meter(self, P, tope=.02):
        """Lo que se salga vuelve a la superficie."""
        P = P.copy()
        P[:, 2] = np.clip(P[:, 2], self.bajo(np.arctan2(P[:, 1] - self.c[1], P[:, 0] - self.c[0])) + .01, self.z1 - .02)
        f = self.hondo(P)
        m = f < tope
        d = P[m, :2] - self.c
        P[m, :2] = self.c + d * ((1 - tope) / np.maximum(1 - f[m], 1e-3))[:, None]
        return P


# ------------------------------------------------------------------ esqueleto
def esqueleto(d, copa, rng):
    """Nodos con su padre y su radio. Tronco, brazos según el porte y ramas que colonizan la copa."""
    pos, pad, gordo = [np.array((0, 0, -.12))], [-1], [d["r"] * 1.45 * d.get("pie", 1.0)]
    tipo, hb, H, R, r = d["tipo"], d["hb"], d["H"], d["R"], d["r"]
    deriva = rng.normal(0, .02, 2)

    def sigue(desde, dire, largo, r0, r1, paso=.24, vira=(0, 0, 0), ruido=.05):
        """Prolonga desde un nodo; devuelve los nuevos."""
        i, n, nuevos = desde, max(1, round(largo / paso)), []
        q = unit(np.array(dire, float))
        for k in range(n):
            q = unit(q + np.array(vira) * paso + rng.normal(0, ruido, 3))
            pos.append(pos[i] + q * largo / n)
            pad.append(i)
            gordo.append(r0 + (r1 - r0) * (k + 1) / n)
            i = len(pos) - 1
            nuevos.append(i)
        return nuevos

    ramas = []
    if tipo == "mata":
        for k in range(d["brazos"]):
            a = 2.4 * k + rng.uniform(-.3, .3)
            pos.append(np.array((math.cos(a) * .06, math.sin(a) * .06, -.05)))
            pad.append(-1)
            gordo.append(r)
            ramas += sigue(len(pos) - 1, (math.cos(a) * .7, math.sin(a) * .7, 1), min(H, R * 1.5) * .55, r, r * .5, .12)
        pos[0], gordo[0] = np.array((0, 0, -.3)), .001
    else:
        tr = sigue(0, (deriva[0], deriva[1], 1), d.get("cruz", hb) + .12, r * 1.08, r * .86, .22, ruido=.012)
        cruz = tr[-1]
        if tipo in ("guia", "cedro"):
            g = sigue(cruz, (deriva[0], deriva[1], 1), (H - hb) * (.94 if tipo == "cedro" else .80), r * .84, r * .10, .22, ruido=.035 if tipo == "guia" else .012)
            ramas += tr[-2:] + g
            if tipo == "guia":
                for k in range(9):                                      # ramas maestras alternas, abiertas hacia arriba
                    f = .02 + .70 * k / 8
                    i = g[int(f * (len(g) - 1))]
                    a = 2.4 * k + rng.uniform(-.4, .4)
                    ramas += sigue(i, (math.cos(a), math.sin(a), .75 + d.get("sube", .3)), R * (.62 - .25 * f), r * .42 * (1 - .5 * f), r * .16, .2, (0, 0, .5), .07)
            else:
                k = 0
                for f in np.linspace(.02, .94, d.get("pisos", 21)):                    # pisos de ramas que cuelgan por la punta
                    i = g[min(len(g) - 1, int(f * len(g)))]
                    largo = np.interp(f, copa.h, copa.r) * R * .92
                    for _ in range(3):
                        a = 2.4 * k + rng.uniform(-.3, .3)
                        k += 1
                        ramas += sigue(i, (math.cos(a), math.sin(a), d.get("alza", .35)), max(.25, largo * rng.uniform(*d.get("rama", (.82, 1.05)))), r * .30 * (1 - .75 * f) + .006, .005, .22, (0, 0, -d.get("vence", .55)), d.get("tuerce", .03))
        else:
            K = d["brazos"]
            abre = {"vaso": .85, "nudoso": .95, "desmochado": 1.15}[tipo]
            for k in range(K):
                a = 2 * math.pi * k / K + rng.uniform(-.35, .35)
                e = abre * rng.uniform(.75, 1.2)
                dire = (math.cos(a) * e, math.sin(a) * e, 1)
                i = cruz if k % 2 else tr[-2]
                if tipo == "vaso":
                    largo = min((H - hb) * .60, R * .95) * rng.uniform(.8, 1.08)
                    ramas += sigue(i, dire, largo, r * .62, r * .26, .22, (0, 0, .18), .09)
                elif tipo == "nudoso":
                    b = sigue(i, dire, rng.uniform(1.15, 1.7), r * .80, r * .58, .18, (0, 0, .5), .24)
                    for q in range(3):
                        a2 = a + (q - 1) * .9 + rng.uniform(-.3, .3)
                        b2 = sigue(b[-1], (math.cos(a2), math.sin(a2), rng.uniform(.5, 1.5)), rng.uniform(.6, 1.1), r * .46, r * .28, .16, (0, 0, .3), .22)
                        ramas += b2
                    ramas += b[-2:]
                else:
                    b = sigue(i, dire, rng.uniform(.50, .78), r * .56, r * .50, .13, (0, 0, .3), .12)
                    gordo[b[-1]] = r * .66                              # el muñón
                    ramas += b[-1:]
    # colonización
    n = {"desmochado": 320, "mata": 420, "cedro": 0}.get(tipo, int(260 + 95 * R * (H - hb) / 2))
    if n:
        S = copa.superficie(n * 2, rng)
        S = S + (copa.eje(S) - S) * np.minimum(rng.exponential(.26, n * 2), .9)[:, None]
        S = S[S[:, 2] > copa.z0 + .05][:n]
        D = .16 if tipo in ("desmochado", "mata") else .24
        activos = list(ramas)
        vivos = S
        for _ in range(70):
            if len(vivos) < 6 or len(pos) > 2600:
                break
            PA = np.array([pos[i] for i in activos])
            dist, ix = cKDTree(PA).query(vivos, distance_upper_bound=9 * D if _ > 6 else 30 * D)
            ok = np.isfinite(dist)
            if not ok.any():
                break
            suma = np.zeros((len(activos), 3))
            np.add.at(suma, ix[ok], unit(vivos[ok] - PA[ix[ok]]))
            crecen = np.unique(ix[ok])
            q = unit(unit(suma[crecen]) + np.array((0, 0, d.get("sube", .12) * .35)) + rng.normal(0, .12, (len(crecen), 3)))
            nuevos = PA[crecen] + q * D
            lejos = cKDTree(PA).query(nuevos)[0] > .35 * D
            if not lejos.any():
                break
            for i, p in zip(crecen[lejos], nuevos[lejos]):
                pos.append(p)
                pad.append(activos[i])
                gordo.append(0.0)
                activos.append(len(pos) - 1)
            vivos = vivos[cKDTree(nuevos[lejos]).query(vivos)[0] > 1.7 * D]
    pos, pad, gordo = np.array(pos), np.array(pad), np.array(gordo)
    # grosor de tubería: lo que cuelga de cada nodo
    e = 2.35
    hijos = np.zeros(len(pos), int)
    np.add.at(hijos, pad[pad >= 0], 1)
    puntas = np.where(hijos == 0, 1.0, 0.0)
    for i in range(len(pos) - 1, 0, -1):
        if pad[i] >= 0:
            puntas[pad[i]] += puntas[i]
    r0 = r * .80 / max(1.0, puntas[min(len(pos) - 1, 1)]) ** (1 / e)
    if tipo == "mata":
        r0 = .004
    tub = np.clip(r0, .0035, .011) * np.maximum(puntas, 1) ** (1 / e)
    rad = np.maximum(gordo, np.minimum(tub, r * .5))
    return pos, pad, rad


def cadenas(pos, pad, rad):
    """Parte el árbol en cadenas: por cada nodo sigue el hijo más gordo; los demás empiezan otra."""
    hijos = [[] for _ in pos]
    for i, p in enumerate(pad):
        if p >= 0:
            hijos[p].append(i)
    peso = np.zeros(len(pos))
    for i in range(len(pos) - 1, -1, -1):
        peso[i] = rad[i] * 10 + 1e-3 + max((peso[h] for h in hijos[i]), default=0) * .2
    out, pila = [], [(-1, i) for i, p in enumerate(pad) if p < 0]
    while pila:
        viene, i = pila.pop()
        c = [i] if viene < 0 else [viene, i]
        while hijos[i]:
            hs = sorted(hijos[i], key=lambda h: -peso[h])
            pila += [(i, h) for h in hs[1:]]
            i = hs[0]
            c.append(i)
        if len(c) > 1:
            R = rad[c].copy()
            if viene >= 0:
                R[0] = min(R[0], R[1] * 1.15)                 # nace del gordo con su propio grosor
            out.append((pos[c], R))
    return out


def aligerar(P, R, tol):
    """Douglas-Peucker; conserva también los cambios de grosor."""
    if len(P) < 3:
        return P, R
    a, b = P[0], P[-1]
    ab = b - a
    t = np.clip((P - a) @ ab / max(ab @ ab, 1e-9), 0, 1)
    dd = np.linalg.norm(P - a - t[:, None] * ab, axis=1) + .8 * np.abs(R - (R[0] + (R[-1] - R[0]) * t))
    k = int(dd.argmax())
    if dd[k] < tol:
        return P[[0, -1]], R[[0, -1]]
    p1, r1 = aligerar(P[:k + 1], R[:k + 1], tol)
    p2, r2 = aligerar(P[k:], R[k:], tol)
    return np.concatenate([p1[:-1], p2]), np.concatenate([r1[:-1], r2])


# ------------------------------------------------------------------ malla
class Malla:
    def __init__(self):
        self.g, self.n = [], 0

    def mete(self, P, N, UV, C, T):
        self.g.append((P, N, UV, C, np.asarray(T) + self.n))
        self.n += len(P)

    def junta(self):
        P, N, UV, C, T = (np.concatenate([g[i] for g in self.g]) for i in range(5))
        return P.astype(np.float32), unit(N).astype(np.float32), UV.astype(np.float32), C.astype(np.float32), T.astype(np.int64)

    def tubo(self, P, R, lados, tira, oc=1.0, periodo=1.6, tapa=False):
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        cortes = np.arange(periodo, l[-1], periodo)
        cortes = cortes[np.min(np.abs(cortes[:, None] - l[None]), 1) > .02] if len(cortes) else cortes
        if len(cortes):
            t = np.sort(np.concatenate([l, cortes]))
            P = np.stack([np.interp(t, l, P[:, k]) for k in range(3)], -1)
            R, l = np.interp(t, l, R), t
        n = len(P)
        tan = unit(np.concatenate([P[1:2] - P[:1], P[2:] - P[:-2], P[-1:] - P[-2:-1]])) if n > 2 else np.repeat(unit(P[1:] - P[:1]), 2, 0)
        u = np.cross(tan[0], (1, 0, 0) if abs(tan[0][0]) < .8 else (0, 1, 0))
        u /= np.linalg.norm(u)
        ang = np.linspace(0, 2 * np.pi, lados + 1)
        cs, sn = np.cos(ang), np.sin(ang)
        ancho = min(1.0, math.pi * max(R[0], .01) / .8)
        uu = (tira + .02 + .96 * ancho * (1 - np.abs(1 - 2 * np.arange(lados + 1) / lados))) / 8
        f = l / periodo % 2
        vv = (7 + .006 + .988 * np.where(f > 1, 2 - f, f)) / FILAS
        V, N, UV = [], [], []
        for i in range(n):
            u = u - tan[i] * (u @ tan[i])
            u /= max(np.linalg.norm(u), 1e-9)
            w = np.cross(tan[i], u)
            d = cs[:, None] * u + sn[:, None] * w
            V.append(P[i] + d * R[i])
            N.append(d)
            UV.append(np.stack([uu, np.full(lados + 1, vv[i])], -1))
        a = (np.arange(n - 1)[:, None] * (lados + 1) + np.arange(lados)).ravel()
        T = np.concatenate([np.stack([a, a + 1, a + lados + 2], -1), np.stack([a, a + lados + 2, a + lados + 1], -1)])
        V, N, UV = np.concatenate(V), np.concatenate(N), np.concatenate(UV)
        if tapa:
            b = (n - 1) * (lados + 1)
            T = np.concatenate([T, np.stack([np.full(lados - 2, b), b + np.arange(1, lados - 1), b + np.arange(2, lados)], -1)])
        oc = np.broadcast_to(np.asarray(oc, float).reshape(-1, 1), (len(V), 1)) if np.ndim(oc) == 0 else np.asarray(oc).reshape(-1, 1)
        self.mete(V, N, UV, np.concatenate([np.repeat(oc, 3, 1), np.zeros((len(V), 1))], 1), T)

    def cartas(self, pie, eje, cara, tam, celda, centro, tinte, plano=False, ala=.17, caida=.10, suave=.75, ancho=1.0):
        """Ramillos: rectángulos doblados por el nervio. Todo por columnas (M filas)."""
        M = len(pie)
        eje = unit(eje)
        lado = unit(np.cross(eje, cara))
        alto = np.cross(lado, eje)
        cols = np.array([-.5, .5]) if plano else np.array([-.5, 0, .5])
        c, f = np.meshgrid(cols, np.array([0.0, 1.0]))
        c, f = c.ravel(), f.ravel()                                       # fila de abajo y fila de arriba
        m = len(cols)
        t = np.asarray(tam, float).reshape(-1, 1)
        P = pie[:, None] + lado[:, None] * (c * t * ancho)[..., None] + eje[:, None] * (f * t)[..., None]
        P = P - alto[:, None] * ((c != 0) * t * (0 if plano else 1) * np.broadcast_to(np.asarray(ala, float).reshape(-1, 1), (M, 1)))[..., None]
        P[..., 2] -= f * t * np.broadcast_to(np.asarray(caida, float).reshape(-1, 1), (M, 1))
        N = unit(P - centro[:, None]) * suave + alto[:, None] * .5 + lado[:, None] * (.5 * c)[None, :, None] + Z * .28
        cx, cy = celda % COLS, celda // COLS
        e = 3 / 512
        U = (cx[:, None] + .5 + c * (1 - 2 * e)) / COLS
        V = (cy[:, None] + 1 - e - f * (1 - 2 * e)) / FILAS
        C = np.concatenate([np.repeat(tinte[:, None], 2 * m, 1), np.ones((M, 2 * m, 1))], -1)
        k = np.arange(m - 1)
        cara_ = np.concatenate([np.stack([k, k + 1, k + m + 1], -1), np.stack([k, k + m + 1, k + m], -1)])
        T = (np.arange(M)[:, None, None] * 2 * m + cara_).reshape(-1, 3)
        self.mete(P.reshape(-1, 3), N.reshape(-1, 3), np.stack([U, V], -1).reshape(-1, 2), C.reshape(-1, 4), T)

    def caja(self, x0, x1, y0, y1, z0, z1, celda, oc=.8, m=1.0):
        """Alma cerrada de follaje, sin fondo; UV en metros dentro de su celda."""
        cx, cy = celda % COLS, celda // COLS
        for eje, s in ((0, -1), (0, 1), (1, -1), (1, 1), (2, 1)):
            lim = ((x0, x1), (y0, y1), (z0, z1))
            o = [a for a in range(3) if a != eje]
            P = np.zeros((4, 3))
            for q, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
                P[q, eje], P[q, o[0]], P[q, o[1]] = lim[eje][(s + 1) // 2], lim[o[0]][a], lim[o[1]][b]
            uv = np.stack([(P[:, o[0]] - P[:, o[0]].min()) / m, (P[:, o[1]] - P[:, o[1]].min()) / m], -1)
            uv = np.clip(uv, 0, 1) * .98 + .01
            uv = np.stack([(cx + uv[:, 0]) / COLS, (cy + 1 - uv[:, 1]) / FILAS], -1)
            N = np.zeros((4, 3))
            N[:, eje] = s
            T = np.array([(0, 1, 2), (0, 2, 3)])
            if np.cross(P[1] - P[0], P[2] - P[0])[eje] * s < 0:
                T = T[:, ::-1]
            g = oc * (.45 + .55 * np.clip((P[:, 2] - z0) / max(z1 - z0, 1e-3), 0, 1))
            self.mete(P, N, uv, np.concatenate([np.repeat(g[:, None], 3, 1), np.ones((4, 1))], 1), T)


# ------------------------------------------------------------------ luz del cielo dentro de la copa
@njit(cache=True, fastmath=True)
def _cielo(P, N, G, o, c, dirs, w, paso, n):
    out = np.empty(P.shape[0])
    a, b, e = G.shape
    for i in range(P.shape[0]):
        s = t = 0.0
        for d in range(dirs.shape[0]):
            k = w[d] * (.40 + .60 * max(0.0, N[i, 0] * dirs[d, 0] + N[i, 1] * dirs[d, 1] + N[i, 2] * dirs[d, 2]))
            tau = 0.0
            for q in range(1, n):
                x = int((P[i, 0] + dirs[d, 0] * paso * q - o[0]) / c)
                y = int((P[i, 1] + dirs[d, 1] * paso * q - o[1]) / c)
                z = int((P[i, 2] + dirs[d, 2] * paso * q - o[2]) / c)
                if x < 0 or y < 0 or z < 0 or x >= a or y >= b or z >= e:
                    break
                tau += G[x, y, z] * paso
            s += k * np.exp(-tau)
            t += k
        out[i] = s / t
    return out


DIRS = []
for _h, _k, _w in ((72, 5, 1.0), (42, 8, .95), (14, 8, .62), (-25, 5, .24)):
    for _i in range(_k):
        _a = 2 * math.pi * (_i + _h * .013) / _k
        DIRS.append((math.cos(_a) * math.cos(math.radians(_h)), math.sin(_a) * math.cos(math.radians(_h)), math.sin(math.radians(_h)), _w))
DIRS = np.array(DIRS)


def cielo(P, N, centros, areas, celda=.28, ext=.26):
    """Fracción de cielo que ve cada punto a través del follaje (0 a 1)."""
    o = centros.min(0) - .6
    dim = np.ceil((centros.max(0) + .6 - o) / celda).astype(int) + 1
    G = np.zeros(dim)
    i = ((centros - o) / celda).astype(int)
    np.add.at(G, (i[:, 0], i[:, 1], i[:, 2]), areas * ext / celda ** 3)
    from scipy.ndimage import uniform_filter
    G = uniform_filter(G, 3, mode="constant")
    return _cielo(P.astype(float), N.astype(float), G, o, celda, DIRS[:, :3].copy(), DIRS[:, 3].copy(), .2, 26)


def matiz(ao, rng, n, tinte, var, k=1.0):
    """Color de vértice: dentro de la copa la luz llega filtrada, más verde."""
    a = np.clip((.17 + .95 * ao) ** k, .12, 1.0)
    v = 1 - var * rng.random(n)
    t = np.array(tinte) * (1 - np.array((.10, .0, .10)) * rng.random((n, 1)))
    c = np.stack([a ** 1.08, a, a ** 1.14], -1)
    return np.clip(c * (v[:, None] * t), 0, 1)


# ------------------------------------------------------------------ árbol
def racimos(d, copa, nodos, rng):
    """Copa abierta: racimos de hojas en la punta de las ramas, con cielo entre ellos. Devuelve además el centro de cada racimo (de ahí sale su luz)."""
    n, nr, rc, chato = d["n"], *d["racimos"]
    P = nodos[0]
    f = copa.hondo(P)
    P = P[(f > .02) & (f < .80)]
    P = P[rng.permutation(len(P))]
    # puntas repartidas: las de fuera primero, sin amontonarse; las de dentro rellenan
    sep, cen = rc * 1.18, [nodos[0][nodos[0][:, 2].argmax()] - Z * rc * .35]          # la guía siempre acaba en hoja
    orden = np.argsort(copa.hondo(P) + rng.uniform(0, .35, len(P)))
    for q in P[orden]:
        if all(((q - c_) * (1, 1, 1 / chato ** .5)) @ ((q - c_) * (1, 1, 1 / chato ** .5)) > sep ** 2 for c_ in cen):
            cen.append(q)
            if len(cen) == nr:
                break
    cen = np.array(cen)
    r = rc * rng.uniform(.62, 1.28, len(cen))
    r *= 1 - .35 * np.clip((cen[:, 2] - copa.z0) / (copa.z1 - copa.z0), 0, 1) ** 2       # arriba, más menudos
    k = rng.choice(len(cen), n, p=r ** 2 / (r ** 2).sum())
    u = unit(rng.normal(size=(n, 3)) + (0, 0, .42))                                   # la hoja va encima y a los lados: por abajo se ve la rama
    p = cen[k] + u * (r[k] * rng.uniform(.25, 1, n) ** .45)[:, None] * (1, 1, chato) + rng.normal(0, .10 * rc, (n, 3))
    fuera = unit(p - cen[k])
    eje = unit(fuera * .8 + Z * d.get("sube", .12) + rng.normal(0, .5, (n, 3)))
    cara = unit(fuera * .45 + Z * .65 + rng.normal(0, .5, (n, 3)))
    luz = .62 * (cen[k] - Z * r[k][:, None] * chato * .55) + .38 * copa.eje(p)
    return p, eje, cara, d["tam"] * rng.uniform(.72, 1.12, n), rng.choice(d["celdas"], n), luz


def follaje(d, copa, nodos, rng):
    """Sitio, rumbo, cara, tamaño y celda de cada ramillo."""
    n, tipo = d["n"], d["tipo"]
    if tipo == "cedro":
        # a lo largo de las ramas de cada piso, colgando
        P, dirr = nodos
        i = rng.integers(0, len(P), n)
        p = P[i] + rng.normal(0, .07, (n, 3))
        eje = unit(dirr[i] + rng.normal(0, .55, (n, 3)) * (1, 1, .35) + Z * -d.get("cae", .18))
        cara = unit(Z + rng.normal(0, .3, (n, 3)))
        if "cortina" in d:                                     # ciprés calvo: las ramillas cuelgan bajo cada rama y cierran el hueco entre pisos
            llano = unit(dirr[i] * (1, 1, 0) + rng.normal(0, .55, (n, 3)) * (1, 1, 0) + 1e-6)
            baja = np.minimum(rng.exponential(d["cortina"], n), 3.2 * d["cortina"])
            p = P[i] + rng.normal(0, d["cortina"] * .55, (n, 3)) * (1, 1, .35) - Z * baja[:, None]
            p[:, 2] = np.maximum(p[:, 2], copa.z0 - .3)
            eje = unit(llano * .55 + Z * .85 + rng.normal(0, .22, (n, 3)))
            fuera = unit((p - copa.eje(p)) * (1, 1, 0) + 1e-6)
            cara = unit(fuera * .8 + Z * .35 + rng.normal(0, .55, (n, 3)))
        f = np.clip((p[:, 2] - copa.z0) / (copa.z1 - copa.z0), 0, 1)
        return p, eje, cara, d["tam"] * rng.uniform(.75, 1.15, n) * (1 - .45 * f), rng.choice(d["celdas"], n)
    junto = d.get("junto", .55)
    ng = int(n * junto) if d["grumos"] else 0
    S = copa.superficie(n - ng, rng)
    p = S + (copa.eje(S) - S) * np.minimum(rng.exponential(.16, n - ng), .8)[:, None]
    if ng:
        # penachos: centros repartidos por la superficie, sin amontonarse
        cand = copa.superficie(d["grumos"] * 14, rng)
        cen, sep = [cand[0]], 1.05 * math.sqrt(2 * math.pi * d["R"] * (d["H"] - d["hb"]) / d["grumos"])
        for q in cand[1:]:
            if min(np.linalg.norm(q - c) for c in cen) > sep * .72:
                cen.append(q)
        cen = np.array(cen[:d["grumos"]])
        fuera = unit(cen - copa.eje(cen))
        cen = cen + fuera * rng.uniform(-.10, .06, (len(cen), 1)) * d["R"]
        k = rng.integers(0, len(cen), ng)
        g = rng.normal(0, 1, (ng, 3)) * sep * (.33 if junto < .8 else .27)
        en_n = (g * fuera[k]).sum(1, keepdims=True)
        g = g - fuera[k] * en_n * .45
        if d.get("plano"):
            g[:, 2] *= d["plano"]
        p = np.concatenate([p, copa.meter(cen[k] + g, -.06)])
    fuera = unit(p - copa.eje(p))
    sube = d.get("sube", .12)
    eje = unit(fuera * .75 + Z * sube + rng.normal(0, .55, (n, 3)))
    cara = unit(fuera * .55 + Z * .55 + rng.normal(0, .62, (n, 3)))
    if d.get("cara") == "fuera":                                   # brotes de pie, vistos de frente
        eje = unit(Z + fuera * .22 + rng.normal(0, .20, (n, 3)))
        cara = unit(fuera * (1, 1, .2) + rng.normal(0, .35, (n, 3)))
    if d.get("plano"):
        eje[:, 2] *= .45
        cara = unit(Z + fuera * .35 + rng.normal(0, .30, (n, 3)))
    tam = d["tam"] * rng.uniform(.80, 1.16, n)
    return p, eje, cara, tam, rng.choice(d["celdas"], n)


def arbol(nombre):
    """-> [malla nivel 0, malla nivel 1] como (P, N, UV, C, T)."""
    d = A[nombre]
    rng = np.random.default_rng(int.from_bytes(nombre.encode(), "little") % 2 ** 32)
    copa = Copa(d, rng)
    pos, pad, rad = esqueleto(d, copa, rng)
    cads = cadenas(pos, pad, rad)
    con = pad >= 0
    dirr = np.zeros_like(pos)
    dirr[con] = unit(pos[con] - pos[pad[con]])
    finos = (rad < d["r"] * .33) & (pos[:, 2] > d["hb"] * .9)
    luz = None
    if "racimos" in d:
        p, eje, cara, tam, celda, luz = racimos(d, copa, (pos[finos], dirr[finos]), rng)
    else:
        p, eje, cara, tam, celda = follaje(d, copa, (pos[finos], dirr[finos]), rng)
    n = len(p)
    pie = p - eje * tam[:, None] * .55
    centro = copa.eje(p) if luz is None else luz
    areas = tam ** 2 * .5
    fuera = unit(p - centro)
    ao0 = cielo(p + fuera * .05, fuera, p, areas)
    ref = np.percentile(ao0, 96)
    k = d.get("ao", 1.0)
    tinte = d.get("tinte", (1, 1, 1))
    color = matiz(np.clip(ao0 / ref, 0, 1), rng, n, tinte, .30, k)
    if luz is not None:                                      # ninguna rama sigue desnuda más allá de sus hojas
        hoja, corta = cKDTree(p), []
        for P, R in cads:
            dist_ = hoja.query(P)[0]
            fina = R.max() < .04
            cerca = np.nonzero(dist_ < (.20 if fina else .45))[0]
            fin = cerca[-1] + 1 if len(cerca) else (len(P) if R.max() > .10 else 0)
            if fina and (dist_ < .35).mean() < .45:           # ramita que va casi toda al aire
                fin = 0
            if fin > 1:
                corta.append((P[:fin], R[:fin]))
        cads = corta
    out = []
    for nivel in (0, 1):
        m = Malla()
        # madera: de lo gordo a lo fino hasta gastar su parte
        tope = (2300 if n > 900 else 1300) if nivel == 0 else (420 if n > 900 else 260)
        gasto = 0
        if "corteza2" in d:
            partes = []
            for P, R in cads:
                k = int(np.searchsorted(P[:, 2], d.get("cruz", d["hb"]) - .15)) if P[0][2] < .5 else 0
                partes += [(P[:k + 1], R[:k + 1]), (P[k:], R[k:])] if 0 < k < len(P) - 1 else [(P, R)]
        else:
            partes = cads
        for P, R in sorted(partes, key=lambda c: -c[1].max() * (1 + .15 * len(c[0]) ** .5)):
            if R.max() < (.006 if nivel == 0 else .016):
                continue
            rm = R.max()
            P, R = aligerar(P, R, (.022 + .25 * rm * (rm < .05)) * (1 if nivel == 0 else 2.4))
            lados = 10 if rm > .12 else 8 if rm > .07 else 6 if rm > .035 else 4 if rm > .015 else 3
            if nivel:
                lados = max(3, lados - 3)
            t = 2 * lados * (len(P) - 1)
            if gasto + t > tope:
                continue
            gasto += t
            q = (P[:-1] + P[1:]) / 2
            ao = cielo(np.concatenate([q[:1], q]), np.tile(Z, (len(P), 1)), p, areas)
            ao = np.clip(.30 + .75 * ao / ref, .3, 1)
            corte = d.get("cruz", d["hb"]) * .97
            tira = TIRA[d["corteza"]] if P[0][2] < min(corte, .5) or "corteza2" not in d else TIRA[d["corteza2"]]
            i = m.n
            m.tubo(P, R, lados, tira)
            z = m.g[-1][0][:, 2]
            cerca = np.interp(z, *_mono(P[:, 2], ao)) if len(P) > 1 else ao[0]
            fino_ = float(np.clip((rm - .008) / .06, 0, 1))      # la ramita, en sombra de la copa: parda apagada, no anaranjada
            m.g[-1][3][:, :3] = cerca[:, None] * (np.array((.40, .42, .44)) * (1 - fino_) + fino_)
            assert m.n > i
        if d.get("tutor"):
            for s in (-1, 1):
                x = s * .24
                m.tubo(np.array([(x, .03, -.1), (x + .01 * s, .03, 2.05)]), np.array((.027, .025)), 5 if nivel == 0 else 3, TIRA["tutor"], tapa=True)
            if nivel == 0:
                m.tubo(np.array([(-.25, .03, 1.85), (.25, .03, 1.86)]), np.array((.012, .012)), 3, TIRA["rugosa"])
        if nivel == 0:
            m.cartas(pie, eje, cara, tam, celda, centro, color, ala=rng.uniform(.08, .22, n), caida=rng.uniform(.03, .18, n))
        else:
            q = rng.permutation(n)[:int(n * .46)]
            m.cartas(pie[q] - eje[q] * tam[q][:, None] * .12, eje[q], cara[q], tam[q] * 1.42, celda[q], centro[q], color[q], plano=True, caida=.10)
        out.append(m.junta())
    return out


def _mono(z, v):
    o = np.argsort(z)
    return z[o], v[o]


# ------------------------------------------------------------------ lo que no es árbol de copa
def palmera():
    """Palmera canaria: tronco con cicatrices, collar de tocones y unas ochenta palmas en arco."""
    rng = np.random.default_rng(93)
    out = []
    H = 6.1
    for nivel in (0, 1):
        r = np.random.default_rng(93)
        m = Malla()
        z = np.array((-.15, .25, 1.2, 2.8, 4.6, 5.6, H, H + .35))
        R = np.array((.47, .40, .35, .335, .33, .40, .47, .20))
        m.tubo(np.stack([.02 * np.sin(z), .03 * np.cos(z * .7), z], -1), R, 14 if nivel == 0 else 8, TIRA["palmera"])
        g = m.g[-1]
        g[3][:, :3] = np.clip(1.05 - .10 * np.maximum(0, g[0][:, 2:3] - 4.4), .55, 1)
        total = 84 if nivel == 0 else 46
        tramos = 6 if nivel == 0 else 3
        for k in range(total):
            a = 2.39996 * k + r.uniform(-.1, .1)
            f = (k + .5) / total                                       # 0 las de abajo, 1 las del cogollo
            sube = math.radians(-32 + 112 * f ** .85)
            largo = (3.1 - .9 * f ** 3) * r.uniform(.92, 1.05)
            h = np.array((math.cos(a), math.sin(a), 0))
            q, p = h * math.cos(sube) + Z * math.sin(sube), np.array((0, 0, H + .10 + .28 * f)) + h * .25
            lin, dirs = [p], [q]
            for i in range(tramos):
                q = unit(q - Z * (.95 / tramos) * (1.15 - .4 * f) * (i + 1) / tramos * 1.5)
                p = p + q * largo / tramos
                lin.append(p)
                dirs.append(q)
            lin, dirs = np.array(lin), np.array(dirs)
            lado = unit(np.cross(dirs, Z + h * .001))
            alto = np.cross(lado, dirs)
            w = .46 * (1.18 if nivel else 1)
            V, N, UV = [], [], []
            for i in range(tramos + 1):
                t = i / tramos
                for s in (-1, 0, 1):
                    V.append(lin[i] + lado[i] * w * s + alto[i] * (.20 * abs(s)))
                    N.append(unit(alto[i] * .8 - lado[i] * .45 * s + Z * .3))
                    UV.append(((2 + .5 + s * .494) / COLS, (5 + .994 - .988 * t) / FILAS))
            T = []
            for i in range(tramos):
                for s in range(2):
                    b = i * 3 + s
                    T += [(b, b + 1, b + 4), (b, b + 4, b + 3)]
            g = np.clip(.42 + .60 * f + .05 * r.normal(), .36, 1)
            c = np.tile((g, g, g * .96, 1.0), (len(V), 1))
            if f < .05:
                c[:, :3] *= (1.0, .74, .50)                            # alguna palma seca abajo
            m.mete(np.array(V), np.array(N), np.array(UV), c, np.array(T))
        out.append(m.junta())
    return out


def seto(alto, ancho, celdas, n, tam):
    """Módulo de 1 m de largo (eje X), recortado, sin costura a la vista."""
    out = []
    for nivel in (0, 1, 2):
        r = np.random.default_rng(int(alto * 100))
        m = Malla()
        q = .10 if nivel < 2 else .03
        m.caja(-.5, .5, -ancho / 2 + q, ancho / 2 - q, 0, alto - q, 24, .72 if nivel < 2 else .95)
        k = [n, int(n * .46), int(n * .16)][nivel]
        t = tam * [1, 1.42, 2.0][nivel]
        areas = np.array((alto, alto, ancho * 1.15))
        cara_i = r.choice(3, k, p=areas / areas.sum())
        x = r.uniform(-.5, .5, k)
        P, F = np.zeros((k, 3)), np.zeros((k, 3))
        z = r.uniform(.02, alto - .03, k)
        for i, s in ((0, -1), (1, 1)):
            e = cara_i == i
            P[e] = np.stack([x[e], np.full(e.sum(), s * (ancho / 2 - .05)), z[e]], -1)
            F[e] = (0, s, 0)
        e = cara_i == 2
        P[e] = np.stack([x[e], r.uniform(-ancho / 2 + .04, ancho / 2 - .04, e.sum()), np.full(e.sum(), alto - .05)], -1)
        F[e] = (0, 0, 1)
        P += F * r.normal(0, .02, (k, 1))
        eje = unit(F * .35 + Z * .75 + r.normal(0, .55, (k, 3)))
        cara = unit(F + r.normal(0, .28, (k, 3)))
        ao = np.clip(.42 + .58 * (P[:, 2] / alto) ** .7, 0, 1)
        col = matiz(ao, r, k, (1, 1, 1), .22)
        m.cartas(P - eje * t * .5, eje, cara, np.full(k, t) * r.uniform(.85, 1.15, k), r.choice(celdas, k), P - F * .8, col, plano=nivel > 0, ala=.08, caida=.02)
        out.append(m.junta())
    return out


def hiedra():
    """Paño de hiedra de 1,6 x 9 m sobre fachada, que se afina por arriba (Stanford Court, 1981). Mira a -Y."""
    out = []
    for nivel in (0, 1, 2):
        r = np.random.default_rng(272)
        m = Malla()
        n = [330, 170, 70][nivel]
        t = .52 * [1, 1.4, 2.1][nivel]
        z = 9.0 * r.random(n) ** 1.15
        ancho = .80 * np.interp(z, (0, 1.5, 4, 7, 9), (.95, 1.05, .9, .62, .25)) * (1 + .22 * np.sin(z * 2.3) + .12 * np.sin(z * 5.1))
        x = r.uniform(-1, 1, n) * ancho
        P = np.stack([x, -.06 - .10 * r.random(n) * (1 - np.abs(x) / 1.2), z], -1)
        F = np.tile((0.0, -1.0, 0.0), (n, 1))
        eje = unit(np.stack([r.normal(0, .5, n), np.full(n, -.12), np.ones(n)], -1))
        cara = unit(F + r.normal(0, .22, (n, 3)))
        ao = np.clip(.62 + .38 * r.random(n), 0, 1)
        m.cartas(P - eje * t * .5, eje, cara, t * r.uniform(.8, 1.15, n), r.choice([16, 16, 17], n), P + (0, .7, 0), matiz(ao, r, n, (1, 1, 1), .2), plano=nivel > 0, ala=.05, caida=0)
        g = m.g[-1]
        g[0][:, 1] = np.minimum(g[0][:, 1], -.015)
        g[0][:, 2] = np.maximum(g[0][:, 2], 0)
        out.append(m.junta())
    return out


def tapiz(celdas, n, tam, alto, ancho=1.0, sem=5, tinte=(1, 1, 1)):
    """Módulo de 1 m de planta baja."""
    out = []
    for nivel in (0, 1):
        r = np.random.default_rng(sem)
        m = Malla()
        k = n if nivel == 0 else int(n * .5)
        t = tam * (1 if nivel == 0 else 1.4)
        P = np.stack([r.uniform(-.5, .5, k), r.uniform(-ancho / 2, ancho / 2, k), np.full(k, .0)], -1)
        a = r.uniform(0, 2 * np.pi, k)
        inc = r.uniform(.35, 1.0, k)
        eje = unit(np.stack([np.cos(a) * inc, np.sin(a) * inc, np.full(k, alto)], -1))
        cara = unit(Z * .8 + np.stack([-np.cos(a), -np.sin(a), np.zeros(k)], -1) * .3 + r.normal(0, .3, (k, 3)))
        m.cartas(P, eje, cara, t * r.uniform(.8, 1.2, k), r.choice(celdas, k), P - Z, matiz(np.clip(.7 + .3 * r.random(k), 0, 1), r, k, tinte, .2), ala=.08, caida=.04)
        out.append(m.junta())
    return out


def especial(n):
    if n == "palmera":
        return palmera()
    if n == "seto_a":
        return seto(1.2, .9, [12, 13, 14], 150, .36)
    if n == "seto_b":
        return seto(1.8, 1.0, [12, 13, 14], 205, .38)
    if n == "seto_c":
        return seto(3.6, .70, [5, 6, 12], 230, .46)
    if n == "hiedra":
        return hiedra()
    if n == "tapiz":
        return tapiz([25, 25, 16], 40, .30, .55)
    if n == "arriate_rojo":
        return tapiz([23], 26, .36, 1.6, .7, 7)
    raise KeyError(n)


# ------------------------------------------------------------------ salida
def glb(ruta, malla, material):
    P, N, UV, C, T = malla
    bufs, vistas, accs = bytearray(), [], []

    def acc(a, tipo, comp, norm=False, minmax=False, objetivo=34962):
        while len(bufs) % 4:
            bufs.append(0)
        vistas.append({"buffer": 0, "byteOffset": len(bufs), "byteLength": a.nbytes, "target": objetivo})
        bufs.extend(a.tobytes())
        d = {"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
        if norm:
            d["normalized"] = True
        if minmax:
            d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(d)
        return len(accs) - 1

    def yup(a):
        return np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype("<f4")

    at = {"POSITION": acc(yup(P), "VEC3", 5126, minmax=True), "NORMAL": acc(yup(N), "VEC3", 5126), "TEXCOORD_0": acc(UV.astype("<f4"), "VEC2", 5126),
          "COLOR_0": acc((np.clip(C, 0, 1) * 65535 + .5).astype("<u2"), "VEC4", 5123, True)}
    ix = acc(T.astype("<u4").reshape(-1), "SCALAR", 5125, objetivo=34963)
    while len(bufs) % 4:
        bufs.append(0)
    nom = Path(ruta).stem
    js = {"asset": {"version": "2.0", "generator": "vegetacion SF1980"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": nom}],
          "meshes": [{"name": nom, "primitives": [{"attributes": at, "indices": ix, "material": 0}]}], "materials": [{"name": material}],
          "buffers": [{"byteLength": len(bufs)}], "bufferViews": vistas, "accessors": accs}
    j = json.dumps(js, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    tmp = str(ruta) + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(bufs)))
        f.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
        f.write(struct.pack("<II", len(bufs), 0x004E4942) + bytes(bufs))
    os.replace(tmp, ruta)


def limpia(m):
    """Quita triángulos sin área (los que quedan entre anillos pegados)."""
    P, N, UV, C, T = m
    p = P[T].astype(float)
    ar = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    return P, N, UV, C, T[ar > 4e-8]


_ATLAS = {}


def atlas():
    if not _ATLAS:
        from PIL import Image
        _ATLAS["a"] = raster.Atlas(np.array(Image.open(TEX / "arboles.png")), np.array(Image.open(TEX / "arboles_n.png")))
    return _ATLAS["a"]


def medidas(m):
    P = m[0]
    hoja = m[3][:, 3] > .5
    Q = P[hoja]
    r = np.hypot(Q[:, 0], Q[:, 1])
    alto = Q[:, 2] > (Q[:, 2].min() + .15)
    return dict(alto=round(float(np.percentile(Q[:, 2], 99.7)), 2), radio=round(float(np.percentile(r[alto], 97)), 2), base=round(float(np.percentile(Q[:, 2], 1)), 2))


def estampas(m, lado):
    """Las tres láminas de lejos: color con la luz de dentro, cobertura y normal vista desde fuera."""
    P = m[0]
    ancho = float(np.abs(P[:, :2]).max()) * 1.01
    alto = float(P[:, 2].max()) * 1.005
    ss = 4
    out = []
    for k in range(3):
        a = math.pi * k / 3 + .3
        n = np.array((math.cos(a), math.sin(a), 0))
        cam = raster.Camara(n * 60 + (0, 0, alto / 2), (0, 0, alto / 2), lado * ss, lado * ss, ancho=2 * ancho)
        # la celda se llena entera: se estira en vertical
        esc = 2 * ancho / alto
        Q = P.copy()
        Q[:, 2] = (Q[:, 2] - alto / 2) * esc + alto / 2
        c, nor, mad, z = raster.pinta([(Q, m[1], m[2], m[3], m[4])], cam, atlas(), 3, .38)
        hay = np.isfinite(z)
        # normal en ejes de la lámina
        loc = np.stack([nor @ cam.r, nor @ cam.u, np.maximum(np.abs(nor @ n), .15)], -1)
        def junta(x):
            return x.reshape(lado, ss, lado, ss, -1).mean((1, 3))
        cob = junta(hay.astype(np.float32)[..., None])
        col = junta(c * hay[..., None]) / np.maximum(cob, 1e-3)
        nn = unit(junta(loc * hay[..., None]))
        out.append((col.astype(np.float32), cob[..., 0].astype(np.float32), nn.astype(np.float32), ancho, alto, a))
    return out


def hacer(nombres):
    ficha = {}
    for n in nombres:
        ms = [limpia(x) for x in (arbol(n) if n in A else especial(n))]
        for k, m in enumerate(ms):
            glb(AQUI / (n + (f"_lod{k}" if k else "") + ".glb"), m, "veg_hoja")
        ficha = {**medidas(ms[0]), "tri": [len(m[4]) for m in ms]}
        (TRA / f"meta_{n}.json").write_text(json.dumps(ficha), encoding="utf-8")
        if n in ESTAMPA:
            lado = LADO_L // REJ_L
            e = estampas(ms[0], lado)
            np.savez(TRA / f"lejos_{n}.npz", col=np.stack([x[0] for x in e]), cob=np.stack([x[1] for x in e]), nor=np.stack([x[2] for x in e]), geo=np.array([x[3:] for x in e]))
        print(f"{n:15s}", ficha, flush=True)


def montar():
    """Atlas de lejos, mallas de nivel 2 y fichas de material."""
    from PIL import Image
    from scipy import ndimage
    lado = LADO_L // REJ_L
    col, nor = np.zeros((LADO_L, LADO_L, 4), np.uint8), np.full((LADO_L, LADO_L, 3), 128, np.uint8)
    nor[..., 2] = 255
    meta = {}
    for i, n in enumerate(ESTAMPA):
        d = np.load(TRA / f"lejos_{n}.npz")
        m = Malla()
        for k in range(3):
            q = i * 3 + k
            y, x = q // REJ_L * lado, q % REJ_L * lado
            c, a, nn = d["col"][k], d["cob"][k], d["nor"][k]
            op = a > .25
            ix = ndimage.distance_transform_edt(~op, return_distances=False, return_indices=True)
            col[y:y + lado, x:x + lado, :3] = raster.srgb(c[ix[0], ix[1]]) * 255
            col[y:y + lado, x:x + lado, 3] = np.clip(a * 1.15, 0, 1) * 255
            nor[y:y + lado, x:x + lado] = (nn[ix[0], ix[1]] + 1) * 127.5
            ancho, alto, ang = d["geo"][k]
            f = np.array((-math.cos(ang), -math.sin(ang), 0))
            r = np.cross(f, Z)
            P = np.array([-r * ancho, r * ancho, r * ancho + Z * alto, -r * ancho + Z * alto])
            N = unit(np.array([-r * .7 + Z * .3, r * .7 + Z * .3, r * .6 + Z * .8, -r * .6 + Z * .8]))
            e = 1.0
            UV = np.array([(x + e, y + lado - e), (x + lado - e, y + lado - e), (x + lado - e, y + e), (x + e, y + e)]) / LADO_L
            m.mete(P, N, UV, np.ones((4, 4)), np.array([(0, 1, 2), (0, 2, 3)]))
        glb(AQUI / f"{n}_lod2.glb", m.junta(), "veg_lejos")
    for n in [*A, *ESPECIALES]:
        meta[n] = json.loads((TRA / f"meta_{n}.json").read_text(encoding="utf-8"))
        if n in ESTAMPA:
            meta[n]["tri"].append(6)
    (TRA / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    Image.fromarray(col).save(TEX / "lejos.png")
    Image.fromarray(nor).save(TEX / "lejos_n.png")
    mats = {
        "veg_hoja": {"tipo": "hoja", "color": "tex/arboles.png", "normal": "tex/arboles_n.png", "rugosidad": .55, "metal": 0.0, "variacion": .18, "chispa": 1.0},
        "veg_lejos": {"tipo": "hoja", "color": "tex/lejos.png", "normal": "tex/lejos_n.png", "rugosidad": .8, "metal": 0.0, "variacion": .18, "lamina": True},
    }
    tmp = AQUI / "materiales.tmp"
    tmp.write_text(json.dumps(mats, indent=1), encoding="utf-8")
    os.replace(tmp, AQUI / "materiales.json")
    print("montado:", len(ESTAMPA), "estampas;", len(meta), "modelos")


def pelado(destino, lado=146):
    """Las estampas de lejos de los caducos, solo madera, en la misma celda que con hoja: el parque en invierno (motor/noche.js)."""
    from PIL import Image
    from scipy import ndimage
    col = np.zeros((lado * REJ_L, lado * REJ_L, 4), np.uint8)
    for i, n in enumerate(ESTAMPA):
        if not n.startswith(("olmo", "pacana", "nigra", "sicomoro", "ambar", "calvo")):
            continue
        m = leer(AQUI / f"{n}.glb")
        madera = (m[3][:, 3] < .5)[m[4]].all(1)
        for k, e in enumerate(estampas((*m[:4], m[4][madera]), lado)):
            q = i * 3 + k
            y, x = q // REJ_L * lado, q % REJ_L * lado
            ix = ndimage.distance_transform_edt(e[1] < .06, return_distances=False, return_indices=True)
            col[y:y + lado, x:x + lado, :3] = raster.srgb(e[0][ix[0], ix[1]]) * 255
            col[y:y + lado, x:x + lado, 3] = np.clip(e[1] * 2.4, 0, 1) * 255          # las ramas finas no llegan a un píxel
        print(n, "pelado", flush=True)
    Image.fromarray(col).save(destino)


def leer(f):
    b = Path(f).read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j, d = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        t = np.dtype({5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(d, t, a["count"] * k, j["bufferViews"][a["bufferView"]]["byteOffset"]).reshape(a["count"], k)

    p = j["meshes"][0]["primitives"][0]
    at = p["attributes"]
    zup = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1).astype(np.float32)          # noqa: E731
    return zup(acc(at["POSITION"])), zup(acc(at["NORMAL"])), acc(at["TEXCOORD_0"]).astype(np.float32), acc(at["COLOR_0"]).astype(np.float32) / 65535, acc(p["indices"]).reshape(-1, 3).astype(np.int64)


def suelo_llano(L=14.0, c=(.42, .41, .39)):
    """Losa clara para que el árbol tenga dónde dar sombra (usa la corteza lisa del atlas, aclarada)."""
    g = np.linspace(-L, L, 41)
    x, y = np.meshgrid(g, g)
    P = np.stack([x.ravel(), y.ravel(), np.zeros(x.size)], -1).astype(np.float32)
    i = (np.arange(40)[:, None] * 41 + np.arange(40)).ravel()
    T = np.concatenate([np.stack([i, i + 1, i + 42], -1), np.stack([i, i + 42, i + 41], -1)])
    uv = np.tile(np.array((5.4, 7.4), np.float32) / 8, (len(P), 1))
    return P, np.tile(Z, (len(P), 1)).astype(np.float32), uv, np.tile(np.array((*[x * 1.6 for x in c], 0), np.float32), (len(P), 1)), T


def ver(nombres, destino, nivel=0, dist=None, mira=0, w=460, h=620):
    """Lámina: cada modelo desde la calzada, a la altura de los ojos, mirando al norte (o girado `mira` grados)."""
    from PIL import Image, ImageDraw
    ims = []
    for n in nombres:
        s = f"_lod{nivel}" if nivel else ""
        m = leer(AQUI / f"{n}{s}.glb")
        H = m[0][:, 2].max()
        R = np.abs(m[0][:, :2]).max()
        D = dist or max(1.55 * H, 2.3 * R) + 1.5
        a = math.radians(mira)
        ojo = np.array((-math.sin(a) * D, -math.cos(a) * D, 1.7))
        fov = 2 * math.degrees(math.atan(max(R * 1.12, (H * .60) * w / h) / (D - R * .3)))
        cam = raster.Camara(ojo, (0, 0, H * .50), w, h, fov=fov)
        esc = 512 * cam.k / D * .58 / 512 / 512
        img = raster.vista([m, suelo_llano()], cam, atlas(), max(0, min(4, int(round(math.log2(max(1e-6, .62 / (512 * esc * 1.0) / 2 + 1e-9) + 1))))), ss=2)
        im = Image.fromarray(img)
        ImageDraw.Draw(im).text((8, 6), f"{n}{s}  {H:.1f} x {2 * R:.1f} m  {len(m[4])} t", fill=(20, 20, 20))
        ims.append(im)
    k = min(4, len(ims))
    o = Image.new("RGB", (k * w, -(-len(ims) // k) * h))
    for i, im in enumerate(ims):
        o.paste(im, (i % k * w, i // k * h))
    o.save(destino, quality=90)
    print(destino, o.size)


if __name__ == "__main__":
    q = sys.argv[1:]
    if q[:1] == ["montar"]:
        montar()
    elif q[:1] == ["pelado"]:
        pelado(q[1])
    elif q[:1] == ["ver"]:
        op = {a.split("=")[0]: a.split("=")[1] for a in q[1:] if "=" in a}
        ver([a for a in q[1:] if "=" not in a], op.get("a", str(TRA / "ver.jpg")), int(op.get("nivel", 0)), float(op["dist"]) if "dist" in op else None, float(op.get("mira", 0)))
    else:
        hacer(q or [*A, *ESPECIALES])
