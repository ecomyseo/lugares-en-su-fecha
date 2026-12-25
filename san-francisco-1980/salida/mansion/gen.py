"""Rehace entera la pieza «mansion»: python -X utf8 salida/mansion/gen.py
Escribe en una carpeta temporal y sustituye los ficheros al final, para no dejar la pieza a medias."""
import os
import shutil
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from PIL import Image  # noqa: E402

from comun import *  # noqa: E402,F403
import casa  # noqa: E402
import exterior  # noqa: E402
import portico  # noqa: E402


def cesped(pz):
    """Textura de hierba corta (también para las hojas de los setos, teñida)."""
    az = np.random.default_rng(3)
    n = 512

    def ruido(k):
        a = az.random((k, k))
        return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), float) / 255
    v = .5 * az.random((n, n)) + .3 * ruido(128) + .2 * ruido(16)
    v = np.clip(.72 + (v - .5) * .75, 0, 1)
    (AQUI / "tex").mkdir(exist_ok=True)
    Image.fromarray((np.stack([v, v, v * .94], -1) * 255).astype(np.uint8)).save(AQUI / "tex" / "mansion_cesped.png")
    lin = (np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)).mean()
    pz.material("mansion_cesped", color="tex/mansion_cesped.png", rugosidad=.95, color_vertice=True, lado_m=1.6, media=[float(lin), float(lin), float(lin) * .88])


def hojas(pz):
    """Bronce con pátina y hojas de seto: opacos, pero «recortado» para que se vean por las dos caras."""
    for ranura, base, rug in (("mansion_bronce", "c_cobre", .55), ("mansion_hoja", None, .9)):
        im = Image.open("D:/dev/san-francisco-1980/salida/comun/tex/c_cobre.png" if base else AQUI / "tex" / "mansion_cesped.png").convert("RGB").resize((256, 256), Image.LANCZOS)
        im.save(AQUI / "tex" / f"{ranura}.png")
        v = np.asarray(im, float) / 255
        lin = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).reshape(-1, 3).mean(0)
        pz.material(ranura, tipo="recortado", color=f"tex/{ranura}.png", rugosidad=rug, color_vertice=True, lado_m=1.4 if base else .5, media=[float(x) for x in lin])


def main():
    t0 = time.time()
    pz = Pieza("mansion")
    cesped(pz)
    hojas(pz)
    casa.construye(pz)
    portico.construye(pz)
    exterior.construye(pz)
    print(f"construido en {time.time() - t0:.0f} s", flush=True)
    solo = sys.argv[1:] or None
    tmp = AQUI / "_tmp"
    final, pz.dir = pz.dir, tmp
    if solo and (final / "instancias.json").exists():
        tmp.mkdir(exist_ok=True)
        shutil.copy(final / "instancias.json", tmp / "instancias.json")
    # el césped va sin oclusión: horneada, los rayos chocan con las celdas vecinas del propio suelo y lo llenan de manchones negros
    resto = [m.nombre for m in pz.mallas if m.nombre != "jardin" and (not solo or m.nombre in solo)]
    avisos = pz.guardar(solo=resto) if resto else []
    if not solo or "jardin" in solo:
        avisos += pz.guardar(solo=["jardin"], oclusion=False)
    for f in sorted(tmp.iterdir(), key=lambda p: p.suffix == ".json"):
        os.replace(f, final / f.name)
    tmp.rmdir()
    print(f"hecho en {time.time() - t0:.0f} s; {len(avisos)} avisos")


if __name__ == "__main__":
    main()
