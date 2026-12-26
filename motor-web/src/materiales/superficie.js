// Opaco, recortado, emisivo y los acristalados. Lecturas: color, normal, rugosidad, ruido (y dos de detalle, solo de cerca).

export const SUPERFICIE = /* glsl */`
uniform sampler2D mapa, ruidos;
uniform vec3 tinte;
uniform float rugosidad, metal, variacion, intensidad;
#ifdef NORMAL
uniform sampler2D mapaNormal;
#endif
#ifdef RUGOSIDAD
uniform sampler2D mapaRugosidad;
#endif
#ifdef DETALLE
uniform sampler2D detalle, detalleNormal;
uniform float detalleMetros, detalleFuerza;
#endif
#ifdef BARNIZ
uniform float barniz;
#endif
#ifdef PINTURA
uniform sampler2D mapaPintura;
flat in vec3 vPintura;
#endif

void main() {
  vec4 t = texture(mapa, vUv);
  vec3 base = t.rgb * tinte;
  #ifdef PINTURA
    vec3 chapa = dot(vPintura, vec3(1.0)) > 0.0 ? vPintura * vPintura : vec3(.60, .60, .57);      // sin color puesto, blanco
    base = mix(base, base / 0.66 * chapa, smoothstep(0.35, 0.65, texture(mapaPintura, vUv).r));
  #endif
  float alfa = 1.0;
  #ifdef RECORTADO
    // borde de un píxel, con trama; los niveles lejanos pierden alfa y se compensa
    vec2 px = fwidth(vUv * vec2(textureSize(mapa, 0)));
    float a = t.a * (1.0 + 0.25 * max(0.0, log2(max(max(px.x, px.y), 1.0))));
    if (clamp((a - 0.4) / max(fwidth(a), 0.02) + 0.5, 0.0, 1.0) <= trama()) discard;
  #endif
  #ifdef COLOR_VERTICE
    base *= vCol.rgb;
  #endif
  vec3 ng = normalize(vN);
  if (dot(ng, cameraPosition - vP) < 0.0 && !gl_FrontFacing) ng = -ng;
  // manchas grandes en coordenadas del mundo; en lo vertical bajan estiradas, como el agua
  if (variacion > 0.0) {
    vec2 q = planta() + vP.y * vec2(0.10, 0.06);
    float m = (texture(ruidos, q / 27.0).b - 0.5) * 1.5 + (texture(ruidos, q.yx / 91.0 + 0.37).a - 0.5) * 1.7;
    base *= mix(vec3(1.0), clamp(1.0 + m * vec3(0.95, 1.0, 1.08), 0.0, 1.0), variacion);
  }
  // paredes de calle: hollín que escurre con la lluvia, zócalo salpicado por la acera y repisas con polvo (la cota de la calle sale del marco de la luz)
  float mancha = 0.0;
  #ifdef FACHADA
    if (uMarco.z != 0.0 || uMarco.w != 0.0) {
      float pared = smoothstep(0.55, 0.25, abs(ng.y));
      float x = abs(ng.x) > abs(ng.z) ? vP.z : vP.x;
      if (pared > 0.0) {
        float alto = aRejilla(vec3(vP.x, -vP.z, vP.y)).z;
        vec2 fino = texture(ruidos, vec2(x / 2.3, vP.y / 31.0)).ba, ancho = texture(ruidos, vec2(x / 9.7 + 0.31, vP.y / 57.0)).ba;
        float chorro = clamp((fino.x - 0.52) * 3.4, 0.0, 1.0) * clamp((ancho.y - 0.38) * 2.6, 0.0, 1.0);
        float borde = texture(ruidos, vec2(x / 3.1, 0.17)).b;
        float zocalo = smoothstep(0.25 + borde * 0.9, 0.0, alto) * 0.55 + smoothstep(3.0, 0.0, alto) * 0.16;
        mancha = clamp(chorro * 0.42 + zocalo, 0.0, 0.7) * pared * FACHADA;
      }
      mancha += smoothstep(0.75, 0.95, ng.y) * 0.22 * FACHADA * texture(ruidos, vP.xz / 1.7).b;
      base *= mix(vec3(1.0), vec3(0.50, 0.475, 0.44), mancha);
    }
  #endif
  vec2 xy = vec2(0.0);
  #ifdef NORMAL
    xy = texture(mapaNormal, vUv).rg * 2.0 - 1.0;
  #endif
  float ruga = rugosidad;
  #ifdef RUGOSIDAD
    ruga *= texture(mapaRugosidad, vUv).r;
  #endif
  #ifdef FACHADA
    ruga = mix(ruga, max(ruga, 0.85), mancha);
  #endif
  vec3 n = normalMapa(ng, xy, vUv);
  #ifdef FACHADA
    // de cerca, ni la pared más lisa es un plano: ondas de llana de medio metro y grano de milímetros
    float roce = smoothstep(0.03, 0.006, length(fwidth(vP)));
    if (roce > 0.0) {
      vec2 w = abs(ng.y) > 0.6 ? vP.xz : abs(ng.x) > abs(ng.z) ? vec2(vP.z, -vP.y) : vec2(vP.x, -vP.y);
      vec2 a = texture(ruidos, w / 1.9).ba, g = texture(ruidos, w / 0.23).ba;
      n = normalMapa(n, ((a - 0.5) * 0.10 + (g - 0.5) * 0.16) * roce * FACHADA, w);
      base *= 1.0 + (g.x - 0.5) * 0.16 * roce * FACHADA;
    }
  #endif
  #ifdef DETALLE
    float cerca = smoothstep(0.02, 0.008, length(fwidth(vP)));
    if (cerca > 0.0) {
      vec3 an = abs(ng);
      vec2 w = (an.y > 0.6 ? vec2(vP.x, vP.z) : an.x > an.z ? vec2(vP.z, -vP.y) : vec2(vP.x, -vP.y)) / detalleMetros;
      base *= mix(1.0, texture(detalle, w).r * 2.0, min(detalleFuerza, 1.0) * cerca);
      n = normalMapa(n, (texture(detalleNormal, w).rg * 2.0 - 1.0) * detalleFuerza * cerca, w);
    }
  #endif
  #ifdef BARNIZ
    // chapa pintada: polvo de la calle en lo que mira arriba y, encima, una capa de barniz que refleja lo de alrededor
    float brillante = barniz * smoothstep(0.70, 0.40, ruga);
    vec4 sucio = texture(ruidos, vUv * 3.1);
    float polvo = clamp(0.05 + 0.16 * max(ng.y, 0.0) * sucio.b + 0.10 * (sucio.a - 0.4), 0.0, 0.22);
    base = mix(base, vec3(0.19, 0.17, 0.145), polvo);
    ruga = mix(ruga, max(ruga, 0.5), brillante);
  #endif
  vec3 c = alumbrar(base, n, ng, clamp(ruga, 0.06, 1.0), metal, 1.0);
  #ifdef BARNIZ
    if (brillante > 0.01) {
      vec3 v = normalize(cameraPosition - vP), nb = normalize(mix(ng, n, 0.35)), rb = reflect(-v, nb);
      float F = (0.04 + 0.96 * pow(1.0 - clamp(dot(nb, v), 0.0, 1.0), 5.0)) * brillante * (1.0 - 1.6 * polvo);
      float suelo = clamp(1.0 + 1.3 * dot(rb, ng), 0.0, 1.0), mira = max(dot(rb, dirSol()), 0.0);
      float s = mira > 0.96 ? sombraSol(vP, ng) : 0.0;
      c = c * (1.0 - F) + reflejo(vP, rb, 0.07 + 0.25 * polvo) * F * suelo + luzSol() * F * s * min(130.0 * pow(mira, 800.0), 30.0);
    }
  #endif
  #ifdef EMISIVO
    c += base * intensidad;
  #endif
  colorSalida = vec4(niebla(c, vP), alfa);
}
`;

