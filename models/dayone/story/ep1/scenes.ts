// Episode 1: staging and shot list of all 18 scenes (video_1/script.md), on world's floor plan (marks.json; the ASCII
// plan is in models/dayone/bl/layout.py). One entry per cut: [cue, shot, changes at the cut]. Cues are line ids (the
// cut lands 2 f before the line's first word); ["id", s] = s seconds into the line. The cut follows the speaker;
// consecutive lines of one character stay in one shot; reaction singles, inserts of the named object (world's insert
// cameras via C()), wides at openings. Faces follow each line's audio tags (direct.ts TAG_EXPR); explicit `expr` here
// are the listeners' reactions, or `hold: true` where the tag's default would read wrong.
//
// Camera aim: singles and groups are shot from the side of the room's main camera (`<room>.cam`) unless `from`
// names another cam mark ("cam_rev", "cam_door", ...). Cards always face the lens.
import { defineScenes, W, S, G, I, C, M, F, X, type SceneDef, type PropState, type Changes } from "../direct";
import type { V3 } from "../marks";

const HIDE: PropState = { hide: true };
const SHOW: PropState = { hide: false };
const SHAKY = { shakyHands: true } as const;
const SHAKY_SWEAT = { shakyHands: true, sweat: true } as const;

// ---------------- props: where each one is, scene by scene (world's rest spot unless set here) ----------------
/** the kitchen sink basin (sc 5: every bottle in it) */
const SINK: V3[] = [[-4.78, 0.84, -4.66], [-4.64, 0.84, -4.58], [-4.5, 0.84, -4.7], [-4.7, 0.84, -4.76], [-4.56, 0.84, -4.8], [-4.42, 0.84, -4.6]];
const KEYS_DOOR: V3 = [1.55, 0.0, -6.3], WALLET_DOOR: V3 = [1.62, 0.0, -6.5];
/** sc 18: the toy truck on the driveway in front of Rosie; the wheel sits on it (world's toy_wheel_on offset) */
const TOY_DRIVE: V3 = [-9.25, 0.01, 3.55];
const WHEEL_OFF: V3 = [0.12, 0.03, 0.1];
const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];

const base = (n: number): Record<string, PropState> => ({
  // the hole is open until Ben patches it (sc 12); the patch and the tub only exist from then on
  hole_patch: n < 12 ? HIDE : SHOW,
  spackle: n === 12 ? SHOW : HIDE,
  // bottles: on show until sc 5 (in the sink), gone after
  ...Object.fromEntries([1, 2, 3, 4, 5, 6].map((i) => [`bottle_${i}`, n < 5 ? {} : n === 5 ? { at: SINK[i - 1] } : HIDE])),
  keys: n === 3 || n === 4 ? { at: KEYS_DOOR } : {},
  wallet: n === 3 || n === 4 ? { at: WALLET_DOOR } : {},
  plate_1: n === 10 ? SHOW : HIDE, plate_2: n === 10 ? SHOW : HIDE, plate_3: n === 10 ? SHOW : HIDE,
  letter: n === 13 ? SHOW : HIDE,
  leaflet: n >= 6 ? SHOW : HIDE, pill_bottle: n >= 6 ? SHOW : HIDE,
  sixpack: n === 11 ? SHOW : HIDE,
  tarp: n <= 7 ? SHOW : HIDE,
  truck_hood: { open: n >= 8 ? 1 : 0 },
  garage_door: { open: [8, 9, 14, 15, 18].includes(n) ? 1 : 0 },
  side_door: { open: n === 7 ? 1 : 0 },
  gloria_car: [8, 9, 14].includes(n) ? SHOW : HIDE,
  gloria_car_hood: [8, 9, 14].includes(n) ? { open: n === 9 ? 1 : 0 } : HIDE,
  jen_car_hood: { open: n === 15 ? 1 : 0 },
  sign_floor: n < 18 ? SHOW : HIDE,
  sign_wall: n < 18 ? HIDE : SHOW,
  toy_wheel: n < 18 ? {} : { at: add(TOY_DRIVE, WHEEL_OFF) },
  toy_truck: n < 18 ? {} : { at: TOY_DRIVE },
  wrench: {},
  bath_door: { open: 1 },
});

