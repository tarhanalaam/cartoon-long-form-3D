// World API of "Day One" for the three.js side (contracts.md section 6). Owner: world.
//
//   loadSet(set, rig, {quality})  -> THREE.Group with every dyn_<name> (userData.bl = name) and L_<name> light
//       "blockout": flat colours from world3/layout.json (the same floor plan Blender builds), practical lights + a
//                   soft fill: works now, for framing shots.
//       "baked":    models/assets/dayone/baked/<set>_<rig>.glb (lighting baked into textures) + the same named
//                   dyn_/L_ nodes. Until a bake exists it warns and falls back to the blockout.
//   RIG3[rig]      key direction, card tint / shade floor, fog, grade preset name
//   lightCard(mat, rig)  makes a card material match the rig (tint + shade floor; the render test refines it)
//   <Post cInf focus dim blur rig />  the post chain (ink, DOF, bloom, tone, grade, veil)
//   setSignGlow(group, on)         sign_glow: the HALE AUTO sign's neon + page glow (sc. 18); never baked
//   setCalendarDay(group, 0..3)    shows calendar_day<n> on the fridge and hides the others (0 = none)
//   DYNS[name]                     pivot, axis, motion ("rotate" deg | "slide" m | "prop") and the open value per dyn
//
// Marks (where people stand, sit, where cameras go): models/dayone/marks.json. Ground: models/dayone/ground.json
// with templates/export/ground.ts makeGroundAt().
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { staticFile } from "remotion";
import { buildBlockout, loadSigns, LAYOUT, W2CD } from "./blockout";
export { LAYOUT } from "./blockout";
import { RIG3, FILL } from "./rigs";
import type { SetName, Rig } from "./rigs";

export type { SetName, Rig, Rig3 } from "./rigs";
export { RIG3, RIGS } from "./rigs";
export { Post } from "./post";
export type { PostProps } from "./post";
export { NOINK } from "./ink";

export type Quality = "blockout" | "baked";

/** the GLB of a baked (set, rig), relative to Remotion's publicDir (models/assets) */
export const bakedPath = (set: SetName, rig: Rig) => `dayone/baked/${set}_${rig}.glb`;

function addFill(g: THREE.Group, rig: Rig) {
  const f = FILL[rig];
  const h = new THREE.HemisphereLight(f.sky, f.ground, f.i); h.name = "fill"; g.add(h);
  g.userData.background = f.bg;
}

/** practical lights of a set as named PointLights (L_<name>, userData.bl), intensity x the rig's on value */
function addPracticals(g: THREE.Group, set: SetName, rig: Rig, scale = 1) {
  for (const [name, L] of Object.entries(LAYOUT.lights)) {
    if (L.set !== set || g.getObjectByName("L_" + name)) continue;
    const on = L.on[rig] ?? 0;
    const pl = new THREE.PointLight(L.col, L.power * W2CD * on * scale, 0, 2);
    pl.name = "L_" + name; pl.userData.bl = name; pl.userData.power = L.power; pl.userData.on = on;
    pl.position.set(...(L.p as [number, number, number]));
    g.add(pl);
  }
}

