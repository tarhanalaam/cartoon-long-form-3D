// Render an episode composition in chunks, sharing the GPU politely (CLAUDE.md coordination rules).
//
// usage: node scripts/remotion/render_ep.mjs <CompositionId> <video_N> <cut,cut,...> [scale=1] [first-last]
//   cuts        first frame of every chunk after the first (put them at scene starts / fades)
//   first-last  only render the chunks inside this frame range (a draft of one scene), e.g. 0-1508
//   MAX=<n>     longest chunk in frames (default 300); longer parts are split evenly
//   CODEC=h264 (default, crf 16) | prores  (ProRes 4444 with alpha: a transparent overlay layer)
//   SESSION=<name>  name written into the GPU lock (default lead)
//
// The GPU lock (<video_N>/tmp/coord/gpu.lock, "<session> | <job> | <ISO time>") is taken before every chunk (waiting
// while another session holds it) and freed after it, so other sessions can slip in between chunks.
// Writes <video_N>/tmp/chunks/<Comp>/chunk_<first>_<last>.(mp4|mov); finished chunks are skipped (resumable), and
// list.txt (always the whole film, missing parts reported) for `ffmpeg -f concat -safe 0 -i list.txt -c copy out`. Remotion temp: <video_N>/tmp/remotion/<session>.
// Always run scripts/scan_frames.py on the joined picture: a dead GPU context shows up as blank frames.
import fs from "node:fs";
import path from "node:path";

const [comp, video, cutsArg, scaleArg = "1", rangeArg] = process.argv.slice(2);
if (!comp || !video || cutsArg === undefined) {
  console.error("usage: node scripts/remotion/render_ep.mjs <CompositionId> <video_N> <cut,cut,...> [scale] [first-last]");
  process.exit(1);
}
const MAX = Number(process.env.MAX || 300);
const CODEC = process.env.CODEC || "h264";
const SESSION = process.env.SESSION || "lead";
const ext = CODEC === "prores" ? "mov" : "mp4";

const TMP = path.resolve(video, "tmp", "remotion", SESSION).replace(/\\/g, "/");
fs.mkdirSync(TMP, { recursive: true });
process.env.TEMP = process.env.TMP = process.env.REMOTION_TMP = TMP;
const outDir = path.resolve(video, "tmp", "chunks", comp);
fs.mkdirSync(outDir, { recursive: true });
const LOCK = path.resolve(video, "tmp", "coord", "gpu.lock");
fs.mkdirSync(path.dirname(LOCK), { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function takeLock(job) {
  for (let n = 0; ; n++) {
    try {
      fs.writeFileSync(LOCK, `${SESSION} | ${job} | ${new Date().toISOString()}\n`, { flag: "wx" });
      return;
    } catch (e) {
      if (e.code !== "EEXIST") throw e;
      if (n % 20 === 0) console.log("gpu busy:", fs.existsSync(LOCK) ? fs.readFileSync(LOCK, "utf8").trim() : "?");
      await sleep(15000);
    }
  }
}
const freeLock = () => { try { if (fs.readFileSync(LOCK, "utf8").startsWith(SESSION + " |")) fs.unlinkSync(LOCK); } catch { /* gone */ } };
process.on("SIGINT", () => { freeLock(); process.exit(130); });

const { bundle } = await import("@remotion/bundler");
const { renderMedia, selectComposition, ensureBrowser } = await import("@remotion/renderer");
await ensureBrowser();
const chromiumOptions = { gl: "angle" };
const serveUrl = await bundle({
  entryPoint: path.resolve(process.env.ENTRY || "scripts/remotion/index.ts"),
  publicDir: path.resolve("models/assets"),
});
await takeLock(`${comp} select`);
let composition;
try { composition = await selectComposition({ serveUrl, id: comp, chromiumOptions }); } finally { freeLock(); }
const total = composition.durationInFrames;

const cuts = cutsArg.split(",").filter(Boolean).map(Number);
cuts.forEach((c, i) => {
  if (!Number.isInteger(c) || c <= 0 || c >= total || (i > 0 && c <= cuts[i - 1])) {
    console.error(`bad cuts "${cutsArg}": need increasing whole frames between 1 and ${total - 1}`);
    process.exit(1);
  }
});
const [r0, r1] = rangeArg ? rangeArg.split("-").map(Number) : [0, total - 1];
const starts = [0, ...cuts], ends = [...cuts.map((c) => c - 1), total - 1];
const parts = [];
starts.forEach((s, i) => {
  const frames = ends[i] - s + 1, n = Math.ceil(frames / MAX), len = Math.ceil(frames / n);
  for (let k = 0; k < n; k++) parts.push([s + k * len, Math.min(ends[i], s + (k + 1) * len - 1)]);
});

const pad = (n) => String(n).padStart(5, "0");
const list = [];
const tAll = Date.now();
let done = 0;
for (const [first, last] of parts) {
  if (last < r0 || first > r1) continue;
  const file = path.join(outDir, `chunk_${pad(first)}_${pad(last)}.${ext}`);
  if (fs.existsSync(file)) { console.log("skip", path.basename(file)); continue; }
  await takeLock(`${comp} ${first}-${last}`);
  const t0 = Date.now();
  try {
    await renderMedia({
      composition, serveUrl, chromiumOptions, scale: Number(scaleArg), concurrency: 1, frameRange: [first, last],
      outputLocation: file + ".part." + ext, timeoutInMilliseconds: 240000,
      ...(CODEC === "prores"
        ? { codec: "prores", proResProfile: "4444", imageFormat: "png", pixelFormat: "yuva444p10le" }
        : { codec: "h264", crf: 16 }),
      muted: true,
    });
  } finally { freeLock(); }
  fs.renameSync(file + ".part." + ext, file);
  done += last - first + 1;
  const s = (Date.now() - t0) / 1000;
  console.log(`chunk ${first}-${last}: ${s.toFixed(0)} s, ${(s / (last - first + 1)).toFixed(2)} s/frame; ${done} frames in ${((Date.now() - tAll) / 60000).toFixed(1)} min`);
}
// list.txt always covers the WHOLE film (every part, in order), also after a first-last range run;
// a part that is still missing is reported, and the list is then not complete enough to join.
const missing = [];
for (const [first, last] of parts) {
  const file = path.join(outDir, `chunk_${pad(first)}_${pad(last)}.${ext}`);
  if (!fs.existsSync(file)) missing.push(`${first}-${last}`);
  list.push(`file '${file.replace(/\\/g, "/")}'`);
}
if (missing.length) console.log(`MISSING ${missing.length} chunk(s): ${missing.join(", ")}`);
fs.writeFileSync(path.join(outDir, "list.txt"), list.join("\n") + "\n");
console.log("list:", path.join(outDir, "list.txt"));
