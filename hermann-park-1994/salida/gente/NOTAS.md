> Desde el 25/12/2026 el escenario es el 17 de octubre de 1981: manda `datos/cambios_1981_edificios.json`. Lo que diga 1994 o 1995 más abajo es de la versión anterior.

# La gente

`python -X utf8 salida/gente/gen.py` (rehace texturas y figuras; `--sin-mallas` solo vuelve a colocar). Necesita las huellas de vehículos y mobiliario y lee los avatares de `D:/dev/san-francisco-1980_dl/gente` (no modifica ese proyecto).

## Qué hay
58 personas quietas (estación, entrada del zoo, museo, lago, hierba de la colina, merenderos, bancos) y 3 perros con correa junto a su dueño. Cuerpos Microsoft Rocketbox (MIT), sin rostros de personas reales. `cuerpo.py` y `hacer.py` son copias adaptadas de San Francisco (manga corta, pantalón corto, gorra, sentados en el suelo); `figuras.py` es el reparto.

## Supuestos
Todo quién, dónde y con qué ropa: no hay fotos fechadas de visitantes. Perros: modelos de Objaverse/Sketchfab, licencia CC BY (ver CREDITOS.md); `perros_blender.py` los pasa a `perros/*.npz`.

## Para quien monta
43 mallas en uso: unas 90-130 llamadas de dibujo en las vistas con más gente o coches (sumadas las tres piezas), por encima de las 25 del plan. Si molesta, quitar posturas en `figuras.py`.
