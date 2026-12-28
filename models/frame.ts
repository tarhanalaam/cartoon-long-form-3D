// The one output size of the project (SKILL.md "Rules (always)", output). models/frame.json is the only place it is
// set; TypeScript reads it here, Python through scripts/common.py FRAME, Blender through look.py (it walks up from
// its own folder to models/frame.json).
//
// Every pixel size in the project (ink widths, blur radii, card rims, subtitle type, grain) is written in px at a
// 1080-high frame and multiplied by pxK(outputHeight), so a --scale 0.5 still (960x540) and the final match.
import frame from "./frame.json";

export const W: number = frame.w;
export const H: number = frame.h;
export const FPS: number = frame.fps;
/** the reference height every pixel constant is written for */
export const REF_H = 1080;
/** output px per reference px for a render of height h */
export const pxK = (h: number) => h / REF_H;
