// Cameras of the re-shoot. Framing rules after the user's review of the first picture: waist-up singles, whole bodies in
// the wides, nobody cut off, close-ups only for the big beats. A single / group is aimed from a compass azimuth and then
// searched around it for the clearest view (space.ts); a placed camera (K) is used exactly as written.
import { add, sub, mul, dot, len, norm, hit, inside, roomAt, type V3, type World } from "./space";

export type Cam = { p: V3; look: V3; fov: number };
export type Shot3 = Cam & { focus: number; blur: number };
/** a figure for framing: soles, height as it stands / sits, head height */
export type Fig = { who: string; p: V3; h: number; head: number; lie?: boolean };
export type Size = "CU" | "MCU" | "MS" | "MLS" | "FS";
const D = Math.PI / 180, ASPECT = 16 / 9;
/** visible frame height in head heights: CU = head and shoulders, MCU = waist up, MS = hips, MLS = knees */
const VIS: Record<Size, number> = { CU: 2.0, MCU: 2.7, MS: 3.25, MLS: 4.1, FS: 0 };
const FOV: Record<Size, number> = { CU: 27, MCU: 30, MS: 33, MLS: 36, FS: 38 };
/** blur radius at infinity, px at 1080: mild, the room stays readable */
const BLUR: Record<Size, number> = { CU: 5, MCU: 3.5, MS: 2.5, MLS: 1.5, FS: 0 };
const TOP: Record<Size, number> = { CU: 0.17, MCU: 0.19, MS: 0.18, MLS: 0.15, FS: 0.13 };
export const dirOf = (az: number): V3 => [Math.sin(az * D), 0, Math.cos(az * D)];
const rightOf = (toCam: V3): V3 => [toCam[2], 0, -toCam[0]];

export type Basis = { C: V3; R: V3; U: V3; F: V3; t: number };
export const basis = (c: Cam): Basis => {
  const F = norm(sub(c.look, c.p)), R = norm([-F[2], 0, F[0]]);
  const U: V3 = [R[1] * F[2] - R[2] * F[1], R[2] * F[0] - R[0] * F[2], R[0] * F[1] - R[1] * F[0]];
  return { C: c.p, R, U, F, t: Math.tan((c.fov / 2) * D) };
};
/** -> [x 0..1, y 0..1 (down), depth m] */
export const project = (b: Basis, P: V3): V3 => {
  const v = sub(P, b.C), z = dot(v, b.F);
  return [0.5 + dot(v, b.R) / z / (2 * b.t * ASPECT), 0.5 - dot(v, b.U) / z / (2 * b.t), z];
};
/** a figure's screen box: head box and body box */
export const boxOf = (b: Basis, f: Fig) => {
  const top = project(b, [f.p[0], f.p[1] + f.h, f.p[2]]), sole = project(b, f.p), z = top[2];
  const px = 1 / (2 * b.t * z); // metres -> fraction of frame height
  const hw = (0.47 * f.head * px) / ASPECT, bw = (0.62 * f.head * px) / ASPECT, hh = f.head * px;
  return { z, x: top[0], top: top[1], sole: sole[1], head: [top[0] - hw, top[1], top[0] + hw, top[1] + hh], body: [sole[0] - bw, top[1], sole[0] + bw, sole[1]] };
};

/** the frame edge cuts through this figure's head (or takes it off): such a bystander is left out of singles and groups */
export const headCut = (b: Basis, f: Fig): boolean => {
  if (dot(sub(f.p, b.C), b.F) < 0.25) return true;
  const h = boxOf(b, f).head;
  return h[0] < 0.004 || h[2] > 0.996 || h[1] < 0.004 || h[3] > 1;
};

/** a bystander mostly hidden behind a subject: also left out */
export const buried = (b: Basis, f: Fig, subj: Fig[]): boolean => {
  const o = boxOf(b, f), w = o.head[2] - o.head[0];
  return subj.some((x) => { const q = boxOf(b, x); return q.z < o.z && Math.min(q.body[2], o.head[2]) - Math.max(q.body[0], o.head[0]) > 0.25 * w && Math.min(q.sole, o.head[3]) > Math.max(q.top, o.head[1]); });
};

