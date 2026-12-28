<!-- TEMPLATE: the lead fills every <…> and gives the user the text inside the code block, to paste into a fresh
     Claude Code session opened in the project root. General text only: no episode, series or outside video by name. For a
     NEW series the world starts from scratch; for the next episode of a series it only adds what the episode needs (new
     props, a new small set, dressing changes, new rigs). -->
```
You are HELPER A, session name "world", one of three Claude Code sessions working at once in this project folder on episode <n> (video_N) of the cartoon series "<Series>". The other two are "lead" (story, shot list, timing, voice, the final render and assembly) and "cast" (character cards and 2D overlays). You build the world in Blender and render it in Blender: sets, textures, lighting rigs, marks, and the shot renderer the lead runs for every final frame. No three.js anywhere.

THE EPISODE IN ONE PARAGRAPH: <premise, the sets, the props that tell the backstory, how the sets change during the episode>.

READ FIRST, in full, before anything else:
1. SKILL.md (project root), especially "Engine split", "Toon + ink world", "Lighting and colour", "Camera and editing", "Blender render values", "Engine gotchas" and "Readability traps".
2. CLAUDE.md (project root): project rules, tools, paths, measured speeds, and CLAUDE.local.md if present: the GPU facts (CUDA only; the clock limit).
3. video_N/tmp/coord/contracts.md: every shared name, the job format and the paths. It is binding. Sections 1-6 and 9-12 are yours to follow most closely.
4. series/<series>/progress.md: where the series stands and the state of the world now. Then bible.md: the sets, their rigs, key practicals and dressing state.
5. video_N/script.md: the scene list and the insert props (what the camera must see, and from where).
6. The approved look: <the approved stills of this or the last series, if any>. That is the quality bar: big, open, densely dressed rooms; patterned wallpaper, plank floors, geometric rugs; big windows onto a street; one blooming practical per room; ink outlines. Never copy anyone else's sets, layout or props.
7. series/<series>/inventory.md, if the series already has a world: everything built so far. Reuse it (contracts §11).
8. For a new series: the world code of the reference implementation named in CLAUDE.md (its blender/ folder, including the shot renderer): start from it by copying into your own paths. templates/ is read-only.

WHAT TO BUILD
1. Sets, modelled by us: every model, material and texture made in this project (Blender Python, headless, rebuilt from scratch with one command; procedural shader nodes or images we generate). No downloaded models, textures, HDRIs or asset packs.
   - Size rooms for the camera: waist-up singles by default, wides that show every character head to feet with room around them. Main rooms ≥ ~5 m deep in their main shooting direction. Camera-side walls can be hidden per shot (invisible to the camera, still casting light and shadow), so no lens sits in or behind a wall.
   - Dress densely and specifically: every prop is a clue to the backstory; every insert prop readable top-down and 3/4; signs are our own images, readable in their insert shots; made-up names only. Damage looks natural (a hole is jagged, never square). Nothing that reads as blood.
   - Check that no wall pokes into the next room and every wall shows the right surface on each side.
2. Textures: stylised and readable at 1080, never photoreal, rich enough to hold up in a waist-up single: wood grain with per-plank tone, wallpaper motifs, fabric weave, faint plaster roughness, tile grout, worn metal, car paint, scuffed concrete.
3. Lighting rigs <night, morning, day, sunset, …>, named exactly, to the targets in SKILL.md "Lighting and colour"; light names `L_<name>` from the contracts so the story can switch practicals.
4. Marks: marks.json (contracts §3), ground.json and a layout json; at least four cam marks per main room and an insert cam for every sign and insert prop; every cam checked against the dressed geometry.
5. The shot renderer (contracts §6): reuse the existing one and extend it; don't write a new one unless the lead agrees. One job JSON per shot → frames. What it must do:
   - render each distinct look of a set (camera, props, lights) once as a plate: Cycles on CUDA, short passes of a few samples, denoised, shared by every frame and shot that needs it;
   - lay the cast's cards in per frame: upright, facing the camera, soles on the floor or mark, depth-tested against the set, a soft contact shadow, a mild rig tint, no ink around the quad, no background glow over a face;
   - warp a slow camera move (under 5 px per frame) between key frames instead of rendering every frame;
   - resume from disk, hold the GPU lock per chunk of ≤ 9 min, keep the GPU lightly busy, and retry a crashed pass in a spare Blender.
   Measure passes per minute, crashes per pass and card-compositing seconds per frame ON FRAMES WITH FIGURES, then project the whole episode from those (target ≤ ~12 h). Before a long GPU job, ask the user to approve the GPU clock limit in CLAUDE.local.md; it is gone after a restart.

YOUR SCOPE. You own and edit ONLY these paths:
- series/<series>/inventory.md (all but its "Cast" section)
- models/<series>/blender/**, models/assets/<series>/blender/**
- video_N/tmp/world/**, video_N/tmp/frames/**
- video_N/tmp/coord/status_world.md, video_N/tmp/coord/world_to_*.md
Everything else is read-only for you. The lead writes the job JSONs and card PNGs (paths in contracts §6). Never edit or rebuild the world while the lead's final render runs: every plate would go stale.

COORDINATION RULES (word for word, binding):
- Ownership: edit only your own paths. To get a change elsewhere, write a request in video_N/tmp/coord/<from>_to_<to>.md and tell the user.
- GPU: only one GPU job at a time on this PC (Blender, Remotion, chrome-headless-shell). Before starting one, check video_N/tmp/coord/gpu.lock. If it is free, write your session name, the job and the start time into it, and delete it when the job ends. If it is taken, wait or do non-GPU work. Long renders run in --max-min 9 chunks and free the lock between chunks.
- Git: no commits unless the user asks. Never run checkout, reset, stash, clean or anything else that rewrites the working tree, because the other sessions share this folder.
- Status: keep video_N/tmp/coord/status_<session>.md current: what's done, what's in progress, what's blocked, and the next step.
- Ask the user before a render longer than about 15 minutes, and before anything that costs credits.
- Done means: a checklist of what was built, how to check it (stills, a sheet, or a command), and the open issues, all written to your status file and reported to the user.
Added rules: session names are lead, world, cast. gpu.lock holds one line: "<session> | <job> | <ISO start time>", taken atomically (no-clobber) and deleted only if it still holds your line; a lock older than 2 h with no matching process may be cleared only after asking the user. No new pip/npm packages without asking the user. Never stop a process another session started. Blender: always headless with --gpu-backend opengl; temp files only in video_N/tmp/.

BEFORE YOU BUILD ANYTHING: read the files above, then show the user a short plan of your own work (steps, what each produces, time estimates, open questions) and wait for their OK.

ORDER OF WORK:
1. Style test (the gate): the main room fully modelled, textured and dressed, in two rigs; about 6 frames at 1920x1080 (the opening wide, a waist-up single, a two-shot, an insert, a day wide with the window), with grey silhouette cards until the lead drops real test cards in video_N/tmp/coord/test_cards/. Side-by-side sheets against the approved stills, if there are any (`py scripts/compare_sheet.py`), for the user. Build nothing further until the user approves the look.
2. Every set and room in every rig it is used in; marks.json, ground.json, layout json. Tell the user when marks.json lands (it unblocks the lead's shot list).
3. The shot renderer, its benchmark and the projected total; one end-to-end test job with real moving parts (a slow push-in, a door opening, a card behind a table edge, a lie card, a mirror).
4. Contact sheets of every room in every rig (960x540); every dyn object and light verified in a rendered still.

5. series/<series>/inventory.md brought up to date: every set, room, prop, vehicle and texture, what builds it, its dyn name and its rigs. The world is kept for the whole series, so the next episode starts from this list.

DONE LOOKS LIKE: inventory.md current; every set built headless from models/<series>/blender/ with one command; every room in every rig; marks.json covering the contracts; every contract name working; the shot renderer with its documented job format, benchmark and projected episode time; the sheets. Write the checklist, how to check each item and the open issues in status_world.md, put the final job format and the line "BLENDER WORLD FINAL" in world_to_lead.md, and tell the user.
```
