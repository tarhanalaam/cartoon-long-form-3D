// The Day One cast as flat 2D cards (contracts.md section 7). Pure Canvas2D, no three.js.
//
//   drawCard(ctx, state)   draws one figure in design units (600 x 1000, soles at (300, 975), 950 units tall);
//                          the caller scales the context. It mirrors the drawing itself when state.mirror is true.
//                          Neutral, even light: no side shading, no shadow (the Blender renderer lights the card), so
//                          state.light is accepted but unused.
//   cardKey(state)         equal keys = equal pixels (the state is quantized the same way before drawing)
//   handAt(state, "L"|"R") centre of the ball hand, for 3D props. "L"/"R" = screen side of the unmirrored front view;
//                          in the side view "R" is the near hand. Includes Ben's tremor and the idle motion.
// Optional state: idle (film seconds -> breath + sway), glow (Ben / Jen: 0 burnt out, 1 recovering, 2 healthy),
//                 awake (pose "lie" with open eyes).
// Parts: spec.ts (proportions, colours), rig.ts (joints per pose), face.ts (18 expressions), hair.ts, body.ts, draw.ts.
import { G, P, fill, shape, line, headPath, oval, blob, bend, darken, mix, alpha, clamp, clipped } from "./draw";
import { rigOf, Rig } from "./rig";
import { faceFront, browsFront, faceSide, faceOf, sweatDrops } from "./face";
import { hairBack, hairFront } from "./hair";
import { legs, torso, lap, neck, collar, arm, extrasOnFace } from "./body";
import type { Who, CardState } from "./types";

export type { Who, Expr, Pose, CardState, Marks } from "./types";

/** design units: every figure, kids included, is drawn 950 units from crown to soles (metres per unit = heightM / 950) */
export const DESIGN: { w: 600; h: 1000; sole: [300, 975] } = { w: 600, h: 1000, sole: [300, 975] };

export const CHARS: Record<Who, { heightM: number; colour: string; outfit: string }> = {
  ben: { heightM: 1.82, colour: "#d25a24", outfit: "rust-orange work shirt over a grey tee, work trousers, boots; stubble, heavy brows, sandy hair greying at the sides" },
  jen: { heightM: 1.66, colour: "#16a39d", outfit: "teal scrubs, long grey cardigan with the sleeves pulled down, light-brown hair in a clip, hospital lanyard, dark circles" },
  rosie: { heightM: 1.12, colour: "#ffc81f", outfit: "yellow jacket over a blue-striped dress, honey-blonde low pigtails, star hair clip, red sneakers" },
  ray: { heightM: 1.76, colour: "#76803a", outfit: "olive jacket, a worn cap, jeans, work boots, a loose grin" },
  gloria: { heightM: 1.62, colour: "#d3203c", outfit: "cherry-red apron over a white blouse, grey curls" },
  extra_a: { heightM: 1.72, colour: "#85858b", outfit: "greyscale diner regular: flat cap, coat" },
  extra_b: { heightM: 1.63, colour: "#b2b2b8", outfit: "greyscale diner regular: long hair, frock" },
  extra_c: { heightM: 1.8, colour: "#62626a", outfit: "greyscale diner regular: glasses, striped sweater" },
};

const q = (v: number, n: number) => Math.round(v * n) / n;
const CYCLES = ["walk", "run", "wave", "stir"];

// ---------------- idle motion ----------------
/** a 24 s loop on the 30 fps frame grid; whole cycles per loop, so it never jumps. Every character has its own rhythm */
const LOOP = 24, BEAT: Record<Who, [breaths: number, sways: number, offset: number]> = {
  ben: [6, 4, 0.0], jen: [7, 5, 0.37], rosie: [8, 7, 0.71], ray: [6, 5, 0.19], gloria: [7, 4, 0.55], extra_a: [6, 5, 0.83], extra_b: [7, 4, 0.11], extra_c: [6, 4, 0.47],
};
type Drawn = CardState & { idle: number };
type Idle = { sy: number; body: number; head: number; pivot: number };
/** breath: +-0.5 % of the torso height from the hips up; sway: a very small lean of the body and of the head (radians) */
const idleOf = (st: Drawn, r: Rig): Idle | null => {
  if (st.idle < 0) return null;
  const [b, w, o] = BEAT[st.who], T = Math.PI * 2, t = st.idle / LOOP;
  return { sy: 1 + 0.005 * Math.sin(T * (b * t + o)), body: 0.0026 * Math.sin(T * (w * t + o * 1.7)), head: 0.009 * Math.sin(T * (w * t + o * 1.7) - 0.9), pivot: r.spec.torsoB + r.dy };
};
/** the upper-body transform of the idle motion, on a point */
const idlePoint = (i: Idle | null, [x, y]: P): P => {
  if (!i) return [x, y];
  const X = x - 300, Y = (y - i.pivot) * i.sy, c = Math.cos(i.body), s = Math.sin(i.body);
  return [300 + X * c - Y * s, i.pivot + X * s + Y * c];
};

