"""Sonido de ambiente del juego, sintetizado (sin muestras ajenas) salvo las gaviotas, que son grabaciones libres.

    python tools/sonido_sintesis.py [viento agua ...]   -> datos/sonido/*.wav (48 kHz, 16 bits)

Los bucles se construyen en frecuencia con un número entero de ciclos, así que empalman sin chasquido.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfiltfilt

RAIZ = Path("D:/dev/verrazano-1980")
SAL = RAIZ / "datos" / "sonido"
SAL.mkdir(parents=True, exist_ok=True)
HZ = 48000
R = np.random.default_rng(1980)


def ruido(n, forma):
    """Ruido periódico de n muestras cuyo espectro de amplitud es forma(frecuencia)."""
    f = np.fft.rfftfreq(n, 1 / HZ)
    e = np.exp(2j * np.pi * R.random(f.size)) * forma(np.maximum(f, 1e-3)) * np.sqrt(-2 * np.log(R.random(f.size) + 1e-12))
    e[0] = 0
    x = np.fft.irfft(e, n)
    return x / x.std()


def lento(n, tope, minimo=0.0):
    """Vaivén periódico y lento (ráfagas), media 0 y desviación 1, con frecuencias entre minimo y tope."""
    return ruido(n, lambda f: ((f <= tope) & (f >= minimo)) / np.sqrt(f + 0.02))


def banda(a, b, orden=2):
    """Curva de amplitud de una banda de paso."""
    return lambda f: 1 / np.sqrt(1 + (a / f) ** (2 * orden)) / np.sqrt(1 + (f / b) ** (2 * orden))


def db(v):
    return 10 ** (v / 20)


def guardar(nombre, x, pico=None, rms=None):
    x = np.asarray(x, np.float64)
    if rms is not None:
        x = x / np.sqrt((x ** 2).mean()) * db(rms)
    if pico is not None:
        x = x / np.abs(x).max() * db(pico)
    recorte = float((np.abs(x) > 0.98).mean())
    x = np.tanh(x * 0.98) if recorte > 0 else x
    wavfile.write(str(SAL / f"{nombre}.wav"), HZ, (np.clip(x, -1, 1) * 32767).astype(np.int16))
    print(f"{nombre:18s} {len(x) / HZ:6.1f} s  {'estéreo' if x.ndim == 2 else 'mono':8s} rms {20 * np.log10(np.sqrt((x ** 2).mean())):6.1f} dB  "
          f"pico {20 * np.log10(np.abs(x).max()):5.1f} dB  recorte {recorte:.5f}")


def viento():
    """Aire en las copas de octubre: soplo grave con ráfagas y crujido de hojas secas que sigue a la ráfaga."""
    n = 48 * HZ
    raf = lento(n, 0.22, 0.02)
    canales = []
    for _ in range(2):
        g = 0.8 * raf + 0.35 * lento(n, 0.6, 0.05)
        soplo = ruido(n, lambda f: banda(110, 520, 1)(f) / np.sqrt(f)) * np.exp(0.55 * g)
        hojas = ruido(n, lambda f: banda(1800, 5200, 2)(f)) * np.exp(1.05 * g) * 0.17
        crepita = np.zeros(n)
        cuantos = int(48 * 26)
        dens = np.exp(1.3 * g[:: HZ // 100])
        pos = R.choice(len(dens), cuantos, p=dens / dens.sum()) * (HZ // 100) + R.integers(0, HZ // 100, cuantos)
        for p, amp in zip(pos, R.exponential(1.0, cuantos)):
            largo = int(R.integers(60, 260))
            golpe = R.standard_normal(largo) * np.exp(-np.arange(largo) / (largo / 4)) * amp
            i = (p + np.arange(largo)) % n
            crepita[i] += golpe
        esp = np.fft.rfft(crepita)
        crepita = np.fft.irfft(esp * banda(2500, 7500, 2)(np.maximum(np.fft.rfftfreq(n, 1 / HZ), 1e-3)), n)
        canales.append(soplo + hojas + crepita / max(crepita.std(), 1e-9) * 0.06)
    guardar("viento", np.stack(canales, 1), rms=-27)


def ciudad():
    """Rumor lejano: tráfico de la Belt y de la autopista como un zumbido ancho, sin sucesos reconocibles."""
    n = 40 * HZ
    comun = ruido(n, lambda f: banda(38, 170, 1)(f) / f ** 0.6)
    canales = []
    for _ in range(2):
        grave = 0.75 * comun + 0.65 * ruido(n, lambda f: banda(38, 170, 1)(f) / f ** 0.6)
        rodar = ruido(n, banda(350, 1150, 1)) * np.exp(0.35 * lento(n, 0.15, 0.02)) * 0.16
        canales.append(grave * np.exp(0.12 * lento(n, 0.1, 0.02)) + rodar)
    guardar("ciudad", np.stack(canales, 1), rms=-30)


def agua():
    """Oleaje corto de bahía contra la escollera: lamidas irregulares, chapoteo y borboteo entre piedras."""
    n = 36 * HZ
    x = ruido(n, banda(300, 1600, 1)) * 0.10 * np.exp(0.5 * lento(n, 0.5, 0.05))
    t0 = 0.0
    while t0 < 36:
        dur = R.uniform(0.9, 2.3)
        m = int(dur * HZ)
        t = np.arange(m) / HZ
        sube = R.uniform(0.18, 0.5)
        env = np.where(t < sube, (t / sube) ** 1.6, np.exp(-(t - sube) / R.uniform(0.25, 0.7)))
        sop = butter(2, [R.uniform(260, 480), R.uniform(1500, 3600)], "bandpass", fs=HZ, output="sos")
        ola = sosfilt(sop, R.standard_normal(m)) * env
        ola = ola / ola.std() * R.uniform(0.35, 1.0) * 0.55
        for _ in range(int(R.integers(3, 14))):                       # burbujas: senos amortiguados que suben un poco de tono
            b = int(R.uniform(0.02, 0.07) * HZ)
            p = int(R.uniform(sube * 0.6, dur * 0.8) * HZ)
            tb = np.arange(b) / HZ
            f0 = R.uniform(380, 1300)
            tono = np.sin(2 * np.pi * (f0 * tb + f0 * R.uniform(1.5, 5) * tb ** 2)) * np.exp(-tb / R.uniform(0.006, 0.02))
            q = min(b, m - p)
            if q > 0:
                ola[p: p + q] += tono[:q] * R.uniform(0.1, 0.55)
        i = (int(t0 * HZ) + np.arange(m)) % n
        x[i] += ola
        t0 += R.uniform(0.35, 1.25)
    guardar("agua", x, rms=-23)


def coche():
    """Un coche americano de los setenta a 50 km/h: rodadura y un V8 a unas 1.500 vueltas. El juego sube o baja el tono con la velocidad."""
    n = 10 * HZ
    rueda = ruido(n, lambda f: banda(420, 1050, 1)(f) * (1 + 1.2 * np.exp(-((f - 900) / 260) ** 2)))
    rueda *= np.exp(0.10 * lento(n, 3, 0.2))
    t = np.arange(n) / HZ
    f0 = 12.5                                                        # ciclo de cuatro tiempos a 1.500 vueltas: 12,5 Hz; explosiones a 100 Hz
    fase = 2 * np.pi * f0 * t + 0.25 * lento(n, 1.2, 0.1)
    motor = np.zeros(n)
    for k in range(1, 61):
        a = (1.0 if k % 8 == 0 else 0.34 if k % 4 == 0 else 0.12) / (k / 8) ** 0.95
        motor += a * np.sin(k * fase + R.uniform(0, 2 * np.pi)) * (1 + 0.22 * lento(n, 9, 0.5))
    escape = ruido(n, banda(60, 260, 2)) * 0.25
    x = rueda * 0.62 + motor / motor.std() * 0.55 + escape
    guardar("coche", x, rms=-20)


def puente():
    """Debajo del tablero: zumbido de la losa de rejilla y el doble golpe de los ejes al cruzar las juntas."""
    n = 40 * HZ
    x = ruido(n, lambda f: banda(70, 330, 1)(f) * (1 + 2.0 * np.exp(-((f - 185) / 40) ** 2))) * 0.34 * np.exp(0.25 * lento(n, 0.4, 0.03))
    t0 = 0.0
    while t0 < 40:
        fuerza = R.uniform(0.25, 1.0) ** 1.5
        for eje in (0.0, R.uniform(0.115, 0.165)):
            m = int(0.5 * HZ)
            t = np.arange(m) / HZ
            golpe = (np.sin(2 * np.pi * 58 * t * (1 - 0.25 * t)) * np.exp(-t / 0.07) + 0.55 * np.sin(2 * np.pi * 142 * t) * np.exp(-t / 0.045)
                     + 0.30 * R.standard_normal(m) * np.exp(-t / 0.018))
            i = (int((t0 + eje) * HZ) + np.arange(m)) % n
            x[i] += golpe * fuerza * 1.3
        t0 += R.exponential(1.1) + 0.12
    # eco del acero y del agua
    seco = x.copy()
    for r, g in ((0.071, 0.32), (0.133, 0.24), (0.211, 0.17), (0.317, 0.11), (0.45, 0.07)):
        x += np.roll(seco, int(r * HZ)) * g
    guardar("puente", x, rms=-23)


def pasos():
    """Pasos de suela de cuero o goma: talón y punta, con un granulado distinto según el suelo."""
    def suelo(nombre, talon, punta, grano, dens, cola):
        for k in range(1, 6):
            m = int(0.42 * HZ)
            t = np.arange(m) / HZ
            x = np.zeros(m)
            sep = R.uniform(0.085, 0.13)
            for t1, amp in ((0.012, 1.0), (0.012 + sep, 0.55)):
                u = np.clip(t - t1, 0, None)
                vivo = t >= t1
                f = R.uniform(0.9, 1.1)
                cuerpo = np.sin(2 * np.pi * talon * f * u) * np.exp(-u / 0.016) * 0.9
                sos = butter(2, [punta[0] * f, punta[1] * f], "bandpass", fs=HZ, output="sos")
                roce = sosfilt(sos, R.standard_normal(m) * np.exp(-u / cola) * vivo)
                x += vivo * cuerpo * amp + roce / max(np.abs(roce).max(), 1e-9) * amp * 0.75
            cuantos = R.poisson(dens)
            for _ in range(cuantos):                                  # gravilla u hojas aplastadas
                p = int(np.clip(R.gamma(2.2, 0.045), 0.0, 0.33) * HZ)
                q = int(R.uniform(0.0008, 0.006) * HZ)
                x[p: p + q] += R.standard_normal(q) * np.hanning(q) * R.exponential(0.22) * grano
            sos = butter(2, [70, 9000], "bandpass", fs=HZ, output="sos")
            x = sosfiltfilt(sos, x) * np.minimum(1, (0.42 - t) / 0.05)
            guardar(f"paso_{nombre}_{k}", x, pico=-7 if nombre == "duro" else -9)
    suelo("duro", 118, (900, 4200), 0.35, 10, 0.012)
    suelo("hojas", 92, (1800, 7000), 1.0, 95, 0.055)
    suelo("hierba", 78, (500, 2600), 0.4, 26, 0.040)


def bocina():
    """Sirena de un carguero, a lo lejos: tono grave con armónicos y la cola de la bahía."""
    n = int(9 * HZ)
    t = np.arange(n) / HZ
    env = np.clip(t / 0.35, 0, 1) * np.clip((4.2 - t) / 0.5, 0, 1)
    x = np.zeros(n)
    for f0, a in ((86.0, 1.0), (108.5, 0.7)):
        for k in range(1, 9):
            x += a / k ** 1.25 * np.sin(2 * np.pi * f0 * k * t + 0.02 * np.sin(2 * np.pi * 4.3 * t) * k)
    x = x * env + sosfilt(butter(2, [120, 500], "bandpass", fs=HZ, output="sos"), R.standard_normal(n)) * env * 0.35
    sala = R.standard_normal((int(4.0 * HZ),)) * np.exp(-np.arange(int(4.0 * HZ)) / HZ / 0.95)
    sala = sosfilt(butter(2, 700, "lowpass", fs=HZ, output="sos"), sala)
    m = n + len(sala)
    eco = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(sala, m), m)[:n]
    y = sosfilt(butter(2, 620, "lowpass", fs=HZ, output="sos"), x / np.abs(x).max() * 0.55 + eco / np.abs(eco).max() * 0.6)
    y *= np.clip((9 - t) / 1.2, 0, 1)
    guardar("bocina", y, pico=-6)


def gaviotas():
    """Reclamos sueltos recortados de grabaciones libres (créditos en datos/creditos.txt), limpios de graves y de cola."""
    import subprocess
    ffmpeg = "D:/dev-tools/ffmpeg/bin/ffmpeg.exe"
    n = 0
    for f in sorted(Path("D:/dev/verrazano-1980_dl/sonidos").glob("gaviota*.ogg")):
        b = subprocess.run([ffmpeg, "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(HZ), "-f", "f32le", "-"], stdin=subprocess.DEVNULL,
                           capture_output=True, check=True).stdout
        x = sosfiltfilt(butter(3, 650, "highpass", fs=HZ, output="sos"), np.frombuffer(b, np.float32).astype(np.float64))
        paso = HZ // 100
        e = np.sqrt(np.convolve(x ** 2, np.ones(paso * 4) / (paso * 4), "same"))[::paso]
        fondo, alto = np.percentile(e, 20), np.percentile(e, 99)
        umbral = max(fondo * 3.0, alto * 0.16)
        vivos = e > umbral
        i = 0
        while i < len(vivos):
            if not vivos[i]:
                i += 1
                continue
            j = i
            while j < len(vivos) and vivos[j: j + 45].any():          # se junta lo separado por menos de 0,45 s
                j += 1
            if 0.25 <= (j - i) / 100 <= 5.5 and e[i:j].max() > fondo * 6:
                a, z = max(0, i - 6) * paso, min(len(x), (j + 14) * paso)
                y = x[a:z].copy()
                m = min(paso * 5, len(y) // 4)
                y[:m] *= np.linspace(0, 1, m)
                y[-2 * m:] *= np.linspace(1, 0, 2 * m)
                n += 1
                guardar(f"gaviota_{n:02d}", y, pico=-6)
            i = j + 1
            if n >= 14:
                return


def comprobar():
    """Un bucle es bueno si el salto entre su última y su primera muestra es como el de dentro."""
    malos = []
    for f in sorted(SAL.glob("*.wav")):
        if f.stem.startswith(("paso", "bocina", "gaviota")):
            continue
        _, x = wavfile.read(str(f))
        x = x.astype(np.float64).reshape(len(x), -1)
        dentro = np.percentile(np.abs(np.diff(x, axis=0)), 99.9)
        junta = np.abs(x[0] - x[-1]).max()
        if junta > dentro * 1.5:
            malos.append((f.stem, float(junta), float(dentro)))
    print("empalmes:", "bien" if not malos else malos)
    return not malos


if __name__ == "__main__":
    todos = (viento, ciudad, agua, coche, puente, pasos, bocina, gaviotas)
    for hacer in todos:
        if len(sys.argv) < 2 or hacer.__name__ in sys.argv[1:]:
            hacer()
    bien = comprobar()
    (SAL / "sonido.json").write_text(json.dumps(sorted(p.stem for p in SAL.glob("*.wav")), indent=1), encoding="utf-8")
    sys.exit(0 if bien else 1)
