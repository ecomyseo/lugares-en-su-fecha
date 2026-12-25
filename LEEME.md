# Lugares en su fecha

*[English version](README.md)*

Lugares reales reconstruidos como eran un día concreto alrededor de 1981, para pasear por ellos en el navegador. Cada edificio, árbol, jardinera, cartel y orilla se coloca a partir de fotos aéreas de la época, fotos a pie de calle, terreno medido con láser y registros públicos. Lo que no tiene prueba queda apuntado como dudoso, no se da por cierto.

| Lugar | Fecha que se ve | Carpeta |
|---|---|---|
| San Francisco: California Street, Nob Hill, St. Mary's Square y Chinatown | Sábado 6 de septiembre de 1980 | [`san-francisco-1980`](san-francisco-1980) |
| Houston: Hermann Park, el lago McGovern, el zoo y el Museo de Ciencias Naturales | Sábado 17 de octubre de 1981, 16:00 | [`hermann-park-1994`](hermann-park-1994) (la carpeta conserva su primer nombre) |
| Brooklyn: el parque John Paul Jones y el puente de Verrazzano | 1980 | [`verrazano-1980`](verrazano-1980) |
| Nueva York: Central Park, la zona de la terraza de Bethesda y el lago | Sábado 24 de octubre de 1981 | [`central-park-1981`](central-park-1981) |

## Cómo abrir un lugar

Hace falta un ordenador con tarjeta gráfica, un Chrome o Firefox reciente y [Node.js](https://nodejs.org) 18 o posterior. No hay que instalar nada más.

1. Descarga el repositorio (botón verde **Code**, **Download ZIP**, unos 2 GB) o clónalo con `git clone --depth 1`.
2. Abre un terminal en la carpeta y ejecuta una de estas órdenes:

   ```
   node motor-web/servidor.mjs san-francisco-1980/web 8124
   node motor-web/servidor.mjs hermann-park-1994/web 8126
   node motor-web/servidor.mjs verrazano-1980/web 8125
   node motor-web/servidor.mjs central-park-1981/web 8127
   ```

3. Abre la dirección que aparece, por ejemplo `http://127.0.0.1:8124/`.

En Windows basta con hacer doble clic en `jugar_web.bat`, dentro de la carpeta `web` de cada lugar.

**Mandos:** clic para mirar, `W A S D` para andar, `Mayús` para correr, `F` para volar, `M` para el plano con los lugares emblemáticos (al pulsar uno se viaja allí), del `1` al `9` para las vistas preparadas, `J K L` para bajar la calidad y `H` para la ayuda.

## Qué hay aquí

- `motor-web/`: el motor (three.js) y las herramientas que preparan los modelos para el navegador, calculan la luz y comprueban que ningún árbol contradiga las fotos de la época.
- `<lugar>/web/`: el lugar terminado, listo para abrir.
- `<lugar>/tools`, `blender`, `salida`: los guiones que generan el suelo, los edificios, los árboles y lo demás.
- `<lugar>/datos`: las pruebas. Listas de árboles con su especie y su prueba, notas de cada manzana y `dudas/` para lo que no se ha podido demostrar.
- `fotos/`: las fotos de referencia, por lugar y año. [`fotos/indice.csv`](fotos/indice.csv) recoge **todas** las fotos y vídeos consultados, con título, autor, año, licencia y enlace.

Las fotos y los vídeos con derechos de autor (vídeos domésticos, prensa, archivos privados) figuran en ese índice con su enlace, pero no como fichero, porque son de sus autores. Las libres están incluidas.

## Límites

- Los guiones de construcción esperan el repositorio en `D:/dev`, y algunos vuelven a descargar sus datos de base (terreno, aéreas, OpenStreetMap). Para pasear no hacen falta.
- `plaza-lafayette` trae solo guiones y datos: ese lugar se hizo para Unreal Engine y no tiene versión web.
- Es una reconstrucción de aficionados y sin ánimo de lucro. Los rótulos y nombres comerciales salen solo porque estaban allí en su momento.

Licencias y créditos: [LICENCIAS.md](LICENCIAS.md).