// ventanas de los edificios (lejos): foto del atlas y, donde la rugosidad dice que hay cristal, el cielo reflejado
export const VENTANA = /* glsl */`
uniform sampler2D mapa, mapaRugosidad;
uniform vec3 tinte;
uniform float rugosidad;
void main() {
  vec3 base = texture(mapa, vUv).rgb * tinte;
  float ruga = texture(mapaRugosidad, vUv).r * rugosidad;
  float cristal = clamp((0.45 - ruga) * 6.0, 0.0, 1.0);
  vec3 n = normalize(vN), v = normalize(cameraPosition - vP);
  if (dot(n, v) < 0.0) n = -n;
  float F = mix(0.105, 1.0, pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 5.0));
  vec3 c = alumbrar(mix(base, base * 0.62 * (1.0 - F), cristal), n, n, mix(ruga, 0.6, cristal), 0.0, 1.0);
  c += reflejo(vP, reflect(-v, n), 0.08) * F * cristal;
  colorSalida = vec4(niebla(c, vP), 1.0);
}
`;

// cristales y chorros de agua: translúcidos, mezcla premultiplicada
export const VIDRIO = /* glsl */`
uniform sampler2D ruidos;
uniform vec3 tinte;
uniform float rugosidad, tiempo;
void main() {
  vec3 ng = normalize(vN), v = normalize(cameraPosition - vP);
  if (dot(ng, v) < 0.0) ng = -ng;
  float nv = clamp(dot(ng, v), 0.0, 1.0);
  float F = mix(0.06, 1.0, pow(1.0 - nv, 5.0));
  vec3 r = reflect(-v, ng);
  #ifdef CHORRO
    // agua que cae: hilos que se rompen en gotas; el alfa baja con la caída del ruido
    float x = (vP.x + vP.z) * 3.1;
    float hilo = texture(ruidos, vec2(x, vP.y * 0.35 + tiempo * 0.9)).b;
    float gota = texture(ruidos, vec2(x * 2.3 + 0.4, vP.y * 1.4 + tiempo * 2.6)).a;
    float a = clamp((hilo - 0.35) * 1.6 + (gota - 0.5) * 1.4 + 0.30, 0.06, 0.85);
    vec3 luz = irradiancia(vP, vec3(0.0, 1.0, 0.0)) + luzSol() * sombraSol(vP, vec3(0.0, 1.0, 0.0)) * (0.45 + 0.55 * pow(clamp(dot(-v, dirSol()), 0.0, 1.0), 4.0));
    vec3 c = tinte * luz / PI * 1.1;
    colorSalida = vec4(niebla(c, vP) * a + reflejo(vP, r, 0.1) * F * 0.5, a);
  #else
    float s = sombraSol(vP, ng);
    float polvo = 0.04 + 0.07 * texture(ruidos, vec2(vP.x + vP.z * 0.6, vP.y * 1.3) * 0.55).b;
    vec3 h = normalize(v + dirSol());
    vec3 brillo = luzSol() * pow(max(dot(ng, h), 0.0), 600.0) * 4.0 * s * F;
    vec3 c = reflejo(vP, r, rugosidad) * F + brillo + polvo * vec3(0.13, 0.125, 0.11) * (irradiancia(vP, ng) + luzSol() * s * 0.3) / PI
           + tinte * irradiancia(vP, ng) / PI * 0.3;
    float a = clamp(1.0 - (1.0 - F) * 0.6 * (1.0 - polvo), 0.0, 1.0);
    colorSalida = vec4(niebla(c, vP), a);
  #endif
}
`;
