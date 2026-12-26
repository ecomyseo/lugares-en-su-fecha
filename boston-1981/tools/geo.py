"""Sistema local de Boston 1981, en metros: x hacia el este, y hacia el norte. Origen: el campo Puopolo (punto del usuario).

Mercator transversa sobre NAD83 (GRS80) centrada en 42,3686253 N, 71,0546053 O. z, metros NAVD88 (el nivel medio del mar en el puerto
de Boston está a unos -0,09 m; la pleamar media, hacia +1,3 m).

    from geo import a_local, a_latlon
    a_local(42.3637, -71.0537)  -> (x, y)         casa de Paul Revere: unos 550 m al sur
Zona: x de -620 a 620, y de -900 a 200 para pasear (el North End entero hasta la autopista elevada y los muelles);
al norte, el agua y Charlestown Navy Yard hasta y = 800, con el USS Constitution.
"""
from pyproj import CRS, Transformer

LAT0, LON0 = 42.3686253, -71.0546053
CAJA = (-620.0, -900.0, 620.0, 800.0)          # x0, y0, x1, y1
PROJ4 = f'+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs'
WKT_ESRI = (
    'PROJCS["Boston1981_local",GEOGCS["GCS_North_American_1983",DATUM["D_North_American_1983",'
    'SPHEROID["GRS_1980",6378137.0,298.257222101]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],'
    f'PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",0.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",{LON0}],'
    f'PARAMETER["Scale_Factor",1.0],PARAMETER["Latitude_Of_Origin",{LAT0}],UNIT["Meter",1.0]]')
_geo = CRS.from_proj4('+proj=longlat +ellps=GRS80 +no_defs')
_loc = CRS.from_proj4(PROJ4)
_ida, _vuelta = Transformer.from_crs(_geo, _loc, always_xy=True), Transformer.from_crs(_loc, _geo, always_xy=True)


def a_local(lat, lon):
    """(lat, lon) a (x, y) en metros. Números o matrices."""
    return _ida.transform(lon, lat)


def a_latlon(x, y):
    lon, lat = _vuelta.transform(x, y)
    return lat, lon


def area(p):
    """Área con signo: positiva si el polígono es antihorario."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, list(p[1:]) + [p[0]])) / 2


def terreno():
    from cota import cota
    return cota


if __name__ == '__main__':
    for n, la, lo in (('casa de Paul Revere', 42.36375, -71.05371), ('Old North Church', 42.36636, -71.05440), ('USS Constitution', 42.37247, -71.05660)):
        print(n, [round(v, 1) for v in a_local(la, lo)])
