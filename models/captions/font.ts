// Nunito (OFL, models/assets/fonts) for the subtitles, phone screens and end card. The renderer waits for it, and a
// missing font fails the render with the reason (a fallback font must never ship).
import { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";

export const FONT = "NunitoCast";

let loading: Promise<void> | null = null;
const load = () => {
  if (!loading) {
    const face = new FontFace(FONT, `url(${staticFile("fonts/Nunito.ttf")})`, { weight: "200 1000" });
    loading = face.load().then((f) => { (document.fonts as unknown as { add: (x: FontFace) => void }).add(f); });
    loading.catch(() => { loading = null; }); // don't cache a failure: the next call retries
  }
  return loading;
};

export const useFont = () => {
  const [handle] = useState(() => delayRender("Nunito"));
  useEffect(() => { load().then(() => continueRender(handle), (e) => cancelRender(new Error(`Nunito failed to load: ${e}`))); }, [handle]);
};
