// Legs and shoes, the outfits (one clothing motif each, flat colours), arms and ball hands, and the story marks that
// live on the body (Ben's shaking hands, Jen's sleeve and bruise).
import { G, P, INK, shape, fill, line, stroke, bend, tube, limbPath, poly, blob, oval, clipped, slab, mix, darken, lerpP } from "./draw";
import type { Rig, Leg, Arm } from "./rig";
import type { CardState } from "./types";

const CREAM = "#fff6e6";
/** dresses leave the legs bare */
const bareLegs = (o: string) => o === "jacketdress" || o === "frock";

// ---------------- legs ----------------
export const legs = (g: G, r: Rig, st: CardState) => {
  const s = r.spec, side = st.view === "side", bare = bareLegs(s.outfit), col = bare ? s.skin : s.bottom;
  for (const [n, k] of [["L", -1], ["R", 1]] as ["L" | "R", -1 | 1][]) {
    const L = r.legs[n], far = side && n === "L", c = far ? darken(col, 0.24) : col;
    const top: P = [L.hip[0], L.hip[1] - 24];
    const path = side ? limbPath(top, L.knee, L.foot, 0.2) : r.sit ? poly([[L.knee[0], L.knee[1]], L.foot], false) : poly([top, [L.hip[0], L.foot[1]]], false);
    line(g, path, s.legW + 2 * s.ink, INK, "butt");
    line(g, path, s.legW, c, "butt");
    if (s.outfit === "jacketdress") { // white socks
      const a = lerpP(L.foot, side || r.sit ? L.knee : [L.foot[0], L.hip[1]], side || r.sit ? 0.42 : 0.24), b: P = side || r.sit ? L.foot : [L.hip[0], L.foot[1]], t: P = side || r.sit ? a : [L.hip[0], a[1]];
      line(g, poly([t, b], false), s.legW, far ? "#cfc8c4" : "#ffffff", "butt");
      stroke(g, [[t[0] - s.legW / 2, t[1]], [t[0] + s.legW / 2, t[1]]], s.ink * 0.6);
    }
    shoe(g, r, st, L, k, side);
  }
};

/** an oval shoe with one sole band */
const shoe = (g: G, r: Rig, st: CardState, L: Leg, k: -1 | 1, side: boolean) => {
  const s = r.spec, back = st.view === "back", far = side && k === -1;
  const rx = side ? s.legW * 0.84 : s.legW * (back ? 0.6 : 0.7), ry = s.shoe === "pump" ? 21 : s.shoe === "boot" ? 28 : 25;
  const x = (side ? L.foot[0] : r.sit ? L.foot[0] : L.hip[0]) + (side ? rx * 0.36 : k * (back ? 2 : 7)), y = 975 - s.ink / 2 - ry - L.lift;
  const c = (col: string) => (far ? darken(col, 0.28) : col);
  g.save();
  g.translate(x, y); g.rotate(side && L.lift > 1 ? 0.35 : 0);
  const body = oval(0, 0, rx, ry);
  fill(g, body, c(s.shoeC));
  const band = s.shoe === "sneaker" ? "#ffffff" : darken(s.shoeC, s.shoe === "clog" ? 0.2 : 0.42);
  clipped(g, body, () => fill(g, poly([[-rx - 4, ry * 0.36], [rx + 4, ry * 0.36], [rx + 4, ry + 8], [-rx - 4, ry + 8]]), c(band)));
  line(g, body, s.ink);
  g.restore();
};

// ---------------- torso ----------------
const stripes = (g: G, y0: number, y1: number, step: number, col: string) => {
  for (let yy = y0; yy < y1; yy += step) fill(g, poly([[0, yy], [600, yy], [600, yy + step / 2], [0, yy + step / 2]]), col);
};
/** an A-line skirt */
const skirt = (c: number, y0: number, w0: number, y1: number, w1: number) => blob([[c - w0, y0, 1], [c + w0, y0, 1], [c + w1, y1 - 6, 1], [c, y1 + 8], [c - w1, y1 - 6, 1]]);

