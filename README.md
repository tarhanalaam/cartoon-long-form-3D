<div align="center">

# Cartoon 3D Long Form

**10–12 minute cartoon story episodes: flat 2D characters acting in a lit 3D world, built with Claude Code.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Blender](https://img.shields.io/badge/Blender-5.3-orange)
![Node](https://img.shields.io/badge/Node-26-339933)
![Remotion](https://img.shields.io/badge/Remotion-4.0-blue)
![Python](https://img.shields.io/badge/Python-3-3776AB)

<img src="video_1/thumbnail_A_tired.jpg" alt="Thumbnail of Day One, part 1" width="800">

</div>

## Contents

- [About](#about)
- [Screenshots](#screenshots)
- [How it works](#how-it-works)
- [Getting started](#getting-started)
- [Usage](#usage)
- [Project structure](#project-structure)
- [What is not included](#what-is-not-included)
- [License](#license)
- [Acknowledgments](#acknowledgments)

## About

A pipeline for making animated story episodes on one PC, with no AI video generator.

- **Picture:** Blender builds the sets and renders every frame. Characters are flat cards drawn in code.
- **Voice:** one ElevenLabs voice per character, with no narrator. Upright subtitles are speech, italic ones are thoughts.
- **Sound:** music and sound effects are synthesized in Python, with no samples.
- **Workflow:** three Claude Code sessions (lead, world, cast) build an episode together, following [SKILL.md](SKILL.md).

### Episode 1: *He Woke Up as the Drunk She Feared*

Ben, a sober mechanic, wakes up as Frank Hale, the drunk whose wife and daughter are afraid of him. It runs 10:40. The story deals with alcohol abuse and fear at home; no violence is shown.

## Screenshots

| | |
|---|---|
| ![Waking up in the hallway](docs/images/wake.jpg) | ![A stranger in the window](docs/images/window.jpg) |
| ![In the garage](docs/images/garage.jpg) | ![Fixing a car](docs/images/driveway.jpg) |
| ![At the diner](docs/images/diner.jpg) | ![Rosie's bedroom](docs/images/bedroom.jpg) |

## How it works

```mermaid
flowchart LR
    A[Script] --> B[Voices<br>ElevenLabs]
    B --> C[Timing and shots<br>TypeScript]
    C --> D[Picture<br>Blender + Canvas2D cards]
    C --> E[Subtitles and phones<br>Remotion]
    B --> F[Music and SFX<br>Python]
    D --> G[Assembly<br>ffmpeg]
    E --> G
    F --> G
    G --> H[1920x1080 MP4]
```

## Getting started

### Requirements

| Tool | Version | Used for |
|---|---|---|
| [Node.js](https://nodejs.org) | 26 | Overlay and character cards |
| [Python](https://www.python.org) | 3 | Voice, sound, checks, assembly |
| [Blender](https://www.blender.org) | 5.3 | Sets and final frames |
| [ffmpeg](https://ffmpeg.org) | on the PATH | Audio decoding and encoding |
| NVIDIA GPU | with CUDA | Cycles rendering |
| [Claude Code](https://claude.com/claude-code) | | Writing and running the episodes |
| [ElevenLabs](https://elevenlabs.io) | plan with a commercial license | Voices |

### Install

```sh
git clone https://github.com/tarhanalaam/cartoon-long-form-3D.git
cd cartoon-long-form-3D
npm ci
pip install -r requirements.txt
```

Set the `BLENDER` environment variable if Blender is not in its default folder.

## Usage

### Build episode 1's world

The 3D sets and textures are generated from code. This takes about 3 minutes and needs no GPU:

```sh
py models/dayone/blender/build.py       # -> models/assets/dayone/blender/world.blend
```

### Check the shots and preview the overlay

```sh
sh models/dayone/film/export.sh check   # checks every shot and lists the flagged ones
npm run studio                          # subtitles and phone screens (C-Overlay)
```

### Render the picture

This needs Windows and an NVIDIA GPU, and takes many hours.

```sh
sh models/dayone/film/export.sh final video_1/tmp/film
py models/dayone/blender/render_jobs.py video_1/tmp/film --plan   # how much work there is
py models/dayone/film/run_final.py video_1/tmp/film               # run again to resume
```

### Start your own series

1. Open Claude Code in the project root.
2. Ask it to read [SKILL.md](SKILL.md) and start a new series.
3. Approve each step when asked: plan, script, designs, drafts, final render.

[CLAUDE.md](CLAUDE.md) holds the author's own project rules and the active series. Replace them with yours.

### Scripts

Each script has a usage note at the top. On Windows use `py`; elsewhere use `python3`.

```sh
py scripts/voice_lines.py parse video_1        # script -> line list
py scripts/voice_lines.py blocks video_1       # check and group the voice takes
py scripts/scan_frames.py video.mp4            # find blank or frozen frames
py scripts/contact_sheet.py sheet.jpg 3 *.jpg  # grid of stills
```

## Project structure

```
├── SKILL.md           the method: rules, pipeline, story formula
├── CLAUDE.md          project rules for Claude Code
├── models/
│   ├── captions/      subtitles, phone screens, end card (Remotion)
│   ├── dayone/        episode 1: sets (Blender), cast, shots and film tools
│   └── assets/fonts/  Nunito
├── scripts/           voice, checks, overlay rendering
├── templates/
│   ├── audio/         music, sound effects, mix
│   └── coord/         contracts and prompts for the three sessions
├── series/dayone/     story bible, progress, episode 1 script and voices
├── video_1/           thumbnails and description of episode 1
└── docs/images/       pictures used here
```

## What is not included

| Left out | How to get it |
|---|---|
| `models/assets/dayone/` (built Blender files and textures) | Run the [world build](#build-episode-1s-world) |
| The finished MP4 | Not in git: it is over GitHub's 100 MB file limit |

Some paths in the episode 1 film tools are fixed to `video_1`.

## License

Released under the [MIT License](LICENSE).

- The [Nunito](models/assets/fonts/OFL-Nunito.txt) font is under the SIL Open Font License.
- [Remotion](https://www.remotion.dev/license) has its own license. It is free for individuals and small teams; larger companies need a paid one.

## Acknowledgments

- [Blender](https://www.blender.org), [Remotion](https://www.remotion.dev), [ffmpeg](https://ffmpeg.org)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) for word timings
- [Best-README-Template](https://github.com/othneildrew/Best-README-Template) for the layout
