// The exporter: shots -> world's job JSONs + the list of character images to draw. Bundled with esbuild, run by node:
//   node export.cjs check                 shot statistics and view problems, writes nothing
//   node export.cjs draft <dir> [ids]     one job per shot, one frame (the middle), 8 samples
//   node export.cjs final <dir> [ids]     the whole film
// Writes <dir>/jobs/<id>.json and <dir>/cards.jsonl (one line per image: path, height px, state, held).
import fs from "node:fs";
import path from "node:path";
import "./scenes";
import { SHOTS, camsOf, cardsAt, stageAt, sceneOf, handWorld, showsFigs, type Shot, type CardOut } from "./direct";
import { fstopOf, basis, project } from "./cams";
import { M, type V3 } from "./space";
import { TOTAL } from "../story/timeline";

const [, , mode, dir, only] = process.argv;
const ids = only ? new Set(only.split(",")) : null;
const R = (v: number, n = 4) => +v.toFixed(n), R3 = (v: V3) => v.map((x) => R(x)) as V3;
const rel = (p: string) => p.replace(/\\/g, "/");
/** pivot -> grip offsets (m): where the hand holds a real prop */
const GRIP: Record<string, V3> = { sixpack: [0, 0.2, 0], toy_truck: [0, 0.09, 0] };

/** shots whose camera moves faster than the renderer's cheap warp mode allows (5 px a frame): rendered N times slower
 *  (frame f -> Nf .. Nf+N-1), and assemble.py keeps every Nth frame. The shot must start at film frame 0. */
export const SLOW: Record<string, number> = { "01_01": 4 };
const slowed = <T,>(v: T, n: number): T => (Array.isArray(v) ? v.map((x) => slowed(x, n)) : v && typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, k === "f" ? (x as number) * n : slowed(x, n)])) : v) as T;

