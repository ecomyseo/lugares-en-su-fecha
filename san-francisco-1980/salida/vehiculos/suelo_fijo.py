"""Carga de una vez las tres mallas de tools/cota.py, reintentando: la pieza «suelo» puede estar reescribiendo el fichero a la vez."""
import time

import cota

for intento in range(20):
    try:
        for clave in ("a", "zc", "calzada"):
            cota._malla(clave)
        break
    except Exception:
        cota._malla.cache_clear()
        if intento == 19:
            raise
        time.sleep(3)
