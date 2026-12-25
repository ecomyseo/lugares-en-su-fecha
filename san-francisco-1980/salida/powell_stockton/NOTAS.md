# powell_stockton: California Street de Powell a Stockton, las dos aceras

Se rehace con `python -X utf8 gen.py` (`--solo uclub|norte|sur|callejones`). Cotas absolutas (NAVD88); huellas oficiales; alturas del láser
(`tejados.npz`, vuelo de 2010 donde el de 2023 ya es el edificio nuevo). Módulos: `uclub.py`, `norte.py`, `sur.py`, `callejones.py`,
con lo común en `base.py` y `comunes.py`. Solo ranuras `c_*`. Los letreros son de `carteles`.

## Ficha de fachadas (de dónde sale cada cosa)

| edificio | ancho / plantas / cota de remate | huecos y ritmo | materiales y color | foto |
|---|---|---|---|---|
| University Club | 19,6 m a California, 36,4 a Powell; 89,5 | dos plantas de medio punto (1,42 x 3,05 m; base 78,55 y 83,15): 5 a California, 9 a Powell y a Miles; planta baja rectangular | ladrillo #7a3b34, roscas #8a453a, esquinas doradas #b98f55, alero de madera #977449 con ménsulas, zócalo rojo #93352d | sfmemory sfm005-01299 (1974), Roger Puta (1967), Cable car 58 (2025) |
| 105 Miles | 17 m; 76,6 | seis ventanitas en banda (0,72 x 1,05), portal de 2,4 m con reja, puerta; cornisa con canes | #e8e4da, zócalo #2a2a2c, cornisa #33302e | sfm005-01299 |
| verja de Miles | s 321,3 a 327,5 | murete de 0,8 m y barrotes | rosa #c59d94 | sfm005-01299 |
| 842 (poniente) | 10,8 m; 71,9 | casa baja blanca de dos plantas | #e6e3da, carpintería oscura | sfm005-01299 |
| 844-860 (miradores) | 6,6 m al frente; 73,5 | mirador poligonal de dos plantas, puerta, escalera y murete rojos, marquesina negra con placa | #c9c4b8, #3a3a40, #b02a22 | sfm005-01299 |
| 840 | 19 m; 73,2 | cuatro miradores de la huella, tres plantas, portal en arco | #d3d0c6, bajo #bcae90, cornisa volada con ménsulas | KartaView 2016 (color no probado para 1980) |
| 814 | 19 m; 71,0 | semisótano y tres plantas, portada central con escalones | #d6cfbc | KartaView 2016, Cable car 52 (no probado) |
| 707 Stockton | 19 x 24 m; 73,5 | cuatro plantas regulares y ático con coronas | #b7b6b1, banda #4b5960 | KartaView 2016 (no probado) |
| garaje 875 | 20,5 x 37,6 m; 75,3 | ventanas estrechas, boca de garaje, puerta; pretil y barandilla oscura | #d7d4cb | HAER c. 1981 |
| 851 | dos alas de 8,8 m y patio; 83,9 | bays de la huella, cuatro plantas y baja, piñones, mansarda, dos columnas de escaleras; testero oeste ciego | #e6e4dc, pizarra #3c3a3a | HAER c. 1981, postal de los 70 (ccarsignalus), sfif 70 |
| 845 | 24 m; 89,4 | art déco: pilastras finas, abanicos, ocho plantas | #d3d0c7 | Cable car 52 (2025) |
| 655 Stockton | 31,5 m; 68,5 | ventanas en series, imposta inclinada, portal en arco abajo, escalera de incendios | #c9ccce, carpintería #3b3d40 | dpirmann 32761897573 (1975-1979) |
| 750 y 720-730 Powell, 645 Stockton | fondos; 78,8 / 78,4 / 92,8 | ventanas en rejilla, escalera en 720, crestería en 645 | claros | HAER c. 1981, Cable car 52 |
| 120 Joice, 901-945 Sacramento | fondos | bloque sobrio; estructura de hormigón sin grúa | | catastro |
| callejones | Joice norte y sur | escaleras de hormigón con pasamanos | | sin foto |

No puesto: banderas del University Club (no probadas en 1980) y grúa (sin foto). El solar de 770 Powell y el suelo de los callejones son de `suelo`;
la garita, su barandilla y los postes, de `mobiliario`; árboles y jardines, de `vegetacion`.

## Revisión de fachadas (25/12/2026)

- **University Club, California** (sfm005-01298 y 01299, 1974): no son cinco arcos iguales, sino dos a cada lado y en el centro tres huecos rectos (el del medio ancho) en dos plantas,
  imposta de piedra con tacos y balcón corrido sobre ménsulas con barandilla. Fuera las cadenas doradas de las esquinas y los estores rosados (eran de fotos modernas).
- Cortes horizontales en los paños del 655 y del 707 (`pano(..., mas=)`); las sombras en degradado del 655 siguen viéndose.

## Segunda ronda (25/12/2026)

- `pano(..., bandas=)`: ningún vértice del muro cae bajo un relieve. Quita las sombras en degradado del 655.
- University Club, Powell (fotograma de 1975): balcón de piedra sobre la entrada y el águila sobre él, entre las dos plantas de arcos. La esquina va sin cadenas doradas.
- Testeros del mirador del 842 girados hacia dentro.
