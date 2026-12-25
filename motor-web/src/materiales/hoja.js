// Hojas de árbol (también los árboles lejanos de tarjetas) y césped de cerca. Lecturas: color, normal (cerca) y ruido.
// COLOR_0.a = 0 marca la madera: tronco y ramas van en la misma malla y el mismo atlas que las hojas (un árbol, una llamada).
// LAMINA: árbol lejano pintado en láminas cruzadas, con su mapa de normales; la normal mira siempre a quien lo ve.

export const HOJA = /* glsl */`
uniform sampler2D mapa, ruidos;
uniform vec3 tinte;
uniform float rugosidad, variacion, transluz, chispa;
#ifdef NORMAL
uniform sampler2D mapaNormal;
#endif
void main() {
  #ifdef PELADO
    if (vUv.y < 0.875) discard;                                // en el atlas de los árboles, la madera va en la última fila
  #endif
  vec4 t = texture(mapa, vUv);
  vec2 px = fwidth(vUv * vec2(textureSize(mapa, 0)));
  float lod = max(0.0, log2(max(max(px.x, px.y), 1.0)));
  float a = t.a * (1.0 + 0.25 * lod);                          // cada nivel de mip pierde cobertura
  // grano de hoja: cuando la textura ya no distingue las hojas, lo ponen dos ruidos fijos en el mundo (ramillete y hoja)
  vec2 pr = vP.xz + vP.y * vec2(0.43, 0.71);
  float ramo = texture(ruidos, pr / 6.5).b - 0.484, fina = textureLod(ruidos, pr.yx / 1.9, max(0.0, log2(max(length(fwidth(pr)) / 1.9 * 1024.0, 1.0)))).b - 0.484;
  float lejana = clamp(lod * 0.55, 0.0, 1.0);
  a -= lejana * 0.9 * max(0.0, -0.10 - (ramo + fina) * 0.8);     // huecos entre ramilletes
  float alfa = clamp((a - 0.4) / max(fwidth(a), 0.02) + 0.5, 0.0, 1.0);
  // láminas vistas de canto: se deshacen en vez de quedar como rayas
  vec3 g = normalize(cross(dFdx(vP), dFdy(vP))), v = normalize(cameraPosition - vP);
  #ifdef COLOR_VERTICE
    float madera = 1.0 - step(0.5, vCol.a);
  #else
    const float madera = 0.0;
  #endif
  alfa *= max(smoothstep(0.10, 0.34, abs(dot(g, v))), madera);
  if (alfa <= trama()) discard;
  vec3 base = t.rgb * tinte;
  #ifdef COLOR_VERTICE
    base *= vCol.rgb;
  #endif
  if (variacion > 0.0) {
    vec2 q = planta() + vP.y * vec2(0.10, 0.06);
    float m = (texture(ruidos, q / 27.0).b - 0.5) * 3.2;
    base *= mix(vec3(1.0), clamp(1.0 + m * vec3(0.95, 1.0, 1.08), 0.0, 1.25), variacion);
  }
  float grano = mix(1.0, clamp(1.0 + ramo * 1.9 + fina * 1.7, 0.30, 1.75), max(lejana, 0.25) * (1.0 - madera));
  base *= grano;
  // normal suave de copa: la cara de atrás no se vuelve, o media copa saldría negra
  vec3 ng = normalize(vN), n = ng;
  #ifdef LAMINA
    ng = g;
    n = normalMapa(g, texture(mapaNormal, vUv).rg * 2.0 - 1.0, vUv);
  #elif defined(NORMAL)
    if (lod < 3.0) n = normalMapa(ng, (texture(mapaNormal, vUv).rg * 2.0 - 1.0) * (chispa > 0.0 ? 0.9 : 0.7), vUv);
  #endif
  vec3 l = dirSol();
  float s = sombraSol(vP, l);                                   // hacia el sol: la lámina no se sombrea a sí misma por detrás
  // difusa envolvente (la copa no es una pared) y brillo apenas
  float nl = mix(clamp((dot(n, l) + 0.25) / 1.25, 0.0, 1.0), max(dot(n, l), 0.0), madera);
  vec3 h = normalize(v + l);
  float nh = max(dot(n, h), 0.0);
  float brillo = 0.004 * pow(nh, 12.0) * max(dot(n, l), 0.0) / (rugosidad * rugosidad);
  // hoja encerada: cada una espejea el sol según su inclinación; de lejos queda un brillo ancho y tenue
  if (chispa > 0.0) brillo = chispa * mix(0.010 * pow(nh, 8.0), 0.075 * pow(nh, 30.0), clamp(1.0 - lod / 3.0, 0.0, 1.0)) * smoothstep(0.0, 0.25, dot(n, l)) * (1.0 - 0.9 * madera);
  brillo *= mix(1.0, 0.45 * grano * grano, lejana);
  // dentro de la copa la luz pasa de hoja en hoja y sale verde: las sondas, hechas con copas macizas, no la traen
  float lv = dot(vLuz.rgb, vec3(0.2126, 0.7152, 0.0722));
  vec3 copa = vLuz.rgb + (1.0 - madera) * vec3(0.30, 0.36, 0.17) * exp(-3.0 * lv) * step(1e-5, lv);
  vec3 c = base * (copa + luzSol() * nl * s) / PI + luzSol() * brillo * s;
  // al trasluz: la hoja deja pasar el sol, más cuanto más de frente se mira hacia él
  float atras = clamp(0.35 - dot(n, l), 0.0, 1.0), mira = pow(clamp(dot(-v, l), 0.0, 1.0), 6.0);
  c += base * vec3(1.15, 1.1, 0.6) * luzSol() * s * transluz * (1.0 - madera) * (atras * 0.55 + mira * 1.4) / PI;
  colorSalida = vec4(niebla(c, vP), 1.0);
}
`;

