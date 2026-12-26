// node servidor.mjs <carpeta web> [puerto]. Sirve la web del juego y, además, /src y /vendor de motor-web. Solo 127.0.0.1.
import {createServer} from 'node:http';
import {createReadStream, existsSync, statSync} from 'node:fs';
import {basename, dirname, extname, join, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

const motor = dirname(fileURLToPath(import.meta.url));
const web = resolve(process.argv[2] || '.'), puerto = +process.argv[3] || 8765;
// tecla O: /hoy/ es el mismo lugar hoy. Si no está dentro de la web, se busca en el proyecto de al lado (hermann-park-1994 -> hermann-park-hoy)
const vecino = join(dirname(web), '..', basename(dirname(web)).replace(/-\d{4}$/, '-hoy'), 'web');
const hoy = !existsSync(join(web, 'hoy')) && existsSync(vecino) && vecino !== web ? vecino : null;
const TIPOS = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
	'.json': 'application/json; charset=utf-8', '.css': 'text/css; charset=utf-8', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary',
	'.ktx2': 'image/ktx2', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ico': 'image/x-icon',
	'.ogg': 'audio/ogg', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.webm': 'video/webm'};

createServer((q, r) => {
	let ruta;
	try { ruta = decodeURIComponent(new URL(q.url, 'http://x').pathname); } catch { r.writeHead(400).end(); return; }
	if (ruta === '/favicon.ico') { r.writeHead(204).end(); return; }
	const aHoy = hoy && ruta.startsWith('/hoy/');
	const base = /^\/(src|vendor)\//.test(ruta) ? motor : aHoy ? hoy : web;
	let f = join(base, aHoy ? ruta.slice(4) : ruta), s;
	if (f !== base && !f.startsWith(base + sep)) { r.writeHead(403).end(); return; }
	try {
		s = statSync(f);
		if (s.isDirectory()) { f = join(f, 'index.html'); s = statSync(f); }
	} catch {
		console.error('404', ruta);
		r.writeHead(404, {'Content-Type': 'text/plain; charset=utf-8'}).end('No existe ' + ruta);
		return;
	}
	// En los datos la caché es larga menos en los .json: el motor les añade ?v=<fecha del json> y así un horneado nuevo se ve al recargar.
	const dato = /^\/(hoy\/)?datos[^/]*\//.test(ruta) && !f.endsWith('.json');
	const h = {'Content-Type': TIPOS[extname(f).toLowerCase()] || 'application/octet-stream', 'Accept-Ranges': 'bytes',
		'Cache-Control': dato ? 'public, max-age=31536000, immutable' : 'no-cache', 'Last-Modified': s.mtime.toUTCString()};
	if (!dato && q.headers['if-modified-since'] === h['Last-Modified']) { r.writeHead(304, h).end(); return; }
	let ini = 0, fin = s.size - 1, estado = 200;
	const m = /^bytes=(\d*)-(\d*)$/.exec(q.headers.range || '');
	if (m && (m[1] || m[2])) {
		if (m[1]) { ini = +m[1]; if (m[2]) fin = Math.min(fin, +m[2]); } else ini = Math.max(0, s.size - m[2]);
		if (ini > fin) { r.writeHead(416, {'Content-Range': `bytes */${s.size}`}).end(); return; }
		estado = 206;
		h['Content-Range'] = `bytes ${ini}-${fin}/${s.size}`;
	}
	h['Content-Length'] = fin - ini + 1;
	r.writeHead(estado, h);
	if (q.method === 'HEAD' || !s.size) r.end();
	else createReadStream(f, {start: ini, end: fin}).on('error', e => { console.error(e.message); r.destroy(); }).pipe(r);
}).listen(puerto, '127.0.0.1', () => console.log(`http://127.0.0.1:${puerto}/  ->  ${web}`));
