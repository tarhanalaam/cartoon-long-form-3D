// "PART N" + "to be continued…" over the dimmed last frame (SKILL.md "Subtitles and final encode"). The story render
// holds and dims that frame; here is only the type, with a soft shade behind it so it reads on a bright room too.
import React from "react";
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { pxK } from "../frame";
import { FONT } from "./font";
import { clamp01, Overlay, ramp } from "./overlays";

export const EndCard: React.FC<{ overlays: Overlay[] }> = ({ overlays }) => {
  const f = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const o = overlays.find((x): x is Extract<Overlay, { kind: "endcard" }> => x.kind === "endcard");
  if (!o || f < Math.round(o.start * fps)) return null;
  const age = f - Math.round(o.start * fps), t = age / fps;
  const k = pxK(height);
  const s = spring({ frame: age, fps, config: { damping: 13, stiffness: 140, mass: 0.7 } });
  const sub = clamp01(ramp(t, 0.55, 1.0));
  const text: React.CSSProperties = { fontFamily: FONT, color: "#ffffff", paintOrder: "stroke fill", textAlign: "center", whiteSpace: "nowrap" };
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: clamp01(t / 0.3), background: "radial-gradient(ellipse 46% 40% at 50% 50%, rgba(10,6,18,0.6), rgba(10,6,18,0) 100%)" }}>
      <div style={{ ...text, fontWeight: 1000, fontSize: 176 * k, lineHeight: 1, letterSpacing: 6 * k, transform: `scale(${0.7 + 0.3 * s})`, WebkitTextStroke: `${14 * k}px #241326`, textShadow: `0 ${10 * k}px 0 rgba(0,0,0,0.4)` }}>
        {`PART ${o.part}`}
      </div>
      <div style={{ width: 420 * k * clamp01(ramp(t, 0.35, 0.8)), height: 8 * k, borderRadius: 8 * k, background: "#ffb347", margin: `${26 * k}px 0` }} />
      <div style={{ ...text, fontWeight: 800, fontStyle: "italic", fontSize: 54 * k, color: "#fff3d2", opacity: sub, transform: `translateY(${(1 - sub) * 16 * k}px)`, WebkitTextStroke: `${7 * k}px #241326` }}>
        to be continued…
      </div>
    </AbsoluteFill>
  );
};
