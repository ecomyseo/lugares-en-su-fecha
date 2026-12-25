# Pieza «kearny»: el final del paseo (de Quincy a Kearny)

Se rehace con `python -X utf8 salida/kearny/gen.py` (`comunk.py`, `torres.py`, `casas.py`). Cotas b = altitud real; alturas de tejado del láser (`tejados.npz`) donde el edificio sigue en pie.

Fotos: **P79** = `referencia/usuario/54705032815_cd8632e91f_o.jpg` (Jon Porter, 1979); **W-N**, **W-S**, **W-O** = Tim Welsh, mayo de 1983 (acera norte, acera sur, obras);
**G83** = `opensfhistory_wnp72.8815.jpg` (derribo de Fireman's Fund); **H81** = HAER CA-12-4 (1981).

## Hartford, 650 California (s 632,6-671,6; t 16,1-55,3)
- Cara de 39 m: machones de esquina de 0,9 m y **12 huecos** de 3,1 m (W-S). Cuatro caras iguales.
- Base (foto del 3-08-1979 desde Kearny): seis huecos altos entre pilares hondos (uno cada dos ventanas) hasta 27,6, faja maciza 27,6-30,4 (donde se sujetan las astas de `carteles`), planta de ventanas con nervios hasta 33,9 y remate a 34,6.
- Fachada de Kearny del 601: paño de placas beis del banco (plano s 703,2), faja de granito moteado volada, dos pies verde negro y jardinera (misma foto).
- **32 filas de 3,87 m** hasta 158,4; coronación hasta 164,4; azotea y casetones del láser (163,3 a 180).
- Pieza: boca abocinada de 2,6 x 3,07 y vidrio de 2,06 x 2,17 a 46 cm de fondo (W-S). Blanco de cuarzo #e4e1d8, carpintería de bronce #4a4036, visillos al azar.

## International Building, 601 California (s 665,9-704,7; t -45,3 a -10,9)
- Alzado de poniente (W-N), de izquierda a derecha: esquina en diente de sierra 2,4 m | machón oscuro 1,7 | paño ancho (3 placas de antepecho, 9 lunas) | eje 5,6 con balcones angulares oscuros | paño ancho | machón | esquina.
- Plantas de 3,85 m: ventana de 2,12 y antepecho volado de 1,73. Ático retranqueado de 109,6 a 113,1; losa volada 2,1 m con puntas blancas cada 2,25 m.
- Casetón de celosía blanca (8 x 5 ojos) de 114,1 a 121,5 (W-N; láser 121,5) y antena.
- Antepecho #d8d3c8, oscuro #474c5b, vidrio con visillo (verde agua en las fotos).
- Planta baja: vestíbulo de vidrio retranqueado y pilares de granito. **Sin foto**: sobrio.

## Cuerpo bajo y terraza (s 647-666; t -45 a -12)
- Volumen pardo oscuro #4d4042 con un ventanal alto y dos rampas inclinadas (W-N). Cubierta a 33,96 (láser, donde `plaza` posa las sombrillas) y cuerpo a 36,45 bajo la tercera.
- Damero de rombos, barandilla, jardineras, cinco mástiles blancos sin paño (W-N).

## Pacific Mutual, 600 California (s 672,2-705,5; t 14-60)
- Planta baja alta y **6 plantas de 3,6 m** (P79: «seis plantas»), coronación a 48. Plaqueta beis #c4b49a con tiras corridas; poniente gris oscuro #5d5e63 (P79, W-S).
- Planta baja: granito oscuro, lunas y marquesina corrida. **Sin foto**: sobrio.

## Fireman's Fund, KE-1 (s 727,6-744 con ala a 750,8; t 14,2-45)
- Basamento de sillería clara con arcos de medio punto (G83), portada con pilastras y frontón partido a California, tres plantas de ladrillo #8d4c3c con guillotinas y claves, esquinas de piedra, cornisa y peto.
- Torre sobre la esquina suroeste: ático de ladrillo, cuerpo del reloj de 5,5 m con cuatro esferas y corona de laurel, balaustrada, linterna ochavada de arcos, cúpula granate, linternilla, aguja, bola y veleta de cruz (hasta unos 56,5 m de altitud, 42 sobre la acera).
- Las esferas marcan las cuatro (hora del juego).
- **Movido**: el contorno de la aérea quedaba 7 m dentro de la línea de California y 3,5 m dentro de Kearny; se lleva a la línea de fachada (inclinación de la foto aérea).

## KE-2 a KE-5
Contornos de la aérea de 1981 llevados a la línea de calle; ladrillo o estuco, guillotinas, cornisa sencilla. Alturas de la aérea. **Sin foto**: color y vanos supuestos. KE-5 recortado a t 53,2 (el resto lo ocupa un edificio de `fondo`).

## Bank of America, 555 California
- Huella oficial con sus dientes de sierra, granito #553b38, 51 plantas de 4 m desde 25 m, remate escalonado hasta 250. Planta baja de pilares y vidrio, y podio de granito hasta la línea de calle.

## Lo que no se hace aquí
- Banderas y astas inclinadas del Hartford: ya las pone `carteles` (NU-005). Sombrillas y sus mesas: `plaza`.
- `fondo` no tiene ninguno de estos edificios (lo dicen sus notas): no hay que quitar nada.

## Versión 4 (25/12/2026)

- 601 California: lunas verde agua con material propio `kearny_vidrio_601` (Tim Welsh, mayo de 1983).
- `comprobar.py` admite las ranuras propias de `materiales.json`.
- Nivel 0: 200.154 triángulos, 154 sobre el tope (el material no añade triángulos).

## Versión 5 (25/12/2026)

- Triángulos dentro de tope: 198.282 / 46.359 / 9.996.
- Nivel 2: el Hartford pasa a fajas de vidrio y doce montantes; las esquinas y balcones del 601 y el fuste del 555 se simplifican.
