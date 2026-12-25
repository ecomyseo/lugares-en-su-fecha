# Crítica de los ocho tramos (24/12/2026)

Se han cargado los 1280 objetos de `datos/inventario/*.json` y cruzado con `tools/geo.py` (sin identificadores repetidos). Se han abierto la HAER CA-12-4 de 1981 (con recortes a tamaño original), la foto de Grant de 1982 y la diapositiva de Roger Puta de la garita.
No se han abierto todas las fuentes de los ocho tramos. No se ha corregido ningún inventario.

## Gravedad alta

### A1. The Morsehead (SA-005) está unos 270 m fuera de su sitio
- Prueba: su polígono cae en s 110 a 136, **t +239 a +250** (x −193, y 225). `lista_base` 201006.0006767 (1001 California, 1914) da s 110,8 a 136,9, **t −31,6 a −10,2**.
- Hacer: rehacer el polígono con la huella 201006.0006767. Sin esto queda un hueco en la esquina suroeste de Mason.

### A2. El garaje de la plaza (PZ-126) es un «edificio» de 10 m que tapa la plaza
- Prueba: polígono s 610 a 672, t −97 a −13, `alto_m` 10. Dentro caen decenas de árboles de la plaza (PZ-050 a PZ-087 y más).
- Hacer: antes de construir, tratarlo como podio bajo rasante: la cubierta es la cota de la plaza, que baja hacia Kearny. Solo se levantan las caras que quedan a la vista.

### A3. La garita de Powell está dos veces y con colores opuestos
- CA-GAR-001 (calle): verde muy oscuro #1f3a2c, `seguro: true`, apoyada en fotos en blanco y negro. PS-019: granate #5a1a22 y crema-tostado con tejado de cobre.
- Prueba: la diapositiva en color de Roger Puta (1967, `referencia/sur_alto/3_of_Not_Your_Typical_..._26359375264_.jpg`) es granate con montantes crema. La HAER de 1981 no da color.
- Hacer: borrar CA-GAR-001 y quedarse con PS-019 (color probado en 1967, no en 1980).

### A4. Dos juegos de farolas en la acera sur, de Taylor a Powell
- SA-096 a SA-100 (brazo curvo, s 11, 46, 82, 158, 232, t −8,9) y CA-FAR-010, 012, 014, 015, 017, 003 (s 18, 90, 130, 165, 210, 262, t −9,8) se intercalan: saldrían farolas a 7 m unas de otras (158/165).
- Además, los postes SA están en t −8,9, dentro de la calzada (bordillo en ±9,3).
- Hacer: una sola serie. Ninguna tiene posición probada salvo CA-FAR-003 y la de la garita. CA-FAR-001 y FM-165 son la misma farola (0,2 m); CA-FAR-004 y PS-022 están también en el cruce de Powell y hay que casarlas.

### A5. Duplicados entre `calle` y los demás tramos
- Con menos de 3,5 m: **63 parquímetros**, unos 70 pares de árboles, 8 semáforos, 6 señales, 5 farolas, sirena, mástil de Canlis (CA-MAS-001 y FM-162), tapa y garita. El rótulo Fairmont/Tonga sale dos veces a 8 m (CA-ROT-001 en s 245, FM-163 en s 237).
- Vías, aceras, calzada y pintura están repetidas en CA-VIA/CA-ACE/CA-PIN frente a PS-050 a 065, SG-090/091, SA-094/095 y FM-171, con raíles en t distintos (SG a ±1,8; calle a ±1,55).
- Faroles de dragón de Grant: hasta tres por esquina (CA-DRA, SG-031 a 034, IG-SM129), con alturas de 5,5, 6 y 6,5 m.
- En 31 pares de árboles no coinciden `en_1980` o la altura: CA-ARB-014 dice «no» donde PS-029 dice «sí»; CA-ARB-005 y 006 «dudoso» donde PQ-130 y 129 dicen «sí».
- Hacer: fijar un dueño por tipo antes de dibujar el plano. Propuesta: calzada, vías, pintura y parquímetros de `calle`; árboles, garita, rótulos y mástiles del tramo del edificio; eliminar el resto.

### A6. Huecos que la propia foto de 1981 enseña
- **Coches aparcados**: solo 6, entre Mason y Powell, más dos tranvías. La foto muestra las dos aceras llenas; Taylor a Mason y Powell a Kearny quedarían vacías.
- **Gente**: ningún objeto. Hay viajeros en los estribos y peatones (1981 y 1982).
- **Fondo de la calle hacia el este**: faltan el puente de la bahía (torre y tablero), la torre rotulada «MUTUAL BENEFIT» y «GW», la torre blanca de bandas verticales del centro y el caserío hasta el Embarcadero. Es lo más visible al bajar por California. Solo constan como fondo 555 California y las torres del tramo de la plaza.
- Hacer: añadir un inventario de fondo (siluetas) y uno de vehículos y gente.

