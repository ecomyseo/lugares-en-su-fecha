"""Graba lo que oiría el jugador en varios sitios y comprueba que suena lo que toca. En los altavoces no se oye (tools/mudo.ps1).

Uso: python tools/probar_sonido.py [--empaquetado]      -> renders/sonido/*.wav, renders/sonido.log y renders/sonido/espectro.jpg
"""
import subprocess
import sys
import threading
import time

import cv2
import numpy as np
from scipy.io import wavfile

import juego

SAL = juego.RAIZ / "renders" / "sonido"
SITIOS = {  # nombre: (pasos hasta colocarse, segundos)
    "parque": ([dict(tipo="ir", pos=[40, 30], altura=1.65, mira=[-60, -40, 14], s=3.0)], 7),
    "andar_acera": ([dict(tipo="ir", pos=[-30, 131], altura=1.65, mira=[60, 270, 4], s=2.5)], 6),
    "andar_cesped": ([dict(tipo="ir", pos=[25, 15], altura=1.65, mira=[-40, -10, 6], s=2.5)], 6),
    "orilla": ([dict(tipo="ir", pos=[-207, -100], altura=1.65, mira=[-366, -269, 40], s=3.0)], 7),
    "autopista": ([dict(tipo="ir", pos=[-168, -20], altura=1.65, mira=[-120, -60, 4], s=3.0)], 8),
    "tablero": ([dict(tipo="camara", pos=[-90, -145], base="superficie", altura=2.2, mira=[-366, -269, 90], fov=80, s=3.0)], 8),
}


def callar(proceso):
    ps = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(juego.RAIZ / "tools/mudo.ps1"), "-Id", str(proceso.pid)],
                          stdin=subprocess.DEVNULL, stdout=open(SAL / "mudo.txt", "w"), stderr=subprocess.STDOUT)
    return ps


SAL.mkdir(parents=True, exist_ok=True)
for v in SAL.glob("*.wav"):
    v.unlink()
pasos = []
for nombre, (antes, s) in SITIOS.items():
    pasos += antes + [dict(tipo="grabar", s=0.1)]
    pasos.append(dict(tipo="mantener", teclas=["W"], s=s) if nombre.startswith("andar") else dict(tipo="esperar", s=s))
    pasos += [dict(tipo="guardar_sonido", nombre=nombre, s=1.0)]

# juego.jugar sin -nosound y con el sonido encendido aunque no tenga el foco
original = subprocess.Popen


def lanzar(orden, **k):
    orden = [x for x in orden if x != "-nosound"] + ["-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0"]
    p = original(orden, **k)
    subprocess.Popen = original
    threading.Thread(target=callar, args=(p,), daemon=True).start()
    return p


subprocess.Popen = lanzar
t0 = time.time()
lineas = juego.jugar(pasos, SAL, juego.RAIZ / "renders" / "sonido.log", tope=600, empaquetado="--empaquetado" in sys.argv)
print(f"{time.time() - t0:.0f} s;", (SAL / "mudo.txt").read_text(errors="ignore").replace("\n", " ")[:120])

BANDAS = {"graves 40-200": (40, 200), "medios 200-1000": (200, 1000), "altos 1-4 k": (1000, 4000), "agudos 4-12 k": (4000, 12000)}
med, tiras = {}, []
for nombre in SITIOS:
    f = SAL / f"{nombre}.wav"
    if not f.exists():
        print("FALLO sin grabación:", nombre)
        continue
    r, x = wavfile.read(f)
    x = x.astype(np.float32) / (32768 if x.dtype == np.int16 else 1)
    mono = x.mean(1) if x.ndim > 1 else x
    E = np.abs(np.fft.rfft(mono)) ** 2
    fr = np.fft.rfftfreq(len(mono), 1 / r)
    tot = E.sum() + 1e-12
    m = {k: 10 * np.log10(E[(fr >= a) & (fr < b)].sum() / tot + 1e-9) for k, (a, b) in BANDAS.items()}
    m["rms"], m["pico"] = 20 * np.log10(np.sqrt((mono ** 2).mean()) + 1e-9), 20 * np.log10(np.abs(x).max() + 1e-9)
    # golpes: subidas de nivel en ventanas de 20 ms por encima de 1 kHz (pasos)
    v = int(r * 0.02)
    alto = np.convolve(mono, np.r_[1, -np.ones(8) / 8], "same")
    niv = np.sqrt((alto[:len(alto) // v * v].reshape(-1, v) ** 2).mean(1)) + 1e-9
    base = np.median(niv)
    m["golpes"] = int(((niv[1:] > base * 1.8) & (niv[:-1] <= base * 1.8)).sum())
    med[nombre] = m
    print(f"{nombre:13s} {len(mono) / r:4.1f} s  rms {m['rms']:6.1f} dB  pico {m['pico']:6.1f} dB  golpes {m['golpes']:3d}  " + "  ".join(f"{k} {m[k]:5.1f}" for k in BANDAS))
    n = 1024
    S = np.abs(np.array([np.fft.rfft(mono[i:i + n] * np.hanning(n)) for i in range(0, len(mono) - n, n // 2)])).T
    im = np.clip((20 * np.log10(S + 1e-6) + 70) / 90 * 255, 0, 255).astype(np.uint8)[::-1]
    im = cv2.applyColorMap(cv2.resize(im, (760, 230)), cv2.COLORMAP_INFERNO)
    cv2.putText(im, nombre, (8, 24), 0, 0.8, (255, 255, 255), 2)
    tiras.append(im)
if tiras:
    if len(tiras) % 2:
        tiras.append(np.zeros_like(tiras[0]))
    cv2.imwrite(str(SAL / "espectro.jpg"), np.vstack([np.hstack(tiras[i:i + 2]) for i in range(0, len(tiras), 2)]))

fallos = 0


def comprobar(que, bien, dato=""):
    global fallos
    fallos += not bien
    print(("BIEN  " if bien else "FALLO ") + que, dato)


if len(med) == len(SITIOS):
    comprobar("nada satura", max(m["pico"] for m in med.values()) < -0.5, {k: round(m["pico"], 1) for k, m in med.items()})
    comprobar("en todos los sitios se oye algo", min(m["rms"] for m in med.values()) > -55, {k: round(m["rms"], 1) for k, m in med.items()})
    comprobar("la autopista suena más que el parque", med["autopista"]["rms"] > med["parque"]["rms"] + 2)
    comprobar("al andar se oyen pasos", min(med["andar_acera"]["golpes"], med["andar_cesped"]["golpes"]) >= 5,
              (med["andar_acera"]["golpes"], med["andar_cesped"]["golpes"]))
sys.exit(fallos)
