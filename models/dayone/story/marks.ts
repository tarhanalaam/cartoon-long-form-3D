import worldMarks from "../marks.json";
// Rooms and marks of the sets (contracts.md section 3): world's models/dayone/marks.json, plus LEAD_EXTRA below
// (staging spots the story needs, placed on world's layout; world may add real marks with the same names, which then
// win). Cam marks may carry `look` and `fov` (world's wides and its insert cameras).
export type V3 = [number, number, number];
export type Mark = { p: V3; yaw: number; kind: "stand" | "sit" | "lie" | "cam" | "ins"; look?: V3; fov?: number };
export type SetMarks = { rooms: Record<string, [number, number, number, number]>; marks: Record<string, Mark>; spots?: Record<string, { p: V3 }> };
export type SetName = "home" | "diner";

const st = (x: number, z: number, yaw = 0, y = 0): Mark => ({ p: [x, y, z], yaw, kind: "stand" });

/** story-owned extra marks on world's layout */
export const LEAD_EXTRA: Record<SetName, Record<string, Mark>> = {
  home: {
    // sc 1: Jen and Rosie a little further into the hall so a single on them stays inside the hallway box
    "hallway.jen_in": st(0.95, -0.85, 180), "hallway.rosie_in": st(1.35, -0.6, 180),
    // sc 3: Jen at the closet, Rosie in bed; Ben outside the door (in the hallway)
    "rosie_room.jen_bed": st(3.3, -7.3, -90), "hallway.ben_rosie": st(1.0, -5.8, 90),
    // sc 5/6/13/16: kitchen staging
    "kitchen.ben_sink": st(-4.35, -3.9, 180), "kitchen.jen_coffee": st(-2.6, -3.5, -90), "kitchen.ben_phone": st(-3.9, -2.0, 180),
    "kitchen.rosie_fridge": st(-3.3, -3.35, 180), "kitchen.jen_table": st(-5.0, -1.6, 90),
    // sc 7-9, 14: garage + driveway
    "garage.rosie_side": st(-8.9, -0.1, 180), "garage.ben_hood": st(-9.4, -1.2, -90),
    "driveway.ben_car": st(-8.7, 8.95, 0), "driveway.rosie_car": st(-7.2, 8.4, -30), "driveway.gloria_walk": st(-9.6, 6.2, 180),
    "driveway.ben_door": st(-9.4, 2.0, 0), "driveway.gloria_door": st(-8.6, 3.4, 180), "driveway.rosie_door": st(-10.1, 2.4, 20),
    // sc 15/18: Jen's car, the closing three-shot under the sign
    "driveway.jen_walk": st(-10.6, 5.0, 180), "driveway.jen_by_car": st(-11.2, 3.4, -135), "driveway.ben_by_car": st(-12.6, 4.0, 160),
    "driveway.rosie_sign": st(-9.2, 2.9, 180), "driveway.ben_sign": st(-8.4, 3.2, 180), "driveway.jen_sign": st(-10.0, 3.3, 180),
    // sc 18: Rosie's room at the end
    "rosie_room.ben_bed": st(3.4, -7.4, -90),
  },
  diner: {},
};

const WM = worldMarks as unknown as Record<SetName, SetMarks>;
export const MARKS: Record<SetName, SetMarks> = {
  home: { rooms: WM.home.rooms, marks: { ...LEAD_EXTRA.home, ...WM.home.marks }, spots: WM.home.spots },
  diner: { rooms: WM.diner.rooms, marks: { ...LEAD_EXTRA.diner, ...WM.diner.marks }, spots: WM.diner.spots },
};

export const mark = (set: SetName, name: string): Mark => {
  const m = MARKS[set].marks[name];
  if (!m) throw new Error(`unknown mark ${set}:${name}`);
  return m;
};
export const roomOf = (set: SetName, name: string) => {
  const r = MARKS[set].rooms[name];
  if (!r) throw new Error(`unknown room ${set}:${name}`);
  return r;
};
/** the room a point stands in (first match) */
export const roomAt = (set: SetName, p: V3) => {
  for (const [k, r] of Object.entries(MARKS[set].rooms)) if (p[0] >= r[0] && p[0] <= r[2] && p[2] >= r[1] && p[2] <= r[3]) return k;
  return null;
};
