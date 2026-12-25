# Mansión James C. Flood (Pacific-Union Club), 1000 California: ficha y notas

Se rehace todo con `python -X utf8 salida/mansion/gen.py`. Coordenadas de calle (s, t); cotas en metros sobre el mar.

## Fuentes

- **HABS 1940** (`James_Flood_Mansion_San_Francisco_.jpg`, `...Main_Entrance...tif`, `...Detail_of_Fence...tif`, dominio público): formas, recuentos, verja y pilar.
  Con la primera se ha resuelto la cámara (`cam.py`, residuos de pocos píxeles) y de ahí salen las cotas.
- Fotos de 2008 a 2021 (`James_C._Flood_Mansion_in_July_2021`, `Pacific-Union_Club.jpg`, `..._San_Francisco_3/4`, `...from_California_St_and_Mason`): color, escalinata, farolas, lado oeste, jardines.
- Láser (`datos/base/tejados.npz`): cubierta 107,2; alas 99,1; pórtico 98,7; chimeneas 110.
- Diapositivas de 1971 y 1974 (sfm005-00851 y 01291): de ellas salen las alturas del cuerpo central y del pórtico. Las puertas de la terraza, tapadas por la balaustrada, son supuestas.
- No hay ninguna foto de 1979 a 1982: la fachada está protegida y no cambia entre 1940 y hoy (ver dudas).

## Cotas

| elemento | z |
|---|---|
| acera al pie de la escalinata | 87,85 |
| jardín junto a la casa | 89,0 a 89,3 |
| piso principal y suelo del porche | 92,1 (28 peldaños de 15,2 cm: 9, descansillo, 19) |
| hueco de la planta principal | 92,5 a 96,0, medio punto |
| entablamento del pórtico y terraza | 97,7 a 98,9; balaustrada hasta 99,95 (diapositiva de 1974 y HABS) |
| cuerpo central: ventanas pequeñas / arcos ciegos | 102,2 a 103,15 / 103,85 a 105,25 |
| imposta entre plantas | 97,6 a 98,6 |
| hueco de la segunda planta | 98,85 a 102,15; frontón curvo hasta 104,1 |
| hueco de la tercera | 104,35 a 105,7 |
| cornisa | 105,95 a 107,0; balaustrada hasta 108,45 |
| cornisa del cuerpo central | 107,0 a 108,1; balaustrada hasta 109,25 |
| cornisa y parapeto de las alas | 97,3 a 98,1 y 98,1 a 99,15 |

## Fachadas

- **Sur (California)**, s 83,5 a 117,9, t 31,45. A cada lado del cuerpo central **tres** vanos (s 86,4 / 90,1 / 93,7 y simétricos; contados en la HABS y en la foto de California con Mason,
  no dos como decía el informe). Cuerpo central sobre el pórtico (s 96,8 a 104,8, sale 0,65 m): tres ventanas pequeñas entre pilastrillas, tres arcos ciegos con clave y cornisa propia más alta.
- **Pórtico**, s 92,5 a 109,1, t 25,2 a 31,45: cuatro parejas de pilares cuadrados lisos al frente, uno exento en cada costado y pilastra contra el muro; pedestales de 1 m; entablamento con triglifos; terraza con balaustrada.
- **Este y oeste**, x = 117,9 y 83,5, t 31,45 a 72,25. Cuerpo sur: vanos en t 34,0 y 38,3. Cuerpo medio (tras el ala): t 44,6 / 48,4 / 52,2. Cuerpo norte: t 58,0 / 61,6 / 65,4 / 69,0.
- **Alas** (Polk): tramo recto de 9,85 m con dos vanos y pilastra almohadillada, y ábside segmental (centro s 78,4 y 123,0, radio 8 m) con tres vanos. Ventanas como las de la planta principal;
  parapeto macizo con un paño de balaustres sobre cada una.
- **Norte**: sencilla, mismo orden, con la ventana palladiana (apenas se ve desde la calle).
- **Ventana principal**: medio punto 1,45 x 3,5; pilastras; ménsulas; friso con dentellones, cornisa plana y clave. Guillotina de madera oscura con visillos.
- **Segunda**: 1,35 x 3,3 recta; pilastrillas, entablamento y frontón curvo con venera. **Tercera**: 1,2 x 1,35, cerco sencillo.
- Sillería lisa con junta, esquinas almohadilladas de sillares alternos, bloques de triglifo bajo los alféizares.

## Planta comprobada con el láser (`tejados.npz`, v3)

- Alas: s 70,6 a 131. No llegan a s 137: la verja de Mason está en s 135,6.
- Anejo norte: s 96,5 a 113,4 (antes acababa en 110,5).
- Césped delantero limpio; arriate solo tras la verja de California (foto de 1974). El del borde oeste (foto de hacia 1960) se quita.
- El césped se guarda sin oclusión horneada (`gen.py`): con ella salían manchones negros.
- Los pilares se hacen con caras planas: `torno` de cuatro lados redondea las normales.

## Verja

Pilar (HABS): basa 0,36, fuste de 0,62 con panel rehundido, collarino, capitel volado de 0,92 y bloque; 1,98 m. El de la esquina con Mason, 2,9 m (medido en la HABS; el inventario dice 2,5).
Murete: zócalo 0,30, sillar 0,35 y albardilla con bocel 0,20. Paño de bronce de 0,42 m con su tubo liso: módulo de 1,24 m (dos círculos estriados, roleos en S, acantos, capullos y cintas en ángulo), por instancias.

## Colores

| material | color | de dónde |
|---|---|---|
| arenisca | #93685a (variación ±6 %) | fotos modernas, algo más apagada para 1980 |
| carpintería | #4a352d | fotos modernas |
| bronce con pátina | #567262 | foto de 2009, más apagado (supuesto) |
| globo | #ece9dc | fotos |
| césped | #56702f | fotos aéreas |
| cubierta | #8c847a | aérea |

## Revisión de fachadas del 25/12/2026 (v5)

- Arenisca: #8e6a5a (antes #9a6a60, salía rosada) y molduras a juego; sustituye al valor de la tabla de colores.
- Estor crema en el medio punto de la planta principal (Highsmith 2008-2012; en 1980, sin prueba).

## Segunda ronda del 25/12/2026 (v6)

- `muro_cortado()`: en los niveles 1 y 2 el paño va 3,5 cm delante; la oclusión se hornea con la sillería del nivel 0 y salía negro.
- Pendiente: en el nivel 2 quedan franjas oscuras en las plantas altas.
