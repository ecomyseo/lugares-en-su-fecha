"""python -X utf8 tools/completo.py [segundos] : espera a que en salida/ estén todas las mallas que nombran los instancias.json y a que lleven 40 s sin cambiar.
Se pasa antes de la fábrica: si otra tarea está rehaciendo una pieza, la fábrica se encuentra ficheros borrados y falla a medias. Sale con 1 si se acaba el plazo."""
import json
import sys
import time
from pathlib import Path

SAL = Path(__file__).resolve().parents[1] / 'salida'


def estado():
    """Mallas que faltan y segundos desde el último cambio."""
    faltan, ultimo = [], 0.0
    for f in SAL.glob('*/instancias.json'):
        try:
            mallas = json.loads(f.read_text(encoding='utf-8')).get('mallas', {})
        except (OSError, ValueError):
            return [f'{f.parent.name}/instancias.json a medias'], 0.0
        for n, ficha in mallas.items():
            lods = ficha.get('lods', 1) if isinstance(ficha, dict) else 1
            for k in range(lods):
                g = f.parent / (n + (f'_lod{k}' if k else '') + '.glb')
                try:
                    ultimo = max(ultimo, g.stat().st_mtime)
                except OSError:
                    k < 2 and faltan.append(f'{f.parent.name}/{g.name}')      # sin _lod2, la fábrica se apaña con el anterior
    return faltan, time.time() - ultimo


def main():
    fin = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 0)
    while True:
        faltan, quieto = estado()
        if not faltan and quieto > 40:
            print('completo')
            return 0
        if time.time() > fin:
            print(f'faltan {len(faltan)}: {faltan[:5]}' if faltan else f'todavía cambia (hace {quieto:.0f} s)')
            return 1
        time.sleep(5)


if __name__ == '__main__':
    sys.exit(main())
