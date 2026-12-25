"""Sistema local de Hermann Park, en metros: x hacia el este, y hacia el norte.

Proyección: Mercator transversa sobre NAD83 (GRS80) centrada en el Sam Houston Monument
(posición de OpenStreetMap, nodo 1043838592). El norte es el geográfico en el origen.
NAD83 y WGS84 se tratan como iguales (en Texas difieren alrededor de 1 m).

La ortofoto (datos/base/orto_1995.png) y el terreno (datos/base/terreno.tif) están en esta
misma proyección, con los píxeles alineados con los ejes; su transformación está en
datos/base/transformaciones.json.

    from geo import a_local, a_latlon, local_a_pixel, pixel_a_local, latlon_a_pixel
"""
import json
from pathlib import Path

from pyproj import CRS, Transformer

LAT0, LON0 = 29.7215907, -95.3909695
BBOX = (-95.402, 29.705, -95.376, 29.727)  # lon min, lat min, lon max, lat max
BASE = Path(__file__).resolve().parents[1] / 'datos/base'

PROJ4 = f'+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs'
WKT_ESRI = (
    'PROJCS["HermannPark_local",GEOGCS["GCS_North_American_1983",DATUM["D_North_American_1983",'
    'SPHEROID["GRS_1980",6378137.0,298.257222101]],PRIMEM["Greenwich",0.0],'
    'UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],'
    'PARAMETER["False_Easting",0.0],PARAMETER["False_Northing",0.0],'
    f'PARAMETER["Central_Meridian",{LON0}],PARAMETER["Scale_Factor",1.0],'
    f'PARAMETER["Latitude_Of_Origin",{LAT0}],UNIT["Meter",1.0]]'
)

_geo = CRS.from_proj4('+proj=longlat +ellps=GRS80 +no_defs')
_loc = CRS.from_proj4(PROJ4)
_ida = Transformer.from_crs(_geo, _loc, always_xy=True)
_vuelta = Transformer.from_crs(_loc, _geo, always_xy=True)


def a_local(lat, lon):
    """(lat, lon) a (x, y) en metros. Admite números o matrices."""
    return _ida.transform(lon, lat)


def a_latlon(x, y):
    """(x, y) en metros a (lat, lon)."""
    lon, lat = _vuelta.transform(x, y)
    return lat, lon


def transformacion(raster='orto_1995'):
    """{'x0': borde oeste, 'y1': borde norte, 'res': m/píxel, 'ancho', 'alto'}."""
    return json.loads((BASE / 'transformaciones.json').read_text(encoding='utf-8'))[raster]


def local_a_pixel(x, y, raster='orto_1995'):
    """(x, y) a (columna, fila); el entero es la esquina del píxel y +0,5 su centro."""
    t = transformacion(raster)
    return (x - t['x0']) / t['res'], (t['y1'] - y) / t['res']


def pixel_a_local(col, fila, raster='orto_1995'):
    t = transformacion(raster)
    return t['x0'] + col * t['res'], t['y1'] - fila * t['res']


def latlon_a_pixel(lat, lon, raster='orto_1995'):
    return local_a_pixel(*a_local(lat, lon), raster)


def pixel_a_latlon(col, fila, raster='orto_1995'):
    return a_latlon(*pixel_a_local(col, fila, raster))


def extension_local():
    """(x0, y0, x1, y1) en metros enteros que cubre BBOX."""
    import math
    xs, ys = zip(*(a_local(la, lo) for lo in (BBOX[0], BBOX[2]) for la in (BBOX[1], BBOX[3])))
    return math.floor(min(xs)), math.floor(min(ys)), math.ceil(max(xs)), math.ceil(max(ys))


if __name__ == '__main__':
    print('extensión local:', extension_local())
    for p in ((0, 0), (-1000, -1800), (1400, 550)):
        lat, lon = a_latlon(*p)
        x, y = a_local(lat, lon)
        assert abs(x - p[0]) < 1e-3 and abs(y - p[1]) < 1e-3, (p, x, y)
    print('ida y vuelta correcta')


# ---- lo que pide blender/kit.py (viene de San Francisco): aquí «calle» es el propio sistema local, s = x, t = y
def de_calle(s, t):
    return s, t


def a_calle(x, y):
    return x, y


def eje_california():
    """(origen, unitario de s, unitario de t, largo): los ejes del propio sistema."""
    import numpy as np
    return np.zeros(2), np.array([1.0, 0.0]), np.array([0.0, 1.0]), 1.0


def area(p):
    import numpy as np
    p = np.asarray(p, float)
    x, y = p[:, 0], p[:, 1]
    return float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum() / 2)


def terreno():
    from cota import cota
    return cota
