"""Copia congelada de las piezas de un proyecto y montaje del juego con ella, sin esperar a que terminen los que siguen puliendo.

    python -X utf8 D:/dev/motor-web/fabrica/foto_fija.py D:/dev/<proyecto>            copia salida/ y web/ a _monta/ y pasa la fábrica allí
    python -X utf8 D:/dev/motor-web/fabrica/foto_fija.py D:/dev/<proyecto> --copiar   solo la copia

Una pieza que esté a medias (le falta su instancias.json o una malla que nombra, o ha cambiado hace menos de 20 s) se deja como
estaba en la copia anterior y se avisa. El juego se sirve desde _monta/web, así que lo que se pisa nunca es lo que se está rehaciendo.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

FUERA = {'renders', '_trabajo', '__pycache__', 'registros'}


def ficheros(d):
    for f in d.rglob('*'):
        if f.is_file() and not FUERA & set(f.relative_to(d).parts):
            yield f


def entera(d):
    """Lo que le falta a la pieza y segundos desde su último cambio. Una carpeta sin mallas (dibujos, texturas comunes) vale siempre."""
    ins = d / 'instancias.json'
    if not ins.exists():
        return (['instancias.json'], 0) if any(d.glob('*.glb')) else ([], 1e9)
    try:
        mallas = json.loads(ins.read_text(encoding='utf-8')).get('mallas', {})
    except ValueError:
        return ['instancias.json a medias'], 0
    faltan, ultimo = [], ins.stat().st_mtime
    for n, ficha in mallas.items():
        for k in range(ficha.get('lods', 1) if isinstance(ficha, dict) else 1):
            g = d / (n + (f'_lod{k}' if k else '') + '.glb')
            if g.exists():
                ultimo = max(ultimo, g.stat().st_mtime)
            elif k == 0:                                # sin _lod1 no es un fallo: el aire acondicionado, por ejemplo, de lejos no existe
                faltan.append(g.name)
    return faltan, time.time() - ultimo


def copiar(de, a):
    """Deja «a» igual que «de»: copia lo distinto y quita lo que la pieza ya no tiene."""
    a.mkdir(parents=True, exist_ok=True)
    vistos, n = set(), 0
    for f in ficheros(de):
        g = a / f.relative_to(de)
        vistos.add(g)
        s = f.stat()
        if not g.exists() or g.stat().st_size != s.st_size or abs(g.stat().st_mtime - s.st_mtime) > .01:
            g.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, g)
            n += 1
    for g in list(a.rglob('*')):
        if g.is_file() and g not in vistos:
            g.unlink()
    return n


def poner_al_dia(de, a):
    """Copia lo nuevo de web/ sin pisar lo que la fábrica haya escrito después en la copia (web/datos) ni borrar nada."""
    for f in de.rglob('*'):
        if f.is_file():
            g = a / f.relative_to(de)
            if not g.exists() or f.stat().st_mtime > g.stat().st_mtime + .01:
                g.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, g)


def main(argumentos):
    R = Path(argumentos[0]).resolve()
    SAL, M = R / 'salida', R / '_monta'
    if not SAL.is_dir():
        sys.exit(f'{R} no tiene carpeta salida/')
    viejas = []
    for d in sorted(p for p in SAL.iterdir() if p.is_dir()):
        faltan, quieta = entera(d)
        if faltan or quieta < 20:
            tiene = (M / 'salida' / d.name / 'instancias.json').exists()
            viejas.append(f"{d.name} ({len(faltan)} ficheros sin acabar; {'queda la copia anterior' if tiene else 'NO ENTRA'})")
            continue
        n = copiar(d, M / 'salida' / d.name)
        if n:
            print(d.name, n, 'ficheros nuevos', flush=True)
    poner_al_dia(R / 'web', M / 'web')
    luz = R / 'web/luz_zona.json'
    if luz.exists():
        (M / 'web/luz_zona.json').write_text(luz.read_text(encoding='utf-8').replace(f'{R.as_posix()}/', f'{M.as_posix()}/'), encoding='utf-8')
    print('sin poner al día:', viejas or 'ninguna', flush=True)
    if '--copiar' in argumentos:
        return 0
    (R / 'registros').mkdir(exist_ok=True)
    with open(R / 'registros/fabrica.log', 'w', encoding='utf-8') as sal:
        r = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('piezas') / 'fabrica.mjs'), str(M / 'web')], stdin=subprocess.DEVNULL, stdout=sal, stderr=sal)
    texto = (R / 'registros/fabrica.log').read_text(encoding='utf-8', errors='replace')
    print(texto[texto.rfind('"avisos"'):][:1500] if '"avisos"' in texto and not r.returncode else texto[-1500:])
    return r.returncode


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
