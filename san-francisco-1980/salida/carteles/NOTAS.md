# Carteles

Se repite con `python -X utf8 salida/carteles/gen.py`; se comprueba con `verificar.py`. `ver_carteles.py` pinta vistas con muros de huella (antes, `suelo_ref.py`).

- Todos los rótulos están dibujados en código (`gen.py`, `lib.py`); ninguna foto se usa como textura. Tipografías instaladas en Windows.
- Mallas `carteles_<zona>` (1980) y `carteles_<zona>_antes` (lo que ya no estaba en 1980: campaña de KSFO, licorería, garaje del 875 entero y banderolas viejas de Grant). El montaje decide si se encienden; el indio, la A con alas y ROLLS van en `carteles_garaje_antes`.
- `puestos.json`: qué identificador está en qué malla y cuáles se han dejado a otra pieza (arquitectura, o ya puestos por mobiliario) y por qué.
- Rótulos nuevos de las fotos del usuario: `datos/rotulos/nuevos.json`.
- Fuentes miradas (con derechos, solo para mirar): sfinfilm.com (70scalifoneuse.jpg, crestflyingause.jpg), la foto de KSFO del usuario, HAER CA-12-4 y `referencia/usuario/` (agosto de 1979 y Sing Chong hacia 1979-1981).
- Dudas en `datos/dudas/carteles.json`.

## v5

- Repaso foto por foto en `INVENTARIO_FOTOS.md`.
- Coordinación con `fairmont`: la marquesina de Canlis' va en s 230,3-233,9 y su puerta es el hueco de s 233,5 de `anexos.basamento`; el rótulo Tonga va en s 258 con los brazos a la fachada de t 15,5. La puerta de s 220 queda sin toldo.

## v6

- Entrada del Mark sobre el pórtico diagonal; banco en s 703,2; letras de la torre según `old_st_marys/placa_torre.json` (si cambia, repetir `gen.py`).
- `apoyos.py` busca rótulos sueltos o tapados contra la geometría vecina.
