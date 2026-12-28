// The cast sheet as numbers (series/dayone/bible.md): proportions in design units and colours.
// Every figure is 950 units from the top of the hair (y = 25) to the soles (y = 975).
// Look (2026-12-23): big clean shapes, flat fills, thick ink, a warm peach-to-orange skin gradient.
// specOf(who, glow) gives Ben and Jen three states: 0 burnt out, 1 recovering, 2 healthy.
import { grey, mix } from "./draw";
import type { Who } from "./types";

export const TOP = 25, SOLE = 975;

export type Hair = "short" | "clip" | "pigtails" | "basecap" | "curls" | "flatcap" | "long" | "crop";
export type Outfit = "workshirt" | "scrubs" | "jacketdress" | "jacket" | "apron" | "coat" | "frock" | "sweater";
export type Shoe = "boot" | "sneaker" | "clog" | "pump";

export type Spec = {
  ink: number;
  headH: number;   // top of the hair to the chin
  lift: number;    // hair above the skull
  faceW: number;
  neckW: number; neckH: number;
  shX: number;     // shoulder joint from the centre line
  chestW: number;  // torso half width at the shoulders
  waistW: number;  // torso half width at the bottom of the top garment
  torsoB: number;  // y where the top garment ends
  legX: number; legW: number;
  armW: number; handR: number;
  eyeX: number; eyeW: number; eyeH: number;   // eye spacing (half), half width, half height
  female: boolean; child: boolean; ears: boolean;
  skin: string; jaw: string; blush: string;
  hair: Hair; hairC: string; hairHi: string; brow: string; browW: number;
  iris: string; lip: string;
  outfit: Outfit; top: string; trim: string; bottom: string; shoe: Shoe; shoeC: string;
  /** 0 = well .. 1 = burnt out: heavy lids, circles, messy hair, slumped head */
  worn: number;
  /** strength of the one-shape stubble, 0..1 */
  stubble: number;
  /** strength of the shape under the eyes, 0..1 */
  circles: number;
  /** red nose, 0..1 */
  ruddy: number;
  grey?: string;   // hair colour at the sides
  grin?: boolean;
  lines?: boolean; // one laugh line each side
};

const adult = {
  ink: 11.5, headH: 298, lift: 18, neckW: 60, neckH: 50, child: false, handR: 29, legW: 72,
  worn: 0, stubble: 0, circles: 0, ruddy: 0,
};
const woman = { ...adult, female: true, ears: false, faceW: 246, shX: 98, chestW: 92, waistW: 84, torsoB: 610, legX: 41, legW: 68, armW: 50, neckW: 52, eyeX: 58, eyeH: 33, eyeW: 40, browW: 11 };
const man = { ...adult, female: false, ears: true, faceW: 256, shX: 118, chestW: 112, waistW: 108, torsoB: 640, legX: 45, legW: 76, armW: 58, eyeX: 56, eyeW: 29, eyeH: 19, browW: 20 };

const GREY = (s: Spec): Spec => {
  const o = { ...s } as Spec & Record<string, unknown>;
  for (const k of ["skin", "jaw", "blush", "hairC", "hairHi", "brow", "iris", "lip", "top", "trim", "bottom", "shoeC"] as const) o[k] = grey(s[k]);
  return o;
};

