// Direction of the re-shoot: staging + shot list (scenes.ts) -> the state of any frame. Pure: depends on f only.
// Cues: "3_6" = 2 f before line 3_6's first word; ["3_6", 0.8] = 0.8 s into it; ["end", "3_6"]; ["word", "1_2", "fist"]
// = 2 f before that word; a number = seconds from the scene's start.
// Faces follow the voice: the audio tag in front of each word sets its speaker's expression (TAG_EXPR); an explicit
// `expr` with `hold` wins until the next explicit change. Listeners get explicit reactions in scenes.ts.
import { FPS } from "../../frame";
import { fr, line, lineF, sceneWin, talking, TOTAL, END_CARD, WORDS, LINES, type Who } from "../story/timeline";
import { CHARS, handAt, type CardState, type Expr, type Pose, type Marks } from "../cast";
import { M, mark, spot, add, mul, norm, sub, roomAt, tableNear, type V3, type SetName, type World } from "./space";
import { single, group, insert, judge, basis, headCut, buried, type Shot3, type Fig, type Size } from "./cams";

export type { Expr, Pose };
export type Rig = "night" | "morning" | "day" | "sunset" | "diner";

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
const TAGS = new Map<number, { who: Who; f: number; expr: Expr }[]>();
{
  const wordsOf = new Map<string, { start: number }[]>();
  for (const w of WORDS) { const a = wordsOf.get(w.line) ?? []; a[w.i] = w; wordsOf.set(w.line, a); }
  for (const l of LINES) {
    const ws = wordsOf.get(l.id) ?? [], evs = TAGS.get(l.scene) ?? [];
    let wi = 0;
    for (const part of l.tagged.split(/(\[[^\]]*\])/)) {
      const m = /^\[([^\]]*)\]$/.exec(part);
      if (m) {
        const ex = TAG_EXPR[m[1].trim().toLowerCase()], w = ws[Math.min(wi, ws.length - 1)];
        if (ex && w) evs.push({ who: l.speaker, f: wi === 0 ? fr(l.start) - 2 : fr(w.start) - 1, expr: ex });
      } else wi += part.split(/\s+/).filter(Boolean).length;
    }
    TAGS.set(l.scene, evs);
  }
  for (const e of TAGS.values()) e.sort((a, b) => a.f - b.f);
}

// ---------------- the scene language ----------------
/** where somebody is: a mark of marks.json or [x, z] on the floor */
export type At = string | [number, number];
/** things the hands hold that the set has no upright model for: drawn on the card, in the hand */
export type Held = "phone" | "mug" | "letter" | "wrench" | "putty";
export type Actor = {
  at: At; expr?: Expr; hold?: boolean; pose?: Pose; view?: CardState["view"]; mirror?: boolean; look?: -1 | 0 | 1; hide?: boolean;
  marks?: Marks; held?: Held | null; awake?: boolean; yaw?: number; off?: V3; sit?: boolean; // sit = seated away from a seat mark; off = a nudge from the mark (m)
};
export type Change = Partial<Actor> & { walk?: number };
export type PropState = { hidden?: boolean; p?: V3; yaw?: number; rot?: number; lift?: number; hand?: [Who, "L" | "R"] | null };
export type Cue = string | number | [string, number] | ["end", string] | ["word", string, string];
type Aim = { az: number; third?: -1 | 0 | 1; lock?: boolean; low?: number; push?: number };
export type Spec =
  | ({ t: "S"; who: Who; size: Size } & Aim)
  | ({ t: "G"; who: Who[]; size: Size; pad?: number } & Aim)
  /** a placed camera with figures; `to` = where a slow move ends */
  | { t: "K"; p: V3; look: V3; fov: number; to?: { p?: V3; look?: V3; fov?: number }; who?: Who[]; blur?: number; push?: number }
  /** world's insert camera (no figures) */
  | { t: "C"; cam: string; push?: number }
  /** an object (no figures unless `figs`) */
  | { t: "I"; at: V3 | string; V: number; az: number; el: number; figs?: boolean }
  | { t: "X" };
