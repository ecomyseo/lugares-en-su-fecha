"""Atlas de rótulos pintados (tex/rotulos.png): una fila de 8:1 por rótulo. Los textos con nombre propio salen de pruebas.json; los genéricos son supuestos."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ANCHO, ALTO = 1024, 128
ESTILOS = [("#1f4d32", "#f2ead2", "georgiab.ttf"), ("#7c1f1c", "#f4e7c3", "timesbd.ttf"), ("#efe6cf", "#7c1f1c", "georgiab.ttf"), ("#14243f", "#e8c766", "BOD_B.TTF"),
           ("#161616", "#e8c766", "timesbi.ttf"), ("#f1ead8", "#1f4d32", "arialbd.ttf"), ("#5b3218", "#f0ddb0", "ROCKB.TTF"), ("#f4f0e4", "#1c1c1c", "ariblk.ttf")]


def _fuente(nombre, talla):
    for n in (nombre, "georgiab.ttf"):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + n, talla)
        except OSError:
            pass
    raise OSError("no hay fuentes")


def atlas(textos, destino: Path):
    """textos = [str, ...]; devuelve {texto: fila}. La imagen mide 1024 x 128·n."""
    img = Image.new("RGB", (ANCHO, ALTO * len(textos)))
    d = ImageDraw.Draw(img)
    for i, t in enumerate(textos):
        fondo, tinta, fuente = ESTILOS[i % len(ESTILOS)]
        y = i * ALTO
        d.rectangle([0, y, ANCHO, y + ALTO], fill=fondo)
        d.rectangle([10, y + 10, ANCHO - 11, y + ALTO - 11], outline=tinta, width=4)
        talla = 84
        while talla > 20 and d.textlength(t, font=_fuente(fuente, talla)) > ANCHO - 70:
            talla -= 4
        d.text((ANCHO / 2, y + ALTO / 2), t, font=_fuente(fuente, talla), fill=tinta, anchor="mm")
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino)
    return {t: i for i, t in enumerate(textos)}
