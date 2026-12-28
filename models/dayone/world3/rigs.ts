// Per-rig values the three.js side needs (contracts.md section 6, RIG3) plus the blockout's fill light per rig.
// The Blender rigs live in models/dayone/bl/look.py RIGS (same keys). Values are first guesses for the
// blockout stage; the render test (video_1/tmp/sbs) tunes them against the baked look.
export type SetName = "home" | "diner";
export type Rig = "night" | "morning" | "day" | "sunset" | "diner";
export const RIGS: Rig[] = ["night", "morning", "day", "sunset", "diner"];

export type Rig3 = {
  key: [number, number, number];   // world direction TOWARD the key light (the card's light side)
  tint: string; shade: number;     // card multiply colour and shadow-side floor (0..1)
  fog?: { color: string; near: number; far: number };
  grade: string;                   // grade preset name for <Post> (grade.ts GRADES)
};

export const RIG3: Record<Rig, Rig3> = {
  night: { key: [-0.35, 0.75, 0.55], tint: "#c9b4e6", shade: 0.62, grade: "night" },
  morning: { key: [-0.8, 0.35, 0.5], tint: "#ffe0c0", shade: 0.7, grade: "morning" },
  day: { key: [0.35, 0.7, 0.62], tint: "#fff4e8", shade: 0.78, grade: "day" },
  sunset: { key: [0.5, 0.3, 0.8], tint: "#ffc0a0", shade: 0.65, grade: "sunset" },
  diner: { key: [0.1, 0.95, 0.3], tint: "#ffffff", shade: 0.85, grade: "diner" },
};

/** blockout fill: hemisphere sky/ground colours + intensity, so rooms read before any bake */
export const FILL: Record<Rig, { sky: string; ground: string; i: number; bg: string }> = {
  night: { sky: "#5a4f9a", ground: "#2a1f3a", i: 0.9, bg: "#141026" },
  morning: { sky: "#ffe2c8", ground: "#8a6a5a", i: 1.6, bg: "#f2c8a0" },
  day: { sky: "#e8f0ff", ground: "#9a8a70", i: 1.9, bg: "#a8c8ec" },
  sunset: { sky: "#e89a8a", ground: "#5a3a4a", i: 1.2, bg: "#e88a6a" },
  diner: { sky: "#ffffff", ground: "#cfcac0", i: 2.6, bg: "#e8eef4" },
};
