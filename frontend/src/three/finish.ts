import * as THREE from "three";

/**
 * Repaints a downloaded model without new textures.
 *
 * Sketchfab models put body, neck, metal and plastic on one texture atlas, so we can not
 * just swap a material. Instead the fragment shader finds the lacquered wood by colour:
 * saturated red to yellow, not too dark. That catches a cherry body, a sunburst top or
 * a spruce top, and skips nickel, chrome, cream binding, black plastic and the fretboard.
 *
 * - finish colour: wood is replaced by the new colour; with "grain" on, the texture's own
 *   light and dark lines (pixel brightness / blurred brightness from a low mip) stay on top
 * - roughness: satin for solid wood, mirror gloss for painted laminate
 * - metal: everything metallic that is not wood gets a gold or black chrome tint
 */
export type FinishUniforms = {
  uFinish: { value: THREE.Color };
  uFinishOn: { value: number };
  uGrain: { value: number };
  uRough: { value: number };
  uRoughOn: { value: number };
  uMetal: { value: THREE.Color };
  uMetalOn: { value: number };
};

export function makeFinishUniforms(): FinishUniforms {
  return {
    uFinish: { value: new THREE.Color("#ffffff") },
    uFinishOn: { value: 0 },
    uGrain: { value: 1 },
    uRough: { value: 0.4 },
    uRoughOn: { value: 0 },
    uMetal: { value: new THREE.Color("#ffffff") },
    uMetalOn: { value: 0 },
  };
}

const HEAD = /* glsl */ `
uniform vec3 uFinish;
uniform float uFinishOn;
uniform float uGrain;
uniform float uRough;
uniform float uRoughOn;
uniform vec3 uMetal;
uniform float uMetalOn;

float dwHue(vec3 c) {
  float mx = max(c.r, max(c.g, c.b));
  float mn = min(c.r, min(c.g, c.b));
  float d = mx - mn;
  if (d < 1e-5) return 0.0;
  float h;
  if (mx == c.r) h = mod((c.g - c.b) / d, 6.0);
  else if (mx == c.g) h = (c.b - c.r) / d + 2.0;
  else h = (c.r - c.g) / d + 4.0;
  return h / 6.0;
}
`;

const BODY = /* glsl */ `
{
  vec3 base = diffuseColor.rgb;
  float mx = max(base.r, max(base.g, base.b));
  float mn = min(base.r, min(base.g, base.b));
  float sat = mx > 0.0 ? (mx - mn) / mx : 0.0;
  float h = dwHue(base);
  float warm = clamp(smoothstep(0.20, 0.15, h) + smoothstep(0.90, 0.95, h), 0.0, 1.0);
  #if defined(DW_PAINT_ALL)
    float wood = 1.0;
  #elif defined(DW_PAINT_NONE)
    float wood = 0.0;
  #else
    float wood = warm * smoothstep(0.55, 0.75, sat) * smoothstep(0.045, 0.09, mx);
  #endif

  float lum = dot(base, vec3(0.2126, 0.7152, 0.0722));
  float detail = 1.0;
  #ifdef USE_MAP
    vec3 blur = texture2D(map, vMapUv, 4.0).rgb;
    float blurLum = max(dot(blur, vec3(0.2126, 0.7152, 0.0722)), 1e-3);
    detail = clamp(lum / blurLum, 0.7, 1.35);
  #endif
  vec3 painted = uFinish * mix(1.0, detail, uGrain);
  diffuseColor.rgb = mix(base, painted, wood * uFinishOn);
  roughnessFactor = mix(roughnessFactor, uRough, wood * uRoughOn);

  float metal = smoothstep(0.55, 0.85, metalnessFactor) * (1.0 - wood);
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uMetal * 1.5, metal * uMetalOn);
}
`;

/**
 * paint "key": find the lacquered wood by colour (models with one texture atlas)
 * paint "all": the whole material is the body (models with a separate body material)
 * paint "none": never painted, metal tint still works (necks, pickguards, strings)
 */
export type PaintMode = "key" | "all" | "none";

export function applyFinish(material: THREE.Material, uniforms: FinishUniforms, paint: PaintMode = "key") {
  const m = material as THREE.MeshStandardMaterial;
  if (!("roughness" in m)) return;
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    if (paint === "all") shader.defines = { ...shader.defines, DW_PAINT_ALL: "" };
    if (paint === "none") shader.defines = { ...shader.defines, DW_PAINT_NONE: "" };
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", `#include <common>\n${HEAD}`)
      .replace("#include <metalnessmap_fragment>", `#include <metalnessmap_fragment>\n${BODY}`);
  };
  m.customProgramCacheKey = () => `dw-finish-${paint}`;
  m.needsUpdate = true;
}
