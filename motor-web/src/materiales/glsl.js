// Trozos comunes de los sombreadores de materiales. Ejes de three.js (Y arriba), relativos al centro del mundo;
// las coordenadas del juego son gx = X + centro.x, gy = centro.y - Z.

export const VERTICE = /* glsl */`
uniform float tiempo, limite;
out vec3 vP, vN;
out vec2 vUv;
out vec4 vCol;
#ifdef PINTURA
in vec3 aPintura;       // raíz del color de la chapa: cada coche, el suyo (chapa.js)
flat out vec3 vPintura;
#endif
#ifdef LUZ_VERTICE
out vec4 vLuz;          // irradiancia
#endif
void main() {
  mat4 m = modelMatrix;
  #ifdef USE_INSTANCING
    m = modelMatrix * instanceMatrix;
  #endif
  vec4 w = m * vec4(position, 1.0);
  vec3 n = mat3(m) * normal;
  vCol = vec4(1.0);
  #ifdef PINTURA
    vPintura = aPintura;
  #endif
  #if defined(USE_COLOR_ALPHA)
    vCol = color;
  #elif defined(USE_COLOR)
    vCol.rgb = color.rgb;
  #endif
  #ifdef VIENTO
    // muy leve y solo en lo alto: la sombra guardada no se mueve
    float alto = clamp((w.y - m[3].y) * 0.08, 0.0, 1.0);
    vec2 soplo = sin(tiempo * vec2(1.3, 1.1) + w.xz * vec2(0.31, 0.23)) * 0.018
               + sin(tiempo * vec2(3.7, 4.3) + w.yx * 2.9 + w.z) * 0.004;
    w.xz += soplo * alto;
  #endif
  #ifdef HIERBA
    // se hunde al llegar al borde del alcance y cimbrea
    float baja = smoothstep(limite * 0.74, limite * 0.97, distance(w.xz, cameraPosition.xz));
    vec2 aire = sin(tiempo * vec2(1.7, 1.3) + w.xz * vec2(2.1, 1.7)) * 0.009 + sin(tiempo * vec2(4.1, 3.7) + w.zx * 9.0) * 0.0035;
    w.xz += aire * vCol.g * vCol.g;
    w.y -= vCol.g * 0.11 * baja;
  #endif
  vP = w.xyz;
  vN = normalize(n);
  vUv = uv;
  #ifdef LUZ_VERTICE
    #ifdef HIERBA
      vLuz = vec4(irradiancia(vP, normalize(vec3(vN.x * 0.25, 1.0, vN.z * 0.25))), 1.0);   // sombraSol() aquí no: Direct3D no la admite en el vértice (X4532) y tira el contexto
    #else
      vLuz = vec4(irradiancia(vP, vN), 1.0);
    #endif
  #endif
  gl_Position = projectionMatrix * viewMatrix * w;
}
`;

export const COMUN = /* glsl */`
precision highp float;
in vec3 vP, vN;
in vec2 vUv;
in vec4 vCol;
#ifdef LUZ_VERTICE
in vec4 vLuz;
#endif
out vec4 colorSalida;
uniform vec3 centro;
#define PI 3.14159265

// umbral de los bordes de hoja y rejas: cambia de píxel a píxel y de fotograma a fotograma
float trama() { return uTrama < 0.0 ? 0.5 : fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uTrama * 0.61803399); }
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
vec2 gira(vec2 p, float a) { float s = sin(a), c = cos(a); return vec2(p.x * c - p.y * s, p.x * s + p.y * c); }
vec2 azar2(vec2 p) { vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
// posición en planta como la usa el juego en los ruidos: este y sur, en metros
vec2 planta() { return vec2(vP.x + centro.x, vP.z - centro.y); }

// normal de un mapa OpenGL sin tangentes: la base sale de las derivadas. Solo usa xy (BC5 no trae z)
vec3 normalMapa(vec3 N, vec2 xy, vec2 uv) {
  vec3 dp1 = dFdx(vP), dp2 = dFdy(vP);
  vec2 du1 = dFdx(uv), du2 = dFdy(uv);
  vec3 p2 = cross(dp2, N), p1 = cross(N, dp1);
  float cara = sign(dot(dp1, p2));
  vec3 T = (p2 * du1.x + p1 * du2.x) * cara, B = (p2 * du1.y + p1 * du2.y) * cara;
  float k = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
  float z = sqrt(max(1.0 - dot(xy, xy), 0.04));
  return normalize(T * k * xy.x - B * k * xy.y + N * z);
}

// luz completa: difusa con las sondas, sol con GGX y sombra del motor, reflejo del cielo
vec3 alumbrar(vec3 base, vec3 n, vec3 ng, float rug, float metal, float ao) {
  vec3 v = normalize(cameraPosition - vP), l = dirSol(), h = normalize(v + l);
  // lo que la normal varía dentro del píxel pasa a rugosidad: sin chispas ni brillo de plástico
  vec3 dx = dFdx(n), dy = dFdy(n);
  float a = rug * rug;
  a = sqrt(min(a * a + min(dot(dx, dx) + dot(dy, dy), 0.18), 1.0));
  rug = sqrt(a);
  float nl = max(dot(n, l), 0.0), nv = max(dot(n, v), 0.001), nh = max(dot(n, h), 0.0), vh = max(dot(v, h), 0.0);
  float s = nl > 0.0 ? sombraSol(vP, ng) * smoothstep(-0.06, 0.12, dot(ng, l)) : 0.0;
  vec3 F0 = mix(vec3(0.04), base, metal), dif = base * (1.0 - metal);
  float d = nh * nh * (a * a - 1.0) + 1.0;
  float D = a * a / (PI * d * d), V = 0.5 / max(nl * sqrt(nv * nv * (1.0 - a * a) + a * a) + nv * sqrt(nl * nl * (1.0 - a * a) + a * a), 1e-4);
  vec3 F = F0 + (1.0 - F0) * pow(1.0 - vh, 5.0);
  vec3 sol = luzSol() * nl * s;
  vec3 E = irradiancia(vP, n) * ao;
  // ajuste analítico de la BRDF del entorno
  vec4 r4 = rug * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  float a004 = min(r4.x * r4.x, exp2(-9.28 * nv)) * r4.x + r4.y;
  vec2 ab = vec2(-1.04, 1.04) * a004 + r4.zw;
  // lo rugoso refleja medio cielo: vale la irradiancia ya leída, sin tocar el cubo ni leer otra vez las sondas
  vec3 env = E / PI;
  if (rug < 0.62) {
    vec3 r = reflect(-v, n);
    float horizonte = clamp(1.0 + 1.3 * dot(r, ng), 0.0, 1.0);
    env = mix(reflejo(vP, r, rug) * horizonte * horizonte * mix(ao, 1.0, metal * 0.5), env, smoothstep(0.46, 0.62, rug));
  }
#ifdef BLANDO
  // hierba y tierra: a ras, cada brizna tapa a la siguiente y no hay superficie que brille; sin esto, a contraluz el césped salía blanco como arena
  return dif * (E + sol) / PI + (D * V * F * sol + env * (F0 * ab.x + ab.y)) * 0.12;
#else
  return dif * (E + sol) / PI + D * V * F * sol + env * (F0 * ab.x + ab.y);
#endif
}
`;
