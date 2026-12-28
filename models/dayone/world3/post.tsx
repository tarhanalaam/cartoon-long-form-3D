// <Post>: the three.js post chain of the series (contracts.md section 6). Mount it inside a <ThreeCanvas>, next to
// the scene. Order (from templates/threejs/Short.tsx): ink (world lines, its own pass) -> lens blur pre + main (thin
// lens, cInf = blur radius in px at 1080 high of a point at infinity, focus = metres along the view axis) -> bloom
// (emissives only) -> PBR-Neutral tone map -> grade (one preset per rig) -> veil (dim + blur under a phone overlay).
// Every pixel size is in px at 1080 high and scales with the output height.
//
// Cards and anything that must not get world ink go on layer NOINK (ink.ts); Post enables that layer on the camera.
import React, { useEffect, useMemo } from "react";
import { useThree } from "@react-three/fiber";
import { EffectComposer } from "@react-three/postprocessing";
import { BlendFunction, BloomEffect, Effect, EffectAttribute, ToneMappingEffect, ToneMappingMode } from "postprocessing";
import * as THREE from "three";
import { Uniform } from "three";
import { InkPass, NOINK } from "./ink";
import { LensBlur } from "./lensblur";
import { GradeEffect, GRADES, gradeFor } from "./grade";
import type { Rig } from "./rigs";
import { REF_H } from "../../frame";

const veilFrag = /* glsl */ `
uniform float dim;    // 0..1 darkening
uniform float blurPx; // gaussian sigma-ish radius in px at 1080 high
void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
  vec3 c = inputColor.rgb;
  if (blurPx > 0.25) {
    vec2 px = blurPx * (resolution.y / 1080.0) / resolution;
    vec3 acc = vec3(0.0); float w = 0.0;
    for (int i = -4; i <= 4; i++) for (int j = -4; j <= 4; j++) {
      vec2 o = vec2(float(i), float(j)) * 0.5;
      float k = exp(-dot(o, o) * 0.5);
      acc += texture2D(inputBuffer, uv + o * px).rgb * k; w += k;
    }
    c = acc / w;
  }
  outputColor = vec4(c * (1.0 - dim), inputColor.a);
}`;

/** dim (0..1) and blur (px at 1080 high) for the picture under a phone overlay */
export class VeilEffect extends Effect {
  constructor() {
    super("VeilEffect", veilFrag, {
      blendFunction: BlendFunction.NORMAL, attributes: EffectAttribute.CONVOLUTION,
      uniforms: new Map<string, Uniform>([["dim", new Uniform(0)], ["blurPx", new Uniform(0)]]),
    });
  }
  set dim(v: number) { this.uniforms.get("dim")!.value = v; }
  set blur(v: number) { this.uniforms.get("blurPx")!.value = v; }
}

/** Bloom for emissive sources only; its MIP chain is pinned to a 1080-high frame so glows keep their size at any scale */
const makeBloom = () => {
  const b = new BloomEffect({ blendFunction: BlendFunction.ADD, intensity: 0.6, luminanceThreshold: 1.0, luminanceSmoothing: 0.2, mipmapBlur: true, levels: 6, radius: 0.65 });
  const mip = b.mipmapBlurPass;
  const setSize = mip.setSize.bind(mip);
  mip.setSize = (w: number, h: number) => setSize(Math.round((REF_H * w) / Math.max(h, 1)), REF_H);
  return b;
};

export type PostProps = { cInf: number; focus: number; dim?: number; blur?: number; rig: Rig; ink?: boolean };

export const Post: React.FC<PostProps> = ({ cInf, focus, dim = 0, blur = 0, rig, ink = true }) => {
  const { scene, camera } = useThree();
  const fx = useMemo(() => ({
    ink: new InkPass(scene, camera as THREE.PerspectiveCamera),
    lens: new LensBlur({ maxCoC: 13.5, nearScale: 1.2 }),
    bloom: makeBloom(),
    tone: new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }),
    grade: new GradeEffect(GRADES[rig]),
    veil: new VeilEffect(),
  }), [scene, camera]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { for (const p of Object.values(fx)) p.dispose(); }, [fx]);
  camera.layers.enable(NOINK);
  fx.lens.focus = Math.max(0.3, focus);
  fx.lens.cInf = cInf;
  gradeFor(fx.grade, rig);
  fx.veil.dim = dim;
  fx.veil.blur = blur;
  const on: [boolean, string, object][] = [
    [ink, "ink", fx.ink], [cInf > 0.2, "lensPre", fx.lens.pre], [cInf > 0.2, "lens", fx.lens.main],
    [true, "bloom", fx.bloom], [true, "tone", fx.tone], [true, "grade", fx.grade], [dim > 0 || blur > 0, "veil", fx.veil],
  ];
  return (
    <EffectComposer multisampling={4}>
      {on.filter(([u]) => u).map(([, k, o]) => <primitive key={k} object={o} dispose={null} />)}
    </EffectComposer>
  );
};
