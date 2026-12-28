// Faces: drawn expression states (no in-betweens), lip flap, blinks, eye direction. Front view and profile.
// Day One lives on emotion: every Expr changes the BROWS, the EYE SHAPE and the MOUTH by a lot, so it still reads when
// the head is only ~150-200 px tall (a medium single at 1080p). Subtle never; stronger always.
import { G, P, blob, INK, WHITE, fill, line, stroke, bend, shape, oval, clipped, disc, mix, darken, alpha, clamp, lerp } from "./draw";
import type { Spec, Head } from "./spec";
import type { CardState, Expr } from "./types";

type MouthK = "flat" | "down" | "smile" | "grin" | "soft" | "frown" | "wail" | "o" | "wavy" | "skew" | "tight" | "quiver" | "grit"
  | "tremble" | "exhale" | "set" | "shamed" | "smirk";
type Closed = "arc" | "squeeze" | "soft" | "cry";
type Face = {
  lid: number;               // upper lid 0 open .. 1 shut (screen-left eye)
  lidR?: number;             // the screen-right eye when it differs (pained: one eye narrowed)
  low: number;               // lower lid raised 0..1
  brow: [number, number];    // inner, outer offset in brow units (+ = down)
  browR?: [number, number];  // screen-right brow when it differs
  browUp: number;            // both brows raised, in brow units
  eye: number;               // eye scale
  eyeM?: number;             // eye scale of the men (small eyes go BIG only in shock and fear)
  iris: number;              // iris scale
  closed?: Closed;           // eyes drawn closed in this style whatever the blink
  down?: number;             // gaze lowered 0..1
  wet?: boolean;             // wet shiny eyes (a water line, big catchlights)
  mouth: MouthK;
  tears?: "stream" | "held";
  sweat?: number;            // drops on the forehead and temples
  blush: number;             // blush strength 0..1 (women and children; men only above 0.5)
  turn?: number;             // features turn away from the lens, 0..1 (towards screen-right)
  hd?: number;               // head dropped into the shoulders (units): "shoulders up"
};

