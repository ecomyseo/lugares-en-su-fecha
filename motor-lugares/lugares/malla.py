"""Mallas y GLB. Se trabaja en ejes del juego (x este, y norte, z arriba) y se escribe en los de glTF (x, z, -y)."""
import json
import struct

import numpy as np


def lineal(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


class Malla:
    def __init__(self):
        self.partes = {}                 # ranura -> listas de (pos, nor, uv, col, idx)

    def anadir(self, ranura, pos, uv, idx, color=(1, 1, 1, 1), nor=None):
        pos = np.asarray(pos, np.float32).reshape(-1, 3)
        idx = np.asarray(idx, np.uint32).reshape(-1, 3)
        if not len(idx):
            return
        if nor is None:                  # caras planas: un vértice por esquina
            pos = pos[idx.ravel()]
            uv = np.asarray(uv, np.float32).reshape(-1, 2)[idx.ravel()]
            color = np.asarray(color, np.float32)
            if color.ndim == 2:
                color = color[idx.ravel()]
            t = pos.reshape(-1, 3, 3)
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            nor = np.repeat(n, 3, axis=0)
            idx = np.arange(len(pos), dtype=np.uint32).reshape(-1, 3)
        col = np.asarray(color, np.float32)
        if col.ndim == 1:
            col = np.tile(np.append(col, 1)[:4] if len(col) == 3 else col, (len(pos), 1))
        self.partes.setdefault(ranura, []).append((pos, np.asarray(nor, np.float32), np.asarray(uv, np.float32).reshape(-1, 2), col.astype(np.float32), idx))

    def cuad(self, ranura, a, b, c, d, uv=None, color=(1, 1, 1, 1)):
        """Cuadrilátero a-b-c-d en sentido antihorario visto desde el lado al que mira."""
        if uv is None:
            u = float(np.linalg.norm(np.subtract(b, a)))
            v = float(np.linalg.norm(np.subtract(d, a)))
            uv = [(0, 0), (u, 0), (u, v), (0, v)]
        p = np.array((a, b, c, d), np.float32)
        n = np.cross(p[2] - p[0], p[3] - p[1])
        n /= max(np.linalg.norm(n), 1e-9)
        self.anadir(ranura, p, uv, [(0, 1, 2), (0, 2, 3)], color, np.tile(n, (4, 1)))

    def triangulos(self):
        return sum(len(p[4]) for l in self.partes.values() for p in l)

    def unido(self, ranura):
        partes = self.partes[ranura]
        base = np.cumsum([0] + [len(p[0]) for p in partes[:-1]])
        return [np.concatenate([p[k] for p in partes]) for k in range(4)] + [np.concatenate([p[4] + b for p, b in zip(partes, base)])]

    def glb(self, fichero):
        cuerpo, vistas, accesores, prims, materiales = bytearray(), [], [], [], []

        def acc(a, tipo, comp, minmax=False):
            while len(cuerpo) % 4:
                cuerpo.append(0)
            vistas.append({'buffer': 0, 'byteOffset': len(cuerpo), 'byteLength': a.nbytes})
            cuerpo.extend(a.tobytes())
            d = {'bufferView': len(vistas) - 1, 'componentType': comp, 'count': len(a) if a.ndim > 1 else a.size, 'type': tipo}
            if minmax:
                d['min'], d['max'] = a.min(0).tolist(), a.max(0).tolist()
            accesores.append(d)
            return len(accesores) - 1

        def gltf(v):
            return np.ascontiguousarray(np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype('<f4'))

        for ranura in self.partes:
            pos, nor, uv, col, idx = self.unido(ranura)
            materiales.append({'name': ranura})
            prims.append({'attributes': {'POSITION': acc(gltf(pos), 'VEC3', 5126, True), 'NORMAL': acc(gltf(nor), 'VEC3', 5126),
                                         'TEXCOORD_0': acc(np.ascontiguousarray(uv.astype('<f4')), 'VEC2', 5126), 'COLOR_0': acc(np.ascontiguousarray(col.astype('<f4')), 'VEC4', 5126)},
                          'indices': acc(np.ascontiguousarray(idx.ravel().astype('<u4')), 'SCALAR', 5125), 'material': len(materiales) - 1})
        while len(cuerpo) % 4:
            cuerpo.append(0)
        j = json.dumps({'asset': {'version': '2.0', 'generator': 'motor-lugares'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': prims}],
                        'materials': materiales, 'accessors': accesores, 'bufferViews': vistas, 'buffers': [{'byteLength': len(cuerpo)}]}, separators=(',', ':')).encode()
        j += b' ' * (-len(j) % 4)
        with open(fichero, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(j) + 8 + len(cuerpo)))
            f.write(struct.pack('<I4s', len(j), b'JSON') + j)
            f.write(struct.pack('<I4s', len(cuerpo), b'BIN\0') + bytes(cuerpo))


def leer_glb(fichero):
    """[(ranura, pos en ejes del juego, nor, uv, col, idx)] de un GLB escrito por esta clase."""
    b = open(fichero, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    j = json.loads(b[20:20 + n])
    datos = b[20 + n + 8:]
    formas = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'SCALAR': 1}

    def acc(k):
        a = j['accessors'][k]
        v = j['bufferViews'][a['bufferView']]
        m = formas[a['type']]
        x = np.frombuffer(datos, {5126: '<f4', 5125: '<u4'}[a['componentType']], a['count'] * m, v['byteOffset'])
        return x.reshape(-1, m) if m > 1 else x

    def juego(v):
        return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)

    out = []
    for p in j['meshes'][0]['primitives']:
        a = p['attributes']
        out.append((j['materials'][p['material']]['name'], juego(acc(a['POSITION'])), juego(acc(a['NORMAL'])), acc(a['TEXCOORD_0']), acc(a['COLOR_0']), acc(p['indices']).reshape(-1, 3)))
    return out


def pieza(carpeta, mallas, instancias, materiales, info):
    """Escribe salida/<pieza>/: los GLB (con _lod1, _lod2 si los hay), instancias.json y materiales.json.
    mallas: {nombre: [Malla nivel 0, (nivel 1), (nivel 2)]}; instancias: {nombre: [[x, y, z, giro, escala]]}."""
    carpeta.mkdir(parents=True, exist_ok=True)
    for f in carpeta.glob('*.glb'):
        f.unlink()
    meta = {}
    for nombre, niveles in mallas.items():
        for k, m in enumerate(niveles):
            m.glb(carpeta / (nombre + ('' if not k else f'_lod{k}') + '.glb'))
        meta[nombre] = dict({'lods': len(niveles), 'colision': 'ninguna', 'sombra': True, 'distancia_max': 0}, **info.get(nombre, {}))
    (carpeta / 'instancias.json').write_text(json.dumps({'mallas': meta, 'instancias': {n: instancias[n] for n in mallas}}), encoding='utf-8')
    (carpeta / 'materiales.json').write_text(json.dumps(materiales, indent=1), encoding='utf-8')
