// TEMPLATE: copy to video_N/tmp/check/ and point the imports at models/<series>/story/ (written for Day One ep. 1).
// Writes video_1/tmp/export/shots.json, the picture index the sound reads (video_1/audio/timeline.py):
// {total, shots: [{id, a, b, scene, t, what}]}. Re-run after any story or timing change.
//   npx esbuild video_1/tmp/check/sound_index.ts --bundle --platform=node --outfile=video_1/tmp/check/sound_index.cjs --log-level=warning && node video_1/tmp/check/sound_index.cjs
import fs from "node:fs";
import "../../../models/dayone/story/ep1/scenes";
import { SHOTS } from "../../../models/dayone/story/direct";
import { TOTAL } from "../../../models/dayone/story/timeline";
const shots = SHOTS.map((s) => {
  const sp: any = s.spec;
  return { id: s.id, a: s.a, b: s.b, scene: s.scene, t: sp.t, what: sp.cam ?? sp.who ?? sp.room ?? (sp.whos ?? []).join("+") };
});
fs.writeFileSync("video_1/tmp/export/shots.json", JSON.stringify({ total: TOTAL, shots }, null, 1));
console.log(`shots.json: ${shots.length} shots, ${TOTAL} frames`);
