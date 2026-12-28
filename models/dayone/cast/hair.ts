// Hairpieces: a part behind the head and a part over it, for the front, back and side views. One big silhouette each,
// a hairline, and at most one shine line. Shapes are written relative to the skull (centre cx, cy; radii rx, ry).
// Ben's and Jen's hair follows spec.worn: messy when burnt out, combed / down and shining when healthy.
import { G, P, shape, fill, stroke, bend, blob, oval, poly, darken, clipped, line } from "./draw";
import type { Spec, Head } from "./spec";
import type { CardState } from "./types";

type V = "front" | "back" | "side";
type Pt = P | [number, number, 1];

const frame = (h: Head, dy: number) => {
  const cx = h.cx, cy = h.cy + dy, rx = h.rx, ry = h.ry;
  /** point in skull radii from the centre */
  const q = (x: number, y: number): P => [cx + x * rx, cy + y * ry];
  const c = (x: number, y: number): [number, number, 1] => [cx + x * rx, cy + y * ry, 1];
  return { cx, cy, rx, ry, q, c };
};

/** round bumps along an ellipse arc (curls), degrees */
const bumps = (cx: number, cy: number, rx: number, ry: number, a0: number, a1: number, n: number, out: number): Pt[] => {
  const pts: Pt[] = [], at = (a: number, o: number): P => { const t = (a * Math.PI) / 180; return [cx + (rx + o) * Math.cos(t), cy + (ry + o) * Math.sin(t)]; };
  for (let i = 0; i <= n; i++) {
    const [x, y] = at(a0 + ((a1 - a0) * i) / n, 0);
    pts.push([x, y, 1]);
    if (i < n) for (const f of [0.22, 0.5, 0.78]) pts.push(at(a0 + ((a1 - a0) * (i + f)) / n, out * (f === 0.5 ? 1 : 0.72)));
  }
  return pts;
};

/** Jen's claw clip */
const clip = (g: G, x: number, y: number, a: number, ink: number) => {
  g.save(); g.translate(x, y); g.rotate(a);
  shape(g, blob([[-40, -10, 1], [0, -16], [40, -10, 1], [36, 13, 1], [0, 8], [-36, 13, 1]]), "#f4b63a", ink * 0.75);
  for (const t of [-16, 0, 16]) stroke(g, [[t, -8], [t, 5]], ink * 0.4, "#8a5a12");
  g.restore();
};
/** the hair fanning up out of the clip: ragged when worn, a neat little knot when healthy */
const fan = (f: ReturnType<typeof frame>, worn: number, x = 0, k = 1): Path2D => {
  const { q, c } = f, X = (v: number) => x + v * k;
  return worn > 0.75
    ? blob([c(X(-0.36), -0.86), q(X(-0.66), -0.98), q(X(-0.68), -1.2), c(X(-0.5), -1.24), q(X(-0.36), -1.38), c(X(-0.1), -1.33), q(X(0.14), -1.4), c(X(0.34), -1.29), q(X(0.6), -1.28), c(X(0.58), -1.1), q(X(0.6), -0.94), c(X(0.4), -0.86)])
    : worn > 0.25
      ? blob([c(X(-0.4), -0.86), q(X(-0.56), -1.14), c(X(-0.4), -1.34), q(X(-0.14), -1.26), c(X(0.06), -1.38), q(X(0.24), -1.24), c(X(0.5), -1.28), q(X(0.48), -1.06), c(X(0.4), -0.86)])
      : blob([c(X(-0.36), -0.86), q(X(-0.5), -1.12), q(X(-0.3), -1.34), q(X(0), -1.39), q(X(0.3), -1.34), q(X(0.5), -1.12), c(X(0.36), -0.86)]);
};
/** one of Rosie's low pigtails: k = side, base at the tie, a flicked-out tip */
const tail = (f: ReturnType<typeof frame>, k: number) => {
  const { q, c } = f;
  return blob([c(k * 0.94, 0.34), q(k * 1.24, 0.12), q(k * 1.52, 0.3), q(k * 1.6, 0.66), q(k * 1.5, 0.98), c(k * 1.56, 1.22), q(k * 1.3, 1.17), q(k * 1.1, 0.94), q(k * 1.02, 0.66)]);
};
const TIE = "#ff5b52";
const tie = (g: G, x: number, y: number, r: number, ink: number) => shape(g, oval(x, y, r, r), TIE, ink * 0.75);
const star = (x: number, y: number, r: number, a: number) => {
  const pts: P[] = [];
  for (let i = 0; i < 10; i++) { const t = a + (i * Math.PI) / 5, R = i % 2 ? r * 0.52 : r; pts.push([x + R * Math.sin(t), y - R * Math.cos(t)]); }
  return poly(pts);
};

