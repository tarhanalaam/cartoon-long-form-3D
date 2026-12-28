---
name: cartoon-3d-series
description: Make 10-12 min 16:9 (1920x1080) episodes of a cartoon story series. Flat 2D character cards with drawn outlines act in a lit 3D world with stylised textures and ink outlines. A cast of character voices (no narrator) carries the story in dialogue and inner thoughts, with burned-in subtitles (italic = thought), a locked-off camera that cuts to whoever speaks, light that tells the time of day, a music bed and sparse SFX. Three Claude Code sessions build an episode at once (lead, world, cast) under fixed contracts. Engine: Blender builds the sets and renders every final frame, with Canvas2D cards composited in per frame; Remotion renders the subtitle and phone-UI overlay; ffmpeg encodes. Use when the user asks for a long-form cartoon story episode, a new series, or the next part of a series "in that cartoon 3D style".
---

# Cartoon 3D story series (long form, rendered in Blender)

Every frame is made on this PC, with no AI video generator.

## Rules (always)
- **This file holds general rules only.** Never write a learning as a specific reference (an episode, a series, a character, a date, a file from one video): turn it into a rule that fits any episode. Project facts and paths go in CLAUDE.md, PC facts, speeds and history in CLAUDE.local.md; series facts go in the bible. **Keep this file under 250 lines:** when adding a rule, merge or cut an old one.
- **Ours only.** Story, characters, voices and every asset are ours: no textures, models or sounds from free sites. Fonts are the one exception. Never reuse anyone else's plots, names, lines, designs or sets.
- **Content:** English fiction built on a premise (§ Story formula). Check any real-world fact in the story (a law, a price, a medical detail). Dark themes play through fear, consequences and props: no on-screen violence or gore, so episodes stay advertiser-friendly.
- **The series bible is law** (§ Series files). Read it before writing an episode; update it after delivering one.
- **Save** after every step.
- **Look:** flat 2D cards with drawn outlines in a stylised world with ink outlines and rich, readable textures made by us (wood grain, wallpaper, fabric, plaster, tile), never photoreal.
- **Text:** burned-in sentence subtitles. Numbers go on a phone overlay or an in-world prop, never as floating labels.
- **Output:** 1920x1080, 30 fps, 10-12 min, ending on a 3 s "PART N+1 / to be continued…" card. Master −15 LUFS / −1.2 dBTP, music clearly under the dialogue.
- **Quality before speed.** The bar is the last picture the user approved: judge stills side by side with it, not by scores.
- **Working with the user:**
  - give honest time estimates, based on a measured pace and not on a plan's own estimate; say why a step is slow and offer cheaper options;
  - send a one-line update before and during every long step;
  - when the user steps away, keep going within the approvals already given;
  - before calling an episode done, check what the user would notice: blank frames, a thought shown upright, a line on the wrong face, a broken continuity fact, sunk feet, legs through seats, props that look like stickers.
- **Test videos** are picture only: no sound, QA or audits unless asked.

## Engine split
Blender for every episode of every series.
| Part | Tool | Owner |
|---|---|---|
| Sets: geometry, dressing, textures, light rigs | Blender (Python, headless, one build command; `models/<series>/blender/`) | world |
| Final frames | Blender shot renderer (`blender/render_jobs.py`, one job JSON per shot): Cycles for the set, a compositor for the cards | world builds it, lead runs it |
| Cards | Canvas2D, pure drawing (`cast/`), drawn to one transparent PNG per figure per frame | cast draws, lead renders |
| Timing, shots, staging → job JSONs | TypeScript (`story/`, `film/`) | lead |
| Subtitles, phone UI, end card | Remotion 2D (`models/captions/`, `C-Overlay`), transparent ProRes 4444 | cast |
| Sound | Python (`templates/audio/`) | lead |
| Assembly | `film/assemble.py` (numpy + ffmpeg) | lead |

- **Names:** a moving object is `dyn_x` in Blender, a light `L_x`; the story addresses them by name in the job JSON.
- Shared names, APIs and paths are fixed per episode in `video_N/tmp/coord/contracts.md`.

