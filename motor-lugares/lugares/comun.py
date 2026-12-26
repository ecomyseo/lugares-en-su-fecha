"""Configuración del lugar, proyección local y lectura y escritura de ficheros."""
import json
import math
import os
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

RAIZ = Path(__file__).resolve().parents[1]


class ErrorLugar(Exception):
    """Un error que se le explica a quien usa la herramienta, sin traza."""


def leer(f):
    return json.loads(Path(f).read_text(encoding='utf-8-sig'))


def escribir(f, dato, sangria=1):
    f = Path(f)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(dato, ensure_ascii=False, indent=sangria), encoding='utf-8')


def apodo(texto):
    t = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '_', t).strip('_') or 'lugar'


@dataclass
class Plano:
    """Metros locales: x al este, y al norte, con el origen en el centro (plano tangente; vale para radios de pocos km)."""
    lat0: float
    lon0: float

    @property
    def mlat(self):
        f = math.radians(self.lat0)
        return 111132.92 - 559.82 * math.cos(2 * f) + 1.175 * math.cos(4 * f)

    @property
    def mlon(self):
        f = math.radians(self.lat0)
        return 111412.84 * math.cos(f) - 93.5 * math.cos(3 * f)

    def xy(self, lat, lon):
        return ((lon - self.lon0) * self.mlon, (lat - self.lat0) * self.mlat)

    def latlon(self, x, y):
        return (self.lat0 + y / self.mlat, self.lon0 + x / self.mlon)

    def caja(self, medio):
        """(sur, oeste, norte, este) del cuadrado de semilado `medio` metros."""
        s, o = self.latlon(-medio, -medio)
        n, e = self.latlon(medio, medio)
        return (s, o, n, e)


@dataclass
class Lugar:
    nombre: str
    plano: Plano
    radio: float
    momento: datetime                  # con zona horaria
    antes: int                         # años antes de la fecha que valen como prueba
    despues: int                       # años después
    carpeta: Path                      # donde se guarda todo lo de este lugar
    fichero: Path
    extra: dict = field(default_factory=dict)

    @property
    def fecha(self):
        return self.momento.date()

    @property
    def utc(self):
        return self.momento.astimezone(timezone.utc)

    @property
    def margen(self):
        return (self.fecha.year - self.antes, self.fecha.year + self.despues)

    def ruta(self, texto):
        """Las rutas de lugar.json son relativas a la carpeta del propio lugar.json."""
        p = Path(os.path.expandvars(texto)).expanduser()
        return p if p.is_absolute() else self.fichero.parent / p

    def motor_web(self):
        for c in (self.extra.get('motor_web'), os.environ.get('MOTOR_WEB'), RAIZ.parent / 'motor-web'):
            if c:
                p = self.ruta(str(c))
                if (p / 'fabrica' / 'piezas' / 'fabrica.mjs').exists():
                    return p.resolve()
        raise ErrorLugar('No encuentro motor-web. Ponlo junto a motor-lugares, define la variable MOTOR_WEB o añade "motor_web" a lugar.json.')


def cargar_lugar(fichero):
    fichero = Path(fichero).resolve()
    if not fichero.exists():
        raise ErrorLugar(f'No existe {fichero}')
    d = leer(fichero)
    faltan = [k for k in ('nombre', 'fecha', 'hora', 'zona_horaria') if k not in d]
    if faltan or ('centro' not in d and 'caja' not in d):
        raise ErrorLugar(f'A lugar.json le faltan campos: {", ".join(faltan) or "centro (o caja)"}')
    if 'caja' in d:
        s, o, n, e = d['caja']
        if not (s < n and o < e):
            raise ErrorLugar('"caja" va como [sur, oeste, norte, este]')
        lat, lon = (s + n) / 2, (o + e) / 2
        p = Plano(lat, lon)
        radio = d.get('radio') or max((n - s) * p.mlat, (e - o) * p.mlon) / 2
    else:
        lat, lon = d['centro']
        radio = d.get('radio', 200)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ErrorLugar('"centro" va como [latitud, longitud]')
    if not 30 <= radio <= 1500:
        raise ErrorLugar('El radio tiene que estar entre 30 y 1500 metros')
    try:
        zona = ZoneInfo(d['zona_horaria'])
    except (ZoneInfoNotFoundError, ValueError):
        raise ErrorLugar(f'Zona horaria desconocida: {d["zona_horaria"]} (en Windows hace falta el paquete tzdata)')
    try:
        momento = datetime.fromisoformat(f'{d["fecha"]}T{d["hora"]}').replace(tzinfo=zona)
    except ValueError:
        raise ErrorLugar('"fecha" va como AAAA-MM-DD y "hora" como HH:MM')
    margen = d.get('margen', {})
    carpeta = Path(d['carpeta']) if 'carpeta' in d else RAIZ / 'obras' / apodo(d['nombre'])
    if not carpeta.is_absolute():
        carpeta = fichero.parent / carpeta
    return Lugar(d['nombre'], Plano(lat, lon), float(radio), momento, int(margen.get('antes', 5)), int(margen.get('despues', 10)),
                 carpeta.resolve(), fichero, d)
