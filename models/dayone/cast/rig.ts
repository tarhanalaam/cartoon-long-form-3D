// Where the joints are for a card state. The drawing and handAt() both read this, so a 3D prop placed at handAt
// always sits in the drawn hand. Coordinates are the unmirrored design space.
import { P, lerp, lerpP, clamp } from "./draw";
import { specOf, Spec, headOf, Head, SOLE } from "./spec";
import { headDrop } from "./face";
import type { CardState } from "./types";

export type Arm = {
  s: P; e: P; h: P;
  /** "head" = drawn over the head (hands on head, crying), "torso" = over the body, "behind" = behind the body */
  layer: "behind" | "torso" | "head";
};
export type Leg = { hip: P; knee: P; foot: P; lift: number };
export type Rig = {
  spec: Spec; head: Head;
  /** whole upper body shifted down (sitting, walk bob) */
  dy: number;
  /** extra head drop into the shoulders (scared, flinch, cower): "shoulders up" */
  hd: number;
  /** hand tremor step 0..7 (Ben's shakyHands), -1 = none */
  tremor: number;
  arms: { L: Arm; R: Arm };
  /** draw order of the two arms (the second lies on top) */
  order: ["L", "R"] | ["R", "L"];
  legs: { L: Leg; R: Leg };
  sit: boolean;
};

const TAU = Math.PI * 2;
/** the tremor offsets of a shaking hand, design units, one per step (the lead advances `phase` every frame) */
const TREM: P[] = [[7, -5], [-8, 4], [9, 3], [-4, -8], [8, 7], [-9, -3], [4, 9], [-7, -7]];