/** the state as it is actually drawn (equal results = equal pixels) */
const quantize = (s: CardState): Drawn => {
  const back = s.view === "back";
  const m = s.marks ?? {};
  const cycles = CYCLES.includes(s.pose);
  const shaky = !!m.shakyHands && s.who === "ben";
  const steps = cycles ? 24 : 16;
  return {
    who: s.who, pose: s.pose, view: s.view, mirror: !!s.mirror,
    expr: back ? "neutral" : s.expr,
    mouth: back ? 0 : s.mouth,
    blink: back ? 0 : s.pose === "lie" && !s.awake ? 1 : clamp(q(s.blink, 4), 0, 1),
    look: back ? 0 : s.look,
    headTilt: clamp(Math.round(s.headTilt), -20, 20),
    arm: clamp(q(s.arm, 8), 0, 1),
    phase: cycles || shaky ? q(((s.phase % 1) + 1) % 1, steps) % 1 : 0,
    seated: !!s.seated && s.pose !== "sit" && s.pose !== "walk" && s.pose !== "run",
    light: 0,
    glow: s.who === "ben" || s.who === "jen" ? s.glow ?? 0 : 0,
    idle: s.idle === undefined ? -1 : (((Math.round(s.idle * 30) % (LOOP * 30)) + LOOP * 30) % (LOOP * 30)) / 30,
    marks: { shakyHands: shaky, bruiseWrist: !!m.bruiseWrist && s.who === "jen", sweat: !!m.sweat && s.who === "ben" },
  };
};

export function cardKey(state: CardState): string {
  const s = quantize(state), m = s.marks!;
  return [s.who, s.pose, s.view, s.mirror ? "m" : "", s.expr, s.mouth, s.blink, s.look, s.headTilt, s.arm, s.phase, s.seated ? "s" : "",
    s.glow, Math.round(s.idle * 30), (m.shakyHands ? "h" : "") + (m.bruiseWrist ? "b" : "") + (m.sweat ? "w" : "")].join("|");
}

export function handAt(state: CardState, hand: "L" | "R"): [number, number] {
  const s = quantize(state), r = rigOf(s), [x, y] = idlePoint(idleOf(s, r), r.arms[hand].h);
  return [s.mirror ? 600 - x : x, y];
}

