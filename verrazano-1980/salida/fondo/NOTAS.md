# Fondo (1980): todo lo que se ve más allá del Brooklyn vecino

## Cómo se repite (desde D:\dev\verrazano-1980)

    python -X utf8 salida/fondo/descargar.py          (solo baja lo que falte)
    python -X utf8 salida/fondo/texturas.py           (atlas de fachadas y copas)
    blender -b -t 3 -P salida/fondo/estatua.py        (solo si cambia la estatua; antes de gen.py)
    python -X utf8 salida/fondo/gen.py                (unos 3 minutos)
    blender -b -t 3 -P salida/fondo/render.py         (vistas de control en _trabajo/, lento: unos 3 minutos por vista)

## Qué hay

- 124 mallas; 666.000 / 289.000 / 190.000 triángulos (LOD0/1/2), troceadas en celdas.
- Árboles: ocho mallas `fondo_arbol_0..7` (una por color de otoño), 7.225 instancias, LOD de 20, 12 y 8 triángulos.
- `fondo_estatua`: 5.572 / 1.946 / 1.343 triángulos. Fuerte Wood en estrella de once puntas, pedestal de granito y figura de cobre
  mirando al sureste; llama de cristal ámbar (la dorada es de 1986).
- Staten Island (relieve, calles, casas por huella, Battery Weed, Fort Tompkins, peaje, St. George), bahía alta, Manhattan, puentes de
  Brooklyn y Manhattan, Coney Island, islas Hoffman y Swinburne, Sandy Hook y Atlantic Highlands, barcos.
- Ya no existen fondo_suelo_bk, fondo_ciudad_bk ni fondo_arboles_bk (el Brooklyn vecino es de salida/entorno).

## La estatua, medida

- Desde el tablero: 9.070 m; monumento entero (93 m) 0,59 grados = 13 px y la figura 6 px a 1920 de ancho con 75 grados de campo. Se ve.
- Desde paseo, bajo el puente, orilla sur y parque: la tapa Bay Ridge (desde el paseo habría que ver por encima de 291 m).

## Fuentes y fechas

| Elemento | Fuente | Fecha |
|---|---|---|
| Posición de costa, calles, suelos, muelles | OpenStreetMap | actual; solo como posición |
| Edificios de Brooklyn y Staten Island | NYC Open Data, año de construcción 1980 o anterior | filtrado |
| Rascacielos de Manhattan | catastro, altura y año, hasta 1980 | filtrado |
| Relieve | teselas de elevación (terreno_horizonte.tif) | actual; Liberty y Ellis aplanadas |
| Vistas de control | vistas/ (Blender, sin puente ni piezas vecinas) | 2026 |
| Figura de la estatua | modelo CC BY de e-sfera (CREDITOS.md) | la escultura es de 1886; sin foto de época para el detalle |
| Fuertes, peaje, faros, Coney Island, Jersey City, Bayonne, barcos | modelado a mano sobre posiciones conocidas | SIN fuente fotográfica de 1979-1982 comprobada |

## Queda sin fuente de la época

El color y el aspecto de casas, muelles, fuertes, peaje, barcos, St. George y Coney Island no se han cotejado con fotos fechadas de 1982 o
antes: Wikimedia Commons devolvía 429 y la búsqueda no dio fotos útiles del sitio. La comparación con fotos reales queda pendiente.
