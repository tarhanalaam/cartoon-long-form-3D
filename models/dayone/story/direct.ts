// Direction: turns a scene's staging (who stands where, expressions, poses, moves, props) and its shot list (one cut
// per cue, built from the shot types in shots.ts) into the state of any frame. Pure: frameState(f) depends on f only,
// so the Remotion render and the stills see the same picture.
//
// Cues: "3_6" = 2 frames before line 3_6's first word (cuts and reactions land 0-3 f early, SKILL.md);
// ["3_6", 0.8] = 0.8 s after that line starts; ["end", "3_6"] = when the line ends; a number = seconds from the
// scene's start.
//
// Faces follow the voice (series rule "emotion readable on every face"): while a character's line plays, the audio
// tag in front of each word picks their expression (TAG_EXPR), switching mid-line where the script's tag changes; it
// stays until their next tag or an explicit change. An explicit `expr` with `hold: true` wins over later tags until
// the next explicit change. Listeners get explicit reactions in the scene file.
import { FPS } from "../../frame";
import { fr, line, lineF, sceneWin, talking, fadeAt, endDimAt, TOTAL, END_CARD, WORDS, LINES, type Who } from "./timeline";
import { mark, roomAt, roomOf, MARKS, type V3, type SetName } from "./marks";
import { single, group, wide, insert, frame, mirror, ecuShock, creep, type ShotCam, type Size, type Fig } from "./shots";
import { hitBox, hitFig, insideBox, surfaceAt, seatDepth } from "./occlude";
import { CHARS, type Expr, type Pose, type Marks } from "./cards";
import overlays from "../../../series/dayone/ep1/overlays.json";

export type { Expr, Pose };
export type View = "front" | "back" | "side";
export type StoryMarks = Marks;
export type Rig = "night" | "morning" | "day" | "sunset" | "diner";

/** heights (m) from cast's CHARS; only Rosie is drawn with a child's head ratio */
export const HEIGHT = Object.fromEntries(
  (Object.keys(CHARS) as Who[]).map((w) => [w, { h: CHARS[w].heightM, kid: w === "rosie" }]),
) as Record<Who, { h: number; kid: boolean }>;

// ---------------- the voice -> face table ----------------
/** audio tag -> expression; tags absent here (whispers, quietly, loudly) keep the face they find */
export const TAG_EXPR: Record<string, Expr> = {
  groggy: "tired", confused: "worried", uneasy: "worried", frightened: "scared", startled: "shock", "trembling voice": "scared",
  bitterly: "suspicious", bitter: "angry", stunned: "shock", "shaky breath": "pained", shocked: "shock", horrified: "shock",
  carefully: "scared", "voice breaking": "tearful", ashamed: "ashamed", devastated: "tearful", grim: "sad", disgusted: "angry",
  tense: "worried", sighs: "tired", exhausted: "tired", weary: "tired", sleepy: "tired", hopeful: "soft", sadly: "sad",
  guilty: "ashamed", softly: "soft", nervous: "worried", determined: "determined", anxious: "worried", tearful: "tearful",
  scared: "scared", suspicious: "suspicious", worried: "worried", resolute: "determined", calm: "soft", surprised: "shock",
  alarmed: "shock", skeptical: "suspicious", excited: "happy", warmly: "smile", proud: "happy", touched: "soft",
  politely: "smile", polite: "smile", relieved: "relieved", disbelieving: "shock", stressed: "worried", anguished: "tearful",
  gently: "soft", firmly: "determined", cold: "angry", sincerely: "ashamed", overwhelmed: "shock", pained: "pained",
  curious: "smile", amused: "smile", amazed: "happy", moved: "tearful", wistful: "sad", casually: "smile", sharp: "angry",
  cheerful: "happy", annoyed: "angry", dry: "suspicious", scoffing: "suspicious", focused: "determined",
  concentrating: "determined", satisfied: "smile", grudging: "suspicious", softening: "soft", delighted: "happy",
  wary: "worried", conflicted: "worried", happy: "happy", strained: "pained", teasing: "smile", tempted: "pained",
  angry: "angry", pushy: "smile", laughs: "happy", mocking: "smile", guarded: "suspicious", shaken: "shock",
  panicked: "scared", tired: "tired", terrified: "scared", steady: "determined", desperate: "scared", emotional: "tearful",
  chuckles: "smile", elated: "happy", puzzled: "worried", giggles: "happy", squealing: "happy", awed: "happy",
  hesitant: "soft", sober: "sad", tender: "soft",
};
/** per line: the tag events [(frame, expr)] of its speaker (a tag applies from the word after it) */
const TAG_EVENTS = new Map<number, { who: Who; f: number; expr: Expr; line: string }[]>();
{
  const wordsOf = new Map<string, { start: number }[]>();
  for (const w of WORDS) { const a = wordsOf.get(w.line) ?? []; a[w.i] = w; wordsOf.set(w.line, a); }
  for (const l of LINES) {
    const ws = wordsOf.get(l.id) ?? [];
    const evs = TAG_EVENTS.get(l.scene) ?? [];
    let wi = 0;
    for (const part of l.tagged.split(/(\[[^\]]*\])/)) {
      const m = /^\[([^\]]*)\]$/.exec(part);
      if (m) {
        const ex = TAG_EXPR[m[1].trim().toLowerCase()];
        const w = ws[Math.min(wi, ws.length - 1)];
        if (ex && w) evs.push({ who: l.speaker, f: wi === 0 ? fr(l.start) - 2 : fr(w.start) - 1, expr: ex, line: l.id });
      } else wi += part.split(/\s+/).filter(Boolean).length;
    }
    TAG_EVENTS.set(l.scene, evs);
  }
  for (const evs of TAG_EVENTS.values()) evs.sort((a, b) => a.f - b.f);
}

