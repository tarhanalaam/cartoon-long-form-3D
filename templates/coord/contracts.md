# Contracts: <Series>, episode <n> (video_N)

<!-- TEMPLATE. The lead copies this to video_N/tmp/coord/contracts.md at the start of an episode, replaces every <…>
     and fills the per-episode lists (rooms, marks, dyn names, lights, rigs, Who/Expr/Pose, screens). General text only:
     no episode or series by name. Every rule marked (learned) came from a real failure. -->

Owner: **lead**. Three sessions work in this folder at once: `lead`, `world` and `cast`. This file fixes everything
they share. To change a contract, write a request in `video_N/tmp/coord/<you>_to_lead.md` and tell the user; the lead
edits this file and notes the change in the changelog at the bottom.

Background: `series/<series>/progress.md` (where the series stands), `bible.md` (cast, sets, looks), `inventory.md` (what is built), `video_N/script.md` (scene list, props), SKILL.md.

## 1. Frame
- **1920x1080, 30 fps.** The one setting is `models/frame.json`. TypeScript: `models/frame.ts` (`W, H, FPS, REF_H, pxK(h) = h / 1080`); Python: `scripts/common.py` `FRAME`, `FPS`; Blender: world's look module reads `models/frame.json`.
- **Every pixel size is written in px at 1080 high** × `pxK(outputHeight)`: ink widths, blur radii, card rims, subtitle type.
- **cInf** (depth of field) = blur-disc radius in px at 1080 high of a point at infinity; 0 = sharp.

## 2. Coordinates and scale
- Metres and degrees, **y-up** in every shared file (marks, layout, ground, job JSONs): [x, y, z] with y = height, +x = east, +z = south. The renderer converts to Blender's z-up itself.
- Main set floor at y = 0. Orientation as seen from the main room's main wide: +x = screen right, −z = into the frame. <Where each room sits.>
- A second set sits far away (origin at x = 200) so two sets never share a frame.
- Cards: design space 600x1000 units, soles at (300, 975). Every figure is drawn 950 units crown to soles; metres per unit = `heightM / 950`.

## 3. Marks (world → lead)
`models/<series>/blender/marks.json`:
```json
{ "<set>": {
    "rooms": { "<room>": [x0, z0, x1, z1] },
    "marks": { "<room>.<name>": { "p": [x, y, z], "yaw": 0, "kind": "stand" } },
    "spots": { "<dyn name>": [x, y, z] },
    "dyns": { "<dyn name>": { "room": "<room>", "motion": "rot", "open_max": 95, "rest_hidden": false } },
    "lights": { "<light name>": { "<rig>": 1.0 } } } }
```
- `kind`: `"stand" | "sit" | "lie" | "cam"`. `yaw` in degrees about +y; 0 = facing the main wide's camera (+z). Sit marks carry `seat` (height), lie marks `head` (a point). Cam marks also carry `look` (target) and `fov` (vertical degrees); at least four cam marks per main room (`*.cam`, `*.cam_rev`, two single positions) and an insert cam for every readable sign and insert prop.
- `spots` = the rest position of every dyn prop; `dyns` = how it moves (`rot`, `lift` or `prop`); `lights` = each light's default level per rig.
- Minimum marks: <per room>. One `cam` mark per room for its main wide. **(learned)** Check every cam mark against the dressed geometry (a camera can end up inside a wardrobe).
- `models/<series>/blender/ground.json` covers every mark (walkable tops; highest surface wins in `groundAt`, so an upper bunk is left out and flagged `ground: false`).
- Floor plan: an ASCII plan in the docstring of world's layout module, which writes marks.json, ground.json and `layout.json` (room boxes, walls with names for `walls_hidden`, doors, occluders for the lead's line-of-sight checks).

## 4. Sets and names
- Sets: <`home`, `shop`> (Blender collections `set_<name>`).
- **Moving objects:** Blender `dyn_<name>`, addressed as `<name>` in the job JSON. Pivot at the hinge or the base; rest = closed / on its spot.
  - Doors and lids, with their axis: <name: hinge point, rotation axis, opening direction and limit>.
  - Props: <list>.
  - **(learned)** A dyn object lives in one set; a prop seen in two sets needs a twin (`<name>_shop`).
  - **(learned)** Every dyn prop is visible at its rest spot unless the story hides it: hide props in scenes before they exist (a cake, gifts).
  - Static insert props (no dyn name unless they move): <list>.
- **Lights:** `L_<name>`, addressed as `<name>` in the job JSON: <list>. Lights can change per frame (a lamp switched on mid-shot re-renders the plate from that frame).
- Cards are never outlined by the ink pass.

## 5. Rigs
- Rigs: <`night`, `morning`, `day`, `sunset`> (main set), <`shop`> (second set), named exactly.
- Targets: SKILL.md "Lighting and colour". World tunes exposure and grade per rig inside the renderer.
- **Readiness:** world announces "BLENDER WORLD FINAL" in `world_to_lead.md`, with the final job format, before the lead's full render.