/** how bad a view is: 0 = perfect. Reasons are collected for the check script */
export const judge = (w: World, c: Cam, subj: Fig[], others: Fig[], full: boolean, why?: string[]): number => {
  let s = 0;
  const say = (k: number, m: string) => { s += k; if (k >= 3 && why && !why.includes(m)) why.push(m); };
  const ib = inside(w, c.p); if (ib) say(100, `camera in ${ib}`);
  if (!roomAt(w.set, c.p)) say(6, "camera outside the rooms");
  const b = basis(c), side = b.R;
  for (const f of subj) {
    const pts: [number, V3, string][] = [];
    const at = (up: number, sx: number): V3 => add([f.p[0], f.p[1] + up, f.p[2]], mul(side, sx));
    for (const sx of [-0.35, 0, 0.35]) { pts.push([14, at(f.h - 0.55 * f.head, sx * f.head), "head"]); }
    pts.push([14, at(f.h - 0.12 * f.head, 0), "head"], [8, at(f.h - 1.4 * f.head, 0), "chest"], [4, at(f.h - 1.9 * f.head, 0), "waist"]);
    if (full) pts.push([4, at(0.45, 0), "legs"], [3, at(0.08, 0), "feet"]);
    for (const [k, p, n] of pts) { const h = hit(w, c.p, p); if (h && !(n !== "head" && /table/.test(h.name))) say(k, `${f.who} ${n} behind ${h.name}`); }
    const bx = boxOf(b, f);
    if (bx.head[0] < 0.01 || bx.head[2] > 0.99 || bx.head[1] < 0.02) say(12, `${f.who} head at the frame edge`);
    if (full && (bx.sole > 0.985 || bx.body[0] < 0 || bx.body[2] > 1)) say(6, `${f.who} body cut (soles ${bx.sole.toFixed(2)})`);
  }
  const far = Math.min(...subj.map((f) => len(sub(f.p, c.p))));
  let near = 0;
  for (let i = -4; i <= 4; i++) for (let j = -2; j <= 2; j++) {
    const d = add(b.F, add(mul(b.R, (i / 4.3) * b.t * ASPECT), mul(b.U, (-j / 2.3) * b.t)));
    const h = hit(w, c.p, add(c.p, mul(d, far * 0.62)), 1);
    if (h) near += 1;
  }
  if (near) say(near * 0.9, `${near}/45 of the frame blocked close to the lens`);
  const sb = subj.map((f) => boxOf(b, f));
  for (const [i, q] of sb.entries()) for (const [j, n] of sb.entries()) if (n.z < q.z) { // one subject hiding another
    const ox = Math.min(n.body[2], q.head[2]) - Math.max(n.body[0], q.head[0]), oy = Math.min(n.sole, q.head[3]) - Math.max(n.top, q.head[1]);
    if (ox > 0.12 * (q.head[2] - q.head[0]) && oy > 0) say(40, `${subj[j].who} covers ${subj[i].who}`);
  }
  for (const o of others) {
    const v = sub(o.p, c.p); if (dot(v, b.F) < 0.25) continue;
    const ob = boxOf(b, o);
    if (ob.body[2] < 0 || ob.body[0] > 1) continue;
    if (headCut(b, o) || buried(b, o, subj)) continue; // left out of the shot (direct.ts cardsAt)
    if (hit(w, c.p, [o.p[0], o.p[1] + o.h - 0.5 * o.head, o.p[2]])) continue;
    for (const q of sb) {
      const ov = Math.min(ob.head[2], q.head[2]) - Math.max(ob.head[0], q.head[0]);
      const oy = Math.min(ob.sole, q.head[3]) - Math.max(ob.top, q.head[1]);
      if (ob.z < q.z && ov > 0 && oy > 0) say(40, `${o.who} covers a face`);
      else if (ob.z < q.z - 0.3) say(14, `${o.who} in the foreground`);
      else if (ov > 0) say(4, `${o.who} right behind the subject`);
      else if (ob.head[0] < 0 || ob.head[2] > 1) say(4.5, `${o.who} cut by the frame edge`);
    }
  }
  return s;
};

const SWING = [0, 10, -10, 20, -20, 32, -32, 45, -45, 60, -60, 80, -80];
const search = (mk: (da: number, k: number) => Cam, w: World, subj: Fig[], others: Fig[], full: boolean, lock?: boolean) => {
  let best = mk(0, 1), bs = Infinity;
  for (const da of lock ? [0] : SWING) for (const k of lock ? [1] : [1, 0.82, 0.68]) {
    const c = mk(da, k), s = judge(w, c, subj, others, full) + Math.abs(da) * 0.05 + (1 - k) * 6;
    if (s < bs - 1e-6) { bs = s; best = c; }
  }
  return best;
};
const finish = (c: Cam, focusOn: V3, blur: number): Shot3 => ({ ...c, focus: Math.max(0.3, dot(sub(focusOn, c.p), norm(sub(c.look, c.p)))), blur });