const job = (sh: Shot, fs_: number[], root: string, draft: boolean, cards: string[]) => {
  const d = sceneOf(sh.scene), cs = camsOf(sh), f0 = fs_[0], f1 = fs_[fs_.length - 1];
  const locked = cs.a === cs.b;
  const camKeys: object[] = [];
  const lerp = (a: V3, b: V3, t: number) => a.map((x, i) => x + (b[i] - x) * t) as V3;
  if (locked) camKeys.push({ f: f0, p: R3(cs.a.p), look: R3(cs.a.look), fov: R(cs.a.fov, 3) });
  else { // a slow move at an even screen speed (geometric zoom), softly started and stopped
    const n = sh.b - 1 - sh.a, hold = sh.id === "01_01" ? 14 : 0, ramp = Math.min(20, n / 5), drop = sh.spec.t === "K" && !!sh.spec.to?.p, tail = drop ? 24 : 0; // drop = the camera itself travels and comes to rest
    const ease = (x: number) => { const T = n - hold - tail, v = 1 / (T - ramp); if (x <= 0) return 0; if (x < ramp) return (v * x * x) / (2 * ramp); if (x < T - ramp) return v * (x - ramp / 2); const q = Math.max(0, T - x); return 1 - (v * q * q) / (2 * ramp); };
    const ta = Math.tan((cs.a.fov * Math.PI) / 360), tb = Math.tan((cs.b.fov * Math.PI) / 360), k = drop ? Math.hypot(...cs.b.p.map((x, i) => x - cs.b.look[i])) / Math.hypot(...cs.a.p.map((x, i) => x - cs.a.look[i])) : tb / ta;
    for (let f = f0; ; f = Math.min(f1, f + 4)) {
      const e = ease(f - sh.a - hold), z = Math.pow(k, e), g = Math.abs(k - 1) > 0.02 ? (1 - z) / (1 - k) : e; // look point follows the zoom so the target stays put
      camKeys.push({ f, p: R3(lerp(cs.a.p, cs.b.p, g)), look: R3(lerp(cs.a.look, cs.b.look, g)), fov: drop ? cs.a.fov : R((Math.atan(ta * z) * 360) / Math.PI, 4), ease: "linear" });
      if (f === f1) break;
    }
  }
  // set state: one key per change
  const props: Record<string, Record<string, unknown>[]> = {}, lights: Record<string, { f: number; on: number }[]> = {};
  let day = 1, prev = "";
  const stMid = stageAt(d, Math.floor((sh.a + sh.b) / 2)), figsMid = cardsAt(sh, Math.floor((sh.a + sh.b) / 2));
  for (const f of fs_) {
    const st = stageAt(d, f), sig = JSON.stringify([st.props, st.lights, st.day]);
    if (sig === prev) continue;
    prev = sig; day = st.day;
    for (const [n, s] of Object.entries(st.props)) {
      if (!M[sh.set].dyns[n]) throw new Error(`${sh.id}: no dyn ${n}`);
      const k: Record<string, unknown> = { f };
      if (s.hidden !== undefined) k.hidden = s.hidden;
      if (s.rot !== undefined) k.rot = s.rot;
      if (s.lift !== undefined) k.lift = s.lift;
      if (s.yaw !== undefined) k.yaw = s.yaw;
      if (s.p) k.p = R3(s.p);
      const h = stMid.props[n]?.hand;
      if (h) { const c = figsMid.find((x) => x.who === h[0] && !x.reflect); if (c) { const w = handWorld(c, h[1], cs.a.p), g = GRIP[n] ?? [0, 0, 0]; k.p = R3([w[0] - g[0], w[1] - g[1], w[2] - g[2]]); } else k.hidden = true; }
      const a = (props[n] ??= []), l = a[a.length - 1];
      if (l && JSON.stringify({ ...l, f: 0 }) === JSON.stringify({ ...k, f: 0 })) continue;
      if (l && ("rot" in k || "lift" in k || "p" in k) && f - 1 > (l.f as number)) a.push({ ...l, f: f - 1 }); // hold, then change at once
      a.push(k);
    }
    for (const [n, v] of Object.entries(st.lights)) { const a = (lights[n] ??= []); if (!a.length || a[a.length - 1].on !== v) a.push({ f, on: v }); }
  }
  if (sh.id === "18_02" && !draft) lights.sign_glow = [[0, 0], [4, 1], [7, 0], [13, 1], [15, 0.25], [19, 1]].map(([o, on]) => ({ f: sh.a + o, on })); // the sign flickers on
  if (d.n === 18 && sh.spec.t === "I") { // the toy truck really rolls in on its new wheel (one real render per frame: ~24)
    const [x, y, z] = props.toy_truck[0].p as V3;
    props.toy_truck = [{ f: f0, hidden: false, yaw: 90, p: [x, y, z] }].concat(draft ? [] : [{ f: f0 + 5, hidden: false, yaw: 90, p: [x, y, z] }, { f: f0 + 29, hidden: false, yaw: 90, p: [x + 0.42, y, z] }]);
  }
  // cards
  const list = new Map<string, { c: CardOut; keys: Record<string, unknown>[] }>(), b = basis(cs.b), ba = basis(cs.a);
  for (const f of fs_) for (const c of cardsAt(sh, f)) {
    const file = rel(path.join(root, "cards", sh.id, c.key, `${String(f).padStart(5, "0")}.png`));
    const zs = [ba, b].map((q) => c.heightM / (2 * q.t * Math.max(0.4, project(q, [c.p[0], c.p[1] + 0.5 * c.heightM, c.p[2]])[2])));
    const px = Math.min(2600, Math.max(360, Math.ceil((Math.max(...zs) * 1080 * 1.12 * 1000) / 950 / 40) * 40));
    const n = draft ? 1 : SLOW[sh.id] ?? 1;
    for (let k = n * f; k < n * f + n; k++) cards.push(JSON.stringify({ file: n > 1 ? file.replace(/\d+\.png$/, `${String(k).padStart(5, "0")}.png`) : file, px, state: { ...c.state, idle: R(c.state.idle!, 5), phase: R(c.state.phase, 3) }, held: c.held ?? null }));
    const e = list.get(c.key) ?? { c, keys: [] };
    const k: Record<string, unknown> = { f, p: R3(c.p), heightM: c.heightM, alpha: c.reflect?.alpha ?? 1 };
    if (c.lie) k.lie = Math.hypot(cs.a.p[0] - cs.a.look[0], cs.a.p[2] - cs.a.look[2]) < 1e-3 ? { yaw: 180, tilt: 0 } : { head: "right", tilt: 25 }; // seen from straight above: flat on the floor, head up in the picture
    const l = e.keys[e.keys.length - 1];
    if (!l || JSON.stringify({ ...l, f: 0 }) !== JSON.stringify({ ...k, f: 0 })) { if (l && f - 1 > (l.f as number)) e.keys.push({ ...l, f: f - 1 }); e.keys.push(k); }
    list.set(c.key, e);
  }
  const fst = fstopOf(cs.a);
  const out = {
    id: sh.id, set: sh.set, rig: sh.rig, frames: [f0, f1], out: rel(path.join(root, "frames", sh.id, "%05d.png")),
    camera: { keys: camKeys, ease: "linear", ...(fst ? { dof: { focus: R(cs.a.focus, 3), fstop: R(fst, 2) } } : {}) },
    lights, props, ...(sh.set === "home" ? { calendar_day: day } : {}),
    cards: [...list.values()].flatMap(({ c, keys }) => {
      const flat = keys.some((k) => (k.lie as { tilt?: number })?.tilt === 0); // seen from above: his own outline as a shadow on the floor, away from the bulb
      return flat ? [{ c, keys: keys.map((k) => ({ ...k, p: [R((k.p as V3)[0] - 0.06), (k.p as V3)[1], R((k.p as V3)[2] + 0.035)], alpha: 0.5 })), dark: true }, { c, keys: keys.map((k) => ({ ...k, lift: 0.01 })), dark: false }] : [{ c, keys, dark: false }];
    }).map(({ c, keys, dark }) => ({
      who: c.who, seq: rel(path.join(root, "cards", sh.id, c.key, "%05d.png")), keys,
      ...(c.reflect ? { shadow: 0, in_mirror: !!c.reflect.mirror } : {}), ...(dark ? { shadow: 0, tint: [0, 0, 0] } : {}),
      ...(sh.set === "diner" && (c.who === "ben" || c.who === "jen") ? { over: [197.86, 0, 0.66, 199.84, 1.16, 2.1] } : {}), // the family booth: its bench and table never cut them
    })),
    ...(draft ? { quality: { samples: 8, moving_samples: 8 } } : {}),
  };
  const n = draft ? 1 : SLOW[sh.id] ?? 1;
  return n === 1 ? out : { ...slowed(out, n), frames: [f0 * n, f1 * n + n - 1] };
};