export const hairBack = (g: G, spec: Spec, head: Head, st: CardState, dy: number) => {
  const f = frame(head, dy), { q, c, cx, cy, rx, ry } = f, v: V = st.view, ink = spec.ink;
  const col = spec.hairC, dark = darken(col, 0.2);
  if (spec.hair === "clip") {
    if (v === "front") {
      if (spec.worn < 0.25) // healthy: half up, the rest falls to the shoulders
        shape(g, blob([q(0, -1.1), q(0.96, -0.72), q(1.2, 0.1), q(1.24, 0.9), c(1.14, 1.5), q(0.6, 1.36), q(-0.6, 1.36), c(-1.14, 1.5), q(-1.24, 0.9), q(-1.2, 0.1), q(-0.96, -0.72)]), dark, ink);
      shape(g, fan(f, spec.worn), dark, ink);
    } else if (v === "side") {
      if (spec.worn < 0.25) shape(g, blob([q(0.1, -1.1), q(-0.95, -0.76), q(-1.22, 0.2), c(-1.2, 1.5), q(-0.5, 1.4), q(-0.1, 0.4), q(0.2, -0.4)]), dark, ink);
      shape(g, fan(f, spec.worn, -0.52), dark, ink);
    }
  } else if (spec.hair === "pigtails" && v !== "back") {
    for (const k of v === "side" ? [-1] : [-1, 1]) {
      const p = v === "side" ? blob([c(-0.62, 0.42), q(-0.95, 0.3), q(-1.2, 0.6), q(-1.2, 1.0), c(-1.36, 1.36), q(-1.0, 1.28), q(-0.76, 1.02), q(-0.64, 0.7)]) : tail(f, k);
      shape(g, p, col, ink);
      if (v === "front") bend(g, q(k * 1.3, 0.36), q(k * 1.44, 0.5), q(k * 1.42, 0.78), ink * 0.7, spec.hairHi);
    }
  } else if (spec.hair === "curls" && v !== "back") {
    shape(g, blob(bumps(cx - (v === "side" ? rx * 0.18 : 0), cy - ry * 0.12, rx * 1.12, ry * 1.0, 142, 398, 11, 17)), dark, ink);
  } else if (spec.hair === "long") {
    if (v === "front") shape(g, blob([q(0, -1.16), q(1.08, -0.6), q(1.18, 0.5), c(1.14, 1.6), q(0.5, 1.56), q(-0.5, 1.56), c(-1.14, 1.6), q(-1.18, 0.5), q(-1.08, -0.6)]), dark, ink);
    else if (v === "side") shape(g, blob([q(0.2, -1.16), q(-1.0, -0.76), q(-1.2, 0.3), c(-1.22, 1.6), q(-0.4, 1.5), q(0, 0.3), q(0.3, -0.5)]), dark, ink);
  }
};

