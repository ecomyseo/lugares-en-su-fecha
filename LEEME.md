# Lugares en su fecha

[English](README.md) · [Lugares, capturas y fuentes](LUGARES.md) · [Fotografías de archivo](fotos/README.md) · [Licencias y créditos](LICENCIAS.md)

Pasea por barrios y parques estadounidenses de 1980 y 1981. En Boston puedes cruzar Commercial Street, subir a Copp’s Hill Terrace y mirar desde el campo hacia el USS Constitution. En Houston puedes comparar el mismo punto del parque en dos épocas. Las fotografías y los planos que guían la reconstrucción tienen fechas y niveles de detalle distintos. Las [fichas de cada lugar](LUGARES.md) indican dónde quedan dudas.

![Puopolo Field y el puerto de Boston, captura del juego](capturas/boston.png)

## Cómo jugar

En un ordenador con [Node.js](https://nodejs.org/) 18 o posterior y un navegador compatible con WebGL 2, descarga el ZIP desde el botón **Code** y descomprímelo completo, o clona el repositorio con `git clone --depth 1`. Reserva varios gigabytes para los datos. El juego incluye Three.js y los escenarios ya montados.

En Windows puedes hacer doble clic en `jugar_web.bat` en la carpeta `web` de la ciudad. También puedes abrir un terminal en la raíz y ejecutar una de estas órdenes. Abre en el mismo ordenador la dirección que aparece en el terminal. Mantén el servidor abierto mientras juegas. Al terminar pulsa **Ctrl+C**.

| Lugar | Fecha inicial | Orden |
| --- | --- | --- |
| [Boston, North End](boston-1981) | 4 de julio de 1981 | `node motor-web/servidor.mjs boston-1981/web 8129` |
| [Nueva Orleans, Lafayette Square](plaza-lafayette-1981) | 17 de octubre de 1981 | `node motor-web/servidor.mjs plaza-lafayette-1981/web 8130` |
| [San Francisco, Nob Hill y Chinatown](san-francisco-1980) | 6 de septiembre de 1980 | `node motor-web/servidor.mjs san-francisco-1980/web 8132` |
| [Brooklyn, John Paul Jones Park](verrazano-1980) | 27 de octubre de 1980 | `node motor-web/servidor.mjs verrazano-1980/web 8125` |
| [Houston, Hermann Park](hermann-park-1994) | 17 de octubre de 1981 | `node motor-web/servidor.mjs hermann-park-1994/web 8126` |
| [Houston actual](hermann-park-hoy) | Mismo cielo inicial que en 1981 | Con el servidor anterior abre [la ruta de hoy](http://127.0.0.1:8126/hoy/) |
| [Nueva York, Central Park](central-park-1981) | 24 de octubre de 1981 | `node motor-web/servidor.mjs central-park-1981/web 8127` |

En Boston, por ejemplo, abre [http://127.0.0.1:8129/](http://127.0.0.1:8129/). Si un puerto está ocupado, cambia el número final. En Houston usa siempre el servidor de la carpeta histórica para que **O** funcione en ambos sentidos. La carpeta conserva el nombre original de 1994. Central Park conserva su montaje anterior.

## Mandos

- Haz clic para mirar. **W A S D** o las flechas sirven para andar. Mantén **Mayús** para acelerar. Sube y baja los peldaños caminando.
- **G** alterna entre físicas y paseo sencillo. Ambos respetan suelo y paredes. Con físicas puedes saltar con **Espacio**. **F** activa el vuelo libre o te devuelve al suelo. En vuelo subes con **Espacio** y bajas con **C**.
- **Q** abre el calendario de los cinco recorridos actualizados. Elige la fecha y la hora local y pulsa **Aplicar y dejar fijo**. Elige el ritmo y pulsa **Iniciar reloj** para avanzar. **Detener reloj** fija la nueva hora. **Cielo inicial** recupera la luz original. La fecha afecta a los astros, la iluminación y las sombras. El mobiliario y la meteorología no cambian de época.
- **H** muestra la ayuda, **M** abre el plano y las teclas **1** a **9** llevan a vistas preparadas. **V** abre la fotografía aérea cuando hay una disponible. Su fecha figura en el visor.
- **J K L** ajustan la calidad. **Ñ** usa la resolución nativa y **U** activa FSR 1 en calidad ultra. Si hay problemas de memoria, prueba la dirección con `?ligero=1`.
- En Houston, **E** permite subir al tren. **O** alterna entre los dos montajes.

## Datos y fuentes

El [motor web](motor-web) usa Three.js. Cada carpeta `web` contiene datos preparados para jugar. Los generadores y las herramientas de construcción pueden depender de Blender, Python, datos externos y los directorios locales del proyecto. La primera zona de Lafayette para Unreal se conserva como material de desarrollo separado de la versión navegable.

El [índice de fotografías](fotos/indice.csv) incluye la descripción, la fecha, la autoría o el archivo, las condiciones de uso y el enlace disponible. La columna de fichero identifica las copias incluidas. Las demás referencias remiten al sitio de origen. Las capturas del juego están en [capturas](capturas). Las imágenes de Google Earth y Street View se consultan en sus respectivos visores.

Proyecto de aficionados sin ánimo de lucro. Se conservan las condiciones de cada recurso. Consulta los [créditos](LICENCIAS.md) antes de reutilizarlo.