// ---------------- the scene language ----------------
export type Actor = {
  at: string; off?: V3; expr?: Expr; hold?: boolean; pose?: Pose; view?: View; mirror?: boolean; look?: -1 | 0 | 1; hide?: boolean;
  marks?: StoryMarks;
};
export type Change = Partial<Omit<Actor, "at">> & { at?: string; walk?: number /* seconds to walk to `at` (0 = jump) */ };
/** a prop: at = world position or mark name; hand = held; open = 0..1 of the dyn's open value (world DYNS) */
export type PropState = { at?: V3 | string; hand?: [Who, "L" | "R"]; open?: number; hide?: boolean };
/** world state the set shows: the fridge calendar page (0 = none, 1..3) and the HALE AUTO sign's glow */
export type Fx = { calendar?: number; sign?: boolean };
export type Cue = string | number | [string, number] | ["end", string];
export type ShotSpec =
  | { t: "W"; room: string; cam?: string; target?: V3; fov?: number; push?: number }
  | ({ t: "S"; who: Who; size?: Size; third?: -1 | 0 | 1; fov?: number; push?: number } & Aim)
  | ({ t: "G"; who: Who[]; size?: Size; fov?: number; pad?: number } & Aim)
  | { t: "I"; at: string | V3; angle?: "top" | "34" | "side"; size?: number; az?: number }
  | { t: "C"; cam: string; push?: number; lift?: number } // lift: brightness multiplier for a dark insert cam (CSS filter in Episode.tsx); a world cam mark as it is (world's insert cameras: cam_hole, cam_toy...)
  | { t: "M"; who: Who; glass: string | V3 }
  | { t: "F"; at: string; V?: number; h0?: number; az?: number }
  | { t: "E"; who: Who }
  | { t: "X" }; // no cut: the entry's changes play inside the running shot (trimming a cut keeps its acting)
/** where a single / group camera comes from: by default from the side of the room's main camera mark
 *  (`<room>.cam`); `from` names another cam mark of that room ("cam_rev", "cam_door"...), `room` overrides the room
 *  (for someone standing outside it), `face` uses the mark's own facing instead, `az` turns further (deg), `free`
 *  lets the camera leave the room box (shooting through a doorway). */
export type Aim = { from?: string; room?: string; face?: boolean; az?: number; free?: boolean };
export type Changes = Partial<Record<Who, Change>> & { props?: Record<string, PropState>; lights?: Record<string, number>; fx?: Fx };
export type ShotEntry = [Cue, ShotSpec, Changes?];
export type SceneDef = {
  n: number; set: SetName; rig: Rig;
  cast: Partial<Record<Who, Actor>>; props?: Record<string, PropState>;
  shots: ShotEntry[]; beats?: [Cue, Changes][];
  /** practicals switched on (light name -> 0..1) for this scene; the rig's defaults otherwise */
  lights?: Record<string, number>;
  fx?: Fx;
};

