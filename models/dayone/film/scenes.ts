// Episode 1, the re-shoot (2026-12-24): all 18 scenes staged in world's Blender rooms with the new cast.
// User's notes on the first picture that shaped this: open on Ben's whole body in the hallway, then a slow zoom into his
// face; nobody cut off; singles waist-up; wides with whole bodies; no card through a wall.
// Positions are [x, z] in metres (+x east, +z south to the street) or marks of blender/marks.json. Azimuths: where the
// camera stands seen from the figure (0 south, 90 east, 180 north, 270 west). One entry per cut: [cue, shot, changes].
import { define, S, G, K, C, I, X, type Scene, type PropState } from "./direct";
import type { V3 } from "./space";

const HIDE: PropState = { hidden: true }, SHOW: PropState = { hidden: false };
const SHAKY = { shakyHands: true } as const, SWEAT = { shakyHands: true, sweat: true } as const;

/** the state of the house in scene n (what earlier scenes changed stays changed) */
const base = (n: number): Record<string, PropState> => ({
  hole_patch: n <= 12 ? HIDE : SHOW, hole_debris: n < 12 ? SHOW : HIDE,
  ...Object.fromEntries([1, 2, 3, 4, 5, 6].map((i) => [`bottle_${i}`, n < 5 ? SHOW : HIDE])),
  ...(n === 3 || n === 4 ? { keys: { p: KEYS }, wallet: { p: WALLET } } : {}),
  ...Object.fromEntries([1, 2, 3].map((i) => [`plate_${i}`, n === 10 ? SHOW : HIDE])),
  letter: n === 13 ? SHOW : HIDE, leaflet: n >= 7 ? SHOW : HIDE, pill_bottle: n >= 7 ? SHOW : HIDE, sixpack: n === 11 ? SHOW : HIDE,
  tarp: n < 7 ? SHOW : n === 7 ? SHOW : HIDE, tarp_pile: n > 7 ? SHOW : HIDE,
  gloria_car: [8, 9, 14].includes(n) ? SHOW : HIDE, gloria_car_hood: { rot: n === 9 ? 55 : 0, ...([8, 9, 14].includes(n) ? {} : { hidden: true }) },
  jen_car: SHOW, garage_door: { lift: [8, 9, 14, 15, 18].includes(n) ? 2.85 : 0 },
  sign_floor: n < 18 ? SHOW : HIDE, sign_wall: n < 18 ? HIDE : SHOW,
});
const KEYS: V3 = [1.02, 0.01, -5.62], WALLET: V3 = [1.22, 0.0, -5.6];
const TOY: V3 = [14.05, 0.0, 3.75];

