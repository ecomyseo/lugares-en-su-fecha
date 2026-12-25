# Pieza `mark_stanford`: Mark Hopkins y Stanford Court

Guiones: `gen.py` (lo rehace todo) con `comun.py`, `mark.py`, `stanford.py` y `entorno.py`. `--rapido` salta la oclusión.

## Medidas

- Plantas: huella oficial y láser (`tejados.npz`). Torre del Mark: rectángulo de 25 x 18 m girado 45°, faldón hasta 160,8 m; alas a 139 m; salones a 94,6 m; franja de Pine a 82 m. Stanford: anillo a 106-107 m, patio de 26 x 40 m.
- Alturas y vanos del Mark: `2009-0722-MarkHopkinsHotel_upright_.jpg` (perspectiva corregida, 26,4 px/m; z = 87 + (2290 − y)/26,4). Sobre el láser el antepecho de la torre da 155 m y el de las alas 139 m: coinciden.

## Fichas de fachada

### Mark Hopkins
- **Frente diagonal (25 m, mira al noroeste).** Ocho columnas de guillotinas (−7,65; −4,75; −3,35; −0,7; 0,68; 3,33; 4,75; 7,6 m del eje) y dos rendijas a ±9,3; doce filas cada 3,25 m desde 99,25 m. Arriba: fila de parejas, tres grupos de dos arcos de doble altura (142,35 a 147,9 m), faja de medallones (149), mirador acristalado (149,85 a 152,8, vidrio verde azulado), escudos, antepecho (155) con pináculos y tres lucarnas con gablete (hasta 160); mástil hasta 175 m. Foto 2009.
- **Pórtico (13,2 m, sale 1,1 m).** Tres arcos de 2,9 m con arranque a 93 y clave a 94,45; entablamento; seis ventanas con reja (96,2 a 97,95); crestería (99,4) y pináculos; dos hornacinas con jarrón. Foto 2009.
- **Ala de California (30 m) y ala de Mason (30 m).** Cuatro ventanales en arco de 2,5 x 6 m con arquivolta y columnillas, ventana pequeña con jardinera entre ellos; dos fajas; planta 2; diez filas (pareja sobre cada arco, sencilla entre arcos); cornisa a 132; dos plantas de terracota con pilastras; antepecho a 139 con balaustrada. El número de ejes sale de la foto en escorzo: **aproximado**.
- **Colores:** ladrillo `#b7a68c`, terracota `#ddd6c2`, carpintería `#d9d4c2`, granito `#57554f`, patio `#8c4a3a`.

### Stanford Court
- **California (58 m).** Desde la esquina de Powell: columna de pabellón, sencilla, trío, sencilla, tres parejas, sencilla, pareja, columna de pabellón; puerta cochera (7,6 m, eje en s 250,8) con balcón de piedra sobre ménsulas. Nueve filas de 3,2-3,4 m más ático; faja a 84,45 y 101,15; cornisa volada de 1,25 m con canecillos a 105-106; cadenas de sillares en esquinas y pabellones; basamento rayado. Foto 2013.
- **Powell (68 m).** Dos miradores curvos de tres ventanas, ocho ejes centrales con una planta de arcos. Foto 2013 (en escorzo: ejes **aproximados**).
- **Oeste, sur y patio.** Sencillas; no hay foto.
- **Colores:** estuco `#c2a47c`, piedra `#c9ad85`, cornisa `#cfb58d`, carpintería `#4a4238`.

### Vuelta de arreglo (diapositivas de 1974 y HAER de 1981)
Colores y entrada corregidos con `sfm005-01292` y `01294`; tejadillo con cupulita junto a la esquina de Powell (z2-027), chimeneas escalonadas y repisas del ático (HAER). Las plantas (`plantas.json`) las pone `vegetacion`. Comprobaciones: `comprobar.py`.

## Muros
Powell: sillería `#6f6b66` con verja; Pine: sillería `#57575a` de 70,4 m con torrecilla en s 228 (foto de KartaView 3637451) y encima el cuerpo de hormigón beis (76 m).

## Lo que es de otra pieza
Banderas, marquesina blanca de tres arcos, letreros, placas de la puerta, escudos y «STANFORD COURT» los pone `carteles`; aquí no se duplican.

## No puesto a propósito
Toldo negro del lado este (SA-057) y toldillos rojos del Stanford (SA-074 y SA-075): solo salen en fotos de 2013-2016. Bandera de la torre (SA-048): sin foto de la época mirada.

## Revisión de fachadas (25/12/2026)

- **Mark Hopkins** (sfm005-01292 y 01294, 1974): guillotinas 6 sobre 1 con visillo abajo, dinteles de ladrillo a sardinel, ladrillo pardo grisáceo (`#998f85`) y carpintería parda;
  pórtico en terracota blanca con templetes en los machones, columnillas, rejas tupidas y friso con agujas; dos hornacinas con jarrón, escudo y jardinera de hierro (sin flores).
- **Stanford Court, puerta cochera:** rehecha con una captura actual del usuario (solo forma): cuerpo blanco almohadillado, gran arco de dos roscas (clave a 82 m), cuatro volutas,
  balcón a 83,9 y segunda balaustrada a 86,3, pilares de granito con farol. Sin toldo ni letrero. Las banderas y letreros son de `carteles`.
- Tope de triángulos subido a 280.000 / 70.000 / 14.000 (encargo: hasta un 35 % más). Ahora 252.535 / 59.252 / 11.166.

## Segunda ronda (25/12/2026)

- Listeles del Stanford con extremos propios (la sombra horneada se queda en el primer palmo) y cortados bajo el pórtico y las cadenas.
- Frente de California: sueltas de dos hojas verticales y grupos con travesaño bajo (captura actual). El ritmo estrecha-ancha-estrecha del trío ya estaba.
- Nivel 2: ventanas delante del paño y boca oscura del arco.
- Muro de sillería del extremo de Powell a California: estaba del revés; girado en `entorno.py`.
