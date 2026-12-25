> Desde el 25/12/2026 el escenario es el 17 de octubre de 1981: manda `datos/cambios_1981_edificios.json`. Lo que diga 1994 o 1995 más abajo es de la versión anterior.

# Coches aparcados (sábado 15/10/1994)

`python -X utf8 salida/vehiculos/gen.py`, después `mobiliario/gen.py`, `gente/gen.py` y `python -X utf8 salida/vehiculos/comprobar.py` (choques de las tres piezas; si cambian árboles u otras piezas, repetir).

## Qué hay
- 143 coches instanciados: berlina de los noventa, compacta, berlina cuadrada de los ochenta, utilitario de tres o cinco puertas, monovolumen, todoterreno, camioneta y un taxi Yellow Cab. Tres niveles de detalle.
- Posición y orientación: anotadas a mano sobre la ortofoto del 23/01/1995 (`gen.py: plazas()`). Prueba: `lamina_coches.jpg`. `huellas.json` guarda la posición en la ortofoto y la final (se mueven como mucho 1,75 m para no chocar). Una plaza descartada (`descartados.json`).
- Carrocerías genéricas modeladas por secciones (`coches.py`), sin marcas. Las de San Francisco son de los sesenta y setenta y no se han usado.

## Supuestos
- El modelo y el color de cada coche (la ortofoto es infrarroja: solo se usa si era claro, medio u oscuro) y hacia qué lado mira.
- La foto es de un lunes de enero: un sábado de octubre a las 16:00 habría seguramente más coches.
- El sitio del Yellow Cab. Matrículas sin número real (Texas no usaba vocales) y sin el dibujo exacto de 1994.

## Sin hacer o sin comprobar
- Calles con coches que no se distinguen bajo el arbolado (Golf Course Drive junto al zoo, naves del golf) y coches en marcha: fuera.
- No se ha visto dentro del motor.
