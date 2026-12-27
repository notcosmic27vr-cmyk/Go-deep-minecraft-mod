varying vec2 tc, lm;
varying vec4 col;
varying vec3 pos, nor;
varying float mat;
uniform sampler2D gtexture;
uniform vec4 entityColor;
#include "/lib/common.glsl"
#include "/lib/shadow.glsl"
#ifdef SHADOWS
uniform sampler2D shadowtex1;
float shadowAt(vec3 p, vec3 n, float ndl) {
    float d = length(p);
    if (d > shadowDistance) return 1.;
    p += n * (.05 + .12 * (1. - ndl)) * (1. + d * .03);
    vec3 c = (shadowProjection * (shadowModelView * vec4(p, 1.))).xyz;
    float s = 0., r = 1.2 / float(shadowMapResolution);
    for (int i = 0; i < 4; i++) {
        vec2 o = vec2(i < 2 ? -r : r, (i == 0 || i == 2) ? -r : r);
        vec3 q = shadowWarp(c); q.xy += o; q = q * .5 + .5;
        s += step(q.z - .0004, texture2D(shadowtex1, q.xy).r);
    }
    return mix(s * .25, 1., smoothstep(shadowDistance * .8, shadowDistance, d));
}
#endif
void main() {
#ifdef NO_TEXTURE
    vec4 c = col;
#else
    vec4 c = texture2D(gtexture, tc) * col;
#endif
#ifndef TRANSLUCENT
  #ifdef BLOCKS
    if (c.a < .4) discard;
    c.a = 1.;                                      // leaves are solid or gone: half see-through edges showed the empty sky buffer as white
  #else
    if (c.a < .1) discard;
  #endif
#endif
#ifdef ENTITY
    c.rgb = mix(c.rgb, entityColor.rgb, entityColor.a);
#endif
#if defined BLOCKS && defined GO_DEEP_GREENS && !defined YEEPS
    // grass and leaves: swap Minecraft's yellow-green tint for Go Deep's blue-green
    float leafy = smoothstep(1.05, 1.25, col.g / max(col.r, .01)) * smoothstep(1.05, 1.3, col.g / max(col.b, .01));
    if (mat < 9.5) c.rgb = mix(c.rgb, c.rgb / max(col.rgb, .01) * col.g * vec3(.40, .86, .62), leafy * .85);
#endif
    Env e = getEnv(lm.y);
    vec3 al = lin(c.rgb), o;
#ifdef UNLIT
    o = al;
#else
    bool water = mat > 9.5 && mat < 10.5, glow = mat > 19.5 && mat < 20.5;
    if (water) { al = lin(mix(vec3(.10, .42, .50), c.rgb, .25)); c.a = .72; }
  #ifdef PARTICLE
    vec3 n = vec3(0., 1., 0.);
  #else
    vec3 n = normalize(nor + vec3(0., 1e-5, 0.));
    #ifdef BLOCKS
    vec3 g = cross(dFdx(pos), dFdy(pos));          // the face as drawn: modded shapes don't all report theirs
    if (dot(g, g) > 1e-14) { g = normalize(g); n = dot(g, pos) > 0. ? -g : g; }
    #endif
  #endif
    vec3 L = toWorld(shadowLightPosition), V = -normalize(pos), sun = vec3(0.);
    float ndl = max(dot(n, L), 0.), sky = lm.y * lm.y, sh = 0.;
    vec3 light = vec3(0.);
  #ifndef NO_SKY
    sh = smoothstep(.25, .75, lm.y);
    #ifdef SHADOWS
    if (sh > 0. && ndl > 0.) sh *= shadowAt(pos, n, ndl);
    #endif
    float h = abs(toWorld(sunPosition).y), dayl = smoothstep(-.12, .15, toWorld(sunPosition).y);
    // level ground gets the same sun all day (.60, measured from a Go Deep screenshot), so noon isn't washed out
    sun = lin(e.sun) * mix(.30, .60 / clamp(L.y, .75, 1.), dayl) * smoothstep(.0, .12, h) * sh;
    #ifdef YEEPS
    sun = lin(e.sun) * .75 * sh; light = sun * ndl + lin(e.amb) * 1.9 * sky * (.78 + .20 * n.y + .06 * abs(n.x));
    #else
    light = sun * ndl + lin(e.amb) * mix(.9, 1.9, dayl) * sky * (.70 + .26 * n.y + .06 * abs(n.x));
    #endif
  #endif
    // cave / minimum light, tinted by the area
    float up = .72 + .28 * n.y + .10 * abs(n.x);
    // seen from outside, a pit or a shaded corner is never brighter than the open ground
    float outdoors = smoothstep(.1, .5, float(eyeBrightnessSmooth.y) / 240.);
  #ifdef NO_SKY
    #ifdef YEEPS
    light += lin(e.amb) * 2.8 * up;
    #elif defined NETHER
    light += (lin(e.amb) * .8 + .02) * up;                   // Bear Cave: nearly black until something glows
    #else
    light += (lin(e.amb) * 1.5 + .05) * up;
    #endif
  #else
    #ifdef YEEPS
    vec3 cave = lin(e.amb) * 2.6 * up, open = lin(e.amb) * 1.9 * up;
    cave = mix(cave, min(cave, open * .8), outdoors);
    light += cave * (1. - .9 * sky);
    #else
    vec3 cave = (lin(e.amb) * .75 + .06) * up, open = lin(e.amb) * mix(.9, 1.9, dayl) * up;
    cave = mix(cave, min(cave, open * .8), outdoors);
    light += cave * (1. - .8 * sky);
    #endif
  #endif
    float b = lm.x;
  #ifdef HELD_LIGHT
    float held = float(max(heldBlockLightValue, heldBlockLightValue2));
    b = max(b, clamp((held - length(pos)) / 15., 0., 1.));
  #endif
    // Go Deep's torch: colour (.886, .707, .522), 10 m reach fading evenly, half strength - a soft pool, not a glare
    vec3 warm = lin(vec3(.886, .707, .522)) * (pow(b, 1.8) * 1.5 + pow(b, 8.) * .35);
    light += warm + nightVision * .5;
    o = al * light * BRIGHTNESS;
    // Go Deep block shine: warm band highlight plus edge glow (strength .9, fresnel .35, power 3)
  #ifndef PARTICLE
    float nv = max(dot(n, V), 0.), nh = max(dot(n, normalize(L + V)), 0.);
    // Go Deep masks shine per material: water and glass have it, ground, plants, wood and stone don't
  #ifdef YEEPS
    float dull = 0.;                               // Yeeps has no highlights at all
  #else
    float dull = (water ? .3 : .22 * SHINE) * (1. - rainStrength);
  #endif
    float spec = smoothstep(.5 - .225, .5 + .225, pow(nh, water ? 90. : 24.));
    vec3 shine = vec3(1., .831, .487);
  #ifdef YEEPS
    #define SHEEN 0.
  #else
    #define SHEEN (water ? .5 : SHINE)
  #endif
    o += shine * spec * .9 * dull * sun * ndl;
    o += (al * .8 + .02) * shine * pow(1. - nv, 3.) * .35 * light * SHEEN;
  #endif
    if (glow) o = max(o, al * (mat < 20.25 ? 1.6 : 1.));
#endif
    o = mix(o, 1. - exp(-o * 1.25), .5);           // soft highlights; fog and sky keep their exact colours
#ifndef NO_FOG
    o = applyFog(o, pos, e);
#endif
    /* DRAWBUFFERS:0 */
    gl_FragData[0] = vec4(finish(o, gl_FragCoord.xy), c.a);
}