/** baked GLB materials -> unlit three.js materials: the light is in the texture (bl/bake.py stores radiance / HEADROOM) */
const HEADROOM = 2.0;
/** per-rig exposure of the baked light (Cycles' full bounce light runs brighter than EEVEE's): tuned in the render test */
export const BAKE_EXPOSURE: Record<Rig, number> = { night: 0.5, morning: 0.9, day: 0.65, sunset: 0.6, diner: 0.28 };
/** per-rig colour balance of the baked light (the Cycles bake runs warmer than EEVEE: less blue sky/ambient) */
export const BAKE_TINT: Record<Rig, [number, number, number]> = { night: [0.9, 1.18, 1.08], morning: [1, 1, 1], day: [1, 1, 1], sunset: [1, 1, 1], diner: [1, 1, 1] };
const INK = "#241726";
const NEON_OFF = new THREE.Color("#6a3434");
const NEON_ON = new THREE.Color("#ff7a4a").multiplyScalar(5);
function unlitBaked(g: THREE.Group, set: SetName, rig: Rig) {
  const cache = new Map<string, THREE.Material>();
  g.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.castShadow = false; mesh.receiveShadow = false;
    const conv = (m: THREE.Material): THREE.Material => {
      const hit = cache.get(m.uuid);
      if (hit) return hit;
      const sm = m as THREE.MeshStandardMaterial;
      const n = m.name;
      let out: THREE.Material;
      if (n.startsWith("BAKED_")) {
        out = new THREE.MeshBasicMaterial({ map: sm.map, color: new THREE.Color(...BAKE_TINT[rig]).multiplyScalar(HEADROOM * BAKE_EXPOSURE[rig]) });
        if (sm.map) sm.map.anisotropy = 8;
      } else if (n.startsWith("ink")) {
        out = new THREE.MeshBasicMaterial({ color: INK });
      } else if (n.startsWith("glow_")) {
        const lt = n.slice(5).replace(/\.\d+$/, "");
        const L = LAYOUT.lights[lt];
        const k = (m.userData.glow_k as number | undefined) ?? 6;
        const on = L ? (L.on[rig] ?? 0) : 1;
        out = new THREE.MeshBasicMaterial({ color: new THREE.Color("#f2e6c8").multiplyScalar(0.25).add(new THREE.Color("#ffdca8").multiplyScalar(k * on * 0.5)) });
      } else if (n.startsWith("neon")) {
        out = new THREE.MeshBasicMaterial({ color: NEON_OFF.clone() });
      } else if (n.startsWith("glass")) {
        out = new THREE.MeshBasicMaterial({ color: new THREE.Color("#202848").multiplyScalar(0.6), transparent: true, opacity: 0.22, depthWrite: false });
      } else {
        out = m;                                   // not baked (should not happen): leave it lit
      }
      out.name = n;
      cache.set(m.uuid, out);
      return out;
    };
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(conv) : conv(mesh.material);
  });
  // shadow catchers: invisible floors that only show the cards' shadows (the set's own shadows are baked)
  const catcher = new THREE.ShadowMaterial({ color: new THREE.Color("#241726"), opacity: 0.45 });
  for (const p of LAYOUT.pieces) {
    if (p.set !== set || p.kind !== "floor") continue;
    const [x0, , z0, x1, y1, z1] = p.box;
    const pl = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, z1 - z0), catcher);
    pl.rotation.x = -Math.PI / 2; pl.position.set((x0 + x1) / 2, y1 + 0.002, (z0 + z1) / 2);
    pl.receiveShadow = true; pl.name = "catch_" + p.name; pl.userData.catcher = true;
    g.add(pl);
  }
}

export async function loadSet(set: SetName, rig: Rig, opts?: { quality?: Quality }): Promise<THREE.Group> {
  const quality = opts?.quality ?? "blockout";
  if (quality === "baked") {
    try {
      const gltf = await new GLTFLoader().loadAsync(staticFile(bakedPath(set, rig)));
      const g = gltf.scene as unknown as THREE.Group;
      g.name = "set_" + set;
      g.traverse((o) => {                       // Blender names survive the export: tag the moving ones
        const m = /^dyn_(.+)$/.exec(o.name);
        if (m && !o.name.includes("_knob")) o.userData.bl = m[1];
      });
      unlitBaked(g, set, rig);
      addPracticals(g, set, rig, 1);            // the set ignores them (unlit); they light cards and cast card shadows
      g.traverse((o) => {
        const pl = o as THREE.PointLight;
        if (pl.isPointLight && pl.intensity > 0 && pl.userData.power >= 60) {
          pl.castShadow = true; pl.shadow.mapSize.set(1024, 1024); pl.shadow.bias = -0.002; pl.shadow.radius = 3;
          pl.shadow.camera.near = 0.05; pl.shadow.camera.far = 12;
        }
      });
      g.userData.quality = "baked";
      g.userData.background = FILL[rig].bg;
      return g;
    } catch (e) {
      console.warn(`loadSet: no bake for ${set}/${rig} yet (${String(e).slice(0, 120)}): using the blockout`);
    }
  }
  await loadSigns(set);
  const g = buildBlockout(set, rig);
  addFill(g, rig);
  g.userData.quality = "blockout";
  return g;
}

