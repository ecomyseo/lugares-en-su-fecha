# Plan de modelado: Hermann Park a finales de 1994

Referencia: ortofoto de 23/01/1995 (`datos/base/orto_1995.tif`). Posiciones y medidas: `datos/inventario.json`. Lo que falta: `datos/huecos.md`.

## Presupuesto (Radeon Vega 7 integrada)

Tope en pantalla: **450 llamadas de dibujo y 1,8 M de triángulos**, contando la pasada de sombras. Las cifras de abajo son de la vista más cargada (lago, mirando al zoo) y son un reparto, no una medición: hay que medirlo con `renderer.info` en cuanto exista cada pieza.

| Bloque | Llamadas | Triángulos |
|---|---:|---:|
| Terreno y ortofoto de reparto de suelos | 30 | 180 000 |
| Agua (lago, estanques, bayou) | 8 | 30 000 |
| Calles, sendas, bordillos y aparcamientos | 30 | 60 000 |
| Árboles cercanos (< 50 m), malla completa instanciada | 24 | 260 000 |
| Árboles medios (50-160 m), malla reducida | 24 | 240 000 |
| Árboles lejanos, impostores | 6 | 25 000 |
| Césped y sotobosque alrededor de la cámara | 6 | 120 000 |
| Lago: muro, barandilla, muelles, puentes | 20 | 60 000 |
| Tren, vía, estación, túnel y locomotora 982 | 25 | 110 000 |
| Teatro y colina | 18 | 50 000 |
| Museo, mariposario, planetario y reloj de sol | 40 | 90 000 |
| Zoo | 70 | 160 000 |
| Monumentos, fuentes y esculturas | 25 | 80 000 |
| Vehículos, mobiliario, aves y gente | 25 | 90 000 |
| Edificios del entorno | 20 | 60 000 |
| Sombras (una cascada, solo objetos cercanos) | 60 | 150 000 |
| **Total** | **431** | **1 765 000** |

Reglas para no pasarse:

- Teselas de 200 m con recorte por cámara. Más allá de 600 m solo terreno, masas de árboles y volúmenes.
- Una `InstancedMesh` por especie, nivel de detalle y tesela cercana. Cada pieza repetida (barandilla, butaca, valla, farola) va instanciada.
- Materiales compartidos en un atlas por zona. Geometría estática fusionada por material y tesela.
- Sombra del terreno lejano y del teatro horneada en textura.
- La ortofoto es infrarroja: sirve para repartir suelos, no como color.

## Piezas por prioridad

### P0. Base y lago (lo que el usuario pide como muy importante)

1. **Terreno**: `terreno.tif` (lidar 2001) alisado donde discrepe de 1995; malla de 2 m cerca y 8 m lejos; colina del teatro (cima a 18,1 m NAVD88).
2. **Lago**: contorno de `lago_1995.json` (puntos cada 2,5 m, 20 605 m²) sin simplificar; agua plana verde parda con reflejo barato; surtidor en x=-65, y=-483. `lago_1995_principal.json` (20 319 m²) es un segundo calco: no usar los dos; manda `lago_1995.json`.
3. **Orilla**: muro con pilastras, barandilla, bordillo, paseo este, muelle de pesca oeste, tres salientes del sur, terraza norte.
4. **Puentes del brazo noroeste**: puente de madera del tren y pasarela arqueada.
5. **Árboles**: 4 740 copas de `arboles_1995.json`. Modelos mínimos: roble vivo, pino taeda, roble de agua, ciprés calvo, crespón y caducifolio sin hoja. El grupo de color no da la especie: asignarla por zona y marcarla como supuesta.

### P1. Lo que define el parque

6. **Calles y sendas**: vías del inventario (sin el puente de Cambridge Street sobre el bayou ni Hermann Museum Circle); aparcamientos con coches de la época.
7. **Glorieta de Sam Houston** (arco y jinete), **estanque reflectante** con sus dos hileras de árboles y **obelisco de los pioneros** con placa.
8. **Tren**: 10 tramos y túnel de `tren_1994.json`, estación con marquesina, locomotora roja y azul, coches; **locomotora SP 982** tras su verja. Los tramos dudosos van bajo arbolado.
9. **Miller Outdoor Theatre**: tres planchas de acero corten, caja de escena, 1 750 butacas instanciadas, colina, Atropos Key, Oliver Twist.
10. **Museo**: cinco volúmenes (cuerpo de 1969, abanico, hexágono, galería, bloque noreste), tambor norte, cúpula del planetario, mariposario (cono de vidrio de 32 m), reloj de sol. Huellas y alturas en el inventario; sin la ampliación de 2012.
11. **Zoo**: entrada, quiosco, acuario Kipp, estanque central, casas de aves y reptiles, primates, mamíferos pequeños, leones marinos, elefantes McNair (recién abierto), guepardos en obras, Brown Center, concesión circular, recintos y animales según `zoo.json`. Sin jirafas de 1996, zoo infantil de 2000 ni recintos actuales.
12. **Brays Bayou**: canal revestido, taludes, sendas y puentes de MacGregor y Almeda (los dos visibles en 1995).

### P2. Completar

13. **Golf**: calles segadas, 16 greens, 25 búnkeres, 3 estanques, sendas, casa club, naves de mantenimiento, banderas.
14. **Jardín japonés**: tres estanques, sendas, pinar, casa de té, puentes, faroles (posiciones dudosas).
15. **Norte**: fuente Mecom, columnata Mecom-Rockwell, plaza «Cancer, There Is Hope», Garden Center, pabellón de la amistad.
16. **Sur y oeste**: estatua de Dick Dowling, casa de los pioneros, plazoleta de George Hermann.
17. **Entorno**: volúmenes por lidar y ortofoto (centro médico, Warwick, torres, barrios), sin interiores. Nada construido después de enero de 1995: filtrar con la ortofoto, porque el lidar es de 2001.

### P3. Ambiente

18. Cielo y sol de octubre de 1994 (9 h, 13:15, 16 h), policía en azul, Yellow Cab, autobús METRO, zanates, cigarras, tráfico y silbato del tren.

## Comprobación antes de dar una pieza por hecha

- Vista cenital ortográfica superpuesta a la ortofoto, cuadro a cuadro de 100 m.
- Ningún elemento de `excluidos` presente.
- Llamadas y triángulos medidos en la vista más cargada.