## Three sessions
The user opens three Claude Code sessions in the project root and pastes the two helper prompts the lead wrote.
- **lead:** plan, bible, script, voice, story and shots, review rounds, final render, overlay render, sound, assembly, QA, delivery. Owns `templates/**` and the coordination files.
- **world:** floor plan, marks, ground, every set modelled, textured and dressed, rigs, the shot renderer. First deliverable: the style test (one room, two rigs) for the user's approval, then marks.json.
- **cast:** designs (model sheet for the user's approval), expressions, poses, mouths, story marks, `handAt`; the subtitle / phone / end-card layer. First deliverable: `cast/index.ts` with the contract signatures drawing grey placeholders.
- **Files:** copy `templates/coord/contracts.md` to `video_N/tmp/coord/` and fill it; fill `helper_world.md` and `helper_cast.md` and give them to the user as code blocks.
- **Coordination** (`video_N/tmp/coord/`): `contracts.md` (lead edits), `status_<session>.md` (done / in progress / blocked / next), `<from>_to_<to>.md` (requests; tell the user when you write one), `gpu.lock`.
- **Ownership:** each session edits only its own paths (contracts §10). Helpers propose contract changes; the lead adopts and logs them.
- **Gates (the user approves):** the plan, the script, the cast model sheet, world's style test, the draft stills, the final render, any admin or system setting.
- **Handshakes:** world says "BLENDER WORLD FINAL" before the final render; cast confirms C-Overlay is unchanged before the overlay render; the lead tells both when the film is assembled, which lifts their holds.

### GPU lock
One GPU job at a time. `gpu.lock` holds `<session> | <job> | <ISO start time>`. Take it atomically (`fs.openSync(p, "wx")`, or `set -o noclobber`), delete it only if it holds your line, free it between chunks. After stopping your own render, remove the lock if it names your dead process. Clear someone else's stale lock only after asking the user. Never stop another session's process.

## Reference implementation
CLAUDE.md names the current one. Start a new series from its `film/`, `story/`, `blender/` and `cast/` folders, and change any path fixed to an old episode. Read old commits with `git show <commit>:<path>`, never `git checkout` (other sessions share the tree).

## Keeping a series' world
We make **one series at a time**, and `models/` holds only that series: its sets, props, textures, cast and story code (`models/<series>/`, `models/assets/<series>/`).
- **Keep it all until the user says the series is discontinued.** Finishing or uploading an episode, or cleaning up its folder, never touches it.
- **Reuse first.** World lists everything built in `series/<slug>/inventory.md`. Each new episode starts from that list and adds only what is missing. Story changes are new states of the same set, never a rebuild.
- **When the user says "discontinued":** 1. copy the parts any series needs (renderer, film tools, card engine) into the new series' folder and check they run; 2. ask whether to keep a backup of the old world, and where; 3. show what will be deleted and its size; 4. delete it after the user's OK, keep the series files (bible, progress, inventory), and update CLAUDE.md.
- Never start a second series, or delete the first, on your own reading of the situation: ask.

## Series files
- **`series/<slug>/bible.md`:** the premise in three lines; cast sheet (name, age, role, signature colour and outfit, design notes, voice ID + settings, speech habits, what they know); sets (rooms, rigs, key practical); relationship ledger (thaw stage after each episode); thread ledger (every plant and its payoff, or "open"); episode log.
- **`series/<slug>/progress.md`:** where the series stands, for sessions that start fresh: what is done, what is running or left, the state of the world at the end of the last episode, what the user wants, open questions, how to start the next episode, a short log. The lead updates it after every milestone and before a session ends.
- **`series/<slug>/inventory.md`:** everything built and reusable (sets, props, lights, textures, signs, cast, poses), with its names and what builds it. World and cast keep it current.
- **Every new session reads progress → bible → inventory first.** Each episode may be made by different sessions, so nothing important may live only in a chat, a memory or `video_N/tmp/`.
- **`video_N/script.md`:** logline, beat sheet with % targets, scene list (place, time of day, goal, win and doubt), the labelled script, the voice blocks, voice notes, progress log.

## Pipeline
1. **Premise** (new series) or **episode idea** (next part). Offer 2-3 with a recommendation; push back on weak ones. A premise needs dramatic irony, a doubter, an innocent, an outside advantage, an inherited cost, a countdown number, small domestic wins and only a few sets.
2. **Plan mode:** beat sheet, scene list, cast and voices (list calls only, no credits), sets and props, sound events, work split, order of work, an honest time estimate. Wait for "GO", then copy the plan to `video_N/tmp/plan.md`.
3. **Setup (lead):** bible, the plan parts of script.md, contracts, status file, registry stubs in `scripts/remotion/Root.tsx`, `tmp/overlays.json` as `[]`; then the two helper prompts.
4. **Script:** the lead writes it from the plan (1,500-1,800 words, ~60 % thoughts, an emotion tag on every line). Run `voice_lines.py synth` (timing) and `blocks` (checks), then **the user approves it**. If the user supplies a script, keep its lines and report gaps as suggestions.
5. **Voice** (ElevenLabs, one voice per character; the lead generates through the connector, the user reviews). Credits are tight, so in this order:
   1. check the plan, credits, voice slots and commercial licence;
   2. build and check the blocks (§ Voice blocks): zero issues or nothing is generated;
   3. price every block with `estimate_only` and tell the user the total;
   4. a short casting test of each voice's hardest emotional lines, with the user's OK;
   5. the full run with `generations_count: 1`; never call again to retry (it charges again);
   6. `voice_takes.py fetch | cut | place | review`: takes → one clip per line at 1.1× with pitch kept → `audio/dialogue.wav` + real times → an HTML review page;
   7. retakes are single lines, priced first.
   - Before takes exist, `voice_lines.py synth` gives estimated times, so picture work can start. If a line runs long, fit the picture to it.
6. **World:** style test → every set in every rig, marks / ground / layout json, the shot renderer with a measured benchmark → "BLENDER WORLD FINAL".
7. **Cast:** stub → model sheet → every expression, pose, mouth and story mark; greyscale extras; phone screens; `C-Overlay`.
8. **Story and shots (lead):**
   - `timeline.ts` reads the times; `film/scenes.ts` holds each scene as data: shots keyed to line ids (singles, groups, inserts, `K` = a camera placed by hand), figure changes, props, doors, lights; `X()` = a change without a cut. `overlays.py` writes `tmp/overlays.json`.
   - `film/export.sh check | draft <dir> [ids] | final <dir> [ids]` writes the job JSONs, the character image list and `shots.json`.
   - **Check before every render:** shots/min, shot lengths, no gap, no shot under 1 s, no camera outside a room, no blocked view, no cut head, no subject covering another. Read every flag.
   - **Review rounds:** low-sample stills of every shot through the real renderer, a contact sheet per scene, then fix. The user reviews the drafts and says GO.
9. **Final picture (lead):**
   - Export `final`, then `render_jobs.py <jobs dir> --plan` for the real amount of work.
   - Ask the user to approve the GPU speed limit (§ Engine gotchas); again after every restart.
   - Run `film/run_final.py` as a background job (draws and verifies the character images, keeps Windows awake, renders). The same command resumes after a stop; use a new log name each time.
   - Check the first finished shots at full size and every `_qa.json`; sheet the newest shots every hour or two.
   - Never edit world's files or rebuild the world while it renders: every plate would go stale.
10. **Overlay (lead):** `CODEC=prores node scripts/remotion/render_ep.mjs C-Overlay video_N <cuts>` → concat → `tmp/overlay.mov`.
11. **Sound, assemble, verify:**
    - `film/sound_index.py`, then the mix. Redo both whenever shots change.
    - `film/assemble.py … --check` (no missing frames), then a short `--from --to` test over a phone, a fade and the end card, then the whole film in the background. Write to a new file; replace the old film only after the checks pass.
    - `scan_frames.py <mp4> --expect TOTAL`: BLANK only at fades; FROZEN only on object inserts and empty frames.
    - A contact sheet with every time of day, every phone screen, the end card and the last frame.
12. **Deliver** `video_N.mp4` + `description.md` (title, description, tags). Update the bible, `progress.md`, the inventory and the status; tell the helpers; report what was built, how to check it and open issues. Add general rules here and project facts to CLAUDE.md.
13. **After the user's OK:** commit (only when asked), then the cleanup the user asks for (the episode's folder only: § Keeping a series' world).

## Script format
One subtitle line per script line; the text is exactly what is heard.
```
# 3 kitchen, morning: he makes breakfast; she suspects a trick
HERO: [calm] Good morning. I'll make breakfast.
DOUBTER (thinks): [suspicious] Since when does he cook?
CHILD (sings): [softly] Stay right here…
```
- `# <n> <place>, <time of day>: <goal>` opens a scene. `NAME:` = said, `(thinks)` = thought, `(sings)` = sung.
- A line fits one or two subtitle chunks; split longer speeches.

## Voice blocks
A few long takes per character, not scene by scene. Under a header (name, voice ID, model, stability): `### HERO (said) → save as voice/hero_said_1.mp3`, then the lines.
- **One block per character and kind** (said, thoughts, sung), so an inner voice never blends into a spoken one.
- **Lines in episode order**, one per paragraph, blank line between. No names, numbers or headers inside a block: they would be spoken.
- **Every line opens with an audio tag** for how it sounds (`[whispers]`, `[trembling voice]`, `[voice breaking]`…), with a new tag where the feeling turns. Prefer strong tags; actions are not performed.
- **≤ ~2,500 characters per block:** long takes drift, and a failed block costs its whole length again. Split at a scene boundary.
- **Check before generating:** count and order match the script, no stray text, a tag on every line, no run of 4+ lines with the same tag. Then list the blocks, file names, characters and price.

## Story formula (series)
**The engine:**
- **A role swap with dramatic irony.** A decent hero wakes up in the life of someone everyone fears or despises. The viewer knows the truth; the others don't. Every scene runs on that gap.
- **Two inner voices.** The hero's thoughts (what he means) and the doubter's (how she reads it) play over the same events.
- **The thaw ladder.** Each kindness gets a doubt in reply, each softer than the last. The innocent trusts first; the doubter's thaw runs across the series.
- **An outside advantage** from the hero's old life gives fast money or status. **An inherited cost** (body, debts, reputation) causes problems now and later. **A countdown number** shows the danger early, and the payoff flips that same number.

| % | Beat |
|---|---|
| 0 | Fade in on the whole cast mid-situation, the hero confused. No intro, logo or title card |
| 0-3 | Who he was (one line), then **the worst fact about the role, through someone else's fear**, within 15 s |
| 3-7 | The premise in plain words + short backstory; clear by ~30 s |
| 7-9 | Inserts of the place telling the backstory, under a list in his thoughts |
| 9-16 | **The doubter's point of view:** her fear, her plan; his first kindness, read as a threat |
| ~16 | The hero alone accepts the new life and says his plan; fade to black |
| 17-29 | Next day: small wins, each answered by a doubt; the countdown number |
| 29-40 | The outside advantage used: **the plant** of the payoff |
| 40-68 | Small repairs: the thaw step by step, the innocent first |
| ~66-69 | The inherited cost bites (a new open thread) |
| 79-83 | **The payoff:** numbers on a phone; the countdown flips |
| 83-91 | A new bright location, an outsider who praises him, comic relief |
| 91-99 | Warm finale: the innocent's joy, the doubter's softest thought, **a callback to a line from ~16 % with its meaning reversed**, a closing vow |
| 99-100 | The end card over the dimmed last frame |

- **Part 2 onward:** open on the last situation (no recap), move every ledger a step, pay one or two threads, plant new ones.
- **Pacing:** a small visible win about every 50 s, answered within seconds by a reaction. End warm, with threads open.
- **Scenes:** one place, one time, one small goal; ~35 s, ~20 per episode: wide → singles on each line → an insert of the key object → reactions.
- **Dialogue:** short, spoken, median sentence ~5 words, no narration. Thoughts are questions and verdicts. The child talks like a child and gets the most quotable lines. Lists of three; concrete numbers, not adjectives; short, common names given early.
- **Title:** the premise in plain words with its most charged noun.

## Camera and editing
- **Locked-off camera** for ~97 % of the runtime. It moves only for the opening push (whole body first, then slowly into the face), a walking character, or a punch-in on a shock.
- **The cut follows the speaker,** on the sentence boundary. **~18 shots/min**, median ~3.2 s; holds of 8-16 s only for monologues and big emotion. Over the target: turn cuts into `X()` changes.
- **Shot mix:** singles ~50 %, two- and three-shots ~15 %, wides ~15 %, object inserts ~10 % (1-4 s, top-down or 3/4), phones ~4 %, extreme close-ups only for the biggest reveals.
- **Framing:** waist-up singles and full-body wides by default, never too close; nobody cut off in a wide or two-shot. Subject centred or on a third, head top at 15-30 % of the frame, eyes near the upper third, props on both sides, sometimes a blurred foreground object on one side.
- **Characters face the lens, not each other.** Back views only for extras and over-the-shoulder foregrounds.
- **Placing cameras:** an insert camera needs a clear, in-room spot; seated singles default to frontal; shoot mirrors from beside the head. If furniture blocks a single, place the camera by hand.
- **Bystanders:** leave out any non-subject closer than 0.6 m to the lens, with a head cut by the frame edge, or buried behind a subject.
- **Depth of field:** mild, on close singles and inserts. **Transitions:** hard cuts inside a scene; a fade through black (10-20 f out, 3-16 f in) at every time jump. A scene's first line starts ~1.8 s in, so the establishing shot has time.

## Characters (cards)
- **Build:** flat figures, front and back views. Adults ~3.2 heads tall, children ~2.85 with a near adult-size head; oval head, visible neck, torso with ONE clothing motif, thick tube arms with round ball hands, straight legs, oval shoes. Ink ~1.2 % of the height.
- **Face:** eyes on the centre line (big irises for women and children, small for men), thick tapered brows, a small nose line, a small mouth, blush, a soft warm gradient.
- **Expressions** swap without in-betweens: neutral, tired, happy, sad, crying, shock, suspicious, angry, plus what the series needs. No neutral face on an emotional line; every listener shows a reaction.
- **Poses carry meaning:** hands on head = despair, palm out = explaining, pointing, hands at chest = reading a phone; plus carry, sit, lie, walk, run.
- **Animation:** lip flap only while that character's words play; one arm acts on the key word (~6-8 f); blinks every 0.5-2.3 s. **Idle motion on every visible figure in every frame** (a slow breath, a 1-2 px sway, each on its own phase).
- **Drawing:** 950 units tall in a 600x1000 canvas, drawn at on-screen size. Cards never draw room props; story marks are state flags.
- **Costume = identity:** one outfit and one signature colour per principal. Extras are greyscale. Story marks are small, visible and tracked in the bible.

## Lighting and colour
- **Rigs:** *night* violet-blue + warm lamp pools (luma ~0.15, bedrooms ~0.07-0.12); *morning and day* low warm sun, hard orange floor patches (~0.30-0.40); *sunset* red-orange key, pink sky (~0.15-0.20); one *clean bright location* (~0.6) as a breath.
- **One key practical per room** that blooms. Only emissives bloom; never let glow spill over a face.
- **Mood follows the arc:** despair at night, repair by day, the finale at sunset.
- **Shadows** keep the surface's hue, about half its lit value. **Darks are coloured** (navy, plum, oxblood), never black; ink is the only near-black. Mild vignette.
- Every night insert must be readable: light it or change the angle.

## Toon + ink world
- **Surfaces:** simple shapes with ink outlines and our own textures that hold up in a waist-up single. Shadows go to the rig's colour, never black.
- **Rooms sized for the camera:** main rooms ≥ ~5 m deep in their main shooting direction. Camera-side walls can be hidden per shot. Check that no wall pokes into the next room.
- **Ink** is real geometry: on silhouettes, depth jumps, creases and contacts, ~3-4 px near and ~2 px far.
- **Moving parts** are `dyn_*` nodes. **Signs and screens** are our own PNGs, sharp at insert distance.
- **Props are 3D;** a small prop held in a hand may be drawn with it. Named props get a model good enough for an insert.
- **Dress densely and specifically:** every prop is a clue to the backstory; damage looks natural (jagged, not square). Sets change as the story changes them.

## Sound
- **A bed that never stops:** a low pad, with a melodic layer once the story turns. Cues change with scene, time of day and mood; a riser under the payoff.
- **Levels:** music ~19 LU under the voice in every scene, SFX ~29 LU under, ducked under every line.
- **SFX:** sparse and functional: phones, doors, cooking, room tone. Voices have clearly different pitches.

## Subtitles and final encode
- **Style:** bold sans, white, thin dark outline, ~38 px at 1080, centred near 90 % height. Upright = said, *italic* = thought, ♪ = sung. 4-8 words per chunk, broken at a clause, on and off with the words. Never over a face: move the framing, not the subtitle.
- **Phone overlay:** a flat phone UI over the dimmed, blurred shot. Its numbers carry the payoff; app names are made up.
- **Encode:** x264 crf 17 + AAC 192k. A subtitle or phone fix never needs a picture re-render: redo the overlay and assemble again.

## Shot renderer
Each distinct look of a set (camera, props, lights) is rendered once as a plate in short passes, denoised, and shared by every frame that needs it; the cards go on per frame, depth-tested, with shadow, tint, blur and grade. Everything resumes from disk.
- **Progress** = passes left (`--plan`) and frames on disk. Finished plates mislead (several are half done), and adding the cards is often the slowest part: measure both.
- **A slow move must stay under 5 px of motion per frame,** so the renderer can warp between key frames. For a faster one, render the shot N times slower and keep every Nth frame (`SLOW` in the exporter).
- **Partial re-renders:** change, export and run again; only changed plates and frames are redone. Delete plates no current job uses, after the user's OK.

## Blender render values
- **Cycles on CUDA:** 128 samples + denoise, 64 for moving frames, 8 bounces. **Colour:** Khronos PBR Neutral, exposure 0. **Motion blur:** only on fast moves, shutter 0.2.
- **Camera:** vertical sensor fit, height 24, lens = 12 / tan(fov/2). **Sun:** angle ~1.2°, warm, low, through the windows; world strength 0.55-0.75.
- Grade, bloom and vignette live in the compositor, so changing them needs no new plate.

## Engine gotchas
- **GPU crashes in Cycles** ("Illegal instruction in CUDA queue", error 715): limit the card's clock (`nvidia-smi -lgc`, admin; the value is in CLAUDE.local.md; gone after a restart), keep the card lightly busy (`heater.py`), render in short passes with automatic retries. A restart alone doesn't help. Test one change at a time and count passes per crash.
- **Blender:** `--gpu-backend opengl` (Vulkan loses the device); run it and Remotion's headless shell on the dedicated GPU. `scene.ray_cast` misses mesh parts: use `object.ray_cast`. Glare settings are menu input sockets. Read every sign in the stills (flipped UVs mirror text).
- **Background jobs** die when the session closes: keep the session, lid and charger as they are. Stop only your own jobs, then free your lock.
- **Remotion:** its own headless shell, never installed Chrome. Point `REMOTION_TMP` at an absolute path in `video_N/tmp/` and delete old bundles. Composition ids: letters, digits, `-`. A missing imported json breaks the bundle.
- **Files:** never put `name.ts` beside `Name.tsx`. Forward slashes in JS paths. On Windows use `py`, and `PYTHONIOENCODING=utf8` when piping. ffmpeg: `-fps_mode`, not `-vsync`; absolute paths in concat lists. No film grain.

## Readability traps (check every scene)
- **Continuity:** outfits, marks, set state and props match the bible; a prop stays where it was left and hidden until it exists.
- **The right face:** a line plays on its speaker or a deliberate reaction; a thought never plays on someone else's face. Lip flap only on the speaker.
- **Bodies:** feet on the real surface; seated cards on a real seat's front edge, chin clear of the table; no card through a wall; lying cards stay on their canvas; held things sit in the hand.
- **Two-shots:** cards never overlap; the shorter one stands nearer the lens so both faces read.
- **Entrances:** nobody pops in or teleports between shots; doors open away from the walker.
- **Inserts** actually frame their prop, and hidden insides are visible: check them in draft stills. Re-check camera marks after dressing.
- **Phones:** every number is readable and on screen long enough to read twice. Nothing important sits under the subtitle band (85-95 %).
- **Shapes that read wrong:** red drips → blood; striped strips → barrier tape; real flags. Never caricature an ethnicity.

## Look-match loop (for "make it look like X")
Only when the user gives a target: measure it (`study_reference.py`) → side-by-side sheets every round (`compare_sheet.py`) → send fixes to the session that owns the file → write the study as a styled HTML page next to its material.