export const torso = (g: G, r: Rig, st: CardState) => {
  const s = r.spec, ink = s.ink, y = r.head.shY + r.dy, tb = s.torsoB + r.dy;
  const side = st.view === "side", front = st.view === "front", back = st.view === "back", c = side ? 296 : 300, K = side ? 0.74 : 1;
  const n = s.neckW / 2;
  /** the top garment: shoulders to `down` below torsoB */
  const top = (down: number, w1 = s.waistW) => slab(c, y - 6, s.chestW * K, tb + down, w1 * K, 20, 8);
  /** an open neckline: a round or V-shaped window of skin (or a tee) */
  const seam = (x0: number, y0: number, x1: number, y1: number, w = 0.7) => stroke(g, [[x0, y0], [x1, y1]], ink * w);

  switch (s.outfit) {
    case "workshirt": { // Ben: an open rust work shirt over a grey tee
      const p = side || s.waistW <= s.chestW + 2 ? top(44) // the drinker's belly is part of the silhouette
        : blob([[c - s.chestW + 6, y - 2, 1], [c + s.chestW - 6, y - 2, 1], [c + s.chestW + 2, y + 90], [c + s.waistW + 4, tb - 70], [c + s.waistW - 4, tb + 40, 1], [c - s.waistW + 4, tb + 40, 1], [c - s.waistW - 4, tb - 70], [c - s.chestW - 2, y + 90]]);
      fill(g, p, s.top);
      clipped(g, p, () => {
        if (front) {
          const bulge = Math.max(0, s.waistW - s.chestW) * 1.6;
          const tee = blob([[c - 48, y - 20, 1], [c + 48, y - 20, 1], [c + 58, y + 100], [c + 60 + bulge, tb - 60], [c + 58, tb + 60, 1], [c - 58, tb + 60, 1], [c - 60 - bulge, tb - 60], [c - 58, y + 100]]);
          shape(g, tee, s.trim, ink * 0.8);
          if (s.worn > 0.75) clipped(g, tee, () => fill(g, blob([[c + 4, y + 118], [c + 30, y + 104], [c + 50, y + 124], [c + 42, y + 156], [c + 20, y + 168], [c - 2, y + 148]]), darken(s.trim, 0.26))); // one old stain
        } else if (side) { fill(g, poly([[c + s.chestW * K - 26, y - 10], [c + 200, y - 10], [c + 200, tb + 60], [c + s.waistW * K - 26, tb + 60]]), s.trim); seam(c + s.chestW * K - 26, y - 10, c + s.waistW * K - 26, tb + 60, 0.7); }
      });
      line(g, p, ink);
      if (front) { fill(g, oval(c, y - 6, n + 5, 28), s.skin); bend(g, [c - n - 6, y - 4], [c, y + 48], [c + n + 6, y - 4], ink * 0.8); }
      break;
    }
    case "scrubs": { // Jen: a long grey cardigan open over teal scrubs with a V-neck
      const p = r.sit && !side ? top(48, s.waistW + 8) : top(92, s.waistW + 14);
      fill(g, p, s.top);
      clipped(g, p, () => {
        if (front) {
          shape(g, poly([[c - 42, y - 20], [c + 42, y - 20], [c + 48, tb + 110], [c - 48, tb + 110]]), s.trim, ink * 0.85);
        } else if (side) { fill(g, poly([[c + s.chestW * K - 24, y - 10], [c + 200, y - 10], [c + 200, tb + 110], [c + s.waistW * K - 12, tb + 110]]), s.trim); seam(c + s.chestW * K - 24, y - 10, c + s.waistW * K - 12, tb + 110); }
      });
      line(g, p, ink);
      if (front) { const v = poly([[c - n - 6, y - 8], [c, y + 62], [c + n + 6, y - 8]], false); fill(g, poly([[c - n, y - 16], [c - n - 5, y - 8], [c, y + 62], [c + n + 5, y - 8], [c + n, y - 16]]), s.skin); line(g, v, ink * 0.8); }
      break;
    }
    case "jacketdress": { // Rosie: a yellow jacket open over a striped dress
      const waist = y + (tb - y) * 0.42, sit = r.sit && !side ? 26 : 0;
      const sk = skirt(c, waist - 10, s.chestW * K, r.sit && side ? r.legs.R.hip[1] + 34 : tb - sit, s.waistW * K * (r.sit && side ? 0.8 : 1));
      fill(g, sk, CREAM);
      clipped(g, sk, () => stripes(g, waist + 14, tb + 30, 54, s.trim));
      line(g, sk, ink);
      const p = slab(c, y - 6, s.chestW * K, waist + 42, (s.chestW + 12) * K, 20, 12);
      fill(g, p, s.top);
      clipped(g, p, () => {
        if (front) {
          const panel = poly([[c - 26, y - 20], [c + 26, y - 20], [c + 36, waist + 70], [c - 36, waist + 70]]);
          fill(g, panel, CREAM);
          clipped(g, panel, () => stripes(g, waist + 14 - 54 * 4, waist + 70, 54, s.trim));
          line(g, panel, ink * 0.8);
        }
      });
      line(g, p, ink);
      break;
    }
    case "jacket": { // Ray: a zipped olive jacket
      const p = top(40);
      fill(g, p, s.top);
      clipped(g, p, () => fill(g, poly([[0, tb + 12], [600, tb + 12], [600, tb + 60], [0, tb + 60]]), darken(s.top, 0.3)));
      line(g, p, ink);
      clipped(g, p, () => seam(0, tb + 12, 600, tb + 12, 0.7));
      if (front) { seam(c, y + 40, c, tb + 40, 0.85); fill(g, poly([[c - n - 2, y - 12], [c + n + 2, y - 12], [c, y + 52]]), s.trim); }
      break;
    }
    case "apron": { // Gloria: a cherry-red bib apron over a white blouse
      shape(g, top(4), s.top, ink);
      if (front) {
        for (const k of [-1, 1]) { stroke(g, [[c + k * (n + 6), y - 2], [c + k * 56, y + 92]], 20 + ink, INK); stroke(g, [[c + k * (n + 6), y - 2], [c + k * 56, y + 92]], 20 - ink * 0.6, s.trim); }
        const hem = r.sit ? 62 : 118;
        shape(g, blob([[c - 68, y + 84, 1], [c + 68, y + 84, 1], [c + 72, y + 150], [c + s.waistW + 6, y + 186, 1], [c + s.waistW + 12, tb + hem, 1], [c - s.waistW - 12, tb + hem, 1], [c - s.waistW - 6, y + 186, 1], [c - 72, y + 150]]), s.trim, ink);
        if (!r.sit) shape(g, slab(c, tb - 6, 50, tb + 56, 46, 4, 14), darken(s.trim, 0.2), ink * 0.7);
      } else if (side) shape(g, blob([[c + 4, y + 86, 1], [c + s.chestW * 0.76, y + 84, 1], [c + s.waistW * 0.86, tb + (r.sit ? 34 : 112), 1], [c - 20, tb + (r.sit ? 40 : 118), 1], [c - 24, y + 190, 1]]), s.trim, ink);
      else { stroke(g, [[c - s.waistW + 4, tb - 42], [c + s.waistW - 4, tb - 42]], 20, s.trim); for (const k of [-1, 1]) shape(g, blob([[c, tb - 42, 1], [c + k * 36, tb - 64], [c + k * 42, tb - 30], [c + k * 20, tb - 26]]), s.trim, ink * 0.7); }
      break;
    }
    case "coat": {
      shape(g, top(74), s.top, ink);
      if (front) { for (const k of [-1, 1]) shape(g, poly([[c + k * (n + 2), y - 8], [c + k * 66, y + 40], [c, y + 128]]), s.trim, ink * 0.75); seam(c, y + 128, c, tb + 74, 0.75); }
      break;
    }
    case "frock": {
      shape(g, skirt(c, tb - 40, s.waistW * K, r.sit ? (side ? r.legs.R.hip[1] + 34 : tb + 84) : tb + 150, (s.waistW + (r.sit && side ? 14 : 44)) * K), s.top, ink);
      shape(g, top(-6), s.top, ink);
      fill(g, poly([[c - s.waistW * K + 5, tb - 34], [c + s.waistW * K - 5, tb - 34], [c + s.waistW * K - 5, tb - 14], [c - s.waistW * K + 5, tb - 14]]), s.trim);
      if (front) { fill(g, oval(c, y - 4, n + 5, 24), s.skin); bend(g, [c - n - 6, y - 4], [c, y + 42], [c + n + 6, y - 4], ink * 0.75); }
      break;
    }
    case "sweater": {
      const p = top(20);
      fill(g, p, s.top);
      clipped(g, p, () => fill(g, poly([[0, y + 104], [600, y + 104], [600, y + 154], [0, y + 154]]), s.trim));
      line(g, p, ink);
      if (front) bend(g, [c - n - 8, y - 4], [c, y + 40], [c + n + 8, y - 4], ink * 0.75);
    }
  }
};

