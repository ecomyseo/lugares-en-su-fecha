"""Junta datos/lugares/*.json y sus fotos en web/mandos/ y dibuja el plano del parque para la pantalla de lugares (tecla M).

Uso: python -X utf8 tools/lugares_web.py [--plano]     (--plano vuelve a dibujar el plano aunque ya esté hecho)
Deja web/mandos/lugares.json y web/mandos/lugares/{plano.jpg, fotos/, mini/}. Se puede repetir según llegan datos.
El formato lo lee D:/dev/motor-web/src/mandos/mapa.js.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import geo
import suelo as S

DATOS = geo.RAIZ / "datos" / "lugares"
MANDOS = geo.RAIZ / "web" / "mandos"
SAL = MANDOS / "lugares"
PASO = 0.5                                                   # metros por píxel del plano

TONO = {"agua": (143, 178, 184), "calzada": (176, 164, 146), "acera_hex": (214, 204, 182), "bordillo": (198, 188, 168), "cesped": (189, 197, 143),
        "tierra": (206, 188, 148), "senda": (247, 239, 214), "herradura": (196, 156, 112), "adoquin": (200, 188, 164), "roca": (172, 166, 152),
        "edificio": (164, 108, 84), "pista": (222, 196, 156), "losa": (234, 222, 196), "escalera": (214, 202, 174), "arena": (232, 214, 164),
        "hormigon": (218, 212, 196), "muro": (122, 108, 86), "bosque": (156, 171, 112), "pradera": (201, 206, 150)}
PAPEL = (230, 220, 196)


def a_plano(p):
    """Puntos (N,2) del juego -> píxeles del plano: la calle 59 a la izquierda, Central Park West arriba."""
    a, b = S.ab(p[:, 0], p[:, 1])
    return list(zip((a - S.A0) / PASO, (b - S.B0) / PASO))


def dibujar_plano():
    r = S.R
    _, tipos = S._cargar()                                    # filas: de norte a sur por las avenidas; columnas: hacia la Quinta
    t = np.ascontiguousarray(tipos[::-1].T)                   # filas: hacia la Quinta; columnas: hacia la calle 85
    k = int(round(PASO / r))
    t = t[k // 2::k, k // 2::k]
    tabla = np.full((256, 3), PAPEL, np.uint8)
    for i, nombre in enumerate(S.NOMBRES):
        tabla[i] = TONO[nombre]
    rgb = tabla[t].astype(np.float32)

    # filetes de tinta: la orilla, los caminos y los edificios se leen de cerca
    def filete(codigos, color, fuerza, ancho=3):
        m = Image.fromarray((np.isin(t, codigos) * 255).astype(np.uint8))
        borde = np.asarray(m.filter(ImageFilter.MaxFilter(ancho)), np.int16) - np.asarray(m, np.int16)
        peso = (borde > 0)[..., None] * fuerza
        rgb[:] = rgb * (1 - peso) + np.array(color, np.float32) * peso

    filete([S.SENDA, S.LOSA, S.ESCALERA, S.HERRADURA], (138, 116, 80), 0.7)
    filete([S.CALZADA], (100, 86, 64), 0.85)
    filete([S.AGUA], (52, 98, 112), 1.0, 5)
    filete([S.EDIFICIO, S.MURO], (84, 56, 40), 1.0)

    im = Image.fromarray(rgb.astype(np.uint8), "RGB")
    g = ImageDraw.Draw(im, "RGBA")
    # edificios de 1981 con su contorno (también los de fuera del ráster del suelo)
    for pr, q in geo.capa("edificios"):
        if int(pr.get("construction_year") or 1920) <= 1981:
            for p in geo.anillos(q):
                pts = a_plano(p[0])
                if any(-50 < u < im.width + 50 and -50 < v < im.height + 50 for u, v in pts):
                    g.polygon(pts, fill=(164, 108, 84, 255), outline=(96, 62, 46, 255))
    # árboles como en un plano dibujado: una copa con su contorno
    for e in json.loads((geo.RAIZ / "salida/arboles/arboles.json").read_text(encoding="utf-8")):
        (u, v), = a_plano(np.array([[e["x"], e["y"]]]))
        radio = max(2.0, e["copa_m"] / 2 / PASO * 0.6)
        if -radio < u < im.width + radio and -radio < v < im.height + radio:
            g.ellipse([u - radio, v - radio, u + radio, v + radio], fill=(98, 122, 66, 60), outline=(76, 98, 50, 120))
    # grano del papel
    grano = np.random.default_rng(1981).normal(0, 3.0, (im.height, im.width, 1))
    im = Image.fromarray(np.clip(np.asarray(im, np.float32) + grano, 0, 255).astype(np.uint8), "RGB")
    im.save(SAL / "plano.jpg", quality=86, optimize=True, progressive=True)
    return im.size


def marco():
    x, y = S.xy(S.A0, S.B0)
    return {"origen": [float(x), float(y)], "cos": float(S.U[0]), "sen": float(S.U[1]), "ancho_m": S.A1 - S.A0, "alto_m": S.B1 - S.B0}


def rotulos():
    def en(n, x, y, clase, **mas):
        return {"n": n, "p": [round(float(x), 1), round(float(y), 1)], "clase": clase, **mas}

    def ab(n, a, b, clase, **mas):
        return en(n, *S.xy(a, b), clase, **mas)

    calles = json.loads((geo.RAIZ / "datos/unreal/calles.json").read_text(encoding="utf-8"))
    out = []
    agua = {"The Lake", "The Pond", "Conservatory Water", "Belvedere Lake", "Reservoir"}
    vistos = set()
    for z in calles["zonas"]:
        n = z["n"]
        if n in vistos or n in ("Central Park", "Fuente de Bethesda", "La Aguja de Cleopatra"):
            continue
        vistos.add(n)
        p = np.asarray(z["p"]).reshape(-1, 2).mean(0)
        out.append(en(n, *p, "agua" if n in agua else "zona"))
    for n, x, y in (("Terraza de Bethesda", 25, -110), ("The Mall", -35, -235)):
        if n not in vistos:
            out.append(en(n, x, y, "zona"))
    # las cuatro calles del borde y las transversales, repetidas a lo largo para que siempre haya alguna a la vista
    for a in (-700, -100, 500, 950):
        out += [ab("Central Park West", a, -425, "calle"), ab("Quinta Avenida", a, 445, "calle")]
    for b in (-250, 250):
        out += [ab("Calle 59", -1064, b, "calle"), ab("Calle 85", 1120, b, "calle")]
    return out


def foto(f, avisos):
    """Copia la foto y hace su miniatura; devuelve la ficha con las rutas de la web o None si falta el fichero."""
    origen = DATOS / f["f"]
    if not origen.is_file():
        avisos.append(f"falta la foto {f['f']}")
        return None
    destino, mini = SAL / "fotos" / origen.name, SAL / "mini" / origen.name
    if not destino.exists() or destino.stat().st_mtime < origen.stat().st_mtime or not mini.exists():
        im = Image.open(origen).convert("RGB")
        im.thumbnail((1400, 1400), Image.LANCZOS)
        im.save(destino, "WEBP", quality=82)
        im.thumbnail((480, 480), Image.LANCZOS)
        im.save(mini, "WEBP", quality=78)
    return {**f, "f": f"lugares/fotos/{origen.name}", "mini": f"lugares/mini/{origen.name}"}


def juntar():
    lugares, avisos = {}, []
    suelo = geo.Terreno()
    for fichero in sorted(DATOS.glob("*.json")):
        try:
            lista = json.loads(fichero.read_text(encoding="utf-8-sig"))["lugares"]
        except (ValueError, KeyError, TypeError) as e:           # un fichero a medio escribir no para los demás
            avisos.append(f"{fichero.name}: no se puede leer ({e})")
            continue
        for l in lista:
            if not (l.get("id") and l.get("nombre") and len(l.get("pos") or []) >= 2):
                avisos.append(f"{fichero.name}: un lugar sin id, nombre o pos")
                continue
            if l["id"] in lugares:
                avisos.append(f"{fichero.name}: id repetido «{l['id']}», vale el primero")
                continue
            if not (S.A0 <= S.ab(*l["pos"][:2])[0] <= S.A1 and S.B0 <= S.ab(*l["pos"][:2])[1] <= S.B1):
                avisos.append(f"{l['id']}: fuera de la zona jugable, no entra")
                continue
            ll = l.get("llegada")
            if ll and len(ll.get("mira") or []) == 3:
                mx, my, mz = ll["mira"]
                cota = float(suelo(mx, my)[0])
                if mz < cota - 3:                                # venía como altura sobre el suelo: se pasa a cota
                    ll["mira"] = [mx, my, round(cota + mz, 2)]
                    avisos.append(f"{l['id']}: llegada.mira traía altura sobre el suelo ({mz}); se guarda como cota {ll['mira'][2]}")
            l["fotos"] = [q for q in (foto(f, avisos) for f in l.get("fotos") or []) if q]
            if l.get("placa") and l["placa"].get("foto"):
                l["placa"]["foto"] = foto(l["placa"]["foto"], avisos)
            lugares[l["id"]] = l
    return list(lugares.values()), avisos


if __name__ == "__main__":
    for d in (SAL / "fotos", SAL / "mini"):
        d.mkdir(parents=True, exist_ok=True)
    plano = SAL / "plano.jpg"
    if "--plano" in sys.argv or not plano.exists() or plano.stat().st_mtime < Path(__file__).stat().st_mtime:
        print("plano", dibujar_plano())
    lugares, avisos = juntar()
    destino = MANDOS / "lugares.json"
    if lugares:
        datos = {"titulo": "Central Park", "subtitulo": "Plano del parque · 24 de octubre de 1981",
                 "plano": {"f": "lugares/plano.jpg", "marco": marco()}, "rotulos": rotulos(), "lugares": lugares}
        destino.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for a in avisos:
        print("AVISO", a)
    placas = sum(1 for l in lugares if l.get("placa") and l["placa"].get("texto"))
    print(len(lugares), "lugares,", placas, "placas con texto," + ("" if lugares else " sin datos todavía: no se escribe lugares.json"))
