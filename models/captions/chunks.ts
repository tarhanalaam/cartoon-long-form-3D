// Cuts the timed words (video_N/voice/words.json) into subtitle chunks: one chunk on screen at a time, never across
// two lines, ~4-8 words, broken at a clause boundary (SKILL.md "Subtitles and final encode"). Pure, no React.

export type SubWord = {
  word: string; start: number; end: number; // seconds on the film timeline
  line: string; i: number; speaker: string; kind: "said" | "thought" | "sung"; scene: number;
};
export type Chunk = { text: string; start: number; end: number; kind: SubWord["kind"]; line: string };

const MAX_WORDS = 9, MAX_CHARS = 52;
/** a clause starts before these: a fair place to break when there is no punctuation */
const LEADS = new Set(["and", "but", "because", "so", "that", "when", "if", "or", "until", "before", "after", "while", "who", "what", "where", "why", "how", "like", "than", "with", "for", "to", "in", "on", "at", "from"]);

/** what it costs to end a chunk after word a (b = the next word of the same line) */
const breakCost = (a: string, b: string) =>
  /[.!?…]["'”’)]*$/.test(a) ? 0 : /[,;:—–]["'”’)]*$/.test(a) ? 1.2 : LEADS.has(b.toLowerCase().replace(/[^a-z']/g, "")) ? 4 : 10;

/** the best cut of one line's words: dynamic programme over chunk ends */
const cutLine = (ws: SubWord[]): SubWord[][] => {
  const n = ws.length;
  const best = new Array<number>(n + 1).fill(Infinity), from = new Array<number>(n + 1).fill(0);
  best[0] = 0;
  for (let j = 1; j <= n; j++) {
    for (let i = j - 1; i >= 0; i--) {
      const len = j - i, chars = ws.slice(i, j).reduce((s, w) => s + w.word.length + 1, -1);
      if (len > 1 && (len > MAX_WORDS || chars > MAX_CHARS)) break;
      const size = len < 4 ? (4 - len) * 2.5 : len > 8 ? 4 : 0;
      const cost = best[i] + 3 + size + (j < n ? breakCost(ws[j - 1].word, ws[j].word) : 0);
      if (cost < best[j]) { best[j] = cost; from[j] = i; }
    }
  }
  const out: SubWord[][] = [];
  for (let j = n; j > 0; j = from[j]) out.unshift(ws.slice(from[j], j));
  return out;
};

/** hold = seconds a chunk stays after its last word ends (never into the next chunk) */
export const chunks = (words: SubWord[], hold = 0.2): Chunk[] => {
  const lines: SubWord[][] = [];
  for (const w of words) {
    const last = lines[lines.length - 1];
    if (last && last[0].line === w.line) last.push(w);
    else lines.push([w]);
  }
  const out: Chunk[] = lines.flatMap((l) =>
    cutLine(l).map((c) => ({ text: c.map((w) => w.word).join(" "), start: c[0].start, end: c[c.length - 1].end, kind: c[0].kind, line: c[0].line })));
  out.sort((a, b) => a.start - b.start);
  return out.map((c, k) => ({ ...c, end: Math.min(c.end + hold, out[k + 1]?.start ?? Infinity) }));
};
