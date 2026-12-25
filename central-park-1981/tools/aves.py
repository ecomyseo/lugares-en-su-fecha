"""Aves del parque: baja grabaciones libres de Wikimedia Commons, corta los reclamos sueltos y los deja listos para el juego.

    python -X utf8 tools/aves.py     -> datos/sonido/{pajaro,pato}_NN.wav, datos/sonido/sonido.json y salida/CREDITOS_SONIDO.md

Solo especies que están en Central Park a finales de octubre: arrendajo azul, gorrión común, paloma, estornino y ánade real.
"""
import json
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import requests
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

RAIZ = Path("D:/dev/central-park-1981")
BAJ = Path("D:/dev/central-park-1981_dl/sonidos")
SAL = RAIZ / "datos" / "sonido"
FF = "D:/dev-tools/ffmpeg/bin/ffmpeg.exe"
HZ, PASO = 48000, 480
API = "https://commons.wikimedia.org/w/api.php"
# grupo, título en Commons, grave que se quita (Hz), reclamos como mucho, pico (dB)
AVES = [
    ("pajaro", "Cyanocitta cristata - Blue Jay - XC108404.ogg", 900, 4, -6),
    ("pajaro", "Cyanocitta cristata - Blue Jay - XC109601.ogg", 900, 3, -6),
    ("pajaro", "Passer domesticus - House Sparrow - XC86749.ogg", 1500, 4, -9),
    ("pajaro", "Passer domesticus - House Sparrow XC174920.mp3", 1500, 5, -9),
    ("pajaro", "Passer domesticus - House Sparrow XC108385.mp3", 1500, 5, -9),
    ("pajaro", "Columba livia - Rock Dove XC539061.mp3", 180, 3, -10),
    ("pajaro", "Columba livia - Rock Dove XC541143.mp3", 180, 3, -10),
    ("pajaro", "Sturnus vulgaris - Common Starling XC401497.mp3", 1100, 3, -9),
    ("pajaro", "Sturnus vulgaris - Common Starling XC474427.mp3", 1100, 3, -9),
    ("pato", "Anas platyrhynchos - Mallard - XC62258.ogg", 350, 3, -7),
]
S = requests.Session()
S.headers["User-Agent"] = "juego-historico/1.0 (uso no comercial)"


def bajar(titulo):
    """Fichero en disco y su ficha (autor y licencia), pidiéndolos solo la primera vez."""
    f = BAJ / titulo.replace(" ", "_")
    ficha = f.with_suffix(".json")
    if not ficha.exists():
        p = next(iter(S.get(API, params=dict(action="query", format="json", titles=f"File:{titulo}", prop="imageinfo", iiprop="url|extmetadata"),
                            timeout=30).json()["query"]["pages"].values()))
        i = p["imageinfo"][0]
        v = {k: re.sub(r"<[^>]+>|\s+", " ", i["extmetadata"].get(k, {}).get("value", "")).strip() for k in ("Artist", "LicenseShortName")}
        for _ in range(6):
            r = S.get(i["url"], timeout=60)
            if r.status_code != 429:
                break
            time.sleep(min(int(r.headers.get("Retry-After", 30)) + 2, 90))          # el servidor pide ir más despacio
        r.raise_for_status()
        f.write_bytes(r.content)
        ficha.write_text(json.dumps({"autor": v["Artist"], "licencia": v["LicenseShortName"], "pagina": i["descriptionurl"]}, ensure_ascii=False), encoding="utf-8")
        time.sleep(12)
    return f, json.loads(ficha.read_text(encoding="utf-8"))


def reclamos(f, grave, tope):
    """Trozos con voz clara sobre el fondo, los de mejor relación primero."""
    b = subprocess.run([FF, "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(HZ), "-f", "f32le", "-"], stdin=subprocess.DEVNULL, capture_output=True, check=True).stdout
    x = sosfiltfilt(butter(3, grave, "highpass", fs=HZ, output="sos"), np.frombuffer(b, np.float32).astype(np.float64))
    e = np.sqrt(np.convolve(x ** 2, np.ones(PASO * 4) / (PASO * 4), "same"))[::PASO]
    fondo, alto = np.percentile(e, 20), np.percentile(e, 99)
    vivos = e > max(fondo * 2.5, alto * 0.14)
    trozos, i = [], 0
    while i < len(vivos):
        if not vivos[i]:
            i += 1
            continue
        j = i
        while j < len(vivos) and vivos[j:j + 40].any() and j - i < 420:          # junta lo separado por menos de 0,4 s; como mucho 4,2 s
            j += 1
        if j - i >= 12:
            a, z = max(0, i - 6) * PASO, min(len(x), (j + 14) * PASO)
            y = x[a:z].copy()
            m = min(PASO * 5, len(y) // 4)
            y[:m] *= np.linspace(0, 1, m)
            y[-2 * m:] *= np.linspace(1, 0, 2 * m)
            trozos.append((e[i:j].max() / max(fondo, 1e-7), y))
        i = j + 1
    return sorted(trozos, key=lambda t: -t[0])[:tope]


def main():
    BAJ.mkdir(parents=True, exist_ok=True)
    for f in (*SAL.glob("pajaro_*.wav"), *SAL.glob("pato_*.wav")):
        f.unlink()
    cuenta, creditos = {}, []
    for grupo, titulo, grave, tope, pico in AVES:
        f, ficha = bajar(titulo)
        creditos.append(f"- {titulo} · {ficha['autor']} · {ficha['licencia']} · {ficha['pagina']}")
        hechos = reclamos(f, grave, tope)
        for claro, y in hechos:
            cuenta[grupo] = cuenta.get(grupo, 0) + 1
            y = y / np.abs(y).max() * 10 ** (pico / 20)
            wavfile.write(str(SAL / f"{grupo}_{cuenta[grupo]:02d}.wav"), HZ, (y * 32767).astype(np.int16))
        print(f"{titulo:52s} {len(hechos)} reclamos  {[f'{len(y) / HZ:.1f} s x{c:.0f}' for c, y in hechos]}")
    (SAL / "sonido.json").write_text(json.dumps(sorted(p.stem for p in SAL.glob("*.wav")), indent=1), encoding="utf-8")
    (RAIZ / "salida/CREDITOS_SONIDO.md").write_text(
        "# Sonidos ajenos\n\nReclamos de aves cortados, filtrados y nivelados a partir de estas grabaciones de Wikimedia Commons:\n\n" + "\n".join(creditos)
        + "\n\nEl resto de los sonidos es sintetizado.\n", encoding="utf-8")
    print(cuenta)


if __name__ == "__main__":
    main()