/** seated: the thighs coming toward the lens (front), or the skirt along the thigh (side). Drawn after the torso */
export const lap = (g: G, r: Rig, st: CardState) => {
  const s = r.spec;
  if (!r.sit || st.view === "back") return;
  if (st.view === "side") {
    if (!bareLegs(s.outfit)) return;
    const L = r.legs.R, w = s.legW * 0.8, x0 = L.hip[0] - s.waistW * 0.5, y = L.hip[1] - 8, x1 = L.knee[0] + 26;
    const p = blob([[x0, y - w * 0.62, 1], [x1 - 14, y - w * 0.44], [x1 + 10, y + 4], [x1 + 2, y + w * 0.8, 1], [x0, y + w * 0.8, 1]]);
    fill(g, p, s.outfit === "jacketdress" ? CREAM : s.top);
    if (s.outfit === "jacketdress") clipped(g, p, () => { for (let x = x0 + 20; x < x1 + 20; x += 54) fill(g, poly([[x, y - 90], [x + 27, y - 90], [x + 27, y + 90], [x, y + 90]]), s.trim); });
    line(g, p, s.ink);
    return;
  }
  if (bareLegs(s.outfit)) return;
  for (const [n, k] of [["L", -1], ["R", 1]] as ["L" | "R", -1 | 1][]) { // knee and shin are one shape, the shoe on top
    const L = r.legs[n], w = s.legW * 0.6, w1 = s.legW * 0.5, x = L.knee[0], y0 = L.knee[1] - 44;
    shape(g, blob([[x - w, y0 + 40], [x - w * 0.72, y0 + 5], [x, y0 - 2], [x + w * 0.72, y0 + 5], [x + w, y0 + 40], [L.foot[0] + w1, L.foot[1], 1], [L.foot[0] - w1, L.foot[1], 1]]), s.bottom, s.ink);
    bend(g, [x - w * 0.55, y0 + 78], [x, y0 + 92], [x + w * 0.55, y0 + 78], s.ink * 0.6);
    shoe(g, r, st, L, k, false);
  }
};