// ---------------- head ----------------
const head = (g: G, r: Rig, st: CardState) => {
  const s = r.spec, h = r.head, ink = s.ink, dy = r.dy + r.hd, cy = h.cy + dy, ey = h.eyeY + dy, side = st.view === "side", back = st.view === "back";
  const skin = g.createLinearGradient(0, h.skullTop + dy, 0, h.chin + dy); // light peach, warming to orange-red at the jaw
  skin.addColorStop(0, mix(s.skin, "#ffffff", 0.12)); skin.addColorStop(0.42, s.skin); skin.addColorStop(0.72, mix(s.skin, s.jaw, 0.55)); skin.addColorStop(1, s.jaw);
  const contour = headPath(h.cx, cy, h.rx, h.ry, 2.1, s.child ? 2.3 : s.female ? 2.1 : 2.4, s.child ? 0.03 : s.female ? 0.12 : 0.05);
  const ear = (x: number, k: number) => {
    const R = s.child ? 25 : 23;
    shape(g, oval(x, ey + 10, R, R * 1.2), mix(s.skin, s.jaw, 0.3), ink);
    bend(g, [x + k * 6, ey - 2], [x - k * 9, ey + 4], [x + k * 3, ey + 20], ink * 0.5);
  };

  if (s.ears && !side) for (const k of [-1, 1]) ear(h.cx + k * (h.rx + 5), k);
  fill(g, contour, skin);
  if (s.stubble && !back) clipped(g, contour, () => { // stubble: ONE flat shape over the jaw and the upper lip
    const X = (v: number) => h.cx + v * h.rx + (side ? h.rx * 0.34 : 0), Y = (v: number) => cy + v * h.ry;
    fill(g, blob([[X(-1.2), Y(0.12), 1], [X(-0.86), Y(0.3)], [X(-0.62), Y(0.6)], [X(-0.36), Y(0.54)], [X(0), Y(0.52)], [X(0.36), Y(0.54)], [X(0.62), Y(0.6)], [X(0.86), Y(0.3)], [X(1.2), Y(0.12), 1], [X(1.3), Y(1.2), 1], [X(-1.3), Y(1.2), 1]]),
      alpha(st.who === "ray" ? "#6f6a72" : "#6e4a34", 0.4 * s.stubble));
  });
  line(g, contour, ink);
  if (side) { // the nose grows out of the contour: one shape in the face's own gradient, open towards the face
    const L = s.child ? 24 : s.female ? 21 : 27, ny = ey + h.ry * (s.child ? 0.26 : 0.3), nx = h.cx + h.rx * Math.sqrt(Math.max(0, 1 - ((ny - cy) / h.ry) ** 2)) - 3;
    const outline = () => { // built twice: a copied Path2D does not keep its pen position everywhere
      const p = new Path2D();
      p.moveTo(nx + 2, ny - L * 1.15); p.quadraticCurveTo(nx + L * 0.5, ny - L * 0.3, nx + L, ny + L * 0.2); p.quadraticCurveTo(nx + L * 0.9, ny + L * 0.8, nx - 1, ny + L * 0.72);
      return p;
    };
    const body = outline(); body.lineTo(nx - ink, ny + L * 0.6); body.lineTo(nx - ink, ny - L); body.closePath();
    fill(g, body, skin); line(g, outline(), ink * (s.child ? 0.8 : 1));
  }

  if (!back) {
    if (side) faceSide(g, s, h, st, dy); else faceFront(g, s, h, st, dy);
    extrasOnFace(g, st.who, r, st, dy);
  }
  hairFront(g, s, h, st, dy);
  if (!back && !side) browsFront(g, s, h, st, dy);
  if (side && s.ears) ear(h.cx - h.rx * 0.12, -1);
  const F = faceOf(st.expr), drops = Math.max(F.sweat ?? 0, st.marks?.sweat ? 3 : 0);
  if (!back && drops) sweatDrops(g, h, dy, drops, s.child ? 1.15 : 1.1);
};

/** rotate the head parts about the chin by the head tilt */
const tilted = (g: G, r: Rig, deg: number, draw: () => void) => {
  g.save();
  const cy = r.head.chin + r.dy + r.hd;
  if (deg) { g.translate(r.head.cx, cy); g.rotate((deg * Math.PI) / 180); g.translate(-r.head.cx, -cy); }
  draw();
  g.restore();
};

export function drawCard(pen: CanvasRenderingContext2D, state: CardState): void {
  const g = pen, st = quantize(state), r = rigOf(st), side = st.view === "side", idle = idleOf(st, r);
  const lean = st.headTilt + (idle ? (idle.head * 180) / Math.PI : 0);
  /** everything above the hips breathes and sways */
  const upper = (draw: () => void) => {
    g.save();
    if (idle) { g.translate(300, idle.pivot); g.rotate(idle.body); g.scale(1, idle.sy); g.translate(-300, -idle.pivot); }
    draw();
    g.restore();
  };
  g.save();
  g.lineCap = "round"; g.lineJoin = "round";
  if (st.mirror) { g.translate(600, 0); g.scale(-1, 1); }
  upper(() => {
    tilted(g, r, lean, () => hairBack(g, r.spec, r.head, st, r.dy + r.hd));
    for (const n of r.order) if (r.arms[n].layer === "behind") arm(g, r, st, r.arms[n], n);
  });
  legs(g, r, st);
  upper(() => { neck(g, r, side); torso(g, r, st); });
  lap(g, r, st);
  upper(() => {
    collar(g, r, st);
    tilted(g, r, lean, () => head(g, r, st));
    for (const n of r.order) if (r.arms[n].layer !== "behind") arm(g, r, st, r.arms[n], n);
  });
  g.restore();
}
