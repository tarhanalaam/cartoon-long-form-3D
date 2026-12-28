// Remotion + R3F: a ThreeCanvas whose content arrives after mount (an async loadSet) is never redrawn, so the frame
// comes out black. useFrameHold() holds a delayRender per frame; <Drawn onReady> (inside the canvas) forces a draw with
// advance() and releases it. Used by W-Sbs and W-Blockout; the lead's compositions can use the same pair.
import { useCallback, useEffect, useState } from "react";
import { continueRender, delayRender } from "remotion";
import { useThree } from "@react-three/fiber";

export function useFrameHold(f: number): () => void {
  const [h, setH] = useState<number | null>(null);
  useEffect(() => {
    const k = delayRender("frame " + f); setH(k);
    let done = false;
    const rel = () => { if (!done) { done = true; continueRender(k); } };
    (window as unknown as Record<string, () => void>)["__rel" + k] = rel;
    return rel;
  }, [f]);
  return useCallback(() => { if (h !== null) (window as unknown as Record<string, () => void>)["__rel" + h]?.(); }, [h]);
}

/** call inside the canvas, after the scene objects: draws once per frame change, then calls onReady */
export function useDrawn(f: number, onReady: () => void) {
  const advance = useThree((s) => s.advance);
  useEffect(() => { advance(performance.now()); onReady(); }, [f, advance, onReady]);
}
