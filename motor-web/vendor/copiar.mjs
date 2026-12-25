// Copia de node_modules a vendor/ solo lo que se carga al jugar (con las rutas que esperan sus import).
import {cpSync, mkdirSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const v = dirname(fileURLToPath(import.meta.url)), three = join(v, '../node_modules/three');
const copiar = (de, a) => { mkdirSync(dirname(join(v, a)), {recursive: true}); cpSync(join(three, de), join(v, a), {recursive: true}); };

for (const f of ['three.module.js', 'three.core.js']) copiar('build/' + f, 'three/' + f);
for (const f of ['loaders/GLTFLoader.js', 'loaders/KTX2Loader.js', 'loaders/HDRLoader.js', 'utils/BufferGeometryUtils.js',
	'utils/SkeletonUtils.js', 'utils/WorkerPool.js', 'libs/meshopt_decoder.module.js', 'libs/zstddec.module.js', 'libs/ktx-parse.module.js',
	'math/ColorSpaces.js', 'libs/basis']) copiar('examples/jsm/' + f, 'three/addons/' + f);
copiar('LICENSE', 'three/LICENSE');