const FACE: Record<Expr, Face> = {
  neutral:    { lid: 0.12, low: 0, brow: [0, 0], browUp: 0, eye: 1, iris: 1, mouth: "flat", blush: 0.6 },
  tired:      { lid: 0.6, low: 0.08, brow: [-0.35, 0.5], browUp: -0.05, eye: 1, iris: 1, down: 0.2, mouth: "down", blush: 0.35, hd: 6 },
  happy:      { lid: 0, low: 0, brow: [-0.25, 0.05], browUp: 0.55, eye: 1.08, iris: 1, closed: "arc", mouth: "grin", blush: 1 },
  smile:      { lid: 0.06, low: 0.26, brow: [-0.2, 0.05], browUp: 0.35, eye: 1.02, iris: 1.05, mouth: "smile", blush: 0.9 },
  soft:       { lid: 0.32, low: 0.12, brow: [-0.6, 0.2], browUp: 0.15, eye: 1, iris: 1.08, mouth: "soft", blush: 0.9 },
  sad:        { lid: 0.34, low: 0, brow: [-1.1, 0.5], browUp: 0.1, eye: 1, iris: 1.05, down: 0.35, mouth: "frown", blush: 0.5, hd: 6 },
  crying:     { lid: 0.9, low: 0.5, brow: [-1.25, 0.5], browUp: 0.1, eye: 1, iris: 1, closed: "cry", mouth: "wail", tears: "stream", blush: 1, hd: 8 },
  shock:      { lid: 0, low: 0, brow: [-0.15, 0.1], browUp: 0.95, eye: 1.26, eyeM: 1.75, iris: 0.52, mouth: "o", blush: 0.25 },
  suspicious: { lid: 0.52, low: 0.34, brow: [0.75, -0.1], browR: [-0.35, -0.55], browUp: -0.05, eye: 1, iris: 0.95, mouth: "skew", blush: 0.4 },
  angry:      { lid: 0.3, low: 0.16, brow: [1.15, -0.55], browUp: -0.1, eye: 1, iris: 0.84, mouth: "tight", blush: 0.7 },
  worried:    { lid: 0, low: 0, brow: [-0.95, 0.3], browUp: 0.45, eye: 1.08, eyeM: 1.25, iris: 0.86, mouth: "wavy", blush: 0.5, hd: 6 },
  scared:     { lid: 0, low: 0, brow: [-1.25, 0.3], browUp: 0.75, eye: 1.26, eyeM: 1.65, iris: 0.6, mouth: "quiver", blush: 0.3, hd: 18, turn: 0.1 },
  flinch:     { lid: 0.9, low: 0.5, brow: [0.75, -0.55], browUp: -0.05, eye: 1, eyeM: 1.2, iris: 1, closed: "squeeze", mouth: "grit", blush: 0.45, turn: 0.5, hd: 20 },
  ashamed:    { lid: 0.58, low: 0, brow: [-1.0, 0.5], browUp: 0.0, eye: 1, iris: 1, down: 1, mouth: "shamed", blush: 1, turn: 0.45, hd: 22 },
  pained:     { lid: 0.72, lidR: 0.3, low: 0.3, brow: [0.75, -0.2], browR: [0.4, -0.55], browUp: -0.1, eye: 1, iris: 0.9, mouth: "grit", sweat: 3, blush: 0.2, hd: 8 },
  tearful:    { lid: 0.2, low: 0.1, brow: [-1.2, 0.4], browUp: 0.2, eye: 1.08, eyeM: 1.3, iris: 1.08, wet: true, mouth: "tremble", tears: "held", blush: 1, hd: 6 },
  relieved:   { lid: 0.88, low: 0.2, brow: [-0.4, 0.1], browUp: 0.5, eye: 1, iris: 1, closed: "soft", mouth: "exhale", blush: 0.85, hd: 6 },
  determined: { lid: 0.16, low: 0.12, brow: [0.62, -0.1], browUp: -0.2, eye: 1, iris: 1, mouth: "set", blush: 0.5 },
};

export const faceOf = (e: Expr): Face => FACE[e];
/** how far the head drops into the shoulders for an expression (units) */
export const headDrop = (e: Expr) => FACE[e].hd ?? 0;

const MOUTH_IN = "#5c1a2a", TONGUE = "#e2707a", WATER = "#bfe8ff", BLUE = "#6cc4f5";

/** eye opening: an almond whose top edge comes down with the lid */
const almond = (x: number, y: number, w: number, h: number, lid: number, low: number) => {
  const p = new Path2D(), top = lerp(y - h * 1.3, y + h * 0.55, lid), bot = lerp(y + h * 1.25, y + h * 0.5, low);
  p.moveTo(x - w, y + h * 0.08);
  p.bezierCurveTo(x - w * 0.66, top, x + w * 0.66, top, x + w, y + h * 0.08);
  p.bezierCurveTo(x + w * 0.6, bot, x - w * 0.6, bot, x - w, y + h * 0.08);
  p.closePath();
  return { p, top, bot };
};

/** two bold lash flicks at the outer corner */
const lashes = (g: G, spec: Spec, x: number, y: number, side: number, w: number, h: number, a = 1) => {
  if (!spec.female) return;
  const cx = x + side * w, L = (spec.child ? 17 : 15) * a;
  stroke(g, [[cx - side * 3, y - h * 0.02], [cx + side * L, y - h * 0.3 * a]], spec.ink * 0.62);
  stroke(g, [[cx - side * w * 0.2, y - h * 0.42], [cx + side * L * 0.5, y - h * 0.74]], spec.ink * 0.56);
};

