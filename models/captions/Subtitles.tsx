// Burned-in sentence subtitles (SKILL.md "Subtitles and final encode"): bold Nunito, white with a thin dark outline and
// a soft shadow, 38 px at 1080, centred at 90 % of the height. Upright = said, italic (slightly cream) = thought,
// a drawn music note before and after sung lines (Nunito has no U+266A glyph). One chunk at a time.
import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { pxK } from "../frame";
import { chunks, SubWord } from "./chunks";
import { FONT } from "./font";

const SIZE = 38, Y = 0.9, OUT = "#17101f";

const Note: React.FC<{ k: number; side: "left" | "right" }> = ({ k, side }) => (
  <svg width={26 * k} height={38 * k} viewBox="0 0 26 38" style={{ verticalAlign: -7 * k, [side === "left" ? "marginRight" : "marginLeft"]: 12 * k, overflow: "visible", filter: `drop-shadow(0 ${2 * k}px ${4 * k}px rgba(0,0,0,0.55))` }}>
    {[{ w: 7, c: OUT }, { w: 2.6, c: "#ffffff" }].map(({ w, c }) => (
      <g key={c} fill={c} stroke={c} strokeLinejoin="round" strokeLinecap="round">
        <path d="M14 29 V5 C16 12 25 11 23 21" fill="none" strokeWidth={w + 1} />
        <ellipse cx="9" cy="30" rx="6" ry="4.6" transform="rotate(-18 9 30)" strokeWidth={w - 2.4} />
      </g>
    ))}
  </svg>
);

export const Subtitles: React.FC<{ words: SubWord[] }> = ({ words }) => {
  const list = useMemo(() => chunks(words), [words]);
  const f = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const t = (f + 0.5) / fps;
  const c = list.find((x) => t >= x.start && t < x.end);
  if (!c) return null;
  const k = pxK(height);
  return (
    <AbsoluteFill>
      <div style={{
        position: "absolute", left: 0, right: 0, top: Y * height, transform: "translateY(-50%)", textAlign: "center",
        fontFamily: FONT, fontWeight: 800, fontSize: SIZE * k, lineHeight: 1.2, whiteSpace: "nowrap",
        color: c.kind === "thought" ? "#fff3d2" : "#ffffff", fontStyle: c.kind === "thought" ? "italic" : "normal",
        WebkitTextStroke: `${5.5 * k}px ${OUT}`, paintOrder: "stroke fill", textShadow: `0 ${2 * k}px ${7 * k}px rgba(0,0,0,0.6)`,
      }}>
        {c.kind === "sung" && <Note k={k} side="left" />}
        {c.text}
        {c.kind === "sung" && <Note k={k} side="right" />}
      </div>
    </AbsoluteFill>
  );
};
