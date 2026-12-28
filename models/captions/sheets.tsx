// C-Sheet: model, expression and pose sheets of the cast, one page per frame (the look check of the card drawing).
//   REMOTION_TMP=<abs>/video_1/tmp/remotion/cast ENTRY=video_1/tmp/cast/entry.tsx node scripts/remotion_stills.mjs C-Sheet video_1/tmp/cast/sheet_ 0,1,2 1
import React, { useEffect, useRef, useState } from "react";
import { continueRender, delayRender, useCurrentFrame } from "remotion";
import { drawCard, handAt, CHARS, CardState, Who, Expr, Pose } from "../dayone/cast";

export const SHEET_W = 2400, SHEET_H = 1560;

type Crop = "head" | "feet" | "face";
type Cell = { label: string; state: CardState; crop?: Crop; hands?: boolean; real?: boolean };
type Page = { title: string; cols: number; rows: number; cells: Cell[]; bg?: string; trueHeight?: boolean; rowH?: number[] };

export const card = (who: Who, over: Partial<CardState> = {}): CardState => ({
  who, expr: "neutral", pose: "stand", view: "front", mirror: false, mouth: 0, blink: 0, look: 0, headTilt: 0, arm: 0, phase: 0, light: 0, ...over,
});

export const EXPRS: Expr[] = ["neutral", "tired", "happy", "smile", "soft", "sad", "crying", "shock", "suspicious", "angry", "worried",
  "scared", "flinch", "ashamed", "pained", "tearful", "relieved", "determined"];
export const POSES: Pose[] = ["stand", "arms_crossed", "head_hands", "cry_arm", "offer", "point", "phone", "carry", "hold",
  "work", "stir", "wave", "hands_hips", "sit", "lie", "walk", "run", "hug", "shield", "peek", "cower"];
export const NAME: Record<Who, string> = { ben: "Ben (Frank's body)", jen: "Jen", rosie: "Rosie", ray: "Ray", gloria: "Gloria", extra_a: "Extra A", extra_b: "Extra B", extra_c: "Extra C" };
const PRINCIPALS: Who[] = ["ben", "jen", "rosie"], SUPPORT: Who[] = ["ray", "gloria"], EXTRAS: Who[] = ["extra_a", "extra_b", "extra_c"];
const ALL: Who[] = [...PRINCIPALS, ...SUPPORT, ...EXTRAS];