export const rigOf = (st: CardState): Rig => {
  const spec = specOf(st.who, st.glow), head = headOf(spec), side = st.view === "side";
  const walk = st.pose === "walk", run = st.pose === "run";
  const sit = st.pose === "sit" || (!!st.seated && !walk && !run);
  const hipY = spec.outfit === "jacketdress" ? spec.torsoB - 40 : spec.outfit === "frock" ? spec.torsoB : spec.torsoB - 10;
  const legLen = SOLE - 25 - hipY;
  const ph = ((st.phase % 1) + 1) % 1;
  let dy = 0;
  if (sit) dy = legLen * 0.46;
  if (walk) dy = 9 * Math.cos(2 * TAU * ph);
  if (run) dy = 18 * Math.cos(2 * TAU * ph) - 6;

  const hdOf = headDrop(st.expr) + (st.pose === "cower" ? 24 : 0) + spec.worn * 6; // burnt out = slumped
  const sy = head.shY + 26 + dy;           // shoulder joint
  const hang = spec.torsoB - head.shY + (spec.child && spec.outfit === "jacketdress" ? -130 : -8); // shoulder -> hanging hand
  const W = spec.faceW, a = clamp(st.arm, 0, 1);
  const S = (k: -1 | 1): P => [300 + k * spec.shX, sy];
  /** a point relative to the shoulder of side k: out = away from the centre line, down in arm lengths */
  const at = (k: -1 | 1, out: number, down: number): P => [300 + k * (spec.shX + out), sy + down * hang];
  /** a point near the centre line */
  const mid = (x: number, down: number): P => [300 + x, sy + down * hang];
  const mk = (k: -1 | 1, e: P, h: P, layer: Arm["layer"] = "torso"): Arm => ({ s: S(k), e, h, layer });
  const rest = (k: -1 | 1) => mk(k, at(k, 22, 0.5), at(k, 20, 1.0));
  /** the acting arm: from a pose towards a gesture by `arm` */
  const toward = (from: Arm, e: P, h: P, t: number): Arm => ({ ...from, e: lerpP(from.e, e, t), h: lerpP(from.h, h, t) });

  let L = rest(-1), R = rest(1);
  let order: Rig["order"] = ["L", "R"];
  switch (st.pose) {
    case "stand":
      R = toward(R, at(1, 66, 0.44), at(1, 120, 0.18), a);
      break;
    case "lie":
      L = mk(-1, at(-1, 14, 0.5), at(-1, 8, 1.0));
      R = mk(1, at(1, 14, 0.5), at(1, 8, 1.0));
      break;
    case "arms_crossed":
      L = mk(-1, at(-1, 24, 0.55), mid(spec.shX * 0.62, 0.4));
      R = mk(1, at(1, 24, 0.6), mid(-spec.shX * 0.62, 0.52));
      order = ["R", "L"];
      break;
    case "head_hands":
      L = mk(-1, [300 - W * 0.5 - 70, head.eyeY + 66 + dy], [300 - W * 0.42, head.skullTop + 30 + dy], "head");
      R = mk(1, [300 + W * 0.5 + 70, head.eyeY + 66 + dy], [300 + W * 0.42, head.skullTop + 30 + dy], "head");
      break;
    case "cry_arm":
      R = mk(1, [300 + spec.shX + 76, head.eyeY + 62 + dy], [300 - W * 0.3, head.eyeY + 2 + dy], "head");
      break;
    case "offer":
      R = toward(mk(1, at(1, 22, 0.5), at(1, 84, 0.68)), at(1, 58, 0.48), at(1, 132, 0.36), a);
      break;
    case "point":
      R = toward(mk(1, at(1, 56, 0.3), at(1, 108, 0.14)), at(1, 78, 0.05), at(1, 156, 0), a);
      break;
    case "phone":
      L = mk(-1, at(-1, 30, 0.56), mid(-40, 0.38 - 0.03 * a));
      R = mk(1, at(1, 30, 0.56), mid(40, 0.38 - 0.03 * a));
      break;
    case "carry":
      L = mk(-1, at(-1, 38, 0.44), mid(-92, 0.66 - 0.06 * a));
      R = mk(1, at(1, 38, 0.44), mid(92, 0.66 - 0.06 * a));
      break;
    case "hold":
      L = mk(-1, at(-1, 30, 0.6), mid(-50, 0.52 - 0.14 * a));
      R = mk(1, at(1, 30, 0.6), mid(50, 0.52 - 0.14 * a));
      break;
    case "work": // both hands forward and down: under a hood, at the wall, at the bench
      L = mk(-1, at(-1, 40, 0.5), mid(-64, 0.6 + 0.05 * a));
      R = mk(1, at(1, 40, 0.5), mid(64, 0.6 - 0.05 * a));
      break;
    case "shield": // one arm flung out to the side, the other braced: the body stands between the lens and someone behind
      R = toward(mk(1, at(1, 58, 0.2), at(1, 118, 0.08)), at(1, 66, 0.12), at(1, 150, -0.02), a);
      L = mk(-1, at(-1, 30, 0.52), at(-1, 48, 0.86));
      break;
    case "peek": // a child half hidden: both hands on an edge beside the face
      L = mk(-1, [300 - spec.shX - 62, sy + 0.32 * hang], [300 - W * 0.5 - 4, head.chin + 18 + dy], "head");
      R = mk(1, [300 + spec.shX + 62, sy + 0.32 * hang], [300 + W * 0.5 + 4, head.chin + 18 + dy], "head");
      break;
    case "cower": // shoulders up, arms in, hands tucked under the chin
      L = mk(-1, at(-1, 6, 0.42), [300 - 40, head.chin + 52 + dy + hdOf], "head");
      R = mk(1, at(1, 6, 0.42), [300 + 40, head.chin + 52 + dy + hdOf], "head");
      break;
    case "stir": {
      L = mk(-1, at(-1, 40, 0.55), mid(-96, 0.7));
      R = mk(1, at(1, 52, 0.36), mid(16 + 30 * Math.cos(TAU * ph), 0.56 + 0.05 * Math.sin(TAU * ph)));
      break;
    }
    case "wave":
      R = mk(1, at(1, 82, 0.08), at(1, 92 + 34 * Math.sin(TAU * ph), -0.52 - 0.06 * a));
      break;
    case "hands_hips":
      L = mk(-1, at(-1, 74, 0.46), at(-1, -12, 0.76));
      R = mk(1, at(1, 74, 0.46), at(1, -12, 0.76));
      break;
    case "sit":
      L = mk(-1, at(-1, 24, 0.55), mid(-46, 0.92));
      R = toward(mk(1, at(1, 24, 0.55), mid(46, 0.92)), at(1, 60, 0.45), at(1, 104, 0.3), a);
      break;
    case "walk": {
      const s = Math.sin(TAU * ph);
      L = mk(-1, at(-1, 24, 0.5 - 0.03 * s), at(-1, 26 - 12 * s, 0.98 - 0.09 * s));
      R = mk(1, at(1, 24, 0.5 + 0.03 * s), at(1, 26 + 12 * s, 0.98 + 0.09 * s));
      break;
    }
    case "run": {
      const s = Math.sin(TAU * ph);
      L = mk(-1, at(-1, 52, 0.4), at(-1, -14, 0.56 - 0.2 * s));
      R = mk(1, at(1, 52, 0.4), at(1, -14, 0.56 + 0.2 * s));
      break;
    }
    case "hug":
      L = toward(mk(-1, at(-1, 70, 0.2), at(-1, 130, 0.3)), at(-1, 66, 0.42), mid(10, 0.5), a);
      R = toward(mk(1, at(1, 70, 0.2), at(1, 130, 0.3)), at(1, 66, 0.34), mid(-10, 0.4), a);
      break;
  }

  // seated: hands that would hang past the lap rest on it
  if (sit) {
    const lapY = sy + 0.92 * hang;
    if (L.layer === "torso" && L.h[1] > lapY - 0.06 * hang) L = mk(-1, at(-1, 24, 0.55), [300 - 46, lapY]);
    if (R.layer === "torso" && R.h[1] > lapY - 0.06 * hang) R = mk(1, at(1, 24, 0.55), [300 + 46, lapY]);
  }

  // a hand never leaves the card (the widest builds would, when pointing)
  for (const q of [L, R]) q.h = [clamp(q.h[0], spec.handR + 10, 590 - spec.handR), q.h[1]];

  // seen from behind, hands held in front of the body disappear behind it
  if (st.view === "back") for (const q of [L, R]) if (Math.abs(q.h[0] - 300) < spec.shX * 0.8) q.layer = "behind";

  // Ben's withdrawal tremor: each hand jitters to a new offset every frame (phase steps)
  let tremor = -1;
  if (st.marks?.shakyHands) {
    const cyc = ["walk", "run", "wave", "stir"].includes(st.pose);
    tremor = Math.round(((st.phase % 1) + 1) % 1 * (cyc ? 24 : 16)) % 8;
    for (const [n, q] of [["L", L], ["R", R]] as const) {
      const t = TREM[(tremor + (n === "R" ? 3 : 0)) % 8];
      q.h = [q.h[0] + t[0], q.h[1] + t[1]]; q.e = [q.e[0] + t[0] * 0.3, q.e[1] + t[1] * 0.3];
    }
  }

  // ---- legs ----
  const legOf = (k: -1 | 1, offset: number): Leg => {
    const hip: P = [300 + k * spec.legX, hipY + dy];
    let lift = 0;
    if (walk) lift = Math.max(0, Math.sin(TAU * (ph + offset))) * 46;
    if (run) lift = Math.max(0, Math.sin(TAU * (ph + offset))) * 100;
    const foot: P = [300 + k * (spec.legX + 4), SOLE - 26 - lift];
    let knee: P = [lerp(hip[0], foot[0], 0.5) + k * lift * 0.14, (hip[1] + foot[1]) / 2 - lift * 0.1];
    if (sit) {
      knee = [300 + k * spec.legX * (st.view === "back" ? 1.15 : 1.5), hipY + dy + 16];
      foot[0] = 300 + k * spec.legX * (st.view === "back" ? 1.15 : 1.35);
    }
    return { hip, knee, foot, lift };
  };

  if (side) return { ...sideRig(st, spec, head, { L, R }, dy, hipY, sy, hang), hd: hdOf, tremor };
  return { spec, head, dy, hd: hdOf, tremor, arms: { L, R }, order, legs: { L: legOf(-1, 0), R: legOf(1, 0.5) }, sit };
};

