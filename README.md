# Places on their date

*[Versión en castellano](LEEME.md)*

Real places rebuilt as they were on one exact day around 1981, and walkable in a web browser. Every building, tree, planter, sign and shoreline is placed from period aerial photographs, street photographs, laser terrain surveys and public records. Whatever has no evidence is written down as unproven instead of being presented as fact.

| Place | Date shown | Folder |
|---|---|---|
| San Francisco: California Street, Nob Hill, St. Mary's Square and Chinatown | Saturday 6 September 1980 | [`san-francisco-1980`](san-francisco-1980) |
| Houston: Hermann Park, McGovern Lake, the zoo and the Museum of Natural Science | Saturday 17 October 1981, 4 pm | [`hermann-park-1994`](hermann-park-1994) (the folder keeps its first name) |
| Brooklyn: John Paul Jones Park and the Verrazzano-Narrows Bridge | 1980 | [`verrazano-1980`](verrazano-1980) |
| New York: Central Park, the area around Bethesda Terrace and the Lake | Saturday 24 October 1981 | [`central-park-1981`](central-park-1981) |

![California Street and Old St. Mary's, San Francisco](capturas/san_francisco.jpg)
![McGovern Lake, Houston, as it was in 1981](capturas/houston.jpg)
![John Paul Jones Park and the Verrazzano bridge, Brooklyn](capturas/brooklyn.jpg)

## How to open a place

You need a computer with a graphics card, a recent Chrome or Firefox, and [Node.js](https://nodejs.org) 18 or later. Nothing else has to be installed.

1. Download this repository (green **Code** button, then **Download ZIP**, about 2 GB) or clone it with `git clone --depth 1`.
2. Open a terminal in the folder and run one of these:

   ```
   node motor-web/servidor.mjs san-francisco-1980/web 8124
   node motor-web/servidor.mjs hermann-park-1994/web 8126
   node motor-web/servidor.mjs verrazano-1980/web 8125
   node motor-web/servidor.mjs central-park-1981/web 8127
   ```

3. Open the address it prints, for example `http://127.0.0.1:8124/`.

On Windows you can double-click `jugar_web.bat` inside the `web` folder of each place instead.

**Controls:** click to look around, `W A S D` to walk, `Shift` to run, `F` to fly, `M` for the map with the landmarks (click one to travel there), `1` to `9` for prepared views, `J K L` for lighter graphics, `H` for help. The on-screen text is in Spanish.

## What is in here

- `motor-web/`: the engine (three.js) and the tools that turn models into something a browser can load, bake the light and check that no tree contradicts the period photographs.
- `<place>/web/`: the finished place, ready to open.
- `<place>/tools`, `blender`, `salida`: the scripts that generate the ground, the buildings, the trees and everything else.
- `<place>/datos`: the evidence. Tree lists with species and proof, notes on each block, and `dudas/` for what could not be proven.
- `fotos/`: the reference photographs, sorted by place and year. [`fotos/indice.csv`](fotos/indice.csv) lists **all** the photographs and videos consulted, with title, author, year, licence and link.

Photographs under copyright (home videos, press and private archives) appear in that index with their link but not as files, because they belong to their authors. The free ones are included.

## Limits

- The building scripts expect the repository at `D:/dev` and some of them download their base data again (terrain, aerial images, OpenStreetMap). You do not need them to walk around a place.
- `plaza-lafayette` contains only scripts and data: that place was made for Unreal Engine and has no web version.
- This is a fan-made, non-commercial reconstruction. Shop signs and names appear only because they were there at the time.

Licences and credits: [LICENCIAS.md](LICENCIAS.md).
