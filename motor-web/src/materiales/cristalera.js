// Ventanas y escaparates (tipo «cristalera»): vidrio que refleja y, detrás, lo que cuelga (visillo, cortinas, estor, lamas)
// y un cuarto falso: una caja que se cruza con la mirada, así que al andar se mueve como uno de verdad.
//  - uv de 0 a 1 en la ventana entera, v hacia abajo. El tamaño en metros sale de las derivadas.
//  - color de vértice: R, número al azar de la ventana; G, qué cuelga (0 nada, .2 visillo, .4 cortinas, .6 estor, .8 lamas, 1 ciega); B, cuánto.
//  - TIENDA: género expuesto detrás del vidrio en vez de cuarto.
export const CRISTALERA = /* glsl */`
uniform sampler2D ruidos;
uniform vec3 tinte;
uniform float rugosidad;

float suerte(float a, float b) { return fract(sin(a * 91.17 + b * 47.53) * 43758.5453); }

const vec3 TELA[6] = vec3[6](vec3(0.70, 0.68, 0.62), vec3(0.68, 0.61, 0.47), vec3(0.60, 0.58, 0.53), vec3(0.50, 0.39, 0.21), vec3(0.40, 0.42, 0.28), vec3(0.73, 0.72, 0.69));
const vec3 PARED[5] = vec3[5](vec3(0.60, 0.56, 0.46), vec3(0.52, 0.55, 0.48), vec3(0.64, 0.63, 0.60), vec3(0.47, 0.40, 0.30), vec3(0.56, 0.50, 0.40));

void main() {
  vec3 ng = normalize(vN), v = normalize(cameraPosition - vP);
  if (dot(ng, v) < 0.0) ng = -ng;
  float id = vCol.r, que = vCol.g * 5.0, cuanto = vCol.b;

  // ejes de la ventana (derecha y abajo) y su tamaño en metros
  vec3 p1 = dFdx(vP), p2 = dFdy(vP);
  vec2 u1 = dFdx(vUv), u2 = dFdy(vUv);
  float det = u1.x * u2.y - u2.x * u1.y;
  det = abs(det) < 1e-14 ? 1e-14 : det;
  vec3 T = (p1 * u2.y - p2 * u1.y) / det, B = (p2 * u1.x - p1 * u2.x) / det;
  float W = clamp(length(T), 0.2, 40.0), H = clamp(length(B), 0.2, 40.0);
  T /= max(length(T), 1e-6);
  B /= max(length(B), 1e-6);
  vec3 r = vec3(-dot(v, T), -dot(v, B), max(dot(v, ng), 0.05));       // la mirada: derecha, abajo, adentro
  vec2 q = vUv * vec2(W, H);
  float grano = length(fwidth(q));                                       // metros por píxel

  float s = sombraSol(vP, ng);
  vec3 E = irradiancia(vP, ng) + luzSol() * max(dot(ng, dirSol()), 0.0) * s;

  // ---------------------------------------------------------------- el cuarto
  float fondo = 3.2 + 3.0 * suerte(id, 7.0);
  vec3 lo = vec3(-0.5 - 1.6 * suerte(id, 5.0), -0.30, 0.0), hi = vec3(W + 0.5 + 1.6 * suerte(id, 6.0), H + 0.80, fondo);
  #ifdef TIENDA
    lo.y = -0.7; hi.y = H + 0.45;
  #endif
  vec3 rr = vec3(abs(r.x) < 1e-3 ? 1e-3 : r.x, abs(r.y) < 1e-3 ? 1e-3 : r.y, r.z);
  vec3 t3 = (mix(lo, hi, step(0.0, rr)) - vec3(q, 0.0)) / rr;
  float k = min(t3.x, min(t3.y, t3.z));
  vec3 g = vec3(q, 0.0) + rr * k;
  vec3 pared = PARED[int(suerte(id, 8.0) * 4.99)], alb = pared;
  if (k == t3.y) alb = rr.y > 0.0 ? vec3(0.20, 0.14, 0.10) : vec3(0.70, 0.69, 0.66);
  else if (k == t3.z) {
    float col = floor(g.x / 0.95 + id * 13.0), alto = 0.5 + 1.4 * suerte(col, id);
    alb = mix(pared, vec3(0.15, 0.11, 0.08) * (0.6 + 0.9 * suerte(col, id + 3.0)), step(hi.y - g.y, alto) * step(0.35, suerte(col, id + 9.0)));
  }
  float area = W * H;
  vec3 c = alb * E * 0.30 * area / (area + 3.0 * (g.z * g.z + 1.0)) / PI;
  // alguna lámpara encendida; en las tiendas, siempre
  float lampara = step(0.86, suerte(id, 10.0));
  #ifdef TIENDA
    lampara = 1.6;
  #endif
  c += alb * vec3(1.0, 0.80, 0.55) * luma(luzSol()) * 0.010 * lampara * (0.4 + 0.6 * clamp((hi.y - g.y) / (hi.y - lo.y), 0.0, 1.0));

  #ifdef TIENDA
    // género en baldas, dos filas de fondo; bultos de colores apagados
    for (int i = 1; i >= 0; i--) {
      float f = float(i), z = 0.30 + 0.45 * f;
      vec2 a = q + rr.xy / rr.z * z;
      float alt = H - a.y, balda = 0.40 + 0.12 * suerte(id, 20.0 + f), fila = floor(alt / balda), paso = 0.17 + 0.16 * suerte(fila + f * 5.0, id);
      float cx = a.x / paso + suerte(fila, id + f) * 7.0, col = floor(cx);
      float az = suerte(col + fila * 31.0 + f * 7.0, id), a2 = suerte(col * 3.0 + fila, id + 1.7);
      vec2 cel = vec2((fract(cx) - 0.5) * paso, fract(alt / balda) * balda);
      float an = paso * (0.22 + 0.24 * az), al = balda * (0.25 + 0.6 * a2);
      // la mitad son cajas y la otra mitad, bultos redondeados
      float dist = a2 > 0.5 ? max(abs(cel.x) - an, cel.y - al) : (length(vec2(cel.x / an, (cel.y - al * 0.5) / (al * 0.5))) - 1.0) * min(an, al * 0.5);
      float m = 1.0 - smoothstep(-0.004 - grano, 0.004 + grano, dist);
      m *= step(alt, H * (0.42 + 0.22 * f)) * step(0.0, alt) * step(0.16, az) * step(0.0, a.x) * step(a.x, W);
      vec3 tono = 0.5 + 0.5 * cos(6.2832 * (vec3(0.0, 0.33, 0.67) + a2 * 1.7 + az));
      tono = mix(vec3(0.44, 0.39, 0.32) * (0.45 + 0.9 * a2), mix(tono, vec3(0.45, 0.13, 0.09), step(0.86, az)), 0.20) * 0.70;
      float luzB = 0.65 + 0.35 * clamp(cel.y / max(al, 0.01), 0.0, 1.0);
      c = mix(c, tono * E * (0.34 - 0.16 * f) * luzB / PI, m);                 // dentro llega un tercio de la luz de la acera
      // canto de la balda
      float canto = (1.0 - smoothstep(0.010, 0.014 + grano, abs(fract(alt / balda + 0.5) - 0.5) * balda)) * step(alt, H * (0.42 + 0.22 * f)) * step(0.02, alt);
      c = mix(c, vec3(0.40, 0.37, 0.31) * E * 0.24 / PI, canto * 0.8);
    }
  #endif

  // ---------------------------------------------------------------- lo que cuelga, a 9 cm del vidrio
  if (que > 0.5) {
    vec2 qc = q + clamp(rr.xy / rr.z, -6.0, 6.0) * 0.09, uc = qc / vec2(W, H);
    vec3 tela = TELA[int(suerte(id, 2.0) * 5.99)];
    float fino = smoothstep(0.045, 0.012, grano), w = grano * 0.7 + 0.002, a = 0.0;
    float pliegue = 1.0 + (0.17 * sin(qc.x * 57.0 + 2.2 * sin(qc.x * 6.1 + id * 21.0) + 0.6 * sin(qc.y * 2.3 + id * 9.0)) - 0.10) * fino;
    float hasta = 1.0 - smoothstep(-w, w, qc.y - cuanto * H);
    if (que < 1.5) {                                                      // visillo
      a = hasta * (0.80 + 0.35 * (pliegue - 0.95));
      tela = mix(vec3(0.74, 0.73, 0.69), tela, 0.25) * pliegue;
    } else if (que < 2.5) {                                               // cortinas a los lados, con o sin visillo detrás
      float lado = min(uc.x, 1.0 - uc.x) * W, ancho = cuanto * 0.5 * W;
      float curva = ancho * (1.0 - 0.22 * step(0.5, suerte(id, 4.0)) * smoothstep(0.0, 0.62, uc.y) * smoothstep(1.0, 0.62, uc.y));
      a = 1.0 - smoothstep(-w, w, lado - curva);
      float v2 = step(0.55, suerte(id, 3.0)) * 0.62;
      tela = mix(vec3(0.72, 0.71, 0.67), tela, a) * pliegue;
      a = max(a, v2);
    } else if (que < 3.5) {                                               // estor
      a = hasta;
      tela = mix(tela, vec3(0.66, 0.62, 0.50), 0.5) * (1.0 - 0.25 * smoothstep(0.035, 0.025, abs(qc.y - cuanto * H + 0.03)) * fino);
    } else if (que < 4.5) {                                               // lamas
      float paso = 0.05, f = fract(qc.y / paso), llena = 0.62 + 0.33 * suerte(id, 12.0);
      float lama = smoothstep(0.0, 0.10, f) * (1.0 - smoothstep(llena, llena + 0.06, f)), lejos = smoothstep(0.012, 0.030, grano);
      a = hasta * mix(lama, llena, lejos);
      tela = vec3(0.62, 0.60, 0.54) * mix(0.72 + 0.42 * f, 0.9, lejos);
    } else {                                                              // ciega
      a = 1.0;
      tela = mix(vec3(0.10, 0.10, 0.10), tela * 0.6, step(0.5, suerte(id, 14.0)));
    }
    c = mix(c, tela * E * 0.80 / PI, clamp(a, 0.0, 1.0));
  }

  // ---------------------------------------------------------------- el vidrio: dos caras, cada hoja un poco torcida, y aguas
  float hoja = step(0.5, vUv.y);
  vec2 aguas = (texture(ruidos, (q + id * 37.0) * 0.17).ba - 0.5) * 0.030;
  vec2 giro = (vec2(suerte(id, 21.0 + hoja), suerte(id, 23.0 + hoja)) - 0.5) * 0.022 + aguas;
  vec3 n = normalize(ng + T * giro.x + B * giro.y), rf = reflect(-v, n);
  float R = 0.04 + 0.96 * pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 5.0), F = 2.0 * R / (1.0 + R);
  float mira = max(dot(rf, dirSol()), 0.0);
  float polvo = 0.012 + 0.030 * texture(ruidos, vec2(q.x * 0.6 + id, q.y * 0.35)).b;
  c = (c + tinte * 0.02) * (1.0 - F) * vec3(0.90, 0.94, 0.92);
  c += reflejo(vP, rf, rugosidad) * F + luzSol() * F * s * min(477.0 * pow(mira, 3000.0), 50.0);
  c += polvo * vec3(0.90, 0.87, 0.80) * E / PI;
  colorSalida = vec4(niebla(c, vP), 1.0);
}
`;