export type SOpt = { az: number; third?: -1 | 0 | 1; lock?: boolean; low?: number };
/** a single: third = -1 puts the figure on the left third, 1 on the right, 0 centred */
export const single = (f: Fig, size: Size, o: SOpt, w: World, others: Fig[]): Shot3 => {
  const V = size === "FS" ? f.h * 1.34 : VIS[size] * f.head, headTop = f.p[1] + f.h, eye = headTop - 0.5 * f.head - (o.low ?? 0);
  const cy = headTop + TOP[size] * V - V / 2, sh = ((o.third ?? 0) * V * ASPECT) / 7.5;
  const mk = (da: number, k: number): Cam => {
    const dir = dirOf(o.az + da), d = (V / 2 / Math.tan((FOV[size] / 2) * D)) * k, fov = (2 * Math.atan(V / 2 / d)) / D;
    const look = add([f.p[0], cy, f.p[2]], mul(rightOf(dir), -sh));
    const q = add(look, mul(dir, d));
    return { p: [q[0], Math.max(0.25, size === "FS" ? cy + 0.25 : eye), q[2]], look, fov };
  };
  const c = search(mk, w, [f], others, size === "FS", o.lock);
  return finish(c, [f.p[0], eye, f.p[2]], BLUR[size]);
};
/** two or more figures; FS = whole bodies, soles above the subtitle's lower edge */
export const group = (fs: Fig[], size: Size, o: SOpt & { pad?: number }, w: World, others: Fig[]): Shot3 => {
  const top = Math.max(...fs.map((f) => f.p[1] + f.h)), low = Math.min(...fs.map((f) => f.p[1]));
  const head = Math.max(...fs.map((f) => f.head)), c0 = mul(fs.reduce((a, f) => add(a, f.p), [0, 0, 0] as V3), 1 / fs.length);
  const mk = (da: number, k: number): Cam => {
    const dir = dirOf(o.az + da), rt = rightOf(dir), xs = fs.map((f) => dot(sub(f.p, c0), rt));
    const span = Math.max(...xs) - Math.min(...xs) + 1.35 * head + (o.pad ?? 0.5), mid = (Math.max(...xs) + Math.min(...xs)) / 2;
    const V = Math.max(size === "FS" ? (top - low) * 1.33 : VIS[size] * head, span / ASPECT);
    const cy = top + TOP[size] * V - V / 2, d = (V / 2 / Math.tan((FOV[size] / 2) * D)) * k;
    const near = Math.max(...fs.map((f) => dot(sub(f.p, c0), dir)));
    const look: V3 = add([c0[0], cy, c0[2]], mul(rt, mid)), q = add(look, mul(dir, d + Math.max(0, near) * 0.8));
    return { p: [q[0], size === "FS" ? cy + 0.3 : top - 0.5 * head, q[2]], look, fov: (2 * Math.atan(V / 2 / d)) / D };
  };
  const c = search(mk, w, fs, others, size === "FS", o.lock);
  return finish(c, c0[1] < 1 ? [c0[0], 1.2, c0[2]] : c0, BLUR[size] * 0.6);
};
/** an object: `at` its centre, V = visible height (m), el = camera elevation */
export const insert = (at: V3, V: number, az: number, el: number, w: World): Shot3 => {
  let best: Cam | null = null, bs = Infinity;
  for (const da of [0, 30, -30, 60, -60, 100, -100, 150, 180]) for (const e of [el, el + 15, el - 12]) {
    const dir = dirOf(az + da), d = V / 2 / Math.tan(17 * D), h = Math.cos(e * D);
    const p: V3 = [at[0] + dir[0] * d * h, at[1] + d * Math.sin(e * D), at[2] + dir[2] * d * h];
    const s = (inside(w, p, 0.05) ? 50 : 0) + (hit(w, p, at, 0.9) ? 30 : 0) + Math.abs(da) * 0.03 + Math.abs(e - el) * 0.05;
    if (s < bs) { bs = s; best = { p, look: at, fov: 34 }; }
  }
  return finish(best!, at, 5);
};
/** Blender's lens for a wanted blur radius at infinity (px at 1080, sensor height 24 mm) */
export const fstopOf = (c: Shot3): number | null => {
  if (c.blur < 0.3) return null;
  const f = 12 / Math.tan((c.fov / 2) * D), s = Math.max(c.focus * 1000, 1.5 * f);
  return Math.max(0.6, (f * f * 1080) / (24 * 2 * c.blur * (s - f)));
};
