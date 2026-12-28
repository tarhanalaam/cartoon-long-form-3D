// Runs inside the headless browser: asks the local server for work, draws cast's cards, sends PNGs back (render_cards.mjs).
import { drawCard, handAt, type CardState } from "../cast";
type Job = { i: number; px: number; state: CardState; held: string | null };
const INK = "#1c1418";
const box = (g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number, fill: string, lw = 9) => {
  g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); if (lw) { g.lineWidth = lw; g.strokeStyle = INK; g.stroke(); }
};
/** small things in the hands, in the cards' own ink style (they move with the hands) */
const held = (g: CanvasRenderingContext2D, s: CardState, h: string) => {
  const L = handAt(s, "L"), R = handAt(s, "R"), mx = (L[0] + R[0]) / 2, my = (L[1] + R[1]) / 2;
  g.save(); g.lineJoin = "round"; g.lineCap = "round";
  if (h === "phone") { box(g, mx - 33, my - 74, 66, 112, 12, "#2c3144"); box(g, mx - 20, my - 62, 18, 18, 6, "#8fa3c8", 5); }
  if (h === "mug") {
    g.beginPath(); g.arc(mx + 38, my - 22, 17, -1.5, 1.5); g.lineWidth = 22; g.strokeStyle = INK; g.stroke(); g.lineWidth = 8; g.strokeStyle = "#f3ead8"; g.stroke();
    box(g, mx - 36, my - 58, 72, 74, 10, "#f3ead8"); g.fillStyle = "#5a8fb0"; g.fillRect(mx - 31, my - 32, 62, 14);
  }
  if (h === "letter") {
    box(g, mx - 62, my - 116, 124, 150, 4, "#fbf6ea"); g.fillStyle = "#c8353a"; g.fillRect(mx - 50, my - 104, 100, 20);
    g.fillStyle = "#9a93a0"; for (let i = 0; i < 6; i++) g.fillRect(mx - 48, my - 70 + i * 15, i === 5 ? 52 : 94, 5);
  }
  if (h === "wrench") {
    g.translate(R[0], R[1]); g.rotate(s.mirror ? -0.35 : 0.35);
    const p = new Path2D(); p.moveTo(-10, 30); p.lineTo(-10, -92); p.lineTo(-27, -112); p.lineTo(-25, -140); p.lineTo(-9, -147); p.lineTo(-9, -122); p.lineTo(9, -122); p.lineTo(9, -147); p.lineTo(25, -140); p.lineTo(27, -112); p.lineTo(10, -92); p.lineTo(10, 30); p.closePath();
    g.fillStyle = "#8a4fc4"; g.fill(p); g.lineWidth = 9; g.strokeStyle = INK; g.stroke(p);
  }
  if (h === "putty") { g.translate(R[0], R[1]); box(g, -9, -40, 18, 62, 7, "#b8743c"); g.beginPath(); g.moveTo(-10, -42); g.lineTo(-29, -96); g.lineTo(29, -96); g.lineTo(10, -42); g.closePath(); g.fillStyle = "#c9d0d8"; g.fill(); g.lineWidth = 9; g.strokeStyle = INK; g.stroke(); }
  g.restore();
};
const hand = (g: CanvasRenderingContext2D, s: CardState, which: "L" | "R") => { // the fingers over the held thing
  const [x, y] = handAt(s, which); g.beginPath(); g.ellipse(x, y, s.who === "rosie" ? 21 : 25, s.who === "rosie" ? 20 : 24, 0, 0, 7);
  g.fillStyle = s.who === "ben" ? "#f3b48c" : "#f6c3a2"; g.fill(); g.lineWidth = 9; g.strokeStyle = INK; g.stroke();
};
(async () => {
  const cv = document.createElement("canvas"), g = cv.getContext("2d", { willReadFrequently: true })!;
  for (;;) {
    const jobs = (await (await fetch("/work")).json()) as Job[];
    if (!jobs.length) break;
    for (const j of jobs) {
      cv.width = Math.round(j.px * 0.6); cv.height = j.px;
      g.setTransform(j.px / 1000, 0, 0, j.px / 1000, 0, 0);
      drawCard(g, j.state);
      if (j.held) { held(g, j.state, j.held); if (j.held === "wrench" || j.held === "putty") hand(g, j.state, "R"); else { hand(g, j.state, "L"); hand(g, j.state, "R"); } }
      const b = await new Promise<Blob>((ok) => cv.toBlob((x) => ok(x!), "image/png"));
      await fetch(`/put?i=${j.i}`, { method: "POST", body: b });
    }
  }
  await fetch("/bye");
})().catch((e) => fetch("/err", { method: "POST", body: String(e?.stack ?? e) }));