const lineup = (title: string, whos: Who[]): Page => ({
  title, cols: whos.length * 2, rows: 1, trueHeight: true,
  cells: whos.flatMap((w) => [
    { label: `${NAME[w]}, ${CHARS[w].heightM.toFixed(2)} m`, state: card(w) },
    { label: "back", state: card(w, { view: "back" }) },
  ]),
});
/** model-sheet size: every expression, big */
const exprBig = (who: Who): Page => ({
  title: `${NAME[who]}: all 18 expressions (model-sheet size)`, cols: 6, rows: 3,
  cells: EXPRS.map((e) => ({ label: e, state: card(who, { expr: e }), crop: "head" as const })),
});
/** the real on-screen size of a medium single: the head ~175 px tall (scale 0.6 of the design units) */
const exprReal = (whos: Who[]): Page => ({
  title: `Expressions at the REAL on-screen size (1:1 at 1080p: head about 175 px tall, scale 0.6)`, cols: 9, rows: whos.length * 2,
  cells: whos.flatMap((w) => EXPRS.map((e) => ({ label: `${w} ${e}`, state: card(w, { expr: e }), crop: "face" as const, real: true }))),
});
/** lip flap on every emotion, blinks, looks, tilt */
const mouths = (who: Who): Page => ({
  title: `${NAME[who]}: mouths 0 / 1 / 2 on every emotion, blinks, looks, tilt`, cols: 12, rows: 5,
  cells: [
    ...EXPRS.flatMap((e) => ([0, 1, 2] as const).map((m) => ({ label: `${e} m${m}`, state: card(who, { expr: e, mouth: m }) }))),
    ...[0.25, 0.5, 1].map((b) => ({ label: `blink ${b}`, state: card(who, { blink: b }) })),
    ...([-1, 1] as const).map((l) => ({ label: `look ${l}`, state: card(who, { look: l }) })),
    { label: "tilt 8", state: card(who, { headTilt: 8 }) },
  ].map((c) => ({ ...c, crop: "head" as const })),
});
const poses = (who: Who): Page => ({
  title: `${NAME[who]}: every pose (green dots = handAt)`, cols: 7, rows: 3,
  cells: POSES.map((p) => ({ label: p, state: card(who, { pose: p, arm: ["offer", "point", "wave", "shield"].includes(p) ? 1 : 0, phase: ["walk", "run"].includes(p) ? 0.25 : 0 }), hands: true })),
});
/** arm snap, side and back views, seated variants, story marks, the healthy look */
const extras = (who: Who): Page => {
  const c: [string, Partial<CardState>][] = [
    ["arm 0", { pose: "offer" }], ["arm 0.5", { pose: "offer", arm: 0.5 }], ["arm 1", { pose: "offer", arm: 1 }],
    ["side", { view: "side" }], ["side walk .1", { view: "side", pose: "walk", phase: 0.1 }], ["side walk .6", { view: "side", pose: "walk", phase: 0.6 }], ["side run", { view: "side", pose: "run", phase: 0.3 }],
    ["side sit", { view: "side", pose: "sit" }], ["back walk", { view: "back", pose: "walk", phase: 0.25 }], ["seated + phone", { pose: "phone", seated: true }], ["seated + offer", { pose: "offer", arm: 1, seated: true }],
    ["back seated", { view: "back", pose: "sit" }], ["mirror + tilt 10", { pose: "point", arm: 1, mirror: true, headTilt: 10 }], ["lie, awake", { pose: "lie", awake: true, expr: "worried" }],
  ];
  if (who === "ben") c.push(["shakyHands", { marks: { shakyHands: true }, phase: 0.3 }], ["sweat", { expr: "tired", marks: { sweat: true } }], ["shaky + sweat, hold", { pose: "hold", expr: "pained", marks: { shakyHands: true, sweat: true }, phase: 0.6 }]);
  if (who === "jen") c.push(["bruiseWrist", { marks: { bruiseWrist: true } }], ["bruise, cower", { pose: "cower", expr: "scared", marks: { bruiseWrist: true } }], ["bruise, shield", { pose: "shield", arm: 1, expr: "scared", marks: { bruiseWrist: true } }]);
  if (who === "ben" || who === "jen") c.push(["healthy", { glow: 2 }], ["healthy side", { glow: 2, view: "side" }], ["healthy back", { glow: 2, view: "back" }]);
  return { title: `${NAME[who]}: arm snap, side and back views, seated, story marks`, cols: 7, rows: 3, cells: c.map(([label, o]) => ({ label, state: card(who, o), hands: true })) };
};
const glow: Page = {
  title: "Room to improve: Ben and Jen burnt out (glow 0, now), recovering (1), healthy (2)", cols: 6, rows: 1, trueHeight: true,
  cells: (["ben", "jen"] as Who[]).flatMap((w) => ([["burnt out (now)", 0, "neutral"], ["recovering", 1, "neutral"], ["healthy", 2, "smile"]] as [string, 0 | 1 | 2, Expr][])
    .map(([t, g, e]) => ({ label: `${w}: ${t}`, state: card(w, { glow: g, expr: e }) }))),
};

export const PAGES: Page[] = [
  lineup("Day One: the family, front and back (true relative heights)", PRINCIPALS), glow,        // 0, 1
  lineup("Day One: supporting cast", SUPPORT), lineup("Day One: greyscale extras", EXTRAS),        // 2, 3
  exprReal(PRINCIPALS), exprReal(SUPPORT),                                                          // 4, 5
  ...ALL.map(exprBig), ...ALL.map(poses), ...ALL.map(extras), ...ALL.map(mouths),                  // 6.., 14.., 22.., 30..37 (order of ALL)
];

