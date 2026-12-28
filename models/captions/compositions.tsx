// Remotion registry of the CAST session. Owned by cast. Imported by scripts/remotion/Root.tsx. Sizes: models/frame.ts.
// Ids are prefixed "C-" (Remotion ids allow only a-z, A-Z, 0-9 and "-").
//   C-Sheet          model / expression / pose sheets (one page per frame, see sheets.tsx)
//   C-Overlay        the episode's whole 2D layer: subtitles + phone screens + end card, transparent, length = scenes.json total.
//                    Reads series/dayone/ep1/voice/words.json + scenes.json and ep1/overlays.json (the lead's data).
//                    Render: CODEC=prores node scripts/remotion/render_ep.mjs C-Overlay video_1 <cuts>
//   C-OverlayTest    the same layer over the first 100 s of the real subtitles with EVERY screen (test data in
//                    video_1/tmp/overlay_test/overlays_test.json); C-OverlayTestDark / C-OverlayTestBright put it over a dim
//                    dark / bright background (stills for the look check). Delete these three with the episode folder.
import React from "react";
import { AbsoluteFill, Composition } from "remotion";
import { FPS, H, W } from "../frame";
import scenes from "../../series/dayone/ep1/voice/scenes.json";
import words from "../../series/dayone/ep1/voice/words.json";
import overlays from "../../series/dayone/ep1/overlays.json";
import testOverlays from "../../series/dayone/ep1/overlays_test.json";
import type { SubWord } from "./chunks";
import type { Overlay } from "./overlays";
import { OverlayLayer } from "./Overlay";
import { Sheet, SHEET_H, SHEET_W, PAGES } from "./sheets";

const Episode: React.FC = () => <OverlayLayer words={words as SubWord[]} overlays={overlays as Overlay[]} />;
const Test: React.FC<{ bg?: "dark" | "bright" }> = ({ bg }) => (
  <AbsoluteFill style={{ background: bg === "dark" ? "linear-gradient(160deg,#2a1f3d,#14101f)" : bg === "bright" ? "linear-gradient(160deg,#f3e3bd,#d9c391)" : "transparent" }}>
    {bg && <AbsoluteFill style={{ background: "rgba(8,5,14,0.5)" }} />}
    <OverlayLayer words={words as SubWord[]} overlays={testOverlays as Overlay[]} />
  </AbsoluteFill>
);
const TEST_FRAMES = 100 * FPS;

export const CastCompositions: React.FC = () => (
  <>
    <Composition id="C-Sheet" component={Sheet} durationInFrames={PAGES.length} fps={FPS} width={SHEET_W} height={SHEET_H} />
    <Composition id="C-Overlay" component={Episode} durationInFrames={Math.round(scenes.total * FPS)} fps={FPS} width={W} height={H} />
    <Composition id="C-OverlayTest" component={Test} durationInFrames={TEST_FRAMES} fps={FPS} width={W} height={H} />
    <Composition id="C-OverlayTestDark" component={() => <Test bg="dark" />} durationInFrames={TEST_FRAMES} fps={FPS} width={W} height={H} />
    <Composition id="C-OverlayTestBright" component={() => <Test bg="bright" />} durationInFrames={TEST_FRAMES} fps={FPS} width={W} height={H} />
  </>
);
