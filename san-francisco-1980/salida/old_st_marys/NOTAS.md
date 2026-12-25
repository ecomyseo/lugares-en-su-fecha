# Old St. Mary's y casa parroquial (660 California), 1980

Todo se rehace con `python -X utf8 salida/old_st_marys/gen.py`. Cotas `b` sobre z0 = 28,45 m (acera ante el centro de la torre).

## Ficha de fachadas (antes de construir)

Colores: ladrillo `#83463a`, granito `#98908a`, piedra de portada `#d6d0c0`, molduras negras `#1f1d1c`, capuchones `#242a2a`, botaaguas rojizos `#a4604a`, pizarra `#4b4e52`, hormigón `#a9a59b`, ladrillo de la casa `#8c4b3e`, pasarela `#8d7a72`.

| fachada | ancho | pisos y cotas (b) | huecos y ritmo | de dónde sale |
|---|---|---|---|---|
| Torre, 4 caras (s 597,9-604,7; t 17,9-25) | 6,8 x 7,1 | cordones 15,3 y 22,15; reloj 19,66 (radio 1,38); campanario 22,9-27,2; cornisa negra 27,95; peto 29-29,5; gabletes 30,2; cruces laterales 32,5; torrecillas 31,5; aguja de hierro y cruz central 35,6 | 2 lancetas con lamas por cara; contrafuertes en ángulo con 3 retallos | foto 2017, detalle del reloj, Welsh 1983 (aguja y cruz central), Porter 1979 |
| Portada (torre sur) | 4,2 de piedra | umbral 1,6; clave 5,9; lápida 6,85; hornacina 9,8-13,7; inscripción 16,57 | arco apuntado de 3 arquivoltas, puerta de 2 hojas, tímpano con vidriera y escudo, 2 faroles | `lower_front`, `main_entrance`, foto 2017 |
| Medias fachadas (t 21,7) | 7,1 y 7,2 | hastial de 12,2 (fuera) a 16,8 (torre); ventanas 6-8,9; puerta lateral 1,6-4,6 | 2 ojivas gemelas + 1 puerta por lado; contrafuerte extremo | `lower_front`, foto 2017; alturas del láser |
| Grant (s 590,8; t 21,7-50) | 28,3 | peto almenado 12,4; ventanas 5-10,6 | 4 ventanas entre contrafuertes, cuerpo bajo con ventana gótica de piedra, escalera de incendios, puerta baja | Welsh 1983 (Grant), `side_2`, `side_4` |
| Hastial del transepto (s 588,3; t 50-61,4) | 11,4 | clave del ventanal 13,2; rosetón 14,6; vértice 17,6 | ventanal de 4 calles con tracería y travesaño; 3 escaparates debajo | Welsh 1983, `side_2` |
| Casa parroquial sur (s 615,8-630; t 14,4) | 14,2 | planta baja con 7 pilares y antepecho; 3 plantas de 3 m desde z 29,5; cornisa z 38,5; doble faldón z 40,5 | paño ciego a la izquierda; 3 ventanas por planta a la derecha; balconcillos en las 2 altas | informe Page & Turnbull 2013 (sin foto de la fachada) |

Puente de ladrillo (s 611,9-615,8): arco apuntado para coches con reja y dos vidrieras encima. Pasarela de madera calada a la sacristía (foto `parish_house_bridge`).

Las letras de la inscripción de la torre, de la lápida «HAIL» y de los tablones las pone `carteles` (RO-096, RO-099, RO-100, RO-094); aquí solo van el muro y el marco. La placa de 1966 y el interfono (IG-RE125 y IG-RE124) no estaban en `carteles` y van aquí.

No se ponen: estandartes «Welcome» y «Noontime Concerts», semáforos, bolardos ni árboles (modernos o de otra pieza).

## Versión 2 (construida)

Tres mallas: `old_torre` (torre, escalinata, parterre, macetones), `old_iglesia` (medias fachadas, Grant, transepto, nave, puente, pasarela, sacristía) y `old_casa_parroquial`.
Triángulos 117.695 / 47.439 / 21.915. Texturas propias: `old_vidriera`, `old_texturado`, `old_reloj`, `old_letras` (hechas por `texturas.py`, sin fotos).

Supuestos y arreglos (lo no probado está en `datos/dudas/old_st_marys.json`):
- El reloj marca las 16:00, la hora de la escena.
- La cubierta de la casa parroquial sigue el perfil del láser: dos faldones a dos aguas, azotea entre ellos y casetón a poniente (cornisa a 39,3 m).
- Los 7 pilares se reparten entre a = 2,35 y 12,6 para dejar libres el porche y la placa (las posiciones del inventario eran deducidas).
- La aguja y la cruz central (b 33) salen de la foto de 1983.

## Versión 3: reparto vertical de la torre (24/12/2026)

Los relojes quedaban a 16,5, detrás de las vertientes. Se ha ajustado la cámara de la foto frontal de 2017 (torrecillas de planta conocida y punta a 59,9 por láser):
cámara en s 574,8, t -10,2, a 1,57 m del suelo, con errores de pocos píxeles, lo que confirma la escala. Medidas (b sobre 28,45): vertiente en la torre 16,48 (ya estaba bien),
inscripción 16,0-17,1, reloj 19,66 (radio exterior 1,45), alféizar del campanario 22,93, clave 27,18, cornisa 27,95, alero de las torrecillas 29,84, punta 31,48.
La cruz central y su aguja (que ya no están en 2017) se suben lo mismo; en la foto de mayo de 1983 sobresalen unos 4 m de las torrecillas.

`python -X utf8 salida/old_st_marys/comprobar.py` lanza rayos desde la calle a las esferas sur, oeste y este y falla si algo las tapa (con la altura vieja falla).
`placa_torre.json` (lo escribe `gen.py`) da el sitio de las letras de la inscripción y de la lápida «HAIL» para `carteles`.

## Versión 4: revisión escéptica (24/12/2026)

- Esfera del reloj: los números se pisaban (XI con XII, VII con VIII); ahora son altos y estrechos.
- Medias fachadas: añadido el resalte de ladrillo que enmarca el paño rehundido bajo la vertiente.
- Vidrieras y tracería más claras, cornisa de la torre más fina y enjutas de la portada en piedra (antes parecían doradas).
- Relojes sur, oeste y este comprobados también en los niveles de detalle 1 y 2: libres desde la calle. El oeste solo se oculta pegado al costado de Grant (s 580-585, t 20-30).

## Versión 5: fachadas contra las fotos (25/12/2026)

- La casa parroquial ya tiene foto (SFMTA M1876_18, 26/07/1974): huecos altos, testero de levante ciego y balaustrada clara. Sustituye a lo dicho antes de que no había foto.
- La esfera este era negra, como la oeste (misma foto).
- Ventanal del transepto y ventana gótica de Grant con la tracería de Tim Welsh (1983); arquillos ciegos bajo la cornisa de la torre.

## Versión 6 (25/12/2026)

- Lamas del campanario adelantadas, más claras y con canto: ya se ven desde la calle.
- Balaustrada, hueco este y ventana gótica vueltos a mirar en render; niveles 1 y 2 mirados.