// shorthand used by the scene files
export const W = (room: string, o: Partial<Extract<ShotSpec, { t: "W" }>> = {}): ShotSpec => ({ t: "W", room, ...o });
export const S = (who: Who, size: Size = "MCU", o: Partial<Extract<ShotSpec, { t: "S" }>> = {}): ShotSpec => ({ t: "S", who, size, ...o });
export const G = (who: Who[], size: Size = "MS", o: Partial<Extract<ShotSpec, { t: "G" }>> = {}): ShotSpec => ({ t: "G", who, size, ...o });
export const I = (at: string | V3, angle: "top" | "34" | "side" = "34", o: Partial<Extract<ShotSpec, { t: "I" }>> = {}): ShotSpec => ({ t: "I", at, angle, ...o });
export const C = (cam: string, o: { push?: number; lift?: number } = {}): ShotSpec => ({ t: "C", cam, ...o });
export const M = (who: Who, glass: string | V3): ShotSpec => ({ t: "M", who, glass });
export const F = (at: string, o: Partial<Extract<ShotSpec, { t: "F" }>> = {}): ShotSpec => ({ t: "F", at, ...o });
export const E = (who: Who): ShotSpec => ({ t: "E", who });
/** no cut here: keep the running shot, apply this entry's changes at its cue */
export const X = (): ShotSpec => ({ t: "X" });

// ---------------- registry ----------------
const SCENE_DEFS = new Map<number, SceneDef>();
export const defineScenes = (defs: SceneDef[]) => { for (const d of defs) SCENE_DEFS.set(d.n, d); build(); };
export const sceneDef = (n: number) => SCENE_DEFS.get(n);

const cueF = (n: number, c: Cue): number => {
  if (typeof c === "number") return fr(sceneWin(n).start + c);
  if (typeof c === "string") return lineF(c);
  if (c[0] === "end") return fr(line(c[1] as string).end);
  return fr(line(c[0]).start + (c[1] as number)) - 2;
};

/** a shot of the episode: frames [a, b) */
export type Shot = { id: number; a: number; b: number; scene: number; set: SetName; rig: Rig; spec: ShotSpec; idx: number };
export let SHOTS: Shot[] = [];
type Timed = { f: number; ch: Changes; order: number };
const TIMED = new Map<number, Timed[]>();

function build() {
  SHOTS = [];
  TIMED.clear();
  const ns = [...SCENE_DEFS.keys()].sort((a, b) => a - b);
  for (const n of ns) {
    const d = SCENE_DEFS.get(n)!, win = sceneWin(n), a0 = fr(win.start), b0 = fr(win.end);
    const cuts = d.shots.map((e, i) => ({ f: Math.max(a0, cueF(n, e[0])), e, i })).sort((x, y) => x.f - y.f || x.i - y.i);
    const real = cuts.filter((c) => c.e[1].t !== "X");
    if (real.length && real[0].f > a0 && cuts[0].e[1].t === "X") throw new Error(`scene ${n}: starts on X() (no shot to keep)`);
    real.forEach((c, k) => {
      const b = k + 1 < real.length ? real[k + 1].f : b0;
      if (b > c.f) SHOTS.push({ id: SHOTS.length + 1, a: c.f, b, scene: n, set: d.set, rig: d.rig, spec: c.e[1], idx: c.i });
    });
    const timed: Timed[] = [];
    let o = 0;
    for (const c of cuts) if (c.e[2]) timed.push({ f: c.f, ch: c.e[2], order: o++ });
    for (const [cue, ch] of d.beats ?? []) timed.push({ f: cueF(n, cue), ch, order: o++ });
    timed.sort((x, y) => x.f - y.f || x.order - y.order);
    TIMED.set(n, timed);
  }
  // the end card holds the last scene's last shot (its frames are the dimmed last frame)
  const last = SHOTS[SHOTS.length - 1];
  if (last && last.b < TOTAL) last.b = TOTAL;
}
export const shotAt = (f: number) => {
  let lo = 0, hi = SHOTS.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (SHOTS[m].a <= f) lo = m; else hi = m - 1; }
  return SHOTS[lo];
};

// ---------------- per-frame state ----------------
export type FigState = {
  who: Who; p: V3; yaw: number; hide: boolean; h: number;
  expr: Expr; pose: Pose; view: View; mirror: boolean; mouth: 0 | 1 | 2; blink: number; look: -1 | 0 | 1;
  headTilt: number; arm: number; phase: number; marks: StoryMarks; seated: boolean;
};
export type PropOut = { p?: V3; hand?: [Who, "L" | "R"]; open: number; hide: boolean };
export type FrameState = {
  f: number; shot: Shot; scene: number; set: SetName; rig: Rig; cam: ShotCam;
  figs: FigState[]; props: Record<string, PropOut>; lights: Record<string, number>; fx: Required<Fx>;
  fade: number; endDim: number; dim: number; blur: number; endCard: boolean;
};

