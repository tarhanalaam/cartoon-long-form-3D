// The shot-type library (SKILL.md "Before episode 1" item 4, "Camera and editing"): single, two-shot, group, wide,
// insert, mirror (a face seen in a mirror or dark window), frame (a mark with nobody on it, e.g. a closed door) and
// the ECU shock. Each builds a LOCKED camera (position, look point, vertical fov) plus its focus distance and depth
// of field from a few parameters. Pure functions of their inputs: the story resolves who stands where, then calls them.
//
// Framing rules (16:9): head top at ~22 % of the frame height in singles, the eye line near the upper third, the
// subject centred or on a third, the camera at the subject's eye height (a level tripod), characters face the lens.
// A camera that would sit outside its room moves in along its line and widens its fov to keep the framing.
import type { V3 } from "./marks";

export type Cam = { pos: V3; look: V3; fov: number; roll: number };
export type ShotCam = Cam & { focus: number; cInf: number };
/** a figure: feet position, height (m), facing yaw (deg, 0 = +z), kid = 2.85 head-heights instead of 3.2 */
export type Fig = { p: V3; h: number; yaw: number; kid?: boolean };
export type Size = "ECU" | "CU" | "MCU" | "MS" | "MLS" | "FS";
type Room = [number, number, number, number];

const D2R = Math.PI / 180;
const ASPECT = 16 / 9;
const headH = (f: Fig) => f.h / (f.kid ? 2.85 : 3.2);
/** visible frame height in head-heights for each size (cartoon heads are big: a 1.7 m adult has a 0.53 m head) */
const VIS: Record<Size, number> = { ECU: 1.15, CU: 1.9, MCU: 2.5, MS: 3.3, MLS: 4.4, FS: 0 };
/** default lens per size (vertical fov, deg): close sizes use a longer lens (flatter faces, softer background) */
const FOV: Record<Size, number> = { ECU: 24, CU: 26, MCU: 28, MS: 32, MLS: 36, FS: 40 };
/** blur radius at infinity (px at 1080 high): mild DOF on close shots, the room stays readable */
const DOF: Record<Size, number> = { ECU: 6, CU: 5, MCU: 4, MS: 2.5, MLS: 1.5, FS: 0 };

const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a: V3, k: number): V3 => [a[0] * k, a[1] * k, a[2] * k];
const len = (a: V3) => Math.hypot(a[0], a[1], a[2]);
const dirOf = (azDeg: number): V3 => [Math.sin(azDeg * D2R), 0, Math.cos(azDeg * D2R)];
/** screen-right vector of a camera looking along -dir (horizontal) */
const rightOf = (dir: V3): V3 => [dir[2], 0, -dir[0]];

/** the camera sits at look + dir * d; inside `room` (shrunk by `m`) or it moves in and the fov widens to keep V */
const place = (look: V3, dir: V3, V: number, fov: number, room?: Room, m = 0.22): { pos: V3; fov: number } => {
  let d = V / 2 / Math.tan((fov / 2) * D2R);
  if (room) {
    let t = d;
    const lim = (p: number, dp: number, lo: number, hi: number) => {
      if (dp > 1e-6 && p + dp * t > hi - m) t = Math.max(0.35, (hi - m - p) / dp);
      if (dp < -1e-6 && p + dp * t < lo + m) t = Math.max(0.35, (lo + m - p) / dp);
    };
    lim(look[0], dir[0], room[0], room[2]);
    lim(look[2], dir[2], room[1], room[3]);
    if (t < d) { d = t; fov = Math.min(70, (2 * Math.atan(V / 2 / d)) / D2R); }
  }
  return { pos: add(look, mul(dir, d)), fov };
};

export type SingleOpts = { az?: number; third?: -1 | 0 | 1; room?: Room; fov?: number; low?: number; cInf?: number };
/** single on one figure. az = camera azimuth relative to the figure's facing (deg, + = camera to the figure's left);
 *  third = -1 puts the figure on the left third, +1 the right, 0 centred */
export const single = (f: Fig, size: Size = "MCU", o: SingleOpts = {}): ShotCam => {
  const hh = headH(f), headTop = f.p[1] + f.h;
  const V = size === "FS" ? f.h * 1.3 : VIS[size] * hh;
  // frame top: the head top at 22 % down (ECU crops the top of the head a little and centres on the eyes)
  const top = size === "ECU" ? headTop - 0.08 * hh : headTop + 0.22 * V;
  const cy = top - V / 2;
  const dir = dirOf(f.yaw + (o.az ?? 0));
  const W = V * ASPECT, third = o.third ?? 0;
  // look point shifted so the figure lands on the third: the frame centre sits W/6 to the other side
  const look: V3 = add([f.p[0], cy, f.p[2]], mul(rightOf(dir), -third * (W / 6)));
  const eye = headTop - 0.45 * hh - (o.low ?? 0);
  const fov0 = o.fov ?? FOV[size];
  const pl = place(look, dir, V, fov0, o.room);
  const pos: V3 = [pl.pos[0], eye, pl.pos[2]];
  // keep the frame centre at cy: aim the camera so the look point stays at the centre (a small tilt)
  return { pos, look, fov: pl.fov, roll: 0, focus: len(sub([f.p[0], eye, f.p[2]], pos)), cInf: o.cInf ?? DOF[size] };
};

