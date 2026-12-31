# Places in time

[Versión en castellano](LEEME.md) · [Places, screenshots and sources](LUGARES.md) · [Photo catalogue](fotos/README.md) · [Credits and licences](LICENCIAS.md)

Walk through five American neighbourhoods and parks as reconstructed for specific dates in 1980 and 1981. Cross Commercial Street in Boston, climb to Copp’s Hill Terrace, or switch between two versions of Hermann Park in Houston. [The field notes](LUGARES.md) describe what period photographs establish and what remains uncertain.

![Boston, Puopolo Field and the harbour in the game](capturas/boston.png)

## Run a scene

Download and extract the full archive or clone with `git clone --depth 1`. Allow several gigabytes for assets. Use [Node.js](https://nodejs.org/) 18 or newer and a WebGL 2 browser. Three.js and the prepared scene data are included. The interface is in Spanish.

On Windows, double-click the scene’s `web/jugar_web.bat`. On any platform run one of these commands from the repository root, then open the address printed in the terminal. Keep the server running while you play. Press **Ctrl+C** to stop it.

| Place | Starting date | Command |
| --- | --- | --- |
| [Boston, North End](boston-1981) | 4 July 1981 | `node motor-web/servidor.mjs boston-1981/web 8129` |
| [New Orleans, Lafayette Square](plaza-lafayette-1981) | 17 October 1981 | `node motor-web/servidor.mjs plaza-lafayette-1981/web 8130` |
| [San Francisco, Nob Hill and Chinatown](san-francisco-1980) | 6 September 1980 | `node motor-web/servidor.mjs san-francisco-1980/web 8132` |
| [Brooklyn, John Paul Jones Park](verrazano-1980) | 27 October 1980 | `node motor-web/servidor.mjs verrazano-1980/web 8125` |
| [Houston, Hermann Park](hermann-park-1994) | 17 October 1981 | `node motor-web/servidor.mjs hermann-park-1994/web 8126` |
| [Present-day Houston](hermann-park-hoy) | Same starting sunlight as in 1981 | Use the Houston server and visit [the present-day park](http://127.0.0.1:8126/hoy/) |
| [New York, Central Park](central-park-1981) | 24 October 1981 | `node motor-web/servidor.mjs central-park-1981/web 8127` |

For Boston, open [http://127.0.0.1:8129/](http://127.0.0.1:8129/). If a port is busy, change the last number in the command. Houston’s historical folder retains its original 1994 name. Start the server from that folder as shown to switch both ways with **O**. Central Park retains its previous build.

## Controls

- Click to look around. Walk with **W A S D** or the arrow keys. Hold **Shift** to accelerate. Walk onto steps to climb or descend.
- **G** switches between physics and a simpler walking mode. Both respect walls and floors. Press **Space** to jump with physics enabled. Toggle flight with **F**, ascend with **Space** and descend with **C**.
- **Q** opens the local calendar in the five updated places. Choose a date and time and select **Aplicar y dejar fijo** to keep it fixed. Set a speed and press **Iniciar reloj** to advance or **Detener reloj** to stop. **Cielo inicial** restores the original light. The calendar updates the sky and shadows while preserving the scenery.
- **H** opens help, **M** the map, **1–9** jump to viewpoints, and **V** shows aerial imagery when available. Check the date printed on the image.
- **J K L** set quality levels. **Ñ** selects native resolution and **U** enables FSR 1 Ultra Quality. Add `?ligero=1` to the URL if memory is tight.
- In Houston, **E** boards the train and **O** switches between historical and contemporary builds.

The [engine](motor-web) serves each scene directly from its web folder. Rebuilding the source assets can require Blender, Python, external datasets and local development paths. The original Lafayette Unreal project is documented separately.

[Archive references](fotos) include descriptions, authors, dates, usage terms and source links where available. [Game screenshots](capturas) are separate from archive photographs. Google Earth and Street View references open in their own viewers. This is a non-commercial project. Check the [credits](LICENCIAS.md) before reusing assets.

Can the photographs be used in a Godot game? See [FOTOS_Y_GODOT.md](FOTOS_Y_GODOT.md).