export const EP1: Scene[] = [
  // ------------------------------------------------------------ 1 hallway, night
  {
    n: 1, set: "home", rig: "night", props: base(1),
    cast: {
      ben: { at: "hallway.floor", expr: "tired", awake: false },
      jen: { at: [1.3, -1.0], expr: "scared", hide: true }, // flat cards: never seen from above
      rosie: { at: [1.95, -0.62], expr: "scared", pose: "peek", hide: true },
    },
    shots: [
      // the opening (user, 2026-12-25): from the ceiling, straight down on his whole body; the camera sinks to his face and stops
      [0, K([0.55, 2.6, -3.16], [0.55, 0, -3.16], 52, { to: { p: [0.55, 1.13, -3.68], look: [0.55, 0, -3.68] } })],
      [["word", "1_1", "Why"], X(), { ben: { awake: true, expr: "worried", hold: true } }],
      [["word", "1_2", "fist"], C("hallway.cam_hole"), { jen: { hide: false }, rosie: { hide: false } }],
      ["1_3", G(["jen", "rosie"], "FS", 140), { ben: { at: [1.15, -3.45], hold: false, expr: "worried" } }],
      ["1_4", S("rosie", "MCU", 150, 1)],
      ["1_5", G(["jen", "rosie"], "MS", 140), { jen: { pose: "shield" }, rosie: { pose: "cower" } }],
      ["1_6", K([4.95, 1.42, -2.3], [0.9, 0.86, -2.02], 43), { ben: { pose: "offer" }, jen: { expr: "scared", hold: true } }],
      ["1_7", S("jen", "MCU", 150, 0), { jen: { expr: "flinch", hold: true, marks: { bruiseWrist: true } }, ben: { pose: "stand" } }],
      ["1_8", X(), { jen: { hold: false } }],
      ["1_9", C("hallway.cam_hole")],
      ["1_10", G(["jen", "rosie"], "MCU", 145), { rosie: { pose: "cower", expr: "scared", hold: true } }],
      ["1_11", S("ben", "MS", 100, -1), { ben: { marks: SHAKY } }],
      ["1_12", I("bottle_6", 0.55, 60, 38)],
      ["1_13", K([3.6, 0.98, -1.75], [2.62, 1.3, 0.9], 31, { blur: 2 }), { ben: { at: [2.6, -0.9], view: "back", hide: false }, reflect: { who: "ben", plane: 0, alpha: 0.86 }, jen: { hide: true }, rosie: { hide: true } }],
      ["1_15", G(["jen", "rosie"], "MS", 140), { reflect: null, jen: { hide: false, pose: "stand", marks: {} }, rosie: { hide: false, pose: "stand" }, ben: { at: [1.15, -3.45], view: "front", expr: "shock" } }],
      ["1_16", S("ben", "MCU", 95, -1)],
      ["1_17", K([2.75, 1.5, -1.15], [1.1, 0.9, -5.6], 44), { ben: { at: [2.9, -3.6], view: "back" }, jen: { at: [1.35, -5.35], expr: "scared", hold: true }, rosie: { at: [0.42, -5.15], expr: "scared", hold: true } }],
      ["1_18", S("ben", "CU", 95, 0, { push: 0.1 }), { ben: { at: [1.15, -3.45], view: "front" }, jen: { hide: true }, rosie: { hide: true } }],
    ],
  },
  // ------------------------------------------------------------ 2 kitchen, night: the list of three
  {
    n: 2, set: "home", rig: "night", props: base(2),
    cast: { ben: { at: [9.75, -6.0], expr: "worried", marks: SHAKY }, rosie: { at: [1.05, -6.65], expr: "scared", pose: "peek", hide: true } },
    shots: [
      [0, K([10.9, 1.6, -1.5], [8.35, 1.0, -8.4], 44)],
      ["2_2", C("hallway.cam_hole")],
      ["2_3", C("kitchen.cam_cereal")],
      ["2_4", C("kitchen.cam_notice")],
      ["2_5", S("ben", "MS", 15, -1)],
      ["2_6", S("ben", "CU", 15, 0), { ben: { expr: "sad", hold: true } }],
      ["2_7", K([1.25, 1.2, -3.1], [1.0, 0.92, -6.5], 34, { who: ["rosie"] }), { ben: { hide: true }, rosie: { hide: false }, props: { rosie_door: { rot: 70 } } }],
    ],
  },
  // ------------------------------------------------------------ 3 Rosie's room, night
  {
    n: 3, set: "home", rig: "night", props: { ...base(3), keys: HIDE, wallet: HIDE },
    cast: {
      jen: { at: [0.55, -8.55], expr: "tired" },
      rosie: { at: "rosie_room.bed", expr: "tired", pose: "sit" },
      ben: { at: [0.95, -5.35], expr: "soft" },
    },
    shots: [
      [0, K([-1.9, 1.45, -7.3], [0.75, 0.82, -9.75], 47, { who: ["jen", "rosie"] })],
      ["3_2", S("jen", "MCU", 300, 1)],
      ["3_3", S("rosie", "MCU", 285, -1), { rosie: { pose: "point" } }],
      [["3_3", 1.5], C("rosie_room.cam_toy"), { lights: { rosie_nightlight: 4 } }],
      ["3_4", S("rosie", "MCU", 285, -1), { rosie: { pose: "sit" }, lights: { rosie_nightlight: 1 } }],
      ["3_5", G(["jen", "rosie"], "MS", 290), { rosie: { expr: "sad", hold: true } }],
      ["3_6", S("jen", "MCU", 300, 1)],
      ["3_7", C("rosie_room.cam_suitcase"), { props: { closet_door: { rot: 95 } }, lights: { closet_light: 1 } }],
      ["3_8", S("jen", "MS", 310, 1), { props: { closet_door: { rot: 0 } }, lights: { closet_light: 0 } }],
      ["3_10", S("jen", "CU", 300, 0)],
      ["3_11", S("ben", "FS", 15, 0), { jen: { expr: "scared", hold: true } }],
      ["3_12", S("jen", "MCU", 300, 1), { jen: { hold: false } }],
      ["3_13", S("ben", "MS", 15, -1), { ben: { pose: "offer" } }],
      [["word", "3_13", "Keep"], I([1.12, 0.02, -5.61], 0.5, 20, 48), { props: { keys: { hidden: false, p: KEYS }, wallet: { hidden: false, p: WALLET } }, lights: { hall_bulb: 4 }, ben: { pose: "stand" } }],
      ["3_14", S("jen", "MCU", 300, 1), { lights: { hall_bulb: 1 } }],
      ["3_15", S("jen", "CU", 305, 0)],
      ["3_16", S("rosie", "MCU", 285, -1), { rosie: { pose: "wave", hold: false } }],
      ["3_17", S("ben", "MCU", 15, 0)],
    ],
  },
  // ------------------------------------------------------------ 4 bathroom, night: the plan out loud
  {
    n: 4, set: "home", rig: "night", props: base(4),
    cast: { ben: { at: [3.6, -9.75], expr: "pained", view: "back", pose: "hold", marks: SHAKY } },
    shots: [
      [0, K([3.72, 1.5, -6.35], [3.5, 0.98, -10.4], 40), { reflect: { who: "ben", plane: -10.97, mirror: true } }],
      ["4_2", K([4.18, 1.58, -9.0], [3.45, 1.5, -11.6], 33), { ben: { at: [3.3, -10.05], pose: "stand" } }],
      ["4_4", K([3.98, 1.42, -10.5], [3.75, 1.26, -7.7], 35, { blur: 2 }), { reflect: null, ben: { at: [3.75, -7.7], view: "front", pose: "stand" } }],
      ["4_5", K([4.18, 1.58, -9.0], [3.45, 1.5, -11.6], 33), { ben: { at: [3.3, -10.05], view: "back", pose: "stand" }, reflect: { who: "ben", plane: -10.97, mirror: true } }],
      ["4_6", K([3.98, 1.36, -10.5], [3.75, 1.13, -7.7], 42, { blur: 1.5 }), { reflect: null, ben: { at: [3.75, -7.7], view: "front", pose: "hands_hips", marks: {} } }],
      ["4_7", S("ben", "CU", 178, 0, { push: 0.06 }), { ben: { pose: "stand" } }],
    ],
  },
  // ------------------------------------------------------------ 5 kitchen, morning (day 1): bottles down the sink
  {
    n: 5, set: "home", rig: "morning", day: 0,
    props: { ...base(5), ...Object.fromEntries([[3, 7.33, -10.62], [4, 7.45, -10.78], [5, 7.6, -10.66], [1, 7.68, -10.8]].map(([i, x, z]) => [`bottle_${i}`, { hidden: false, p: [x, 0.7, z] as V3 }])) },
    cast: {
      jen: { at: [6.15, -6.7], expr: "tired" },
      ben: { at: [8.75, -9.8], expr: "soft", marks: SHAKY },
      rosie: { at: [6.0, -9.35], expr: "happy", hide: true },
    },
    shots: [
      [0, K([10.6, 1.55, -5.5], [7.3, 0.98, -8.9], 50)],
      ["5_2", S("jen", "MCU", 60, -1)],
      [["word", "5_2", "sink"], C("kitchen.cam_sink")],
      ["5_3", S("ben", "MS", 40, 1)],
      [["word", "5_3", "Behind"], X(), { ben: { pose: "offer" } }],
      ["5_4", S("jen", "MCU", 60, -1), { ben: { pose: "stand" } }],
      ["5_6", S("rosie", "MS", 40, -1), { rosie: { hide: false } }],
      ["5_7", G(["ben", "rosie"], "FS", 350), { ben: { at: [7.0, -9.45] }, rosie: { at: [5.95, -9.3] } }],
      ["5_8", C("kitchen.cam_calendar"), { day: 1 }],
      
      ["5_9", S("ben", "MCU", 35, 1), { rosie: { pose: "stand" } }],
      ["5_10", S("jen", "MCU", 60, -1)],
    ],
  },
  // ------------------------------------------------------------ 6 kitchen, morning: the clinic; Jen has to go
  {
    n: 6, set: "home", rig: "morning", props: base(6),
    cast: {
      ben: { at: [9.75, -9.2], expr: "worried", pose: "phone", held: "phone", marks: SWEAT },
      jen: { at: [6.3, -6.6], expr: "suspicious", pose: "hold", held: "mug" },
      rosie: { at: "kitchen.table_rosie", expr: "smile", pose: "sit" },
    },
    shots: [
      [0, K([10.6, 1.55, -4.6], [7.9, 1.0, -8.0], 50)],
      ["6_1", S("ben", "MCU", 0, 1)],
      ["6_3", S("jen", "MCU", 50, -1), { ben: { pose: "stand", held: null } }],
      ["6_4", S("jen", "MS", 50, -1), { jen: { pose: "stand", held: null } }],
      ["6_6", S("ben", "MS", 0, 1), { ben: { pose: "offer" } }],
      ["6_7", S("jen", "MCU", 50, -1), { ben: { pose: "stand" } }],
      ["6_8", X(), { jen: { pose: "point" } }],
      ["6_9", K([10.6, 1.55, -4.6], [7.9, 1.0, -8.0], 50), { jen: { pose: "arms_crossed", expr: "angry", hold: true } }],
      ["6_10", S("ben", "MCU", 0, 0), { ben: { pose: "phone", held: "phone" }, jen: { hide: true } }],
      ["6_12", S("ben", "MS", 0, 0), { ben: { pose: "hold", held: "mug" } }],
    ],
  },
  // ------------------------------------------------------------ 7 garage, day: the tow truck
  {
    n: 7, set: "home", rig: "day", props: base(7),
    cast: { ben: { at: [14.05, -4.6], expr: "soft", marks: SHAKY }, rosie: { at: [13.3, -4.25], expr: "smile" } },
    shots: [
      [0, K([13.35, 1.55, -0.45], [14.45, 1.0, -5.4], 52)],
      ["7_1", S("rosie", "MS", 335, 1), { rosie: { pose: "point" } }],
      ["7_2", G(["ben", "rosie"], "MS", 335), { rosie: { pose: "stand" }, ben: { pose: "offer" } }],
      [["end", "7_2"], K([13.35, 1.55, -0.45], [14.45, 1.0, -5.4], 52), { props: { tarp: HIDE, tarp_pile: SHOW }, ben: { expr: "shock", pose: "stand" }, rosie: { expr: "happy", pose: "wave" } }],
      [["word", "7_3", "And"], C("garage.cam_tools")],
      ["7_4", C("garage.cam_sign")],
      [["word", "7_4", "His"], S("ben", "MCU", 330, -1)],
      ["7_6", S("ben", "CU", 330, 0)],
      ["7_7", S("rosie", "MCU", 335, 1), { rosie: { pose: "stand" } }],
      ["7_8", C("garage.cam_engine"), { props: { truck_hood: { rot: 55 } } }],
      [["word", "7_8", "Nothing"], S("ben", "MCU", 330, -1)],
      ["7_9", S("rosie", "MCU", 335, 0), { rosie: { pose: "wave" } }],
      ["7_10", C("garage.cam_rosie_tools")],
      [["7_10", 1.1], S("ben", "MCU", 330, -1)],
      ["7_11", G(["ben", "rosie"], "FS", 335), { rosie: { pose: "stand", expr: "happy" } }],
    ],
  },
  // ------------------------------------------------------------ 8 driveway, day: Gloria checks; her car dies
  {
    n: 8, set: "home", rig: "day", props: base(8),
    cast: { ben: { at: [15.25, 0.95], expr: "soft" }, rosie: { at: [14.35, 1.05], expr: "happy" }, gloria: { at: [13.1, 2.35], expr: "angry", pose: "hands_hips" } },
    shots: [
      [0, K([9.5, 1.5, 3.05], [14.1, 1.08, 1.35], 40)],
      ["8_1", S("gloria", "MCU", 215, 1)],
      ["8_2", S("rosie", "MS", 335, -1), { rosie: { pose: "wave" } }],
      ["8_3", S("gloria", "MCU", 215, 1), { rosie: { pose: "stand" } }],
      [["word", "8_3", "And"], K([9.5, 1.5, 3.05], [14.1, 1.08, 1.35], 40), { gloria: { pose: "point" } }],
      ["8_4", S("gloria", "MCU", 215, 0), { gloria: { pose: "hands_hips" } }],
      ["8_5", S("ben", "MCU", 340, -1), { ben: { pose: "offer" } }],
      ["8_6", S("gloria", "MS", 215, 1), { gloria: { pose: "arms_crossed" }, ben: { pose: "stand" } }],
    ],
  },
  // ------------------------------------------------------------ 9 at Gloria's car: the fix; the plant
  {
    n: 9, set: "home", rig: "day", props: base(9),
    cast: { ben: { at: [13.55, 2.75], expr: "determined", pose: "work" }, rosie: { at: [12.35, 2.7], expr: "happy" }, gloria: { at: [11.35, 4.4], expr: "suspicious", pose: "arms_crossed" } },
    shots: [
      [0, K([11.3, 1.5, -1.35 + 1.9], [12.75, 0.95, 4.0], 55)],
      ["9_1", G(["ben", "rosie"], "MS", 200)],
      ["9_2", S("rosie", "MCU", 200, 1), { rosie: { pose: "hold", held: "wrench" } }],
      ["9_3", C("driveway.cam_car_engine"), { rosie: { pose: "stand", held: null } }],
      [["word", "9_3", "Clean"], S("ben", "MCU", 195, -1), { ben: { held: "wrench" } }],
      ["9_4", S("gloria", "MCU", 250, 1), { gloria: { pose: "stand" } }],
      ["9_6", S("ben", "MCU", 195, -1), { ben: { pose: "offer", held: null } }],
      ["9_8", X()],
      ["9_9", G(["ben", "rosie"], "FS", 205), { rosie: { pose: "wave" }, ben: { expr: "happy", hold: true } }],
      ["9_10", S("ben", "CU", 195, 0), { ben: { hold: false } }],
    ],
  },
  // ------------------------------------------------------------ 10 kitchen, night: Jen home; dinner made
  {
    n: 10, set: "home", rig: "night", props: base(10), lights: { kitchen_pendant: 0.55 },
    cast: { jen: { at: [6.1, -6.6], expr: "tired" }, rosie: { at: "kitchen.table_rosie", expr: "happy", pose: "sit" }, ben: { at: [9.35, -9.55], expr: "soft", marks: SWEAT } },
    shots: [
      [0, K([10.5, 1.55, -4.9], [7.45, 0.98, -8.6], 48)],
      ["10_2", S("rosie", "MCU", 290, -1), { rosie: { pose: "wave" } }],
      ["10_3", I([8.0, 0.78, -7.98], 0.95, 20, 42), { rosie: { pose: "sit" }, lights: { kitchen_pendant: 0.22 } }],
      [["word", "10_3", "What"], S("jen", "MCU", 55, -1), { lights: { kitchen_pendant: 0.55 } }],
      ["10_4", S("ben", "MS", 40, 1), { ben: { pose: "offer" }, jen: { expr: "suspicious" } }],
      ["10_5", S("ben", "MCU", 40, 0), { ben: { pose: "hold", expr: "pained", hold: true } }],
      [["word", "10_5", "Thats"], S("jen", "MCU", 55, -1)],
      ["10_7", S("rosie", "MCU", 290, -1), { ben: { pose: "stand", hold: false } }],
      ["10_8", S("jen", "CU", 55, 0)],
    ],
  },
  // ------------------------------------------------------------ 11 back door, night: Ray and the six-pack
  {
    n: 11, set: "home", rig: "night", lights: { kitchen_pendant: 0.55 }, props: { ...base(11), back_door: { rot: 88 }, sixpack: { hidden: false, hand: ["ray", "R"], yaw: 0 } },
    cast: {
      ben: { at: [9.45, -9.45], expr: "worried", marks: SWEAT },
      ray: { at: [10.78, -11.35], expr: "happy", pose: "hold" },
      jen: { at: [5.7, -5.2], expr: "worried" },
    },
    shots: [
      [0, K([8.95, 1.45, -5.35], [10.05, 1.0, -10.6], 38, { who: ["ben", "ray"] })],
      ["11_2", S("ben", "MCU", 50, -1)],
      ["11_3", S("ray", "MS", 0, 1), { ray: { pose: "hold" } }],
      ["11_4", S("ben", "CU", 50, 0)],
      ["11_5", S("ray", "MCU", 0, 1)],
      ["11_6", S("ben", "MS", 50, -1)],
      ["11_7", S("ray", "MCU", 0, 1)],
      ["11_8", K([8.95, 1.45, -5.35], [10.05, 1.0, -10.6], 38, { who: ["ben", "ray"] }), { ray: { expr: "suspicious", hold: true } }],
      ["11_9", S("ben", "MS", 50, -1), { ben: { pose: "hold" }, ray: { hide: true }, props: { back_door: { rot: 0 }, sixpack: { hidden: true, hand: null } } }],
      ["11_10", S("jen", "MCU", 75, 1), { ben: { pose: "stand" } }],
      ["11_11", X()],
    ],
  },
  // ------------------------------------------------------------ 12 hallway, midnight: the patch
  {
    n: 12, set: "home", rig: "night", props: base(12),
    cast: { ben: { at: [0.7, -3.3], expr: "ashamed", pose: "work", view: "back", marks: SWEAT }, jen: { at: [1.1, -5.4], expr: "shock" } },
    shots: [
      [0, K([4.6, 1.4, -2.0], [0.9, 0.92, -3.95], 42)],
      ["12_1", S("jen", "MCU", 25, 1)],
      ["12_2", S("ben", "MCU", 75, -1), { ben: { view: "front", held: "putty" } }],
      ["12_3", C("hallway.cam_hole"), { props: { hole_patch: SHOW } }],
      [["12_3", 1.2], S("jen", "MCU", 25, 1)],
      ["12_5", S("ben", "MS", 75, -1), { ben: { pose: "stand", held: null } }],
      ["12_6", K([4.6, 1.4, -2.0], [0.9, 0.92, -3.95], 42), { jen: { expr: "worried" } }],
      ["12_8", S("jen", "MCU", 25, 1)],
      [["word", "12_9", "This"], S("ben", "MS", 75, -1), { ben: { pose: "work", held: "putty", expr: "tired", hold: true } }],
      ["12_10", K([4.6, 1.4, -2.0], [0.9, 0.92, -3.6], 40, { push: 0.12 }), { jen: { hide: true }, ben: { view: "back", held: null } }],
    ],
  },
  // ------------------------------------------------------------ 13 kitchen, morning (day 2): Child Services
  {
    n: 13, set: "home", rig: "morning", day: 2, props: base(13),
    cast: { jen: { at: [6.55, -6.7], expr: "tired" }, ben: { at: [9.75, -9.2], expr: "worried" } },
    shots: [
      [0, C("kitchen.cam_calendar")],
      [["word", "13_1", "And"], C("kitchen.cam_letter")],
      ["13_2", K([10.6, 1.55, -4.6], [7.9, 1.0, -8.0], 50), { jen: { pose: "hold", held: "letter" }, props: { letter: HIDE } }],
      [["word", "13_2", "Theyre"], S("jen", "MCU", 50, -1)],
      ["13_3", X()],
      ["13_4", S("jen", "CU", 50, 0), { jen: { pose: "stand", held: null } }],
      ["13_5", S("ben", "MCU", 0, 1), { jen: { expr: "scared" } }],
      ["13_7", S("jen", "MCU", 50, -1)],
    ],
  },
  // ------------------------------------------------------------ 14 at the garage door, day: Gloria pays
  {
    n: 14, set: "home", rig: "day", day: 2, props: base(14),
    cast: { ben: { at: [15.1, 1.0], expr: "soft" }, gloria: { at: [13.0, 2.95], expr: "happy" } },
    shots: [
      [0, K([9.4, 1.5, 3.2], [14.1, 1.0, 1.7], 41)],
      [["14_1", 1.0], S("gloria", "MCU", 215, 1)],
      ["14_2", X(), { gloria: { pose: "point" } }],
      ["14_3", S("ben", "MCU", 340, -1), { ben: { pose: "phone", held: "phone" } }],
      ["14_4", S("gloria", "MCU", 215, 1), { ben: { pose: "stand", held: null }, gloria: { pose: "stand" } }],
      ["14_5", S("ben", "MCU", 340, -1)],
      ["14_6", S("gloria", "CU", 215, 0)],
      ["14_8", K([9.4, 1.5, 3.2], [14.1, 1.0, 1.7], 41), { gloria: { pose: "wave" } }],
      [["word", "14_8", "But"], S("ben", "MS", 340, 0)],
    ],
  },
  // ------------------------------------------------------------ 15 driveway, night: Jen's car runs
  {
    n: 15, set: "home", rig: "night", props: base(15), lights: { jen_car_lights: 1, garage_lamp: 1 },
    cast: { jen: { at: [12.65, 4.9], expr: "tired" }, ben: { at: [15.5, 2.1], expr: "soft" } },
    shots: [
      [0, K([11.3, 1.5, 8.6], [15.2, 1.12, 2.6], 42)],
      ["15_2", S("jen", "MCU", 315, -1)],
      ["15_3", S("ben", "MCU", 325, -1), { ben: { pose: "offer" } }],
      ["15_4", S("jen", "MCU", 315, 1), { ben: { pose: "stand" } }],
      ["15_5", S("jen", "CU", 315, 0)],
      ["15_6", S("ben", "MCU", 325, -1)],
      ["15_7", S("jen", "MCU", 315, 1), { ben: { expr: "soft", hold: true } }],
    ],
  },
  // ------------------------------------------------------------ 16 kitchen, morning (day 3): the payoff
  {
    n: 16, set: "home", rig: "morning", day: 3, props: base(16),
    cast: { ben: { at: "kitchen.table_ben", off: [-0.42, 0, 0], expr: "worried", pose: "phone", held: "phone" }, rosie: { at: "kitchen.table_rosie", expr: "happy", pose: "sit" }, jen: { at: [6.3, -7.45], expr: "suspicious" } },
    shots: [
      [0, C("kitchen.cam_calendar")],
      ["16_1", K([8.2, 1.5, -5.3], [7.5, 0.98, -7.95], 60)],
      ["16_2", S("rosie", "MCU", 290, -1), { rosie: { pose: "wave" } }],
      ["16_3", S("ben", "MCU", 345, -1), { rosie: { pose: "sit" } }],
      ["16_6", S("jen", "MCU", 55, -1)],
      ["16_7", G(["ben", "rosie"], "MS", 345)],
      ["16_8", S("ben", "MCU", 345, -1), { ben: { held: null, pose: "stand" } }],
      ["16_9", G(["ben", "rosie"], "MS", 345), { jen: { expr: "soft", hold: true } }],
      ["16_10", S("rosie", "MCU", 290, 0), { rosie: { pose: "wave" } }],
    ],
  },
  // ------------------------------------------------------------ 17 the diner, evening: coffee, not beer
  {
    n: 17, set: "diner", rig: "diner",
    cast: {
      jen: { at: "diner.booth_jen", off: [0.3, 0, 0.3], expr: "worried" }, rosie: { at: [198.85, 1.92], off: [0, 0.5, 0], sit: true, expr: "happy" }, ben: { at: "diner.booth_ben", off: [-0.32, 0, 0], expr: "soft" },
      gloria: { at: [200.35, 0.15], expr: "happy", pose: "hands_hips" },
      extra_a: { at: "diner.extra_1", expr: "suspicious" }, extra_b: { at: "diner.extra_2", expr: "suspicious" }, extra_c: { at: [203.6, -2.7], expr: "suspicious", pose: "arms_crossed" },
    },
    shots: [
      [0, K([198.85, 1.45, -3.05], [198.85, 0.92, 1.3], 40, { who: ["jen", "rosie", "ben"] })],
      [["17_1", 1.3], S("gloria", "MS", 185, 1), { gloria: { pose: "point" } }],
      ["17_2", K([199.6, 1.5, 1.2], [199.6, 1.02, -3.6], 47, { who: ["gloria", "extra_a", "extra_b"] }), { gloria: { at: [199.6, -2.1], pose: "point" }, ben: { hide: true }, jen: { hide: true }, rosie: { hide: true } }],
      ["17_3", S("ben", "MCU", 150, -1), { gloria: { at: [200.35, 0.15], pose: "stand" }, ben: { hide: false }, jen: { hide: false }, rosie: { hide: false } }],
      ["17_4", C("diner.cam_mug")],
      [["17_4", 1.4], S("jen", "MCU", 205, 1)],
      ["17_5", C("diner.cam_pancakes")],
      [["17_5", 1.0], S("rosie", "MCU", 180, 0, { lock: true }), { rosie: { pose: "wave" } }],
      ["17_6", S("gloria", "MCU", 185, 1), { rosie: { pose: "stand" } }],
      ["17_7", S("gloria", "CU", 185, 0), { gloria: { expr: "worried", hold: true, pose: "stand" } }],
      ["17_8", S("jen", "MCU", 205, 1)],
      ["17_9", K([198.85, 1.45, -3.05], [198.85, 0.92, 1.3], 40, { who: ["jen", "rosie", "ben"] }), { jen: { expr: "soft", hold: true } }],
    ],
  },
  // ------------------------------------------------------------ 18 driveway + Rosie's room, sunset: he fixes things now
  {
    n: 18, set: "home", rig: "sunset", day: 3,
    props: { ...base(18), toy_truck: { p: TOY, yaw: 90 }, toy_wheel: HIDE },
    lights: { garage_lamp: 1, sign_glow: 0 },
    cast: { rosie: { at: [14.15, 2.5], expr: "happy" }, ben: { at: [15.1, 2.45], expr: "soft" }, jen: { at: [13.3, 2.9], expr: "soft" } },
    shots: [
      [0, K([13.6, 1.15, 9.4], [14.75, 2.35, 1.6], 46)],
      ["18_1", X(), { rosie: { pose: "point" } }],
      [["word", "18_1", "Its"], C("driveway.cam_sign_lit"), { lights: { sign_glow: 1 } }],
      ["18_2", S("ben", "MCU", 12, -1), { rosie: { pose: "stand" } }],
      ["18_3", G(["ben", "rosie"], "FS", 345), { ben: { pose: "offer" } }],
      ["18_4", I([14.3, 0.08, 3.75], 0.62, 20, 26), { ben: { pose: "stand" } }],
      [["word", "18_4", "Mommy"], S("rosie", "MS", 345, 0), { rosie: { pose: "wave" } }],
      ["18_5", C("hallway.cam_hole")],
      [["word", "18_5", "My"], K([18.95, 1.5, 0.75], [16.75, 0.75, 4.4], 48, { who: [] })],
      [["word", "18_5", "Her"], S("jen", "MCU", 340, 0), { rosie: { pose: "stand" } }],
      ["18_6", C("kitchen.cam_calendar")],
      ["18_7", C("rosie_room.cam_suitcase"), {
        props: { closet_door: { rot: 95 }, toy_truck: { p: [0.55, 0.0, -8.7] as V3, yaw: 60 } }, lights: { closet_light: 1, rosie_nightlight: 1 },
        jen: { at: [0.95, -7.85], expr: "worried" }, rosie: { at: "rosie_room.bed", pose: "sit", expr: "tired" }, ben: { at: [0.1, -10.35], expr: "soft" },
      }],
      ["18_8", S("jen", "MCU", 250, 1), { props: { closet_door: { rot: 0 } }, lights: { closet_light: 0 } }],
      ["18_9", S("jen", "CU", 250, 0)],
      ["18_10", K([-1.9, 1.45, -7.3], [0.75, 0.82, -9.6], 47), { jen: { expr: "tearful", hold: true } }],
      ["18_11", S("ben", "MCU", 300, -1)],
      ["18_12", G(["ben", "rosie"], "MS", 295), { rosie: { expr: "soft" } }],
      ["18_13", S("rosie", "MCU", 285, 1)],
      ["18_14", S("ben", "CU", 300, 0)],
      ["18_15", K([-1.9, 1.45, -7.3], [0.7, 0.86, -9.4], 50, { push: 0.07 }), { jen: { expr: "soft", hold: true } }],
    ],
  },
];
define(EP1);
