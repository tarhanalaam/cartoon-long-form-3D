// usage: node models/dayone/film/render_cards.mjs <dir with cards.jsonl> [browsers=6]
// Draws every character image in Remotion's headless Chrome on the CPU (no GPU lock needed). Resumable: an image whose
// state is unchanged is skipped, so its frame is not composited again.
import fs from "node:fs"; import path from "node:path"; import http from "node:http"; import crypto from "node:crypto";
import { spawn } from "node:child_process"; import esbuild from "esbuild";
const dir = process.argv[2], N = +(process.argv[3] ?? 6), here = "models/dayone/film";
const js = esbuild.buildSync({ entryPoints: [`${here}/cards_page.ts`], bundle: true, write: false, format: "iife" }).outputFiles[0].text;
const code = crypto.createHash("md5").update(js).digest("hex");
const keyF = path.join(dir, "cards_done.json"), done = fs.existsSync(keyF) ? JSON.parse(fs.readFileSync(keyF, "utf8")) : {};
const all = fs.readFileSync(path.join(dir, "cards.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => ({ ...JSON.parse(l), h: crypto.createHash("md5").update(code + l).digest("hex") }));
const todo = all.filter((c) => done[c.file] !== c.h || !fs.existsSync(c.file));
console.log(`${all.length} images, ${todo.length} to draw`);
if (!todo.length) process.exit(0);
for (const d of new Set(todo.map((c) => path.dirname(c.file)))) fs.mkdirSync(d, { recursive: true });
const t0 = Date.now(); let next = 0, ok = 0, failed = false; const kids = [];
const save = () => fs.writeFileSync(keyF, JSON.stringify(done));
const finish = (c) => { save(); kids.forEach((k) => k.kill()); console.log(`${ok}/${todo.length} drawn in ${((Date.now() - t0) / 1000).toFixed(0)} s`); process.exit(c); };
const srv = http.createServer((q, r) => {
  const u = new URL(q.url, "http://x");
  if (u.pathname === "/") return r.setHeader("content-type", "text/html").end(`<!doctype html><script>${js.replace(/<\/script/g, "<\\/script")}</script>`);
  if (u.pathname === "/work") { const a = todo.slice(next, next + 8).map((c, k) => ({ i: next + k, px: c.px, state: c.state, held: c.held })); next += a.length; return r.end(JSON.stringify(a)); }
  const parts = []; q.on("data", (d) => parts.push(d)); q.on("end", () => {
    if (u.pathname === "/put") { const c = todo[+u.searchParams.get("i")]; fs.writeFileSync(c.file, Buffer.concat(parts)); done[c.file] = c.h; if (++ok % 2000 === 0) { save(); console.log(ok, ((Date.now() - t0) / 1000).toFixed(0) + " s"); } }
    if (u.pathname === "/err") { console.error(Buffer.concat(parts).toString()); failed = true; }
    r.end("ok"); if (failed) finish(1); if (ok === todo.length) finish(0);
  });
});
srv.listen(0, "127.0.0.1", () => {
  const base = "node_modules/.remotion/chrome-headless-shell", v = fs.readdirSync(base)[0], exe = path.resolve(base, v, "win64/chrome-headless-shell-win64/chrome-headless-shell.exe");
  for (let i = 0; i < Math.min(N, Math.ceil(todo.length / 8)); i++) {
    const prof = path.resolve(dir, `_chrome_${i}`);
    kids.push(spawn(exe, ["--disable-gpu", "--remote-debugging-port=0", `--user-data-dir=${prof}`, `http://127.0.0.1:${srv.address().port}/`], { stdio: "ignore" }));
  }
});
let last = -1; setInterval(() => { if (ok === last) { console.error("no progress for 60 s"); finish(1); } last = ok; }, 60000);
