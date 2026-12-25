"""Prueba lo que hace el jugador con la brújula, el ratón y la grabación: rumbos, mapa, Tab suelta el ratón y lo vuelve a coger, Esc lo suelta y
F9 empieza y termina un vídeo. Comprueba el puntero con Windows y el vídeo con ffprobe. Sin sonido en los altavoces (tools/mudo.ps1).

Uso: python tools/probar_grabacion.py [--editor] [--sin-raton]     -> renders/grabacion/{brujula,hoja}.jpg, renders/grabacion.log

La brújula y el vídeo se prueban con la ventana detrás de lo que haya. Lo del ratón necesita la ventana delante unos veinte segundos: se espera a que nadie
toque el teclado ni el ratón durante medio minuto y, si alguien vuelve, se abandona esa parte y se dice.
"""
import ctypes
import json
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import cv2
import numpy as np

import juego

FF = Path("D:/dev-tools/ffmpeg/bin")
SAL = juego.RAIZ / "renders" / "grabacion"
REG = juego.RAIZ / "renders" / "grabacion.log"
VIDEOS = Path.home() / "Videos" / "Verrazano 1980"
QUIETO, TOPE_QUIETO = 30.0, 600.0           # segundos sin que nadie toque nada, y cuánto se espera a que pase
SAL.mkdir(parents=True, exist_ok=True)
REG.unlink(missing_ok=True)
for f in (*SAL.glob("*.png"), *SAL.glob("*.jpg"), SAL / "orden.json"):
    f.unlink(missing_ok=True)
antes = set(VIDEOS.glob("*")) if VIDEOS.exists() else set()
fallos = []

# lo que tiene que marcar la brújula: el rumbo en la cuadrícula más 0,63 grados
RUMBOS = [("1 N", [-185, -112], 1.65, [-185, 388, 8]), ("91 E", [-185, -112], 1.65, [315, -112, 8]), ("181 S", [-185, -112], 1.65, [-185, -612, 8]),
          ("271 O", [-185, -112], 1.65, [-685, -112, 8]), ("67 NE, en el puente", [-600, -365], 83, [-370, -264.6, 85])]
MIRAR = [dict(tipo="camara", nombre=f"rumbo{i}", pos=q, base="terreno", altura=h, mira=m, fov=80, s=2.5, foto=f"rumbo{i}") for i, (_, q, h, m) in enumerate(RUMBOS)]
MIRAR += [dict(tipo="pulsar", tecla="M", s=1.5, foto="mapa"), dict(tipo="pulsar", tecla="M", s=0.5)]
GRABAR = [dict(tipo="camara", nombre="inicio", pos=[-185, -112], base="terreno", altura=1.7, mira=[-300, -250, 20], fov=80, s=3.0),
          dict(tipo="ir", pos=[-185, -112], altura=1.65, mira=[-150, -230, 5], s=2.0), dict(tipo="pulsar", tecla="F9", s=3.0),
          dict(tipo="mantener", teclas=["W"], s=8.0), dict(tipo="pulsar", tecla="F9", s=1.0), dict(tipo="esperar", s=12.0)]
RATON = [("jugando", dict(tipo="esperar", s=2.0), False), ("tras Tab", dict(tipo="pulsar", tecla="Tab", s=3.0), True), ("tras otro Tab", dict(tipo="pulsar", tecla="Tab", s=3.0), False),
         ("tras Esc", dict(tipo="pulsar", tecla="Escape", s=4.5), True), ("tras Tab", dict(tipo="pulsar", tecla="Tab", s=2.5), False)]

guion = SAL / "guion.json"
guion.write_text(json.dumps({"salida": SAL.as_posix(), "pasos": MIRAR + GRABAR}), encoding="utf-8")
orden = [str(juego.EDITOR), str(juego.PROYECTO), "/Game/Verrazano/Mapa", "-game"] if "--editor" in sys.argv else [str(juego.EMPAQUETADO)]
orden += [f"-VGuion={guion.as_posix()}", f"-VVivo={SAL.as_posix()}", "-windowed", "-ResX=1600", "-ResY=900", f"-VFfmpeg={(FF / 'ffmpeg.exe').as_posix()}",
          f"-abslog={REG.as_posix()}", "-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0"]


class CURSORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD), ("hCursor", wintypes.HANDLE), ("pt", wintypes.POINT)]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


u, k32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
u.SetProcessDPIAware()
total = (u.GetSystemMetrics(78), u.GetSystemMetrics(79))


def sin_tocar():
    i = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
    u.GetLastInputInfo(ctypes.byref(i))
    return ((k32.GetTickCount() - i.dwTime) & 0xFFFFFFFF) / 1000.0


def ventana(pid):
    hallada = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def mira(h, _):
        p_ = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p_))
        if p_.value == pid and u.IsWindowVisible(h) and u.GetWindowTextLengthW(h):
            hallada.append(h)
        return True
    u.EnumWindows(mira, 0)
    return hallada[0] if hallada else None


def puntero(pid):
    r = wintypes.RECT()
    u.GetClipCursor(ctypes.byref(r))
    c = CURSORINFO(cbSize=ctypes.sizeof(CURSORINFO))
    u.GetCursorInfo(ctypes.byref(c))
    p_ = wintypes.DWORD()
    u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(p_))
    return (r.right - r.left, r.bottom - r.top) == total, bool(c.flags & 1), p_.value == pid


def pasos_hechos():
    return REG.read_text(encoding="utf-8", errors="ignore").count("GUION paso ") if REG.exists() else 0