export const SPEC: Record<Who, Spec> = {
  // Frank Hale's body: 46, a drinker. Belly, ruddy nose, sallow skin, stubble, messy sandy hair going grey at the sides.
  ben: {
    ...man, shX: 122, chestW: 116, waistW: 128, armW: 60, neckW: 68, neckH: 44, browW: 23,
    skin: "#f1c39b", jaw: "#dd7d52", blush: "#d9483c",
    hair: "short", hairC: "#a47744", hairHi: "#c79a62", grey: "#c4beb6", brow: "#5f3d20",
    iris: "#5b7f8c", lip: "#7a2c28", worn: 1, stubble: 1, circles: 1, ruddy: 1,
    outfit: "workshirt", top: "#d25a24", trim: "#a3a6b0", bottom: "#3d4a63", shoe: "boot", shoeC: "#6b4528",
  },
  // Jen: 38, an ER nurse who has not slept. Pale, dark circles, hair falling out of its clip, sleeves pulled down.
  jen: {
    ...woman, lift: 48, headH: 306, faceW: 244,
    skin: "#f7d3b8", jaw: "#e88f6c", blush: "#e8655a",
    hair: "clip", hairC: "#a86f3c", hairHi: "#cf975c", brow: "#5e3716", browW: 17,
    iris: "#3fa267", lip: "#a5353a", worn: 1, circles: 1,
    outfit: "scrubs", top: "#a4a7b2", trim: "#16a39d", bottom: "#128a88", shoe: "clog", shoeC: "#f4f1ea",
  },
  // Rosie, 6: near-adult head, round face, huge green eyes, honey pigtails. Always the cutest thing in the frame.
  rosie: {
    ...adult, female: true, child: true, ears: true, ink: 15,
    headH: 352, lift: 20, faceW: 338, neckW: 56, neckH: 22, shX: 92, chestW: 86, waistW: 138, torsoB: 780,
    legX: 41, legW: 62, armW: 56, handR: 31, eyeX: 80, eyeW: 52, eyeH: 53, browW: 17,
    skin: "#ffd6b3", jaw: "#f79a70", blush: "#f4574f",
    hair: "pigtails", hairC: "#e2a64c", hairHi: "#f8cf88", brow: "#80480f",
    iris: "#3fb06c", lip: "#b03a3c",
    outfit: "jacketdress", top: "#ffc81f", trim: "#3f8fd6", bottom: "#ffd6b3", shoe: "sneaker", shoeC: "#e8413a",
  },
  // Ray: stocky, ruddy, a loose grin, olive jacket, a worn cap.
  ray: {
    ...man, faceW: 260, shX: 124, chestW: 118, waistW: 124, armW: 60,
    skin: "#eeb68c", jaw: "#d5774f", blush: "#cf4a3e",
    hair: "basecap", hairC: "#a9a9b1", hairHi: "#d4d4da", brow: "#77747c",
    iris: "#4e7a9c", lip: "#7a2c28", stubble: 0.7, ruddy: 1, grin: true,
    outfit: "jacket", top: "#76803a", trim: "#3d3d48", bottom: "#46618a", shoe: "boot", shoeC: "#80592f",
  },
  // Gloria: 60, warm and blunt. Cherry-red apron over a white blouse, grey curls.
  gloria: {
    ...woman, lift: 34, faceW: 250, shX: 104, chestW: 98, waistW: 104, torsoB: 632, eyeW: 37, eyeH: 29, browW: 12,
    skin: "#97603f", jaw: "#793e27", blush: "#c4493a",
    hair: "curls", hairC: "#cfd0da", hairHi: "#f1f1f6", brow: "#e0e0e8",
    iris: "#4a2c16", lip: "#6d1c26", lines: true,
    outfit: "apron", top: "#faf6ee", trim: "#d3203c", bottom: "#3a3a48", shoe: "clog", shoeC: "#2c2c35",
  },
  extra_a: GREY({
    ...man, skin: "#eebc98", jaw: "#c98a68", blush: "#c86a5a", hair: "flatcap", hairC: "#55555c", hairHi: "#6a6a70", brow: "#3a3030",
    iris: "#4a4a4a", lip: "#5a3030", outfit: "coat", top: "#85858f", trim: "#5c5c68", bottom: "#4a4a56", shoe: "boot", shoeC: "#3a3a40",
  }),
  extra_b: GREY({
    ...woman, lift: 22, skin: "#c08a64", jaw: "#93583c", blush: "#a85046", hair: "long", hairC: "#3a302c", hairHi: "#554844", brow: "#2a201c",
    iris: "#3a2a20", lip: "#5a2426", outfit: "frock", top: "#b2b2bc", trim: "#dedee4", bottom: "#b9805a", shoe: "pump", shoeC: "#55555c",
  }),
  extra_c: GREY({
    ...man, skin: "#f6d2b4", jaw: "#d8987a", blush: "#d87868", hair: "crop", hairC: "#94795e", hairHi: "#a8906c", brow: "#5a4232",
    iris: "#506070", lip: "#6a3a34", outfit: "sweater", top: "#62626a", trim: "#a4a4ae", bottom: "#7c7c86", shoe: "boot", shoeC: "#303036",
  }),
};

/** what recovery changes, per step (0 -> 2): colour in the skin, bright eyes, a clean shave, tidy hair, no belly */
const HEALTHY: Partial<Record<Who, Partial<Spec>>> = {
  ben: { skin: "#fdcfa4", jaw: "#f08a57", blush: "#ee6a52", hairC: "#ad7a40", iris: "#3f8fae", worn: 0, stubble: 0, circles: 0, ruddy: 0, chestW: 118, waistW: 108, shX: 124, neckH: 52 },
  jen: { skin: "#ffd9b8", jaw: "#f7946b", blush: "#f25d55", hairC: "#b8763a", hairHi: "#e6aa62", iris: "#2fb56c", lip: "#cf3a45", worn: 0, circles: 0 },
};
const cache = new Map<string, Spec>();
export const specOf = (who: Who, glow: 0 | 1 | 2 = 0): Spec => {
  const h = HEALTHY[who];
  if (!h || !glow) return SPEC[who];
  const key = who + glow, hit = cache.get(key);
  if (hit) return hit;
  const o = { ...SPEC[who] } as Spec & Record<string, unknown>, t = glow / 2;
  for (const [k, v] of Object.entries(h)) {
    const a = (SPEC[who] as unknown as Record<string, unknown>)[k];
    (o as Record<string, unknown>)[k] = typeof v === "number" ? (a as number) + (v - (a as number)) * t : mix(a as string, v as string, t);
  }
  if (glow === 1) o.stubble = SPEC[who].stubble * 0.45;
  cache.set(key, o);
  return o;
};

/** head geometry: skull centre and radii, eye line, chin, shoulder line */
export const headOf = (s: Spec) => {
  const chin = TOP + s.headH, skullTop = TOP + s.lift, ry = (chin - skullTop) / 2, cy = chin - ry, rx = s.faceW / 2;
  return { cx: 300, cy, rx, ry, chin, skullTop, eyeY: cy + ry * (s.child ? 0.16 : 0.1), shY: chin + s.neckH };
};
export type Head = ReturnType<typeof headOf>;