const heldTear = (g: G, x: number, y: number, w: number) => {
  const p = new Path2D();
  p.moveTo(x, y - w * 1.6);
  p.bezierCurveTo(x + w * 0.2, y - w * 0.7, x + w, y - w * 0.3, x + w * 0.9, y + w * 0.35);
  p.bezierCurveTo(x + w * 0.7, y + w * 1.05, x - w * 0.7, y + w * 1.05, x - w * 0.9, y + w * 0.35);
  p.bezierCurveTo(x - w, y - w * 0.3, x - w * 0.2, y - w * 0.7, x, y - w * 1.6);
  p.closePath();
  shape(g, p, BLUE, 5);
  stroke(g, [[x - w * 0.36, y - w * 0.1], [x - w * 0.4, y + w * 0.42]], 4, "#e6f7ff");
};

/** the eye scale of a face for this character */
const eyeK = (spec: Spec, F: Face) => (spec.female || spec.child ? F.eye : F.eyeM ?? F.eye);

const eye = (g: G, spec: Spec, x: number, y: number, side: -1 | 1, F: Face, lid: number, low: number, look: number) => {
  const big = eyeK(spec, F), w = spec.eyeW * (1 + (big - 1) * 0.8), h = spec.eyeH * big, ink = spec.ink;
  const mark = Math.max(ink * 1.05, 6);
  if (F.closed === "arc") { // ^ ^ happy
    bend(g, [x - w * 0.98, y + h * 0.35], [x, y - h * 1.15], [x + w * 0.98, y + h * 0.35], mark * 1.1);
    lashes(g, spec, x, y, side, w, h);
    return;
  }
  if (F.closed === "squeeze") { // > < eyes shut tight, wrinkles at the outer corner
    const xi = x - side * w * 0.95, xo = x + side * w * 1.02, yo = h * (spec.child ? 0.72 : 1.0);
    const p = new Path2D();
    p.moveTo(xo, y - yo); p.lineTo(xi, y + h * 0.1); p.lineTo(xo, y + yo);
    line(g, p, mark * 1.2);
    return;
  }
  if (F.closed === "cry") { // tight arcs bowed down, cheeks pushed up, crow's-feet
    bend(g, [x - w * 1.02, y - h * 0.15], [x, y + h * 1.2], [x + w * 1.02, y - h * 0.15], mark * 1.25);
    lashes(g, spec, x, y, side, w, h, 0.9);
    return;
  }
  if (F.closed === "soft" || lid >= 0.82) { // relaxed closed eyes, bowed down
    bend(g, [x - w, y - h * 0.05], [x, y + h * 0.95], [x + w, y - h * 0.05], mark * 1.05);
    lashes(g, spec, x, y, side, w, h, 0.8);
    return;
  }
  const A = almond(x, y, w, h, lid, low);
  fill(g, A.p, WHITE);
  clipped(g, A.p, () => {
    const small = !spec.female && !spec.child;
    const ir = Math.min(h * (small ? 1.0 : 0.94), w * 0.8) * F.iris, down = F.down ?? 0;
    const ix = x + look * w * 0.36, iy = y + h * 0.04 + (lid > 0.3 ? h * 0.12 : 0) + down * h * 0.45;
    shape(g, oval(ix, iy, ir, ir), spec.iris, ink * (small ? 0.4 : 0.5));
    disc(g, ix, iy, ir * (small ? 0.6 : 0.54), INK);
    // catchlights: one big, one small low on the other side
    disc(g, ix + ir * 0.36, iy - ir * 0.36, ir * (spec.child ? 0.34 : 0.29) * (F.wet ? 1.25 : 1), WHITE);
    if (!small) disc(g, ix - ir * 0.42, iy + ir * 0.42, ir * (F.wet ? 0.24 : 0.15), WHITE);
    if (F.wet) { // a water line along the lower lid
      const wl = new Path2D();
      wl.moveTo(x - w * 1.1, y + h * 0.6); wl.quadraticCurveTo(x, y + h * 0.18, x + w * 1.1, y + h * 0.6);
      wl.lineTo(x + w * 1.1, y + h * 2); wl.lineTo(x - w * 1.1, y + h * 2); wl.closePath();
      g.save(); g.globalAlpha = 0.72; fill(g, wl, WATER); g.restore();
    }
  });
  line(g, A.p, ink * 0.42);
  // the upper lid is the heavy line
  const lidLine = new Path2D();
  lidLine.moveTo(x - w, y + h * 0.08);
  lidLine.bezierCurveTo(x - w * 0.66, A.top, x + w * 0.66, A.top, x + w, y + h * 0.08);
  line(g, lidLine, ink * (spec.female ? 0.95 : 0.85));
  lashes(g, spec, x, y, side, w, h);
};