def esperar(n, tope):
    t = time.time()
    while pasos_hechos() < n and p.poll() is None and time.time() - t < tope:
        time.sleep(0.3)
    return pasos_hechos() >= n


def mandar(pasos):
    tmp = SAL / "orden.tmp"
    tmp.write_text(json.dumps({"pasos": pasos}), encoding="utf-8")
    tmp.replace(SAL / "orden.json")


def probar_raton():
    t = time.time()
    while sin_tocar() < QUIETO:
        if time.time() - t > TOPE_QUIETO:
            print("ratón sin probar: no ha habido medio minuto con el ordenador quieto")
            return
        time.sleep(1.0)
    h, tenia = ventana(p.pid), u.GetForegroundWindow()
    u.keybd_event(0x12, 0, 0, 0)                   # Windows solo deja traer una ventana al frente a quien acaba de pulsar una tecla
    u.SetForegroundWindow(h)
    u.keybd_event(0x12, 0, 2, 0)
    time.sleep(1.0)
    marca = time.time()
    for nombre, paso, suelto in RATON:
        n = pasos_hechos()
        mandar([paso])
        esperar(n + 1, 20)
        libre, ve, foco = puntero(p.pid)
        print(f"{nombre:14s} puntero {'libre' if libre else 'preso en la ventana'}, {'visible' if ve else 'oculto'}, el juego {'tiene' if foco else 'NO tiene'} el foco")
        if sin_tocar() < time.time() - marca - 3:
            print("ratón a medias: alguien ha vuelto al ordenador")
            break
        if not foco:
            fallos.append(f"sin foco {nombre}")
        elif libre != suelto or ve != suelto:
            fallos.append(f"puntero mal {nombre}")
    if tenia:
        u.SetForegroundWindow(tenia)


t0 = time.time()
p = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(juego.RAIZ / "tools/mudo.ps1"), "-Id", str(p.pid)],
                 stdin=subprocess.DEVNULL, stdout=open(SAL / "mudo.txt", "w"), stderr=subprocess.STDOUT)
if not esperar(1, 900):
    fallos.append("el juego no ha cargado")
print(f"cargado en {time.time() - t0:.0f} s")
if not esperar(len(MIRAR) + len(GRABAR), 120):
    fallos.append("no han terminado los pasos de la brújula y la grabación")
if "--sin-raton" not in sys.argv and p.poll() is None:
    probar_raton()
mandar([dict(tipo="salir")])
try:
    p.wait(20)
except subprocess.TimeoutExpired:
    p.kill()
    print("AVISO: no ha salido solo; lo cierro")

nuevos = [f for f in (set(VIDEOS.glob("*")) if VIDEOS.exists() else set()) - antes]
mp4 = [f for f in nuevos if f.suffix == ".mp4"]
print("ficheros nuevos:", [f.name for f in nuevos])
if len(mp4) != 1 or len(nuevos) != 1:
    fallos.append("debía quedar un solo vídeo")
if mp4:
    v = mp4[0]
    d = json.loads(subprocess.run([str(FF / "ffprobe.exe"), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(v)], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout)
    for s in d["streams"]:
        print("  ", s["codec_type"], s["codec_name"], s.get("width", ""), s.get("height", ""), s.get("avg_frame_rate", ""), f"{float(s.get('duration', 0)):.2f} s")
    tipos = {s["codec_type"]: float(s.get("duration", 0)) for s in d["streams"]}
    if set(tipos) != {"video", "audio"} or abs(tipos["video"] - tipos["audio"]) > 0.4 or not 7 < tipos["video"] < 14:
        fallos.append("pistas o duración raras")
    r = subprocess.run([str(FF / "ffmpeg.exe"), "-hide_banner", "-i", str(v), "-af", "volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL).stderr
    print("  ", [x.split("] ")[1] for x in r.splitlines() if "_volume" in x])
    c = cv2.VideoCapture(str(v))
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    tiras, antes_g, quietos = [], None, 0
    for i in range(n):
        ok, im = c.read()
        if not ok:
            break
        g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (320, 180), interpolation=cv2.INTER_AREA).astype(np.int16)
        quietos += antes_g is not None and np.abs(g - antes_g).max() < 3
        antes_g = g
        if i in (2, n // 3, 2 * n // 3, n - 3):
            tiras.append(cv2.resize(im, (800, 450), interpolation=cv2.INTER_AREA))
            if im.mean() < 8:
                fallos.append("imagen negra")
    print(f"   {n} fotogramas, {quietos} repetidos")
    if len(tiras) == 4:
        cv2.imwrite(str(SAL / "hoja.jpg"), np.vstack([np.hstack(tiras[:2]), np.hstack(tiras[2:])]))
    print("vídeo:", v)
franjas = []
for i, (dice, *_) in enumerate(RUMBOS):
    im = cv2.imread(str(SAL / f"rumbo{i}.png"))
    if im is None:
        fallos.append(f"sin foto de la brújula hacia {dice}")
        continue
    a = im.shape[0]
    c = im[:int(a * 0.12), im.shape[1] // 2 - int(a * 0.44):im.shape[1] // 2 + int(a * 0.44)].copy()
    franjas += [cv2.putText(np.zeros((26, c.shape[1], 3), np.uint8), f"debe marcar {dice}", (8, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (90, 220, 255), 1, cv2.LINE_AA), c]
if franjas:
    cv2.imwrite(str(SAL / "brujula.jpg"), np.vstack(franjas))
print("BIEN" if not fallos else "FALLOS: " + "; ".join(fallos))
