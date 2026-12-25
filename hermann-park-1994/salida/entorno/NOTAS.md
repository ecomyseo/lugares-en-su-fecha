> Desde el 25/12/2026 el escenario es el 17 de octubre de 1981: manda `datos/cambios_1981_edificios.json`. Lo que diga 1994 o 1995 más abajo es de la versión anterior.

# Entorno de Hermann Park a finales de 1994

Se rehace con `python -X utf8 salida/entorno/gen.py`. Comprobación en planta: `lamina.py` (deja `lamina_huellas.png`); huellas usadas en `edificios.json`.

## Qué hay y con qué prueba

| Elemento | Prueba | Supuesto |
|---|---|---|
| Puente de Almeda Road (un solo tablero; en OSM son dos tramos seguidos) | ortofoto 23/01/1995; calzada casada con la del suelo | vigas, pilas, pretiles y barandal |
| Puente de MacGregor Drive | ortofoto 1995 | lo mismo, y el número de vanos |
| Casa club, dos naves, recinto | huellas del inventario y de la ortofoto; alturas del lidar 2001 | alzados, colores y cubiertas; el trazado de la valla |
| 16 banderas | greens del inventario | que estuvieran puestas |
| Warwick Towers, hotel Warwick | OSM + lidar + fotos actuales de Commons (`TMC1.JPG`, `Hotel ZaZa ... 01.jpg`) | reparto exacto de huecos; balcones del hotel |
| Scurlock, Smith, O'Quinn | OSM + lidar + Commons (`TMC2.JPG`, `MethodistHospitalHoustonTX.JPG`, `The O'Quinn Medical Tower`) | remates y número de huecos |
| The Parklane | OSM + lidar | toda la fachada: no se vio ninguna foto |
| Resto (casas, bloques, oficinas) | huella OSM (ODbL, © colaboradores de OpenStreetMap) confirmada por lidar 2001 y sin vegetación en 1995; unas pocas calcadas del lidar | fachadas, colores y tipo de cubierta |

Las fotos se miraron y no se guardaron. Las texturas (`tex/`) son generadas.

## Límites

- El lidar es de 2001 y la ortofoto no separa bien un solar de un edificio bajo: puede haber casas levantadas entre 1995 y 2001. Lo derribado antes de 2001 falta.
- Dentro del parque no se pone ningún edificio de OSM (mandan las demás piezas).
- La malla del suelo solo cubre x -500 a 1010, y -1660 a 420. Fuera de ella los edificios se apoyan en `datos/base/terreno.tif` y hoy no tienen suelo debajo.
- Sin oclusión por vértice (dejaba franjas negras en los muros altos).
