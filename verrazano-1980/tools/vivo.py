"""El juego abierto a la espera de órdenes: para calibrar luz y mirar vistas sin volver a cargar (cargar cuesta minutos).

    python tools/vivo.py abrir [--foto]                          lo arranca sin ventana y espera a que termine de cargar
    python tools/vivo.py ver [--foto] 02_parque "x,y,altura:mx,my,mz:fov" [Clase.Prop=valor ...] [consola:orden ...] [recapturar]
                                                                 aplica los cambios, hace las fotos y las junta en renders/vivo/hoja.jpg
    python tools/vivo.py cerrar
"""
import ctypes
import json
import os
import signal
import subprocess
import sys
import time

import cv2
import numpy as np

import juego

SAL = juego.RAIZ / "renders" / "vivo"
REG = juego.RAIZ / "renders" / "vivo.log"
PID = SAL / "pid.txt"


def lineas():
    if not REG.exists():
        return []
    return [x[x.find("GUION"):] for x in REG.read_text(encoding="utf-8", errors="ignore").splitlines() if "GUION " in x]


def esperar(cosa, tope):
    t = time.time()
    while time.time() - t < tope:
        if cosa():
            return True
        time.sleep(0.5)
    return False


def abrir(foto):
    SAL.mkdir(parents=True, exist_ok=True)
    REG.unlink(missing_ok=True)
    (SAL / "orden.json").unlink(missing_ok=True)
    pasos = ([{"tipo": "consola", "orden": o, "s": 0.05} for o in juego.FOTO] if foto else []) + [{"tipo": "recapturar", "s": 0.5}]
    guion = SAL / "guion.json"
    guion.write_text(json.dumps({"salida": SAL.as_posix(), "pasos": pasos}), encoding="utf-8")
    p = subprocess.Popen([str(juego.EDITOR), str(juego.PROYECTO), "/Game/Verrazano/Mapa", "-game", f"-VGuion={guion.as_posix()}",
                          f"-VVivo={SAL.as_posix()}", "-RenderOffscreen", "-ForceRes", f"-ResX={juego.TAM[0]}", f"-ResY={juego.TAM[1]}",
                          "-unattended", "-nosplash", "-nosound", f"-abslog={REG.as_posix()}", "-ExecCmds=r.VSync 0,t.MaxFPS 0"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    PID.write_text(str(p.pid))
    print("juego abierto, pid", p.pid)
    if "--sin-esperar" not in sys.argv:
        print("cargado" if esperar(lambda: any("paso " in x for x in lineas()[-1:]) and len([x for x in lineas() if " paso " in x]) >= len(pasos), 900)
              else "AVISO: no ha terminado de cargar")


def ver(args):
    pasos, fotos = [], []
    if "--foto" in sys.argv:
        args = ["consola:" + o for o in juego.FOTO] + ["recapturar"] + args
    for a in args:
        if a.startswith("consola:"):
            pasos.append({"tipo": "consola", "orden": a[8:], "s": 0.1})
        elif a == "recapturar":
            pasos.append({"tipo": "recapturar", "s": 0.5})
        elif "=" in a:
            k, v = a.split("=", 1)
            c, prop = k.split(".", 1)
            pasos.append({"tipo": "fijar", "clase": c, "prop": prop, "valor": v, "s": 0.1})
        elif ":" in a:
            q = a.split(":")
            x, y, h = (float(v) for v in q[0].split(","))
            m = [float(v) for v in q[1].split(",")]
            n = q[3] if len(q) > 3 else f"v{len(fotos):02d}"
            pasos.append({"tipo": "camara", "pos": [x, y], "base": q[4] if len(q) > 4 else "terreno", "altura": h, "mira": m,
                          "fov": float(q[2]) if len(q) > 2 else 70, "s": SEG, "foto": n})
            fotos.append(n)
        else:
            n = juego.pasos_de_camaras([a], segundos=SEG)
            if not n:
                raise SystemExit("cámara desconocida: " + a)
            pasos += n
            fotos += [p["foto"] for p in n]
    for f in fotos:
        (SAL / f"{f}.png").unlink(missing_ok=True)
    antes = len(lineas())
    tmp = SAL / "orden.tmp"
    tmp.write_text(json.dumps({"pasos": pasos}), encoding="utf-8")
    tmp.replace(SAL / "orden.json")
    if not esperar(lambda: sum(1 for x in lineas()[antes:] if x.startswith("GUION paso ")) >= len(pasos), 60 + 14 * len(pasos)):
        print("AVISO: no han terminado todos los pasos")
    esperar(lambda: all((SAL / f"{f}.png").exists() for f in fotos), 20)
    time.sleep(0.6)
    for x in lineas()[antes:]:
        if "fijar" in x or "foto" in x:
            print(x[:210])
    ims = [cv2.imread(str(SAL / f"{f}.png")) for f in fotos if (SAL / f"{f}.png").exists()]
    if ims:
        n = len(ims)
        col = 1 if n < 3 else 2
        w = 1200 if col == 1 else 960
        ims = [cv2.resize(i, (w, int(i.shape[0] * w / i.shape[1])), interpolation=cv2.INTER_AREA) for i in ims]
        while len(ims) % col:
            ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(str(SAL / "hoja.jpg"), np.vstack([np.hstack(ims[i:i + col]) for i in range(0, len(ims), col)]), [1, 90])
        print("fotos", n, "->", SAL / "hoja.jpg")


def vive(pid):
    """Si ese PID sigue siendo un Unreal en marcha (Windows reparte otra vez los números)."""
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000 | 0x100000, False, pid)                                # consultar y esperar
    if not h:
        return False
    h = ctypes.c_void_p(h)
    nombre, largo = ctypes.create_unicode_buffer(1024), ctypes.c_ulong(1024)
    k.QueryFullProcessImageNameW(h, 0, nombre, ctypes.byref(largo))
    en_marcha = k.WaitForSingleObject(h, 0) == 258                                  # 258: la espera vence, no ha terminado
    k.CloseHandle(h)
    return en_marcha and "UnrealEditor" in nombre.value


def cerrar():
    if not PID.exists() or not vive(int(PID.read_text())):
        PID.unlink(missing_ok=True)
        print("no había ningún juego abierto")
        return
    pid = int(PID.read_text())
    (SAL / "orden.json").write_text(json.dumps({"pasos": [{"tipo": "salir"}]}), encoding="utf-8")
    modo = "cerrado"
    if not esperar(lambda: not vive(pid), 25):              # todavía cargando no atiende la orden
        os.kill(pid, signal.SIGTERM)
        modo = "cerrado a la fuerza"
        if not esperar(lambda: not vive(pid), 20):
            raise SystemExit(f"NO se ha cerrado: sigue el proceso {pid}")
    PID.unlink()
    print(modo)


SEG = 2.5
if __name__ == "__main__":
    o = sys.argv[1]
    if o == "abrir":
        abrir("--foto" in sys.argv)
    elif o == "ver":
        ver([a for a in sys.argv[2:] if not a.startswith("--")])
    else:
        cerrar()