/** a thick tapered brow from the inner to the outer end, round at the inner end */
const brow = (g: G, a: P, b: P, w: number, col: string) => {
  const p = new Path2D(), mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2 - w * 0.4;
  p.moveTo(a[0], a[1] - w * 0.4);
  p.quadraticCurveTo(mx, my - w * 0.6, b[0], b[1] - w * 0.12);
  p.quadraticCurveTo(mx, my + w * 0.6, a[0], a[1] + w * 0.4);
  p.closePath();
  shape(g, p, col, 0);
  line(g, p, w * 0.28, col);
};

/** open mouth: flat top, round bottom, a teeth band and a tongue */
const dMouth = (g: G, spec: Spec, x: number, y: number, w: number, h: number, teeth = true, tongue = true) => {
  const p = new Path2D();
  p.moveTo(x - w, y);
  p.quadraticCurveTo(x, y + h * 0.18, x + w, y);
  p.bezierCurveTo(x + w * 0.82, y + h * 1.3, x - w * 0.82, y + h * 1.3, x - w, y);
  p.closePath();
  fill(g, p, MOUTH_IN);
  clipped(g, p, () => {
    if (teeth) fill(g, oval(x, y - h * 0.02, w * 0.92, h * 0.3), WHITE);
    if (tongue) fill(g, oval(x, y + h * 0.98, w * 0.6, h * 0.34), TONGUE);
  });
  line(g, p, spec.ink * 0.55);
};