## 6. Shot renderer (world owns `models/<series>/blender/`)
`SESSION=<session> py models/<series>/blender/render_jobs.py video_N/tmp/film/jobs [--only id,..] [--plan]`: one job JSON per shot → `video_N/tmp/film/frames/<id>/%05d.png`. Resumable, ≤ 9 min chunks with the GPU lock per chunk, a crashed pass retried in a spare Blender, CUDA only. `--plan` prints the work left without rendering.
```json
{ "id": "01_01", "set": "<set>", "rig": "<rig>", "frames": [0, 145],
  "out": "video_N/tmp/film/frames/<id>/%05d.png",
  "walls_hidden": "auto",
  "camera": { "keys": [ { "f": 0, "p": [x, y, z], "look": [x, y, z], "fov": 38 } ], "ease": "inout",
              "dof": { "focus": "<who, metres or [x, y, z]>", "fstop": 4 } },
  "lights": { "<name>": [ { "f": 0, "on": true, "fade": 12 } ] },
  "props": { "<dyn name>": [ { "f": 0, "hidden": false, "p": [x, y, z], "yaw": 0, "rot": 0, "lift": 0 } ] },
  "cards": [ { "who": "<who>", "seq": "video_N/tmp/film/cards/<id>/<who>/%05d.png", "in_mirror": false,
               "keys": [ { "f": 0, "p": [x, y, z], "heightM": 1.8, "lie": { "head": "left" }, "alpha": 1 } ] } ] }
```
- `frames` is inclusive; `f` = film frame. `rot` = opening degrees, `lift` = metres up, `p` / `yaw` = a moved prop's pivot. `walls_hidden` is `"auto"` or a list of wall names; `lie` only on a lying figure.
- World documents the final format and any additions in `world_to_lead.md`; the lead's exporter writes exactly that.
- Card PNGs: RGBA, 600x1000 design aspect, soles at (300, 975), one per frame, idle motion already drawn in. The compositor lays them upright facing the camera, soles on the floor or the mark, hidden by furniture in front of them, with a contact shadow and a mild rig tint.
- **(learned)** Rendered plates are shared in `video_N/tmp/frames/_units/`. Rebuilding the world makes them all stale: never while the final render runs.
- Fades, dim and blur under phones, subtitles, sound and the encode: the lead, in `film/assemble.py`.

## 7. Card API (cast owns `models/<series>/cast/`; pure 2D drawing)
```ts
export type Who = <"hero" | … | "extra_a" | "extra_b" | "extra_c">;
export type Expr = "neutral" | "tired" | "happy" | "smile" | "soft" | "sad" | "crying" | "shock" | "suspicious" | "angry" | "worried"
  | <the series' extra feelings: "scared" | "ashamed" | …>;
export type Pose = "stand" | "arms_crossed" | "head_hands" | "cry_arm" | "offer" | "point" | "phone" | "carry" | "hold"
  | "stir" | "wave" | "hands_hips" | "sit" | "lie" | "walk" | "run" | "hug" | <the series' extra poses>;
export type CardState = {
  who: Who; expr: Expr; pose: Pose; view: "front" | "back" | "side"; mirror: boolean;
  mouth: 0 | 1 | 2; blink: number; look: -1 | 0 | 1; headTilt: number; arm: number; phase: number;
  idle: number;             // film time in seconds: breath and sway. Set on EVERY figure in EVERY frame, or it freezes
  awake?: boolean;          // pose "lie" closes the eyes unless this is true
  seated?: boolean;         // on a sit mark, keeps the acting pose; hands rest on the lap
  marks?: { <story marks, one flag each> };
};
export const DESIGN: { w: 600; h: 1000; sole: [300, 975] };
export const CHARS: Record<Who, { heightM: number; colour: string; outfit: string }>;
export function drawCard(pen: CanvasRenderingContext2D, state: CardState): void; // design units
export function cardKey(state: CardState): string;  // stable, quantized: equal keys = equal pixels
export function handAt(state: CardState, hand: "L" | "R"): [number, number]; // ball-hand centre, design units
```
- The lead renders each card to a PNG per frame, sized from its on-screen height (`ctx.scale(h / 1000)`, then `drawCard`).
- Conventions: `drawCard` mirrors itself when `mirror` (never also mirror the mesh) and `handAt` returns the mirrored point; "L"/"R" = screen left/right of the unmirrored front view; `lie` is drawn upright (the lead rotates about the soles); room props are 3D; a small thing held in a hand may be drawn with the card, or placed in 3D at `handAt`.
- A stub drawing a grey placeholder of the right height exists before the lead codes against it.

