"""Callejones: las escaleras de Joice (norte y sur) y lo menudo de Miles y Pratt. No hay foto de 1980: lo mínimo."""
from comunes import *  # noqa: F403


def construir(pz):
    m = pz.malla("callejones")
    escalera(m, 365.95, 3.4, 17.5, 36.5)
    escalera(m, 364.75, 3.2, -14.0, -43.0)
    # sumideros, cubos y pasamanos de pared en Miles y Pratt
    for s, t in ((322.2, 30.0), (389.6, 24.0), (327.0, 41.0)):
        g = suelo(s, t)
        with m.en(0, 1):
            m.torno(P(s, t, g - .05), [(.27, 0), (.31, .8), (.33, .83), (.02, .9)], "c_acero", "#77797a", 10)