/** the neck: a plain rectangle, one soft tone under the chin */
export const neck = (g: G, r: Rig, side: boolean) => {
  const s = r.spec, h = r.head, w = s.neckW * (side ? 0.86 : 1), x = 300 - (side ? 8 : 0), y0 = h.chin - 40 + r.dy + r.hd;
  const p = poly([[x - w / 2, y0], [x + w / 2, y0], [x + w / 2, h.shY + 8 + r.dy], [x - w / 2, h.shY + 8 + r.dy]]);
  fill(g, p, s.skin);
  clipped(g, p, () => fill(g, oval(x, h.chin - 4 + r.dy + r.hd, w * 0.9, 20), mix(s.skin, s.jaw, 0.8)));
  for (const k of [-1, 1]) stroke(g, [[x + (k * w) / 2, y0], [x + (k * w) / 2, h.shY + 4 + r.dy]], s.ink);
};

/** collars and what hangs round the neck (drawn after the torso, before the head) */
export const collar = (g: G, r: Rig, st: CardState) => {
  const s = r.spec, ink = s.ink, y = r.head.shY + r.dy, side = st.view === "side", back = st.view === "back", c = side ? 292 : 300, n = s.neckW / 2;
  const backCollar = (col: string, w: number) => shape(g, slab(c, y - 18, n + w, y + 20, n + w + 6, 12, 12), col, ink);
  if (s.outfit === "workshirt") {
    const dk = darken(s.top, 0.16);
    if (back) return backCollar(dk, 14);
    for (const k of side ? [1] : [-1, 1]) shape(g, poly([[c + k * (n + 2), y - 18], [c + k * (n + 28), y - 6], [c + k * (n + 26), y + 54], [c + k * (n - 2), y + 26]]), dk, ink * 0.9);
  } else if (s.outfit === "scrubs") {
    if (back) return;
    if (side) return;
    const cord = "#2c4a9e"; // the lanyard and a white badge
    for (const k of [-1, 1]) { stroke(g, [[c + k * (n + 4), y - 4], [c, y + 128]], 15, INK); }
    for (const k of [-1, 1]) { stroke(g, [[c + k * (n + 4), y - 4], [c, y + 128]], 7, cord); }
    shape(g, slab(c, y + 122, 29, y + 200, 29, 8, 8), "#ffffff", ink * 0.75);
    fill(g, poly([[c - 24, y + 140], [c + 24, y + 140], [c + 24, y + 156], [c - 24, y + 156]]), cord);
  } else if (s.outfit === "jacketdress") { // the jacket's hood round the neck
    const dk = darken(s.top, 0.12);
    if (back) { shape(g, blob([[c - 62, y - 14], [c, y - 26], [c + 62, y - 14], [c + 52, y + 46], [c, y + 84], [c - 52, y + 46]]), dk, ink); return; }
    if (side) { shape(g, blob([[c - 64, y - 18], [c, y - 24], [c + 40, y - 6], [c + 26, y + 26], [c - 40, y + 40], [c - 76, y + 18]]), dk, ink * 0.9); return; }
    for (const k of [-1, 1]) shape(g, blob([[c + k * 8, y - 12, 1], [c + k * 44, y - 24], [c + k * 70, y - 2], [c + k * 46, y + 30], [c + k * 16, y + 34, 1]]), dk, ink * 0.85);
  } else if (s.outfit === "jacket") {
    const dk = darken(s.top, 0.2);
    if (back) return backCollar(dk, 18);
    for (const k of side ? [1] : [-1, 1]) shape(g, poly([[c + k * (n + 2), y - 34], [c + k * (n + 32), y - 14], [c + k * (n + 30), y + 34], [c, y + 62]]), dk, ink * 0.9);
  } else if (s.outfit === "apron") {
    if (back) { backCollar(s.top, 16); fill(g, slab(c, y - 8, n + 12, y + 9, n + 14, 6, 6), s.trim); return; }
    for (const k of side ? [1] : [-1, 1]) shape(g, poly([[c + k * n, y - 16], [c + k * (n + 26), y - 2], [c + k * (n + 4), y + 34], [c, y + 14]]), s.top, ink * 0.75);
  }
};

