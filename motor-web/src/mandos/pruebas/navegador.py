"""python D:/dev-tools/consumo/navegador_ia.py python navegador.py <url> <carpeta de capturas>: teclas, mapa, ayuda, vídeo y medir.js."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL, SAL = sys.argv[1], Path(sys.argv[2])
SAL.mkdir(parents=True, exist_ok=True)
fallos = []


def ok(que, vale, detalle=""):
    print(("bien: " if vale else "MAL: ") + que, detalle)
    if not vale:
        fallos.append(que)


with sync_playwright() as p:
    nav = p.chromium.launch()
    pag = nav.new_page(viewport={"width": 960, "height": 540}, accept_downloads=True)
    consola = []
    pag.on("console", lambda m: m.type in ("error", "warning") and "GPU stall" not in m.text and consola.append(m.text))
    pag.on("pageerror", lambda e: consola.append(str(e)))
    pag.goto(URL)
    pag.wait_for_function("document.title === 'LISTO'", timeout=60000)
    ev = pag.evaluate
    foto = lambda n: pag.screenshot(path=str(SAL / f"{n}.png"))
    tecla = lambda k, s=0.1: (pag.keyboard.down(k), pag.wait_for_timeout(int(s * 1000)), pag.keyboard.up(k), pag.wait_for_timeout(120))
    foto("01_inicio")

    pag.mouse.click(480, 300)
    pag.wait_for_timeout(1500)
    antes = ev("[...juego.mandos.paseo.p, juego.motor.cuadros, performance.now()]")
    tecla("w", 1.5)
    despues = ev("[...juego.mandos.paseo.p, juego.motor.cuadros, performance.now()]")
    d = ((antes[0] - despues[0]) ** 2 + (antes[1] - despues[1]) ** 2) ** 0.5
    ok("W anda", 0.8 < d < 3.5, f"{d:.2f} m, {despues[3] - antes[3]} fotogramas en {(despues[4] - antes[4]) / 1000:.1f} s; {antes[:3]} -> {despues[:3]}; rumbo {ev('juego.mandos.paseo.rumbo'):.2f}")
    tecla("2")
    ok("2 salta a la vista alta y deja volando", ev("juego.mandos.paseo.volando && juego.motor.camara.position.y > 45"))
    foto("02_vista_alta")
    tecla("f")
    ok("F aterriza", ev("!juego.mandos.paseo.volando && juego.mandos.paseo.p[2] < 7"), str(ev("juego.mandos.paseo.p")))
    tecla("1")
    foto("03_vista_plaza")
    tecla("m")
    ok("M abre el plano", ev("!document.querySelector('.hud .mapa').hidden"))
    foto("04_plano")
    tecla("m")
    tecla("h")
    foto("05_ayuda")
    tecla("h")
    tecla("F3", 0.1)
    pag.wait_for_timeout(700)
    ok("F3 enseña medidas", ev("document.querySelector('.hud .medidas').textContent.includes('llamadas')"))
    tecla("j")
    ok("J pone ahorro", ev("juego.motor.q") == "ahorro")
    tecla("x")
    ok("X calla", ev("juego.mandos.sonido.callado"))
    tecla("x")
    pag.wait_for_timeout(2500)
    s = ev("({p: juego.mandos.sonido.pajaros?.length, d: juego.mandos.sonido.duro?.length, h: juego.mandos.sonido.hojas?.length, e: juego.mandos.sonido.ctx?.state})")
    ok("sonidos cargados", s == {"p": 33, "d": 5, "h": 5, "e": "running"}, str(s))

    with pag.expect_download(timeout=30000) as bajada:
        tecla("F9")
        pag.wait_for_timeout(2500)
        foto("06_grabando")
        ok("aviso REC", ev("!document.querySelector('.hud .rec').hidden"), ev("document.querySelector('.hud .rec').textContent"))
        tecla("F9")
    f = SAL / bajada.value.suggested_filename
    bajada.value.save_as(str(f))
    ok("F9 descarga el vídeo con fecha", f.stat().st_size > 5000 and f.name.startswith("central-park-1981_20"), f"{f.name} {f.stat().st_size} bytes")

    tecla("p")
    n = ev("juego.motor.cuadros")
    pag.wait_for_timeout(1000)
    ok("P pausa: cero fotogramas", ev("juego.motor.cuadros") == n)
    ok("brújula visible en pausa", ev("document.querySelector('.hud .bru').offsetHeight > 0"))
    foto("07_pausa")
    pag.mouse.click(480, 100)
    pag.wait_for_timeout(600)
    ok("clic sigue", ev("juego.motor.cuadros") > n)
    tecla("Tab")
    pag.wait_for_timeout(300)
    ok("Tab suelta el ratón sin pausar", ev("!document.pointerLockElement && document.querySelector('.hud .panel:last-of-type') !== null") and ev("juego.motor.cuadros") > n + 10)

    pag.add_script_tag(path="D:/dev/motor-web/medir/medir.js")
    r = ev("medirVistas({segundos: 2, asentar: 0.5})")
    ok("medir.js recorre las vistas", [v["vista"] for v in r["vistas"]] == ["plaza", "alta"] and all(v["fps"] > 3 for v in r["vistas"]), str(r["vistas"]))

    pag.set_viewport_size({"width": 1600, "height": 900})
    pag.wait_for_timeout(500)
    ev("juego.ver('plaza'); juego.motor.pausar(); juego.motor.renderer.setSize(1600, 900, false); juego.motor.pintar()")
    pag.keyboard.press("m")
    pag.wait_for_timeout(300)
    foto("08_plano_grande")
    nav.close()

ok("consola sin errores ni avisos", not consola, "\n".join(consola[:8]))
print("FALLOS:", len(fallos))