export type GroupOpts = { az?: number; room?: Room; fov?: number; size?: Size; pad?: number; cInf?: number };
/** two-shot / group: every figure in frame, heads at ~22 % (the tallest), facing the lens */
export const group = (figs: Fig[], o: GroupOpts = {}): ShotCam => {
  const yaw = o.az !== undefined ? o.az : figs.reduce((s, f) => s + f.yaw, 0) / figs.length;
  const dir = dirOf(yaw), rt = rightOf(dir);
  const xs = figs.map((f) => f.p[0] * rt[0] + f.p[2] * rt[2]);
  const span = Math.max(...xs) - Math.min(...xs) + (o.pad ?? 1.0);
  const tall = figs.reduce((a, f) => (f.p[1] + f.h > a.p[1] + a.h ? f : a));
  const size = o.size ?? "MS";
  const V = Math.max(VIS[size === "FS" ? "MLS" : size] * headH(tall), (span / ASPECT) * 1.05, size === "FS" ? tall.h * 1.3 : 0);
  const top = tall.p[1] + tall.h + 0.2 * V, cy = top - V / 2;
  const cx = figs.reduce((s, f) => add(s, f.p), [0, 0, 0] as V3).map((v) => v / figs.length) as V3;
  const look: V3 = [cx[0], cy, cx[2]];
  const pl = place(look, dir, V, o.fov ?? 34, o.room);
  const eye = tall.p[1] + tall.h * 0.82;
  return { pos: [pl.pos[0], Math.max(eye, cy + 0.1), pl.pos[2]], look, fov: pl.fov, roll: 0, focus: len(sub(look, pl.pos)), cInf: o.cInf ?? 2 };
};

/** wide / establishing from a room's cam mark toward a point (default: the room's centre at 1.0 m) */
export const wide = (camP: V3, target: V3, fov = 50): ShotCam =>
  ({ pos: camP, look: target, fov, roll: 0, focus: len(sub(target, camP)), cInf: 0 });

export type InsertOpts = { angle?: "top" | "34" | "side"; az?: number; size?: number; room?: Room; cInf?: number };
/** insert of an object at `at` (its centre): top-down, 3/4 (45 deg) or side; size = visible frame height (m) */
export const insert = (at: V3, o: InsertOpts = {}): ShotCam => {
  const V = o.size ?? 0.5, ang = o.angle ?? "34";
  const el = ang === "top" ? 80 : ang === "34" ? 42 : 8;
  const az = (o.az ?? 0) * D2R;
  const dir: V3 = [Math.sin(az) * Math.cos(el * D2R), Math.sin(el * D2R), Math.cos(az) * Math.cos(el * D2R)];
  const fov = 30, d = V / 2 / Math.tan((fov / 2) * D2R);
  const pos = add(at, mul(dir, d));
  return { pos, look: at, fov, roll: 0, focus: d, cInf: o.cInf ?? 5.5 };
};

/** frame an empty spot (a closed door, a shelf) at eye height h0 with visible height V */
export const frame = (at: V3, yaw: number, V = 1.6, o: { az?: number; room?: Room; h0?: number } = {}): ShotCam => {
  const dir = dirOf(yaw + (o.az ?? 0)), look: V3 = [at[0], at[1] + (o.h0 ?? 1.2), at[2]];
  const pl = place(look, dir, V, 34, o.room);
  return { ...pl, look, roll: 0, focus: len(sub(look, pl.pos)), cInf: 2 };
};

/** a face seen in a mirror / dark window: the camera over the figure's shoulder, looking at the glass where the
 *  reflected card stands (the story puts a mirrored copy of the figure behind the glass). glass = the glass centre. */
export const mirror = (f: Fig, glass: V3, V?: number): ShotCam => {
  const hh = headH(f), vis = V ?? 2.2 * hh;
  const toGlass = sub(glass, f.p); toGlass[1] = 0;
  const dl = len(toGlass) || 1, dirIn: V3 = mul(toGlass, 1 / dl);
  const headY = f.p[1] + f.h - 0.5 * hh;
  // the reflection appears as far behind the glass as the figure is in front: aim at it
  const refl: V3 = [glass[0] + dirIn[0] * dl, headY, glass[2] + dirIn[2] * dl];
  // beside the head, not behind it: a cartoon head is ~0.5 m wide and would fill a long lens
  const back = 0.3, side = rightOf(mul(dirIn, -1));
  const pos: V3 = add([f.p[0] - dirIn[0] * back, headY + 0.05, f.p[2] - dirIn[2] * back], mul(side, 0.75));
  const d = len(sub(refl, pos));
  return { pos, look: refl, fov: Math.min(40, (2 * Math.atan(vis / 2 / d)) / D2R), roll: 0, focus: d, cInf: 3.5 };
};

/** the ECU shock: an ECU that punches in over the first ~10 frames (k = 0..1 progress of the push) */
export const ecuShock = (f: Fig, k: number, o: SingleOpts = {}): ShotCam => {
  const a = single(f, "CU", o), b = single(f, "ECU", o);
  const e = 1 - (1 - Math.min(1, Math.max(0, k))) ** 3;
  const mix = (x: V3, y: V3): V3 => [x[0] + (y[0] - x[0]) * e, x[1] + (y[1] - x[1]) * e, x[2] + (y[2] - x[2]) * e];
  return { pos: mix(a.pos, b.pos), look: mix(a.look, b.look), fov: a.fov + (b.fov - a.fov) * e, roll: 0, focus: a.focus + (b.focus - a.focus) * e, cInf: b.cInf };
};

/** a slow creep-in for the opening push and long holds: move the camera toward its look point by `k` (0..1) */
export const creep = (c: ShotCam, k: number): ShotCam => {
  const pos: V3 = [c.pos[0] + (c.look[0] - c.pos[0]) * k, c.pos[1] + (c.look[1] - c.pos[1]) * k, c.pos[2] + (c.look[2] - c.pos[2]) * k];
  return { ...c, pos, focus: c.focus * (1 - k) };
};