const paint = (g: CanvasRenderingContext2D, page: Page) => {
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.fillStyle = page.bg ?? "#8d86a6";
  g.fillRect(0, 0, SHEET_W, SHEET_H);
  g.fillStyle = "#ffffff"; g.font = "bold 30px sans-serif"; g.textAlign = "left"; g.textBaseline = "top";
  g.fillText(page.title, 24, 10);
  const top = 50, cw = SHEET_W / page.cols, ch = (SHEET_H - top) / page.rows;
  page.cells.forEach((cell, i) => {
    const x = (i % page.cols) * cw, y = top + Math.floor(i / page.cols) * ch;
    g.save();
    g.beginPath(); g.rect(x, y, cw, ch); g.clip();
    g.strokeStyle = "rgba(255,255,255,0.18)"; g.lineWidth = 2; g.strokeRect(x, y, cw, ch);
    g.fillStyle = "#ffffff"; g.font = cell.real || page.cols > 9 ? "600 20px sans-serif" : "600 24px sans-serif"; g.textAlign = "center";
    g.fillText(cell.label, x + cw / 2, y + ch - (cell.real ? 26 : 34));
    const room = ch - (cell.real ? 28 : 44);
    if (cell.crop) { g.beginPath(); g.rect(x, y, cw, room); g.clip(); } // a cropped figure never covers its label
    if (cell.crop === "face") { // real size: 0.6 px per design unit, the head crop centred in the cell
      const k = 0.6, ux = 300, uy = cell.state.who === "rosie" ? 200 : 175;
      g.translate(x + cw / 2 - ux * k, y + room / 2 - uy * k);
      g.scale(k, k);
    } else if (cell.crop) { // zoom on the head or the feet
      const u = cell.crop === "head" ? [40, 0, 520, 430] : [120, 830, 360, 160];
      const k = Math.min(cw / u[2], room / u[3]);
      g.translate(x + cw / 2 - (u[0] + u[2] / 2) * k, y + 6 - u[1] * k);
      g.scale(k, k);
    } else {
      const full = Math.min(cw / 600, room / 1000);
      const k = page.trueHeight ? Math.min((cw * 1.5) / 600, room / 1000) * (CHARS[cell.state.who].heightM / 1.9) : full;
      const floor = y + (page.trueHeight ? room - (room - Math.min((cw * 1.5) / 600, room / 1000) * 1000) / 2 : room);
      g.translate(x + cw / 2 - 300 * k, floor - 975 * k);
      g.scale(k, k);
    }
    // each card on its own canvas: exactly the pixels a card PNG holds
    const t = g.getTransform(), cv = document.createElement("canvas");
    cv.width = SHEET_W; cv.height = SHEET_H;
    const c = cv.getContext("2d")!;
    c.setTransform(t);
    drawCard(c, cell.state);
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.drawImage(cv, 0, 0);
    if (cell.hands) {
      g.setTransform(t);
      for (const h of ["L", "R"] as const) {
        const [hx, hy] = handAt(cell.state, h);
        g.fillStyle = "#2dff6a"; g.beginPath(); g.arc(hx, hy, 9, 0, Math.PI * 2); g.fill();
      }
    }
    cv.width = cv.height = 0;
    g.restore();
  });
};

export const Sheet: React.FC = () => {
  const f = useCurrentFrame();
  const ref = useRef<HTMLCanvasElement>(null);
  const [handle] = useState(() => delayRender("cast sheet"));
  useEffect(() => {
    paint(ref.current!.getContext("2d")!, PAGES[Math.min(f, PAGES.length - 1)]);
    continueRender(handle);
  }, [f, handle]);
  return <canvas ref={ref} width={SHEET_W} height={SHEET_H} />;
};