/** an unhappy open mouth: arched top, corners pulled down, flatter bottom; teeth on top when `teeth`, a tongue when wide */
const uMouth = (g: G, x: number, y: number, w: number, h: number, u: number, lw: number, teeth: boolean) => {
  const p = blob([[x - w, y + h * 0.42], [x - w * 0.55, y - h * 0.38], [x, y - h * 0.52], [x + w * 0.55, y - h * 0.38], [x + w, y + h * 0.42], [x + w * 0.5, y + h * 0.46], [x, y + h * 0.4], [x - w * 0.5, y + h * 0.46]]);
  fill(g, p, MOUTH_IN);
  clipped(g, p, () => {
    if (h > 26 * u) fill(g, oval(x, y + h * 0.5, w * 0.5, h * 0.24), TONGUE);
    if (teeth) line(g, blob([[x - w * 0.62, y - h * 0.16], [x, y - h * 0.44], [x + w * 0.62, y - h * 0.16]], false), h * 0.26, WHITE);
  });
  line(g, p, lw);
};
const mouth = (g: G, spec: Spec, kind: MouthK, x: number, y: number, W: number, talk: 0 | 1 | 2, narrow = 1) => {
  const u = (W / (spec.child ? 285 : 226)) * narrow, lw = spec.ink * 0.78;
  const open = talk === 2 ? 1 : 0.52, big = talk === 2;
  if (kind === "o" || kind === "exhale") {
    const ex = kind === "exhale", k = 1 + talk * 0.16, kh = ex ? 1 + talk * 0.42 : k;
    shape(g, oval(x, y + (ex ? 4 : 12) * u, (ex ? 19 : 19) * u * k, (ex ? 12 : 26) * u * kh), MOUTH_IN, lw);
    if (ex) for (const s of [-1, 1]) bend(g, [x + s * 38 * u, y - 7 * u], [x + s * 36 * u, y + 3 * u], [x + s * 29 * u, y + 6 * u], lw * 0.6);
    return;
  }
  if (talk) {
    if (kind === "grin" || kind === "smile" || kind === "soft" || kind === "smirk") dMouth(g, spec, x, y - 9 * u, (kind === "grin" ? 40 : 31) * u, (big ? 38 : 22) * u);
    else if (kind === "tight" || kind === "set" || kind === "grit") uMouth(g, x, y + 3 * u, (kind === "grit" ? 36 : 31) * u, (big ? 40 : 24) * u, u, lw, true);
    else if (kind === "wail") uMouth(g, x, y + 8 * u, 37 * u, (big ? 54 : 38) * u, u, lw, false);
    else if (kind === "tremble") uMouth(g, x, y + 3 * u, 29 * u, (big ? 38 : 23) * u, u, lw, false);
    else if (kind === "quiver") shape(g, oval(x, y + 4 * u, (22 + 5 * open) * u, (9 + 19 * (big ? 1 : 0.4)) * u), MOUTH_IN, lw);
    else shape(g, oval(x, y + 2 * u, (17 + 6 * open) * u, (7 + 17 * (big ? 1 : 0.35)) * u), MOUTH_IN, lw);
    return;
  }
  switch (kind) {
    case "flat": stroke(g, [[x - 21 * u, y], [x + 21 * u, y]], lw); break;
    case "down": bend(g, [x - 21 * u, y + 7 * u], [x, y - 7 * u], [x + 21 * u, y + 6 * u], lw); break;
    case "smile": bend(g, [x - 32 * u, y - 8 * u], [x, y + 28 * u], [x + 32 * u, y - 8 * u], lw); break;
    case "soft": bend(g, [x - 24 * u, y - 2 * u], [x, y + 15 * u], [x + 24 * u, y - 2 * u], lw); break;
    case "grin": dMouth(g, spec, x, y - 9 * u, 42 * u, 31 * u); break;
    case "smirk": bend(g, [x - 30 * u, y - 2 * u], [x + 4 * u, y + 20 * u], [x + 32 * u, y - 12 * u], lw); stroke(g, [[x + 32 * u, y - 12 * u], [x + 36 * u, y - 20 * u]], lw * 0.7); break;
    case "frown": bend(g, [x - 26 * u, y + 11 * u], [x, y - 15 * u], [x + 26 * u, y + 11 * u], lw); break;
    case "tight": bend(g, [x - 27 * u, y + 9 * u], [x, y - 8 * u], [x + 27 * u, y + 9 * u], lw * 1.15); break;
    case "skew": bend(g, [x - 22 * u, y + 3 * u], [x + 2 * u, y + 4 * u], [x + 25 * u, y - 8 * u], lw); break;
    case "wavy": {
      const p = new Path2D();
      p.moveTo(x - 27 * u, y + 5 * u);
      p.bezierCurveTo(x - 17 * u, y - 10 * u, x - 7 * u, y - 5 * u, x, y);
      p.bezierCurveTo(x + 8 * u, y + 7 * u, x + 18 * u, y + 6 * u, x + 27 * u, y - 5 * u);
      line(g, p, lw);
      break;
    }
    case "quiver": { // a tight zigzag, corners down
      const p = new Path2D(), pts: P[] = [[-24, 8], [-17, 1], [-9, 8], [0, 0], [9, 8], [17, 1], [24, 8]];
      pts.forEach(([a, b], i) => (i ? p.lineTo(x + a * u, y + b * u) : p.moveTo(x + a * u, y + b * u)));
      line(g, p, lw);
      break;
    }
    case "grit": { // clenched teeth
      const p = new Path2D();
      p.roundRect(x - 33 * u, y - 14 * u, 66 * u, 27 * u, 9 * u);
      fill(g, p, WHITE);
      stroke(g, [[x - 33 * u, y - 0.5 * u], [x + 33 * u, y - 0.5 * u]], lw * 0.6);
      for (const d of [-16, 0, 16]) stroke(g, [[x + d * u, y - 14 * u], [x + d * u, y + 13 * u]], lw * 0.45);
      line(g, p, lw);
      break;
    }
    case "tremble": {
      const p = new Path2D();
      p.moveTo(x - 29 * u, y + 13 * u);
      p.quadraticCurveTo(x - 21 * u, y - 7 * u, x - 10 * u, y + 2 * u);
      p.quadraticCurveTo(x - 3 * u, y + 10 * u, x + 4 * u, y + 1 * u);
      p.quadraticCurveTo(x + 14 * u, y - 9 * u, x + 29 * u, y + 13 * u);
      line(g, p, lw * 1.1);
      break;
    }
    case "set": {
      const p = new Path2D();
      p.moveTo(x - 26 * u, y + 6 * u); p.lineTo(x - 17 * u, y); p.lineTo(x + 17 * u, y); p.lineTo(x + 26 * u, y + 6 * u);
      line(g, p, lw * 1.2);
      break;
    }
    case "shamed": {
      bend(g, [x - 22 * u, y + 7 * u], [x + 2 * u, y - 4 * u], [x + 23 * u, y + 8 * u], lw);
      break;
    }
    case "wail": {
      const p = new Path2D();
      p.moveTo(x - 33 * u, y + 20 * u);
      p.quadraticCurveTo(x, y - 26 * u, x + 33 * u, y + 20 * u);
      p.quadraticCurveTo(x, y + 4 * u, x - 33 * u, y + 20 * u);
      shape(g, p, MOUTH_IN, lw);
      break;
    }
  }
};

