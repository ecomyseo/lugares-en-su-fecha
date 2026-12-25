import glob
import importlib.util as u
import json
import struct

for m in ['trimesh', 'fast_simplification', 'PIL', 'shapely', 'scipy']:
    print(m, bool(u.find_spec(m)), end='; ')
print()
M = json.load(open('D:/dev/hermann-park-1994/salida/comun/materiales.json'))
for k in ['c_pintura', 'c_hormigon', 'c_ladrillo_pardo', 'c_cubierta_clara', 'c_ventana', 'c_hierro']:
    print(k, M[k])
quiero = '2aeeb895 96b2b3cb 01d68503 20c4121e b70b5012 d8df49f0 db9ab7d6 d2fffe5d 7e969586 ce0d5eb8 7bb626ba c79733b6 1ef90928'.split()
for f in glob.glob('D:/dev/verrazano-1980_dl/objaverse/glb/*.glb'):
    uid = f.replace('\\', '/').split('/')[-1][:8]
    if uid not in quiero:
        continue
    b = open(f, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    t = sum(j['accessors'][p['indices'] if 'indices' in p else p['attributes']['POSITION']]['count'] // 3 for m in j['meshes'] for p in m['primitives'])
    print(uid, t, 'img', len(j.get('images', [])), 'skin', len(j.get('skins', [])), 'mats', len(j.get('materials', [])), j.get('extensionsUsed'))