const hash = (i: number, s = 0) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
const WHO_I: Record<Who, number> = { ben: 1, jen: 2, rosie: 3, ray: 4, gloria: 5, extra_a: 6, extra_b: 7, extra_c: 8 };
/** eyelid 0..1: a 4-frame blink (half, shut, shut, half) every 0.5-2.3 s, phase per character */
const BLINKS = new Map<Who, number[]>();
const blinkAt = (who: Who, f: number) => {
  let starts = BLINKS.get(who);
  if (!starts) {
    starts = [];
    let s = Math.round(-40 * hash(WHO_I[who], 9)), n = 0;
    while (s < TOTAL + 60) { starts.push(s); s += Math.round((0.5 + 1.8 * hash(WHO_I[who] * 31 + n, 3)) * FPS); n++; }
    BLINKS.set(who, starts);
  }
  let lo = 0, hi = starts.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (starts[m] <= f) lo = m; else hi = m - 1; }
  const k = f - starts[lo];
  return k >= 0 && k < 4 ? [0.5, 1, 1, 0.5][k] : 0;
};
/** lip flap while the character's spoken words play: open / mid / shut, changing every 2-3 frames */
const mouthAt = (who: Who, f: number): 0 | 1 | 2 => {
  if (!talking(who, f)) return 0;
  const seq: (0 | 1 | 2)[] = [2, 1, 0, 2, 2, 1, 0, 1];
  return seq[Math.floor(f / 2.5 + WHO_I[who]) % seq.length];
};
/** the acting arm: snaps up in ~7 f at the start of each spoken line, drops after it ends */
const SPOKEN_LINES = LINES.filter((l) => l.kind !== "thought");
const armAt = (who: Who, f: number) => {
  const t = f / FPS;
  let best = 0;
  for (const l of SPOKEN_LINES) {
    if (l.speaker !== who) continue;
    const a = l.start - 2 / FPS;
    if (t < a || t > l.end + 0.5) continue;
    best = Math.max(best, Math.min(1, (t - a) * FPS / 7) * (t > l.end ? 1 - (t - l.end) / 0.5 : 1));
  }
  return Math.round(best * 4) / 4;
};

/** a mark's position plus an offset in the mark's own frame: off = [to the camera's right when the camera faces the
 *  figure, up, toward that camera]. Sitting marks stand the card on the floor just in front of the seat. */
export const markP = (set: SetName, name: string, off?: V3): V3 => {
  const m = mark(set, name), y = m.yaw * Math.PI / 180;
  const fwd: V3 = [Math.sin(y), 0, Math.cos(y)], rt: V3 = [fwd[2], 0, -fwd[0]];
  const o = off ?? [0, 0, 0];
  const sitF = m.kind === "sit" ? Math.max(0.12, seatDepth(set, m.p, fwd[0], fwd[2]) + 0.04) : 0; // at the seat's front edge
  const base: V3 = m.kind === "sit" ? [m.p[0], Math.max(0, m.p[1] - 0.45), m.p[2]] : [...m.p];
  return [base[0] + rt[0] * o[0] + fwd[0] * (o[2] + sitF), base[1] + o[1], base[2] + rt[2] * o[0] + fwd[2] * (o[2] + sitF)];
};
/** world's prop rest positions (marks.json `spots`: the dyn pivots) */
const REST = new Map<string, V3>();
for (const set of Object.values(MARKS)) for (const [n, sp] of Object.entries(set.spots ?? {})) REST.set(n, sp.p);
export const restOf = (name: string): V3 | undefined => REST.get(name);

type Live = Actor & { p: V3; yaw: number; from?: V3; t0?: number; t1?: number; seated?: boolean; exprF: number };

