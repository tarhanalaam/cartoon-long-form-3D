// The card types of contracts.md section 7 (re-exported by index.ts). Day One, episode 1.
export type Who = "ben" | "jen" | "rosie" | "ray" | "gloria" | "extra_a" | "extra_b" | "extra_c";
export type Expr = "neutral" | "tired" | "happy" | "smile" | "soft" | "sad" | "crying" | "shock" | "suspicious" | "angry" | "worried"
  | "scared" | "flinch" | "ashamed" | "pained" | "tearful" | "relieved" | "determined";
export type Pose = "stand" | "arms_crossed" | "head_hands" | "cry_arm" | "offer" | "point" | "phone" | "carry" | "hold"
  | "work" | "stir" | "wave" | "hands_hips" | "sit" | "lie" | "walk" | "run" | "hug"
  | "shield" | "peek" | "cower";
export type Marks = {
  shakyHands?: boolean;   // Ben: withdrawal tremor in the hands (changes per frame through `phase`)
  bruiseWrist?: boolean;  // Jen: sleeve pushed up, a fading bruise on the wrist shows (hidden by default)
  sweat?: boolean;        // Ben: withdrawal sweat drops ("pained" always sweats)
};
export type CardState = {
  who: Who; expr: Expr; pose: Pose;
  view: "front" | "back" | "side"; mirror: boolean;
  mouth: 0 | 1 | 2;          // rest, mid, open
  blink: number;             // 0 open .. 1 closed
  look: -1 | 0 | 1;          // eyes left / centre / right
  headTilt: number;          // degrees
  arm: number;               // 0..1 acting-arm snap
  phase: number;             // walk / run cycle 0..1 (also the tremor clock of shakyHands)
  seated?: boolean;          // seated legs under any pose ("sit" = seated and resting)
  light: number;             // canvas angle of the key light, radians (from RIG3 via the lead)
  marks?: Marks;
  /** film time in seconds: drives breath and sway (each character on its own rhythm). Unset = no idle motion */
  idle?: number;
  /** how well Ben / Jen are doing: 0 burnt out (default), 1 recovering, 2 healthy. No effect on the others */
  glow?: 0 | 1 | 2;
  /** pose "lie" draws the eyes closed; true keeps the expression's own eyes (Ben awake on the floor) */
  awake?: boolean;
};
