// The overlay data format (video_N/tmp/overlays.json, contracts section 8: templates/coord/contracts.md). Cast owns the Screen
// union; the lead writes the entries. Pure types and number helpers, no React.

export type Msg = { text: string; mine: boolean };

/** The phone screens of Day One, episode 1 (contracts.md section 8). Every field is optional: a bare
 *  `{ type: "dana_text" }` shows the episode's own content; the lead overrides only what a scene changes.
 *  All app names are made up ("Millbrook Neighbors", "Millbrook Savings", "Millbrook Community Clinic"). */
export type Screen =
  /** Jen's phone: her sister Dana (mine = Jen's reply). Default: "The room is ready. The 30th?" */
  | { type: "dana_text"; messages?: Msg[] }
  /** Frank's phone: Ray, the tab, "Lucky's tonight, Frankie?" */
  | { type: "ray_text"; messages?: Msg[] }
  /** Millbrook Community Clinic: an appointment confirmation */
  | { type: "clinic_appt"; when?: string; visit?: string; note?: string }
  /** the bank app: the small balance next to the loan that is past due (default $11.40 vs $4,200.00) */
  | { type: "bank_balance"; balance?: number; loan?: number; due?: string }
  /** Millbrook Neighbors: Gloria's post; the likes roll up, comments appear one by one */
  | { type: "neighbors_post"; caption?: string; likes?: { from: number; to: number }; comments?: string[]; commentCount?: number }
  /** booking requests arriving until there are `count`, each with a deposit (default 12 x $100) */
  | { type: "bookings"; count?: number; deposit?: number }
  /** the balance rolling up (default $71.40 -> $1,271.40, "12 booking deposits"). Gloria's $60 is the same screen:
   *  { type: "balance_roll", from: 11.4, to: 71.4, credit: { from: "Gloria", amount: 60, memo: "For the car" } } */
  | { type: "balance_roll"; from?: number; to?: number; credit?: { from: string; amount: number; memo: string } };

export type Overlay =
  | { kind: "phone"; start: number; end: number; screen: Screen }
  | { kind: "endcard"; start: number; part: number };

export type PhoneOverlay = Extract<Overlay, { kind: "phone" }>;

export const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);
/** 0..1 of t inside [a, b] */
export const ramp = (t: number, a: number, b: number) => clamp01((t - a) / Math.max(1e-6, b - a));
export const easeOut = (x: number) => 1 - (1 - x) ** 3;
export const easeInOut = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2);

const group = (s: string) => s.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
/** 1234.5 -> "$1,234.50" */
export const money = (v: number) => {
  const [a, b] = Math.abs(v).toFixed(2).split(".");
  return `${v < 0 ? "-" : ""}$${group(a)}.${b}`;
};
/** whole numbers with thousands commas; from 10,000 up "12.3K" */
export const count = (v: number) => {
  const n = Math.round(v);
  return n >= 10000 ? `${(n / 1000).toFixed(1)}K` : group(String(n));
};
