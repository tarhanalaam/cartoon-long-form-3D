// Canvas2D primitives of the card drawing: paths, ink outlines, tubes, colour maths. Everything is in design units
// (600 x 1000). An outline of visible width `ink` is the same for shapes (stroke centred on the path) and tubes.
export type G = CanvasRenderingContext2D;
export type P = [number, number];

export const INK = "#18101c";
export const WHITE = "#ffffff";

const hex2 = (v: number) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0");
export const rgb = (c: string): [number, number, number] => {
  const n = parseInt(c.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
export const mix = (a: string, b: string, t: number) => {
  const A = rgb(a), B = rgb(b);
  return `#${hex2(A[0] + (B[0] - A[0]) * t)}${hex2(A[1] + (B[1] - A[1]) * t)}${hex2(A[2] + (B[2] - A[2]) * t)}`;
};
export const darken = (c: string, k: number) => mix(c, "#140a1c", k);
export const lighten = (c: string, k: number) => mix(c, "#ffffff", k);
/** the same value without the colour (extras) */
export const grey = (c: string) => {
  const [r, g, b] = rgb(c), y = 0.3 * r + 0.55 * g + 0.15 * b;
  return `#${hex2(y)}${hex2(y)}${hex2(y * 1.03)}`;
};
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const lerpP = (a: P, b: P, t: number): P => [lerp(a[0], b[0], t), lerp(a[1], b[1], t)];
export const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

/** straight polygon */
export const poly = (pts: P[], close = true) => {
  const p = new Path2D();
  pts.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y)));
  if (close) p.closePath();
  return p;
};

/** smooth closed curve through the points (Catmull-Rom); a point with a third entry 1 stays a sharp corner */
export const blob = (pts: (P | [number, number, 1])[], close = true) => {
  const p = new Path2D(), n = pts.length;
  const at = (i: number) => (close ? pts[(i + n) % n] : pts[clamp(i, 0, n - 1)]);
  p.moveTo(pts[0][0], pts[0][1]);
  for (let i = 0; i < (close ? n : n - 1); i++) {
    const a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2);
    const k1 = b.length === 3 ? 0 : 1 / 6, k2 = c.length === 3 ? 0 : 1 / 6;
    p.bezierCurveTo(b[0] + (c[0] - a[0]) * k1, b[1] + (c[1] - a[1]) * k1, c[0] - (d[0] - b[0]) * k2, c[1] - (d[1] - b[1]) * k2, c[0], c[1]);
  }
  if (close) p.closePath();
  return p;
};

export const oval = (cx: number, cy: number, rx: number, ry: number, rot = 0) => {
  const p = new Path2D();
  p.ellipse(cx, cy, Math.max(rx, 0.1), Math.max(ry, 0.1), rot, 0, Math.PI * 2);
  return p;
};

/** head contour: a superellipse with its own crown / jaw roundness and a chin taper */
export const headPath = (cx: number, cy: number, rx: number, ry: number, nTop = 2.15, nBot = 2.35, taper = 0.09) => {
  const pts: P[] = [];
  for (let i = 0; i < 96; i++) {
    const t = (i / 96) * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), e = 2 / (s < 0 ? nTop : nBot);
    const X = Math.sign(c) * Math.abs(c) ** e, Y = Math.sign(s) * Math.abs(s) ** e;
    pts.push([cx + rx * X * (1 - taper * Math.max(0, Y) ** 2), cy + ry * Y]);
  }
  return poly(pts);
};

export const fill = (g: G, p: Path2D, col: string | CanvasGradient) => { g.fillStyle = col; g.fill(p); };
export const line = (g: G, p: Path2D, w: number, col: string = INK, cap: CanvasLineCap = "round") => {
  g.strokeStyle = col; g.lineWidth = w; g.lineCap = cap; g.lineJoin = "round"; g.stroke(p);
};
/** filled shape with its outline */
export const shape = (g: G, p: Path2D, col: string | CanvasGradient, ink: number) => { fill(g, p, col); if (ink) line(g, p, ink); };
export const stroke = (g: G, pts: P[], w: number, col: string = INK) => line(g, poly(pts, false), w, col);
/** round bumps along an ellipse arc (curls): starts at angle a0, ends at a1 (degrees), n bumps standing `out` proud */
export const scallop = (p: Path2D, cx: number, cy: number, rx: number, ry: number, a0: number, a1: number, n: number, out: number, start = true) => {
  const at = (deg: number, o: number): P => { const t = (deg * Math.PI) / 180; return [cx + (rx + o) * Math.cos(t), cy + (ry + o) * Math.sin(t)]; };
  const first = at(a0, 0);
  if (start) p.moveTo(first[0], first[1]); else p.lineTo(first[0], first[1]);
  for (let i = 0; i < n; i++) {
    const m = at(a0 + ((a1 - a0) * (i + 0.5)) / n, out * 2.1), e = at(a0 + ((a1 - a0) * (i + 1)) / n, 0);
    p.quadraticCurveTo(m[0], m[1], e[0], e[1]);
  }
  return p;
};
/** a quadratic curve a -> b bent toward k */
export const curve = (a: P, k: P, b: P) => { const p = new Path2D(); p.moveTo(a[0], a[1]); p.quadraticCurveTo(k[0], k[1], b[0], b[1]); return p; };
export const bend = (g: G, a: P, k: P, b: P, w: number, col: string = INK) => line(g, curve(a, k, b), w, col);

/** a limb path: shoulder -> elbow -> hand with a rounded elbow */
export const limbPath = (s: P, e: P, h: P, round = 0.34) => {
  const p = new Path2D(), a = lerpP(e, s, round), b = lerpP(e, h, round);
  p.moveTo(s[0], s[1]); p.lineTo(a[0], a[1]); p.quadraticCurveTo(e[0], e[1], b[0], b[1]); p.lineTo(h[0], h[1]);
  return p;
};
/** thick round-capped tube with an outline */
export const tube = (g: G, p: Path2D, w: number, col: string, ink: number) => {
  line(g, p, w + 2 * ink, INK);
  line(g, p, w, col);
};

export const clipped = (g: G, p: Path2D, draw: () => void) => { g.save(); g.clip(p); draw(); g.restore(); };
export const disc = (g: G, x: number, y: number, r: number, col: string | CanvasGradient) => fill(g, oval(x, y, r, r), col);

/** a trapezoid with rounded corners, centred on c: half width w0 at the top y0, w1 at the bottom y1 */
export const slab = (c: number, y0: number, w0: number, y1: number, w1: number, r0 = 14, r1 = 10) => {
  const p = new Path2D();
  p.moveTo(c, y0);
  p.arcTo(c + w0, y0, c + w1, y1, r0); p.arcTo(c + w1, y1, c - w1, y1, r1);
  p.arcTo(c - w1, y1, c - w0, y0, r1); p.arcTo(c - w0, y0, c, y0, r0);
  p.closePath();
  return p;
};
/** the same colour with an alpha 0..1 */
export const alpha = (c: string, a: number) => c + hex2(a * 255);