/** the cards' emission floor per rig, = bl/look.py RIGS cardK (Blender: diffuse + cardK x drawing) */
export const CARD_K: Record<Rig, number> = { night: 0.34, morning: 0.55, day: 0.6, sunset: 0.4, diner: 0.75 };

/** Light a character card like the rig: the card becomes Lambert (lit by the set's L_ practicals and the rig key), with
 *  an emission floor of RIG3 shade x the drawing (faces never go muddy), tinted by the rig. Cards cast shadows through
 *  their alpha (customDistance / customDepth materials). Returns the new material; call once per card. */
export function lightCard(mat: THREE.Material, rig: Rig, mesh?: THREE.Mesh): THREE.Material {
  const r = RIG3[rig];
  const src = mat as THREE.MeshBasicMaterial;
  const tint = new THREE.Color(r.tint);
  const m = new THREE.MeshLambertMaterial({
    map: src.map ?? null, color: tint, alphaTest: 0.5, transparent: false, side: THREE.DoubleSide,
    emissive: new THREE.Color(1, 1, 1).multiplyScalar(CARD_K[rig]), emissiveMap: src.map ?? null,
  });
  m.userData.rig = rig; m.userData.card = true;
  if (mesh) {
    mesh.material = m; mesh.castShadow = true; mesh.receiveShadow = false;
    mesh.customDistanceMaterial = new THREE.MeshDistanceMaterial({ map: src.map ?? null, alphaTest: 0.5 });
    mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ map: src.map ?? null, alphaTest: 0.5 });
  }
  return m;
}

/** dyn table from layout.py: pivot (world, three.js), axis, motion and the open value (degrees or metres) */
export const DYNS = (LAYOUT as unknown as { dyns: Record<string, { set: string; room: string; pivot: number[]; axis: number[];
  motion: "rotate" | "slide" | "prop"; open: number | null; note: string }> }).dyns;

/** Light or switch off the HALE AUTO sign (dyn sign_wall): the neon border glows (HDR, so it blooms) and the painted
 *  page brightens. Works on the blockout and the baked set; call per frame or once per scene. */
export function setSignGlow(group: THREE.Object3D, on: boolean) {
  const sign = group.getObjectByName("dyn_sign_wall");
  if (!sign) return;
  sign.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    if (o.name.includes("neon") || o.userData.neon) {
      if (!o.userData.neonMat) { o.userData.neonMat = new THREE.MeshBasicMaterial({ color: NEON_OFF.clone() }); m.material = o.userData.neonMat; }
      (o.userData.neonMat as THREE.MeshBasicMaterial).color.copy(on ? NEON_ON : NEON_OFF);
    } else if (o.name.includes("page") || o.userData.page) {
      const list = (Array.isArray(m.material) ? m.material : [m.material]) as THREE.Material[];
      for (const mt of list) {
        const bm = mt as THREE.MeshBasicMaterial;
        if (!bm.map) continue;                                   // only the painted page
        if (bm.userData.baseCol === undefined) bm.userData.baseCol = bm.color.clone();
        bm.color.copy(bm.userData.baseCol as THREE.Color).multiplyScalar(on ? 1.8 : 1);
        const lm = mt as THREE.MeshLambertMaterial;
        if (lm.emissive) { lm.emissive.set(on ? "#ffffff" : "#000000"); lm.emissiveMap = lm.map; lm.emissiveIntensity = on ? 0.6 : 0; }
      }
    }
  });
}

/** The sober calendar on the fridge: show calendar_day<day> (1..3), hide the other pages; 0 hides them all. */
export function setCalendarDay(group: THREE.Object3D, day: number) {
  for (let d = 1; d <= 3; d++) {
    const o = group.getObjectByName("dyn_calendar_day" + d);
    if (o) o.visible = d === day;
  }
}
