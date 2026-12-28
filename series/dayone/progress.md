# Day One: progress

**Every new session (lead, world, cast) reads this first, then `bible.md` (story, characters, voices), then `inventory.md` (what is built).** The lead updates it after every milestone and before a session ends. Helpers send their part in their status file. Facts only; rules live in SKILL.md.

## Now (2026-12-26)
- **Episode 1 (`video_1`):** delivered 2026-12-26 as `video_1/video_1.mp4` (10:40.5, all picture from Blender, all checks passed). The user called it done on 2026-12-26. **Upload planned for 2027-01-01:** the YouTube account isn't verified yet, and custom thumbnails need that.
- **Thumbnails:** `video_1/thumbnail_A_tired.jpg` and `thumbnail_B_angry.jpg` ("WRONG BODY", healthy Ben facing burnt-out Frank in a cracked mirror, the layout the user asked for); the user hasn't picked one yet. Made by `series/dayone/ep1/thumb/make.py`.
- **Changed after the drafts:** the opening (01_01) is a drop from the ceiling to Ben's face. In 8 diner shots the bench cut through Ben and Jen; cards now have an `over` box (`blender/comp.py`, set in `film/export.ts`) inside which furniture never cuts a figure.
- **Known small flaw:** Rosie's legs barely show under the diner table.
- **Episode 2:** not started. No premise, plan or script yet.

## Done
| What | State |
|---|---|
| Script, 4 voices, takes | done for ep. 1 |
| World (`home`, `diner`), renderer | done, "BLENDER WORLD FINAL" 2026-12-23; two fixes on 2026-12-24 (a wall poking into the hallway, glow over faces) |
| Cast | done, approved by the user 2026-12-23 |
| Shots | 189, drafts approved by the user 2026-12-24 |
| Sound | remixed for the new shots 2026-12-25 |
| Subtitles, phones, end card | done, unchanged since the first version |

## State of the world at the end of ep. 1 (ep. 2 starts here)
- Bottles gone. Hole patched (`hole_patch` shown, `hole_debris` hidden). Calendar on day 3.
- Tow truck uncovered (`tarp` hidden, `tarp_pile` as the story needs). HALE AUTO sign up and lit (`sign_wall` shown, `sign_floor` hidden, `sign_glow` on).
- Rosie's toy fixed (`toy_wheel` on the truck). Jen's car runs. Suitcase zipped, still in the closet.
- Bank: $1,271.40. Garage loan: $4,200 past due by the 30th.
- Relationships and open threads: the two ledgers in `bible.md`.

## What the user wants (from their reviews)
- Whole bodies or waist-up, never too close, nobody cut off, nobody through a wall. Open on the whole body, then zoom slowly into the face. For someone lying down: the camera looks straight down from the ceiling and sinks slowly to the face, never from the side (it shows the figure is flat; user, 2026-12-25).
- Rich textures made by us, roomy sets, natural-looking damage.
- Strong emotion in script, voices and faces. Violence is never shown.
- About 18 shots a minute.

## Open questions
- Retake of voice line 1_2: not decided.
- Nothing in `series/` or `models/dayone/` is backed up (Git ignores it).

## Starting episode 2
1. New lead session: read SKILL.md, CLAUDE.md and the three files in this folder.
2. Follow SKILL.md "Pipeline" from step 1 (episode idea) with the threads in `bible.md`.
3. Paths in `models/dayone/film/` and `models/dayone/blender/common.py` that say `video_1` must point to `video_2`.
4. The helper prompts come from `templates/coord/`. World and cast only add what `inventory.md` lacks.
5. Done 2026-12-26: `video_1/` was cleaned (only the film, thumbnails and description are left). What code and later episodes need from ep. 1 is in `series/dayone/ep1/`: script, voice takes and timings, `audio/` (mix.py, timeline.py, cues), overlays, thumbnail files. Older notes that name `video_1/voice`, `video_1/audio` or `video_1/tmp/coord` mean that folder. The rendered frames are gone: changing an ep. 1 shot means rendering it again.

## Log
- 2026-12-21: series planned; script, voices and first sets.
- 2026-12-22: first ep. 1 delivered; the user rejected the picture. Rebuild in Blender decided.
- 2026-12-23: new world and new cast done.
- 2026-12-24: ep. 1 re-shot (189 shots), drafts approved.
- 2026-12-25: GO; final render started. SKILL.md, CLAUDE.md and the templates rewritten; this folder's progress and inventory files added.