const tear = (g: G, x: number, y0: number, y1: number, w: number) => {
  const p = new Path2D();
  p.moveTo(x - w * 0.4, y0);
  p.bezierCurveTo(x - w * 0.6, lerp(y0, y1, 0.5), x - w, y1 - w, x - w * 0.6, y1);
  p.quadraticCurveTo(x, y1 + w * 0.8, x + w * 0.6, y1);
  p.bezierCurveTo(x + w, y1 - w, x + w * 0.5, lerp(y0, y1, 0.5), x + w * 0.4, y0);
  p.closePath();
  shape(g, p, BLUE, 5);
  stroke(g, [[x - w * 0.18, y0 + 14], [x - w * 0.3, y1 - 10]], 4, "#dff4ff");
};

/** a blush oval: flat in the middle, a short soft edge */
const blush = (g: G, spec: Spec, x: number, y: number, r: number, k: number, flat = 0.62) => {
  const gr = g.createRadialGradient(x, y, 0, x, y, r), a = clamp(k, 0, 1) * 0.62;
  gr.addColorStop(0, alpha(spec.blush, a)); gr.addColorStop(0.7, alpha(spec.blush, a * 0.9)); gr.addColorStop(1, alpha(spec.blush, 0));
  g.save();
  g.translate(x, y); g.scale(1, flat); g.translate(-x, -y);
  disc(g, x, y, r, gr);
  g.restore();
};

/** sweat drops on the forehead and temples (drawn after the hair) */
export const sweatDrops = (g: G, h: Head, dy: number, n: number, k: number) => {
  const spots: [number, number, number][] = [[-0.8, -0.46, 1], [0.78, -0.34, 1.1], [-0.92, 0.1, 0.85], [0.5, -0.74, 0.9], [0.96, 0.14, 0.8]];
  for (const [sx, sy, s] of spots.slice(0, n)) {
    const x = h.cx + sx * h.rx, y = h.cy + dy + sy * h.ry, w = 14 * s * k, hh = 30 * s * k;
    const p = new Path2D();
    p.moveTo(x, y - hh);
    p.bezierCurveTo(x + w * 0.3, y - hh * 0.4, x + w * 1.2, y + hh * 0.1, x + w * 0.7, y + hh * 0.5);
    p.bezierCurveTo(x + w * 0.3, y + hh * 0.85, x - w * 0.3, y + hh * 0.85, x - w * 0.7, y + hh * 0.5);
    p.bezierCurveTo(x - w * 1.2, y + hh * 0.1, x - w * 0.3, y - hh * 0.4, x, y - hh);
    p.closePath();
    shape(g, p, "#8fd8ff", 5);
    stroke(g, [[x - w * 0.34, y + hh * 0.02], [x - w * 0.4, y + hh * 0.44]], 4, "#f0fbff");
  }
};

