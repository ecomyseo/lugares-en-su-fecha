"""python -X utf8 _rejilla.py : alturas y tipos de tools/suelo.py a 1 m para gen.py (Blender no tiene PIL)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "tools"))
import suelo  # noqa: E402

xs, ys = np.arange(-1200.0, 151.0), np.arange(-1300.0, 1.0)
X, Y = np.meshgrid(xs, ys)
np.savez_compressed(Path(__file__).with_name("_rejilla.npz"), z=suelo.altura(X.ravel(), Y.ravel()).reshape(X.shape).astype(np.float32),
                    t=suelo.tipo(X.ravel(), Y.ravel()).reshape(X.shape).astype(np.uint8), nombres=np.array(suelo.NOMBRES))
print("hecho", X.shape)
