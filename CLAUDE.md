# Start of every session
- **Read `SKILL.md` (project root) in full before doing anything else**, and again at the start of every episode. Follow it and don't go off script: when a request conflicts with the skill, follow the skill and say so.
- **Then read the active series' files, in this order:** `series/dayone/progress.md` (where we are), `bible.md` (story, characters), `inventory.md` (what is built). Keep them current: the next episode may be made by new sessions that know nothing else.
- **Who holds what:** SKILL.md = general rules for any episode. This file = facts about this project and this PC. `series/<slug>/` = facts and progress of one series. Don't repeat a rule in two files. `series/` is published: private notes go in `private/` (git-ignored).
- **Keep this file under 75 lines, always** (user): when adding a line, merge or cut an old one.

# Project rules (user)
- **Format:** long-form, series-based story episodes, 16:9 at 1920x1080, 10-12 min each. No more vertical shorts.
- **Engine:** Blender renders every picture, for every episode and series, never three.js (user, 2026-12-22). World, textures and characters are all made by us.
- **Folders:** each episode gets `video_N/` in the project root, numbered across all series (restarted at 1 on 2026-12-17). Each series has `series/<slug>/bible.md`, code in `models/<slug>/` and assets in `models/assets/<slug>/`. 
- **Active series: "Day One" (`dayone`).** One series at a time: `models/` holds only this one, and it stays until the user says the series is discontinued (SKILL.md "Keeping a series' world").
- **Reference implementation (for SKILL.md):** `models/dayone/` (`film/`, `story/`, `blender/`, `cast/`). Git ignores `models/assets/*` (except fonts): the built files exist only on the author's PC and are rebuilt from the series code. Some paths in `film/` are fixed to `video_1`.
- **Who does what:** the lead writes the script and generates the voice takes through the ElevenLabs connector; the user approves the script and reviews the takes.
- **Temp files go only in `video_N/tmp/`** (Remotion in `tmp/remotion/`; sound caches in `video_N/audio/_cache/`), never in the project root, `out/` or the system temp. `tmp/` can go when the episode is done.
- **Preview:** VS Code can't play AAC. Keep AAC in the deliverable and make an Opus copy: `ffmpeg -i video_N.mp4 -c:v copy -c:a libopus tmp/video_N_opus.mp4`.
- **Reports and studies** are styled, self-contained `.html` pages next to their material, not Markdown.

# Git workflow (user, 2026-12-25; replaces the global Git rules here)
- **Branch:** every video is made on `main`, no separate branches. If one exists anyway, bring it into `main` by **fast-forward only** once its work is done (rebase on `main`, `git merge --ff-only <branch>`), then delete it.
- **Working commits:** a short message of about 3 words, **no letter**.
- **Every 5 working commits, squash them into 1** with the next letter and about 3 words. Only squashed commits have a letter:
  `A: Fresh Start` → 5 working commits → squash → `A: Fresh Start`, `B: Add Diner Props` → 5 more → `C: …`
- **After `Z:`,** squash the whole history into one `A:` commit and start over.
- Commit when the user asks. A push, and a force push after a squash, need the user's OK each time.

# Workspace
- **Root:** `README.md`, `SKILL.md`, `CLAUDE.md`, `requirements.txt`, `docs/images/` (README pictures), `templates/` (`audio/`, `coord/`), `scripts/`, `models/`, `series/dayone/` (`progress.md`, `bible.md`, `inventory.md`).
- **models/:** `frame.json` + `frame.ts` (the one output size), `captions/` (subtitles, phone, end card, `compositions.tsx` = cast's registry), `assets/` (Remotion's publicDir; `fonts/Nunito.ttf`), `dayone/`.
- **Remotion entry:** `scripts/remotion/index.ts` → `Root.tsx`, which imports one registry per session. Importing a missing file breaks the bundle.
- **Per episode:** `script.md`, `description.md`, `voice/` (`lines.json`, `words.json`, `scenes.json`, takes, `lines/`, `review.html`), `audio/` (`dialogue.wav`, `mix.wav`, stems), `video_N.mp4`, `tmp/` (`coord/`, `film/` = jobs, cards and frames, `frames/_units/` = rendered plates, `overlay.mov`, `check/`).

**Film tools** (`models/<series>/`, in the order they run):
| Command | Does |
|---|---|
| `sh film/export.sh check \| draft <dir> [ids] \| final <dir> [ids]` | checks the shots, writes the jobs |
| `SESSION=lead py film/run_final.py video_N/tmp/film` | characters + final render; run again to resume |
| `py blender/render_jobs.py <jobs dir> --plan` | how much is left |
| `py film/sound_index.py video_N/tmp/film`, then `py video_N/audio/mix.py` | shot times for the sound, then the mix |
| `py film/assemble.py <film dir> <overlay.mov> <mix.wav> <out.mp4> [--from F --to F] [--check]` | frames → finished film |

**Scripts** (`scripts/`, each has a usage header; shared helpers in `common.py`):
- **Voice:** `voice_lines.py parse|synth|blocks video_N`, `voice_takes.py fetch|cut|place|review video_N`, `word_times.py`, `trim_pauses.py`.
- **Checks:** `scan_frames.py <mp4|dir> [--expect N] [--allow f,..]`, `contact_sheet.py out.jpg cols imgs... [--width W]`, `compare_sheet.py out.jpg --ours ... --ref ...`, `study_reference.py <target.mp4> <out_dir>`.
- **Overlay:** `remotion/render_ep.mjs <Comp> video_N <cuts> [scale] [first-last]` (env CODEC=prores, SESSION), `remotion_stills.mjs <Comp> <out prefix> <frames> <scale>`.

# Tools
- **Node 26,** packages pinned in `package.json` (`npm ci`).
- **Python 3** is `py`, packages in `requirements.txt`. ffmpeg on the PATH; the scripts decode with it because PyAV rejects faster-whisper's decoder.
- **Blender 5.3** (the env var `BLENDER` overrides the default path). Cycles on CUDA.
- **This PC** (GPU limits, speeds, account budget, past results): `CLAUDE.local.md`, git-ignored. Read it if present.
