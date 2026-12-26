// Go Deep look for Minecraft. Colours come from Go Deep 0.1.7's own environment profiles
// (Env_Surface_Cycle_*, Env_Biome0, Env_Biome1); the shader code itself is a remake.
#define FOG_AMOUNT 1.0 //[0.0 0.25 0.4 0.55 0.7 0.85 1.0]
#define FOG_DISTANCE 1.0 //[0.5 0.75 1.0 1.5 2.0 3.0]
#define BRIGHTNESS 1.0 //[0.6 0.8 1.0 1.25 1.5 2.0]
#define SHINE 0.0 //[0.0 0.25 0.5 1.0 1.5 2.0]
#define CAVE_COLORS
#define MUSHROOM_DEPTH 72 //[40 56 72 90 110 130]
#define GO_DEEP_GREENS
#define HELD_LIGHT
#define SHADOWS
#ifdef NO_SKY
#undef SHADOWS
#endif

uniform mat4 gbufferModelView, gbufferModelViewInverse, shadowModelView, shadowProjection;
uniform vec3 cameraPosition, sunPosition, shadowLightPosition;
uniform ivec2 eyeBrightnessSmooth;
uniform int isEyeInWater, heldBlockLightValue, heldBlockLightValue2;
uniform float rainStrength, far, nightVision, blindness, frameTimeCounter;
uniform float outsideY, beenOutside;                // height where you last stood under open sky (see shaders.properties)

