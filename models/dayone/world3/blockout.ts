// Blockout of a set, built in three.js from world3/layout.json (written by models/dayone/bl/layout.py, the same
// floor plan Blender builds from). Flat colours, practical lights and a soft fill, so the lead can frame shots before
// any bake exists. Moving objects are groups named dyn_<name> (userData.bl = name) with their origin at the hinge /
// base; practical lights are PointLights named L_<name> (userData.bl = name).
import * as THREE from "three";
import { staticFile } from "remotion";
import layout from "./layout.json";

export type Piece = {
  name: string; set: string; room: string; kind: string; box: number[]; col: string; shape: string;
  walkable: boolean; dyn: string | null; pivot: number[] | null; axis: number[] | null; ink: boolean;
  tex?: string; face?: string;   // signs: painted page models/assets/dayone/signs/<tex>.png on the box face `face`
};
export type LightDef = { set: string; room: string; p: number[]; col: string; power: number; radius: number; kind: string; on: Record<string, number> };
export const LAYOUT = layout as unknown as { H: number; pieces: Piece[]; lights: Record<string, LightDef> };

/** Blender watts -> three.js candela for the blockout's physically based point lights (eyeballed, not calibrated) */
export const W2CD = 0.12;

const mats = new Map<string, THREE.Material>();
const matFor = (p: Piece) => {
  const key = p.kind === "glow" ? "glow" : p.kind === "glass" ? "glass" : p.col;
  let m = mats.get(key);
  if (!m) {
    if (p.kind === "glow") m = new THREE.MeshBasicMaterial({ color: new THREE.Color("#ffd9a0").multiplyScalar(2.5) });
    else if (p.kind === "glass") m = new THREE.MeshBasicMaterial({ color: "#1a2238", transparent: true, opacity: 0.55, depthWrite: false });
    else m = new THREE.MeshLambertMaterial({ color: p.col });
    mats.set(key, m);
  }
  return m;
};
const unitBox = new THREE.BoxGeometry(1, 1, 1);
const unitCyl = new THREE.CylinderGeometry(0.5, 0.5, 1, 20);

/** sign textures (our own PNGs, bl/signs.py), loaded once */
const signTex = new Map<string, THREE.Texture>();
export async function loadSigns(set: string) {
  const names = [...new Set(LAYOUT.pieces.filter((p) => p.set === set && p.tex).map((p) => p.tex!))].filter((n) => !signTex.has(n));
  await Promise.all(names.map(async (n) => {
    const t = await new THREE.TextureLoader().loadAsync(staticFile(`dayone/signs/${n}.png`));
    t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    signTex.set(n, t);
  }));
}
const FACE: Record<string, number> = { "+x": 0, "-x": 1, "+y": 2, "-y": 3, "+z": 4, "-z": 5 }; // BoxGeometry groups

function meshFor(p: Piece, origin: number[]) {
  const [x0, y0, z0, x1, y1, z1] = p.box;
  let mat: THREE.Material | THREE.Material[] = matFor(p);
  if (p.tex && signTex.has(p.tex)) {
    const arr: THREE.Material[] = Array(6).fill(mat);
    arr[FACE[p.face ?? "+z"]] = new THREE.MeshLambertMaterial({ map: signTex.get(p.tex)! });
    mat = arr;
  }
  const m = new THREE.Mesh(p.shape === "cyl" ? unitCyl : unitBox, mat);
  m.scale.set(Math.max(x1 - x0, 1e-3), Math.max(y1 - y0, 1e-3), Math.max(z1 - z0, 1e-3));
  m.position.set((x0 + x1) / 2 - origin[0], (y0 + y1) / 2 - origin[1], (z0 + z1) / 2 - origin[2]);
  m.name = p.name;
  m.castShadow = p.kind !== "glass" && p.kind !== "glow" && p.kind !== "ceiling";
  m.receiveShadow = true;
  m.userData.room = p.room;
  if ((p as Piece & { neon?: boolean }).neon) m.userData.neon = true;
  if (p.tex) m.userData.page = true;
  return m;
}

/** The blockout of one set for one rig: static pieces, dyn_<name> groups, L_<name> lights (intensity x rig on). */
export function buildBlockout(set: string, rig: string): THREE.Group {
  const g = new THREE.Group(); g.name = "set_" + set;
  const dyn = new Map<string, THREE.Group>();
  for (const p of LAYOUT.pieces) {
    if (p.set !== set) continue;
    if (p.dyn) {
      let d = dyn.get(p.dyn);
      if (!d) {
        d = new THREE.Group(); d.name = "dyn_" + p.dyn; d.userData.bl = p.dyn;
        d.position.set(...(p.pivot as [number, number, number]));
        dyn.set(p.dyn, d); g.add(d);
      }
      d.add(meshFor(p, p.pivot!));
    } else g.add(meshFor(p, [0, 0, 0]));
  }
  for (const [name, L] of Object.entries(LAYOUT.lights)) {
    if (L.set !== set) continue;
    const on = L.on[rig] ?? 0;
    const pl = new THREE.PointLight(L.col, L.power * W2CD * on, 0, 2);
    pl.name = "L_" + name; pl.userData.bl = name; pl.userData.power = L.power; pl.userData.on = on;
    pl.position.set(...(L.p as [number, number, number]));
    g.add(pl);
  }
  return g;
}