/** cast and props of scene n at frame f */
const stageAt = (d: SceneDef, f: number) => {
  const cast = new Map<Who, Live>();
  for (const [who, a] of Object.entries(d.cast) as [Who, Actor][]) {
    const m = mark(d.set, a.at);
    cast.set(who, { ...a, p: markP(d.set, a.at, a.off), yaw: m.yaw, exprF: -1 });
  }
  const props: Record<string, PropState> = { ...(d.props ?? {}) };
  const lights: Record<string, number> = { ...(d.lights ?? {}) };
  const fx: Fx = { calendar: 0, sign: false, ...(d.fx ?? {}) };
  for (const t of TIMED.get(d.n) ?? []) {
    if (t.f > f) break;
    for (const [k, v] of Object.entries(t.ch)) {
      if (k === "props") { for (const [pn, ps] of Object.entries(v as Record<string, PropState>)) props[pn] = { ...props[pn], ...ps }; continue; }
      if (k === "lights") { Object.assign(lights, v); continue; }
      if (k === "fx") { Object.assign(fx, v); continue; }
      const who = k as Who, ch = v as Change;
      const cur = cast.get(who) ?? ({ at: ch.at ?? Object.keys(MARKS[d.set].marks)[0], p: [0, 0, 0], yaw: 0, hide: true, exprF: -1 } as Live);
      const next: Live = { ...cur, ...ch } as Live;
      if (ch.expr) { next.exprF = t.f; next.hold = !!ch.hold; }
      if (ch.at) {
        const m = mark(d.set, ch.at), to = markP(d.set, ch.at, ch.off);
        if (ch.walk && ch.walk > 0 && !cur.hide) { next.from = [...cur.p]; next.t0 = t.f; next.t1 = t.f + fr(ch.walk); }
        else { next.from = undefined; }
        next.p = to; next.yaw = m.yaw;
      }
      cast.set(who, next);
    }
  }
  // the voice drives the face: the latest tag of the character's own lines, unless an explicit expression came later
  // or holds
  for (const [who, l] of cast) {
    let ev: Expr | undefined, evF = -1;
    for (const e of TAG_EVENTS.get(d.n) ?? []) { if (e.f > f) break; if (e.who === who) { ev = e.expr; evF = e.f; } }
    if (ev && evF >= l.exprF && !(l.hold && l.exprF >= 0)) l.expr = ev;
  }
  // a figure on a sit mark is drawn seated (CardState.seated) and keeps its acting pose; pose "sit" = seated and
  // resting. A lie mark always lies.
  for (const [who, l] of cast) {
    const kind = mark(d.set, l.at).kind;
    l.seated = kind === "sit";
    if (kind === "lie") l.pose = "lie";
    if (l.seated) {
      // cartoon heads at a real-height table: lift the seated card (a booster cushion) until the chin clears the top
      const m = mark(d.set, l.at), y = (m.yaw * Math.PI) / 180, fx2 = Math.sin(y), fz = Math.cos(y);
      let top: number | null = null;
      for (const k of [0.2, 0.35, 0.5]) { const t = surfaceAt(d.set, l.p[0] + fx2 * k, l.p[2] + fz * k); if (t !== null) top = Math.max(top ?? 0, t); }
      if (top !== null) {
        const h = HEIGHT[who].h, kid = HEIGHT[who].kid;
        const chin = m.p[1] - 0.45 + h * SIT_K - h / (kid ? 2.85 : 3.2);
        const lift = Math.max(0, top + 0.06 - Math.max(0, chin));
        if (lift > 0) l.p = [l.p[0], Math.max(0, m.p[1] - 0.45) + lift, l.p[2]];
      }
    }
  }
  return { cast, props, lights, fx };
};

/** sitting figures: the head sits ~26 % lower (the card's sit pose folds the legs) */
const SIT_K = 0.74;
const isSit = (l: Live) => l.pose === "sit" || l.pose === "lie" || !!l.seated;
/** a figure for the camera: where it stands once any walk of this shot lands (cameras are locked per shot) */
const figOf = (who: Who, l: Live): Fig => ({ p: l.p, h: HEIGHT[who].h * (l.pose === "lie" ? 0.3 : isSit(l) ? SIT_K : 1), yaw: l.yaw, kid: HEIGHT[who].kid });
const posAt = (l: Live, f: number): V3 => {
  if (!l.from || l.t0 === undefined || l.t1 === undefined || f >= l.t1) return l.p;
  const u = Math.max(0, (f - l.t0) / Math.max(1, l.t1 - l.t0)), e = u * u * (3 - 2 * u);
  return [l.from[0] + (l.p[0] - l.from[0]) * e, l.from[1] + (l.p[1] - l.from[1]) * e, l.from[2] + (l.p[2] - l.from[2]) * e];
};

