> Desde el 25/12/2026 el escenario es el 17 de octubre de 1981: manda `datos/cambios_1981_edificios.json`. Lo que diga 1994 o 1995 más abajo es de la versión anterior.

# Monumentos, fuentes y esculturas

Se rehace con `python gen.py` (o `python gen.py nombre_de_malla`) en esta carpeta.

## ESTADO v1
Arco y estatua de Sam Houston con glorieta; fuente Mecom; columnata Mecom-Rockwell; plaza «Cancer, There Is Hope»; Dick Dowling; casa de troncos de los pioneros; Garden Center con su verja, el anexo en U y el murete de plantas perennes; pabellón de Taipéi; monumento a George Hermann; portada, casa de té y faroles del jardín japonés. 252.000 / 89.000 / 37.000 triángulos por nivel (por encima de los 80.000 del plan en el nivel cercano; 91.000 son del jinete).

El agua de las fuentes es la superficie `monumentos_agua`; los chorros los pone el motor (bocas de Mecom: centro y ±20 m a lo largo del eje, a 1,3 m sobre el suelo).

## Pruebas
- Arco y jinete: trazados sobre Commons «Sam Houston Monument in Hermann Park (cropped) (1).JPG» (2013; no copiada); medidas de https://en.wikipedia.org/wiki/Sam_Houston_Monument
- Mecom: ortofoto de 1995 y Commons «Mecom Fountain (41913).jpg».
- Columnata: 20 columnas del teatro de 1923, montadas en 1968 (*Houston History*, vol. 7, n.º 2).
- «Cancer, There Is Hope»: dedicada el 16/5/1993, así que entra (https://en.wikipedia.org/wiki/Cancer,_There_Is_Hope).
- Dowling: uniforme, prismáticos y mano en el sable (https://en.wikipedia.org/wiki/Statue_of_Richard_W._Dowling).
- Jardín japonés: inaugurado el 4/5/1992; entrada junto a la plaza del obelisco; cuatro faroles, dos de ellos de nieve (https://en.wikipedia.org/wiki/Japanese_Garden_(Houston)).

- Garden Center (401, -37) y pabellón de Taipéi (486, -141): ortofotos de 1983 y 1995 y fotos de Paul Hester en *Cite*, primavera de 1983 (no copiadas). La identificación del pabellón es probable, no segura.
- Monumento a Hermann (-460, -708): la plazoleta se ve en 1983 y 1995; estatua y fuente, por Stephen Fox en *Cite*, 1983.

## Supuesto
- Cara norte del arco (igual que la sur), relieve del friso, reparto del nombre, escalinata norte.
- Bordillos de la glorieta.
- Perfil y rótulo de Mecom en 1994 (se alteró en 2016).
- Altura y diámetro de la columnata.
- Templete, laberinto y posturas de las ocho figuras de la plaza del cáncer.
- Orientación de Dowling (mirando al norte) y sus rasgos.
- Casa de los pioneros entera y la construcción en U de (287, 9).
- Colores del pabellón de Taipéi; alturas y colores del Garden Center; sitio del murete, la palmera y la estatua blanca.
- Vaso, pedestal, orientación y rasgos del monumento a Hermann.
- Posición y forma de la portada, la casa de té y tres de los cuatro faroles.
- Pabellón de la amistad: no se pone, su posición en 1994 no está probada.
