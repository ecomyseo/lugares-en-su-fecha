# Fuentes de datos y licencias

La herramienta descarga los datos en el ordenador de quien la usa; este repositorio no incluye ninguno. Si publicas un escenario, tienes que cumplir la licencia de cada fuente que use (quedan apuntadas en `datos/fuentes.json`, `datos/aereas.json`, `datos/fotos.json` y `informe.md`).

| Fuente | Para qué | Licencia |
|---|---|---|
| [OpenStreetMap](https://www.openstreetmap.org/copyright), por Overpass | planta de calles, edificios, agua, árboles | ODbL 1.0: atribución «© colaboradores de OpenStreetMap»; las bases de datos derivadas se comparten igual |
| [OpenHistoricalMap](https://www.openhistoricalmap.org/copyright) | edificios ya derribados y fechas | CC0, salvo que un elemento diga otra cosa |
| [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) | relieve en Estados Unidos | dominio público |
| [Terrain Tiles en AWS](https://registry.opendata.aws/terrain-tiles/) | relieve en el resto del mundo | abierta con [atribución a sus fuentes](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) |
| [NYC Open Data](https://opendata.cityofnewyork.us/overview/#termsofuse) | huellas, años y alturas de edificios; censo de árboles de 1995 | libre, condiciones de la ciudad |
| [Aéreas de la ciudad de Nueva York](https://maps.nyc.gov/) (1924, 1951, 1996) | comparar la planta | condiciones de la ciudad; no se usan como textura |
| [ArcGIS Online](https://www.arcgis.com) (buscador público) | descubrir otras aéreas | la de cada servicio; no se descargan solas |
| [USGS Historical Topographic Maps](https://www.usgs.gov/programs/national-geospatial-program/historical-topographic-maps-preserving-past) | mapas de la época | dominio público |
| [Wikimedia Commons](https://commons.wikimedia.org) | apuntar fotos fechadas cercanas | la de cada foto; no se usan como textura |

Las texturas, los árboles y los sonidos los calcula la propia herramienta: no hay material de terceros.

No se usan Google Maps, Google Earth, Street View ni historicaerials.com. Si un sitio pide cuenta, pone un CAPTCHA o contesta 403, no se rodea.
