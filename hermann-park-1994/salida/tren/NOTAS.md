# Tren en miniatura y locomotora 982 (octubre de 1981)

Se genera con `python -X utf8 salida/tren/gen.py [malla ...]`. Las cotas salen de `tools/cota.py`: si cambia `datos/suelo/altura.npz`, hay que volver a lanzarlo entero.

## Qué hay
- `via_00`…`via_15`, `via_estacion`, `pasos`, `puente_tren`, `tunel`, `senales`, `estacion`, `locomotora_982`, `valla_982`.
- Móviles (sin instancias: las coloca el motor): `tren_locomotora` (con su ténder), `tren_coche`, `tren_coche_amarillo`, `tren_coche_rojo`. Origen en el centro de la vía al nivel del carril, morro hacia +x, Z arriba como en el resto de mallas. Van sin oclusión horneada.
- `recorrido.json`: un punto por metro (z = cabeza del carril), s = 0 en la estación, en el sentido de `datos/tren_1994.json`. `asientos` son posiciones locales de un coche (x, y, altura del asiento).
- `arboles_que_estorban.json`: 12 árboles de `datos/arboles_1995.json` a menos de 0,9 m del eje y ninguno dentro de la verja de la 982. No se han movido.

## Para la sesión principal
- El terreno debe quedar en la cota del carril menos 0,20 m a lo largo de la vía, y 0,42 m por debajo del carril de la 982 en su recinto.
- `blender/ver.py` no dibuja las mallas sin instancias; para verlas hay que darles una en una copia.

## Supuestos (sin prueba o estimados)
- Ancho de vía de 610 mm; balasto, traviesas cada 0,55 m.
- Trazado de los tramos dudosos (ver `recorrido.json`). Radio mínimo 10 m; pendiente máxima 5,8 %.
- Seis coches por tren, cinco filas por coche, medidas ±30 %; velocidad de 3 m/s.
- Locomotora roja y azul: colores y piezas del vídeo de 1989; medidas tomadas sobre el fotograma 2:41 (±20 %). No se sabe si seguía así en 1994.
- Puente: alturas, pilotes y caballetes.
- Túnel: alturas, cubierta a dos aguas, las tres escenas iluminadas (colores lisos), focos y forma exacta de las rocas.
- Estación: reparto de pilares, taquilla, bancos, posición de los rótulos, segunda vía, grosor y sitio del tronco.
- 982: proporciones medidas en la foto de Paul Hester (Cite, 1983) con la rueda motriz de 63,5 pulgadas (dato recordado de la clase F-1, no comprobado en una fuente); total 26,5 m. Ancho, detalle de bombas, depósitos, carretones de tres ejes y escalera, supuestos.

- Verja de la 982: solo de fuente no oficial (PBworks).

## Falta
- Comparación cuadro a cuadro con la ortofoto dentro del juego y medir llamadas y triángulos en el motor.
- Figura del maquinista y viajeros; ruedas que giren.

## Cambios para 1981
- La 982 está al sureste del lago, centro (67,9, -564,3), morro al oeste, con alambrada de malla (aérea de 1981 y PBworks). Sustituye a lo dicho arriba sobre la verja negra y la foto de 1983 en la orilla este.
- No hay pasarela peatonal junto al puente. El trazado no cambia.