export type Changes = Partial<Record<Who, Change>> & { props?: Record<string, PropState>; lights?: Record<string, number>; day?: number; reflect?: Reflect | null };
/** a figure's reflection: in the bathroom mirror (z plane) or in a dark window */
export type Reflect = { who: Who; plane: number; mirror?: boolean; alpha?: number };
export type Entry = [Cue, Spec, Changes?];
export type Scene = {
  n: number; set: SetName; rig: Rig; cast: Partial<Record<Who, Actor>>; props?: Record<string, PropState>; lights?: Record<string, number>;
  day?: number; shots: Entry[];
};
export const S = (who: Who, size: Size, az: number, third: -1 | 0 | 1 = 0, o: Partial<Aim> = {}): Spec => ({ t: "S", who, size, az, third, ...o });
export const G = (who: Who[], size: Size, az: number, o: Partial<Aim & { pad: number }> = {}): Spec => ({ t: "G", who, size, az, ...o });
export const K = (p: V3, look: V3, fov: number, o: Partial<Extract<Spec, { t: "K" }>> = {}): Spec => ({ t: "K", p, look, fov, ...o });
export const C = (cam: string, o: { push?: number } = {}): Spec => ({ t: "C", cam, ...o });
export const I = (at: V3 | string, V: number, az: number, el: number, o: { figs?: boolean } = {}): Spec => ({ t: "I", at, V, az, el, ...o });
export const X = (): Spec => ({ t: "X" });

const DEFS = new Map<number, Scene>();
export const sceneOf = (n: number) => DEFS.get(n)!;
export type Shot = { id: string; a: number; b: number; scene: number; set: SetName; rig: Rig; spec: Exclude<Spec, { t: "X" }> };
export let SHOTS: Shot[] = [];
type Timed = { f: number; ch: Changes };
const TIMED = new Map<number, Timed[]>();
const clean = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
const cueF = (n: number, c: Cue): number => {
  if (typeof c === "number") return fr(sceneWin(n).start + c);
  if (typeof c === "string") return lineF(c);
  if (c[0] === "end") return fr(line(c[1] as string).end);
  if (c[0] === "word") {
    const w = WORDS.find((x) => x.line === c[1] && clean(x.word).startsWith(clean(c[2] as string)));
    if (!w) throw new Error(`no word ${c[2]} in ${c[1]}`);
    return fr(w.start) - 2;
  }
  return fr(line(c[0]).start + (c[1] as number)) - 2;
};
export const define = (defs: Scene[]) => {
  SHOTS = []; TIMED.clear();
  for (const d of [...defs].sort((a, b) => a.n - b.n)) {
    DEFS.set(d.n, d);
    const win = sceneWin(d.n), a0 = fr(win.start), b0 = fr(win.end);
    const cuts = d.shots.map((e, i) => ({ f: Math.max(a0, cueF(d.n, e[0])), e, i })).sort((x, y) => x.f - y.f || x.i - y.i);
    const real = cuts.filter((c) => c.e[1].t !== "X");
    real.forEach((c, k) => {
      const b = k + 1 < real.length ? real[k + 1].f : b0;
      if (b > c.f) SHOTS.push({ id: `${String(d.n).padStart(2, "0")}_${String(k + 1).padStart(2, "0")}`, a: c.f, b, scene: d.n, set: d.set, rig: d.rig, spec: c.e[1] as Shot["spec"] });
    });
    TIMED.set(d.n, cuts.filter((c) => c.e[2]).map((c) => ({ f: c.f, ch: c.e[2]! })));
  }
  const last = SHOTS[SHOTS.length - 1];
  if (last.b < TOTAL) last.b = TOTAL; // the end card dims the last shot
};

// ---------------- acting ----------------
const hash = (i: number, s = 0) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
const WI: Record<Who, number> = { ben: 1, jen: 2, rosie: 3, ray: 4, gloria: 5, extra_a: 6, extra_b: 7, extra_c: 8 };
const BLINKS = new Map<Who, number[]>();
const blinkAt = (who: Who, f: number) => {
  let st = BLINKS.get(who);
  if (!st) {
    st = []; let s = Math.round(-40 * hash(WI[who], 9)), n = 0;
    while (s < TOTAL + 90) { st.push(s); s += Math.round((0.9 + 2.2 * hash(WI[who] * 31 + n, 3)) * FPS); n++; }
    BLINKS.set(who, st);
  }
  const s = st.findLast((x) => x <= f) ?? 0, k = f - s;
  return k >= 0 && k < 4 ? [0.5, 1, 1, 0.5][k] : 0;
};
const mouthAt = (who: Who, f: number): 0 | 1 | 2 => (talking(who, f) ? ([2, 1, 0, 2, 2, 1, 0, 1] as const)[Math.floor(f / 2.5 + WI[who]) % 8] : 0);
const SPOKEN = LINES.filter((l) => l.kind !== "thought");
const armAt = (who: Who, f: number) => {
  const t = f / FPS; let best = 0;
  for (const l of SPOKEN) if (l.speaker === who && t >= l.start - 0.07 && t <= l.end + 0.5)
    best = Math.max(best, Math.min(1, ((t - l.start + 0.07) * FPS) / 7) * (t > l.end ? 1 - (t - l.end) / 0.5 : 1));
  return Math.round(best * 8) / 8;
};

