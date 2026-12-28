// The episode's timeline in frames, read from the voice files (scripts/voice_takes.py place writes them from the real
// takes; scripts/voice_lines.py synth wrote the estimate before them; the story code never changes when they are redone).
//   lines.json  : one entry per script line (id "<scene>_<n>", speaker, kind, text, tagged, start, end in seconds)
//   scenes.json : scene windows (start, end, fadeIn, fadeOut in seconds), total, endCard
//   words.json  : every word (contracts.md section 8)
import linesJson from "../../../series/dayone/ep1/voice/lines.json";
import scenesJson from "../../../series/dayone/ep1/voice/scenes.json";
import wordsJson from "../../../series/dayone/ep1/voice/words.json";
import { FPS } from "../../frame";
import type { Who } from "../cast";

export type { Who };
export type Kind = "said" | "thought" | "sung";
export type Line = { id: string; scene: number; n: number; speaker: Who; kind: Kind; text: string; tagged: string; start: number; end: number };
export type Word = { word: string; start: number; end: number; line: string; i: number; speaker: Who; kind: Kind; scene: number };
export type SceneWin = { scene: number; place: string; time: string; goal: string; start: number; end: number; fadeIn: number; fadeOut: number };

export const LINES = linesJson as Line[];
export const WORDS = wordsJson as Word[];
export const SCENES = (scenesJson as { scenes: SceneWin[] }).scenes;
/** frames */
export const fr = (s: number) => Math.round(s * FPS);
export const TOTAL = fr((scenesJson as { total: number }).total);
export const END_CARD = fr((scenesJson as { endCard: number }).endCard);

const byId = new Map(LINES.map((l) => [l.id, l]));
export const line = (id: string): Line => {
  const l = byId.get(id);
  if (!l) throw new Error(`unknown line ${id}`);
  return l;
};
/** a cut or a reaction lands 2 frames before the line's first word (SKILL.md: 0-3 f) */
export const LEAD_F = 2;
export const lineF = (id: string) => fr(line(id).start) - LEAD_F;
export const lineEndF = (id: string) => fr(line(id).end);
export const sceneWin = (n: number) => SCENES.find((s) => s.scene === n)!;
export const sceneF = (n: number) => { const s = sceneWin(n); return { a: fr(s.start), b: fr(s.end) }; };
export const sceneAt = (f: number) => SCENES.find((s) => f >= fr(s.start) && f < fr(s.end)) ?? SCENES[SCENES.length - 1];
export const linesOf = (scene: number) => LINES.filter((l) => l.scene === scene);

/** is `who` speaking aloud at frame f (lip flap only while their SAID or SUNG words play, never on thoughts) */
const SPOKEN = new Map<Who, [number, number][]>();
for (const w of WORDS) if (w.kind !== "thought") { const a = SPOKEN.get(w.speaker) ?? []; a.push([w.start, w.end]); SPOKEN.set(w.speaker, a); }
export const talking = (who: Who, f: number) => {
  const t = f / FPS;
  for (const [a, b] of SPOKEN.get(who) ?? []) if (t >= a && t < b) return true;
  return false;
};

/** scenes entered through a fade to black (every jump in time, script.md); the others start on a hard cut.
 *  The episode fades in from black (scene 1); the last scene never fades out: the end card dims its last frame.
 *  1-3 run on (one night), 4 is later that night, 5-6 and 7-9 run on (Day 1), then night, midnight, Day 2, Day 3. */
export const FADE_INTO = new Set([1, 4, 5, 7, 10, 11, 12, 13, 14, 15, 16, 17, 18]);
/** black level 0..1 of the fades through black */
export const fadeAt = (f: number) => {
  const t = f / FPS;
  for (let i = 0; i < SCENES.length; i++) {
    const s = SCENES[i], next = SCENES[i + 1];
    if (FADE_INTO.has(s.scene) && t >= s.start && t < s.start + s.fadeIn) return 1 - (t - s.start) / s.fadeIn;
    if (next && FADE_INTO.has(next.scene) && t >= s.end - s.fadeOut && t < s.end) return (t - (s.end - s.fadeOut)) / s.fadeOut;
  }
  return 0;
};
/** the end card's dim of the held last frame (0..0.55 over 0.5 s) */
export const endDimAt = (f: number) => (f < END_CARD ? 0 : Math.min(1, (f - END_CARD) / 15) * 0.55);
