"""python tools/marcas.py -> web/mandos/marcas.json: los iconos flotantes de los lugares emblemáticos (motor-web/src/mandos/marcas.js).

Solo lo que existía el 27/10/1980. x, y: metros del juego (geo.a_local); z: cota (NAVD88) donde se ancla el icono, sin curvatura
(la resta marcas.js). Las siluetas que se ven en el horizonte son las de salida/fondo (hitos.py y estatua.py), a escala real.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import geo

MONUMENTO = "https://www.nycgovparks.org/parks/john-paul-jones-park/"
# id, nombre, icono, nivel (1 principal, 2 discreto), (lat, lon) o (x, y), z del ancla, año, altura en m, fuente. Por orden de importancia.
MARCAS = [
    ("libertad", "Estatua de la Libertad", "libertad", 1, (40.6892494, -74.0445004), 94, "1886", 93,
     "https://www.nps.gov/stli/learn/historyculture/statue-statistics.htm"),
    ("torres", "Torres Gemelas", "torres", 1, (40.71155, -74.01335), 418, "1972-1973", 417,
     "https://skyscraper.org/tallest-towers/world-trade-center/"),
    # torre de Brooklyn: la de salida/puente (inst/torre.bin); el icono va a media torre para que se vea sin levantar la vista
    ("verrazano", "Puente Verrazano-Narrows", "puente", 1, [-374.9, -269.3], 110, "1964", 211,
     "https://www.mta.info/bridges-and-tunnels/about/verrazzano-narrows-bridge"),
    ("empire", "Empire State", "rascacielos", 1, (40.7484, -73.9857), 444, "1931", 443,
     "https://en.wikipedia.org/wiki/Empire_State_Building (381 m de azotea; 443 m con antena)"),
    ("canon", "Cañón Rodman", "canon", 1, [-42.7, 69.7], 15.5, "1864", None, MONUMENTO + "history (fundido en 1864; datos/epoca1980.json)"),
    ("obelisco", "Obelisco de la Dover Patrol", "obelisco", 1, [-16.55, 52.05], 20.0, "1931 (aquí desde 1961)", 22.86,
     MONUMENTO + "highlights/19748"),
    ("mastil", "Mástil del USS Daniel", "mastil", 2, [2.6, 39.5], 19.0, "27/10/1980", 21.34, MONUMENTO + "monuments/824"),
    ("fort_hamilton", "Fort Hamilton", "fuerte", 2, (40.60882, -74.03247), 22, "1825-1831", None,
     "https://home.army.mil/hamilton/about"),
    ("wadsworth", "Fort Wadsworth", "fuerte", 2, (40.60530, -74.05485), 18, "1847-1862 (Battery Weed)", None,
     "https://home.nps.gov/gate/learn/historyculture/wadsworth3rdsystem.htm"),
    ("brooklyn", "Puente de Brooklyn", "puente", 2, (40.70583, -73.99610), 84, "1883", 84,
     "https://en.wikipedia.org/wiki/Brooklyn_Bridge (torres, 272-276 pies; el año no lo confirmó la búsqueda)"),
    ("coney", "Coney Island (Parachute Jump)", "paracaidas", 2, (40.5731, -73.9844), 80, "1939 (aquí desde 1941)", 80,
     "https://s-media.nyc.gov/agencies/lpc/lp/1638.pdf (262 pies)"),
    ("gobernador", "Governors Island", "castillo", 2, (40.6929, -74.0186), 18, "Castle Williams, 1807-1811", 12,
     "https://www.nps.gov/gois/historyculture/castle-williams.htm"),
    ("ellis", "Ellis Island", "isla", 2, (40.6994, -74.0396), 41, "1900", None,
     "https://www.nps.gov/elis/learn/historyculture/ellis-island-chronology.htm"),
    ("ferri", "Transbordador de Staten Island (St. George)", "barco", 2, (40.6432, -74.0732), 25, "terminal de 1951", None,
     "salida/fondo/hitos.py; el año de la terminal no está comprobado"),
]


# Las islas cuyo nombre, de entonces o anterior, empieza por B (orden del usuario). Van en el grupo «Islas con B».
# id, nombre en pantalla, (lat, lon), años del nombre, nombre en 1980, ¿seguía siendo isla en 1980?, fuente. Lo no confirmado: datos/dudas/islas_b.md
W = "https://en.wikipedia.org/wiki/"
ISLAS = [
    ("bedloe", "Bedloe's Island (hoy Liberty Island)", (40.6892494, -74.0445004), "1667-1956", "Liberty Island", True, W + "Liberty_Island"),
    ("bucking", "Bucking Island (hoy Ellis Island)", (40.6994, -74.0396), "c. 1730", "Ellis Island", True,
     "https://npshistory.com/publications/stli/prelim-hrr-ellis-island.pdf"),
    ("black_tom", "Black Tom (unida a Jersey City)", (40.69222, -74.05556), "s. XIX-1916", "parte de Liberty State Park", False,
     W + "Black_Tom_explosion"),
    # Anclas separadas del USGS. Big Barn y Buchanan's designan la misma isla.
    ("buchanan", "Big Barn / Buchanan's Island (Wards)", (40.787609, -73.925416), "siglos XVII y XVIII", "Wards Island (unida a Randalls)", True,
     "https://randallsisland.org/timeline (Big Barn Island). GNIS 968795. Buchanan’s Island: https://en.wikipedia.org/wiki/Randalls_and_Wards_Islands"),
    ("belle", "Belle Isle (hoy Randalls Island)", (40.796776, -73.922083), "c. 1735", "Randalls Island (unida a Wards)", True,
     W + "Randalls_and_Wards_Islands (GNIS 962178)"),
    ("blackwell", "Blackwell's Island (hoy Roosevelt Island)", (40.76139, -73.95083), "c. 1676-1921", "Roosevelt Island", True,
     W + "Roosevelt_Island"),
    ("belmont", "Belmont Island (U Thant)", (40.746777, -73.964862), "desde c. 1906; U Thant desde 1977, oficial en 1982",
     "Belmont Island / U Thant", True, W + "U_Thant_Island"),
    ("berrian", "Berrian's Island (unida a Queens)", (40.785, -73.899), "desde 1727 hasta su relleno (s. XX)",
     "suelo de Con Edison en Astoria", False, W + "Berrien%27s_Island"),
    ("blauzes", "The Blauzes", (40.8614, -73.7747), "documentado desde 1848", "The Blauzes", True,
     "https://historicpelham.blogspot.com/2017/05/where-in-blazes-were-blauzes-in-pelham.html (posición: wikidata Q7718558)"),
    ("barren", "Barren Island (hoy Floyd Bennett Field)", (40.592891, -73.893193), "s. XVII-años 1920", "Floyd Bennett Field (rellenada)", False,
     W + "Barren_Island,_Brooklyn"),
    ("bergen", "Bergen Island (hoy Bergen Beach)", (40.620, -73.907), "c. 1800-1918", "Bergen Beach (rellenada)", False,
     W + "Bergen_Beach,_Brooklyn"),
    ("broad_channel", "Broad Channel", (40.605, -73.820), "desde el s. XIX", "Broad Channel (Rulers Bar Hassock)", True,
     W + "Broad_Channel,_Queens"),
    ("black_bank", "Black Bank Marsh", (40.6223265, -73.8318012), "nombre del mapa del USGS", "Black Bank Marsh", True,
     "https://www.topozone.com/new-york/queens-ny/swamp/black-bank-marsh/"),
    ("black_wall", "Black Wall Marsh", (40.6068, -73.8329), "nombre del mapa del USGS", "Black Wall Marsh", True,
     "https://www.topozone.com/new-york/queens-ny/swamp/black-wall-marsh/"),
    ('burnt', 'Burnt Island (hoy Isle of Meadows)', (40.57694, -74.20333), '1778', 'Isle of Meadows', True,
     'https://sites.google.com/historicrichmondtown.org/si-newspapers/places y https://patsalmonhistory.com/the-islands-of-staten-island/ (posición: https://en.wikipedia.org/wiki/Isle_of_Meadows)'),
    ('barnum', 'Barnum Island', (40.605, -73.6436), 's. XIX en adelante', 'Barnum Island', True,
     'https://en.wikipedia.org/wiki/Barnum_Island,_New_York'),
    ('big_egg', 'Big Egg Marsh (en Broad Channel)', (40.5959, -73.8318), 'nombre en uso', 'parte de la isla de Broad Channel', True,
     'https://live-legacy-admin.nypl.org/blog/2009/02/06/islands-new-york-city-big-egg-marsh-little-cuba-and-broad-channel'),
    ('bass_channel', 'Bass Channel Island (histórica)', (40.608897, -73.776668), 'nombre del mapa del USGS (histórico)', 'sin saber', None,
     'https://edits.nationalmap.gov/apps/gaz-domestic/public/summary/2105144'),
    ('big_hassock', 'Big Hassock', (40.606501, -73.706521), 'nombre del mapa del USGS', 'Big Hassock', True,
     'https://www.topozone.com/?p=1196962'),
    ('big_crow', 'Big Crow Island', (40.622611, -73.542906), 'nombre del mapa del USGS', 'Big Crow Island', True,
     'https://www.topozone.com/?p=1196958'),
    ('black_banks', 'Black Banks Island', (40.617888, -73.481516), 'nombre del mapa del USGS', 'Black Banks Island', True,
     'https://newyork.hometownlocator.com/maps/feature-map,ftc,1,fid,944075,n,black%20banks%20island.cfm'),
    ('bamboo', 'Bamboo Island', (40.650063, -73.341616), 'nombre del mapa del USGS', 'Bamboo Island', True,
     'https://newyork.hometownlocator.com/maps/feature-map,ftc,1,fid,2745593,n,bamboo%20island.cfm'),
    ('bloomer', 'Bloomer Island', (40.971495, -73.671241), 'nombre del mapa del USGS', 'Bloomer Island', True,
     'https://newyork.hometownlocator.com/maps/feature-map,ftc,1,fid,977316,n,bloomer%20island.cfm'),
    ('bowers', 'Bowers Island', (40.995939, -73.634572), 'nombre del mapa del USGS', 'Bowers Island', True,
     'https://en.wikipedia.org/wiki/List_of_islands_of_Connecticut'),
    ('bluff', 'Bluff Island', (41.010661, -73.598738), 'nombre del mapa del USGS', 'Bluff Island', True,
     'https://en.wikipedia.org/wiki/List_of_islands_of_Connecticut'),
    ('brush', 'Brush Island', (41.010661, -73.61346), 'nombre del mapa del USGS', 'Brush Island', True,
     'https://topoquest.com/place-detail.php?id=205782'),
    ('barley', 'Barley Point Island', (40.378451, -73.993473), 'nombre del mapa del USGS', 'Barley Point Island', True,
     'https://www.topozone.com/new-jersey/monmouth-nj/island/barley-point-island/'),
]
GRUPO = "Islas con B"


def marcas():
    salida = []
    for ident, nombre, icono, nivel, donde, z, anio, alto, fuente in MARCAS:
        if isinstance(donde, list):                      # ya en metros del juego
            x, y = donde
            lon, lat = geo.a_grados(x, y)
        else:
            lat, lon = donde
            x, y = geo.a_local(lon, lat)
        salida.append({"id": ident, "n": nombre, "icono": icono, "nivel": nivel, "lat": round(float(lat), 6), "lon": round(float(lon), 6),
                       "x": round(float(x), 2), "y": round(float(y), 2), "z": z, "anio": anio, "altura_m": alto, "fuente": fuente})
    for ident, nombre, (lat, lon), anios, hoy, isla, fuente in ISLAS:          # al final: los lugares principales mandan
        x, y = geo.a_local(lon, lat)
        salida.append({"id": ident, "n": nombre, "icono": "isla", "nivel": 2, "grupo": GRUPO, "lat": lat, "lon": lon,
                       "x": round(float(x), 2), "y": round(float(y), 2), "z": 10, "anio": anios, "en_1980": hoy, "isla_en_1980": isla,
                       "fuente": fuente})
    return {"origen": {"lat": geo.LAT, "lon": geo.LON}, "marcas": salida}


if __name__ == "__main__":
    d = marcas()
    (geo.RAIZ / "web" / "mandos" / "marcas.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    for m in d["marcas"]:
        print(f"{m['id']:14} x {m['x']:9.1f} y {m['y']:9.1f}")