/** profile, facing screen-right: "R" = the near arm and leg, "L" = the far ones */
const sideRig = (st: CardState, spec: Spec, head: Head, front: { L: Arm; R: Arm }, dy: number, hipY: number, sy: number, hang: number): Rig => {
  const ph = ((st.phase % 1) + 1) % 1, walk = st.pose === "walk", run = st.pose === "run";
  const sit = st.pose === "sit" || (!!st.seated && !walk && !run);
  const S: P = [296, sy];
  const swing = (ang: number, bendBy: number): Arm => {
    const up = hang * 0.52, e: P = [S[0] + Math.sin(ang) * up, S[1] + Math.cos(ang) * up], a2 = ang + bendBy;
    return { s: S, e, h: [e[0] + Math.sin(a2) * up, e[1] + Math.cos(a2) * up], layer: "torso" };
  };
  let L: Arm, R: Arm;
  if (walk || run) {
    const amp = run ? 0.85 : 0.5, b = run ? 1.4 : 0.25, s = Math.sin(TAU * ph);
    R = swing(-amp * s, b);
    L = swing(amp * s, b);
  } else {
    // the front pose's hand heights, reaching forward instead of sideways
    const fwd = (a: Arm, isNear: boolean): Arm => {
      const out = Math.max(0, hang - (a.h[1] - sy)) / hang;           // higher hand = more reach
      const reach = ["stand", "lie"].includes(st.pose) ? (isNear ? 60 * out : 0) : 40 + 90 * Math.min(1, out);
      const h: P = [S[0] + reach, a.h[1]];
      const e: P = [S[0] - 6 + reach * 0.32, lerp(S[1], Math.max(h[1], S[1] + hang * 0.5), 0.6)];
      return { s: S, e, h, layer: a.layer };
    };
    R = fwd(front.R, true);
    L = fwd(front.L, false);
    L.h = [L.h[0] - 14, L.h[1] - 6];
  }
  L.layer = "behind";
  const legLen = SOLE - 26 - hipY;
  const legOf = (offset: number): Leg => {
    const hip: P = [298, hipY + dy];
    let fx = 310, lift = 0;
    if (walk || run) {
      const c = (ph + offset) % 1, stride = run ? 260 : 170;
      if (c < 0.5) fx = 300 + stride / 2 - stride * (c / 0.5);
      else {
        const s = (c - 0.5) / 0.5;
        fx = 300 - stride / 2 + stride * s;
        lift = (run ? 110 : 44) * Math.sin(Math.PI * s);
      }
    }
    let foot: P = [fx, SOLE - 26 - lift];
    const d = Math.hypot(foot[0] - hip[0], foot[1] - hip[1]);
    const bendOut = Math.sqrt(Math.max(0, (legLen / 2) ** 2 - (Math.min(d, legLen) / 2) ** 2));
    let knee: P = [(hip[0] + foot[0]) / 2 + bendOut * 0.8, (hip[1] + foot[1]) / 2];
    if (sit) {
      knee = [hip[0] + 130, hipY + dy + 6];
      foot = [hip[0] + 150, SOLE - 26];
    }
    return { hip, knee, foot, lift };
  };
  return { spec, head, dy, hd: 0, tremor: -1, arms: { L, R }, order: ["L", "R"], legs: { L: legOf(0.5), R: legOf(0) }, sit };
};