const roomFor = (set: SetName, p: V3) => { const r = roomAt(set, p); return r ? roomOf(set, r) : undefined; };
/** camera azimuth (deg, direction from the subject toward the camera) for an Aim */
const aimAz = (d: SceneDef, a: Aim, p: V3, yaw: number, seated = false) => {
  if (a.face || (seated && !a.from && !a.room)) return yaw + (a.az ?? 0);
  const room = a.room ?? roomAt(d.set, p);
  const cmk = room ? MARKS[d.set].marks[`${room}.${a.from ?? "cam"}`] : undefined;
  if (!cmk) return yaw + (a.az ?? 0);
  return (Math.atan2(cmk.p[0] - p[0], cmk.p[2] - p[2]) * 180) / Math.PI + (a.az ?? 0);
};

/** camera swing (deg) that keeps the subjects' heads in clear view of walls, furniture and the other figures:
 *  the first of SWING whose camera sees every subject head; 0 if none does (reported by story_check). Per shot. */
const SWING = [0, 15, -15, 30, -30, 45, -45, 60, -60, 80, -80, 105, -105, 135, -135];
const swingMemo = new Map<number, number>();
const insMemo = new Map<number, { az: number; angle: "top" | "34" | "side" }>();
export const BLOCKED = new Map<number, string>();
const headPts = (fg: Fig): V3[] => {
  const hh = fg.h / (fg.kid ? 2.85 : 3.2);
  const pts: V3[] = [[fg.p[0], fg.p[1] + fg.h - 0.5 * hh, fg.p[2]], [fg.p[0], fg.p[1] + fg.h - 0.2 * hh, fg.p[2]]];
  if (fg.h > 1.3 || !fg.kid) pts.push([fg.p[0], fg.p[1] + fg.h - 1.5 * hh, fg.p[2]]); // upper chest (MCU bottom)
  return pts;
};
/** another figure much nearer the lens than the subjects and inside the frame: a big blurry head over the shot */
const foreground = (c: ShotCam, o: Fig, subs: Fig[]) => {
  const hh = o.h / (o.kid ? 2.85 : 3.2), head: V3 = [o.p[0], o.p[1] + o.h - 0.5 * hh, o.p[2]];
  const v = [head[0] - c.pos[0], head[1] - c.pos[1], head[2] - c.pos[2]], dist = Math.hypot(v[0], v[1], v[2]);
  const ds = Math.min(...subs.map((f) => Math.hypot(f.p[0] - c.pos[0], f.p[2] - c.pos[2])));
  if (dist > 0.75 * ds) return false;
  const lk = [c.look[0] - c.pos[0], c.look[1] - c.pos[1], c.look[2] - c.pos[2]], ll = Math.hypot(lk[0], lk[1], lk[2]);
  const ang = Math.acos(Math.max(-1, Math.min(1, (v[0] * lk[0] + v[1] * lk[1] + v[2] * lk[2]) / (dist * ll))));
  const half = Math.atan(Math.tan((c.fov / 2) * Math.PI / 180) * 16 / 9);
  return ang < half + Math.atan(0.55 * hh / dist); // any part of the head inside the frame
};
const swingOf = (d: SceneDef, shot: Shot, cast: Map<Who, Live>, subj: Who[], mk: (da: number) => ShotCam, free?: boolean) => {
  const m = swingMemo.get(shot.id);
  if (m !== undefined) return m;
  const subs = subj.map((w) => figOf(w, cast.get(w)!));
  const others = [...cast.entries()].filter(([w, l]) => !subj.includes(w) && !l.hide).map(([w, l]) => figOf(w, l));
  let pick = 0, why = "";
  for (const da of SWING) {
    const c = mk(da);
    let bad = !free && roomAt(d.set, c.pos) === null ? "outside" : "";
    bad ||= insideBox(d.set, c.pos) ? "inside" : "";
    for (const fg of subs) for (const t of headPts(fg)) {
      bad ||= hitBox(d.set, c.pos, t) ?? "";
      if (!bad && others.some((o) => hitFig(c.pos, t, o.p, o.h, 0.55 * o.h / (o.kid ? 2.85 : 3.2)))) bad = "figure";
    }
    if (!bad && others.some((o) => foreground(c, o, subs))) bad = "foreground";
    if (!bad) { pick = da; why = ""; break; }
    if (da === 0) why = bad;
  }
  if (why) BLOCKED.set(shot.id, why);
  swingMemo.set(shot.id, pick);
  return pick;
};

const propPos = (d: SceneDef, n: string, ps: PropState | undefined): V3 | undefined =>
  ps && Array.isArray(ps.at) ? ps.at : ps && typeof ps.at === "string" ? markP(d.set, ps.at) : restOf(n);