vec3 lin(vec3 c) { return pow(max(c, 0.0), vec3(2.2)); }
vec3 gam(vec3 c) { return pow(max(c, 0.0), vec3(1.0 / 2.2)); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

struct Env { vec3 fogNear, fogMid, fogFar, top, hor, cloud, sun, amb; float detail, end; };

Env mixEnv(Env a, Env b, float t) {
    return Env(mix(a.fogNear, b.fogNear, t), mix(a.fogMid, b.fogMid, t), mix(a.fogFar, b.fogFar, t), mix(a.top, b.top, t), mix(a.hor, b.hor, t),
        mix(a.cloud, b.cloud, t), mix(a.sun, b.sun, t), mix(a.amb, b.amb, t), mix(a.detail, b.detail, t), mix(a.end, b.end, t));
}

vec3 toWorld(vec3 v) { return normalize(mat3(gbufferModelViewInverse) * v); }

// One Go Deep metre is two blocks, so every distance is doubled.
Env getEnv(float skyLit) {                         // skyLit: how much open sky the surface sees (1 for the sky itself)
#ifdef YEEPS
    // Yeeps: always the same flat teal evening, with even light. Colours from its Game scene and suburb skybox.
    vec3 near = vec3(.129, .290, .329), low = vec3(.161, .361, .404), high = vec3(.102, .231, .267);
  #ifdef NETHER
    near = vec3(.290, .150, .160); low = vec3(.420, .200, .190); high = vec3(.180, .100, .130);
  #elif defined END
    near = vec3(.170, .140, .290); low = vec3(.230, .190, .380); high = vec3(.100, .090, .190);
  #endif
    return Env(near, near, low, high, low, vec3(.200, .420, .460), vec3(1., .960, .880), vec3(.569, .576, .651), 260., 420.);
#endif
    Env teal = Env(vec3(.161, .305, .284), vec3(.186, .350, .328), vec3(.216, .400, .375), vec3(.161, .305, .284), vec3(.216, .400, .375),
        vec3(.216, .400, .375), vec3(1., .949, .851), vec3(.298, .400, .600) * 1.10, 100., 150.);
    Env purple = Env(vec3(.222, .186, .434), vec3(.473, .292, .925), vec3(.666, .290, .708), vec3(.222, .186, .434), vec3(.666, .290, .708),
        vec3(.666, .290, .708), vec3(.785, .684, 1.), vec3(.497, .300, .896), 90., 130.);
#if defined NETHER
    // Bear Cave profile: Go Deep's warm, dark one
    return Env(vec3(.099, .068, .055), vec3(.149, .098, .087), vec3(.230, .130, .096), vec3(.099, .068, .055), vec3(.230, .130, .096),
        vec3(.17, .116, .096), vec3(1., .892, .851), vec3(.698, .371, .227) * 1.25, 96., 160.);
#elif defined END
    // Shark Arena profile
    return Env(vec3(.099, .064, .199), vec3(.184, .118, .364), vec3(.333, .215, .652), vec3(.099, .064, .199), vec3(.333, .215, .652),
        vec3(.333, .215, .652), vec3(.784, .682, 1.), vec3(.498, .302, .898) * 1.25, 96., 256.);
#else
    Env day = Env(vec3(.309, .447, .550), vec3(.396, .569, .700), vec3(.420, .655, .831), vec3(.251, .520, .722), vec3(.470, .766, 1.),
        vec3(.505, .730, .902), vec3(1., .949, .851), vec3(.298, .400, .600), 64., 256.);
    Env dusk = Env(vec3(.340, .234, .193), vec3(.434, .299, .247), vec3(.519, .355, .291), vec3(.322, .286, .376), vec3(.886, .506, .349),
        vec3(.886, .629, .521), vec3(.886, .506, .349), vec3(.44, .40, .46), 64., 256.);
    Env night = Env(vec3(.050, .209, .255), vec3(.057, .245, .298), vec3(.073, .301, .369), vec3(.102, .231, .267), vec3(.145, .325, .369),
        vec3(.200, .358, .400), vec3(.30, .46, .56), vec3(.25, .36, .50), 64., 256.);
    float h = toWorld(sunPosition).y;
    Env e = mixEnv(night, dusk, smoothstep(-.16, -.01, h));
    e = mixEnv(e, day, smoothstep(.03, .28, h));
  #ifdef CAVE_COLORS
    // Depth below the ground you last walked on, so caves work in normal, superflat and custom worlds alike.
    // Only a real cave counts: no sky light on you, some way down, and never for things out in the open.
    float ground = beenOutside > .5 ? min(outsideY, 130.) : 64., depth = ground - cameraPosition.y;
    float under = (1. - smoothstep(.0, .14, float(eyeBrightnessSmooth.y) / 240.)) * smoothstep(3., 12., depth) * (1. - smoothstep(.0, .3, skyLit));
    e = mixEnv(e, mixEnv(teal, purple, smoothstep(float(MUSHROOM_DEPTH) - 14., float(MUSHROOM_DEPTH) + 14., depth)), under);
  #endif
    return e;
#endif
}

#ifdef ENTITY
uniform int entityId;
#endif

// Go Deep's fog ramp: things lose detail into a dark near colour, then fade up to the far colour.
vec3 applyFog(vec3 c, vec3 pos, Env e) {
    float d = length(pos);
    bool scenery = false;                          // the map's floating islands: far beyond the loaded world, but still seen through the haze
#ifdef ENTITY
    scenery = entityId == 100 && d > 60.;
#endif
    float end = min(e.end * FOG_DISTANCE, scenery ? 9999. : max(far, 48.)), detail = min(e.detail * FOG_DISTANCE, end * .7);
    if (isEyeInWater == 1) { e.fogNear = vec3(.078, .183, .248); e.fogMid = vec3(.114, .262, .362); e.fogFar = vec3(.149, .401, .467); detail = 20.; end = 56.; }
    if (isEyeInWater == 2) { e.fogNear = e.fogMid = e.fogFar = vec3(.95, .38, .08); detail = 1.; end = 3.; }
    if (isEyeInWater == 3) { e.fogNear = e.fogMid = e.fogFar = vec3(.75, .87, .95); detail = 1.; end = 3.; }
    float t = clamp(d / end, 0., 1.);
    vec3 f = mix(lin(e.fogNear), lin(e.fogMid), smoothstep(0., .5, t));
    f = mix(f, lin(e.fogFar), smoothstep(.45, 1., t));
    // matched to Go Deep screenshots: about 70% at 25 m, a solid silhouette soon after
    #ifdef YEEPS
    float x = d / end, a = smoothstep(.35, 1.05, x) * .85;       // Yeeps rooms are clear, only the far edge fades
#else
    float x = d / detail, a = 1. - exp(-pow(x * 1.7, 1.3));
    a = max(a, smoothstep(.8, 1.6, x));
#endif
    if (scenery) a = min(a, .90 + .06 * smoothstep(250., 900., d));
    a *= isEyeInWater == 0 ? FOG_AMOUNT : 1.;
    c = mix(c, f, a);
    if (isEyeInWater == 0 && !scenery) c = mix(c, lin(e.hor), smoothstep(.88, 1., d / max(far, 48.)));   // loaded edge melts into the sky
    return mix(c, vec3(0.), blindness * smoothstep(1., 6., d));
}

vec3 finish(vec3 c, vec2 frag) {
    return gam(c) + (hash(frag) - .5) / 255.;      // dither hides fog banding
}
