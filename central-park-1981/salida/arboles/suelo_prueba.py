"""python suelo_prueba.py vista : trozo de suelo (altura y tipo) alrededor del ojo, para que ver.py lo pinte en Blender."""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
sys.path.insert(0, "D:/dev/central-park-1981/tools")
import suelo

VISTAS = {  # ojo (x, y), mira (x, y), altura de la mira sobre el suelo del ojo, lente
    "mall": ((-74.0, -463.0), (-38.0, -337.0), 6.5, 24),
    "mall2": ((-57.0, -408.0), (-30.0, -330.0), 3.0, 26),
    "ramble": ((175.0, 330.0), (215.0, 370.0), 3.5, 24),
    "lake": ((-45.0, 150.0), (-70.0, 250.0), 4.0, 28),
}
v = sys.argv[1]
ojo, mira, hm, lente = VISTAS[v]
paso, R = .75, 130
xs = np.arange(ojo[0] - R, ojo[0] + R + paso, paso)
ys = np.arange(ojo[1] - R, ojo[1] + R + paso, paso)
XX, YY = np.meshgrid(xs, ys)
ZZ = suelo.altura(XX.ravel(), YY.ravel()).reshape(XX.shape)
T = suelo.tipo(XX.ravel(), YY.ravel()).reshape(XX.shape)
agua = json.loads(Path("D:/dev/central-park-1981/datos/cotas.json").read_text(encoding="utf-8"))["agua"]
zo = float(suelo.altura(*ojo))
if suelo.es(*ojo, "agua")[0]:
    zo = agua["the_lake"]["z"]
np.savez(AQUI / "_trabajo" / f"suelo_{v}.npz", X=XX, Y=YY, Z=ZZ, T=T, nombres=np.array(suelo.NOMBRES), ojo=np.array(ojo), mira=np.array(mira),
         zo=zo, hm=hm, lente=lente, agua=np.array([(a["centro"][0], a["centro"][1], a["z"]) for k, a in agua.items()]))
