// The Blender world as plain geometry (world's marks.json + layout.json): rooms, marks, walls with their openings,
// furniture boxes. Used to aim cameras: is a spot free, does a ray reach a face, which walls does the renderer hide.
// Coordinates: three.js style, y up, metres; +x east, +z south (the street). Azimuths in degrees: the compass
// direction from the subject TO the camera: 0 = camera to the south (+z), 90 = east (+x), 180 = north, 270 = west.
import marksJson from "../blender/marks.json";
import layoutJson from "../blender/layout.json";

export type V3 = [number, number, number];
export type SetName = "home" | "diner";
export type Mark = { p: V3; yaw?: number; kind: string; look?: V3; fov?: number; seat?: number };
type Dyn = { motion: "rot" | "lift" | "prop"; open_max?: number; rest_hidden?: boolean };
type SetM = { rooms: Record<string, number[]>; marks: Record<string, Mark>; spots: Record<string, V3>; dyns: Record<string, Dyn> };
export const M = marksJson as unknown as Record<SetName, SetM>;
const L = layoutJson as unknown as {
  walls: { name: string; room: string; box: number[] }[];
  openings: { name: string; kind: string; cut: Record<string, string>; a: number; b: number; y0: number; y1: number }[];
  occluders: { name: string; room: string; dyn: string | null; box: number[] }[];
};
export const mark = (set: SetName, n: string): Mark => { const m = M[set].marks[n]; if (!m) throw new Error(`no mark ${set}:${n}`); return m; };
export const spot = (set: SetName, n: string): V3 => { const p = M[set].spots[n]; if (!p) throw new Error(`no spot ${set}:${n}`); return p; };

export const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const mul = (a: V3, k: number): V3 => [a[0] * k, a[1] * k, a[2] * k];
export const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const len = (a: V3) => Math.hypot(a[0], a[1], a[2]);
export const norm = (a: V3): V3 => mul(a, 1 / (len(a) || 1));

const DINER_ROOMS = new Set(["diner"]);
const setOfRoom = (r: string): SetName => (DINER_ROOMS.has(r) ? "diner" : "home");
export const roomAt = (set: SetName, p: V3): string | null => {
  for (const [k, r] of Object.entries(M[set].rooms)) if (p[0] >= r[0] && p[0] <= r[2] && p[2] >= r[1] && p[2] <= r[3]) return k;
  return null;
};

/** boxes that never block a view in practice: thin, overhead, on the floor, or a union box much bigger than the thing */
const IGNORE = /rug|runner|din\.pendant|joists|tubes|ceiling|\.lamp$|signs|pegboard|\.pass|din\.kitchen|hole_debris|creeper|sign_floor|fairy|ladder|backsplash|cafe|sign_mount|mirror|(liv|rosie)\.curtain|worktop|chair_(ben|jen|rosie)|bench1/;
export type Doors = Record<string, number>; // openings that stand open (name -> 0..1)
export type World = { set: SetName; hidden: Set<string>; doors: Doors };

/** the walls world's renderer hides for this camera (jobs.py auto_walls, same rule) */
export const autoWalls = (set: SetName, C: V3, look: V3): Set<string> => {
  const f = norm(sub(look, C)), out = new Set<string>();
  for (const w of L.walls) {
    if (setOfRoom(w.room) !== set) continue;
    const [x0, z0, x1, z1] = M[set].rooms[w.room], side = w.name.slice(-1);
    let d = 0, inw = 0, lat = 0, lo = 0, hi = 0;
    if (side === "n") [d, inw, lat, lo, hi] = [C[2] - z0, f[2], C[0], x0, x1];
    if (side === "s") [d, inw, lat, lo, hi] = [z1 - C[2], -f[2], C[0], x0, x1];
    if (side === "w") [d, inw, lat, lo, hi] = [C[0] - x0, f[0], C[2], z0, z1];
    if (side === "e") [d, inw, lat, lo, hi] = [x1 - C[0], -f[0], C[2], z0, z1];
    if (d < 0.15 && d > -6 && inw > 0.1 && lo - 1.5 < lat && lat < hi + 1.5) out.add(w.name);
  }
  return out;
};

const enter = (a: V3, d: V3, b: number[], pad = 0): number | null => {
  let t0 = 0, t1 = 1;
  for (let i = 0; i < 3; i++) {
    const lo = b[i] + pad, hi = b[i + 3] - pad;
    if (hi <= lo) return null;
    if (Math.abs(d[i]) < 1e-9) { if (a[i] < lo || a[i] > hi) return null; continue; }
    let u = (lo - a[i]) / d[i], v = (hi - a[i]) / d[i];
    if (u > v) [u, v] = [v, u];
    t0 = Math.max(t0, u); t1 = Math.min(t1, v);
    if (t0 > t1) return null;
  }
  return t0;
};
/** first thing between a and b: { t: 0..1 along the segment, name } or null. `end` ignores the last part */
export const hit = (w: World, a: V3, b: V3, end = 0.985): { t: number; name: string } | null => {
  const d = sub(b, a), walls = autoWalls(w.set, a, b);
  let best: { t: number; name: string } | null = null;
  const take = (t: number | null, name: string) => { if (t !== null && t < end && (!best || t < best.t)) best = { t, name }; };
  for (const o of L.occluders) {
    if ((w.set === "diner") !== o.name.startsWith("din.")) continue;
    if (IGNORE.test(o.name) || (o.dyn && w.hidden.has(o.dyn))) continue;
    take(enter(a, d, o.box, 0.01), o.name);
  }
  for (const wl of L.walls) {
    if (setOfRoom(wl.room) !== w.set || w.hidden.has(wl.name)) continue;
    if (walls.has(wl.name)) continue;
    const t = enter(a, d, wl.box);
    if (t === null || t >= end) continue;
    const side = wl.name.slice(-1), p = add(a, mul(d, t)), u = side === "n" || side === "s" ? p[0] : p[2];
    const open = L.openings.some((o) => o.cut[wl.room] === side && u > o.a && u < o.b && p[1] > o.y0 && p[1] < o.y1 && (o.kind === "open" || (w.doors[o.name] ?? 0) > 0.3));
    if (!open) take(t, wl.name);
  }
  return best;
};
export const inside = (w: World, p: V3, pad = 0.12): string | null => {
  for (const o of L.occluders) {
    if ((w.set === "diner") !== o.name.startsWith("din.") || IGNORE.test(o.name) || (o.dyn && w.hidden.has(o.dyn))) continue;
    const b = o.box;
    if (p[0] > b[0] - pad && p[0] < b[3] + pad && p[1] > b[1] - pad && p[1] < b[4] + pad && p[2] > b[2] - pad && p[2] < b[5] + pad) return o.name;
  }
  return null;
};
/** the height of a table top right in front of a seat, or null */
export const tableNear = (set: SetName, x: number, z: number, r = 0.75): number | null => {
  for (const o of L.occluders) if (/table/.test(o.name) && !/side/.test(o.name) && (set === "diner") === o.name.startsWith("din.")) {
    const b = o.box; if (x > b[0] - r && x < b[3] + r && z > b[2] - r && z < b[5] + r) return b[4];
  }
  return null;
};