export const BRIZNA = /* glsl */`
uniform sampler2D ruidos, arbolado;
uniform vec3 tinte;                                            // 0,35 si la ficha no trae «tinte»
uniform float transluz;
void main() {
  vec2 p = planta();
  vec4 g = texture(ruidos, gira(p, 0.5) / 12.0), g2 = texture(ruidos, gira(p, 1.1) / 53.0);
  float arbol = texture(arbolado, (p - vec2(45.0 - 512.0, 50.0 - 512.0)) / 1024.0).r;
  float grande = 1.0 + (g2.b - 0.5) * 0.55 + (g.a - 0.5) * 0.45 + (g2.a - 0.5) * 0.5;
  vec3 v3 = vCol.rgb;                                           // azar, altura, claridad
  float seca = clamp((v3.r - 0.70 + (g2.a - 0.5) * 0.9 + arbol * 0.35) * 3.0, 0.0, 1.0);
  vec3 c = mix(vec3(0.098, 0.128, 0.040), vec3(0.250, 0.200, 0.095), seca);
  c = mix(c, vec3(0.135, 0.150, 0.045), clamp((v3.r - 0.45) * 2.0, 0.0, 1.0) * (1.0 - seca) * 0.6);
  #ifdef SEGADA
    c *= mix(0.80, 1.12, clamp(v3.g * 1.25, 0.0, 1.0)) / mix(0.42, 1.12, clamp(v3.g * 1.25, 0.0, 1.0));      // corta: al pie le llega casi la misma luz
  #endif
  c *= mix(0.42, 1.12, clamp(v3.g * 1.25, 0.0, 1.0)) * (0.7 + 0.3 * v3.b) * grande * tinte / 0.35;
  // normal casi vertical: recibe la luz como el suelo del que sale
  vec3 n = normalize(vec3(vN.x * 0.25, 1.0, vN.z * 0.25)), l = dirSol(), v = normalize(cameraPosition - vP);
  float s = sombraSol(vP, vec3(0.0, 1.0, 0.0));
  #ifdef SEGADA
    float cielo = mix(0.75, 1.0, v3.g);
  #else
    float cielo = mix(0.3, 1.0, v3.g);
  #endif
  vec3 luz = vLuz.rgb * cielo + luzSol() * s * (max(dot(n, l), 0.0) + transluz * 0.5 * pow(clamp(dot(-v, l), 0.0, 1.0), 4.0));
  colorSalida = vec4(niebla(c * luz / PI, vP), 1.0);
}
`;
