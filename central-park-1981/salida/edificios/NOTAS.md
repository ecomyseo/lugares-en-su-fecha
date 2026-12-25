# Pieza «edificios»: lo que rodea al parque y el perfil de Manhattan en 1981

## Repetir

    python -X utf8 salida/edificios/tex.py            (atlas)
    python -X utf8 salida/edificios/bajar_altos.py    (torres oficiales anteriores a 1982, ya bajado: altos1981.json)
    python -X utf8 salida/edificios/gen.py            (glb + instancias.json + materiales.json; unos 10 min)
    python -X utf8 salida/edificios/_trabajo/terreno_render.py
    blender -b -t 2 -P salida/edificios/render.py -- F031 F048 F026 F039 dakota_cerca plaza met sanremo gw amnh
    python -X utf8 salida/edificios/camaras.py        (punto de vista de las fotos)

## Qué hay

- Frentes del parque (calle 59, Central Park West y Quinta) con huecos hundidos, alféizares, cornisas, toldos, depósitos y casetones.
- A mano: Plaza, Park Lane, St. Moritz, Hampshire House (sin mosaicos), Essex House con letrero, Athletic Club, 200 y 240 CPS, Sherry-Netherland,
  Pierre, 800 Fifth, Emanu-El, Frick, Carlyle, Century, Majestic, Dakota, Langham, San Remo, Kenilworth, Historical Society, Beresford,
  Museo de Historia Natural con el planetario Hayden, Gulf+Western oscuro, New York Coliseum, Mayflower, GM, Solow.
- Metropolitan de 1981: sin Wallace ni Kravis; Lehman, Sackler, American Wing, Rockefeller con valla de obra, escalinata y dos fuentes largas.
- Fondo: Citicorp, Chrysler, Empire State, World Trade Center, Pan Am, Rockefeller Center, torres oficiales hasta 1981, relleno de manzanas,
  Trump Tower, AT&T e IBM en estructura con grúas, Reservoir con valla y arbolado hasta la 110, suelo basto lejano.
- Niveles: `_lod1` y `_lod2` para frentes, segunda fila y monumentos; el fondo lleva uno solo.

## Para quien integra

- `ed_suelo_fondo` y `ed_norte` son telón: si la pieza del suelo cubre esa parte, quitarlos de `instancias.json`. `ed_suelo_fondo` deja sin
  cubrir la zona jugable.
- El suelo de la calle, aceras y el muro del parque no son de esta pieza.
- LOD0 pasa de 60.000 triángulos en varias celdas de 180 m (hasta unos 150.000).
- El color de vértice va en 0..1 sobre texturas claras. `ed_ventana` y `ed_lejos` son de tipo `ventana` con rugosidad en textura.

## Supuesto o sin comprobar

- Colores, ritmo de ventanas, balcones, toldos (color y nombre) y depósitos de los edificios corrientes: criterio propio a partir de año,
  plantas y altura del catastro. Los monumentos están modelados de memoria de su silueta, comprobados solo con F026, F031, F048 y la altura oficial.
- Solares con `construction_year` posterior a 1981: se levanta un edificio bajo inventado sobre la huella actual (la huella no es la de 1981).
- Coliseum, fuentes del Met, obra del ala Rockefeller, grado de avance de Trump, AT&T e IBM: sin foto de 1981.
- El Planetario, el arco de Roosevelt y el ala de la 77 del museo son volúmenes simplificados, no el conjunto real.
- No se ha comparado desde el aire con F014/F015 al detalle. F039 no se ha ajustado al punto de vista de la foto.