/** burnt-out eyes hang a little lower in every open-eyed, calm expression */
const wornLid = (spec: Spec, F: Face, lid: number) => (F.closed || eyeK(spec, F) > 1.07 || lid > 0.5 ? lid : lid + spec.worn * 0.2 * (1 - lid));

/** where the brows go: used after the hair, so a raised brow is never lost under a fringe */
export const browsFront = (g: G, spec: Spec, head: Head, st: CardState, dy: number) => {
  const F = FACE[st.expr], turn = F.turn ?? 0, cx = head.cx + turn * spec.faceW * 0.1, ey = head.eyeY + dy;
  const hh = Math.max(spec.eyeH * (spec.child ? 0.72 : 0.9), 25), k = eyeK(spec, F);
  for (const side of [-1, 1] as const) {
    const far = turn > 0 && side > 0 ? 1 - turn * 0.28 : 1, x = cx + side * spec.eyeX * (turn > 0 && side > 0 ? 1 - turn * 0.1 : 1);
    const by = ey - spec.eyeH * (spec.child ? 1.62 : spec.female ? 1.6 : 2.0) - F.browUp * hh * 0.8 - (k - 1) * spec.eyeH * 0.55;
    const [inner, outer] = side > 0 && F.browR ? F.browR : F.brow;
    const w = spec.child ? 36 : Math.max(spec.eyeW, 34), lift = spec.child ? [-3, 3] : [0, 2]; // a child's brows are short, high and open
    brow(g, [x - side * w * 0.86, by + inner * hh + lift[0]], [x + side * w * 1.02 * far, by + outer * hh + lift[1]], spec.browW, spec.brow);
  }
};

export const faceFront = (g: G, spec: Spec, head: Head, st: CardState, dy: number) => {
  const F = FACE[st.expr], W = spec.faceW, ink = spec.ink, ey = head.eyeY + dy, soft = spec.female || spec.child;
  const turn = F.turn ?? 0, cx = head.cx + turn * W * 0.1;
  const k = soft ? F.blush * (spec.child ? 1 : 0.95 - spec.worn * 0.25) : F.blush >= 0.7 ? F.blush * 0.8 : spec.ruddy * 0.5;
  const by = ey + head.ry * (spec.child ? 0.4 : 0.38);
  if (k > 0) for (const s of [-1, 1]) blush(g, spec, cx + s * W * (spec.child ? 0.31 : 0.3), by, W * (spec.child ? 0.125 : 0.115), k);
  if (spec.ruddy) blush(g, spec, cx, ey + head.ry * 0.32, W * 0.1, spec.ruddy, 0.85);
  for (const side of [-1, 1] as const) {
    const far = turn > 0 && side > 0 ? 1 - turn * 0.28 : 1, x = cx + side * spec.eyeX * (turn > 0 && side > 0 ? 1 - turn * 0.1 : 1);
    if (spec.circles) { // tired shadows: one flat crescent UNDER each eye only (never round it: that would read as a black eye)
      const big = eyeK(spec, F), h = spec.eyeH * big, w = spec.eyeW * (1 + (big - 1) * 0.8) * 0.88 * far;
      fill(g, oval(x, ey + (F.closed ? h * 0.6 + 17 : h * 0.9 + (soft ? 2 : 5)), w * (F.closed ? 0.85 : 1), F.closed ? 9 : 17), alpha(soft ? "#a0607f" : "#a04a62", spec.circles * (F.closed ? 0.36 : 0.52)));
    }
    const lid = Math.max(wornLid(spec, F, side > 0 && F.lidR !== undefined ? F.lidR : F.lid), st.blink);
    eye(g, { ...spec, eyeW: spec.eyeW * far }, x, ey, side, F, lid, F.low, st.look);
  }
  // nose: a small hooked line (a tiny button on the child)
  const ny = ey + head.ry * 0.38;
  if (spec.child) bend(g, [cx - 8, ny - 6], [cx, ny + 9], [cx + 9, ny - 6], ink * 0.5);
  else {
    const p = new Path2D(), nh = head.ry * 0.24;
    p.moveTo(cx + 3, ny - nh); p.lineTo(cx - 5, ny - 5); p.quadraticCurveTo(cx - 6, ny + 5, cx + 9, ny + 2);
    line(g, p, ink * 0.52);
  }
  if (spec.lines) for (const s of [-1, 1]) bend(g, [cx + s * 36, ny + 4], [cx + s * 54, ny + 18], [cx + s * 52, ny + 40], ink * 0.42, darken(spec.jaw, 0.4));
  const my = head.cy + head.ry * (spec.child ? 0.7 : 0.67) + dy;
  let mk: MouthK = F.mouth;
  if (spec.grin && mk === "flat") mk = "smirk";
  if (spec.child && mk === "flat") mk = "soft"; // Rosie rests on a tiny smile
  mouth(g, spec, mk, cx, my, W, st.mouth);
  if (st.mouth === 0 && spec.female && !spec.child && ["flat", "soft", "down", "frown", "tremble"].includes(mk)) // a lip under the line
    bend(g, [cx - 12, my + 13], [cx, my + (mk === "soft" ? 20 : 15)], [cx + 12, my + 13], ink * 0.55, spec.lip);
  if (F.tears === "stream") for (const s of [-1, 1]) tear(g, cx + s * (spec.eyeX + 4), ey + spec.eyeH * 0.9, ey + head.ry * 0.82, spec.child ? 21 : 18);
  if (F.tears === "held") { // a held tear on one lower lid, one running down the other cheek
    heldTear(g, cx - spec.eyeX - spec.eyeW * 0.3, ey + spec.eyeH * 1.05 + 14, 14);
    tear(g, cx + spec.eyeX + 6, ey + spec.eyeH * 1.0, ey + head.ry * 0.62, 14);
  }
};