export type Live = Actor & { p: V3; seat?: number; from?: V3; t0?: number; t1?: number; exprF: number };
const place = (set: SetName, at: At): { p: V3; seat?: number; yaw: number; lie?: boolean } => {
  if (Array.isArray(at)) return { p: [at[0], set === "home" && at[1] < -11.05 ? -0.02 : 0, at[1]], yaw: 0 };
  const m = mark(set, at); return { p: m.p, seat: m.kind === "sit" ? m.seat ?? 0.46 : undefined, yaw: m.yaw ?? 0, lie: m.kind === "lie" };
};
const SIT_K = 0.74;
const headOf = (w: Who) => CHARS[w].heightM / (w === "rosie" ? 2.3 : 2.75); // drawn head incl. hair, as a share of the height
export const figOf = (who: Who, l: Live, set: SetName): Fig => {
  const h = CHARS[who].heightM * (l.seat !== undefined ? SIT_K : 1);
  void set; return { who, p: l.p, h, head: headOf(who), lie: l.pose === "lie" };
};

export type Stage = { cast: Map<Who, Live>; props: Record<string, PropState>; lights: Record<string, number>; day: number; reflect: Reflect | null };
export const stageAt = (d: Scene, f: number): Stage => {
  const cast = new Map<Who, Live>(), props: Record<string, PropState> = { ...(d.props ?? {}) }, lights = { ...(d.lights ?? {}) };
  let day = d.day ?? 1, reflect: Reflect | null = null;
  const seatOf = (who: Who, l: Live) => {
    const q = place(d.set, l.at); l.p = [...q.p]; l.seat = q.seat;
    if (q.lie) l.pose = "lie";
    if (q.seat !== undefined) { // seated: at the seat's front edge, raised until the chin clears the table
      const y = (q.yaw * Math.PI) / 180, tb = tableNear(d.set, l.p[0], l.p[2]);
      l.p = [l.p[0] + Math.sin(y) * 0.12, Math.max(0, q.seat - 0.46), l.p[2] + Math.cos(y) * 0.12];
      if (tb !== null) { const chin = l.p[1] + CHARS[who].heightM * SIT_K - headOf(who); l.p[1] += Math.max(0, tb + 0.1 - chin); }
    }
    if (l.sit) l.seat = 0.46;
    if (l.off) l.p = add(l.p, l.off);
  };
  for (const [w, a] of Object.entries(d.cast) as [Who, Actor][]) { const l: Live = { ...a, p: [0, 0, 0], exprF: -1 }; seatOf(w, l); cast.set(w, l); }
  for (const t of TIMED.get(d.n) ?? []) {
    if (t.f > f) break;
    for (const [k, v] of Object.entries(t.ch)) {
      if (k === "props") { for (const [n, s] of Object.entries(v as Record<string, PropState>)) props[n] = { ...props[n], ...s }; continue; }
      if (k === "lights") { Object.assign(lights, v); continue; }
      if (k === "day") { day = v as number; continue; }
      if (k === "reflect") { reflect = v as Reflect | null; continue; }
      const who = k as Who, ch = v as Change, cur = cast.get(who);
      if (!cur) throw new Error(`scene ${d.n}: ${who} is not in the cast`);
      const nx: Live = { ...cur, ...ch };
      if (ch.expr) { nx.exprF = t.f; nx.hold = !!ch.hold; }
      if (ch.at) {
        if (!ch.pose && cur.pose === "lie") nx.pose = "stand";
        seatOf(who, nx);
        if (ch.walk && !cur.hide) { nx.from = [...cur.p]; nx.t0 = t.f; nx.t1 = t.f + fr(ch.walk); } else nx.from = undefined;
      }
      cast.set(who, nx);
    }
  }
  for (const [who, l] of cast) {
    let ev: Expr | undefined, evF = -1;
    for (const e of TAGS.get(d.n) ?? []) { if (e.f > f) break; if (e.who === who) { ev = e.expr; evF = e.f; } }
    if (ev && evF >= l.exprF && !(l.hold && l.exprF >= 0)) l.expr = ev;
  }
  return { cast, props, lights, day, reflect };
};