export const hairFront = (g: G, spec: Spec, head: Head, st: CardState, dy: number) => {
  const f = frame(head, dy), { q, c, cx, cy, rx, ry } = f, v: V = st.view, ink = spec.ink;
  const col = spec.hairC, hi = spec.hairHi, worn = spec.worn;
  const shine = (a: P, k: P, b: P) => bend(g, a, k, b, ink * 0.8, hi);
  /** the hair over the temples in another colour (Ben's grey sides): one flat shape inside the hair */
  const sides = (p: Path2D, polys: P[][]) => { if (spec.grey) { clipped(g, p, () => { for (const o of polys) fill(g, poly(o), spec.grey!); }); line(g, p, ink); } };

  if (v === "back") {
    if (spec.hair === "long" || (spec.hair === "clip" && worn < 0.25)) {
      shape(g, blob([q(0, -1.12), q(0.98, -0.66), q(1.16, 0.3), c(1.12, 1.5), q(0, 1.42), c(-1.12, 1.5), q(-1.16, 0.3), q(-0.98, -0.66)]), col, ink);
      shine(q(-0.6, -0.6), q(-0.82, 0), q(-0.74, 0.8));
    } else if (spec.hair === "curls") {
      shape(g, blob(bumps(cx, cy - ry * 0.12, rx * 1.12, ry * 1.0, 90, 450, 14, 17)), col, ink);
    } else if (spec.hair === "clip") {
      shape(g, blob([q(0, -1.08), q(0.82, -0.84), q(1.08, -0.1), q(0.9, 0.5), c(0.5, 0.84), q(0, 0.76), c(-0.5, 0.84), q(-0.9, 0.5), q(-1.08, -0.1), q(-0.82, -0.84)]), col, ink);
    } else if (spec.hair === "pigtails") {
      for (const k of [-1, 1]) { shape(g, tail(f, k), col, ink); }
      shape(g, blob([q(0, -1.08), q(0.84, -0.84), q(1.09, -0.05), q(0.98, 0.46), c(0.7, 0.72), q(0, 0.84), c(-0.7, 0.72), q(-0.98, 0.46), q(-1.09, -0.05), q(-0.84, -0.84)]), col, ink);
      stroke(g, [q(0, -1.02), q(0, 0.8)], ink * 0.55, darken(col, 0.35)); // the parting
      for (const k of [-1, 1]) tie(g, cx + k * rx * 1.02, cy + ry * 0.46, 23, ink);
    } else if (spec.hair === "basecap" || spec.hair === "flatcap") {
      shape(g, blob([c(-1.02, -0.5), q(-1.05, 0.1), q(-0.86, 0.6), c(-0.56, 0.8), q(0, 0.72), c(0.56, 0.8), q(0.86, 0.6), q(1.05, 0.1), c(1.02, -0.5)]), col, ink);
      cap(g, spec, head, dy, v);
    } else { // short, crop
      const p = blob([q(0, -1.11), q(0.78, -0.88), q(1.08, -0.12), q(0.92, 0.5), c(0.6, 0.76), q(0, 0.68), c(-0.6, 0.76), q(-0.92, 0.5), q(-1.08, -0.12), q(-0.78, -0.88)]);
      shape(g, p, col, ink);
      sides(p, [-1, 1].map((k) => [q(k * 1.3, -0.24), q(k * 0.86, -0.18), q(k * 0.62, 0.34), q(k * 0.4, 1.0), q(k * 1.3, 1.0)]));
    }
    if (spec.hair === "clip") {
      shape(g, fan(f, worn), col, ink);
      clip(g, cx, cy - ry * 0.88, 0, ink);
    }
    return;
  }

  if (v === "side") {
    switch (spec.hair) {
      case "short": {
        const p = blob([c(-0.86, 0.5), q(-1.08, 0.0), q(-0.96, -0.72), q(-0.36, -1.1), q(0.36, -1.12), q(0.84, -0.94), c(1.02, -0.5), q(0.5, -0.56), c(0.16, -0.4), c(0.06, 0.06), c(-0.16, 0.06), q(-0.34, 0.3)]);
        shape(g, p, col, ink);
        sides(p, [[q(0.2, -0.12), q(-0.5, -0.2), q(-1.3, 0.0), q(-1.3, 0.8), q(0.2, 0.8)]]);
        break;
      }
      case "clip":
        shape(g, blob([c(0.98, -0.42), q(0.72, -0.94), q(-0.06, -1.1), q(-0.88, -0.84), q(-1.09, -0.1), c(-0.72, 0.44), q(-0.3, 0.12), q(-0.06, -0.26), q(0.42, -0.52)]), col, ink);
        shape(g, blob([c(-0.02, -0.5), q(0.14, -0.1), q(0.1, 0.4), c(-0.06, 0.86), q(-0.14, 0.4), q(-0.24, -0.1)]), col, ink * 0.8);
        clip(g, cx - rx * 0.52, cy - ry * 0.9, -0.5, ink);
        break;
      case "pigtails":
        shape(g, blob([c(1.02, -0.36), q(0.8, -0.84), q(0.02, -1.09), q(-0.86, -0.78), q(-1.09, 0.0), q(-0.96, 0.5), c(-0.62, 0.62), q(-0.36, 0.2), q(-0.1, -0.2), c(0.2, -0.26), q(0.46, -0.24), c(0.66, -0.4), q(0.86, -0.3)]), col, ink);
        tie(g, cx - rx * 0.74, cy + ry * 0.5, 23, ink);
        break;
      case "basecap": case "flatcap":
        shape(g, blob([c(-0.78, 0.6), q(-1.05, 0.1), c(-1.0, -0.44), c(0.04, -0.44), c(-0.02, 0.06), c(-0.2, 0.06), q(-0.4, 0.34)]), col, ink);
        cap(g, spec, head, dy, v);
        break;
      case "curls":
        shape(g, blob([...bumps(cx - rx * 0.08, cy - ry * 0.24, rx * 0.96, ry * 0.8, 200, 335, 7, 15), q(0.42, -0.42), q(0.06, -0.3), q(-0.2, 0.0), c(-0.5, 0.36)]), col, ink);
        break;
      default: // long, crop
        shape(g, blob([c(-0.86, 0.5), q(-1.06, -0.1), q(-0.94, -0.76), q(0, -1.12), q(0.8, -0.9), c(1.0, -0.44), q(0.46, -0.58), q(0.04, -0.38), c(-0.04, 0.06), c(-0.2, 0.06), q(-0.4, 0.34)]), col, ink);
    }
    return;
  }

  // ---- front ----
  switch (spec.hair) {
    case "short": {
      const p = worn > 0.75
        // burnt out: slept on, standing up in chunks, a lock fallen over the forehead, the corners receding
        ? blob([c(-1.04, 0.06), q(-1.12, -0.4), q(-0.98, -0.74), c(-1.0, -0.98), q(-0.7, -0.96), c(-0.52, -1.14), q(-0.24, -1.05), c(0.04, -1.16), q(0.3, -1.04), c(0.66, -1.12), q(0.86, -0.86), q(1.12, -0.4), c(1.04, 0.06), c(0.9, 0.02),
          q(0.88, -0.3), c(0.72, -0.6), q(0.36, -0.62), c(0.16, -0.36), q(0.02, -0.56), c(-0.2, -0.42), q(-0.36, -0.62), c(-0.74, -0.58), q(-0.88, -0.3), c(-0.9, 0.02)])
        : worn > 0.25
          ? blob([c(-1.03, 0.04), q(-1.1, -0.42), q(-0.84, -0.9), c(-0.4, -1.1), q(-0.1, -1.06), c(0.3, -1.14), q(0.84, -0.88), q(1.1, -0.42), c(1.03, 0.04), c(0.9, 0.0), q(0.88, -0.3), c(0.72, -0.56), q(0.2, -0.6), c(-0.16, -0.48), q(-0.4, -0.6), c(-0.74, -0.54), q(-0.88, -0.3), c(-0.9, 0.0)])
          // healthy: combed up and over to one side
          : blob([c(-1.02, 0.0), q(-1.09, -0.42), q(-0.84, -0.88), q(-0.3, -1.13), q(0.36, -1.14), q(0.88, -0.88), q(1.09, -0.42), c(1.02, 0.0), c(0.91, -0.04), q(0.88, -0.34), c(0.74, -0.54), q(0.1, -0.52), c(-0.5, -0.74), q(-0.76, -0.56), q(-0.89, -0.32), c(-0.91, -0.04)]);
      shape(g, p, col, ink);
      sides(p, [-1, 1].map((k) => [q(k * 1.4, -0.42), q(k * 0.94, -0.46), q(k * 0.78, -0.26), q(k * 0.78, 0.3), q(k * 1.4, 0.3)]));
      if (worn < 0.25) shine(q(-0.34, -0.88), q(0.2, -0.98), q(0.6, -0.8));
      break;
    }
    case "clip": {
      const m = worn > 0.25;
      if (worn > 0.75) // a lock across the forehead that slipped out of the clip (its root sits under the hair)
        shape(g, blob([c(0.14, -0.9), q(0.02, -0.56), q(-0.1, -0.28), c(-0.04, 0.08), q(0.1, -0.18), q(0.26, -0.42), c(0.44, -0.86)]), col, ink * 0.8);
      shape(g, blob([c(-1.0, 0.1), q(-1.09, -0.4), q(-0.8, -0.86), q(0, -1.09), q(0.8, -0.86), q(1.09, -0.4), c(1.0, 0.1), q(0.9, -0.24), q(0.66, -0.52), c(0.26, -0.78), q(-0.3, -0.58), q(-0.8, -0.34), c(-0.94, 0.0)]), col, ink);
      // the strands framing the face: long and loose when worn, short and curled in when healthy
      const lock = (s: number, len: number, out: number) => shape(g, blob([c(s * 0.84, -0.4), q(s * 1.06, -0.2), q(s * (1.06 + out), len * 0.5), c(s * (0.92 + out * 2.4), len), q(s * (0.92 + out * 0.4), len * 0.52), q(s * 0.86, 0.02)]), col, ink * 0.85);
      if (m) {
        lock(-1, worn > 0.75 ? 1.16 : 0.96, 0.05); lock(1, 0.98, 0.09);
      } else { lock(-1, 0.74, 0.02); lock(1, 0.74, 0.02); shine(q(-0.62, -0.62), q(-0.36, -0.86), q(0.0, -0.92)); }
      clip(g, cx + rx * 0.02, cy - ry * 1.03, worn > 0.75 ? 0.2 : 0, ink);
      break;
    }
    case "pigtails": { // Rosie: a round cap, a chunky fringe, a star clip, low pigtails tied at the jaw
      shape(g, blob([c(-0.94, 0.42), q(-1.07, 0.1), q(-1.09, -0.34), q(-0.8, -0.86), q(0, -1.09), q(0.8, -0.86), q(1.09, -0.34), q(1.07, 0.1), c(0.94, 0.42), q(0.93, 0.06), c(0.88, -0.3),
        q(0.72, -0.3), c(0.5, -0.52), q(0.2, -0.3), q(-0.06, -0.32), c(-0.3, -0.56), q(-0.56, -0.3), c(-0.86, -0.3), q(-0.93, 0.06)]), col, ink);
      shine(q(-0.56, -0.68), q(-0.26, -0.9), q(0.16, -0.9));
      for (const k of [-1, 1]) tie(g, cx + k * rx * 1.05, cy + ry * 0.45, 23, ink);
      shape(g, star(cx + rx * 0.66, cy - ry * 0.54, 31, 0.25), "#ffd93b", ink * 0.7);
      break;
    }
    case "basecap": case "flatcap": {
      for (const s of [-1, 1]) shape(g, blob([c(s * 1.03, 0.06), q(s * 1.08, -0.3), c(s * 1.0, -0.5), c(s * 0.84, -0.5), q(s * 0.88, -0.2), c(s * 0.9, 0.04)]), col, ink);
      cap(g, spec, head, dy, v);
      break;
    }
    case "curls": { // Gloria: one cloud of curls, a bumpy hairline
      const top = bumps(cx, cy - ry * 0.18, rx * 1.03, ry * 0.88, 178, 362, 9, 17);
      shape(g, blob([...top, q(0.88, -0.2), c(0.8, -0.36), q(0.56, -0.34), c(0.4, -0.54), q(0.12, -0.44), c(-0.1, -0.56), q(-0.36, -0.38), c(-0.56, -0.48), q(-0.78, -0.28), c(-0.88, -0.1)]), col, ink);
      for (const [x, y] of [[-0.46, -0.76], [0.06, -0.86], [0.52, -0.7]]) bend(g, q(x - 0.12, y + 0.05), q(x, y - 0.13), q(x + 0.12, y + 0.05), ink * 0.6, darken(col, 0.3));
      break;
    }
    case "long":
      shape(g, blob([c(-1.0, 0.2), q(-1.1, -0.46), q(-0.76, -0.94), q(0, -1.15), q(0.76, -0.94), q(1.1, -0.46), c(1.0, 0.2), q(0.88, -0.34), q(0.44, -0.62), c(-0.3, -0.72), q(-0.82, -0.4)]), col, ink);
      break;
    case "crop":
      shape(g, blob([c(-1.02, 0.0), q(-1.08, -0.5), q(-0.7, -0.98), q(0, -1.12), q(0.7, -0.98), q(1.08, -0.5), c(1.02, 0.0), c(0.91, -0.02), q(0.88, -0.36), c(0.7, -0.56), q(0, -0.62), c(-0.7, -0.56), q(-0.88, -0.36), c(-0.91, -0.02)]), col, ink);
      break;
  }
};