### A7. `seguro: true` apoyado solo en fuentes posteriores a 1982
- `iglesias`: 50 de 51 (fuentes de 1993 a 2026). `sur_alto`: 10 de 10 (LiDAR de 2010 y fotos de 2009 a 2016). `stockton_grant`: SG-004, 014, 016, 090, 091, 092. `powell_stockton`: PS-003, 004, 006, 015. `mansion`: FM-097 y FM-169. `parque`: PQ-028 a 030. `plaza`: PZ-113.
- El año de obra prueba que el edificio existía, no su aspecto, sus puertas ni sus colores.
- Hacer: separar «existía» (seguro) de «fachada o detalle» (no probado) o bajar a `false`. SG-090/091 (vías con fuente de 2013) se sustituyen por las de `calle`.

## Gravedad media

### M1. La sirena: dos objetos, y uno en la calzada
- CA-SIR-001 (t −10, 9 m) y PZ-112 (t −7,3, 15 m). Con el bordillo en −9,2, PZ-112 queda en mitad del asfalto.
- Es el «palo con altavoces» que pide el usuario y no tiene ninguna prueba de 1980. Además el encargo lo sitúa «en la entrada»: conviene preguntarle o mirar la aérea de 1981 antes de fijarlo.

### M2. El Stanford Court sí sale en 1981
- `sur_alto` dice no haber visto ninguna foto de 1979-1982 de su acera. En el borde derecho de la HAER CA-12-4 se ve un edificio almohadillado con bandera de EE. UU. en asta inclinada, una segunda asta, una farola de cabeza cobra y hiedra.
- Hacer: identificar si es el Stanford Court (por posición lo parece) y, si lo es, subir SA-070 y revisar SA-071/072 y SA-100.

### M3. Pacific Mutual (PZ-133) y Hartford (PZ-132) se solapan 261 m²
- PZ-133 llega hasta t 99 y es un volumen sin imagen. Hacer: recortarlo a su parcela.

### M4. Objetos dentro de un edificio
- CA-DRA-003 y CA-SEM-019 (s 575, t −10) caen dentro del Sing Fat (SG-010); los de `stockton_grant` están en s 577,6, t ±9,5.
- El resto de casos (terraza del Masonic, mástiles de cubierta, relieves) es correcto.

### M5. Calle en blanco sobre KSFO
- Ningún tramo inventaría la emisora KSFO, que según https://theradiohistorian.com/ksfofrmt.htm tenía estudios en un anexo del lado este del Fairmont desde 1955 «más de dos décadas».
- La página no dice cuándo se fue ni habla de rótulo exterior: comprobar si en 1980 seguía y qué se veía. No poner nada sin foto.

### M6. Rótulos, neones y publicidad muy por debajo de lo que habría
- Hay unos 30 rótulos; en Chinatown varios son «dudoso» y los bajos comerciales de Grant y California no tienen ninguno identificado. No se ha consultado una guía de calles de 1980 (Polk).
- En la HAER se ve además, junto a la garita, un cartel de aparcamiento (PS-009, del que solo se lee «HERE'S…») que se puede sacar mejor del original de Library of Congress.

### M7. Parque: árboles «seguros» con fuentes de 1960 y 2015
- PQ-103 y siguientes se apoyan en una aérea de c. 1960 y una foto de 2015; no hay nada de 1979-1982. Los bancos combinan fotos de 1964/1974 con geometría actual: la posición uno a uno no está probada.
- Hacer: la sesión principal debe contrastar parque y plaza con la aérea de 1981.

## Gravedad baja

- CA-ROT-002 (COGSWELL COLLEGE Est. 1887) está en `seguro: false` y se lee entero en la HAER de 1981.
- CA-PAR-001 queda en el eje de la vía (t +2) y es de forma desconocida: no dibujarlo como poste.
- Parquímetros en t ±8,1 y −9,1, apenas dentro del bordillo: llevarlos a la acera.
- `lista_base` 849 y 843 Mason (1917), detrás de 1001, no están inventariados; se asoman a Mason. 720 Stockton es de 2001 y está bien que no esté.

## Edificios sin foto de cerca con la que construirlos

| Edificio | Situación |
|---|---|
| 790 California (SG-001) | ninguna foto |
| 770 California (SG-002) | ninguna foto |
| 851 California (PS-010) | ninguna; solo una medianera atribuida |
| 105 Miles (PS-002) | ninguna |
| 1021 California (SA-004) | fachada no vista |
| Pacific Mutual, 600 California (PZ-133) | ninguna imagen; altura inventada de relleno |
| 1001 California (SA-005) | solo tras andamios (2016) |
| Masonic Temple | una sola foto, de 2012, con añadidos |
| Capilla de Gracia y costado sur de la catedral | sin foto de época |
| Stanford Court, entrada y cúpula | sin foto (solo el borde de la HAER) |
| Fachada de Mason del Fairmont y la mansión | ninguna de 1979-1982 (hay HABS 1940 y modernas) |

Por orden de importancia (dan a California): 790, 770, 851, Pacific Mutual, 1021 y 1001. Probar KartaView de nuevo, OpenSFHistory (solo mirar), el inventario de 1976 de planificación y Splendid Survivors.
