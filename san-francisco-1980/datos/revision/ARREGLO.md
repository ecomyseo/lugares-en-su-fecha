# Encargo común de la vuelta de arreglo (24/12/2026)

Trabajas en el juego de San Francisco 1980 (`D:\dev\san-francisco-1980`), en castellano y con todas las tildes. Órdenes del usuario, literales:

- «no pares, sigue faltando y fallando árboles y jardineras y miles de cosas y realismo. Revisa foto por foto, metro cuadrado por metro cuadrado con las fotos aéreas y fotos de la época. Cuando camine por allí debe ser como si estuviera en 1981»
- «no esperes a nada, continúa todo y hazlo idéntico a la época, captura y revisa, captura y revisa con fotos y vídeos de la época.»
- «sube la calidad, debe ser más realista.» Rechaza los gráficos pobres y lo inventado.

El juego se anda a pie en el navegador (three.js, motor común `D:\dev\motor-web`), a la altura de los ojos. El momento es el sábado 6 de septiembre de 1980 a las 16:00, con sol del oeste.

## Antes de tocar nada

Lee enteros `CONTRATO.md` (cómo se entrega una pieza), `datos/fotos_usuario.md` (dónde están las fotos y qué enseña cada una, con las halladas hoy al final),
`tools/geo.py` (sistema de calle: `s` hacia el este desde Taylor, `t` hacia el norte desde el eje de California), `tools/cota.py`, y las `NOTAS.md` y guiones de tu pieza.
Las diferencias medidas están en `datos/revision/z1.json`, `z2.json`, `z3.json` y `z4.json`; si `z2.json` aún no está, vuelve a mirar cada rato, que llega en minutos.
**Son tuyas todas las que lleven en `pieza` el nombre de la tuya**, de cualquier gravedad, más lo que veas tú.

## Cómo se trabaja

1. Abre las fotos a tamaño original y por recortes ampliados (Read) antes de modelar cada cosa. El arreglo escrito en el JSON es una guía; manda la foto.
2. Arregla por gravedad, de 5 a 1. Cada vez que cierres unas cuantas, regenera la pieza (los guiones escriben a un temporal y sustituyen: nunca dejes un fichero a medias, porque el montaje se hace mientras trabajas).
3. **Captura y compara**: render de la pieza junto con sus vecinas (`salida/suelo`, `salida/mobiliario`, edificios) desde la misma cámara que la foto, a 1280 x 720 o más, y ábrelo al lado de la foto con Read. Corrige y repite. No se da nada por bueno sin verlo.
4. Realismo a un metro: cantos con bisel, nada perfectamente limpio, liso ni igual a su vecino; pintura descascarillada, óxido, chorretones, pegatinas, chicles, polvo; tornillos y juntas donde los hay. Colores medidos en las fotos, no de memoria.
5. Apunta lo cerrado en `datos/revision/hecho_<tu pieza>.json` (`{"z4-002": "cerrada: qué has puesto y dónde"}` o `"no: por qué"`). No escribas en los `z*.json`.
6. Sube el número de `salida/<pieza>/ESTADO.txt` en cada versión completa, y sigue hasta que lo que quede sea menudo.
7. Lo que no tenga prueba se hace del modo más sobrio y se apunta en `datos/dudas/<pieza>.json`. Nada posterior a 1982.

## Presupuesto

La gráfica es una Radeon Vega 7 integrada: en total 450 llamadas de dibujo y 1,8 millones de triángulos en pantalla. Reparte materiales compartidos en atlas (pocas ranuras propias),
tres niveles de detalle por malla (el 1, al 25 %; el 2, al 6 %) y nada repetido como malla distinta si puede ser la misma con otra posición.

## Límites

- Toca solo tu pieza (`salida/<pieza>/`) y lo que tu encargo diga expresamente. Si otra pieza está mal, apúntalo en tu informe.
- Un proceso pesado a la vez, prioridad baja (`nice -n 15`), Blender con `-t 3` y por CPU, menos de 1,5 GB por proceso; si quedan menos de 3 GB libres, espera. Cierra lo que arranques, por su PID.
- Nada de Unreal ni de git. No borres lo que no hayas creado. Los ficheros enteros, con Write; nada de editar por rangos de líneas.
- Si te hace falta un navegador, solo el de CPU: `python D:\dev-tools\consumo\navegador_ia.py`. Nunca Edge.
- Fotos con derechos: se miran (copias en tu carpeta del scratchpad `D:/dev/tmp\<pieza>`, User-Agent `map-research/1.0`) y no se meten en el proyecto ni en las texturas. Prohibido historicaerials.com (la mira solo la sesión principal) y Google (Maps, Street View, Earth).
- El informe final, corto: qué has cerrado, qué queda y por qué, qué no se parece aún a la foto, sin suavizarlo.