/** Ray's baseball cap and the extras' flat cap */
const cap = (g: G, spec: Spec, head: Head, dy: number, v: V) => {
  const { q, c, ry, rx, cx, cy } = frame(head, dy), ink = spec.ink, base = spec.hair === "basecap";
  const col = base ? "#9a5f34" : darken(spec.hairC, 0.1), dk = darken(col, 0.34);
  if (v === "front") {
    shape(g, blob([c(-1.1, -0.4), q(-1.02, -0.82), q(-0.56, base ? -1.1 : -1.02), q(0, -1.12), q(0.56, base ? -1.1 : -1.02), q(1.02, -0.82), c(1.1, -0.4), q(0, -0.56)]), col, ink);
    if (base) shape(g, oval(cx, cy - ry * 0.83, 34, 22), "#efe3c4", ink * 0.6);
    shape(g, blob([c(-1.14, -0.4), q(-0.56, -0.6), q(0, -0.65), q(0.56, -0.6), c(1.14, -0.4), q(0.6, -0.34), q(0, -0.36), q(-0.6, -0.34)]), dk, ink);
  } else if (v === "side") {
    shape(g, blob([c(-1.09, -0.26), q(-1.0, -0.8), q(-0.4, -1.1), q(0.34, -1.1), q(0.88, -0.8), c(1.02, -0.42), q(0.2, -0.4), q(-0.5, -0.32)]), col, ink);
    shape(g, blob([c(0.6, -0.6), q(1.04, -0.62), q(1.46, -0.5), q(1.5, -0.36), q(1.2, -0.32), c(0.7, -0.38)]), dk, ink);
  } else {
    shape(g, blob([c(-1.09, -0.2), q(-1.02, -0.82), q(-0.56, -1.08), q(0, -1.12), q(0.56, -1.08), q(1.02, -0.82), c(1.09, -0.2), q(0, -0.3)]), col, ink);
    if (base) shape(g, blob([c(-0.4, -0.27), q(-0.3, -0.5), q(0, -0.58), q(0.3, -0.5), c(0.4, -0.27), q(0, -0.3)]), spec.hairC, ink * 0.7); // the gap over the strap
  }
  if (base || v === "front") return;
  fill(g, oval(cx, cy - ry * 1.06, rx * 0.06, 5), dk);
};
