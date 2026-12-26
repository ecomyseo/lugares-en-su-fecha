"""Copia congelada de Boston y montaje del juego con ella. El guion común está en D:/dev/motor-web/fabrica/foto_fija.py.

    python -X utf8 tools/foto_fija.py            copia salida/ y web/ a _monta/ y pasa la fábrica allí
    python -X utf8 tools/foto_fija.py --copiar   solo la copia
"""
import sys
from pathlib import Path

sys.path.insert(0, 'D:/dev/motor-web/fabrica')
import foto_fija  # noqa: E402

sys.exit(foto_fija.main([str(Path(__file__).resolve().parents[1]), *sys.argv[1:]]))