const camOf = (d: SceneDef, shot: Shot, cast: Map<Who, Live>, props: Record<string, PropState>, f: number): ShotCam => {
  const s = shot.spec, k = f - shot.a;
  const fig = (w: Who) => { const l = cast.get(w); if (!l) throw new Error(`scene ${d.n}: ${w} is not on stage`); return figOf(w, l); };
  switch (s.t) {
    case "W": {
      const r = roomOf(d.set, s.room), cmk = MARKS[d.set].marks[`${s.room}.${s.cam ?? "cam"}`];
      const centre: V3 = s.target ?? cmk?.look ?? [(r[0] + r[2]) / 2, 1.0, (r[1] + r[3]) / 2];
      const p: V3 = cmk ? cmk.p : [(r[0] + r[2]) / 2, 1.55, r[3] - 0.3];
      const c = wide(p, centre, s.fov ?? cmk?.fov ?? 50);
      return s.push ? creep(c, Math.min(0.35, s.push * k)) : c;
    }
    case "C": {
      const cmk = mark(d.set, s.cam);
      const c = wide(cmk.p, cmk.look ?? [cmk.p[0], cmk.p[1], cmk.p[2] - 1], cmk.fov ?? 45);
      const out = { ...c, cInf: 4 };
      return s.push ? creep(out, Math.min(0.3, s.push * k)) : out;
    }
    case "S": {
      const fg = fig(s.who), az = aimAz(d, s, fg.p, fg.yaw, !!cast.get(s.who)!.seated);
      const room = s.free ? undefined : s.room ? roomOf(d.set, s.room) : roomFor(d.set, fg.p);
      const mk = (da: number) => single({ ...fg, yaw: az + da }, s.size, { third: s.third, fov: s.fov, room });
      const c = mk(swingOf(d, shot, cast, [s.who], mk, s.free));
      return s.push ? creep(c, Math.min(0.25, s.push * k)) : c;
    }
    case "G": {
      const fs = s.who.map(fig);
      const cx: V3 = [fs.reduce((a, f) => a + f.p[0], 0) / fs.length, 0, fs.reduce((a, f) => a + f.p[2], 0) / fs.length];
      const az = aimAz(d, s, cx, fs[0].yaw, s.who.every((w) => !!cast.get(w)!.seated));
      const room = s.free ? undefined : s.room ? roomOf(d.set, s.room) : roomFor(d.set, cx);
      const mk = (da: number) => group(fs, { size: s.size, az: az + da, fov: s.fov, pad: s.pad, room });
      return mk(swingOf(d, shot, cast, s.who, mk, s.free));
    }
    case "I": {
      let at: V3;
      if (Array.isArray(s.at)) at = s.at;
      else if (s.at.startsWith("prop:")) {
        const n = s.at.slice(5), base = propPos(d, n, props[n]);
        if (!base) throw new Error(`scene ${d.n}: no position for prop ${n}`);
        at = [base[0], base[1] + 0.05, base[2]];
      } else at = markP(d.set, s.at.replace(/^mark:/, ""));
      const m0 = insMemo.get(shot.id);
      if (m0) return insert(at, { angle: m0.angle, size: s.size, az: m0.az });
      const ang0 = s.angle ?? "34";
      const tries: { az: number; angle: "top" | "34" | "side" }[] = [];
      for (const angle of [ang0, ...(["34", "top", "side"] as const).filter((x) => x !== ang0)])
        for (const da of [0, 40, -40, 80, -80, 120, -120, 180]) tries.push({ az: (s.az ?? 0) + da, angle });
      let pick = tries[0];
      for (const t of tries) {
        const c = insert(at, { angle: t.angle, size: s.size, az: t.az });
        const figs = [...cast.entries()].filter(([, l]) => !l.hide).map(([w, l]) => figOf(w, l));
        const figBad = figs.some((o) => { const r = 0.55 * o.h / (o.kid ? 2.85 : 3.2); return hitFig(c.pos, at, o.p, o.h, r) || Math.hypot(c.pos[0] - o.p[0], c.pos[2] - o.p[2]) < r; });
        if (roomAt(d.set, c.pos) !== null && !insideBox(d.set, c.pos, 0.03) && !hitBox(d.set, c.pos, at, 0.01) && !figBad) { pick = t; break; }
        if (t === tries[tries.length - 1]) BLOCKED.set(shot.id, "insert");
      }
      insMemo.set(shot.id, pick);
      return insert(at, { angle: pick.angle, size: s.size, az: pick.az });
    }
    case "M": { const fg = fig(s.who), g = typeof s.glass === "string" ? markP(d.set, s.glass) : s.glass; return mirror(fg, g); }
    case "F": { const m = mark(d.set, s.at); return frame(m.p, m.yaw, s.V, { az: s.az, h0: s.h0, room: roomFor(d.set, m.p) }); }
    case "E": return ecuShock(fig(s.who), k / 10, { room: roomFor(d.set, fig(s.who).p) });
    case "X": throw new Error("X is never a shot");
  }
};