if (mode === "check") {
  const L = SHOTS.map((s) => (s.b - s.a) / 30).sort((a, b) => a - b), q = (p: number) => L[Math.floor(L.length * p)].toFixed(2), kinds: Record<string, number> = {};
  for (const s of SHOTS) { const k = s.spec.t === "S" || s.spec.t === "G" ? `${s.spec.t}-${s.spec.size}` : s.spec.t; kinds[k] = (kinds[k] ?? 0) + 1; }
  console.log(`${SHOTS.length} shots, ${(SHOTS.length / (TOTAL / 1800)).toFixed(1)}/min, median ${q(0.5)} s, p10 ${q(0.1)}, p90 ${q(0.9)}, max ${L[L.length - 1].toFixed(2)}, frames ${TOTAL}`, JSON.stringify(kinds));
  let e = 0; for (const s of SHOTS) { if (s.a !== e) console.log(`GAP before ${s.id}`); e = s.b; }
  if (e !== TOTAL) console.log("END", e, TOTAL);
  for (const s of SHOTS) {
    const c = camsOf(s), len = (s.b - s.a) / 30;
    if (len < 1) console.log(`${s.id} only ${len.toFixed(2)} s`);
    if (c.score >= 4) console.log(`${s.id} ${s.spec.t} ${"who" in s.spec ? s.spec.who : ""} score ${c.score.toFixed(1)}: ${c.why.join("; ")}`);
  }
} else {
  fs.mkdirSync(path.join(dir, "jobs"), { recursive: true });
  const cards: string[] = []; let n = 0;
  for (const sh of SHOTS) {
    if (ids && !ids.has(sh.id)) continue;
    const mid = sh.id === "01_01" ? sh.a + 16 : Math.floor((sh.a + sh.b) / 2);
    const frames = mode === "draft" ? [mid] : Array.from({ length: sh.b - sh.a }, (_, i) => sh.a + i);
    fs.writeFileSync(path.join(dir, "jobs", `${sh.id}.json`), JSON.stringify(job(sh, frames, dir, mode === "draft", cards), null, 1)); n++;
  }
  fs.writeFileSync(path.join(dir, "cards.jsonl"), cards.join("\n") + "\n");
  if (mode === "final" && !ids) fs.writeFileSync(path.join(dir, "shots.json"), JSON.stringify(SHOTS.map((x) => ({ id: x.id, a: x.a, b: x.b, slow: SLOW[x.id] ?? 1, scene: x.scene, figs: showsFigs(x.spec), spec: x.spec })), null, 1));
  console.log(`${n} jobs, ${cards.length} character images`);
}