## 8. Subtitles and overlays input (lead writes, cast reads)
- `video_N/voice/words.json`: `[{ word, start, end, line, i, speaker, kind: "said"|"thought"|"sung", scene }]`, seconds on the FILM timeline, punctuation kept. `video_N/voice/scenes.json`: `{ total, endCard, scenes: [{ scene, place, time, goal, start, end, fadeIn, fadeOut }] }`. Both from `scripts/voice_lines.py` (synth estimates timing before the takes exist).
- `video_N/tmp/overlays.json`: `[{ kind: "phone", start, end, screen }, { kind: "endcard", start, part }]`. The lead creates it early, even as `[]`, so the overlay bundle never breaks. Cast defines the `Screen` union in `models/captions/overlays.ts`; app names are made up.
- Dim and blur of the picture under a phone come from the lead's assembly; the overlay draws only the phone.

## 9. Remotion registration
`scripts/remotion/Root.tsx` (lead) imports one registry per session that has Remotion code: cast `models/captions/compositions.tsx`, lead `models/<series>/story/compositions.tsx` if any. Ids are prefixed `C-`, `L-` (**(learned)** Remotion ids allow only a-z, A-Z, 0-9 and `-`: no `_`).

## 10. Ownership
| Session | Owns (edits only these) |
|---|---|
| lead | `series/**` (except inventory.md), `video_N/script.md`, `video_N/voice/**`, `video_N/audio/**`, `video_N/description.md`, `video_N/video_N.mp4`, `models/frame.*`, `models/<series>/story/**`, `models/<series>/film/**`, `scripts/remotion/**`, `scripts/voice_lines.py`, `scripts/voice_takes.py`, `scripts/common.py`, `templates/**`, `video_N/tmp/{coord/contracts.md, coord/status_lead.md, coord/lead_to_*.md, coord/helper_*.md, remotion/lead, film, export, stills, check, overlays.json, plan.md}` |
| world | `series/<series>/inventory.md` (all but "Cast"), `models/<series>/blender/**`, `models/assets/<series>/blender/**`, `video_N/tmp/{world, frames, coord/status_world.md, coord/world_to_*.md}` |
| cast | `series/<series>/inventory.md` ("Cast" only), `models/<series>/cast/**`, `models/captions/**`, `scripts/study_reference.py`, `video_N/tmp/{cast, overlay_test, remotion/cast, coord/status_cast.md, coord/cast_to_*.md}` |
| everyone, read-only | SKILL.md, CLAUDE.md, `templates/**` (copy, never edit), other `scripts/*`, `package.json`, `tsconfig.json`, `node_modules` |

- Remotion temp: `REMOTION_TMP=<ABSOLUTE project path>/video_N/tmp/remotion/<session>` for every Remotion run (**(learned)** webpack rejects a relative path; in Git Bash use `$(pwd -W)`).
- `npm run typecheck` checks the whole project: fix errors in your own paths, report others' to them.

## 11. The series' world stays
- `models/<series>/` and `models/assets/<series>/` are kept until the user says the series is discontinued (SKILL.md "Keeping a series' world"). Nobody deletes or empties them after an episode.
- **Reuse first:** before modelling anything, read `series/<series>/inventory.md` and use what is there. Extend a set; don't rebuild it.
- World keeps the inventory current: every set, room, prop, vehicle and texture, the file that builds it, its dyn name, its rigs, and the episode that added it. Cast adds its figures, expressions, poses, marks and screens to the "Cast" section.
- The lead keeps `series/<series>/progress.md` current from everyone's status files, so new sessions can take over.
- A new episode never breaks an old set: a story change is a new state (a dyn prop, a dressing option), and existing names keep their meaning.

## 12. Coordination rules (word for word in every helper prompt)
- Ownership: edit only your own paths. To get a change elsewhere, write a request in video_N/tmp/coord/<from>_to_<to>.md and tell the user.
- GPU: only one GPU job at a time on this PC (Blender, Remotion, chrome-headless-shell). Before starting one, check video_N/tmp/coord/gpu.lock. If it is free, write your session name, the job and the start time into it, and delete it when the job ends. If it is taken, wait or do non-GPU work. Long renders run in --max-min 9 chunks and free the lock between chunks.
- Git: no commits unless the user asks. Never run checkout, reset, stash, clean or anything else that rewrites the working tree, because the other sessions share this folder.
- Status: keep video_N/tmp/coord/status_<session>.md current: what's done, what's in progress, what's blocked, and the next step.
- Ask the user before a render longer than about 15 minutes, and before anything that costs credits.
- Done means: a checklist of what was built, how to check it (stills, a sheet, or a command), and the open issues, all written to your status file and reported to the user.

Added rules:
- Session names are `lead`, `world`, `cast`.
- `gpu.lock` holds one line: `<session> | <job> | <ISO start time>`. Take it atomically (a no-clobber / exclusive create, e.g. `set -o noclobber` or `fs.openSync(p, "wx")`) and delete it only if it still holds your line. A lock older than 2 h with no matching process may be cleared only after asking the user.
- No `npm install` or new packages without asking the user.
- Never stop a process another session started.

## Changelog
- <date>: first version (lead).
