# Vegetación (versión 2)

## Cómo se repite

`python -X utf8 texturas.py`, `blender -b -t 3 -P gen.py`, `python -X utf8 lejos.py`, `python -X utf8 colocar.py`, `python -X utf8 comprobar.py`.
Las vistas de comprobación: `blender -b -t 3 -P ver_veg.py -- modelos niveles fairmont parque plaza stanford` (salen en `renders/veg_*.png`).

**Hay que repetir `colocar.py` cada vez que cambie un suelo** (`tools/cota.py` de `suelo`, o las mallas de suelo de `plaza`, `parque`, `mansion` o `catedral`): la cota de cada tronco sale de ahí.

## Qué hay

- Los 84 árboles del plano, en su sitio, y el arbusto en tiesto del portal de garaje (SG-050). El radio de copa es el de la foto aérea de 1981 (desvío medio del 4 %).
- Plátanos jóvenes con tutor (acera del Fairmont): vistos en la HAER CA-12-4 de septiembre de 1981.
- Plátanos formados (650-660, 770, 814 y 864 California): especie del censo actual.
- Copas redondas de tronco corto en varios brazos (Huntington Park): vista de hacia 1960 y fotos modernas. La especie no consta.
- Frondosos genéricos (plaza, catedral, mansión): especie sin probar.
- Setos de Huntington Park (PQ-018 a PQ-025), 260 m en módulos de 1 m (`seto_a`). **La pieza `parque` no debe volver a ponerlos.**
- Los setos de la mansión (MF-058 a MF-060) los hace `mansion` (`seto_casa`); aquí no se ponen.
- Un paño de hiedra en la fachada de California del Stanford Court, s 272. Si la fachada de `mark_stanford` no queda en la huella oficial (t -12,9), la hiedra quedaría dentro o separada.
- Los alcorques los hace `suelo`.

## Para otras piezas

`seto_a.glb` (1 m de largo en X, 0,9 de ancho, 1,2 de alto) y `arbusto_tiesto.glb` se pueden reutilizar.

## Materiales

`veg_hoja` (ramillos recortados, 2048), `veg_corteza` (plátano, parda, rugosa, tutor), `veg_fondo` (alma del seto), `veg_lejos` (nivel 2). No usa `c_*`.
El color de vértice (`COLOR_0`) lleva la oclusión del interior de la copa: el motor tiene que multiplicarlo.

## Supuestos

Ver `datos/dudas/vegetacion.json`. Septiembre: hoja verde, algo de polvo y alguna hoja seca solo en el plátano. Sin flores: ninguna jardinera con flor consta para 1980.
