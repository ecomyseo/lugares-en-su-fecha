// Color de la chapa de cada coche. Si el escenario trae el suyo (instancias.json, «colores», sacado de sus fotos) manda ese; si no, uno de los de 1980.
// En lineal: blanco, crema, amarillo, dorado, verde oliva, verde, azul claro, azul marino, gris, marrón, granate, rojo, negro
const CHAPA = [[.60, .60, .57], [.55, .53, .45], [.46, .34, .07], [.38, .29, .14], [.16, .19, .10], [.028, .072, .040], [.075, .14, .22], [.018, .032, .095],
	[.33, .34, .35], [.12, .085, .055], [.13, .012, .012], [.30, .025, .015], [.016, .016, .018]];

/** Deja en a[o..o+2] la raíz del color de la copia i de una malla (en raíz, los oscuros no se pierden en 8 bits). */
export function chapa(a, o, nombre, i, suyo) {
	let h = 0;
	if (!suyo) for (const c of nombre) h = (h * 31 + c.charCodeAt(0)) % 65521;      // para que la primera copia de cada modelo no sea siempre blanca
	const color = suyo || CHAPA[(h + i * 5 + Math.floor(i / 13) * 3) % 13];
	for (let k = 0; k < 3; k++) a[o + k] = Math.sqrt(color[k]);
	return a;
}
