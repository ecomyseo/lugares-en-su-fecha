"""En el escenario de hoy no hay nada que llevar a 1981: suelo_malla.py espera este módulo y aquí no cambia nada."""
import numpy as np

FUERA_LINEAS, FUERA_AGUAS, ALARGA, APARCAMIENTOS = set(), set(), {}, []


def calco_1981(calco):
    return calco


def muestras_paseo():
    """La losa del paseo sur es de 1981: hoy esa orilla es otra, así que no hay muestras."""
    return np.zeros((0, 3))


def rebaja_paseo(p, z, *_):
    return z