/** profile facing screen-right: one eye, brow, mouth near the front edge (the nose is part of the head contour) */
export const faceSide = (g: G, spec: Spec, head: Head, st: CardState, dy: number) => {
  const F = FACE[st.expr], ey = head.eyeY + dy, x = head.cx + head.rx * 0.5;
  const lid = Math.max(wornLid(spec, F, F.lid), st.blink), k = spec.female || spec.child ? F.blush : F.blush >= 0.7 ? F.blush * 0.7 : spec.ruddy * 0.5;
  const hh = Math.max(spec.eyeH, 24);
  if (k > 0) blush(g, spec, head.cx + head.rx * 0.42, ey + head.ry * 0.34, spec.faceW * 0.12, k);
  if (spec.circles) fill(g, oval(x, ey + spec.eyeH * 1.0, spec.eyeW * 0.6, 17), alpha("#a9708a", spec.circles * 0.4));
  eye(g, { ...spec, eyeW: spec.eyeW * 0.72 }, x, ey, -1, F, lid, F.low, 0.8);
  const by = ey - spec.eyeH * 1.7 - F.browUp * hh;
  brow(g, [x + spec.eyeW * 0.8, by + F.brow[0] * hh], [x - spec.eyeW * 0.8, by + F.brow[1] * hh + 3], spec.browW, spec.brow);
  const mk: MouthK = F.mouth !== "flat" ? F.mouth : spec.grin ? "smirk" : spec.child ? "soft" : "flat";
  mouth(g, spec, mk, head.cx + head.rx * 0.6, head.cy + head.ry * 0.64 + dy, spec.faceW, st.mouth, 0.66);
  if (F.tears === "stream") tear(g, x, ey + spec.eyeH * 1.0, ey + head.ry * 0.78, 13);
  if (F.tears === "held") heldTear(g, x - spec.eyeW * 0.2, ey + spec.eyeH * 1.7, 10);
};