// ---------------- cameras ----------------
export const worldOf = (d: Scene, st: Stage): World => {
  const hidden = new Set<string>(), doors: Record<string, number> = {};
  for (const [n, dy] of Object.entries(M[d.set].dyns)) {
    const s = st.props[n];
    if (s?.hidden ?? dy.rest_hidden) hidden.add(n);
    if (s?.rot && dy.motion === "rot") doors[n] = s.rot / (dy.open_max ?? 90);
    if (s?.lift) doors[n] = s.lift / 2.85;
  }
  return { set: d.set, hidden, doors };
};
/** does this shot show figures at all */
export const showsFigs = (s: Shot["spec"]) => !(s.t === "C" || (s.t === "I" && !s.figs) || (s.t === "K" && s.who?.length === 0));
const near = (set: SetName, a: V3, b: V3) => { const x = roomAt(set, a), y = roomAt(set, b); const open = new Set(["hallway", "kitchen"]); return x === y || (open.has(x ?? "") && open.has(y ?? "")) || (["garage", "driveway"].includes(x ?? "") && ["garage", "driveway"].includes(y ?? "")); };
const memo = new Map<string, { a: Shot3; b: Shot3; why: string[]; score: number }>();
/** first and last camera of a shot (equal = locked off) + what is wrong with the view */
export const camsOf = (sh: Shot) => {
  const got = memo.get(sh.id); if (got) return got;
  const d = sceneOf(sh.scene), st = stageAt(d, sh.a), w = worldOf(d, st), s = sh.spec, why: string[] = [];
  const fig = (x: Who) => { const l = st.cast.get(x); if (!l || l.hide) throw new Error(`shot ${sh.id}: ${x} is not on stage`); return figOf(x, l, d.set); };
  const live = [...st.cast.entries()].filter(([, l]) => !l.hide);
  let a: Shot3, score = 0;
  const rest = (sub_: Who[], at: V3) => live.filter(([x, l]) => !sub_.includes(x) && near(d.set, at, l.p)).map(([x, l]) => figOf(x, l, d.set));
  if (s.t === "S") { const f = fig(s.who), o = rest([s.who], f.p); a = single(f, s.size, s, w, o); score = judge(w, a, [f], o, s.size === "FS", why); }
  else if (s.t === "G") { const fs = s.who.map(fig), o = rest(s.who, fs[0].p); a = group(fs, s.size, s, w, o); score = judge(w, a, fs, o, s.size === "FS", why); }
  else if (s.t === "K") {
    const fs = (s.who ?? live.map(([x]) => x)).map(fig).filter((f) => !f.lie), f0 = fs[0]?.p ?? s.look;
    a = { p: s.p, look: s.look, fov: s.fov, blur: s.blur ?? 0, focus: Math.max(0.5, Math.hypot(...sub(f0, s.p))) };
    if (fs.length) score = judge(w, a, fs, [], !s.who, why);
  } else if (s.t === "C") { const m = mark(d.set, s.cam); a = { p: m.p, look: m.look!, fov: m.fov ?? 40, blur: 0, focus: Math.hypot(...sub(m.look!, m.p)) }; }
  else { const at = typeof s.at === "string" ? st.props[s.at]?.p ?? spot(d.set, s.at) : s.at; a = insert(at, s.V, s.az, s.el, w); }
  let b = a;
  if (s.t === "K" && s.to) b = { ...a, ...s.to };
  else if ("push" in s && s.push) b = { ...a, p: add(a.p, mul(sub(a.look, a.p), s.push)), focus: a.focus * (1 - s.push) };
  const out = { a, b, why, score }; memo.set(sh.id, out); return out;
};

