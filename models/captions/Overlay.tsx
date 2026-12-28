// The whole 2D layer of an episode: phone moments, subtitles (on top, the phone ends above them) and the end card.
// Transparent everywhere else; composited over the finished picture by ffmpeg.
import React from "react";
import { AbsoluteFill } from "remotion";
import type { SubWord } from "./chunks";
import { EndCard } from "./EndCard";
import { useFont } from "./font";
import type { Overlay as Entry } from "./overlays";
import { Phone } from "./Phone";
import { Subtitles } from "./Subtitles";

export const OverlayLayer: React.FC<{ words: SubWord[]; overlays: Entry[] }> = ({ words, overlays }) => {
  useFont();
  return (
    <AbsoluteFill>
      <Phone overlays={overlays} />
      <Subtitles words={words} />
      <EndCard overlays={overlays} />
    </AbsoluteFill>
  );
};
