"""python -X utf8 publicar.py   copia los que andan a web/gente/ (fabrica borra web/datos en cada montaje; esta carpeta no)."""
import shutil
from pathlib import Path

AQUI = Path(__file__).parent
DESTINO = AQUI.parent.parent / "web" / "gente"
(DESTINO / "caminantes").mkdir(parents=True, exist_ok=True)
for f in sorted((AQUI / "caminantes").glob("*_lod*.*")):
    if f.suffix in (".glb", ".bin"):
        shutil.copyfile(f, DESTINO / "caminantes" / f.name)
shutil.copyfile(AQUI / "caminantes.json", DESTINO / "caminantes.json")     # el índice, lo último
print("copiado a", DESTINO)