/** the toy truck rolls (sc 18): small hops along +x after `cue`, the wheel riding on it */
const roll = (cue: string): [[string, number], Changes][] =>
  [0.3, 0.55, 0.8, 1.05, 1.3, 1.55, 1.8, 2.05].map((t, k) => {
    const p: V3 = [TOY_DRIVE[0] + 0.12 * (k + 1), TOY_DRIVE[1], TOY_DRIVE[2]];
    return [[cue, t], { props: { toy_truck: { at: p }, toy_wheel: { at: add(p, WHEEL_OFF) } } }];
  });

export const EP1: SceneDef[] = [
  // ---------------------------------------------------------------- 1 hallway, night: Ben wakes; the premise
  {
    n: 1, set: "home", rig: "night",
    cast: {
      ben: { at: "hallway.floor", expr: "tired" },
      jen: { at: "hallway.jen_in", expr: "scared", pose: "stand" },
      rosie: { at: "hallway.rosie_in", expr: "scared", pose: "peek" },
    },
    props: base(1),
    shots: [
      [0, C("hallway.cam_low", { push: 0.0015 })],
      ["1_2", C("hallway.cam_hole")],
      ["1_3", S("jen", "MCU", { from: "cam_rev", third: 1 }), { ben: { at: "hallway.mid", expr: "worried" } }],
      ["1_4", S("rosie", "MCU", { from: "cam_rev", third: -1 })],
      ["1_5", G(["jen", "rosie"], "MS", { from: "cam_rev" }), { jen: { pose: "shield" } }],
      ["1_6", S("ben", "MS", { third: -1 }), { ben: { pose: "offer" }, jen: { expr: "scared" } }],
      ["1_7", S("jen", "MCU", { from: "cam_rev", third: 1 }), { jen: { expr: "flinch", hold: true, marks: { bruiseWrist: true } }, ben: { pose: "stand" } }],
      ["1_8", X(), { jen: { hold: false } }],
      ["1_9", C("hallway.cam_hole")],
      ["1_10", S("rosie", "MCU", { from: "cam_rev", third: -1 }), { rosie: { pose: "cower", expr: "scared" } }],
      ["1_11", S("ben", "MCU", { third: -1 })],
      ["1_12", C("hallway.cam_bottle")],
      ["1_13", M("ben", [0.9, 1.5, -9.03]), { ben: { at: "hallway.window", view: "back" } }],
      ["1_15", S("jen", "MCU", { from: "cam_rev", third: 1 }), { ben: { view: "front", expr: "shock" }, jen: { pose: "stand", marks: {} } }],
      ["1_16", S("ben", "CU", { third: -1 }), { jen: { at: "hallway.rosie_door", expr: "scared" }, rosie: { at: "hallway.rosie_door", off: [0.4, 0, 0.3], pose: "stand" } }],
      ["1_17", S("jen", "MCU", { from: "cam", third: 1 }), { jen: { expr: "scared", hold: true } }],
      ["1_18", S("ben", "CU", { third: -1, push: 0.0015 }), { jen: { hide: true }, rosie: { hide: true } }],
    ],
  },
  // ---------------------------------------------------------------- 2 kitchen + hallway, night: the list of three
  {
    n: 2, set: "home", rig: "night",
    cast: { ben: { at: "kitchen.living", expr: "worried" } },
    props: base(2),
    shots: [
      [0, W("kitchen")],
      ["2_2", C("hallway.cam_hole")],
      ["2_3", C("kitchen.cam_cereal")],
      ["2_4", C("kitchen.cam_notice")],
      ["2_5", S("ben", "MCU", { from: "cam_rev" })],
      ["2_6", X(), { ben: { expr: "sad", hold: true } }],
      ["2_7", F("hallway.rosie_door", { az: 180, V: 2.1, h0: 1.0 }), { ben: { expr: "ashamed", hold: false }, props: { rosie_door: { open: 0.08 } } }],
    ],
  },
  // ---------------------------------------------------------------- 3 Rosie's room, night: the suitcase; the callback; the keys
  {
    n: 3, set: "home", rig: "night",
    cast: {
      jen: { at: "rosie_room.closet", expr: "tired", view: "back" },
      rosie: { at: "rosie_room.bed", expr: "tired", pose: "sit" },
      ben: { at: "hallway.ben_rosie", expr: "soft" },
    },
    props: { ...base(3), closet_door: { open: 0 }, keys: {}, wallet: {} },
    shots: [
      [0, W("rosie_room")],
      ["3_1", S("jen", "MCU", { third: 1 }), { jen: { view: "front" } }],
      ["3_3", C("rosie_room.cam_toy"), { jen: { at: "rosie_room.jen_bed" } }],
      ["3_4", S("rosie", "MCU", { from: "cam_bed", third: -1 }), { rosie: { pose: "point" } }],
      ["3_5", S("jen", "MCU", { from: "cam_bed", third: 1 }), { rosie: { pose: "sit", expr: "sad" } }],
      ["3_7", C("rosie_room.cam_suitcase"), { props: { closet_door: { open: 1 } } }],
      ["3_8", S("jen", "CU", { from: "cam_bed", third: 1 }), { props: { closet_door: { open: 0 } } }],
      ["3_10", S("jen", "MCU", { from: "cam_bed", third: 1 })],
      ["3_11", S("ben", "MCU", { room: "hallway", from: "cam", third: -1 }), { jen: { expr: "scared" } }],
      ["3_12", X()],
      ["3_13", C("hallway.cam_keys", { lift: 2.6 }), { props: { keys: { at: KEYS_DOOR }, wallet: { at: WALLET_DOOR } }, ben: { pose: "offer" } }],
      ["3_14", S("jen", "MCU", { from: "cam_bed", third: 1 })],
      ["3_16", X(), { rosie: { pose: "wave" } }],
      ["3_17", S("ben", "CU", { room: "hallway", from: "cam", third: -1 }), { ben: { pose: "stand" }, rosie: { pose: "sit" } }],
    ],
  },
  // ---------------------------------------------------------------- 4 bathroom mirror, night: the plan out loud
  {
    n: 4, set: "home", rig: "night",
    cast: { ben: { at: "bathroom.mirror", expr: "pained", pose: "hold", marks: SHAKY } },
    props: base(4),
    shots: [
      [0, W("bathroom")],
      ["4_1", X()],
      ["4_2", M("ben", [3.95, 1.5, -3.02]), { ben: { pose: "stand", view: "back" } }],
      ["4_4", S("ben", "CU", { from: "cam_single" }), { ben: { view: "front" } }],
      ["4_5", M("ben", [3.95, 1.5, -3.02]), { ben: { view: "back" } }],
      ["4_6", S("ben", "MCU", { from: "cam_single" }), { ben: { view: "front", pose: "hands_hips" } }],
      ["4_7", W("bathroom", { push: 0.0012 }), { ben: { pose: "stand" } }],
    ],
  },
  // ---------------------------------------------------------------- 5 kitchen, morning (Day 1): the bottles; DAY 1
  {
    n: 5, set: "home", rig: "morning",
    cast: {
      jen: { at: "kitchen.opening", expr: "tired" },
      ben: { at: "kitchen.ben_sink", expr: "soft", pose: "hold", marks: SHAKY },
      rosie: { at: "kitchen.rosie_fridge", expr: "happy", hide: true },
    },
    props: { ...base(5), bottle_3: { hand: ["ben", "R"] } },
    fx: { calendar: 0 },
    shots: [
      [0, W("kitchen")],
      ["5_1", S("jen", "MCU", { from: "cam_rev", third: 1 })],
      ["5_2", X()],
      [["5_2", 1.0], C("kitchen.cam_sink"), { props: { bottle_3: { at: SINK[2], hand: undefined } } }],
      ["5_3", S("ben", "MCU", { third: -1 }), { ben: { pose: "stand" } }],
      ["5_4", S("jen", "MCU", { from: "cam_rev", third: 1 })],
      ["5_6", S("rosie", "MCU", { from: "cam_rev", third: -1 }), { rosie: { hide: false } }],
      ["5_7", G(["ben", "rosie"], "MS")],
      ["5_8", C("kitchen.cam_calendar"), { fx: { calendar: 1 } }],
      ["5_9", S("ben", "CU", { third: -1 })],
      ["5_10", S("jen", "MCU", { from: "cam_rev", third: 1 }), { rosie: { expr: "happy" } }],
    ],
  },
  // ---------------------------------------------------------------- 6 kitchen, morning: the clinic; Jen has to go
  {
    n: 6, set: "home", rig: "morning",
    cast: {
      ben: { at: "kitchen.ben_phone", expr: "worried", pose: "phone", marks: SHAKY_SWEAT },
      jen: { at: "kitchen.jen_coffee", expr: "suspicious" },
      rosie: { at: "kitchen.table_rosie", expr: "neutral", pose: "sit" },
    },
    props: base(6),
    fx: { calendar: 1 },
    shots: [
      [0, G(["ben", "jen"], "MS")],
      ["6_1", S("ben", "MCU", { third: -1 })],
      ["6_3", S("jen", "MCU", { from: "cam_rev", third: 1 }), { ben: { pose: "stand" } }],
      ["6_5", S("jen", "CU", { from: "cam_rev", third: 1 })],
      ["6_6", S("ben", "MCU", { third: -1 })],
      ["6_7", S("jen", "MCU", { from: "cam_rev", third: 1 })],
      ["6_8", X(), { jen: { pose: "point" } }],
      ["6_9", S("ben", "MCU", { third: -1 }), { jen: { pose: "arms_crossed" } }],
      ["6_10", X(), { ben: { pose: "phone" }, jen: { hide: true } }],
      ["6_11", C("kitchen.cam_counter"), { ben: { pose: "stand" } }],
      ["6_12", S("ben", "MS", { third: -1 }), { ben: { pose: "hold" } }],
    ],
  },
  // ---------------------------------------------------------------- 7 garage, day: the tow truck; the tools; Rosie helps
  {
    n: 7, set: "home", rig: "day",
    cast: {
      ben: { at: "garage.tarp", expr: "soft", marks: SHAKY },
      rosie: { at: "garage.rosie_side", expr: "smile" },
    },
    props: base(7),
    shots: [
      [0, C("garage.cam_tarp")],
      ["7_1", S("rosie", "MCU", { from: "cam_bay", third: 1 })],
      ["7_2", G(["ben", "rosie"], "MS", { from: "cam_bay" })],
      [["end", "7_2"], W("garage"), { props: { tarp: HIDE }, ben: { expr: "happy" }, rosie: { expr: "shock" } }],
      ["7_3", X(), { rosie: { expr: "happy" } }],
      ["7_4", C("garage.cam_sign")],
      ["7_5", S("ben", "CU", { third: -1 })],
      ["7_7", S("rosie", "MCU", { from: "cam_bay", third: 1 })],
      ["7_8", S("ben", "MCU", { from: "cam_bay", third: -1 }), { ben: { at: "garage.truck_side" }, props: { truck_hood: { open: 1 } } }],
      ["7_9", S("rosie", "MCU", { from: "cam_bay", third: 1 }), { rosie: { pose: "point" } }],
      ["7_10", C("garage.cam_tools"), { rosie: { pose: "stand" } }],
      ["7_11", G(["ben", "rosie"], "MS", { from: "cam_bay" }), { ben: { pose: "work" } }],
    ],
  },
  // ---------------------------------------------------------------- 8 driveway, day: Gloria checks; her car dies
  {
    n: 8, set: "home", rig: "day",
    cast: {
      ben: { at: "driveway.ben_door", expr: "soft" },
      rosie: { at: "driveway.rosie_door", expr: "happy" },
      gloria: { at: "driveway.gloria_door", expr: "angry", pose: "hands_hips" },
    },
    props: base(8),
    shots: [
      [0, W("driveway")],
      ["8_1", S("gloria", "MCU", { from: "cam_rev", third: 1 })],
      ["8_2", S("rosie", "MCU", { from: "cam_door", third: -1 }), { rosie: { pose: "wave" } }],
      ["8_3", S("gloria", "MCU", { from: "cam_rev", third: 1 }), { rosie: { pose: "stand" }, gloria: { pose: "point" } }],
      ["8_4", X(), { gloria: { pose: "hands_hips" } }],
      ["8_5", S("ben", "MCU", { from: "cam_door", third: -1 }), { gloria: { expr: "suspicious" } }],
      ["8_6", G(["ben", "gloria"], "MS", { from: "cam_door" }), { gloria: { pose: "arms_crossed" } }],
    ],
  },
  // ---------------------------------------------------------------- 9 at Gloria's car, day: the fix; the plant
  {
    n: 9, set: "home", rig: "day",
    cast: {
      ben: { at: "driveway.gloria_car", expr: "determined", pose: "work" },
      rosie: { at: "driveway.rosie_car", expr: "happy" },
      gloria: { at: "driveway.curb", expr: "suspicious", pose: "arms_crossed" },
    },
    props: { ...base(9), wrench: { hand: ["rosie", "R"] } },
    shots: [
      [0, G(["ben", "rosie"], "MS")],
      ["9_1", X()],
      ["9_2", S("rosie", "MCU", { third: 1 }), { rosie: { pose: "hold" } }],
      // Ben stands between this cam and the engine: off screen for the insert
      ["9_3", S("ben", "CU", { third: -1 }), { props: { wrench: { hand: ["ben", "R"] } }, rosie: { pose: "stand" }, ben: { expr: "determined" } }], // engine insert dropped: world's engine sits inside the car body
      ["9_4", S("gloria", "MCU", { from: "cam_rev", third: 1 }), { gloria: { pose: "stand" } }],
      ["9_6", S("ben", "MCU", { third: -1 }), { ben: { pose: "stand" }, props: { wrench: { hand: ["ben", "R"] } } }],
      ["9_7", S("gloria", "MCU", { from: "cam_rev", third: 1 })],
      ["9_9", S("rosie", "MCU", { third: 1 }), { rosie: { pose: "wave" }, gloria: { expr: "smile" } }],
      ["9_10", S("ben", "CU", { third: -1 })],
    ],
  },
  // ---------------------------------------------------------------- 10 kitchen, night: Jen home; dinner made
  {
    n: 10, set: "home", rig: "night",
    cast: {
      jen: { at: "kitchen.opening", expr: "tired" },
      rosie: { at: "kitchen.table_rosie", expr: "happy", pose: "sit" },
      ben: { at: "kitchen.sink", expr: "soft", marks: SHAKY_SWEAT },
    },
    props: base(10),
    fx: { calendar: 1 },
    shots: [
      [0, W("kitchen")],
      ["10_1", S("jen", "MCU", { from: "cam_opening", third: 1 })],
      ["10_2", S("rosie", "MCU", { third: -1 }), { rosie: { pose: "wave" } }],
      ["10_3", C("kitchen.cam_letter"), { rosie: { pose: "sit" } }],
      [["10_3", 1.8], X()],
      ["10_4", S("ben", "MCU", { third: -1 }), { jen: { expr: "suspicious" } }],
      ["10_5", X(), { ben: { pose: "hold" } }],
      ["10_6", S("jen", "MCU", { from: "cam_opening", third: 1 })],
      ["10_7", S("rosie", "MCU", { third: -1 })],
      ["10_8", S("jen", "CU", { from: "cam_opening", third: 1 })],
    ],
  },
  // ---------------------------------------------------------------- 11 back door, night: Ray; the six-pack; no
  {
    n: 11, set: "home", rig: "night",
    cast: {
      ben: { at: "kitchen.back_door", off: [0.8, 0, 0.5], expr: "worried", marks: SHAKY_SWEAT },
      ray: { at: "kitchen.back_door_out", expr: "happy", pose: "hold" },
      jen: { at: "hallway.watch", expr: "worried" },
    },
    props: { ...base(11), back_door: { open: 1 }, sixpack: { hand: ["ray", "R"] } },
    fx: { calendar: 1 },
    shots: [
      [0, C("kitchen.cam_backdoor")],
      ["11_1", S("ray", "MCU", { room: "kitchen", from: "cam_ray", third: -1 })],
      ["11_2", S("ben", "CU", { third: -1 })],
      ["11_3", S("ray", "MCU", { room: "kitchen", from: "cam_ray", third: -1 }), { ray: { pose: "offer" } }],
      ["11_4", S("ben", "CU", { third: -1 })],
      ["11_5", S("ray", "MCU", { room: "kitchen", from: "cam_ray", third: -1 }), { ray: { pose: "point" } }],
      ["11_6", S("ben", "MCU", { third: -1 })],
      ["11_7", S("ray", "MCU", { room: "kitchen", from: "cam_ray", third: -1 }), { ray: { pose: "hold" } }],
      ["11_8", C("kitchen.cam_backdoor"), { ray: { expr: "suspicious" } }],
      [["end", "11_8"], X(), { props: { back_door: { open: 0 } }, ray: { hide: true } }],
      ["11_9", S("ben", "MCU", { third: -1 }), { ben: { pose: "hold" } }],
      ["11_10", S("jen", "MCU", { room: "kitchen", from: "cam_opening", free: true, third: 1 })],
    ],
  },
  // ---------------------------------------------------------------- 12 hallway, midnight: the patch
  {
    n: 12, set: "home", rig: "night",
    cast: {
      ben: { at: "hallway.patch", expr: "ashamed", pose: "work", marks: SHAKY_SWEAT },
      jen: { at: "hallway.rosie_door", off: [0, 0, -0.5], expr: "shock" },
    },
    props: { ...base(12), hole_patch: HIDE },
    shots: [
      [0, W("hallway", { cam: "cam_rev" })],
      ["12_1", S("jen", "MCU", { from: "cam", third: 1 })],
      ["12_2", S("ben", "MCU", { from: "cam_rev", third: -1 })],
      ["12_3", C("hallway.cam_hole"), { props: { hole_patch: SHOW }, ben: { hide: true } }],
      [["12_3", 1.2], S("jen", "CU", { from: "cam", third: 1 }), { ben: { hide: false } }],
      ["12_5", S("ben", "MCU", { from: "cam_rev", third: -1 }), { ben: { pose: "stand" } }],
      ["12_6", S("jen", "MCU", { from: "cam", third: 1 }), { jen: { expr: "worried" } }],
      ["12_7", S("ben", "MCU", { from: "cam_rev", third: -1 })],
      ["12_8", X()],
      ["12_10", W("hallway", { cam: "cam_rev", push: 0.001 }), { jen: { hide: true }, ben: { pose: "work" } }],
    ],
  },
  // ---------------------------------------------------------------- 13 kitchen, morning (Day 2): Child Services
  {
    n: 13, set: "home", rig: "morning",
    cast: {
      jen: { at: "kitchen.jen_table", expr: "tired", pose: "hold" },
      ben: { at: "kitchen.table_stand", expr: "worried", hide: true },
    },
    props: { ...base(13), letter: { hand: ["jen", "R"] } },
    fx: { calendar: 2 },
    shots: [
      [0, C("kitchen.cam_calendar")],
      ["13_1", X()],
      [["13_1", 1.0], C("kitchen.cam_letter"), { props: { letter: { hand: undefined } } }],
      ["13_2", S("jen", "MCU", { from: "cam_table", third: 1 }), { ben: { hide: false }, props: { letter: { hand: ["jen", "R"] } } }],
      ["13_4", S("jen", "CU", { from: "cam_table", third: 1 })],
      ["13_5", S("ben", "MCU", { third: -1 }), { jen: { expr: "scared" } }],
      ["13_7", S("jen", "MCU", { from: "cam_table", third: 1 })],
    ],
  },
  // ---------------------------------------------------------------- 14 at the garage door, day: Gloria pays $60
  {
    n: 14, set: "home", rig: "day",
    cast: {
      ben: { at: "driveway.ben_door", expr: "soft" },
      gloria: { at: "driveway.gloria_door", expr: "happy" },
    },
    props: base(14),
    fx: { calendar: 2 },
    shots: [
      [0, W("driveway")],
      ["14_1", S("gloria", "MCU", { from: "cam_rev", third: 1 })],
      ["14_3", S("ben", "MCU", { from: "cam_door", third: -1 }), { ben: { pose: "phone" } }],
      ["14_4", S("gloria", "MCU", { from: "cam_rev", third: 1 }), { ben: { pose: "stand" } }],
      ["14_5", X()],
      ["14_6", S("gloria", "CU", { from: "cam_rev", third: 1 })],
      ["14_7", X()],
      ["14_8", G(["ben", "gloria"], "MS", { from: "cam_door" }), { gloria: { at: "driveway.gloria_walk", walk: 2.4, expr: "smile" } }],
    ],
  },
  // ---------------------------------------------------------------- 15 driveway, night: Jen's car runs; "...Thanks."
  {
    n: 15, set: "home", rig: "night",
    cast: {
      jen: { at: "driveway.jen_walk", expr: "tired" },
      ben: { at: "driveway.jen_car", expr: "soft", pose: "work" },
    },
    props: base(15),
    shots: [
      [0, W("driveway")],
      ["15_1", S("jen", "MCU", { from: "cam_jen_car", third: 1 })],
      [["15_2", 0.6], X(), { jen: { at: "driveway.jen_by_car", walk: 1.6 } }],
      ["15_3", S("ben", "MCU", { from: "cam_jen_car", third: -1 }), { ben: { pose: "stand" } }],
      ["15_4", S("jen", "CU", { from: "cam_jen_car", third: 1 })],
      ["15_5", X()],
      ["15_6", S("ben", "CU", { from: "cam_jen_car", third: -1 })],
      ["15_7", S("jen", "MCU", { from: "cam_jen_car", third: 1 }), { ben: { expr: "soft" } }],
    ],
  },
  // ---------------------------------------------------------------- 16 kitchen, morning (Day 3): the payoff
  {
    n: 16, set: "home", rig: "morning",
    cast: {
      ben: { at: "kitchen.table_ben", expr: "neutral", pose: "phone" },
      rosie: { at: "kitchen.table_rosie", expr: "happy", pose: "sit" },
      jen: { at: "kitchen.opening", expr: "suspicious" },
    },
    props: base(16),
    fx: { calendar: 3 },
    shots: [
      [0, C("kitchen.cam_calendar")],
      ["16_1", X()],
      ["16_2", S("rosie", "MCU", { third: -1 })],
      ["16_3", S("ben", "CU", { from: "cam_table" })],
      ["16_6", S("jen", "MCU", { from: "cam_opening", third: 1 })],
      ["16_8", S("ben", "MCU", { from: "cam_table" })],
      ["16_9", X(), { ben: { pose: "offer" }, jen: { expr: "soft", hold: true } }],
      ["16_10", S("rosie", "MCU", { third: -1 }), { rosie: { pose: "wave" } }],
    ],
  },
  // ---------------------------------------------------------------- 17 diner, evening: coffee, not beer
  {
    n: 17, set: "diner", rig: "diner",
    cast: {
      jen: { at: "diner.booth_jen", expr: "worried" },
      rosie: { at: "diner.booth_rosie", expr: "happy" },
      ben: { at: "diner.booth_ben", expr: "soft" },
      gloria: { at: "diner.booth_stand", expr: "happy", pose: "hands_hips" },
      extra_a: { at: "diner.extra_1", expr: "suspicious" },
      extra_b: { at: "diner.extra_2", expr: "suspicious" },
      extra_c: { at: "diner.extra_3", expr: "suspicious", pose: "arms_crossed" },
    },
    props: {},
    shots: [
      [0, W("diner")],
      ["17_1", S("gloria", "MCU", { third: 1 }), { gloria: { expr: "happy", hold: true, pose: "point" } }],
      ["17_2", W("diner", { cam: "cam_rev" }), { gloria: { hold: false } }],
      ["17_3", X(), { gloria: { pose: "hands_hips" } }],
      ["17_4", C("diner.cam_mug")],
      [["17_4", 1.6], S("jen", "MCU", { from: "cam_booth" })],
      ["17_5", C("diner.cam_pancakes")],
      [["17_5", 1.1], X(), { rosie: { pose: "wave" } }],
      ["17_6", S("gloria", "MCU", { third: 1 }), { rosie: { pose: "stand" } }],
      ["17_7", X(), { gloria: { expr: "soft", hold: true, pose: "stand" } }],
      ["17_8", S("jen", "MCU", { from: "cam_booth" })],
      ["17_9", G(["jen", "rosie", "ben"], "MS", { from: "cam_booth" }), { jen: { expr: "soft", hold: true } }],
    ],
  },
  // ---------------------------------------------------------------- 18 driveway + Rosie's room, sunset: he fixes things now
  {
    n: 18, set: "home", rig: "sunset",
    cast: {
      rosie: { at: "driveway.rosie_sign", expr: "happy" },
      ben: { at: "driveway.ben_sign", expr: "soft" },
      jen: { at: "driveway.jen_sign", expr: "soft" },
    },
    props: { ...base(18), closet_door: { open: 0 }, rosie_door: { open: 1 } },
    fx: { calendar: 3, sign: false },
    beats: roll("18_4"),
    shots: [
      [0, W("driveway")],
      ["18_1", C("driveway.cam_sign_lit"), { fx: { sign: true } }],
      [["18_1", 1.4], X(), { rosie: { pose: "point" } }],
      ["18_2", S("ben", "MCU", { from: "cam_door", third: -1 }), { rosie: { pose: "stand" } }],
      ["18_3", G(["ben", "rosie"], "MS", { from: "cam_door" }), { ben: { pose: "offer" } }],
      ["18_4", I("prop:toy_truck", "34", { size: 0.55 }), { ben: { pose: "stand" } }],
      [["18_4", 1.2], S("rosie", "MCU", { from: "cam_door", third: 1 }), { rosie: { pose: "wave" } }],
      ["18_5", C("hallway.cam_hole")],
      [["18_5", 1.4], C("driveway.cam_jen_car")], // the whole car ("My car runs"): its engine sits inside the body
      ["18_6", C("kitchen.cam_calendar")],
      ["18_7", C("rosie_room.cam_suitcase"), {
        jen: { at: "rosie_room.closet", view: "back", hide: true }, props: { closet_door: { open: 1 } },
        rosie: { at: "rosie_room.bed", pose: "hold", expr: "tired" }, ben: { at: "rosie_room.ben_bed", pose: "stand", expr: "soft" },
      }],
      ["18_8", S("jen", "MCU", { from: "cam_rev", third: 1 }), { jen: { view: "front", hide: false }, props: { closet_door: { open: 0 }, toy_truck: { hand: ["rosie", "R"] }, toy_wheel: HIDE } }],
      ["18_9", S("jen", "CU", { from: "cam_rev", third: 1 })],
      ["18_10", G(["ben", "rosie"], "MS", { from: "cam_bed" }), { jen: { at: "rosie_room.door", expr: "tearful", hold: true } }],
      ["18_11", S("ben", "MCU", { from: "cam_bed", third: -1 })],
      ["18_12", X()],
      ["18_13", S("rosie", "MCU", { from: "cam_bed", third: 1 })],
      ["18_14", S("ben", "CU", { from: "cam_bed", third: -1 })],
      ["18_15", W("rosie_room", { cam: "cam_rev", push: 0.0008 }), { jen: { expr: "soft", hold: true } }],
    ],
  },
];

defineScenes(EP1);
