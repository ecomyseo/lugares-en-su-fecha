> Desde el 25/12/2026 el escenario es el 17 de octubre de 1981: manda `datos/cambios_1981_edificios.json`. Lo que diga 1994 o 1995 más abajo es de la versión anterior.

# Zoo de Houston a finales de 1994 (pieza `salida/zoo`)

ESTADO v1

## Rehacer

    python -X utf8 salida/zoo/gen/caminos.py
    python -X utf8 salida/zoo/gen/rotulos.py
    blender -b -t 2 --factory-startup -P salida/zoo/gen/animales_blender.py     (solo si cambian los animales)
    python -X utf8 salida/zoo/gen/modelados.py
    python -X utf8 salida/zoo/gen/zoo.py

`caminos.json`: paseos, plazas, patios y agua calcados de la aérea de 23/01/1995, de abajo arriba (césped, tierra, arena, plaza, senda, agua). La pieza no hace suelo ni árboles. El agua de las pozas pequeñas (flamencos, focas del zoo infantil, leones marinos) va en la propia pieza.
`huellas.json`: huellas y alturas usadas, con lo que difiere del inventario.

## Comprobado en la aérea

- Posición y forma de cubiertas: acuario, quiosco redondo, anillo de la concesión, puesto de comida este, Brown Center (ala y pirámide), naves de servicio, naves del lado oeste, felinos.
- Alturas: superficie de 2001 menos terreno (bajo arbolado no es fiable).
- Precios y horario del rótulo: ficha municipal de 1995-96 (ver `datos/investigacion/zoo.json`).

## Recalco del 25/12/2026

- Paseo oeste, lazo y ramales del suroeste, óvalo de los leones, foso curvo de los osos, patio de elefantes, jardín de flamencos, orilla oeste e islas del estanque de aves, casa de felinos (54 m) y parterre ovalado de la explanada: calcados de la aérea de 1995, con la de 1983 como apoyo.
- El estanque central pasa al eje x = 10.
- Quitada la tienda de regalos (solo constaba en el plano de 1999) y el pórtico de entrada.

## Supuesto

- Entrada: dos casetas de cobro sobrias, torniquetes y todos los rótulos (texto, tipografía y color). No se ha encontrado ninguna foto anterior a 1995; sin pórtico ni taquillas monumentales (Cite, 1983).
- Cubiertas largas junto al estanque (x -15 e x 39) y cobertizos al este (guepardos y elefantes): se ven en la aérea de 1995; su uso y altura son supuestos.
- Ancho y límites exactos del estanque central: lo tapan los robles.
- Fachadas, puertas y ventanas de todos los edificios; el ladrillo pardo es el del acuario y el Brown Center.
- Valla perimetral (altura 2,3 m, barrotes), cercas de corrales y barandillas.
- Jaulas, troncos, pasarela y casetas de Wortham World of Primates: la aérea solo deja ver manchas bajo los árboles.
- Fosos, rocas artificiales y muros de leones, osos y tigres.
- Faux bois de la pajarera de 1926: tocón, raíces y ramas genéricos.
- Zoo infantil de 1968: granero, casetas, corrales y piscina.
- Obra de los guepardos.
- Especies y número de animales en recintos sin especie documentada: rinoceronte, osos, camellos, antílopes, patos. Sin jirafas.
- Bancos y papeleras (cada 34 m en los paseos).
- Uso de las cubiertas sin identificar (casa de leones, casa de tigres, granero sur, cobertizos).
- Hospital Cooley: posición.

## Para la sesión principal

- El terreno de 2001 tiene montículos de 1 a 2 m dentro de algunas huellas (aves tropicales, casa de tigres, jaulas de primates) que tapan puertas: hay que aplanarlo en cada huella de `huellas.json` a su `cota_base`.

## Falta

- Fotos a pie anteriores a 1995 para comparar fachadas, entrada y rótulos.
- Bajo el arbolado denso del sur (y < -1040) y del zoo infantil los paseos no se distinguen en la aérea de 1995: siguen como estaban.
- Revisión cuadro a cuadro de 50 x 50 m (lo lleva la sesión principal en `datos/revision/`).
- Medir llamadas de dibujo y triángulos con `renderer.info`.
- Esculturas Brownie y Rolling Bear Cubs: sin situar en 1994, no se han puesto.

## Malla de los corrales y del perímetro

Simple torsión con rombo de 5 cm y alambre de 3,5 mm: textura con recorte alfa (`tex/torsion*.png`) sobre planos. En el perímetro se ha aplicado la misma malla sin prueba fechada. La cebra lleva UV y textura (`gen/cebra_blender.py`, 12.300 / 4.000 / 1.000 triángulos).
