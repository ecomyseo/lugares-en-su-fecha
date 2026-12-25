# Fairmont (versión 3, 24/12/2026)

Se rehace con `python -X utf8 salida/fairmont/gen.py`; se comprueba con `comprobar.py`.

| fichero | qué construye |
|---|---|
| `historico.py` | edificio de 1907, pórtico de Mason con sus astas y paños, cubierta, claraboyas y cono del ático |
| `anexos.py` | zócalo de hormigón con su franja de encofrado estriado y vierteaguas, explanada, cuerpo de Powell, pabellón, jardín de azotea, torre |
| `jardines.py` | jardineras en rampa de California, arriates de Mason, entrada con escalera y toldo, machón de granito, `jardineras.json` |

## Versión 4 (revisión escéptica)

- Albardillas de todos los muretes: las juntas medían 0,2 m o más (iban en fracción del largo, no en metros); ahora son de 8 mm.
- Tierra de `fm-J1` y `fm-J2`: la cuesta asomaba por encima en la mitad alta. Los muretes arrancan 0,22 m sobre la acera y la tierra nunca queda bajo el terreno.
- Entrada acristalada en sombra, con jambas y dintel, entre las dos jardineras (s 208,6-215,8), como en la HAER. Falta que «carteles» lleve encima la marquesina de Canlis'.

## Cámara de la HAER CA-12-4

La foto de septiembre de 1981 se había leído con una cámara en s 212,7. No es posible: desde ahí la esquina del cuerpo de granito (s 237,6, confirmada por el láser)
caería mucho más a la izquierda de donde está en la foto. Ajustada con las pilastras del almohadillado, las líneas de la calzada y la garita de Powell:
**s 176,0; t 6,99; 1,97 m sobre el suelo; guiñada −0,037 rad; f 7059; cx 2206; cy 2698** (en píxeles del original de 3840 x 4794).
Con ella coinciden además el pabellón de Powell (s 266 a 282, como en la aérea) y la balaustrada. La posición a lo largo de la calle tiene un margen de unos ±5 m.

## Jardineras

`jardineras.json`: polígono en (s, t) y en el mundo, cota de la tierra por vértice (`tierra_z`) y media (`z_tierra`), contenido y alto de la planta sobre la acera.
Las planta `vegetacion`; aquí solo están los muros y la tierra.

- `fm-J1` (s 199,8 a 208) y `fm-J2` (s 216,4 a 222,4): muretes de hormigón en rampa con albardilla clara, cara en t 12,0. Fuente: HAER 1981.
- `fm-J3` y `fm-J4`: arriates de la explanada de Mason. Ninguna foto anterior a 1982 los enseña (ver dudas).
- `fm-J5`: hiedra del machón de granito (s 196,2 a 197).

25/12, cuadros: césped, paseo y arriate triangular al sur de la entrada de Mason y dos paños de cubierta rojo teja (aéreas de 1981 y 1984, z5-007 y z5-008); fuera el arriate rectangular fm-J3. Sin foto a pie de época de la plazoleta.
