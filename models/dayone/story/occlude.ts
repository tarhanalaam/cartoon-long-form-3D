// Line-of-sight test against the set's solid pieces (world3/layout.json boxes: walls, furniture, outside pieces).
// Doors, props, trim, glass, glow, floors and ceilings never block (doors may stand open; the rest is thin or
// behind the subject). Used by the story to swing a single / group camera around a cabinet or wall.
import layout from "../world3/layout.json";
import type { V3 } from "./marks";

type Piece = { set: string; kind: string; box: number[]; name: string };
const SOLID = new Set(["wall", "furn", "outside"]);
const BOXES: Record<string, { name: string; b: number[] }[]> = {};
for (const p of (layout as unknown as { pieces: Piece[] }).pieces) {
  if (!SOLID.has(p.kind)) continue;
  (BOXES[p.set] ??= []).push({ name: p.name, b: p.box });
}

/** first box a segment a->b passes through (shrunk by `pad` so grazing an edge does not count), or null */
export const hitBox = (set: string, a: V3, b: V3, pad = 0.02): string | null => {
  const d: V3 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  for (const { name, b: bx } of BOXES[set] ?? []) {
    // the box the target sits in (a dish pile around the bowl, a shop shelf around the sneakers) never blocks it
    if (b[0] > bx[0] - 0.02 && b[0] < bx[3] + 0.02 && b[1] > bx[1] - 0.02 && b[1] < bx[4] + 0.02 && b[2] > bx[2] - 0.02 && b[2] < bx[5] + 0.02) continue;
    let t0 = 0.02, t1 = 0.98; // ignore the very ends (the camera may touch a wall, the target may sit on a seat)
    let ok = true;
    for (let i = 0; i < 3 && ok; i++) {
      const lo = bx[i] + pad, hi = bx[i + 3] - pad;
      if (hi <= lo) { ok = false; break; }
      if (Math.abs(d[i]) < 1e-9) { if (a[i] < lo || a[i] > hi) ok = false; continue; }
      let u0 = (lo - a[i]) / d[i], u1 = (hi - a[i]) / d[i];
      if (u0 > u1) [u0, u1] = [u1, u0];
      t0 = Math.max(t0, u0); t1 = Math.min(t1, u1);
      if (t0 > t1) ok = false;
    }
    if (ok) return name;
  }
  return null;
};

/** is a point inside a solid box (grown by pad)? (a camera must never sit in a wall or a cabinet) */
export const insideBox = (set: string, p: V3, pad = 0.05): string | null => {
  for (const { name, b } of BOXES[set] ?? []) {
    if (p[0] > b[0] - pad && p[0] < b[3] + pad && p[1] > b[1] - pad && p[1] < b[4] + pad && p[2] > b[2] - pad && p[2] < b[5] + pad) return name;
  }
  return null;
};

/** top of the furniture under a point's footprint between y lo and hi (a table in front of a seat), or null */
export const surfaceAt = (set: string, x: number, z: number, lo = 0.45, hi = 1.0): number | null => {
  let best: number | null = null;
  for (const { b } of BOXES[set] ?? []) {
    if (x > b[0] && x < b[3] && z > b[2] && z < b[5] && b[4] >= lo && b[4] <= hi && b[4] - b[1] < 0.2) best = Math.max(best ?? 0, b[4]);
  }
  return best;
};

/** does a figure (vertical cylinder at p, radius r, height h: cartoon heads are wide) cut the segment a->b? */
export const hitFig = (a: V3, b: V3, p: V3, h: number, r = 0.16) => {
  const dx = b[0] - a[0], dz = b[2] - a[2], L2 = dx * dx + dz * dz || 1;
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[2] - a[2]) * dz) / L2));
  if (t < 0.05 || t > 0.9) return false;
  const x = a[0] + dx * t, z = a[2] + dz * t, y = a[1] + (b[1] - a[1]) * t;
  return Math.hypot(x - p[0], z - p[2]) < r && y < p[1] + h && y > p[1];
};

/** how far (m) a seat reaches in front of a sit mark along its facing: the first step whose footprint has no
 *  furniture top within 6 cm of the seat height */
export const seatDepth = (set: string, p: V3, fx: number, fz: number) => {
  for (let k = 0; k <= 0.8; k += 0.02) {
    const x = p[0] + fx * k, z = p[2] + fz * k;
    const on = (BOXES[set] ?? []).some(({ b }) => x > b[0] && x < b[3] && z > b[2] && z < b[5] && Math.abs(b[4] - p[1]) < 0.06);
    if (!on) return k;
  }
  return 0.8;
};
