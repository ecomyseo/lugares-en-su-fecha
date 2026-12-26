"""Posición del sol (algoritmo de la NOAA, error de centésimas de grado entre 1900 y 2100) y estación de las hojas."""
import math
from datetime import timezone


def posicion(momento, lat, lon):
    """momento: datetime con zona. Devuelve (azimut desde el norte hacia el este, altura sobre el horizonte), en grados."""
    u = momento.astimezone(timezone.utc)
    a, m, d = u.year, u.month, u.day
    if m <= 2:
        a, m = a - 1, m + 12
    b = 2 - a // 100 + a // 400
    horas = u.hour + u.minute / 60 + u.second / 3600
    jd = int(365.25 * (a + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5 + horas / 24
    t = (jd - 2451545.0) / 36525
    l0 = (280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360
    g = math.radians(357.52911 + t * (35999.05029 - 0.0001537 * t))
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c = (math.sin(g) * (1.914602 - t * (0.004817 + 0.000014 * t)) + math.sin(2 * g) * (0.019993 - 0.000101 * t) + math.sin(3 * g) * 0.000289)
    om = math.radians(125.04 - 1934.136 * t)
    lam = math.radians(l0 + c - 0.00569 - 0.00478 * math.sin(om))
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = math.radians(eps0 + 0.00256 * math.cos(om))
    decl = math.asin(math.sin(eps) * math.sin(lam))
    y = math.tan(eps / 2) ** 2
    L0 = math.radians(l0)
    ecu = 4 * math.degrees(y * math.sin(2 * L0) - 2 * e * math.sin(g) + 4 * e * y * math.sin(g) * math.cos(2 * L0)
                           - 0.5 * y * y * math.sin(4 * L0) - 1.25 * e * e * math.sin(2 * g))
    minutos = (horas * 60 + ecu + 4 * lon) % 1440
    ha = math.radians(minutos / 4 - 180)
    f = math.radians(lat)
    cz = max(-1.0, min(1.0, math.sin(f) * math.sin(decl) + math.cos(f) * math.cos(decl) * math.cos(ha)))
    altura = 90 - math.degrees(math.acos(cz))
    az = math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(f) - math.tan(decl) * math.cos(f))) + 180
    # refracción atmosférica
    if altura > -0.575:
        altura += 1.02 / math.tan(math.radians(altura + 10.3 / (altura + 5.11))) / 60
    return az % 360, altura


def hojas(fecha, lat):
    """'verde', 'otono' o 'pelado' para un árbol de hoja caduca, según el mes y el hemisferio (aproximación de clima templado)."""
    if abs(lat) < 23.5:
        return 'verde'
    mes = fecha.month if lat > 0 else (fecha.month + 5) % 12 + 1
    if mes == 10 and fecha.day > 10 or mes == 11 and fecha.day <= 20:
        return 'otono'
    if mes in (12, 1, 2, 3) or mes == 11 or mes == 4 and fecha.day <= 10:
        return 'pelado'
    return 'verde'
