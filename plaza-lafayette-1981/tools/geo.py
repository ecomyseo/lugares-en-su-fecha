"""Sistema local de Lafayette Square (Nueva Orleans), en metros: x hacia el este, y hacia el norte de la cuadrícula UTM 15N (NAD83).
Origen: la estatua de Henry Clay, el mismo del proyecto D:/dev/plaza-lafayette, así que sus datos valen sin convertir.
El norte verdadero queda 1,46 grados a la izquierda del de la cuadrícula (convergencia).

    from geo import a_local, a_latlon
"""
import math

from pyproj import CRS, Transformer

E0, N0, Z0 = 782768.1609281648, 3316664.0882897507, 3.109307342953166      # Z0: cota NAVD88 de la base de la estatua
CAJA = (-420.0, -420.0, 420.0, 420.0)          # x0, y0, x1, y1: la plaza, sus calles y las manzanas de alrededor
_utm = CRS.from_epsg(26915)
_ida, _vuelta = Transformer.from_crs(4269, _utm, always_xy=True), Transformer.from_crs(_utm, 4269, always_xy=True)


def a_local(lat, lon):
    """(lat, lon) a (x, y) en metros. Números o matrices."""
    e, n = _ida.transform(lon, lat)
    return e - E0, n - N0


def a_latlon(x, y):
    lon, lat = _vuelta.transform(x + E0, y + N0)
    return lat, lon


def area(p):
    """Área con signo: positiva si el polígono es antihorario."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, list(p[1:]) + [p[0]])) / 2


def terreno():
    from cota import cota
    return cota


def sol(anio, mes, dia, hora_utc, x=0.0, y=0.0):
    """(azimut desde el norte de la cuadrícula, altura) del sol, en grados. NOAA, error menor de 0,05 grados."""
    lat, lon = a_latlon(x, y)
    a, m = (anio, mes) if mes > 2 else (anio - 1, mes + 12)
    jd = int(365.25 * (a + 4716)) + int(30.6001 * (m + 1)) + dia + hora_utc / 24 + 2 - a // 100 + a // 400 - 1524.5
    t = (jd - 2451545) / 36525
    g = math.radians(357.52911 + 35999.05029 * t)
    lon_s = 280.46646 + 36000.76983 * t + 1.914602 * math.sin(g) + .019993 * math.sin(2 * g)
    ob, l_ = math.radians(23.439291 - .0130042 * t), math.radians(lon_s - .00569)
    ra, de = math.atan2(math.cos(ob) * math.sin(l_), math.cos(l_)), math.asin(math.sin(ob) * math.sin(l_))
    h = math.radians((280.46061837 + 360.98564736629 * (jd - 2451545) + lon) % 360) - ra
    f = math.radians(lat)
    alt = math.asin(math.sin(f) * math.sin(de) + math.cos(f) * math.cos(de) * math.cos(h))
    az = math.degrees(math.atan2(-math.sin(h), math.tan(de) * math.cos(f) - math.sin(f) * math.cos(h))) % 360
    conv = math.degrees(math.atan(math.tan(math.radians(lon + 93)) * math.sin(f)))
    return round((az - conv) % 360, 1), round(math.degrees(alt), 1)


if __name__ == '__main__':
    print('sol del 17/10/1981 a las 16:00:', sol(1981, 10, 17, 21), '| centro', a_latlon(0, 0))
