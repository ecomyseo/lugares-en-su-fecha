# Mobiliario de California Street, 1980

Se rehace todo con `python -X utf8 gen.py` (texturas, mallas con tres niveles, `instancias.json` y `macetones.json`) y se comprueba con `python -X utf8 comprobar.py`.
Render de comprobación: `blender -b -t 3 -P ver_mob.py -- vistas.json` (formato en la cabecera).

## Ficheros

- `lib.py` constructor de mallas y escritor de GLB; `objetos.py` los modelos; `tex.py` texturas; `gen.py` colocación según `datos/objetos.json`.
- Cota: `tools/cota.py`. Orientación respecto al eje de California: brazos de farola hacia la calzada, parquímetros con la esfera a la acera.
- Materiales propios `mob_*` con color de vértice; `mob_luz` y `mob_rotulo_luz` son emisivos; `mob_calca` recortado.

## Fuentes

- HAER CA-12-4 (septiembre de 1981): farola de brazo recto y caja plana, garita, poste de Powell con placa, semáforo y señal.
- Roger Puta, 1967: color y despiece de la garita; señal NO LEFT TURN.
- Polk 1974: farola cobra, placa blanca con número, parquímetro.
- Grant, junio de 1982: farola de dragón (pedestal y fuste), semáforo, placa GRANT con 都板街, expendedores.
- Foto moderna de la linterna de dragón (referencia/stockton_grant/Chinatown_Street_Light_2): linterna, dragones, campanillas.
- sfinfilm.com (hacia 1965): solo mirada.

Las texturas son generadas, sin fotos. Lo no probado está en `datos/dudas/mobiliario.json`.

## Por encima del presupuesto

`farola_dragon` (unos 8.700 triángulos, 7 copias) y `garita` (unos 6.300, 1 copia) pasan de los 4.000 por objeto.
El nivel 1 de las piezas pequeñas queda en un 28 % del nivel 0 (se pide 25 %).

## Vuelta de arreglo del 24/12 (versiones 3 y 4)

Ficheros nuevos: `extra.py` (modelos), `tex2.py` (segundo atlas y árido), `colocar_extra.py` (dónde va cada cosa; lo ejecuta `gen.py`).
Los enseres de cada esquina van fundidos en una malla (`esq_*`, `senales_*`, `enseres_*`) para gastar menos llamadas de dibujo.
`gen.py` lleva a la acera los postes que caían en la calzada y pone los parquímetros a 45 cm del bordillo.
Los objetos nuevos están en `datos/objetos.json` con id `RV-mob-NNN`. Lo cerrado, en `datos/revision/hecho_mobiliario.json`.

| qué | foto |
|---|---|
| mástil GRANT, poste rojo de alarma, cabinas doradas, ONE WAY, banco de la plaza | Jon Porter, 3-08-1979 (`referencia/usuario/54705032815`) |
| macetones, poste NE con CALIFORNIA «← 700», hidrante, cabina de pagoda, PLEASE NO LITTER, caballete | Craig Sanders, 1979 (Flickr 49899506587) |
| ONE WAY, señal de dos paneles, KEARNY, cono, armario, cubierta con bombillas | Craig Sanders, 1979 (Flickr 49873848131) |
| TOW-AWAY 4 TO 6, baranda del 750, rombo, parquímetros y cobras grises, papelera de árido | Tim Welsh, mayo de 1983 |
| farola única de Mason, placas, caja verde, señales | sfm005-00851 (1971) y sfm005-01291 (1974) |
| garita: placa amarilla, focos, ojo de buey, cintas | diapositiva en color de los años 70 (sfif_signal70, solo mirada) y HAER 1981 |
| farola de Fairmont en s 237, señal P.M., bolardo con cable, «52» | HAER CA-12-4, 1981 |
| bolardos y felpudos del Mark, globo de Mason | sfm005-01292 y 01294 (1974) |

Siamesas y respiraderos de fachada: no se han visto en ninguna foto, no se han puesto.
