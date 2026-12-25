# Grace Cathedral y su recinto, como estaban en 1980

Se rehace todo con `nice -n 15 python -X utf8 salida/catedral/gen.py` (unos diez minutos; `--rapido` sin oclusión). Se comprueba con `comprobar.py`.
Guiones: `iglesia.py`, `casas.py`, `recinto.py`, `terraza.py`, `lib_cat.py`, `tex.py`.

## Fuentes

- **HABS CA-2352-A y B (1993)**: láminas y fotos de Cathedral House y de la verja Crocker (`referencia/iglesias/`).
- **Láser municipal de 2023**: cubiertas, torres, naves y aguja. No llega al oeste de s −101.
- **Foto de 2009** (`2009-0723-CA-005`): proporciones y formas de la fachada este (se descarta todo lo posterior a 1981: escalinata, patio y escuela ampliada).
- **Foto de las puertas (sailko, 2010, CC BY-SA 3.0)**: textura y relieve de las Puertas del Paraíso (ver `CREDITOS.md`).

## Revisión del 24/12/2026

- **Aérea en color de hacia 1960** (`sfm005-00038`, se mira en el scratchpad `z1/sfm/`): prueba anterior a 1981 de Cathedral House, de la escalinata de Taylor y del acceso lateral, que es un **arco apuntado** en muro de piedra (así está ahora).
- `aligerar()` no quita triángulos de los paños (`PANOS`): al hacerlo dejaba agujeros junto a ventanas y arcos, y en el navegador (una cara) se veía dentro del edificio.
- El aviso «caras del revés» de `gen.py` es falso: mira cada malla sola y ve el dorso por detrás. Con toda la catedral junta, desde la calle y desde el aire, es el 0,4 % de 5.000 rayos.

## Ficha de fachadas (cotas en altitud; acera de Taylor 88,5; terraza 93,2)

### Catedral, fachada este
- Ancho 33 m (t 22,3 a 54,1): dos torres de 8,7 m de fuste más contrafuertes, ejes t 26,6 y 49,8; cuerpo central de 13 m.
- Torres, de abajo arriba: puerta lateral ojival 2,3 x 4,25 (93,9) bajo fajas de gabletes (98,4–104,4); paño liso; balcón calado (113,9–115,9); dos arcos ciegos (116,2–122,9);
  dos ventanitas (123,7–126); dos vanos de campanas abiertos 2,05 x 8,9 (126,5–135,4); antepecho calado (137,6–140,2); pináculos hasta 141,6. Torrecilla octogonal en la esquina interior delantera.
- Centro: porche con gablete (ápice 110,6) y cinco órdenes abocinadas; puertas de 3,3 x 5,35 con diez relieves; rosetón de 7,9 m (centro 117,35) en marco cuadrado; galería de seis arquillos (122,75–126,3); hastial (ápice 134).
- Hormigón `#aaa694` / molduras `#b3af9d` (foto de 2009 e inventario `#a8a596`), textura `c_hormigon_tablas`; cubiertas `#646a6e`; aguja `#41464a` con cruz dorada (punta 168,4).

### Costados, crucero, coro y ábside
- Naves laterales en t 23,75 y 53,3 (cornisa 112,8), central en t 28,95 y 47,55 (alero 122,2, cumbrera 132,3); tramos de 7,3 m entre contrafuertes (s −57,6 a −86,8).
- Crucero s −108,6 a −93,6, hastiales en t 15,6 y 60,8 con torrecillas. Coro y ábside hasta s −133.

### Cathedral House (s −24,9 a −13; t 33,6 a 64,3; lámina HABS 2 al píxel)
- Taylor: zócalo de granito, imposta a +5, cornisa con ménsulas a +12,4–13,2, mansarda a +16,6; torrecilla poligonal (t 37,3–41,7), mirador de la primera planta, siete buhardillas,
  ventanas de una y dos luces de arco con cuadrícula, puerta de arco carpanel con 7 peldaños. Caliza `#d9d6cc`, pizarra `#4a4d52`.
- Terraza: dos plantas sobre 93,2, hiladas de ladrillo, puerta doble central y puerta pequeña. Testeros de ladrillo `#8a5a48` con esquinas de caliza y dos chimeneas metálicas al sur.

### Diocesan House, colegio
- Diocesan: s −23,6 a −13,4, alero 97,4, cumbrera 103,5 (láser). Ventanas y buhardillas resumidas de las fotos HABS de lejos.
- Colegio de 1965: sin foto; caja de hormigón con bandas de ventanas.

### Recinto
- Verja Crocker: zócalo de sillería oscura rústica, albardilla de granito, forja con lanzas en flor y roleos; pilares lisos y anillados; puerta de Sacramento con hojas abiertas (foto HABS B-5).
- Terraza: tres cubas redondas con olivo (lámina HABS A-6). Arriates en `jardineras.json` (ya modelados).
- Escalinata de Taylor con dos descansillos y barandilla central doble; a su derecha, el acceso lateral a nivel de calle con puerta acristalada y verja (lámina HABS A-1).
- Muro de California con cuatro paños de arquillos calados, seto, escalones con dos pasamanos; escalinata de Taylor de 26 peldaños; terraza; aparcamiento con plazas, garita, barrera y farola doble; talud de hiedra.

## Revisión de fachadas del 25/12/2026 (v3)

- Rosetón según la foto de 2009: doce pétalos contiguos y doce círculos con cuatro lóbulos; paños de color detrás.
- Enjutas en dos coronas (con un solo abanico la oclusión las dejaba negras), con escudo y cuadrifolio (HABS 1993).
- Vidrieras: emplomado el doble de grande, más color y rugosidad 0,3.
- Recerco de las ventanas de Cathedral House también en el nivel 1.
- Pendiente: en el nivel 1 quedan franjas oscuras horneadas bajo la cornisa de Cathedral House.

## Segunda ronda del 25/12/2026 (v4)

- Rosetón: nervios biselados (`liston`), cuadrifolios cerrados, vidrio facetado en piezas (`catedral_dalle`).
- Los paños no se aligeran; en `casas.py` los muros van con `muro()` (un reparto por nivel).
- Triángulos: 281.669 / 64.943 / 16.428 (antes de las dos rondas 258.301 / 49.920 / 12.720).
- Pendiente: en el nivel 2 queda un hueco cuadrado alrededor del rosetón (enjutas aligeradas) y en el nivel 1 el aro exterior sale dentado.
