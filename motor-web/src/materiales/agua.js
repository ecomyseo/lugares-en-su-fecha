// Lago y fuente. Lecturas: 2 de rizos, 1 de ráfagas, cota del fondo (lago) y el reflejo.

export const AGUA = /* glsl */`
uniform sampler2D olas, ruidos;
uniform float tiempo, rugosidad;
uniform vec3 tinte;
uniform vec4 uSurtidor;                                         // dónde cae el chorro del lago (x, z de three), radio y si hay
#ifdef COTA
uniform sampler2D cota;
uniform vec3 cotaCaja;                                          // x e y de la esquina noroeste (juego) y lado
#endif

void main() {
  vec2 p = planta();
  vec3 v = normalize(cameraPosition - vP);
  float lejos = distance(cameraPosition, vP);
  // de canto, un píxel abarca muchas olas: su pendiente se promedia (los últimos niveles de la textura pintaban una cuadrícula blanca y negra en el puerto)
  float huella = max(length(dFdx(p)), length(dFdy(p))), lisa = smoothstep(0.3, 1.5, huella);
  // ratos de brisa: manchas rizadas entre otras casi lisas
  float racha = texture(ruidos, p / 95.0 + tiempo * vec2(-0.0011, 0.0009)).a;
  float soplo = mix(0.25, 1.0, smoothstep(0.38, 0.66, racha));
  vec2 N;                                                        // pendiente en planta (x, z)
  #ifdef FUENTE
    N = (texture(olas, p / 1.7 + tiempo * vec2(0.031, 0.022)).rg - 0.5 + texture(olas, gira(p, 1.9) / 0.83 - tiempo * vec2(0.05, 0.037)).rg - 0.5) * 0.16;
    // ondas y espuma donde caen los chorros (la uv de la lámina es la planta en cuartos de metro, con centro en el vaso)
    vec2 d = (vUv - vec2(0.3, -11.925)) * 4.0;
    float rad = length(d), dr = rad - 4.5;
    float anillo = sin(dr * 17.0 - sign(dr) * tiempo * 9.0 + texture(ruidos, d * 0.7).b * 9.0) * exp(-abs(dr) * 1.1);
    N += d / max(rad, 0.01) * anillo * 0.17 * step(3.2, rad);
    float espuma = exp(-dr * dr * 9.0) * step(3.2, rad) * smoothstep(0.45, 0.75, texture(ruidos, d * 0.9 + tiempo * vec2(0.4, 0.3)).b);
  #else
    N = ((texture(olas, p / 3.9 + tiempo * vec2(0.021, 0.014)).rg - 0.5) + (texture(olas, gira(p, -0.6) / 1.9 - tiempo * vec2(0.033, 0.024)).rg - 0.5) * 0.7) * 0.13 * soplo;
    float espuma = 0.0;
    if (uSurtidor.w > 0.0) {
      vec2 d = vP.xz - uSurtidor.xy;
      float lod = max(log2(lejos * 0.67), 0.0);                    // dentro de un «si» no hay derivadas: el nivel, por la distancia
      float rad = length(d), cerca = exp(-rad * rad / (uSurtidor.z * uSurtidor.z));
      // corros que se alejan y agua picada por las gotas
      N += d / max(rad, 0.1) * sin(rad * 5.2 - tiempo * 7.0 + textureLod(ruidos, d * 0.11, lod).b * 5.0) * 0.05 * exp(-rad / (uSurtidor.z * 2.6)) * smoothstep(0.0, 1.0, rad);
      N += (textureLod(olas, d * 1.3 + tiempo * vec2(0.61, 0.43), lod).rg - 0.5 + textureLod(olas, gira(d, 2.1) * 2.1 - tiempo * vec2(0.52, 0.71), lod).rg - 0.5) * 0.5 * cerca;
      espuma = cerca * smoothstep(0.42, 0.74, textureLod(ruidos, d * 0.45 + tiempo * vec2(0.23, 0.17), lod).b * 0.6 + textureLod(ruidos, d * 1.7 - tiempo * vec2(0.31, 0.19), lod).a * 0.4 + cerca * 0.18);
    }
  #endif
  N *= clamp(28.0 / lejos, 0.25, 1.0) * (1.0 - lisa);
  #ifndef FUENTE
    // de lejos quedan las ondas largas, que son las que se ven como vetas
    N += ((texture(olas, gira(p, 0.9) / 34.0 + tiempo * vec2(0.004, 0.003)).rg - 0.5) + (texture(olas, gira(p, -0.35) / 13.0 - tiempo * vec2(0.007, 0.005)).rg - 0.5) * (1.0 - smoothstep(1.2, 5.0, huella))) * 0.03 * soplo * lisa * (1.0 - smoothstep(4.0, 14.0, huella));
  #endif
  vec3 n = normalize(vec3(-N.x, 1.0, -N.y));
  float nv = max(clamp(dot(n, v), 0.0, 1.0), 0.13 * lisa * soplo);  // agua rizada vista de canto: refleja menos que un espejo
  float F = 0.02 + 0.98 * pow(1.0 - nv, 5.0);
  vec3 r = reflect(-v, n);
  r.y = max(abs(r.y), 0.004);
  #ifdef FUENTE
    vec3 refl = reflejo(vP, r, rugosidad);
  #else
    vec3 refl = reflejoAgua(vP, n, mix(rugosidad, 0.55, lisa));     // el plano del motor; si no toca, el cielo
  #endif
  float s = sombraSol(vP, vec3(0.0, 1.0, 0.0));
  vec3 luz = irradiancia(vP, vec3(0.0, 1.0, 0.0)) + luzSol() * s * max(dirSol().y, 0.0);
  // agua turbia: lo que entra y vuelve, verdoso
  vec3 cuerpo = tinte * luz / PI;
  #ifdef COTA
    vec2 cu = (vec2(p.x, -p.y) - cotaCaja.xy) * vec2(1.0, -1.0) / cotaCaja.z;
    float fondo = vP.y + centro.z - texture(cota, cu).r;                   // metros de agua
    float orilla = 1.0 - smoothstep(0.05, 0.9, fondo);
    cuerpo = mix(cuerpo, vec3(0.085, 0.066, 0.032) * luz / PI, orilla);      // en la orilla asoma el limo
    F *= mix(1.0, 0.55, orilla);
  #elif defined(FUENTE)
    cuerpo = tinte * 2.0 * luz / PI;
  #endif
  vec3 c = mix(cuerpo, refl, F);
  // destello del sol
  vec3 l = dirSol(), h = normalize(v + l);
  float a2 = 0.0016 + dot(fwidth(n.xz), fwidth(n.xz));
  float nh = max(dot(n, h), 0.0), d2 = nh * nh * (a2 - 1.0) + 1.0;
  c += luzSol() * s * min(a2 / (PI * d2 * d2) * (0.02 + 0.98 * pow(1.0 - max(dot(v, h), 0.0), 5.0)) / (4.0 * max(nv, 0.05)), 3.0);
  c = mix(c, vec3(0.75) * luz / PI, espuma * 0.8);
  colorSalida = vec4(niebla(c, vP), 1.0);
}
`;
