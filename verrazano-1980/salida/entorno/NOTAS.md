# Entorno: el Brooklyn vecino (760 m a 2.700 m)

Sustituye a `fondo_suelo_bk`, `fondo_ciudad_bk` y `fondo_arboles_bk` de `salida/fondo`.

## Cómo se repite

- `python -X utf8 -I salida/entorno/gen.py` (unos 3 min; antes, una vez, `descargar.py`). Datos en `D:\dev\verrazano-1980_dl\entorno`.
- Hay que repetirlo si cambian el borde o el paseo de `salida/suelo` (lee sus mallas y `_trabajo/paseo.npz`).
- Vistas: `blender -b -t 3 -P salida/entorno/render.py -- costura_no se_este tab_norte --solo entorno,suelo,puente`.

## Qué hay

Suelo con calzadas, aceras con bordillo, césped, golf, campos de juego y caminos; paseo de Shore Parkway con murete, barandilla, escollera y
carril para bicicletas; pasos elevados; edificios; pintura de calles; árboles, coches aparcados, farolas y rocas como instancias.
303 mallas. LOD0: unos 821.000 triángulos (suelo 123.000, casas 271.000, pintura 21.000, árboles 243.000, repetidas 164.000); en el juego se ven
muchos menos por los niveles de detalle, el descarte por celdas y la distancia máxima de coches, farolas y pintura.

## Fuente de cada elemento

| Elemento | Fuente (fecha del dato) | Para qué vale |
|---|---|---|
| Relieve | `terreno.tif`, datos oficiales actuales | solo posición y altura |
| Calzadas, ejes, medianas, parques, orilla | catastro y planos oficiales de Nueva York (actuales) | solo planta |
| Edificios | huellas oficiales; fuera las obras grandes posteriores a 1980 (46) y bajadas a una planta las viviendas rehechas | posición, huella y altura |
| Golf, campos de juego, caminos, muelles pequeños | OpenStreetMap (actual) | solo posición |
| Árboles de calle | censo de 1995, con el diámetro reducido | solo posición; **no es de la época** |
| Muelle de la calle 69 | sitio según OpenStreetMap; forma supuesta (tablero recto sobre pilotes) | **sin fuente de la época** |
| E. J. Korvette de Bay Parkway | nave genérica en su sitio | **sin fuente de la época** |
| Fachadas, tejados, texturas de suelo, árboles | piezas `edificios`, `suelo`, `arboles`, `calle` | ver sus notas |
| Coches, farolas, rocas, barandilla | genéricos | **sin fuente propia** |

El carril para bicicletas sigue el del suelo jugable; su fuente de 1980 la tiene que dar esa pieza (su guion cita fotos de 1996, 1999 y 2001).

## Falta

- Contrastar fachadas de Shore Road, paseo, muelle de la 69 y Belt Parkway con fotos de 1972-1982: no se ha comparado con ninguna.