/** the phone overlays (overlays.json): the picture dims and blurs behind them */
type Ov = { kind: string; start: number; end?: number };
const OVS = (overlays as Ov[]).filter((o) => o.kind === "phone");
const overlayK = (f: number) => {
  const t = f / FPS;
  for (const o of OVS) {
    const e = o.end ?? o.start;
    if (t >= o.start - 0.2 && t < e + 0.2) return Math.min(1, (t - (o.start - 0.2)) / 0.2, (e + 0.2 - t) / 0.2);
  }
  return 0;
};

export const frameState = (fIn: number): FrameState => {
  const endCard = fIn >= END_CARD;
  const f = endCard ? END_CARD - 1 : fIn; // the end card holds the last frame
  const shot = shotAt(f), d = SCENE_DEFS.get(shot.scene)!;
  const { cast, props, lights, fx } = stageAt(d, f);
  const st0 = f === shot.a ? { cast, props } : stageAt(d, shot.a); // the camera sees the stage as the shot starts
  const cam = camOf(d, shot, st0.cast, st0.props, f);
  const figs: FigState[] = [];
  for (const [who, l] of cast) {
    const p = posAt(l, f), moving = !!(l.from && l.t1 !== undefined && f < l.t1);
    let view: View = l.view ?? "front", mirrorV = l.mirror ?? false, pose: Pose = l.pose ?? "stand", phase = 0;
    if (moving) {
      const dx = l.p[0] - l.from![0], dz = l.p[2] - l.from![2];
      const cx = cam.look[0] - cam.pos[0], cz = cam.look[2] - cam.pos[2], cl = Math.hypot(cx, cz) || 1, dl = Math.hypot(dx, dz) || 1;
      const along = Math.abs((dx * cx + dz * cz) / (cl * dl));
      view = along > 0.8 ? ((dx * cx + dz * cz) > 0 ? "back" : "front") : "side";
      mirrorV = (dx * cz - dz * cx) > 0; // walking toward screen left -> mirrored side view
      pose = "walk";
      const dist = Math.hypot(p[0] - l.from![0], p[2] - l.from![2]);
      phase = (dist / 1.1) % 1; // one stride cycle every 1.1 m
    } else if (l.marks?.shakyHands) {
      phase = (f * 0.37) % 1; // the tremor clock (cast: phase must change every frame while shakyHands is on)
    }
    const talk = talking(who, f);
    figs.push({
      who, p, yaw: l.yaw, hide: !!l.hide, h: HEIGHT[who].h, expr: l.expr ?? "neutral", pose, view, mirror: mirrorV,
      mouth: mouthAt(who, f), blink: blinkAt(who, f), look: l.look ?? 0,
      headTilt: talk ? Math.round(3 * Math.sin(f / 9 + WHO_I[who]) * 2) / 2 : 0, arm: armAt(who, f), phase, marks: l.marks ?? {},
      seated: !!l.seated && !moving,
    });
  }
  const pr: Record<string, PropOut> = {};
  for (const [n, s] of Object.entries(props)) {
    pr[n] = { open: s.open ?? 0, hide: !!s.hide, hand: s.hand, p: s.at === undefined ? undefined : typeof s.at === "string" ? markP(d.set, s.at) : s.at };
  }
  const ok = overlayK(fIn);
  return {
    f: fIn, shot, scene: shot.scene, set: d.set, rig: d.rig, cam, figs, props: pr, lights,
    fx: { calendar: fx.calendar ?? 0, sign: !!fx.sign },
    fade: fadeAt(f), endDim: endDimAt(fIn), dim: 0.5 * ok, blur: 7 * ok, endCard,
  };
};

/** shot list summary for checks (id, scene, start s, length s, spec) */
export const shotTable = () => SHOTS.map((s) => ({ id: s.id, scene: s.scene, t: +(s.a / FPS).toFixed(2), len: +((s.b - s.a) / FPS).toFixed(2), spec: s.spec }));