// ---------------- a figure's card at a frame ----------------
export type CardOut = { who: Who; key: string; p: V3; lie: boolean; heightM: number; state: CardState; held?: Held; reflect?: Reflect; hands: boolean };
export const cardsAt = (sh: Shot, f: number): CardOut[] => {
  if (!showsFigs(sh.spec)) return [];
  const d = sceneOf(sh.scene), st = stageAt(d, f), cam = camsOf(sh).a, out: CardOut[] = [];
  const holding = new Set(Object.values(st.props).filter((p) => p.hand).map((p) => p.hand![0]));
  const spec = sh.spec, st0 = spec.t === "S" || spec.t === "G" ? stageAt(d, sh.a) : null, bas = basis(cam);
  const bystander = (who: Who) => { // decided once per shot, so nobody pops in or out
    { // practically on the lens: never drawn (the compositor's focus blur would explode)
      const l1 = stageAt(d, sh.a).cast.get(who)!, v = sub(l1.p, cam.p), z = v[0] * bas.F[0] + v[1] * bas.F[1] + v[2] * bas.F[2];
      if (z < 0.6) return true;
    }
    if (!st0 || (spec.t === "S" ? spec.who === who : spec.t === "G" && spec.who.includes(who))) return false;
    const l0 = st0.cast.get(who)!; const f0 = figOf(who, l0, d.set);
    const subj = (spec.t === "S" ? [spec.who] : spec.t === "G" ? spec.who : []).map((x) => figOf(x, st0.cast.get(x)!, d.set));
    return !l0.hide && (headCut(bas, f0) || buried(bas, f0, subj));
  };
  for (const [who, l] of st.cast) {
    if (l.hide || bystander(who)) continue;
    let p = l.p, view = l.view ?? "front", pose: Pose = l.pose ?? "stand", mirror = !!l.mirror, phase = 0;
    const moving = !!(l.from && l.t1 !== undefined && f < l.t1);
    if (moving) {
      const u = Math.max(0, (f - l.t0!) / Math.max(1, l.t1! - l.t0!)), e = u * u * (3 - 2 * u), dv = sub(l.p, l.from!);
      p = add(l.from!, mul(dv, e));
      const F = norm(sub(cam.look, cam.p)), dn = norm(dv), al = dn[0] * F[0] + dn[2] * F[2];
      view = Math.abs(al) > 0.8 ? (al > 0 ? "back" : "front") : "side";
      mirror = view === "side" && dn[0] * -F[2] + dn[2] * F[0] < 0; // walking to screen left
      pose = "walk"; phase = ((Math.hypot(dv[0], dv[2]) * e) / 1.1) % 1;
    } else if (l.marks?.shakyHands) phase = (Math.floor(f / 2) * 0.3125) % 1; // the tremor on twos: reads as shaking, not noise
    else if (pose === "wave" || pose === "stir") phase = ((f - sh.a) / 26) % 1;
    const talk = talking(who, f);
    const state: CardState = {
      who, expr: l.expr ?? "neutral", pose, view, mirror, mouth: mouthAt(who, f), blink: blinkAt(who, f), look: l.look ?? 0,
      headTilt: talk ? Math.round(3 * Math.sin(f / 9 + WI[who])) : 0, arm: holding.has(who) ? (pose === "offer" ? 1 : 0.5) : armAt(who, f), phase, light: 0,
      seated: l.seat !== undefined && !moving, marks: l.marks ?? {}, idle: f / FPS, awake: !!l.awake,
    };
    const base = { who, heightM: CHARS[who].heightM, held: l.held ?? undefined, hands: holding.has(who) };
    out.push({ ...base, key: who, p, lie: pose === "lie", state });
    if (st.reflect?.who === who) {
      const r = st.reflect;
      out.push({ ...base, key: `${who}_refl`, p: [p[0], p[1], 2 * r.plane - p[2]], lie: false, state: { ...state, view: "front", mirror: !mirror }, reflect: r });
    }
  }
  return out;
};
/** where a hand is in the world for this camera (cards stand upright, facing the camera) */
export const handWorld = (c: CardOut, hand: "L" | "R", camP: V3): V3 => {
  const [x, y] = handAt({ ...c.state, idle: undefined }, hand), u = c.heightM / 950;
  const t = norm([camP[0] - c.p[0], 0, camP[2] - c.p[2]]), r: V3 = [t[2], 0, -t[0]];
  return add(add(c.p, mul(r, (x - 300) * u)), add([0, (975 - y) * u, 0], mul(t, 0.07)));
};
export { END_CARD, TOTAL };