// ---------------- arms ----------------
/** a flat-ended band across a limb (a cuff) */
const band = (g: G, a: P, b: P, w: number, col: string, ink: number) => {
  line(g, poly([lerpP(a, b, -0.02), b], false), w + 2 * ink, INK, "butt");
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, t = ink / l;
  line(g, poly([lerpP(a, b, t), lerpP(a, b, 1 - t)], false), w, col, "butt");
};

export const arm = (g: G, r: Rig, st: CardState, a: Arm, name: "L" | "R") => {
  const s = r.spec, ink = s.ink, far = st.view === "side" && name === "L", c = (col: string) => (far ? darken(col, 0.26) : col), w = s.armW;
  const hand = () => shape(g, oval(a.h[0], a.h[1], s.handR, s.handR), c(mix(s.skin, s.jaw, 0.28)), ink);
  const sleeve = (to: P) => tube(g, limbPath(a.s, a.e, to), w, c(s.top), ink);
  const len = Math.hypot(a.h[0] - a.e[0], a.h[1] - a.e[1]) || 1, back = (d: number) => lerpP(a.h, a.e, Math.min(0.9, d / len)); // a point d units before the hand
  if (s.outfit === "scrubs") {
    if (name === "R" && !!st.marks?.bruiseWrist && st.view === "front") { // the sleeve slipped up: the bruise shows
      const end = lerpP(a.e, a.h, 0.3), q = lerpP(a.e, a.h, 0.6);
      tube(g, limbPath(a.s, a.e, a.h), w * 0.78, s.skin, ink);
      g.save(); g.translate(q[0], q[1]); g.rotate(Math.atan2(a.h[1] - a.e[1], a.h[0] - a.e[0]));
      fill(g, oval(0, 0, 22, 14), "#d9b94e"); fill(g, oval(0, 0, 15, 9), "#8a4fa8");
      g.restore();
      hand();
      sleeve(lerpP(a.e, a.h, 0.1));
      band(g, lerpP(a.e, a.h, 0), end, w * 1.08, darken(s.top, 0.2), ink * 0.9);
    } else { // pulled down: the cuff swallows half of the hand
      hand();
      sleeve(back(s.handR * 1.3));
      band(g, back(s.handR * 1.7), back(s.handR * 0.12), w * 1.06, c(darken(s.top, 0.2)), ink * 0.9);
    }
  } else if (s.outfit === "apron") { // short white sleeves, bare forearms
    tube(g, limbPath(a.s, a.e, a.h), w * 0.84, c(s.skin), ink);
    band(g, lerpP(a.s, a.e, 0.3), lerpP(a.s, a.e, 0.9), w * 1.08, c(s.top), ink);
    tube(g, poly([a.s, lerpP(a.s, a.e, 0.4)], false), w * 1.08, c(s.top), ink);
    line(g, poly([a.s, lerpP(a.s, a.e, 0.86)], false), w * 1.08, c(s.top), "butt");
    hand();
  } else {
    const cuffed = s.outfit !== "frock" && s.outfit !== "sweater";
    sleeve(back(s.handR * (cuffed ? 1.9 : 1.05)));
    if (cuffed) band(g, back(s.handR * 2.15), back(s.handR * 0.85), w * 1.0, c(darken(s.top, 0.18)), ink * 0.95);
    hand();
  }
  if (r.tremor >= 0) { // two motion ticks beside a shaking hand
    const dir = name === "L" ? -1 : 1, flip = r.tremor % 2 ? 1 : -1;
    for (const rad of [s.handR + 18, s.handR + 34]) {
      const p = new Path2D(), a0 = (dir > 0 ? -0.55 : Math.PI - 0.55) + flip * 0.12;
      p.arc(a.h[0], a.h[1], rad, a0, a0 + 1.1);
      line(g, p, ink * 0.7);
    }
  }
};

export const extrasOnFace = (g: G, who: CardState["who"], r: Rig, st: CardState, dy: number) => {
  if (who !== "extra_c") return; // glasses
  const s = r.spec, h = r.head, ey = h.eyeY + dy, side = st.view === "side", ink = s.ink, R = 41;
  for (const k of side ? [1] : [-1, 1]) line(g, oval(side ? h.cx + h.rx * 0.5 : h.cx + k * s.eyeX, ey, side ? 30 : R, R), ink * 0.7);
  if (side) stroke(g, [[h.cx + h.rx * 0.26, ey - 4], [h.cx - h.rx * 0.1, ey]], ink * 0.7);
  else stroke(g, [[h.cx - s.eyeX + R, ey - 4], [h.cx + s.eyeX - R, ey - 4]], ink * 0.7);
};
