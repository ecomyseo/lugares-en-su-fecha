# Pieza «suelo»

## Qué hay
- 16 trozos `suelo_cNN` de 60 m a lo largo de California, cada uno con 3 niveles, en coordenadas del mundo (instancia `[0,0,0,0,1]`), colisión «compleja».
- Calzada con bombeo y cruces del láser, bordillos de 15 cm con chaflán, aceras en paños de 1,2 m, solares, patios, alcorques, rebajes de dos garajes.
- Vías de California (carriles de garganta y ranura con surco) y de Powell, chapas de poleas y de barras de depresión, registros, imbornales.
- Pintura del inventario (dobles amarillas, bordes de vía, discontinuas, pasos de dos rayas, barras de soltar cable), gastada en las roderas.

## v4 (24/12)
- Carriles de acero pardo con un solo filo de brillo; entre carriles, pavimento más claro en losas (`suelo_entrevia`).
- Mapa de desgaste (`tex/suelo_desgaste.png`, campo `desgaste` del material «suelo» del motor): aceite, roderas y polvo. Blender no lo pinta: solo se ve en el navegador.
- `detalles.py`: paños de acera con su tono, grietas selladas, calcas (hojas, colillas, papeles, chicles, manchas, hierbas, sellos).
- Alcorques de `datos/revision/alcorques.json` (basta relanzar `gen.py` si cambia). Vados en `tools/cota.py`.
- El color por vértice se recorta en 1 al comprimir: lo que pasa de 1 va como `tinte` del material (`TOPE` en `build.py`).

## Para las demás piezas
- `datos/terrenos.json`: polígonos que NO cubre «suelo» (parque, mansion, catedral, plaza, fairmont, mark_stanford). Las aceras que los rodean sí las hace «suelo».
- `tools/cota.py`: `cota(x, y)` es exactamente la superficie de la malla (ráster de 0,25 m); dentro de los terrenos ajenos es la cota de acera (láser suavizado).

## Fuentes
- Bordillos, parcelas, huellas, ejes y láser oficiales (`datos/base/`); posiciones de `datos/objetos.json`; HAER CA-12-4 (septiembre de 1981) y lámina 4 de 8.
- Texturas CC0 (Poly Haven / ambientCG, de `verrazano-1980_dl/pbr`): asphalt_04, Asphalt031, concrete_floor_worn_001, ManholeCover011. Pintura, rejilla, chapa y acero, generadas.
- Lo no probado, en `datos/dudas/suelo.json`.

## Rehacer
`nice -n 15 python -X utf8 gen.py`. Render de comprobación: `ver_suelo.py` (ver cabecera).
